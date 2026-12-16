from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Literal
from ..models.schemas import AnalysisRequest, AnalysisResponse
from ..services.analysis_service import AnalysisService
from ..persistence import BriefReadyStore
from ..services.round3_service import Round3Service

router = APIRouter(prefix="/api")
service = AnalysisService()
store = BriefReadyStore()
round3 = Round3Service(store)


class ProjectCreate(BaseModel):
    name: str = "Untitled project"
    request_text: str = Field(..., min_length=1)


class ResponseCreate(BaseModel):
    response: str = Field(..., min_length=1)
    status: Literal["Answered","Under Review","Accepted","Rejected","Needs Follow-up","Awaiting Response"] = "Answered"
    internal_notes: str = ""


class StatusUpdate(BaseModel):
    status: Literal["Awaiting Response","Answered","Under Review","Accepted","Rejected","Needs Follow-up"]
    internal_notes: str = ""


class ResponseUpdate(BaseModel):
    response: str = Field(..., min_length=1)
    status: Literal["Answered","Under Review","Accepted","Rejected","Needs Follow-up","Awaiting Response"] | None = None
    internal_notes: str | None = None


class IssueUpdate(BaseModel):
    status: str


class VersionCreate(BaseModel):
    name: str = "Saved project scope"


class VersionCompare(BaseModel):
    previous_version_id: str
    current_version_id: str


@router.get("/health")
def health():
    return {"status": "ok", "service": "BriefReady API"}


@router.post("/analyse", response_model=AnalysisResponse)
def analyse(payload: AnalysisRequest):
    text = payload.request_text
    if not text or not text.strip():
        raise HTTPException(status_code=422, detail="Request text cannot be empty or whitespace.")
    if len(text) > 10000:
        raise HTTPException(status_code=413, detail="Request text exceeds the 10,000 character limit.")
    if payload.project_id:
        project = store.get_project(payload.project_id)
        if not project:
            raise HTTPException(status_code=404, detail="Project not found.")
        store.update_project_request(project["id"], text, payload.project_name)
    else:
        project = store.create_project(text, payload.project_name or "Untitled project", analysis={})

    semantic = round3.semantic_analysis(text)
    base = service.analyze(text)
    base["confirmed"] = semantic["confirmed"]
    base["unclear"] = [item.model_dump() for item in base["unclear"]]
    base["missing"] = [item.model_dump() for item in base["missing"]]
    base["vague_terms"] = [item.model_dump() for item in base["vague_terms"]]
    base["checklist"] = [item.model_dump() for item in base["checklist"]]
    base["questions"] = [item.model_dump() for item in base["questions"]]
    base["conflicts"] = semantic["conflicts"]
    base["dependencies"] = semantic["dependencies"]
    base["analysis_source"] = semantic["analysis_source"]
    base["project_id"] = project["id"]
    store.update_project_analysis(project["id"], base)
    store.save_clarifications(project["id"], base["questions"])
    return base


@router.post("/projects")
def create_project(payload: ProjectCreate):
    project = store.create_project(payload.request_text, payload.name)
    analysis = round3.semantic_analysis(payload.request_text)
    base = service.analyze(payload.request_text)
    base["confirmed"] = analysis["confirmed"]
    base["unclear"] = [item.model_dump() for item in base["unclear"]]
    base["missing"] = [item.model_dump() for item in base["missing"]]
    base["vague_terms"] = [item.model_dump() for item in base["vague_terms"]]
    base["checklist"] = [item.model_dump() for item in base["checklist"]]
    base["questions"] = [item.model_dump() for item in base["questions"]]
    base["conflicts"] = analysis["conflicts"]
    base["dependencies"] = analysis["dependencies"]
    base["analysis_source"] = analysis["analysis_source"]
    base["project_id"] = project["id"]
    store.update_project_analysis(project["id"], base)
    store.save_clarifications(project["id"], base["questions"])
    return {"project": store.get_project(project["id"]), "analysis": base}


@router.get("/projects/{project_id}")
def get_project(project_id: str):
    project = store.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@router.post("/projects/{project_id}/reanalyze")
def reanalyze_project(project_id: str):
    project = store.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    clarifications = store.list_clarifications(project_id)
    accepted_responses = [
        response["response"]
        for question in clarifications
        for response in question["responses"]
        if question["status"] == "Accepted" or response["status"] == "Accepted"
    ]
    combined = project["original_request"]
    if accepted_responses:
        combined += "\nAccepted client clarifications:\n" + "\n".join(accepted_responses)
    semantic = round3.semantic_analysis(combined)
    base = service.analyze(combined)
    base["confirmed"] = semantic["confirmed"]
    base["unclear"] = [item.model_dump() for item in base["unclear"]]
    base["missing"] = [item.model_dump() for item in base["missing"]]
    base["vague_terms"] = [item.model_dump() for item in base["vague_terms"]]
    base["checklist"] = [item.model_dump() for item in base["checklist"]]
    base["questions"] = [item.model_dump() for item in base["questions"]]
    base["conflicts"] = semantic["conflicts"]
    base["dependencies"] = semantic["dependencies"]
    base["analysis_source"] = semantic["analysis_source"]
    base["project_id"] = project_id
    base["original_text"] = project["original_request"]
    store.update_project_analysis(project_id, base)
    store.save_clarifications(project_id, base["questions"])
    return base


@router.get("/projects/{project_id}/clarifications")
def list_clarifications(project_id: str):
    if not store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    return {"questions": store.list_clarifications(project_id), "history": store.history(project_id)}


@router.post("/projects/{project_id}/clarifications/{question_id}/responses")
def add_clarification_response(project_id: str, question_id: str, payload: ResponseCreate):
    if not store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    try:
        return {"questions": store.add_response(
            project_id, question_id, payload.response, payload.status, payload.internal_notes
        )}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.patch("/projects/{project_id}/clarifications/{question_id}")
def update_clarification_status(project_id: str, question_id: str, payload: StatusUpdate):
    if not store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    try:
        return {"questions": store.update_question_status(
            project_id, question_id, payload.status, payload.internal_notes
        )}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.patch("/projects/{project_id}/clarifications/responses/{response_id}")
def edit_clarification_response(project_id: str, response_id: str, payload: ResponseUpdate):
    if not store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    try:
        return {"questions": store.update_response(
            project_id,
            response_id,
            payload.response,
            payload.status,
            payload.internal_notes,
        )}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/projects/{project_id}/clarifications/history")
def clarification_history(project_id: str):
    if not store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    return {"history": store.history(project_id)}


@router.post("/projects/{project_id}/scope/validate")
def validate_scope(project_id: str):
    project = store.get_project(project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")
    issues = round3.validate_scope(project["current_analysis"])
    return {"issues": store.save_scope_issues(project_id, issues)}


@router.get("/projects/{project_id}/scope/issues")
def scope_issues(project_id: str):
    if not store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    return {"issues": store.list_scope_issues(project_id)}


@router.patch("/projects/{project_id}/scope/issues/{issue_id}")
def update_scope_issue(project_id: str, issue_id: str, payload: IssueUpdate):
    if not store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    try:
        store.update_scope_issue(project_id, issue_id, payload.status)
        return {"issues": store.list_scope_issues(project_id)}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/projects/{project_id}/versions")
def create_version(project_id: str, payload: VersionCreate):
    try:
        return {"version": store.create_version(project_id, payload.name)}
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/projects/{project_id}/versions")
def list_versions(project_id: str):
    if not store.get_project(project_id):
        raise HTTPException(status_code=404, detail="Project not found.")
    return {"versions": store.list_versions(project_id)}


@router.get("/projects/{project_id}/versions/{version_id}")
def get_version(project_id: str, version_id: str):
    version = store.get_version(project_id, version_id)
    if not version:
        raise HTTPException(status_code=404, detail="Version not found.")
    return {"version": version}


@router.post("/projects/{project_id}/versions/compare")
def compare_versions(project_id: str, payload: VersionCompare):
    previous = store.get_version(project_id, payload.previous_version_id)
    current = store.get_version(project_id, payload.current_version_id)
    if not previous or not current:
        raise HTTPException(status_code=404, detail="One or both versions were not found.")
    report = round3.compare_versions(previous, current)
    saved = store.save_comparison(project_id, previous["id"], current["id"], report)
    return saved
