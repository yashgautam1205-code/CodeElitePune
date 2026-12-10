import re

from .text_utils import find_phrase
from ..models.schemas import Finding, MissingItem, VagueTerm


VAGUE_TERMS = {
    "modern": ("The request gives a subjective visual-style preference but no concrete design reference.", "Define visual expectations for colours, typography, layout, and references."),
    "simple": ("Simple is subjective and does not describe measurable scope or experience.", "Define which tasks, screens, or workflows must remain straightforward."),
    "easy": ("Easy does not specify which user outcome or usability standard is intended.", "Identify the main user task and measurable usability expectation."),
    "fast": ("A performance goal is given without a target or measurable threshold.", "Specify a target load time or other performance measure."),
    "faster": ("A relative performance improvement is requested without a measurable baseline or target.", "Provide current performance, target performance, and test conditions."),
    "better": ("Better is subjective and does not define an improvement or acceptance criterion.", "Specify which behaviour or quality must improve."),
    "quickly": ("The delivery request has no measurable timeline.", "Provide a target delivery date or acceptable date range."),
    "as soon as possible": ("The deadline is urgent wording rather than a measurable date.", "Provide the latest acceptable delivery date."),
    "asap": ("ASAP is not a measurable or agreed delivery date.", "Provide the latest acceptable launch or delivery date."),
    "attractive": ("Attractiveness is subjective and has no brand or design reference.", "Share design references and the visual qualities that matter."),
    "professional": ("Professional is subjective and may mean different things to different users.", "Clarify the intended visual and communication style."),
    "user-friendly": ("The request does not define users, tasks, or usability expectations.", "Identify the main tasks users must complete and give usability references."),
    "secure": ("Security is mentioned but no standard, risks, or controls are specified.", "Define security requirements, access controls, compliance needs, and threats."),
    "complete": ("Complete is broad and does not define scope boundaries or acceptance criteria.", "Specify included functionality and what counts as complete."),
    "high quality": ("No objective quality standard or acceptance criteria are provided.", "Describe the required quality level and how it will be assessed."),
    "scalable": ("Scalability is mentioned without a workload or growth target.", "Specify expected users, traffic, data growth, and scaling targets."),
    "responsive": ("A responsive behaviour is mentioned without confirming supported devices or breakpoints.", "Confirm target devices, browsers, and layout requirements."),
}


PROJECT_PATTERNS = [
    (r"\b(?:build|create|develop|make|design)\s+(?:an?\s+|my\s+)?existing\s+application\b", "Existing application improvement"),
    (r"\bfood\s+delivery\s+(?:mobile\s+)?application\b", "Food delivery application"),
    (r"\be-?commerce\s+(?:application|app|website|platform|store)\b", "E-commerce application"),
    (r"\b(?:android|ios)\s+(?:mobile\s+)?application\b", "Mobile application"),
    (r"\b(?:mobile\s+)?application\b", "Application"),
    (r"\bfive-page\s+portfolio\s+website\b|\bportfolio\s+website\b", "Portfolio website"),
    (r"\bresponsive\s+company\s+website\b|\bcompany\s+website\b", "Business website"),
    (r"\bmanagement\s+system\b", "Management system"),
    (r"\bsoftware\s+development\b", "Software development project"),
    (r"\b(?:ui/ux|ux/ui|ui|ux)\s+design\b", "UI/UX design project"),
    (r"\blogo\s+design\b|\blogo\b", "Logo design project"),
    (r"\b(?:landing\s+page|website|web\s+site)\b", "Website"),
]


FEATURE_PATTERNS = [
    (r"\bcustomer\s+registration\b", "Customer registration"),
    (r"\brestaurant\s+listings?\b", "Restaurant listings"),
    (r"\bonline\s+payments?\b|\bpayment\s+(?:gateway|integration|processing)\b", "Online payments"),
    (r"\border\s+tracking\b", "Order tracking"),
    (r"\badmin\s+dashboard\b", "Admin dashboard"),
    (r"\battendance\s+(?:tracking|management)\b|\btrack\s+attendance\b", "Attendance tracking"),
    (r"\b(?:examination|exam)\s+results?\b|\bexamination\s+result\s+tracking\b", "Examination result tracking"),
    (r"\bcontact\s+form\b", "Contact form"),
    (r"\bgallery\b", "Gallery"),
    (r"\bblog\b", "Blog"),
    (r"\bcheckout\b", "Checkout"),
    (r"\bpayment(?:s)?\b", "Payment functionality"),
    (r"\bsearch\b", "Search"),
    (r"\bbooking\b", "Booking"),
    (r"\bshopping\s+cart\b", "Shopping cart"),
    (r"\bproduct\s+catalog(?:ue)?\b", "Product catalogue"),
    (r"\bshipping\b", "Shipping"),
    (r"\bdashboard\b", "Dashboard"),
    (r"\blogin\b", "Login"),
]


class RequirementAnalyzer:
    def _add_finding(self, findings: list[Finding], finding_id: str, category: str,
                     statement: str, source: str, text: str, explanation: str,
                     confidence: float = 0.97) -> None:
        start, end = find_phrase(text, source)
        if start == 0 and end == 0:
            return
        if text[start:end].lower() != source.lower():
            return
        findings.append(Finding(
            id=finding_id,
            category=category,
            statement=statement,
            source_quote=text[start:end],
            start_offset=start,
            end_offset=end,
            explanation=explanation,
            confidence=confidence,
        ))

    def analyze(self, text: str) -> tuple[list[Finding], list[Finding], list[MissingItem], list[VagueTerm]]:
        confirmed: list[Finding] = []
        lower = text.lower()

        for pattern, label in PROJECT_PATTERNS:
            match = re.search(pattern, text, re.I)
            if match:
                source = match.group(0)
                self._add_finding(
                    confirmed,
                    "confirmed-project",
                    "Project",
                    f"{label} requested",
                    source,
                    text,
                    "The original request explicitly names this project category.",
                    0.98,
                )
                break

        # Capture numbered page counts without turning word or numeric variants into assumptions.
        page_match = re.search(
            r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|\d+)[\s-]+pages?\b",
            text,
            re.I,
        )
        if page_match:
            page_source = page_match.group(0)
            count_text = page_source.lower().replace("-", " ").replace("page", "").strip()
            word_numbers = {
                "one": "1", "two": "2", "three": "3", "four": "4",
                "five": "5", "six": "6", "seven": "7", "eight": "8",
                "nine": "9", "ten": "10",
            }
            count = count_text
            self._add_finding(
                confirmed, "confirmed-pages", "Scope",
                f"The requested page count is {count} pages.",
                page_source, text,
                "The page count is stated directly in the request.",
                0.99,
            )

        # Named page lists are confirmed only when a page list is explicit.
        named_pages_match = re.search(
            r"\b(?:with\s+)?(Home\s*,\s*About\s*,\s*Services\s+and\s+Contact\s+pages?|Home,\s*About,\s*Services,\s*and\s+Contact)\b",
            text,
            re.I,
        )
        if named_pages_match:
            source = named_pages_match.group(0)
            self._add_finding(
                confirmed, "confirmed-named-pages", "Scope",
                "The named pages are Home, About, Services and Contact.",
                source, text,
                "The request explicitly names these pages.",
                0.99,
            )

        # Context/audience extraction is deliberately limited to explicit "for", "for students", or user terms.
        context_patterns = [
            r"\bfor\s+(?:a\s+|an\s+|my\s+|the\s+)?([^.,;]+)",
            r"\b(?:targeted\s+at|for\s+students?)\s+([^.,;]+)",
        ]
        for pattern in context_patterns:
            context_match = re.search(pattern, text, re.I)
            if context_match:
                if pattern.startswith(r"\b(?:targeted"):
                    source = context_match.group(0)
                    context = context_match.group(1).strip()
                else:
                    source = context_match.group(0).strip()
                    context = context_match.group(1).strip()
                context = re.sub(r"\b(to|and|with)\b.*$", "", context, flags=re.I).strip(" ")
                if len(context) >= 2:
                    self._add_finding(
                        confirmed, "confirmed-audience", "Audience",
                        f"Target audience or context: {context}.",
                        source, text,
                        "The audience or project context is explicitly named.",
                        0.94,
                    )
                    break

        feature_index = 0
        for pattern, label in FEATURE_PATTERNS:
            match = re.search(pattern, text, re.I)
            if match:
                source = match.group(0)
                self._add_finding(
                    confirmed,
                    f"confirmed-feature-{feature_index}",
                    "Feature",
                    f"{label} is explicitly requested.",
                    source,
                    text,
                    "This feature is stated directly in the original request.",
                    0.99,
                )
                feature_index += 1

        # Explicit responsibilities remain confirmed because they describe the source.
        responsibility_match = re.search(
            r"\b(?:the\s+)?client\s+will\s+(?:provide|supply)\b[^.]*",
            text,
            re.I,
        )
        if responsibility_match:
            source = responsibility_match.group(0).strip()
            asset_text = re.sub(r"^the\s+", "", source, flags=re.I)
            self._add_finding(
                confirmed,
                "confirmed-responsibility",
                "Responsibility",
                f"Confirmed responsibility: {asset_text}.",
                source,
                text,
                "The responsibility is assigned explicitly in the request.",
                0.98,
            )

        # Budgets are confirmed only from an actual source amount or range.
        budget_match = re.search(
            r"(?:budget(?:\s+of|\s*:|\s+is)?\s*)?(?:[$€£]\s?\d[\d,.]*(?:\s*(?:-|to)\s*[$€£]?\s?\d[\d,.]*)?)",
            text,
            re.I,
        )
        if budget_match and re.search(r"\b\d", budget_match.group(0)):
            source = budget_match.group(0).strip()
            self._add_finding(
                confirmed,
                "confirmed-budget",
                "Budget",
                f"Budget: {source}.",
                source,
                text,
                "A budget amount or range is stated in the original request.",
                0.99,
            )

        # Specific calendar dates and explicit relative durations.
        deadline_match = re.search(
            r"(?:deliver(?:ed|y)?(?:\s+it)?\s*(?:by|on)?|launch(?:\s+within)?|complete(?:d)?\s*(?:delivery\s*)?(?:by|on)?|due(?:\s+on)?)\s*"
            r"(?:within\s+\w+\s+(?:days|day|weeks|week|months|month|years|year)|"
            r"(?:\d{1,2}\s+[A-Z][a-z]+(?:\s+\d{4})?|[A-Z][a-z]+\s+\d{1,2}(?:,\s*\d{4})?|\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{2,4}))",
            text,
            re.I,
        )
        if deadline_match:
            source = deadline_match.group(0).strip()
            self._add_finding(
                confirmed,
                "confirmed-deadline",
                "Timeline",
                f"Requested delivery: {source}.",
                source,
                text,
                "A delivery deadline or relative launch duration is stated directly.",
                0.99,
            )

        vague_terms = self.detect_vague_terms(text)
        unclear: list[Finding] = []
        seen_offsets: set[tuple[int, int]] = set()
        for vague in vague_terms:
            offset_key = (vague.start_offset, vague.end_offset)
            if offset_key in seen_offsets:
                continue
            seen_offsets.add(offset_key)
            unclear.append(Finding(
                id=f"unclear-{vague.id}",
                category="Ambiguity",
                statement=vague.phrase,
                source_quote=vague.source_quote,
                start_offset=vague.start_offset,
                end_offset=vague.end_offset,
                explanation=vague.explanation,
                confidence=0.92,
            ))

        missing = self.detect_missing(text, confirmed)
        return confirmed, unclear, missing, vague_terms

    def detect_vague_terms(self, text: str) -> list[VagueTerm]:
        results: list[VagueTerm] = []
        phrases = sorted(VAGUE_TERMS, key=len, reverse=True)
        for index, phrase in enumerate(phrases):
            explanation, question = VAGUE_TERMS[phrase]
            pattern = re.compile(rf"\b{re.escape(phrase)}\b", re.I)
            for match in pattern.finditer(text):
                start, end = match.start(), match.end()
                results.append(VagueTerm(
                    id=f"vague-{index}-{start}",
                    phrase=text[start:end],
                    explanation=explanation,
                    why_needed="The wording is not measurable enough to implement or approve reliably.",
                    suggested_question=question,
                    source_quote=text[start:end],
                    start_offset=start,
                    end_offset=end,
                ))
        # A "more secure" request should surface the secure term once, not duplicate the phrase.
        return sorted(results, key=lambda item: item.start_offset)

    def detect_missing(self, text: str, confirmed: list[Finding]) -> list[MissingItem]:
        lower = text.lower()
        missing: list[MissingItem] = []
        confirmed_categories = {item.category for item in confirmed}
        confirmed_ids = {item.id for item in confirmed}

        def add(item_id: str, category: str, statement: str, reason: str, priority: str = "P1") -> None:
            if item_id not in {item.id for item in missing}:
                missing.append(MissingItem(
                    id=item_id,
                    category=category,
                    statement=statement,
                    reason=reason,
                    priority=priority,
                ))

        is_web = bool(re.search(r"\b(?:website|web site|landing page|portfolio|company)\b", lower))
        is_app = bool(re.search(r"\b(?:application|app|platform|mobile|dashboard|system)\b", lower))
        is_ecommerce = bool(re.search(r"\be-?commerce\b", lower))
        is_design = bool(re.search(r"\b(?:logo|brand identity|ui/ux|ux/ui|design)\b", lower))

        if is_web and "confirmed-pages" not in confirmed_ids:
            add("missing-page-count", "Scope", "Page count - To be confirmed", "The request does not specify the number of pages.", "P1")

        if not re.search(r"\b(?:for\s+(?:a\s+|an\s+|my\s+|the\s+)?[\w-]+|for\s+students?|targeted\s+at)\b", lower):
            add("missing-audience", "Audience", "Target audience - To be confirmed", "The intended users or audience are not identified.", "P1")

        explicit_feature_count = sum(1 for item in confirmed if item.category == "Feature")
        if not explicit_feature_count:
            add("missing-features", "Scope", "Required features - To be confirmed", "Core functional requirements are not fully specified.", "P1")

        if "confirmed-deadline" not in confirmed_ids:
            add("missing-deadline", "Timeline", "Exact deadline - To be confirmed", "No explicit, measurable delivery date is available.", "P1")

        if "confirmed-budget" not in confirmed_ids:
            add("missing-budget", "Budget", "Budget - To be confirmed", "No budget or budget range is specified.", "P1")

        if "confirmed-responsibility" not in confirmed_ids:
            add("missing-content", "Content", "Content and image responsibilities - To be confirmed", "The request does not say who will provide content and images.", "P2")

        if is_web:
            add("missing-hosting", "Technical", "Hosting and deployment - To be confirmed", "Hosting and deployment responsibilities are not specified.", "P2")

        if is_ecommerce:
            if not re.search(r"\bpayment(?:s| gateway| integration| processing)?\b", lower):
                add("missing-payment", "Scope", "Payment requirements - To be confirmed", "Payment processing requirements are not specified.", "P1")
            if not re.search(r"\bproduct\s+catalog(?:ue)?\b", lower):
                add("missing-catalogue", "Scope", "Product catalogue - To be confirmed", "Product catalogue structure and source are not specified.", "P1")
            if not re.search(r"\bshipping\b", lower):
                add("missing-shipping", "Operations", "Shipping arrangements - To be confirmed", "Shipping methods and fulfilment responsibilities are not specified.", "P1")

        if is_app:
            add("missing-integrations", "Technical", "Required integrations - To be confirmed", "External systems or integrations are not specified.", "P2")

        if is_design:
            add("missing-branding", "Design", "Brand name and visual references - To be confirmed", "Brand identity details and design references are not specified.", "P2")
            add("missing-formats", "Delivery", "Required deliverable formats - To be confirmed", "Final logo or design file formats are not specified.", "P3")

        add("missing-branding", "Design", "Branding assets and design references - To be confirmed", "No branding assets or design references are confirmed.", "P2")
        add("missing-acceptance", "Quality", "Acceptance criteria - To be confirmed", "No objective approval or acceptance criteria are specified.", "P1")

        if is_web or is_app or is_design:
            add("missing-revisions", "Delivery", "Revision limits - To be confirmed", "Revision count and change-request boundaries are not specified.", "P3")

        return missing
