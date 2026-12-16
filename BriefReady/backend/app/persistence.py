import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


class BriefReadyStore:
    def __init__(self, database_path: str | None = None):
        default_path = Path(__file__).resolve().parents[1] / "briefready.db"
        self.database_path = database_path or os.getenv("BRIEFREADY_DATABASE", str(default_path))
        Path(self.database_path).parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS projects (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    original_request TEXT NOT NULL,
                    current_analysis TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS clarification_questions (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    related_finding TEXT,
                    reason TEXT NOT NULL,
                    source_context TEXT,
                    status TEXT NOT NULL DEFAULT 'Awaiting Response',
                    internal_notes TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS clarification_responses (
                    id TEXT PRIMARY KEY,
                    question_id TEXT NOT NULL,
                    project_id TEXT NOT NULL,
                    response TEXT NOT NULL,
                    status TEXT NOT NULL,
                    internal_notes TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(question_id) REFERENCES clarification_questions(id) ON DELETE CASCADE,
                    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS clarification_history (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    question_id TEXT NOT NULL,
                    original_classification TEXT,
                    updated_classification TEXT,
                    response TEXT,
                    status TEXT NOT NULL,
                    explanation TEXT,
                    brief_version TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE,
                    FOREIGN KEY(question_id) REFERENCES clarification_questions(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS clarification_response_history (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    response_id TEXT NOT NULL,
                    previous_response TEXT NOT NULL,
                    previous_status TEXT NOT NULL,
                    previous_notes TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE,
                    FOREIGN KEY(response_id) REFERENCES clarification_responses(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS scope_issues (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    issue_type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    description TEXT NOT NULL,
                    related_requirements TEXT NOT NULL,
                    evidence TEXT,
                    explanation TEXT,
                    suggested_clarification TEXT,
                    status TEXT NOT NULL DEFAULT 'Open',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS project_versions (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    version_number INTEGER NOT NULL,
                    name TEXT NOT NULL,
                    snapshot TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    UNIQUE(project_id, version_number),
                    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
                );
                CREATE TABLE IF NOT EXISTS change_comparisons (
                    id TEXT PRIMARY KEY,
                    project_id TEXT NOT NULL,
                    previous_version_id TEXT NOT NULL,
                    current_version_id TEXT NOT NULL,
                    report TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(project_id) REFERENCES projects(id) ON DELETE CASCADE
                );
                """
            )
            columns = {row["name"] for row in connection.execute("PRAGMA table_info(projects)").fetchall()}
            if "current_request" not in columns:
                connection.execute("ALTER TABLE projects ADD COLUMN current_request TEXT")
                connection.execute("UPDATE projects SET current_request=original_request WHERE current_request IS NULL")

    def create_project(self, request_text: str, name: str = "Untitled project", analysis: dict | None = None) -> dict:
        project_id = str(uuid.uuid4())
        now = utcnow()
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO projects(id,name,original_request,current_request,current_analysis,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                (project_id, name, request_text, request_text, json.dumps(analysis or {}), now, now),
            )
        return self.get_project(project_id)

    def get_project(self, project_id: str) -> dict | None:
        with self._connect() as connection:
            row = connection.execute("SELECT * FROM projects WHERE id=?", (project_id,)).fetchone()
        if not row:
            return None
        return {
            "id": row["id"],
            "name": row["name"],
            "original_request": row["original_request"],
            "current_request": row["current_request"] if "current_request" in row.keys() else row["original_request"],
            "current_analysis": self._safe_json(row["current_analysis"], {}),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    @staticmethod
    def _safe_json(value: str, fallback: Any) -> Any:
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return fallback

    def update_project_analysis(self, project_id: str, analysis: dict) -> None:
        with self._connect() as connection:
            connection.execute(
                "UPDATE projects SET current_analysis=?, updated_at=? WHERE id=?",
                (json.dumps(analysis), utcnow(), project_id),
            )

    def update_project_request(self, project_id: str, current_request: str, name: str | None = None) -> None:
        with self._connect() as connection:
            if name:
                connection.execute(
                    "UPDATE projects SET current_request=?, name=?, updated_at=? WHERE id=?",
                    (current_request, name, utcnow(), project_id),
                )
            else:
                connection.execute(
                    "UPDATE projects SET current_request=?, updated_at=? WHERE id=?",
                    (current_request, utcnow(), project_id),
                )

    def save_clarifications(self, project_id: str, questions: list[dict]) -> list[dict]:
        now = utcnow()
        with self._connect() as connection:
            existing = connection.execute(
                "SELECT question,priority,related_finding,reason,source_context FROM clarification_questions WHERE project_id=?",
                (project_id,),
            ).fetchall()
            existing_keys = {(row["question"], row["priority"], row["reason"]) for row in existing}
            saved = []
            for question in questions:
                key = (question["question"], question["priority"], question["reason"])
                if key in existing_keys:
                    continue
                question_id = str(uuid.uuid4())
                connection.execute(
                    """INSERT INTO clarification_questions
                    (id,project_id,question,priority,related_finding,reason,source_context,status,created_at,updated_at)
                    VALUES(?,?,?,?,?,?,?,?,?,?)""",
                    (
                        question_id, project_id, question["question"], question["priority"],
                        question.get("related_finding"), question["reason"],
                        question.get("related_finding"), "Awaiting Response", now, now,
                    ),
                )
                existing_keys.add(key)
            rows = connection.execute(
                "SELECT * FROM clarification_questions WHERE project_id=? ORDER BY created_at",
                (project_id,),
            ).fetchall()
            saved = [self._question_row(row) for row in rows]
        return saved

    def _question_row(self, row: sqlite3.Row) -> dict:
        return {
            "id": row["id"], "project_id": row["project_id"], "question": row["question"],
            "priority": row["priority"], "related_finding": row["related_finding"],
            "reason": row["reason"], "source_context": row["source_context"],
            "status": row["status"], "internal_notes": row["internal_notes"],
            "created_at": row["created_at"], "updated_at": row["updated_at"],
        }

    def list_clarifications(self, project_id: str) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM clarification_questions WHERE project_id=? ORDER BY created_at",
                (project_id,),
            ).fetchall()
            result = []
            for row in rows:
                question = self._question_row(row)
                responses = connection.execute(
                    "SELECT * FROM clarification_responses WHERE question_id=? ORDER BY created_at",
                    (row["id"],),
                ).fetchall()
                question["responses"] = [
                    {
                        "id": response["id"], "response": response["response"],
                        "status": response["status"], "internal_notes": response["internal_notes"],
                        "created_at": response["created_at"],
                        "history": [
                            {
                                "id": history["id"],
                                "previous_response": history["previous_response"],
                                "previous_status": history["previous_status"],
                                "previous_notes": history["previous_notes"],
                                "created_at": history["created_at"],
                            }
                            for history in connection.execute(
                                "SELECT * FROM clarification_response_history WHERE response_id=? ORDER BY created_at",
                                (response["id"],),
                            ).fetchall()
                        ],
                    }
                    for response in responses
                ]
                result.append(question)
        return result

    def add_response(self, project_id: str, question_id: str, response_text: str,
                     status: str = "Answered", internal_notes: str = "") -> dict:
        now = utcnow()
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM clarification_questions WHERE id=? AND project_id=?",
                (question_id, project_id),
            ).fetchone()
            if not row:
                raise KeyError("Clarification question not found")
            response_id = str(uuid.uuid4())
            connection.execute(
                """INSERT INTO clarification_responses
                (id,question_id,project_id,response,status,internal_notes,created_at)
                VALUES(?,?,?,?,?,?,?)""",
                (response_id, question_id, project_id, response_text, status, internal_notes, now),
            )
            connection.execute(
                "UPDATE clarification_questions SET status=?,internal_notes=?,updated_at=? WHERE id=?",
                (status, internal_notes, now, question_id),
            )
            connection.execute(
                """INSERT INTO clarification_history
                (id,project_id,question_id,original_classification,updated_classification,response,status,explanation,brief_version,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (
                    str(uuid.uuid4()), project_id, question_id, "Unclear", "Under Review",
                    response_text, status,
                    "A client response was recorded and requires human review before scope changes.",
                    None, now,
                ),
            )
        return self.list_clarifications(project_id)

    def update_question_status(self, project_id: str, question_id: str, status: str,
                               internal_notes: str = "") -> dict:
        now = utcnow()
        with self._connect() as connection:
            result = connection.execute(
                "UPDATE clarification_questions SET status=?,internal_notes=?,updated_at=? WHERE id=? AND project_id=?",
                (status, internal_notes, now, question_id, project_id),
            )
            if result.rowcount == 0:
                raise KeyError("Clarification question not found")
            connection.execute(
                """INSERT INTO clarification_history
                (id,project_id,question_id,original_classification,updated_classification,response,status,explanation,brief_version,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (
                    str(uuid.uuid4()), project_id, question_id, None, status,
                    None, status,
                    f"Clarification status changed to {status}.",
                    None, now,
                ),
            )
        return self.list_clarifications(project_id)

    def update_response(self, project_id: str, response_id: str, response_text: str,
                        status: str | None = None, internal_notes: str | None = None) -> dict:
        now = utcnow()
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM clarification_responses WHERE id=? AND project_id=?",
                (response_id, project_id),
            ).fetchone()
            if not row:
                raise KeyError("Clarification response not found")
            updated_status = status if status is not None else row["status"]
            updated_notes = internal_notes if internal_notes is not None else row["internal_notes"]
            connection.execute(
                """INSERT INTO clarification_response_history
                (id,project_id,response_id,previous_response,previous_status,previous_notes,created_at)
                VALUES(?,?,?,?,?,?,?)""",
                (
                    str(uuid.uuid4()), project_id, response_id, row["response"],
                    row["status"], row["internal_notes"], now,
                ),
            )
            connection.execute(
                "UPDATE clarification_responses SET response=?,status=?,internal_notes=? WHERE id=?",
                (response_text, updated_status, updated_notes, response_id),
            )
            connection.execute(
                "UPDATE clarification_questions SET status=?,internal_notes=?,updated_at=? WHERE id=?",
                (updated_status, updated_notes, now, row["question_id"]),
            )
            connection.execute(
                """INSERT INTO clarification_history
                (id,project_id,question_id,original_classification,updated_classification,response,status,explanation,brief_version,created_at)
                VALUES(?,?,?,?,?,?,?,?,?,?)""",
                (
                    str(uuid.uuid4()), project_id, row["question_id"], "Recorded response",
                    "Response edited", response_text, updated_status,
                    "An existing client response was edited and the previous value was preserved in existing history.",
                    None, now,
                ),
            )
        return self.list_clarifications(project_id)

    def history(self, project_id: str) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM clarification_history WHERE project_id=? ORDER BY created_at",
                (project_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def save_scope_issues(self, project_id: str, issues: list[dict]) -> list[dict]:
        now = utcnow()
        with self._connect() as connection:
            for issue in issues:
                issue = dict(issue)
                issue["id"] = f"{project_id}-{issue['id']}"
                existing = connection.execute(
                    "SELECT id,status FROM scope_issues WHERE id=? AND project_id=?",
                    (issue["id"], project_id),
                ).fetchone()
                if existing:
                    connection.execute(
                        """UPDATE scope_issues SET issue_type=?,severity=?,description=?,
                        related_requirements=?,evidence=?,explanation=?,suggested_clarification=? 
                        WHERE id=? AND project_id=?""",
                        (
                            issue["issue_type"], issue["severity"], issue["description"],
                            json.dumps(issue["related_requirements"]),
                            json.dumps(issue.get("evidence", [])), issue["explanation"],
                            issue["suggested_clarification"], issue["id"], project_id,
                        ),
                    )
                else:
                    connection.execute(
                        """INSERT INTO scope_issues
                        (id,project_id,issue_type,severity,description,related_requirements,evidence,
                         explanation,suggested_clarification,status,created_at)
                        VALUES(?,?,?,?,?,?,?,?,?,?,?)""",
                        (
                            issue["id"], project_id, issue["issue_type"], issue["severity"],
                            issue["description"], json.dumps(issue["related_requirements"]),
                            json.dumps(issue.get("evidence", [])), issue["explanation"],
                            issue["suggested_clarification"], issue.get("status", "Open"), now,
                        ),
                    )
            rows = connection.execute(
                "SELECT * FROM scope_issues WHERE project_id=? ORDER BY created_at",
                (project_id,),
            ).fetchall()
        return [self._scope_row(row) for row in rows]

    def _scope_row(self, row: sqlite3.Row) -> dict:
        return {
            "id": row["id"], "project_id": row["project_id"], "issue_type": row["issue_type"],
            "severity": row["severity"], "description": row["description"],
            "related_requirements": json.loads(row["related_requirements"]),
            "evidence": json.loads(row["evidence"]),
            "explanation": row["explanation"],
            "suggested_clarification": row["suggested_clarification"],
            "status": row["status"], "created_at": row["created_at"],
        }

    def list_scope_issues(self, project_id: str) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM scope_issues WHERE project_id=? ORDER BY created_at",
                (project_id,),
            ).fetchall()
        return [self._scope_row(row) for row in rows]

    def update_scope_issue(self, project_id: str, issue_id: str, status: str) -> dict:
        with self._connect() as connection:
            result = connection.execute(
                "UPDATE scope_issues SET status=? WHERE id=? AND project_id=?",
                (status, issue_id, project_id),
            )
            if result.rowcount == 0:
                raise KeyError("Scope issue not found")
        return {"id": issue_id, "status": status}

    def create_version(self, project_id: str, name: str) -> dict:
        project = self.get_project(project_id)
        if not project:
            raise KeyError("Project not found")
        clarifications = self.list_clarifications(project_id)
        scope_issues = self.list_scope_issues(project_id)
        snapshot = {
            "project": project,
            "original_request": project["original_request"],
            "current_request": project["current_request"],
            "analysis": project["current_analysis"],
            "clarifications": clarifications,
            "scope_issues": scope_issues,
        }
        with self._connect() as connection:
            row = connection.execute(
                "SELECT COALESCE(MAX(version_number),0) AS maximum FROM project_versions WHERE project_id=?",
                (project_id,),
            ).fetchone()
            version_number = row["maximum"] + 1
            version_id = str(uuid.uuid4())
            now = utcnow()
            connection.execute(
                "INSERT INTO project_versions(id,project_id,version_number,name,snapshot,created_at) VALUES(?,?,?,?,?,?)",
                (version_id, project_id, version_number, name, json.dumps(snapshot), now),
            )
        return self.get_version(project_id, version_id)

    def list_versions(self, project_id: str) -> list[dict]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM project_versions WHERE project_id=? ORDER BY version_number",
                (project_id,),
            ).fetchall()
        return [
            {
                "id": row["id"], "project_id": row["project_id"],
                "version_number": row["version_number"], "name": row["name"],
                "created_at": row["created_at"],
            }
            for row in rows
        ]

    def get_version(self, project_id: str, version_id: str) -> dict | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM project_versions WHERE id=? AND project_id=?",
                (version_id, project_id),
            ).fetchone()
        if not row:
            return None
        return {
            "id": row["id"], "project_id": row["project_id"],
            "version_number": row["version_number"], "name": row["name"],
            "snapshot": json.loads(row["snapshot"]), "created_at": row["created_at"],
        }

    def save_comparison(self, project_id: str, previous_id: str, current_id: str, report: dict) -> dict:
        comparison_id = str(uuid.uuid4())
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO change_comparisons(id,project_id,previous_version_id,current_version_id,report,created_at) VALUES(?,?,?,?,?,?)",
                (comparison_id, project_id, previous_id, current_id, json.dumps(report), utcnow()),
            )
        return {"id": comparison_id, "project_id": project_id, "report": report}
