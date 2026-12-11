"""Deterministic deadline previews for manually reviewed AmtLotse cases.

The caller supplies confirmed civil dates as YYYY-MM-DD strings. Use the PRD
document and delivery enums. For a standard calculation, set
rights_instruction_confirmed to True only after checking the applicable
standard remedy and its instructions. For court documents, this means the
ordinary civil ZPO procedure and a confirmed competent filing court.

calendar_jurisdiction="DE-BE" confirms Berlin for the relevant holiday
checks (tax recipient and filing office, or court of filing). For ordinary
tax post, later_receipt_disputed=False confirms receipt with no unresolved
delivery dispute. True covers unresolved later receipt or nonreceipt. Put
any established actual receipt date in actual_receipt_date.
"""

from calendar import monthrange
from dataclasses import asdict, dataclass
from datetime import date, timedelta
import re


_REVIEW_DATE = "2026-12-11"
CALENDAR_VERSION = "DE-BE-2025-2028.1"
_CALENDAR_START = date(2025, 1, 1)
_CALENDAR_END = date(2028, 12, 31)
_BERLIN_SOURCES = (
    "https://gesetze.berlin.de/bsbe/document/jlr-FeiertGBErahmen",
    "https://www.berlin.de/sen/justiz/service/gesetze-und-verordnungen/2024/"
    "ausgabe-nr-28-vom-2072024-s-457-484.pdf#page=4",
)
_EASTER_SUNDAY = {
    2025: date(2025, 4, 20),
    2026: date(2026, 4, 5),
    2027: date(2027, 3, 28),
    2028: date(2028, 4, 16),
}
_FIXED_HOLIDAYS = {(1, 1), (3, 8), (5, 1), (10, 3), (12, 25), (12, 26)}
_ONE_OFF_HOLIDAYS = {date(2025, 5, 8), date(2028, 6, 17)}
_BGB_SOURCES = (
    "https://www.gesetze-im-internet.de/bgb/__187.html",
    "https://www.gesetze-im-internet.de/bgb/__188.html",
)
_AO_357 = "https://www.gesetze-im-internet.de/ao_1977/__357.html"
_AO_361 = "https://www.gesetze-im-internet.de/ao_1977/__361.html"
_COURT_FAQ = "https://www.mahngerichte.de/service/hilfe/"
_COURT_SOURCES = (
    "https://www.gesetze-im-internet.de/zpo/__222.html",
    "https://www.bundesfinanzhof.de/de/entscheidung/entscheidungen-online/detail/STRE202650196/",
    _COURT_FAQ,
) + _BGB_SOURCES + _BERLIN_SOURCES
_COURT_PREREQUISITES = (
    "delivery_method", "formal_service_date", "court_name",
    "competent_court_confirmed", "rights_instruction_confirmed", "calendar_jurisdiction",
)
_COURT_CHANNELS = (
    "Use the supplied instructions and a channel accepted by the confirmed court.",
    "Written submission is the usual route for private filers. Check any applicable "
    "electronic-filing duties. Ordinary email generally does not suffice.",
    "Use timely receipt at court as the submission checkpoint.",
)


@dataclass(frozen=True)
class _Profile:
    rule_id: str
    deadline_type: str
    delivery_method: str
    prerequisites: tuple[str, ...]
    steps: tuple[str, ...]
    exceptions: tuple[str, ...]
    submission_channels: tuple[str, ...]
    sources: tuple[str, ...]
    fixtures: tuple[str, ...]
    version: str = "1"
    calendar_jurisdiction: str = "DE-BE"
    supported_from: str = _CALENDAR_START.isoformat()
    supported_through: str = _CALENDAR_END.isoformat()
    sources_checked_on: str = _REVIEW_DATE
    qualification: str = "UNQUALIFIED"


_PROFILES = {
    "TAX_DECISION": _Profile(
        rule_id="AO_ORDINARY_POST_DE_2025",
        deadline_type="statutory_remedy_deadline",
        delivery_method="ORDINARY_POST_DE",
        prerequisites=(
            "delivery_method", "dispatch_date", "rights_instruction_confirmed",
            "later_receipt_disputed", "calendar_jurisdiction",
        ),
        steps=(
            "Add four calendar days to confirmed dispatch and apply AO §108(3).",
            "Use an established receipt date after the adjusted fiction if applicable.",
            "Add one calendar month and apply AO §108(3) to the end date.",
        ),
        exceptions=(
            "Unresolved later receipt or nonreceipt requires review.",
            "Missing or incorrect rights instructions require a separate AO §356 assessment.",
            "Pre-2025 dispatch and delivery by another method are outside this profile.",
        ),
        submission_channels=(
            "AO §357 provides for written or electronic filing or filing for the record. "
            "Use the confirmed authority and the instructions for an accepted channel.",
        ),
        sources=(
            "https://www.gesetze-im-internet.de/ao_1977/__122.html",
            "https://www.gesetze-im-internet.de/aoeg_1977/art_97__1.html",
            "https://ao.bundesfinanzministerium.de/ao/2025/Abgabenordnung/"
            "Dritter-Teil/Zweiter-Abschnitt/Paragraf-122/inhalt.html",
            "https://www.gesetze-im-internet.de/ao_1977/__108.html",
            "https://dserver.bundestag.de/btd/20/118/2011817.pdf#page=142",
            "https://bravors.brandenburg.de/verwaltungsvorschriften/feiertagsrecht",
            "https://www.gesetze-im-internet.de/ao_1977/__355.html",
            "https://www.gesetze-im-internet.de/ao_1977/__356.html",
            _AO_357,
            _AO_361,
        ) + _BGB_SOURCES + _BERLIN_SOURCES,
        fixtures=("F02", "F14", "F15"),
    ),
    "MAHNBESCHEID": _Profile(
        rule_id="ZPO_MAHNBESCHEID_DE",
        deadline_type="initial_action_date",
        delivery_method="FORMAL_SERVICE_DE",
        prerequisites=_COURT_PREREQUISITES,
        steps=(
            "Start from confirmed domestic formal service and add two weeks.",
            "Apply the ZPO §222(2) end-date rule.",
        ),
        exceptions=(
            "Foreign or public service is outside this profile.",
            "Under ZPO §694 procedural status matters after the initial action date.",
        ),
        submission_channels=_COURT_CHANNELS,
        sources=(
            "https://www.gesetze-im-internet.de/zpo/__692.html",
            "https://www.gesetze-im-internet.de/zpo/__694.html",
        ) + _COURT_SOURCES,
        fixtures=("F05", "F16", "F17", "F18"),
    ),
    "VOLLSTRECKUNGSBESCHEID": _Profile(
        rule_id="ZPO_VOLLSTRECKUNGSBESCHEID_DE",
        deadline_type="statutory_remedy_deadline",
        delivery_method="FORMAL_SERVICE_DE",
        prerequisites=_COURT_PREREQUISITES,
        steps=(
            "Start from confirmed domestic formal service and add two weeks for Einspruch.",
            "Apply the ZPO §222(2) end-date rule.",
        ),
        exceptions=(
            "Foreign and public service require a separate assessment under ZPO §339.",
            "An Einspruch does not automatically stop enforcement.",
        ),
        submission_channels=_COURT_CHANNELS,
        sources=(
            "https://www.gesetze-im-internet.de/zpo/__700.html",
            "https://www.gesetze-im-internet.de/zpo/__339.html",
            "https://www.gesetze-im-internet.de/zpo/__719.html",
        ) + _COURT_SOURCES,
        fixtures=("F06",),
    ),
}

_NOTES = {
    "TAX_DECISION": (
        "A tax Einspruch generally does not suspend collection. "
        "A request for suspension and a decision granting it are separate.",
    ),
    "MAHNBESCHEID": (
        "Act promptly. The court has not examined whether the claimed debt is owed.",
        "Use the verified court's instructions and check which channels ensure timely receipt.",
        "If the initial action date has passed, promptly check the procedural status and seek "
        "qualified help. ZPO §694 allows Widerspruch until a Vollstreckungsbescheid is ordered. "
        "After that, §694 treats a Widerspruch received too late as Einspruch.",
    ),
    "VOLLSTRECKUNGSBESCHEID": (
        "Act promptly. A Vollstreckungsbescheid is provisionally enforceable.",
        "An Einspruch does not automatically stop enforcement. Check the court's instructions "
        "and seek qualified help promptly, especially if enforcement is underway.",
    ),
    "LEA_REQUEST": (
        "Check the document request, stated response date and official reply channel.",
        "Residence, employment and travel permissions require a separate assessment.",
    ),
    "BROADCASTING_REMINDER": (
        "Verify the reminder and its stated response date with the official service.",
    ),
    "BROADCASTING_DECISION": (
        "Check the decision's Rechtsbehelfsbelehrung. A broadcasting decision needs its "
        "own reviewed rule profile.",
    ),
}


def parse_civil_date(value: object) -> date | None:
    """Accept only a valid YYYY-MM-DD civil date."""
    if not isinstance(value, str) or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value) is None:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        return None


def _next_workday(day: date) -> date | None:
    while _CALENDAR_START <= day <= _CALENDAR_END:
        easter_offset = (day - _EASTER_SUNDAY[day.year]).days
        if (
            day.weekday() < 5
            and (day.month, day.day) not in _FIXED_HOLIDAYS
            and day not in _ONE_OFF_HOLIDAYS
            and easter_offset not in {-2, 1, 39, 50}
        ):
            return day
        day += timedelta(days=1)
    return None


def _add_month(day: date) -> date:
    year, month = (day.year + 1, 1) if day.month == 12 else (day.year, day.month + 1)
    return date(year, month, min(day.day, monthrange(year, month)[1]))


def _evaluate_tax(review: dict, result: dict, dispatch: date) -> date | None:
    receipt = parse_civil_date(review.get("actual_receipt_date"))
    if (
        (review.get("actual_receipt_date") not in (None, "") and receipt is None)
        or (receipt is not None and receipt < dispatch)
    ):
        result["missing"].append("actual_receipt_date")
        result["notes"].append("Confirm a valid receipt date on or after dispatch.")
        return None
    if review.get("formal_service_date") not in (None, ""):
        result["missing"].append("delivery_method")
        result["notes"].append("Resolve the conflict between ordinary post and the recorded formal service.")
        return None

    fourth_day = dispatch + timedelta(days=4)
    result["trace"].append(f"AO §122(2) — dispatch {dispatch} + 4 calendar days = {fourth_day}.")
    notification = _next_workday(fourth_day)
    if notification is None:
        return None
    result["trace"].append(f"AO §108(3) — notification fiction after holiday/weekend check = {notification}.")
    if receipt is not None and receipt > notification:
        notification = receipt
        result["trace"].append(f"AO §122(2) — established later receipt = {notification}.")
    elif receipt is not None and receipt < notification:
        result["trace"].append(f"Earlier physical receipt on {receipt} leaves the notification fiction in place.")
    if not _CALENDAR_START <= notification <= _CALENDAR_END:
        return None

    end = _add_month(notification)
    result["trace"].append(f"AO §355 and BGB §188 — {notification} + 1 calendar month = {end}.")
    return end


def evaluate_deadline(kind: str, review: dict) -> dict:
    """Return a JSON-ready case result, with distinct stated and calculated dates."""
    profile = _PROFILES.get(kind)
    explicit_date = parse_civil_date(review.get("explicit_response_date"))
    result = {
        "status": "EXPLICIT_DATE_ONLY" if explicit_date else "NOT_APPLICABLE",
        "explicit_response_date": explicit_date.isoformat() if explicit_date else None,
        "calculated_deadline": None,
        "deadline_type": None,
        "calendar_version": None,
        "profile": asdict(profile) if profile else None,
        "notes": list(_NOTES.get(kind, ())),
        "missing": [],
        "trace": [],
    }
    if explicit_date:
        result["notes"].append("The stated response date is shown as supplied.")
    elif review.get("explicit_response_date") not in (None, ""):
        result["notes"].append("Check the stated response date against the original document.")
    if profile is None:
        return result

    result["status"] = "NEEDS_CONFIRMATION"
    result["notes"].append("Legal-profile qualification for live cases is pending.")
    delivery = review.get("delivery_method")
    if delivery != profile.delivery_method:
        result["missing"].append("delivery_method")
        if delivery not in (None, "", "UNKNOWN"):
            result["status"] = "UNSUPPORTED_PROFILE"
    jurisdiction = review.get("calendar_jurisdiction")
    if jurisdiction != profile.calendar_jurisdiction:
        result["missing"].append("calendar_jurisdiction")
        if jurisdiction not in (None, "", "UNKNOWN"):
            result["status"] = "UNSUPPORTED_PROFILE"
        result["notes"].append("This calculation requires the confirmed Berlin holiday calendar.")

    is_tax = kind == "TAX_DECISION"
    event_field = "dispatch_date" if is_tax else "formal_service_date"
    event = parse_civil_date(review.get(event_field))
    if event is None:
        result["missing"].append(event_field)
        result["notes"].append(
            "Confirm the date of dispatch from postal evidence." if is_tax else
            "Confirm the formal service date from the envelope or other service evidence."
        )
    if review.get("rights_instruction_confirmed") is not True:
        result["missing"].append("rights_instruction_confirmed")
        result["notes"].append(
            "Check the applicable Rechtsbehelfsbelehrung and remedy. "
            "Missing or incorrect tax instructions require a separate assessment under AO §356."
            if is_tax else "Check the court's instructions for the applicable civil remedy."
        )
    if is_tax:
        if review.get("later_receipt_disputed") is not False:
            result["missing"].append("later_receipt_disputed")
            result["notes"].append("Confirm receipt and resolve any later-receipt or nonreceipt issue.")
    else:
        court_name = review.get("court_name")
        if not isinstance(court_name, str) or not court_name.strip():
            result["missing"].append("court_name")
        if review.get("competent_court_confirmed") is not True:
            result["missing"].append("competent_court_confirmed")
    if result["missing"]:
        return result

    if not _CALENDAR_START <= event <= _CALENDAR_END:
        result["status"] = "UNSUPPORTED_PROFILE"
        result["notes"].append("The dispatch or formal service date is outside this profile's coverage.")
        return result
    result["calendar_version"] = CALENDAR_VERSION
    if is_tax:
        period_end = _evaluate_tax(review, result, event)
    else:
        period_end = event + timedelta(weeks=2)
        section = "ZPO §692" if kind == "MAHNBESCHEID" else "ZPO §§700, 339"
        result["trace"].append(f"{section} — formal service {event} + 2 weeks = {period_end}.")
    if result["missing"]:
        return result
    deadline = _next_workday(period_end) if period_end else None
    if deadline is None:
        result["status"] = "UNSUPPORTED_PROFILE"
        result["notes"].append("The calculation would exceed this holiday calendar's coverage.")
        return result

    section = "AO §108(3)" if is_tax else "ZPO §222(2)"
    result["trace"].append(f"{section} — end date after holiday/weekend check = {deadline}.")
    result["status"] = "CALCULATED_CONDITIONAL"
    result["deadline_type"] = profile.deadline_type
    result["calculated_deadline"] = deadline.isoformat()
    result["notes"].append(
        "Conditional calculation of the initial Widerspruch action date."
        if kind == "MAHNBESCHEID" else "Conditional calculation based on the confirmed inputs."
    )
    return result
