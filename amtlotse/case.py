"""Private case storage and the deterministic review workflow."""

import json
import os
import re
import shutil
import tempfile
import threading
import uuid
from pathlib import Path

from .drafts import (
    DRAFT_CATALOG, DRAFT_CONFIRMATION_FIELDS, DRAFT_DATE_FIELDS, DRAFT_SLOT_FIELDS, render_draft,
)
from .evidence import inspect_upload
from .external import SYSTEM_INSTRUCTIONS, build_packet, packet_bytes
from .invoice import check_invoice
from .rules import evaluate_deadline, parse_civil_date


CASE_SCHEMA_VERSION = "amtlotse.case.v1"
DOCUMENT_KINDS = (
    "TAX_DECISION", "LEA_REQUEST", "BROADCASTING_REMINDER",
    "BROADCASTING_DECISION", "PRIVATE_INVOICE", "PRIVATE_REMINDER",
    "OFFICIAL_LOOKING_INVOICE", "REGISTER_OFFER", "COLLECTION_NOTICE",
    "MAHNBESCHEID", "VOLLSTRECKUNGSBESCHEID", "OTHER", "UNKNOWN",
)
DELIVERY_METHODS = (
    "ORDINARY_POST_DE", "FORMAL_SERVICE_DE", "ELECTRONIC",
    "FOREIGN", "OTHER", "UNKNOWN",
)
DATE_FIELDS = (
    "document_date", "dispatch_date", "actual_receipt_date",
    "formal_service_date", "explicit_response_date",
)
COURT_KINDS = {"MAHNBESCHEID", "VOLLSTRECKUNGSBESCHEID"}
INVOICE_KINDS = {
    "PRIVATE_INVOICE", "PRIVATE_REMINDER", "OFFICIAL_LOOKING_INVOICE",
    "REGISTER_OFFER", "COLLECTION_NOTICE",
}
FLAG_FIELDS = {
    "rights_instruction_confirmed", "later_receipt_disputed",
    "competent_court_confirmed", "debt_disputed", "evidence_conflict",
}
TEXT_LIMITS = {
    "court_name": 200,
    "printed_iban": 128,
    "qr_payload": 4096,
}
DRAFT_TEXT_FIELDS = DRAFT_SLOT_FIELDS - DRAFT_DATE_FIELDS - DRAFT_CONFIRMATION_FIELDS - {
    "court_name", "supplied_documents",
}
CASE_ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}")
SESSION_ID = re.compile(r"[A-Za-z0-9_-]{32}")
LANGUAGES = [
    {"id": locale, "label": label, "direction": direction,
     "status": "QUALIFIED" if locale == "en" else "UNQUALIFIED"}
    for locale, label, direction in (
        ("en", "English", "ltr"), ("de", "Deutsch", "ltr"),
        ("tr", "Türkçe", "ltr"), ("ar-SY", "العربية (سورية)", "rtl"),
        ("pl", "Polski", "ltr"), ("es", "Español", "ltr"),
        ("fr", "Français", "ltr"), ("ro", "Română", "ltr"),
        ("it", "Italiano", "ltr"),
    )
]


class RevisionConflict(ValueError):
    """A request refers to an earlier case revision."""


def _civil_date(value):
    day = parse_civil_date(value)
    if day is None:
        raise ValueError("Dates must use YYYY-MM-DD.")
    return day.isoformat()


def _review_value(key, value):
    if key == "kind" and value in DOCUMENT_KINDS:
        return value
    if key == "delivery_method" and value in DELIVERY_METHODS:
        return value
    if key == "calendar_jurisdiction" and value in ("DE-BE", None):
        return value
    if key in DATE_FIELDS or key in DRAFT_DATE_FIELDS:
        return _civil_date(value) if value is not None else None
    if key in FLAG_FIELDS | DRAFT_CONFIRMATION_FIELDS and (type(value) is bool or value is None):
        return value
    if key == "draft_family" and (value is None or (
        isinstance(value, str) and value in DRAFT_CATALOG
    )):
        return value
    if key == "draft_confirmed_fields" and isinstance(value, list) and all(
        isinstance(field, str) and field in DRAFT_SLOT_FIELDS for field in value
    ):
        return list(dict.fromkeys(value))
    if key == "supplied_documents" and (
        value is None or (isinstance(value, list) and len(value) <= 12 and all(
            isinstance(item, str) and len(item) <= 500 and item.isprintable() for item in value
        ))
    ):
        return value
    if key in DRAFT_TEXT_FIELDS and (
        value is None or (isinstance(value, str) and len(value) <= 500 and value.isprintable())
    ):
        return value
    if key in TEXT_LIMITS and (value is None or (
        isinstance(value, str) and len(value) <= TEXT_LIMITS[key] and "\x00" not in value
    )):
        return value
    if key == "printed_amount_minor" and (
        value is None or (type(value) is int and abs(value) <= 10**14)
    ):
        return value
    if key == "currency" and (
        value is None or (isinstance(value, str) and re.fullmatch(r"[A-Z]{3}", value))
    ):
        return value
    raise ValueError("The review contains an unknown field or an invalid value.")


def _require_revision(record, revision):
    if type(revision) is not int or revision != record["identity"]["case_revision"]:
        raise RevisionConflict("The case revision has changed. Reload the case before continuing.")


def _five_questions(kind, delivery, invoice, legal, draft):
    type_text = kind.replace("_", " ").capitalize() if kind != "UNKNOWN" else "Document type awaits review."
    date_text = ", ".join(
        f"{field.replace('_', ' ')} {value}"
        for field, value in delivery.items() if field != "method" and value
    )
    verification = (
        "Check the payment recipient through an independently sourced contact."
        if kind in INVOICE_KINDS else "Confirm the issuer and any missing delivery information."
    )
    if invoice["issuer_authentication"] == "scoped_source_match":
        verification = "Review the source and payment purpose shown with the account match."
    missing = legal.get("missing", [])
    uncertainty = ", ".join(field.replace("_", " ") for field in missing)
    return [
        {"question": "What is this document?", "answer": type_text},
        {"question": "What facts or dates does it contain?", "answer": date_text or "No dates confirmed."},
        {"question": "What needs independent verification?", "answer": verification},
        {"question": "What can I prepare next?", "answer": (
            "Review the prepared German draft." if draft else "Confirm facts to see eligible next steps."
        )},
        {"question": "What remains uncertain?", "answer": (
            uncertainty or "Review the original and the status of each check."
        )},
    ]


def _refresh_review(record):
    review = record["facts"]["confirmed"]
    kind = review.get("kind", "UNKNOWN")
    legal = evaluate_deadline(kind, review)
    invoice = check_invoice(review)
    if kind in COURT_KINDS:
        invoice["procedural_urgency"] = (
            "deadline_calculated" if legal.get("calculated_deadline") else "confirm_service_date"
        )
    elif review.get("explicit_response_date"):
        invoice["procedural_urgency"] = "explicit_date_only"
    draft = render_draft(kind, review, legal)
    revision = record["identity"]["case_revision"]
    if draft is not None:
        draft = {**draft, "case_revision": revision}
    delivery = {
        "method": review.get("delivery_method", "UNKNOWN"),
        **{field: review.get(field) for field in DATE_FIELDS},
        "calculated_deadline": legal.get("calculated_deadline"),
    }
    record.update(
        classification={"kind": kind, "status": "USER_CONFIRMED" if kind != "UNKNOWN" else "UNQUALIFIED"},
        delivery=delivery,
        amounts={"minor_units": review.get("printed_amount_minor"), "currency": review.get("currency")},
        legal_result=legal,
        findings=_five_questions(kind, delivery, invoice, legal, draft),
        invoice_axes=invoice,
        draft=draft,
        external_review={"status": "DISABLED"},
    )
    return record


def _preview(record, request):
    if set(request) != {"case_revision", "purpose"}:
        raise ValueError("Provide the case revision and a review purpose.")
    _require_revision(record, request["case_revision"])
    kind = record["classification"]["kind"]
    invoice = record["invoice_axes"]
    legal = record["legal_result"]
    review = record["facts"]["confirmed"]
    checks = {
        "extraction_quality": "INCOMPLETE",
        "claimed_issuer_directory": "NOT_CHECKED",
        "payee_reference": invoice["payee_reference"] if kind in INVOICE_KINDS else "NOT_APPLICABLE",
        "iban_format": invoice["iban_format"] if kind in INVOICE_KINDS else "NOT_APPLICABLE",
        "printed_qr_payee": invoice["printed_qr_payee"] if kind in INVOICE_KINDS else "NOT_APPLICABLE",
        "printed_qr_amount": invoice["printed_qr_amount"] if kind in INVOICE_KINDS else "NOT_APPLICABLE",
        "visible_embedded_text": "MISMATCH" if review.get("evidence_conflict") else "UNTESTED",
        "transaction_recognized": "UNKNOWN" if kind in INVOICE_KINDS else "NOT_APPLICABLE",
        "pressure_language": "UNTESTED",
        "deadline_inputs": {
            "CALCULATED_CONDITIONAL": "CONFIRMED_LOCALLY",
            "NOT_APPLICABLE": "NOT_APPLICABLE",
        }.get(legal["status"], "INCOMPLETE"),
    }
    packet = build_packet(kind, checks, request["purpose"])
    return {
        "status": "DISABLED",
        "mode": "OFFLINE_LOCAL",
        "outbound_json": packet_bytes(packet).decode("utf-8"),
        "provider": None,
        "model": None,
        "system_instructions": SYSTEM_INSTRUCTIONS,
    }


def _write_record(path, record):
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False,
    ) as stream:
        temporary = Path(stream.name)
        try:
            json.dump(record, stream, ensure_ascii=False, allow_nan=False, indent=2)
        except Exception:
            stream.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class CaseStore:
    """Keep immutable originals and revisioned records under a private root."""

    def __init__(self, root: Path, runtime: dict):
        self.root = root
        self.runtime = runtime
        self.lock = threading.Lock()

    def _directory(self, session_id, case_id):
        if not SESSION_ID.fullmatch(session_id) or not CASE_ID.fullmatch(case_id):
            raise FileNotFoundError
        return self.root / session_id / case_id

    def create(self, session_id, filename, mime, data):
        metadata = inspect_upload(data, mime)
        filename = filename.replace("\\", "/").rsplit("/", 1)[-1]
        if not filename or len(filename) > 255 or any(ord(char) < 32 for char in filename):
            raise ValueError("Invalid document name.")
        case_id = str(uuid.uuid4())
        directory = self._directory(session_id, case_id)
        record = _refresh_review({
            "identity": {
                "schema_version": CASE_SCHEMA_VERSION, "case_id": case_id,
                "case_revision": 1, "sha256": metadata["sha256"],
            },
            "documents": [{**metadata, "filename": filename}],
            "facts": {"confirmed": {}, "corrections": []},
            "evidence": [],
            "runtime": self.runtime,
        })
        with self.lock:
            directory.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            directory.mkdir(mode=0o700)
            try:
                fd = os.open(directory / "original", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, "wb") as stream:
                    stream.write(data)
                _write_record(directory / "case.json", record)
            except Exception:
                shutil.rmtree(directory)
                raise
        return record

    def get(self, session_id, case_id):
        path = self._directory(session_id, case_id) / "case.json"
        with self.lock:
            return json.loads(path.read_text(encoding="utf-8"))

    def review(self, session_id, case_id, request):
        path = self._directory(session_id, case_id) / "case.json"
        with self.lock:
            record = json.loads(path.read_text(encoding="utf-8"))
            _require_revision(record, request.get("case_revision"))
            changes = {
                key: _review_value(key, value)
                for key, value in request.items() if key != "case_revision"
            }
            if not changes:
                raise ValueError("Provide at least one fact to review.")
            if "draft_confirmed_fields" not in changes:
                changes["draft_confirmed_fields"] = []
            revision = record["identity"]["case_revision"] + 1
            facts = record["facts"]["confirmed"]
            corrections = [
                {"revision": revision, "field": key, "previous": facts.get(key), "value": value}
                for key, value in changes.items() if value != facts.get(key)
            ]
            facts.update(changes)
            record["facts"]["corrections"].extend(corrections)
            record["identity"]["case_revision"] = revision
            _refresh_review(record)
            _write_record(path, record)
            return record

    def preview(self, session_id, case_id, request):
        return _preview(self.get(session_id, case_id), request)

    def delete(self, session_id, case_id):
        directory = self._directory(session_id, case_id)
        with self.lock:
            shutil.rmtree(directory)
