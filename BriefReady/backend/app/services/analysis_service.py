import re

from ..analyzers.requirement_analyzer import RequirementAnalyzer
from ..models.schemas import ChecklistItem, Question


class AnalysisService:
    def __init__(self):
        self.analyzer = RequirementAnalyzer()

    def analyze(self, text: str) -> dict:
        confirmed, unclear, missing, vague_terms = self.analyzer.analyze(text)
        brief = self._build_brief(text, confirmed, unclear, missing)
        checklist = self._build_checklist(text, confirmed, unclear, missing)
        questions = self._build_questions(text, confirmed, unclear, missing)
        return {
            "original_text": text,
            "confirmed": confirmed,
            "unclear": unclear,
            "missing": missing,
            "vague_terms": vague_terms,
            "draft_brief": brief,
            "checklist": checklist,
            "questions": questions,
        }

    def _build_brief(self, text, confirmed, unclear, missing) -> dict:
        confirmed_scope = [item.statement for item in confirmed]
        vague_clarifications = [f"{item.statement}: {item.explanation}" for item in unclear]
        budget = next((item.statement for item in confirmed if item.category == "Budget"), "To be confirmed")
        responsibilities = [item.statement for item in confirmed if item.category == "Responsibility"]
        technical = [item.statement for item in confirmed if item.category == "Technical"]
        return {
            "Project Overview": text,
            "Project Objective": next((item.statement for item in confirmed if item.category == "Project"), "To be confirmed"),
            "Confirmed Scope": confirmed_scope or ["To be confirmed"],
            "Deliverables": [item.statement for item in confirmed if item.category in ("Scope", "Feature", "Project")] or ["To be confirmed"],
            "Functional Requirements": [item.statement for item in confirmed if item.category == "Feature"] or ["To be confirmed"],
            "Design Requirements": vague_clarifications or ["To be confirmed"],
            "Timeline": [item.statement for item in confirmed if item.category == "Timeline"] or ["To be confirmed"],
            "Budget": budget,
            "Content and Asset Responsibilities": responsibilities or ["To be confirmed"],
            "Technical Requirements": technical or ["To be confirmed"],
            "Dependencies": "To be confirmed",
            "Acceptance Criteria": "To be confirmed",
            "Open Questions": [item.statement for item in missing],
        }

    def _build_checklist(self, text, confirmed, unclear, missing) -> list[ChecklistItem]:
        items = []
        for index, item in enumerate(confirmed):
            items.append(ChecklistItem(
                id=f"check-confirmed-{index}",
                name=item.statement,
                description=item.explanation,
                status="Confirmed",
                checked=False,
                source=item.source_quote,
            ))
        for index, item in enumerate(unclear):
            items.append(ChecklistItem(
                id=f"check-unclear-{index}",
                name=f"Clarify: {item.statement}",
                description=item.explanation,
                status="Needs clarification",
                checked=False,
                source=item.source_quote,
            ))
        for index, item in enumerate(missing[:8]):
            items.append(ChecklistItem(
                id=f"check-missing-{index}",
                name=item.statement,
                description=item.reason,
                status="To be confirmed",
                checked=False,
                source="Not specified in the original request",
            ))
        return items

    def _build_questions(self, text, confirmed, unclear, missing) -> list[Question]:
        questions = []
        seen_questions: set[str] = set()
        def append_question(question: Question) -> None:
            normalized = re.sub(r"\s+", " ", question.question.lower()).strip()
            if normalized not in seen_questions:
                seen_questions.add(normalized)
                questions.append(question)
        for index, item in enumerate(missing[:8]):
            question = f"What is the {item.category.lower()} requirement?"
            mapping = {
                "Page count": "How many pages or screens should the project include?",
                "Target audience": "Who is the primary audience for this project?",
                "Required features": "What core features must be included?",
                "Exact deadline": "What is the target launch or delivery date?",
                "Budget": "What budget or budget range should guide the scope?",
                "Content and image responsibilities": "Who will provide final text, images, and other content assets?",
                "Hosting": "Who will provide hosting and who will be responsible for deployment?",
                "Branding assets": "What branding assets or design references are available?",
                "Acceptance criteria": "How will the final result be accepted and approved?",
                "Revision limits": "How many revisions are included in the project?",
            }
            for key, value in mapping.items():
                if key.lower() in item.statement.lower():
                    question = value
                    break
            append_question(Question(
                id=f"question-missing-{index}",
                priority=item.priority,
                question=question,
                reason=item.reason,
                related_finding=item.category,
            ))
        for index, item in enumerate(unclear):
            mapping = {
                "modern": 'What does "modern" mean for this project, and can you share visual references?',
                "quickly": "What is the required delivery date or acceptable delivery window?",
                "asap": "What is the latest acceptable delivery date?",
                "user-friendly": "What main tasks should users be able to complete, and are there usability references?",
                "fast": "What measurable performance target should the project meet?",
                "secure": "What security standards, controls, or compliance requirements apply?",
                "responsive": "Which devices, browsers, and screen sizes must be supported?",
                "simple": "Which workflows or screens should be simplified, and how will simplicity be measured?",
            }
            question = mapping.get(item.statement.lower(), f'What clarification is needed for "{item.statement}"?')
            append_question(Question(
                id=f"question-vague-{index}",
                priority="P2" if item.statement.lower() not in ("quickly", "asap") else "P1",
                question=question,
                reason=item.explanation,
                related_finding=item.source_quote,
            ))
        return questions
