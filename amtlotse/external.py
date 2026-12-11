"""Local cloud-review preview, response validation, and consent primitives."""

import hashlib
import json
import re
import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from threading import Lock
from time import monotonic


SYSTEM_INSTRUCTIONS = (
    "Review only the qualitative checks in the request. Return only the bounded "
    "response object with its declared codes and request check-key references. "
    "A directory match identifies the claimed institution. Sender authenticity "
    "requires independent evidence. QR and text agreement establishes internal "
    "consistency, and a valid IBAN checksum establishes syntax. A missing trusted "
    "payee record is missing evidence. Offer alternative interpretations and "
    "identify missing evidence or follow-up questions. Review deadline inputs for "
    "completeness only. Do not compute deadlines, determine debt or authenticity, "
    "choose payees, or authorize payment or filing. Do not browse or use tools."
)

_REQUEST_VERSION = "amtlotse.cloud-review.v1"
_RESPONSE_VERSION = "amtlotse.cloud-review-result.v1"
_PURPOSES = ("INVOICE_SECOND_LOOK", "TRIAGE_COMPLETENESS")
_LOCAL_TO_EXPORT_KIND = {
    "TAX_DECISION": "ADMINISTRATIVE_NOTICE",
    "LEA_REQUEST": "ADMINISTRATIVE_NOTICE",
    "BROADCASTING_REMINDER": "ADMINISTRATIVE_NOTICE",
    "BROADCASTING_DECISION": "ADMINISTRATIVE_NOTICE",
    "PRIVATE_INVOICE": "INVOICE",
    "PRIVATE_REMINDER": "PRIVATE_REMINDER",
    "OFFICIAL_LOOKING_INVOICE": "OFFICIAL_LOOKING_INVOICE",
    "REGISTER_OFFER": "OFFICIAL_LOOKING_INVOICE",
    "COLLECTION_NOTICE": "COLLECTION_NOTICE",
    "MAHNBESCHEID": "COURT_DOCUMENT",
    "VOLLSTRECKUNGSBESCHEID": "COURT_DOCUMENT",
    "OTHER": "UNKNOWN",
    "UNKNOWN": "UNKNOWN",
}
_EXPORT_KINDS = frozenset(_LOCAL_TO_EXPORT_KIND.values())
_QR_VALUES = (
    "MATCH", "MISMATCH", "UNREADABLE", "NO_QR", "UNSUPPORTED_FORMAT",
    "FIELD_ABSENT", "NOT_CHECKED", "NOT_APPLICABLE",
)
_CHECK_VALUES = {
    "extraction_quality": ("SUFFICIENT", "UNCERTAIN", "INCOMPLETE"),
    "claimed_issuer_directory": (
        "MATCHED_CLAIM", "NO_MATCH", "NOT_CHECKED", "NOT_APPLICABLE",
    ),
    "payee_reference": (
        "MATCHED_TRUSTED_RECORD", "DIFFERS_FROM_TRUSTED_RECORD",
        "NO_TRUSTED_RECORD", "NOT_CHECKED", "NOT_APPLICABLE",
    ),
    "iban_format": ("VALID", "INVALID", "UNREADABLE", "ABSENT", "NOT_APPLICABLE"),
    "printed_qr_payee": _QR_VALUES,
    "printed_qr_amount": _QR_VALUES,
    "visible_embedded_text": ("MATCH", "MISMATCH", "UNTESTED", "NO_TEXT_LAYER"),
    "transaction_recognized": ("YES", "NO", "UNKNOWN", "NOT_APPLICABLE"),
    "pressure_language": ("OBSERVED", "NOT_OBSERVED", "UNTESTED"),
    "deadline_inputs": ("CONFIRMED_LOCALLY", "INCOMPLETE", "NOT_APPLICABLE"),
}
_REQUESTED_OUTPUTS = (
    "ALTERNATIVE_INTERPRETATIONS", "MISSING_EVIDENCE", "FOLLOWUP_QUESTIONS",
)
_PACKET_KEYS = (
    "schema_version", "purpose", "jurisdiction", "document_kind", "checks",
    "requested_outputs",
)
_RESPONSE_KEYS = ("schema_version", "alternatives", "missing_evidence", "question_codes")
_ALTERNATIVE_KEYS = ("hypothesis", "interpretation", "evidence_refs")
_HYPOTHESES = (
    "OCR_OR_EXTRACTION_ERROR", "CLERICAL_ERROR", "LEGITIMATE_PAYMENT_CHANGE",
    "AUTHORITY_IMPERSONATION_POSSIBLE", "LEGITIMATE_UNRECOGNIZED_CLAIM",
    "INSUFFICIENT_EVIDENCE",
)
_INTERPRETATIONS = ("COMPATIBLE", "CONTRADICTED", "UNRESOLVED")
_MISSING_EVIDENCE = (
    "CLEARER_IMAGE", "FULL_DOCUMENT", "INDEPENDENT_ISSUER_CONTACT",
    "INDEPENDENT_PAYEE_CONFIRMATION", "ORIGINAL_ORDER_OR_CLAIM_BASIS",
    "SERVICE_RECORD", "DISPATCH_EVIDENCE", "CONFIRMED_DOCUMENT_TYPE",
)
_QUESTION_CODES = (
    "RECOGNIZE_CLAIM", "CONFIRM_ACCOUNT_INDEPENDENTLY", "CONTACT_ISSUER_INDEPENDENTLY",
    "CHECK_ORIGINAL_ORDER", "SUPPLY_CLEARER_IMAGE", "SUPPLY_COMPLETE_DOCUMENT",
    "CONFIRM_DOCUMENT_TYPE", "SUPPLY_SERVICE_OR_DISPATCH_EVIDENCE",
)
_QUESTION_KINDS = {
    "CHECK_ORIGINAL_ORDER": (
        "INVOICE", "OFFICIAL_LOOKING_INVOICE", "PRIVATE_REMINDER", "COLLECTION_NOTICE",
    ),
    "SUPPLY_SERVICE_OR_DISPATCH_EVIDENCE": ("ADMINISTRATIVE_NOTICE", "COURT_DOCUMENT"),
}
_MAX_PACKET_BYTES = 8192
_TICKET_LIFETIME_SECONDS = 300


def _closed_object(value, keys, field: str) -> dict:
    if type(value) is not dict or len(value) != len(keys):
        raise ValueError(f"Invalid {field} object")
    snapshot = value.copy()
    if any(type(key) is not str for key in snapshot) or snapshot.keys() != set(keys):
        raise ValueError(f"Invalid {field} object")
    return snapshot


def _enum(value, allowed, field: str) -> str:
    if type(value) is not str or value not in allowed:
        raise ValueError(f"Invalid {field} value")
    return value


def _array(value, minimum: int, maximum: int, field: str) -> list:
    if type(value) is not list or not minimum <= len(value) <= maximum:
        raise ValueError(f"Invalid {field} array")
    snapshot = value.copy()
    if not minimum <= len(snapshot) <= maximum:
        raise ValueError(f"Invalid {field} array")
    return snapshot


def _unique(values: list[str], field: str) -> None:
    if len(set(values)) != len(values):
        raise ValueError(f"Duplicate {field} value")


def _enum_array(value, allowed, minimum: int, maximum: int, field: str) -> list[str]:
    items = _array(value, minimum, maximum, field)
    items = [_enum(item, allowed, field) for item in items]
    _unique(items, field)
    return items


def _packet(document_kind: str, checks: dict, purpose: str) -> dict:
    checks = _closed_object(checks, _CHECK_VALUES, "checks")
    return {
        "schema_version": _REQUEST_VERSION,
        "purpose": _enum(purpose, _PURPOSES, "purpose"),
        "jurisdiction": "DE_BE",
        "document_kind": document_kind,
        "checks": {
            key: _enum(checks[key], allowed, key) for key, allowed in _CHECK_VALUES.items()
        },
        "requested_outputs": list(_REQUESTED_OUTPUTS),
    }


def build_packet(document_kind: str, checks: dict, purpose: str) -> dict:
    """Build the preview from a local document kind and ten explicit check enums."""
    local_kind = _enum(document_kind, _LOCAL_TO_EXPORT_KIND, "local document_kind")
    return _packet(_LOCAL_TO_EXPORT_KIND[local_kind], checks, purpose)


def _validate_packet(packet) -> dict:
    packet = _closed_object(packet, _PACKET_KEYS, "packet")
    _enum(packet["schema_version"], (_REQUEST_VERSION,), "schema_version")
    _enum(packet["jurisdiction"], ("DE_BE",), "jurisdiction")
    kind = _enum(packet["document_kind"], _EXPORT_KINDS, "document_kind")
    outputs = _enum_array(packet["requested_outputs"], _REQUESTED_OUTPUTS, 3, 3,
                          "requested_outputs")
    if tuple(outputs) != _REQUESTED_OUTPUTS:
        raise ValueError("Invalid requested_outputs order")
    return _packet(kind, packet["checks"], packet["purpose"])


def packet_bytes(packet) -> bytes:
    """Validate the complete preview and serialize it in PRD field order."""
    return json.dumps(_validate_packet(packet), separators=(",", ":")).encode("utf-8")


def _json_object(pairs: list[tuple[str, object]]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return result


def _decode_json(value: str | bytes, field: str):
    try:
        if len(value) > _MAX_PACKET_BYTES:
            raise ValueError("Oversized JSON")
        encoded = value.encode("utf-8") if type(value) is str else value
        if len(encoded) > _MAX_PACKET_BYTES:
            raise ValueError("Oversized JSON")
        return json.loads(encoded.decode("utf-8"), object_pairs_hook=_json_object)
    except (ValueError, RecursionError):
        raise ValueError(f"Invalid {field} JSON") from None


def validate_response(response, packet) -> dict:
    """Return a validated copy of the bounded response, or raise ValueError."""
    packet = _validate_packet(packet)
    if type(response) in (str, bytes):
        response = _decode_json(response, "response")
    response = _closed_object(response, _RESPONSE_KEYS, "response")
    _enum(response["schema_version"], (_RESPONSE_VERSION,), "schema_version")
    alternatives = []
    for item in _array(response["alternatives"], 0, 4, "alternatives"):
        item = _closed_object(item, _ALTERNATIVE_KEYS, "alternative")
        alternatives.append({
            "hypothesis": _enum(item["hypothesis"], _HYPOTHESES, "hypothesis"),
            "interpretation": _enum(item["interpretation"], _INTERPRETATIONS, "interpretation"),
            "evidence_refs": _enum_array(
                item["evidence_refs"], packet["checks"], 1, 4, "evidence_refs",
            ),
        })
    _unique([item["hypothesis"] for item in alternatives], "hypothesis")

    questions = _enum_array(response["question_codes"], _QUESTION_CODES, 0, 5, "question_codes")
    for code in questions:
        if code in _QUESTION_KINDS and packet["document_kind"] not in _QUESTION_KINDS[code]:
            raise ValueError("Inapplicable question code")

    return {
        "schema_version": _RESPONSE_VERSION,
        "alternatives": alternatives,
        "missing_evidence": _enum_array(
            response["missing_evidence"], _MISSING_EVIDENCE, 0, 5, "missing_evidence",
        ),
        "question_codes": questions,
    }


@dataclass(frozen=True, slots=True)
class ApprovalBinding:
    """A broker supplies these bindings from current local state at consumption."""

    case_revision: int
    export_revision: int
    mode: str
    purpose: str
    provider_profile_id: str
    provider_profile_hash: str
    model_id: str

    def __post_init__(self) -> None:
        for revision in (self.case_revision, self.export_revision):
            if type(revision) is not int or revision < 0:
                raise ValueError("Invalid approval revision")
        _enum(self.mode, ("CLOUD_SECOND_OPINION",), "approval mode")
        _enum(self.purpose, _PURPOSES, "purpose")
        for identifier in (self.provider_profile_id, self.model_id):
            if type(identifier) is not str or not identifier.strip():
                raise ValueError("Invalid approval identifier")
        if (type(self.provider_profile_hash) is not str
                or not re.fullmatch(r"[0-9a-f]{64}", self.provider_profile_hash)):
            raise ValueError("Invalid provider profile digest")


@dataclass(frozen=True, slots=True)
class ApprovalTicket:
    ticket: str
    binding: ApprovalBinding
    outbound_body_sha256: str
    approved_at: datetime
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class _PendingApproval:
    approval: ApprovalTicket
    deadline: float


class TicketRegistry:
    """In-memory one-use approvals for bytes prepared and reviewed by the caller.

    The guard receives current bindings and the exact proposed bytes. It runs
    outside the registry lock and must only check qualification. No guard means
    consumption is disabled. Call revoke() on a return to offline mode.
    """

    def __init__(
        self,
        *,
        guard: Callable[[ApprovalBinding, bytes], bool] | None = None,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        self._guard = guard
        self._clock = clock
        self._pending: dict[str, _PendingApproval] = {}
        self._lock = Lock()

    def issue(self, binding: ApprovalBinding, outbound_body: bytes) -> ApprovalTicket:
        """Record explicit approval of the reviewed body and its context."""
        if type(binding) is not ApprovalBinding:
            raise ValueError("Invalid approval binding")
        if type(outbound_body) is not bytes or not outbound_body:
            raise ValueError("Expected immutable outbound bytes")
        packet = _decode_json(outbound_body, "approval")
        if packet_bytes(packet) != outbound_body or packet["purpose"] != binding.purpose:
            raise ValueError("The approved body must be the canonical request for this purpose")
        digest = hashlib.sha256(outbound_body).hexdigest()
        with self._lock:
            now = self._clock()
            self._pending = {
                token: pending for token, pending in self._pending.items() if now < pending.deadline
            }
            token = secrets.token_urlsafe(32)
            approved_at = datetime.now(timezone.utc)
            approval = ApprovalTicket(
                token, binding, digest, approved_at,
                approved_at + timedelta(seconds=_TICKET_LIFETIME_SECONDS),
            )
            self._pending[token] = _PendingApproval(approval, now + _TICKET_LIFETIME_SECONDS)
            return approval

    def consume(self, ticket: str, binding: ApprovalBinding, outbound_body: bytes) -> bool:
        """Use a ticket once if it is current, bound to these bytes, and qualified."""
        if type(ticket) is not str:
            return False
        digest = hashlib.sha256(outbound_body).hexdigest() if type(outbound_body) is bytes else None
        with self._lock:
            pending = self._pending.get(ticket)
            if pending is None:
                return False
            if (self._clock() >= pending.deadline
                    or type(binding) is not ApprovalBinding
                    or binding != pending.approval.binding
                    or digest != pending.approval.outbound_body_sha256):
                self._pending.pop(ticket)
                return False

        try:
            qualified = self._guard is not None and self._guard(binding, outbound_body) is True
        except Exception:
            qualified = False
        with self._lock:
            active = self._pending.pop(ticket, None)
            return qualified and active is pending and self._clock() < pending.deadline

    def revoke(self, ticket: str | None = None) -> None:
        """Revoke one unused ticket, or all unused tickets when no ID is given."""
        with self._lock:
            if ticket is None:
                self._pending.clear()
            else:
                self._pending.pop(ticket, None)
