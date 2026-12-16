import re
from difflib import SequenceMatcher

from ..persistence import BriefReadyStore
from ..analyzers.requirement_analyzer import RequirementAnalyzer
from .ai_provider import AIProvider


class Round3Service:
    def __init__(self, store: BriefReadyStore):
        self.store = store
        self.analyzer = RequirementAnalyzer()
        self.ai = AIProvider()

    def semantic_analysis(self, text: str) -> dict:
        confirmed, unclear, missing, vague = self.analyzer.analyze(text)
        rule_result = {
            "confirmed": [item.model_dump() for item in confirmed],
            "unclear": [item.model_dump() for item in unclear],
            "missing": [item.model_dump() for item in missing],
            "vague_terms": [item.model_dump() for item in vague],
        }
        ai_result = self.ai.analyze(text)
        conflicts = self.detect_conflicts(text)
        rule_result["conflicts"] = conflicts
        rule_result["dependencies"] = self.detect_dependencies(text)
        rule_result["analysis_source"] = "rule-engine"

        if ai_result:
            merged_confirmed = self._merge_ai_confirmed(text, rule_result["confirmed"], ai_result.get("confirmed", []))
            rule_result["confirmed"] = merged_confirmed
            rule_result["analysis_source"] = "hybrid"
            if isinstance(ai_result.get("conflicts"), list):
                rule_result["conflicts"] = self._deduplicate_conflicts(conflicts + ai_result["conflicts"])
        return rule_result

    def _merge_ai_confirmed(self, text: str, rule_confirmed: list[dict], ai_confirmed: list[dict]) -> list[dict]:
        result = {item["id"]: item for item in rule_confirmed}
        for index, item in enumerate(ai_confirmed):
            if not isinstance(item, dict):
                continue
            quote = item.get("source_quote")
            if not isinstance(quote, str) or not quote or quote not in text:
                continue
            start = text.find(quote)
            finding_id = f"ai-confirmed-{index}"
            result[finding_id] = {
                "id": finding_id,
                "category": str(item.get("category", "Requirement")),
                "statement": str(item.get("statement", "")).strip(),
                "source_quote": quote,
                "start_offset": start,
                "end_offset": start + len(quote),
                "explanation": str(item.get("explanation", "Supported by the original request.")),
                "confidence": min(0.99, max(0.0, float(item.get("confidence", 0.75)))),
            }
        return list(result.values())

    def detect_conflicts(self, text: str) -> list[dict]:
        conflicts: list[dict] = []
        deadline_matches = re.findall(
            r"\b(?:\d{1,2}\s+[A-Z][a-z]+\s+\d{4}|[A-Z][a-z]+\s+\d{1,2}(?:,\s*\d{4})?|\d{4}-\d{2}-\d{2}|within\s+\w+\s+(?:day|days|week|weeks|month|months))\b",
            text,
            re.I,
        )
        unique = list(dict.fromkeys(value.strip() for value in deadline_matches))
        if len(unique) > 1:
            conflicts.append({
                "id": "conflict-deadlines",
                "type": "Conflicting deadlines",
                "description": "Multiple deadlines appear in the request.",
                "statements": unique,
                "evidence": unique,
                "explanation": "The request contains more than one delivery-time statement.",
            })
        if re.search(r"\b(no|not)\s+(?:use|require|add)\b", text, re.I) and re.search(r"\b(?:add|include|require|use)\b", text, re.I):
            conflicts.append({
                "id": "conflict-feature-negation",
                "type": "Potential feature conflict",
                "description": "The request contains both inclusion and exclusion wording.",
                "statements": [],
                "evidence": [],
                "explanation": "The included and excluded statements need client confirmation.",
            })
        return conflicts

    def detect_dependencies(self, text: str) -> list[dict]:
        dependencies = []
        lower = text.lower()
        patterns = [
            ("payments", "checkout", "Payment functionality depends on a payment method or gateway decision."),
            ("shipping", "checkout", "Shipping depends on fulfilment and delivery requirements."),
            ("login", "customer registration", "Login depends on account-registration and authentication decisions."),
            ("admin dashboard", "authentication", "Admin access depends on role and authentication decisions."),
        ]
        for source, target, explanation in patterns:
            if source in lower or target in lower:
                dependencies.append({
                    "requirement": source,
                    "depends_on": target,
                    "explanation": explanation,
                })
        return dependencies

    def _deduplicate_conflicts(self, conflicts: list) -> list:
        result = []
        seen = set()
        for conflict in conflicts:
            if not isinstance(conflict, dict):
                continue
            key = str(conflict.get("id") or conflict.get("type") or conflict)
            if key not in seen:
                seen.add(key)
                result.append(conflict)
        return result

    def validate_scope(self, analysis: dict) -> list[dict]:
        issues = []
        confirmed = analysis.get("confirmed", [])
        unclear = analysis.get("unclear", [])
        missing = analysis.get("missing", [])
        questions = analysis.get("questions", [])

        for item in missing:
            statement = item.get("statement", "")
            category = item.get("category", "Requirement")
            severity = "Critical" if item.get("priority") == "P1" else "High" if item.get("priority") == "P2" else "Medium"
            issues.append({
                "id": f"scope-missing-{item.get('id', len(issues))}",
                "issue_type": "Missing information",
                "severity": severity,
                "description": f"{statement} has not been provided.",
                "related_requirements": [category],
                "evidence": [],
                "explanation": item.get("reason", "No source statement supports this decision."),
                "suggested_clarification": f"Clarify {statement.replace(' - To be confirmed', '').lower()}.",
                "status": "Open",
            })
        for item in unclear:
            issues.append({
                "id": f"scope-unclear-{item.get('id')}",
                "issue_type": "Unclear requirement",
                "severity": "High",
                "description": f"The requirement \"{item.get('statement')}\" is subjective or not measurable.",
                "related_requirements": [item.get("statement", "")],
                "evidence": [{"source_quote": item.get("source_quote"), "start": item.get("start_offset"), "end": item.get("end_offset")}],
                "explanation": item.get("explanation", ""),
                "suggested_clarification": "Obtain measurable client approval or acceptance criteria.",
                "status": "Open",
            })
        if not confirmed:
            issues.append({
                "id": "scope-no-confirmed",
                "issue_type": "Incomplete requirements",
                "severity": "Critical",
                "description": "No evidence-linked confirmed requirements were identified.",
                "related_requirements": [],
                "evidence": [],
                "explanation": "Scope cannot be reliably confirmed until explicit source evidence is available.",
                "suggested_clarification": "Ask the client to provide explicit project requirements.",
                "status": "Open",
            })
        deadline_missing = any("deadline" in item.get("statement", "").lower() for item in missing)
        acceptance_missing = any("acceptance" in item.get("statement", "").lower() for item in missing)
        if deadline_missing:
            issues.append({
                "id": "scope-deadline",
                "issue_type": "Unresolved deadline",
                "severity": "Critical",
                "description": "The project deadline is not confirmed.",
                "related_requirements": ["Timeline"],
                "evidence": [],
                "explanation": "A schedule cannot be treated as confirmed without an explicit date or approved duration.",
                "suggested_clarification": "Ask for the target launch or delivery date.",
                "status": "Open",
            })
        if acceptance_missing:
            issues.append({
                "id": "scope-acceptance",
                "issue_type": "Undefined acceptance criteria",
                "severity": "High",
                "description": "Objective acceptance criteria are missing.",
                "related_requirements": ["Acceptance criteria"],
                "evidence": [],
                "explanation": "The project does not define how completion will be approved.",
                "suggested_clarification": "Ask what constitutes successful acceptance.",
                "status": "Open",
            })
        for conflict in analysis.get("conflicts", []):
            issues.append({
                "id": f"scope-{conflict.get('id', 'conflict')}",
                "issue_type": "Contradictory requirement",
                "severity": "Critical",
                "description": conflict.get("description", "Conflicting statements require clarification."),
                "related_requirements": conflict.get("statements", []),
                "evidence": conflict.get("evidence", []),
                "explanation": conflict.get("explanation", ""),
                "suggested_clarification": "Ask the client to resolve the conflicting statements.",
                "status": "Open",
            })
        return issues

    def compare_versions(self, previous: dict, current: dict) -> dict:
        previous_requirements = self._requirements_from_snapshot(previous)
        current_requirements = self._requirements_from_snapshot(current)
        changes = []

        used_current: set[str] = set()
        for previous_item in previous_requirements:
            previous_text = previous_item["statement"]
            best = None
            best_score = 0.0
            for current_item in current_requirements:
                score = SequenceMatcher(None, previous_text.lower(), current_item["statement"].lower()).ratio()
                if score > best_score:
                    best = current_item
                    best_score = score
            if best and best_score >= 0.82:
                change_type = "UNCHANGED"
                if previous_text.lower() != best["statement"].lower():
                    change_type = "MODIFIED"
                used_current.add(best["id"])
            elif best and best_score >= 0.55:
                change_type = "UNRESOLVED"
            else:
                change_type = "REMOVED"
                best = None
            changes.append(self._change(previous_item, best, change_type, best_score))

        for current_item in current_requirements:
            if current_item["id"] not in used_current:
                previous_match = None
                best_score = max(
                    (SequenceMatcher(None, current_item["statement"].lower(), item["statement"].lower()).ratio()
                     for item in previous_requirements),
                    default=0.0,
                )
                if best_score >= 0.55:
                    continue
                changes.append(self._change(previous_match, current_item, "ADDED", best_score))

        report = {
            "previous_version": previous.get("version_number"),
            "current_version": current.get("version_number"),
            "changes": changes,
            "impact": self._impact(changes),
            "pending_clarifications": current.get("snapshot", {}).get("clarifications", []),
            "recommended_next_steps": [
                "Review every added, modified, removed or unresolved requirement.",
                "Confirm unresolved impacts with the client.",
                "Save the approved scope after clarification acceptance.",
            ],
        }
        return report

    def _requirements_from_snapshot(self, version: dict) -> list[dict]:
        analysis = version.get("snapshot", {}).get("analysis", {})
        requirements = []
        for finding in analysis.get("confirmed", []) + analysis.get("unclear", []) + analysis.get("missing", []):
            if isinstance(finding, dict):
                requirements.append({
                    "id": str(finding.get("id", finding.get("statement", ""))),
                    "statement": finding.get("statement", ""),
                    "classification": finding.get("category", "Requirement"),
                    "source_quote": finding.get("source_quote", ""),
                    "start_offset": finding.get("start_offset"),
                    "end_offset": finding.get("end_offset"),
                })
        return requirements

    def _change(self, previous, current, change_type: str, confidence: float) -> dict:
        return {
            "change_type": change_type,
            "previous_requirement": previous,
            "current_requirement": current,
            "confidence": round(confidence, 2),
            "explanation": {
                "ADDED": "The requirement appears in the current version and not the previous version.",
                "MODIFIED": "The meaning or constraints of the requirement changed.",
                "REMOVED": "The requirement is not sufficiently represented in the current version.",
                "UNCHANGED": "The requirement remains substantially the same.",
                "UNRESOLVED": "The evidence is insufficient to classify the change confidently.",
            }.get(change_type, ""),
        }

    def _impact(self, changes: list[dict]) -> list[dict]:
        impacts = []
        for change in changes:
            if change["change_type"] not in ("ADDED", "MODIFIED", "REMOVED"):
                continue
            item = change["current_requirement"] or change["previous_requirement"]
            statement = item.get("statement", "Unknown requirement") if item else "Unknown requirement"
            impacts.append({
                "change_description": statement,
                "impacted_requirements": [statement],
                "impacted_deliverables": ["Project brief deliverables", "Acceptance criteria"],
                "technical_consequence": "Potential testing, implementation or dependency changes require review.",
                "risks": ["Scope growth or requirement conflict", "Budget and deadline impact is unquantified"],
                "questions": ["Does the client approve this scope change?"],
                "budget_impact": "Cannot be quantified because budget data was not provided.",
                "timeline_impact": "Cannot be quantified because the approved deadline was not provided.",
            })
        return impacts
