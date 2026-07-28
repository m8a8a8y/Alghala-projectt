from __future__ import annotations

import csv
import json
import os
import re
from collections import Counter, defaultdict
from datetime import datetime
from difflib import SequenceMatcher
from io import BytesIO
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from openpyxl import load_workbook
from pptx import Presentation

from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
SNAPSHOT_DIR = DATA_DIR / "snapshots"
LATEST_SNAPSHOT = SNAPSHOT_DIR / "latest.json"
LOCAL_ENV_FILE = ROOT / ".env"
GROQ_CHAT_COMPLETIONS_URL = "https://api.groq.com/openai/v1/chat/completions"
DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"

LABEL_ALIASES = {
    "critical milestones": "critical_milestones",
    "milestones": "critical_milestones",
    "start date": "start_date",
    "finish date": "finish_date",
    "revised dates": "revised_dates",
    "revised date": "revised_dates",
    "rag status": "rag_status",
    "overall rag": "rag_status",
    "status": "status",
    "last week updates": "last_week_updates",
    "updates last week": "last_week_updates",
    "activities planned in the next 2 weeks": "next_two_weeks",
    "next 2 weeks": "next_two_weeks",
    "issues & risks": "issues_risks",
    "issues risks": "issues_risks",
    "issues and risks": "issues_risks",
    "issues": "issues_risks",
    "risks": "issues_risks",
    "support required": "support_required",
    "go-live": "go_live",
    "golive": "go_live",
    "use case": "use_case",
}

RISK_COLORS = {
    "GCP Dependency": "#ef4444",
    "Cybersecurity": "#ff8a00",
    "Vendor / Partner": "#f2a93b",
    "SAP Dependency": "#5b8def",
    "Adoption / Change": "#11a6aa",
    "Timeline / Delivery": "#7f56f9",
}

CONTRACT_FIELD_ALIASES = {
    "use_case": ["use case", "usecase", "project", "initiative"],
    "vendor": ["vendor", "partner", "supplier"],
    "status": ["contract status", "status", "contract stage", "stage"],
    "approvals": ["approvals", "approval", "approval status"],
    "next_step": ["next step", "next action", "remarks", "comment"],
}

BUSINESS_FUNCTION_ORDER = ["Front Office", "Middle Office", "Back Office"]
LOGICAL_GROUP_ORDER = [
    "Shipping",
    "Trading & Analytics",
    "HR",
    "Procurement",
    "Legal",
    "Finance",
    "Operations",
    "IT",
]
DELIVERY_MODEL_ORDER = ["In-house", "Hybrid", "Vendor-led"]
KNOWN_PARTNERS = [
    "Xebia",
    "EY",
    "SAP",
    "Microsoft",
    "Avathon",
    "Palantir",
]
QUARTER_ORDER = ["Q1", "Q2", "Q3", "Q4"]


def normalize_text(value: object) -> str:
    text = str(value or "").strip()
    text = re.sub(r"\s+", " ", text)
    return text


def normalize_key(value: object) -> str:
    text = normalize_text(value).lower()
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return text.strip()


def load_local_env() -> None:
    if not LOCAL_ENV_FILE.exists():
        return

    for line in LOCAL_ENV_FILE.read_text(encoding="utf-8").splitlines():
        cleaned = line.strip()
        if not cleaned or cleaned.startswith("#") or "=" not in cleaned:
            continue
        key, value = cleaned.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


load_local_env()


def slugify(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")


def list_from_text(value: str) -> list[str]:
    chunks = re.split(r"(?:\r?\n|;|\u2022|- )+", value)
    cleaned = [normalize_text(chunk) for chunk in chunks if normalize_text(chunk)]
    return cleaned[:6]


def title_case_or_default(value: str, default: str) -> str:
    cleaned = normalize_text(value)
    return cleaned if cleaned else default


def infer_logical_group(text: str) -> str:
    lowered = normalize_key(text)
    keyword_map = {
        "Shipping": ["shipping", "vessel", "cargo", "port", "eta", "terminal", "marine"],
        "Trading & Analytics": ["trading", "analytics", "signal", "pricing", "forecast", "portfolio", "desk", "market"],
        "HR": ["hr", "onboarding", "talent", "employee", "people", "learning"],
        "Procurement": ["procurement", "sourcing", "supplier", "vendor", "buying"],
        "Legal": ["legal", "contract", "nda", "clause", "redline"],
        "Finance": ["finance", "invoice", "cash flow", "close", "treasury", "billing"],
        "Operations": ["operations", "ops", "control tower", "incident", "service", "workflow"],
        "IT": ["it", "platform", "service automation", "knowledge search", "data platform", "infrastructure"],
    }
    for group, keywords in keyword_map.items():
        if any(keyword in lowered for keyword in keywords):
            return group
    return "Operations"


def infer_business_function(logical_group: str) -> str:
    if logical_group == "Shipping":
        return "Front Office"
    if logical_group in {"Trading & Analytics", "Operations"}:
        return "Middle Office"
    return "Back Office"


def infer_delivery_model(text: str) -> str:
    lowered = normalize_key(text)
    if any(token in lowered for token in ["vendor-led", "vendor led", "external", "outsourced", "partner-led", "consulting"]):
        return "Vendor-led"
    if any(token in lowered for token in ["hybrid", "co-delivery", "joint", "shared", "internal and vendor"]):
        return "Hybrid"
    if any(token in lowered for token in ["xebia", "ey", "sap", "microsoft", "avathon", "palantir"]):
        return "Hybrid"
    return "In-house"


def infer_partner(text: str) -> str:
    lowered = normalize_key(text)
    for partner in KNOWN_PARTNERS:
        if normalize_key(partner) in lowered:
            return partner
    if any(token in lowered for token in ["internal", "in-house", "house team"]):
        return "Internal"
    return "Unknown Partner"


def quarter_sort_key(quarter: str) -> tuple[int, int]:
    match = re.search(r"(Q[1-4])\s*(20\d{2})", quarter.upper())
    if not match:
        return (9999, 9)
    return (int(match.group(2)), int(match.group(1)[1]))


def groq_api_key() -> str:
    return normalize_text(os.environ.get("GROQ_API_KEY"))


def groq_model() -> str:
    return normalize_text(os.environ.get("GROQ_MODEL")) or DEFAULT_GROQ_MODEL


def is_groq_configured() -> bool:
    return bool(groq_api_key())


def extract_quarter(text: str) -> str:
    match = re.search(r"\bQ[1-4]\s*20\d{2}\b", text, re.IGNORECASE)
    if match:
        return match.group(0).upper().replace(" ", " ")

    month_match = re.search(
        r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+20\d{2}\b",
        text,
        re.IGNORECASE,
    )
    if not month_match:
        return "TBD"

    token = month_match.group(0)
    month_token, year_token = token.split()
    month_abbrev = month_token[:3].title()
    dt = datetime.strptime(f"{month_abbrev} {year_token}", "%b %Y")
    quarter = ((dt.month - 1) // 3) + 1
    return f"Q{quarter} {dt.year}"


def risk_level_from_text(rag_status: str, issues_text: str, status_text: str) -> str:
    combined = f"{rag_status} {issues_text} {status_text}".lower()
    if "red" in combined or any(word in combined for word in ["critical", "delay", "blocked", "pending approval", "escalat"]):
        return "High"
    if "amber" in combined or any(word in combined for word in ["risk", "issue", "pending", "review"]):
        return "Medium"
    return "Low"


def progress_from_text(text: str) -> int:
    match = re.search(r"(\d{1,3})\s*%", text)
    if match:
        return max(0, min(100, int(match.group(1))))

    lowered = text.lower()
    if any(word in lowered for word in ["completed", "done", "live", "deployed"]):
        return 100
    if any(word in lowered for word in ["uat", "testing", "integration", "configuration", "build"]):
        return 70
    if any(word in lowered for word in ["planning", "design", "kickoff"]):
        return 40
    if any(word in lowered for word in ["pending", "not started", "awaiting"]):
        return 15
    return 50


def choose_title(lines: list[str]) -> str | None:
    banned_prefixes = {
        "critical milestones",
        "start date",
        "finish date",
        "revised dates",
        "rag status",
        "last week updates",
        "activities planned in the next 2 weeks",
        "issues",
        "support required",
        "executive summary",
        "ai pmo",
    }
    for line in lines[:8]:
        lowered = normalize_key(line)
        if not lowered:
            continue
        if lowered in banned_prefixes:
            continue
        if len(line) > 90:
            continue
        if sum(ch.isalpha() for ch in line) < 4:
            continue
        return line
    return None


def extract_sections(lines: list[str]) -> dict:
    sections: dict[str, list[str]] = {}
    current_key = "notes"

    for raw_line in lines:
        line = normalize_text(raw_line)
        if not line:
            continue

        lowered = normalize_key(line.split(":", 1)[0])
        label_key = LABEL_ALIASES.get(lowered)

        if label_key:
            current_key = label_key
            after_colon = line.split(":", 1)[1].strip() if ":" in line else ""
            if after_colon:
                sections.setdefault(current_key, []).append(after_colon)
            continue

        matched_alias = None
        for alias, key in LABEL_ALIASES.items():
            if normalize_key(line).startswith(alias):
                matched_alias = key
                current_key = key
                remainder = line[len(alias):].lstrip(" :.-")
                if remainder:
                    sections.setdefault(current_key, []).append(remainder)
                break
        if matched_alias:
            continue

        sections.setdefault(current_key, []).append(line)

    return sections


def parse_use_case_slide(slide_index: int, lines: list[str]) -> dict | None:
    title = choose_title(lines)
    sections = extract_sections(lines)
    combined_text = " ".join(lines).lower()

    has_relevant_fields = any(
        key in sections
        for key in ("last_week_updates", "issues_risks", "next_two_weeks", "rag_status", "critical_milestones")
    )
    if not title or not has_relevant_fields:
        return None

    last_week = " ".join(sections.get("last_week_updates", []))
    next_steps = " ".join(sections.get("next_two_weeks", []))
    issues_text = " ".join(sections.get("issues_risks", []))
    milestones_text = " ".join(sections.get("critical_milestones", []))
    rag_status = title_case_or_default(" ".join(sections.get("rag_status", [])), "TBD")
    go_live = extract_quarter(" ".join(sections.get("revised_dates", []) + sections.get("finish_date", []) + sections.get("notes", [])))
    start_quarter = extract_quarter(" ".join(sections.get("start_date", []) + sections.get("notes", [])))
    status_summary = " ".join([text for text in [last_week, next_steps] if text]) or milestones_text or "Weekly update extracted from tracker."
    risk = risk_level_from_text(rag_status, issues_text, status_summary)
    logical_group = infer_logical_group(" ".join([title, combined_text]))
    business_function = infer_business_function(logical_group)
    delivery_model = infer_delivery_model(" ".join([title, combined_text]))
    partner = infer_partner(" ".join([title, combined_text]))

    return {
        "id": slide_index,
        "name": title,
        "status": normalize_text(status_summary),
        "risk": risk,
        "goLive": go_live,
        "startQuarter": start_quarter,
        "lastUpdate": normalize_text(last_week or milestones_text or next_steps or "No update captured"),
        "ragStatus": rag_status,
        "issues": list_from_text(issues_text),
        "supportRequired": normalize_text(" ".join(sections.get("support_required", [])) or "No support request captured."),
        "criticalMilestones": list_from_text(milestones_text),
        "businessFunction": business_function,
        "logicalGroup": logical_group,
        "deliveryModel": delivery_model,
        "partner": partner,
        "rawText": combined_text,
    }


def extract_slide_lines(presentation: Presentation) -> tuple[list[dict], list[str]]:
    use_cases: list[dict] = []
    enabler_lines: list[str] = []

    for slide_index, slide in enumerate(presentation.slides, start=1):
        lines: list[str] = []
        for shape in slide.shapes:
            if hasattr(shape, "text") and normalize_text(shape.text):
                for paragraph in shape.text.splitlines():
                    cleaned = normalize_text(paragraph)
                    if cleaned:
                        lines.append(cleaned)
            if getattr(shape, "has_table", False):
                for row in shape.table.rows:
                    row_values = [normalize_text(cell.text) for cell in row.cells if normalize_text(cell.text)]
                    if row_values:
                        lines.append(" | ".join(row_values))

        use_case = parse_use_case_slide(slide_index, lines)
        if use_case:
            use_cases.append(use_case)

        joined = " ".join(lines).lower()
        if any(token in joined for token in ["it enabler", "gcp", "sap cca", "sso", "infrastructure", "data platform"]):
            enabler_lines.extend(lines)

    return use_cases, enabler_lines


def parse_weekly_tracker(file_bytes: bytes) -> tuple[list[dict], list[dict]]:
    presentation = Presentation(BytesIO(file_bytes))
    use_cases, enabler_lines = extract_slide_lines(presentation)
    enablers = extract_enablers(enabler_lines)
    return use_cases, enablers


def find_header_row(sheet) -> tuple[int | None, dict | None]:
    for row_idx, row in enumerate(sheet.iter_rows(values_only=True), start=1):
        normalized = [normalize_key(cell) for cell in row]
        if not any(normalized):
            continue

        mapping = {}
        for target, aliases in CONTRACT_FIELD_ALIASES.items():
            for col_idx, header in enumerate(normalized):
                if header in aliases:
                    mapping[target] = col_idx
                    break

        if "vendor" in mapping and "status" in mapping:
            return row_idx, mapping

    return None, None


def parse_contract_csv(file_bytes: bytes) -> list[dict]:
    text = file_bytes.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(text.splitlines())
    contracts: list[dict] = []

    for row in reader:
        normalized = {normalize_key(key): normalize_text(value) for key, value in row.items() if key is not None}
        partner = ""
        for alias in CONTRACT_FIELD_ALIASES["vendor"]:
            partner = normalized.get(alias, "")
            if partner:
                break

        status = ""
        for alias in CONTRACT_FIELD_ALIASES["status"]:
            status = normalized.get(alias, "")
            if status:
                break

        if not partner and not status:
            continue

        use_case = ""
        for alias in CONTRACT_FIELD_ALIASES["use_case"]:
            use_case = normalized.get(alias, "")
            if use_case:
                break

        approvals = ""
        for alias in CONTRACT_FIELD_ALIASES["approvals"]:
            approvals = normalized.get(alias, "")
            if approvals:
                break

        next_step = ""
        for alias in CONTRACT_FIELD_ALIASES["next_step"]:
            next_step = normalized.get(alias, "")
            if next_step:
                break

        contracts.append(
            {
                "partner": partner or "Unknown Partner",
                "useCase": use_case or "Unmapped",
                "status": status or "Unknown",
                "approvals": approvals or "Not captured",
                "nextStep": next_step or "No next step captured",
            }
        )

    return contracts


def parse_contract_tracker(file_bytes: bytes, filename: str = "") -> list[dict]:
    if filename.lower().endswith(".csv"):
        return parse_contract_csv(file_bytes)

    try:
        workbook = load_workbook(BytesIO(file_bytes), data_only=True)
    except Exception:
        return parse_contract_csv(file_bytes)

    contracts: list[dict] = []

    for sheet in workbook.worksheets:
        header_row, mapping = find_header_row(sheet)
        if not mapping:
            continue

        for row in sheet.iter_rows(min_row=header_row + 1, values_only=True):
            vendor = normalize_text(row[mapping["vendor"]]) if mapping.get("vendor") is not None else ""
            status = normalize_text(row[mapping["status"]]) if mapping.get("status") is not None else ""
            if not vendor and not status:
                continue

            use_case = normalize_text(row[mapping["use_case"]]) if mapping.get("use_case") is not None else ""
            approvals = normalize_text(row[mapping["approvals"]]) if mapping.get("approvals") is not None else "Not captured"
            next_step = normalize_text(row[mapping["next_step"]]) if mapping.get("next_step") is not None else "No next step captured"
            contracts.append(
                {
                    "partner": vendor or "Unknown Partner",
                    "useCase": use_case or "Unmapped",
                    "status": status or "Unknown",
                    "approvals": approvals,
                    "nextStep": next_step,
                }
            )

    return contracts


def extract_enablers(lines: list[str]) -> list[dict]:
    candidates = [
        "GCP Landing Zone",
        "SAP CCA (GCP)",
        "SSO Integration",
        "Infrastructure",
        "Data Platform",
    ]

    extracted: list[dict] = []
    joined = "\n".join(lines)

    for name in candidates:
        name_key = normalize_key(name)
        relevant_lines = [line for line in lines if name_key in normalize_key(line)]

        if not relevant_lines and name_key not in normalize_key(joined):
            continue

        if relevant_lines:
            cleaned_snippets = []
            for l in relevant_lines:
                text_part = l
                if ":" in l:
                    text_part = l.split(":", 1)[1].strip()
                if text_part and normalize_key(text_part) != name_key:
                    cleaned_snippets.append(text_part)
            current_state = " ".join(cleaned_snippets) if cleaned_snippets else " ".join(relevant_lines)
        else:
            current_state = f"{name} status extracted from weekly tracker."

        # Check for explicit percentage in source
        match_pct = re.search(r"(\d{1,3})\s*%", current_state)
        explicit_progress = int(match_pct.group(1)) if match_pct else None

        # Grounded status inference
        lowered = current_state.lower()
        if any(w in lowered for w in ["delay", "delayed", "blocked", "behind"]):
            status_label = "Delayed"
        elif any(w in lowered for w in ["risk", "issue", "attention", "pending"]):
            status_label = "At Risk"
        elif any(w in lowered for w in ["completed", "done", "deployed", "live", "finished"]):
            status_label = "Completed"
        elif any(w in lowered for w in ["on track", "progress", "ongoing", "in progress", "ready", "building", "setup", "configured"]):
            status_label = "On Track"
        else:
            status_label = "TBD"

        extracted.append({
            "label": name,
            "currentState": normalize_text(current_state),
            "status": status_label,
            "progress": explicit_progress,
        })

    if not extracted:
        extracted = [
            {
                "label": "GCP Landing Zone",
                "currentState": "No dedicated GCP Landing Zone update captured in the weekly tracker.",
                "status": "TBD",
                "progress": None,
            },
            {
                "label": "SAP CCA (GCP)",
                "currentState": "No dedicated SAP CCA update captured in the weekly tracker.",
                "status": "TBD",
                "progress": None,
            },
        ]

    return extracted



def _count_by_key(use_cases: list[dict], field: str, order: list[str], colors: list[str]) -> list[dict]:
    counter: Counter[str] = Counter()
    for item in use_cases:
        value = normalize_text(item.get(field, "")) or "Unassigned"
        counter[value] += 1

    results: list[dict] = []
    palette = colors or ["#315efb"]
    for index, label in enumerate(order):
        results.append({"label": label, "count": counter.get(label, 0), "color": palette[index % len(palette)]})

    for label, count in counter.items():
        if label not in order:
            results.append({"label": label, "count": count, "color": "#94a3b8"})

    return results


def estimate_go_live_quarter(item: dict) -> dict:
    raw_text = item.get("rawText", "").lower()
    milestones = item.get("criticalMilestones", [])
    status = item.get("status", "")
    last_update = item.get("lastUpdate", "")
    issues = item.get("issues", [])
    support = item.get("supportRequired", "")
    rag = str(item.get("ragStatus", "")).lower()

    combined = f"{item.get('name', '')} {status} {last_update} {' '.join(milestones)} {' '.join(issues)} {support} {raw_text}".lower()

    quarter_match = re.search(r"\bq([1-4])\b", combined)
    month_match = re.search(r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b", combined)

    extracted_q = None
    if quarter_match:
        extracted_q = f"Q{quarter_match.group(1)}"
    elif month_match:
        m = month_match.group(1)[:3].title()
        try:
            month_num = datetime.strptime(m, "%b").month
            q_num = ((month_num - 1) // 3) + 1
            extracted_q = f"Q{q_num}"
        except ValueError:
            extracted_q = None

    has_uat = any(k in combined for k in ["uat", "user acceptance", "go-live prep", "go/no-go", "deployment", "final testing"])
    has_dev = any(k in combined for k in ["development", "build", "config", "implementation", "in progress"])
    has_blocker = "red" in rag or any(k in combined for k in ["pending gcp", "blocked", "awaiting approval", "critical delay", "pending nda"])

    detailed_reasoning = []
    if has_uat:
        detailed_reasoning.append("System is in UAT / final testing phase indicating advanced implementation progress.")
    elif has_dev:
        detailed_reasoning.append("Core implementation and configuration activities are currently in progress.")
    else:
        detailed_reasoning.append("Project is in initial scoping, design, or kickoff phase.")

    if has_blocker:
        detailed_reasoning.append("Critical dependencies or open risks are present (e.g., infrastructure or approval delays).")
    else:
        detailed_reasoning.append("No critical blockers or severe escalation risks currently reported.")

    if milestones:
        detailed_reasoning.append(f"Key tracked milestone: {milestones[0]}")
    else:
        detailed_reasoning.append("Milestone breakdown pending final schedule confirmation.")

    if extracted_q and extracted_q in ["Q1", "Q2", "Q3", "Q4"]:
        if has_blocker:
            estimated_quarter = extracted_q
            confidence = "Medium"
            justification = f"Targeting {extracted_q} based on milestone timeline, pending resolution of open blockers."
        else:
            estimated_quarter = extracted_q
            confidence = "High" if (has_uat or has_dev) else "Medium"
            justification = f"Targeting {extracted_q} based on steady execution progress and milestone schedule."
    else:
        if has_uat and not has_blocker:
            estimated_quarter = "Q3"
            confidence = "Medium"
            justification = "Assigned Q3 based on active UAT and deployment readiness."
        elif has_dev and not has_blocker:
            estimated_quarter = "Q4"
            confidence = "Medium"
            justification = "Assigned Q4 based on ongoing implementation progress."
        else:
            estimated_quarter = "TBD"
            confidence = "Low"
            justification = "Assigned TBD due to pending infrastructure, approvals, or insufficient timeline details."

    return {
        "quarter": estimated_quarter,
        "confidence": confidence,
        "justification": justification,
        "detailedReasoning": detailed_reasoning,
    }


def build_key_partners(contracts: list[dict]) -> list[dict]:
    partner_groups = defaultdict(list)

    for c in contracts:
        partner = normalize_text(c.get("partner"))
        if not partner or partner.lower() in ["unknown partner", "unknown", "none", "n/a", "-", "internal"]:
            continue
        partner_groups[partner].append(c)

    aggregated = []
    for partner_name, partner_contracts in partner_groups.items():
        use_cases = []
        seen_uc = set()
        for c in partner_contracts:
            uc = normalize_text(c.get("useCase", "Unmapped"))
            if uc and uc.lower() not in seen_uc:
                seen_uc.add(uc.lower())
                use_cases.append(uc)

        count = len(use_cases) if use_cases else len(partner_contracts)
        use_cases_str = " | ".join(use_cases) if use_cases else "Unmapped Use Case"

        statuses = [normalize_text(c.get("status", "Unknown")) for c in partner_contracts if normalize_text(c.get("status"))]
        stat_lower = " ".join(statuses).lower()
        if any(term in stat_lower for term in ["progress", "review", "draft", "negotiation", "pending"]):
            overall_status = "In Progress"
        elif any(term in stat_lower for term in ["signed", "executed", "approved"]):
            overall_status = "Signed"
        elif statuses:
            overall_status = statuses[0]
        else:
            overall_status = "In Progress"

        next_steps = [
            normalize_text(c.get("nextStep"))
            for c in partner_contracts
            if normalize_text(c.get("nextStep")) and normalize_text(c.get("nextStep")).lower() not in ["none", "no next step captured", "n/a", "-"]
        ]
        if next_steps:
            critical_steps = [
                s for s in next_steps
                if any(w in s.lower() for w in ["commercial", "business", "approval", "sign", "legal", "pending"])
            ]
            next_action = max(critical_steps, key=len) if critical_steps else next_steps[0]
        else:
            next_action = "Complete pending commercial and business approvals"

        aggregated.append({
            "partner": partner_name,
            "count": count,
            "activeUseCasesLabel": f"{count} Active Use Case{'s' if count != 1 else ''}",
            "useCases": use_cases,
            "useCasesText": use_cases_str,
            "overallStatus": overall_status,
            "status": overall_status,
            "nextStep": next_action,
        })

    return aggregated



def build_use_case_risks(use_cases: list[dict]) -> list[dict]:
    risks = []
    for uc in use_cases:
        issues = uc.get("issues", [])
        issues_text = " ".join(issues).strip() if issues else ""
        if not issues_text or issues_text.lower() in ["none", "no risk", "no risks", "no issues", "n/a", "no risk reported."]:
            risk_desc = "No risk reported."
            risk_level = "Low"
            rag_badge = "Green"
            status_impact = "On track with no active blockers reported."
        else:
            risk_desc = issues_text
            risk_level = uc.get("risk", "Medium")
            rag_lower = str(uc.get("ragStatus", "")).lower()
            if "red" in rag_lower or risk_level == "High":
                rag_badge = "Red"
            elif "amber" in rag_lower or risk_level == "Medium":
                rag_badge = "Amber"
            else:
                rag_badge = "Green"
            status_impact = uc.get("status", "Under active review")

        risks.append({
            "useCase": uc["name"],
            "risk": risk_desc,
            "riskLevel": risk_level,
            "ragBadge": rag_badge,
            "statusImpact": status_impact,
        })
    return risks


def build_support_required(use_cases: list[dict]) -> dict:
    items = []
    grouped = defaultdict(list)

    for uc in use_cases:
        supp = normalize_text(uc.get("supportRequired", ""))
        if not supp or supp.lower() in ["no support request captured.", "none", "n/a", "no support required"]:
            supp_text = "No support required"
            category = "Self-Sufficient / On Track"
        else:
            supp_text = supp
            supp_lower = supp.lower()
            if any(w in supp_lower for w in ["gcp", "cloud", "infrastructure", "landing zone", "sso", "security", "data"]):
                category = "Cloud & Infrastructure Enablement"
            elif any(w in supp_lower for w in ["ai lead", "architecture", "steering", "validation", "governance", "approval"]):
                category = "Executive & Architectural Alignment"
            elif any(w in supp_lower for w in ["vendor", "contract", "legal", "procurement", "nda", "sow"]):
                category = "Procurement & Commercial Approval"
            elif any(w in supp_lower for w in ["business", "feedback", "uat", "training", "adoption"]):
                category = "Business & Functional Readiness"
            else:
                category = "General Project Support"

        items.append({
            "useCase": uc["name"],
            "support": supp_text,
            "category": category,
        })
        grouped[category].append({
            "useCase": uc["name"],
            "support": supp_text,
        })

    groups = []
    for cat, list_uc in grouped.items():
        groups.append({
            "category": cat,
            "count": len(list_uc),
            "items": list_uc,
        })

    return {
        "items": items,
        "groups": groups,
    }


def build_project_analytics(use_cases: list[dict]) -> dict:
    business_functions = _count_by_key(
        use_cases,
        "businessFunction",
        BUSINESS_FUNCTION_ORDER,
        ["#315efb", "#f2a93b", "#18a871"],
    )
    logical_groups = _count_by_key(
        use_cases,
        "logicalGroup",
        LOGICAL_GROUP_ORDER,
        ["#5b8def", "#18a871", "#f2a93b", "#ef4b5e", "#7f56f9", "#0ea5e9", "#14b8a6", "#f97316"],
    )
    delivery_models = _count_by_key(
        use_cases,
        "deliveryModel",
        DELIVERY_MODEL_ORDER,
        ["#315efb", "#7f56f9", "#f2a93b"],
    )

    roadmap_columns = ["Q1", "Q2", "Q3", "Q4", "TBD"]
    roadmap_by_col = {col: [] for col in roadmap_columns}

    for item in use_cases:
        estimation = estimate_go_live_quarter(item)
        target_col = estimation["quarter"] if estimation["quarter"] in roadmap_columns else "TBD"
        rag = str(item.get("ragStatus", "Amber")).strip()
        if not rag or rag.lower() == "tbd":
            rag = "Amber"

        card = {
            "name": item.get("name", "Unnamed Project"),
            "estimatedQuarter": target_col,
            "confidence": estimation["confidence"],
            "justification": estimation["justification"],
            "detailedReasoning": estimation["detailedReasoning"],
            "ragStatus": rag,
            "businessFunction": item.get("businessFunction", "Back Office"),
            "logicalGroup": item.get("logicalGroup", "Operations"),
            "deliveryModel": item.get("deliveryModel", "In-house"),
            "partner": item.get("partner", "Unknown Partner"),
            "status": item.get("status", ""),
            "lastUpdate": item.get("lastUpdate", ""),
            "issues": item.get("issues", []),
            "supportRequired": item.get("supportRequired", ""),
            "criticalMilestones": item.get("criticalMilestones", []),
        }
        roadmap_by_col[target_col].append(card)

    roadmap = []
    for col in roadmap_columns:
        roadmap.append({
            "quarter": col,
            "count": len(roadmap_by_col[col]),
            "items": sorted(roadmap_by_col[col], key=lambda x: x["name"]),
        })

    return {
        "businessFunctions": business_functions,
        "logicalGroups": logical_groups,
        "deliveryModels": delivery_models,
        "keyPartners": [],
        "roadmap": roadmap,
    }


def match_contracts_to_use_cases(use_cases: list[dict], contracts: list[dict]) -> None:
    names = {normalize_key(item["name"]): item for item in use_cases}
    for contract in contracts:
        use_case_name = normalize_key(contract.get("useCase"))
        if use_case_name in names:
            continue

        best_name = None
        best_score = 0.0
        for candidate in names:
            score = SequenceMatcher(None, use_case_name, candidate).ratio()
            if score > best_score:
                best_name = candidate
                best_score = score

        if best_name and best_score >= 0.62:
            contract["useCase"] = names[best_name]["name"]


def categorize_risks(use_cases: list[dict], contracts: list[dict]) -> list[dict]:
    counter: Counter[str] = Counter()
    for use_case in use_cases:
        risk_text = f"{use_case.get('status', '')} {' '.join(use_case.get('issues', []))}".lower()
        if any(token in risk_text for token in ["gcp", "cloud", "landing zone"]):
            counter["GCP Dependency"] += 1
        if any(token in risk_text for token in ["cyber", "security", "sso"]):
            counter["Cybersecurity"] += 1
        if any(token in risk_text for token in ["sap", "cca", "erp"]):
            counter["SAP Dependency"] += 1
        if any(token in risk_text for token in ["adoption", "change", "training", "user"]):
            counter["Adoption / Change"] += 1
        if any(token in risk_text for token in ["delay", "timeline", "late", "revised"]):
            counter["Timeline / Delivery"] += 1

    for contract in contracts:
        contract_text = f"{contract.get('status', '')} {contract.get('approvals', '')} {contract.get('nextStep', '')}".lower()
        if any(token in contract_text for token in ["legal", "vendor", "partner", "nda", "signature"]):
            counter["Vendor / Partner"] += 1

    if not counter:
        counter["Timeline / Delivery"] = max(1, len(use_cases) // 3 or 1)

    return [
        {"label": label, "count": count, "color": RISK_COLORS.get(label, "#315efb")}
        for label, count in counter.most_common()
    ]


def compute_kpis(use_cases: list[dict], contracts: list[dict], changes: list[dict], previous_snapshot: dict | None) -> list[dict]:
    total = len(use_cases)

    on_track = sum(
        1 for item in use_cases
        if str(item.get("ragStatus", "")).lower() in ["green", "low"]
        or not any(token in item.get("status", "").lower() for token in ["delay", "blocked", "red", "critical"])
    )

    at_risk = sum(
        1 for item in use_cases
        if item.get("risk") in ["High", "Medium"]
        or str(item.get("ragStatus", "")).lower() in ["red", "amber", "high", "medium"]
        or any(token in item.get("status", "").lower() for token in ["delay", "blocked", "pending", "late"])
    )

    go_live_count = sum(1 for item in use_cases if item.get("goLive") not in ["TBD", "Not Set", "", None])

    key_partners_count = len(build_key_partners(contracts)) if contracts else sum(
        1 for item in use_cases if item.get("partner") and item.get("partner") not in ["Internal", "Unknown Partner"]
    )

    previous_counts = (previous_snapshot or {}).get("counts", {})
    metrics = [
        ("Total Use Cases", total, "Total", "#2563eb"),
        ("On Track", on_track, "On Track", "#0d9488"),
        ("At Risk", at_risk, "At Risk", "#d97706"),
        ("Go-Live This Quarter", go_live_count, "Launch", "#7c3aed"),
        ("Active Partners", key_partners_count, "Partners", "#0284c7"),
    ]

    results = []
    for label, value, short_label, color in metrics:
        previous_value = previous_counts.get(label, value)
        delta = value - previous_value
        if delta > 0:
            delta_text = f"+{delta} vs last snapshot"
            trend = "positive"
        elif delta < 0:
            delta_text = f"{delta} vs last snapshot"
            trend = "negative"
        else:
            delta_text = "No change"
            trend = "neutral"
        results.append(
            {
                "label": label,
                "value": value,
                "delta": delta_text,
                "trend": trend,
                "color": color,
                "shortLabel": short_label,
            }
        )
    return results



def build_changes(use_cases: list[dict], contracts: list[dict], previous_snapshot: dict | None) -> list[dict]:
    if not previous_snapshot:
        return [
            {
                "useCase": item["name"],
                "detail": "New use case loaded into the weekly dashboard.",
                "type": "New Snapshot",
            }
            for item in use_cases[:5]
        ]

    previous_use_cases = {normalize_key(item["name"]): item for item in previous_snapshot.get("useCases", [])}
    previous_contracts = {(normalize_key(item["partner"]), normalize_key(item["useCase"])): item for item in previous_snapshot.get("contracts", [])}

    changes: list[dict] = []
    for use_case in use_cases:
        key = normalize_key(use_case["name"])
        previous = previous_use_cases.get(key)
        if not previous:
            changes.append({"useCase": use_case["name"], "detail": "New use case added to this week's tracker.", "type": "New Use Case"})
            continue

        if normalize_text(previous.get("status")) != normalize_text(use_case.get("status")):
            changes.append({"useCase": use_case["name"], "detail": use_case["lastUpdate"], "type": "Status Updated"})
        if normalize_text(previous.get("risk")) != normalize_text(use_case.get("risk")):
            changes.append({"useCase": use_case["name"], "detail": f"Risk level changed to {use_case['risk']}.", "type": "Risk Updated"})
        if normalize_text(previous.get("goLive")) != normalize_text(use_case.get("goLive")):
            changes.append({"useCase": use_case["name"], "detail": f"Go-live changed to {use_case['goLive']}.", "type": "Timeline Updated"})

    for contract in contracts:
        key = (normalize_key(contract["partner"]), normalize_key(contract["useCase"]))
        previous = previous_contracts.get(key)
        if previous and normalize_text(previous.get("status")) != normalize_text(contract.get("status")):
            changes.append(
                {
                    "useCase": f"{contract['partner']} / {contract['useCase']}",
                    "detail": f"Contract status changed to {contract['status']}.",
                    "type": "Contract Updated",
                }
            )

    return changes[:12]


def build_highlights(use_cases: list[dict], contracts: list[dict], changes: list[dict]) -> list[str]:
    highlights: list[str] = []
    for use_case in use_cases:
        status = use_case["status"].lower()
        if any(token in status for token in ["completed", "implemented", "delivered", "started", "progress"]):
            highlights.append(f"{use_case['name']}: {use_case['lastUpdate']}")
        if len(highlights) >= 4:
            break

    for contract in contracts:
        if "signed" in contract["status"].lower() or "released" in contract["status"].lower():
            highlights.append(f"{contract['partner']}: {contract['status']} for {contract.get('useCase', 'the mapped use case')}.")
        if len(highlights) >= 5:
            break

    if not highlights:
        highlights.append("Weekly files were processed successfully and the executive dashboard was refreshed.")

    if changes:
        highlights.append(f"{len(changes)} noteworthy changes were detected against the previous snapshot.")

    return highlights[:5]


def build_lowlights(use_cases: list[dict], contracts: list[dict]) -> list[str]:
    lowlights: list[str] = []
    for use_case in use_cases:
        if use_case["risk"] == "High" or any(token in use_case["status"].lower() for token in ["delay", "blocked", "pending"]):
            issue = use_case["issues"][0] if use_case["issues"] else use_case["status"]
            lowlights.append(f"{use_case['name']}: {issue}")
        if len(lowlights) >= 4:
            break

    for contract in contracts:
        status_text = contract["status"].lower()
        if any(token in status_text for token in ["review", "pending", "legal"]):
            lowlights.append(f"{contract['partner']}: {contract['status']} for {contract.get('useCase', 'the mapped use case')}.")
        if len(lowlights) >= 5:
            break

    if not lowlights:
        lowlights.append("No critical blockers were detected in the uploaded files.")

    return lowlights[:5]


def build_ai_context(dashboard: dict) -> dict:
    use_cases = [
        {
            "name": item.get("name"),
            "businessFunction": item.get("businessFunction"),
            "logicalGroup": item.get("logicalGroup"),
            "deliveryModel": item.get("deliveryModel"),
            "partner": item.get("partner"),
            "risk": item.get("risk"),
            "goLive": item.get("goLive"),
            "status": item.get("status"),
            "lastUpdate": item.get("lastUpdate"),
            "issues": item.get("issues", [])[:2],
        }
        for item in dashboard.get("useCases", [])[:30]
    ]
    contracts = [
        {
            "partner": item.get("partner"),
            "useCase": item.get("useCase"),
            "status": item.get("status"),
            "approvals": item.get("approvals"),
            "nextStep": item.get("nextStep"),
        }
        for item in dashboard.get("contracts", [])[:20]
    ]
    return {
        "counts": dashboard.get("counts", {}),
        "businessFunctions": dashboard.get("businessFunctions", []),
        "logicalGroups": dashboard.get("logicalGroups", []),
        "deliveryModels": dashboard.get("deliveryModels", []),
        "keyPartners": dashboard.get("keyPartners", []),
        "roadmap": [
            {"quarter": item.get("quarter"), "count": item.get("count")}
            for item in dashboard.get("roadmap", [])
        ],
        "useCases": use_cases,
        "contracts": contracts,
    }


def call_groq_json(system_prompt: str, user_payload: dict) -> dict:
    payload = {
        "model": groq_model(),
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": json.dumps(user_payload, ensure_ascii=True)},
        ],
        "temperature": 0.2,
        "max_completion_tokens": 900,
        "response_format": {"type": "json_object"},
    }
    request = Request(
        GROQ_CHAT_COMPLETIONS_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {groq_api_key()}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=25) as response:
            response_payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Groq API returned HTTP {exc.code}: {detail[:300]}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach Groq API: {exc.reason}") from exc

    content = response_payload["choices"][0]["message"]["content"]
    return json.loads(content)


def apply_groq_ai(dashboard: dict) -> dict:
    meta = dashboard.setdefault("meta", {})
    meta["aiProvider"] = "Local rules"
    meta["aiModel"] = None

    if not is_groq_configured():
        meta["aiStatus"] = "GROQ_API_KEY is not set. Using local rule-based summaries."
        return dashboard

    system_prompt = (
        "You are an executive PMO assistant. Return only valid JSON with keys: "
        "summary string, highlights array of 3-5 strings, lowlights array of 3-5 strings, "
        "changes array of up to 6 objects with useCase, detail, and type. "
        "Use only facts present in the provided dashboard JSON. Keep wording concise, specific, and leadership-ready."
    )

    try:
        ai_result = call_groq_json(system_prompt, build_ai_context(dashboard))
    except Exception as exc:  # noqa: BLE001
        meta["aiProvider"] = "Groq"
        meta["aiModel"] = groq_model()
        meta["aiStatus"] = f"Groq fallback used: {exc}"
        return dashboard

    if normalize_text(ai_result.get("summary")):
        meta["summary"] = normalize_text(ai_result["summary"])
    if isinstance(ai_result.get("highlights"), list) and ai_result["highlights"]:
        dashboard["highlights"] = [normalize_text(item) for item in ai_result["highlights"] if normalize_text(item)][:5]
    if isinstance(ai_result.get("lowlights"), list) and ai_result["lowlights"]:
        dashboard["lowlights"] = [normalize_text(item) for item in ai_result["lowlights"] if normalize_text(item)][:5]
    if isinstance(ai_result.get("changes"), list) and ai_result["changes"]:
        dashboard["changes"] = [
            {
                "useCase": normalize_text(item.get("useCase")) or "Portfolio",
                "detail": normalize_text(item.get("detail")) or "AI-generated update.",
                "type": normalize_text(item.get("type")) or "AI Insight",
            }
            for item in ai_result["changes"][:6]
            if isinstance(item, dict)
        ]

    meta["aiProvider"] = "Groq"
    meta["aiModel"] = groq_model()
    meta["aiStatus"] = "Groq generated the executive summary, highlights, lowlights, and change narrative."
    return dashboard


def build_snapshot_payload(
    use_cases: list[dict],
    contracts: list[dict],
    enablers: list[dict],
    previous_snapshot: dict | None,
    source_files: dict,
    demo_mode: bool = False,
    use_groq: bool = False,
) -> dict:
    match_contracts_to_use_cases(use_cases, contracts)
    changes = build_changes(use_cases, contracts, previous_snapshot)
    risk_categories = categorize_risks(use_cases, contracts)
    kpis = compute_kpis(use_cases, contracts, changes, previous_snapshot)
    project_analytics = build_project_analytics(use_cases)
    key_partners = build_key_partners(contracts)
    use_case_risks = build_use_case_risks(use_cases)
    support_required = build_support_required(use_cases)

    week_label = datetime.now().strftime("Week of %d %b %Y")
    dashboard = {
        "meta": {
            "demoMode": demo_mode,
            "generatedAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "weekLabel": week_label,
            "summary": f"Processed {len(use_cases)} use cases and {len(contracts)} contract rows from the uploaded weekly files.",
            "sourceFiles": source_files,
        },
        "kpis": kpis,
        "highlights": build_highlights(use_cases, contracts, changes),
        "lowlights": build_lowlights(use_cases, contracts),
        "useCases": use_cases,
        "contracts": contracts[:12],
        "keyPartners": key_partners,
        "useCaseRisks": use_case_risks,
        "supportRequired": support_required,
        "riskCategories": risk_categories,
        "enablers": enablers,
        "changes": changes,
        "counts": {item["label"]: item["value"] for item in kpis},
        "businessFunctions": project_analytics["businessFunctions"],
        "logicalGroups": project_analytics["logicalGroups"],
        "deliveryModels": project_analytics["deliveryModels"],
        "roadmap": project_analytics["roadmap"],
    }
    if use_groq:
        dashboard = apply_groq_ai(dashboard)
    else:
        dashboard["meta"]["aiProvider"] = "Local rules"
        dashboard["meta"]["aiModel"] = None
        dashboard["meta"]["aiStatus"] = "Groq is available for uploaded analysis when GROQ_API_KEY is set."
    return dashboard


def load_previous_snapshot() -> dict | None:
    if not LATEST_SNAPSHOT.exists():
        return None
    snapshot = json.loads(LATEST_SNAPSHOT.read_text(encoding="utf-8"))
    if snapshot.get("meta", {}).get("demoMode"):
        return None
    return snapshot


def save_snapshot(snapshot: dict) -> None:
    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    snapshot_file = SNAPSHOT_DIR / f"{timestamp}.json"
    serialized = json.dumps(snapshot, ensure_ascii=True, indent=2)
    snapshot_file.write_text(serialized, encoding="utf-8")
    LATEST_SNAPSHOT.write_text(serialized, encoding="utf-8")


def build_empty_dashboard() -> dict:
    dashboard = {
        "meta": {
            "demoMode": False,
            "generatedAt": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "weekLabel": "Awaiting Upload",
            "summary": "Upload your weekly tracker PowerPoint and contract tracker Excel/CSV file to generate the dashboard.",
            "sourceFiles": {},
            "aiProvider": "Groq" if is_groq_configured() else "Local rules",
            "aiModel": groq_model() if is_groq_configured() else None,
            "aiStatus": "Groq API is configured." if is_groq_configured() else "Set GROQ_API_KEY to enable Groq-generated executive summaries.",
        },
        "kpis": [],
        "highlights": ["Upload your PMO files to generate highlights from your data."],
        "lowlights": ["No uploaded data has been analyzed yet."],
        "useCases": [],
        "contracts": [],
        "keyPartners": [],
        "useCaseRisks": [],
        "supportRequired": {"items": [], "groups": []},
        "riskCategories": [],
        "enablers": [],
        "changes": [],
        "counts": {},
        "businessFunctions": [],
        "logicalGroups": [],
        "deliveryModels": [],
        "roadmap": [],
    }
    return dashboard


def ensure_dashboard_schema(dashboard: dict) -> dict:
    meta = dashboard.setdefault("meta", {})
    meta.setdefault("demoMode", False)
    meta.setdefault("aiProvider", "Local rules")
    meta.setdefault("aiModel", None)
    meta.setdefault("aiStatus", "Groq is available for uploaded analysis when GROQ_API_KEY is set.")
    dashboard.setdefault("kpis", [])
    dashboard.setdefault("highlights", [])
    dashboard.setdefault("lowlights", [])
    dashboard.setdefault("useCases", [])
    dashboard.setdefault("contracts", [])
    dashboard.setdefault("keyPartners", [])
    dashboard.setdefault("useCaseRisks", [])
    dashboard.setdefault("supportRequired", {"items": [], "groups": []})
    dashboard.setdefault("riskCategories", [])
    dashboard.setdefault("enablers", [])
    dashboard.setdefault("changes", [])
    dashboard.setdefault("counts", {})
    dashboard.setdefault("businessFunctions", [])
    dashboard.setdefault("logicalGroups", [])
    dashboard.setdefault("deliveryModels", [])
    dashboard.setdefault("roadmap", [])

    if dashboard.get("useCases") and not dashboard.get("businessFunctions"):
        analytics = build_project_analytics(dashboard["useCases"])
        dashboard["businessFunctions"] = analytics["businessFunctions"]
        dashboard["logicalGroups"] = analytics["logicalGroups"]
        dashboard["deliveryModels"] = analytics["deliveryModels"]
        dashboard["roadmap"] = analytics["roadmap"]

    if dashboard.get("contracts") and not dashboard.get("keyPartners"):
        dashboard["keyPartners"] = build_key_partners(dashboard["contracts"])

    if dashboard.get("useCases") and not dashboard.get("useCaseRisks"):
        dashboard["useCaseRisks"] = build_use_case_risks(dashboard["useCases"])

    if dashboard.get("useCases") and not dashboard.get("supportRequired", {}).get("items"):
        dashboard["supportRequired"] = build_support_required(dashboard["useCases"])

    if dashboard.get("kpis") and not dashboard.get("counts"):
        dashboard["counts"] = {
            item.get("label"): item.get("value")
            for item in dashboard["kpis"]
            if item.get("label") is not None
        }

    return dashboard


def get_ai_status() -> dict:
    configured = is_groq_configured()
    return {
        "provider": "Groq" if configured else "Local rules",
        "configured": configured,
        "model": groq_model() if configured else None,
        "status": "Groq API is configured." if is_groq_configured() else "Set GROQ_API_KEY to enable Groq-generated executive summaries.",
    }


def get_dashboard_data() -> dict:
    if LATEST_SNAPSHOT.exists():
        dashboard = json.loads(LATEST_SNAPSHOT.read_text(encoding="utf-8"))
        if not dashboard.get("meta", {}).get("demoMode"):
            return ensure_dashboard_schema(dashboard)
    return build_empty_dashboard()


def analyze_files(weekly_tracker_bytes: bytes, contract_tracker_bytes: bytes, weekly_name: str, contract_name: str) -> dict:
    use_cases, enablers = parse_weekly_tracker(weekly_tracker_bytes)
    contracts = parse_contract_tracker(contract_tracker_bytes, contract_name)

    if not use_cases and not contracts:
        dashboard = build_empty_dashboard()
        dashboard["meta"]["summary"] = "The files were uploaded, but no recognizable weekly tracker sections or contract headers were found. No data is available."
        return dashboard

    previous_snapshot = load_previous_snapshot()
    dashboard = build_snapshot_payload(
        use_cases=use_cases,
        contracts=contracts,
        enablers=enablers,
        previous_snapshot=previous_snapshot,
        source_files={"weeklyTracker": weekly_name, "contractTracker": contract_name},
        demo_mode=False,
        use_groq=True,
    )
    save_snapshot(dashboard)
    return ensure_dashboard_schema(dashboard)
