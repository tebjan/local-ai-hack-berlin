"""Local payment observations and independently scoped account comparisons."""

import re
from dataclasses import dataclass
from datetime import date
from urllib.parse import urlsplit

# Pinned subset of the Swift ISO 13616 registry's BBAN structures.
# https://www.swift.com/standards/data-standards/iban-international-bank-account-number
# Coverage is limited to these countries. Domestic checksums and bank directories
# are outside this syntax/checksum profile.
_BBAN = {
    "AT": r"[0-9]{16}",
    "BE": r"[0-9]{12}",
    "CH": r"[0-9]{5}[A-Z0-9]{12}",
    "DE": r"[0-9]{18}",
    "ES": r"[0-9]{20}",
    "FR": r"[0-9]{10}[A-Z0-9]{11}[0-9]{2}",
    "GB": r"[A-Z]{4}[0-9]{14}",
    "IE": r"[A-Z]{4}[0-9]{14}",
    "IT": r"[A-Z][0-9]{10}[A-Z0-9]{12}",
    "LU": r"[0-9]{3}[A-Z0-9]{13}",
    "NL": r"[A-Z]{4}[0-9]{10}",
    "PL": r"[0-9]{24}",
    "PT": r"[0-9]{21}",
    "RO": r"[A-Z]{4}[A-Z0-9]{16}",
}

# EPC069-12 v3.1, SCT payload versions 001 and 002, charset 1 (UTF-8).
# https://www.europeanpaymentscouncil.eu/document-library/guidance-documents/quick-response-code-guidelines-enable-data-capture-initiation
_BIC = re.compile(r"[A-Z]{6}[A-Z0-9]{2}(?:[A-Z0-9]{3})?")
_EPC_AMOUNT = re.compile(r"EUR([0-9]{1,9})(?:\.([0-9]{1,2}))?")
_MAX_MINOR = 10**14


@dataclass(frozen=True)
class TrustedPayeeRecord:
    """A reviewed record from an independent local catalog supplied by the caller."""

    issuer_id: str
    payment_purpose: str
    iban: str
    source_url: str
    retrieved_on: date
    review_by: date
    source_sha256: str
    review_status: str
    effective_from: date | None = None
    effective_until: date | None = None


def _iban(raw):
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return "ABSENT", None, None
    if not isinstance(raw, str) or len(raw) > 128:
        return "UNREADABLE", None, None
    compact = re.sub(r"[ \t\r\n\u00a0\u202f]", "", raw)
    if not compact.isascii() or any(char in compact for char in "?*…"):
        return "UNREADABLE", None, None
    normalized = compact.upper()
    if not re.fullmatch(r"[A-Z]{2}[0-9]{2}[A-Z0-9]{1,30}", normalized):
        return "INVALID", None, None
    country = normalized[:2]
    pattern = _BBAN.get(country)
    if pattern is None:
        return "UNREADABLE", None, "COUNTRY_FORMAT_UNSUPPORTED"
    if not re.fullmatch(pattern, normalized[4:]) or not 2 <= int(normalized[2:4]) <= 98:
        return "INVALID", None, None
    rearranged = normalized[4:] + normalized[:4]
    digits = "".join(str(ord(char) - 55) if char >= "A" else char for char in rearranged)
    if int(digits) % 97 != 1:
        return "INVALID", None, None
    return "VALID", normalized, None


def _epc(payload):
    """Return one observation and parsed IBAN/amount from an in-scope EPC payload."""
    if payload is None or (isinstance(payload, str) and not payload.strip()):
        return "NO_QR", None, None
    if not isinstance(payload, str) or len(payload) > 331:
        return "UNSUPPORTED_FORMAT", None, None
    try:
        if len(payload.encode("utf-8")) > 331:
            return "UNSUPPORTED_FORMAT", None, None
    except UnicodeEncodeError:
        return "UNREADABLE", None, None

    lines = payload.replace("\r\n", "\n").removesuffix("\n").split("\n")
    if (
        not 7 <= len(lines) <= 12 or lines[0] != "BCD"
        or lines[1] not in ("001", "002") or lines[2:4] != ["1", "SCT"]
    ):
        return "UNSUPPORTED_FORMAT", None, None
    if any(not field.isprintable() for field in lines if field):
        return "UNREADABLE", None, None

    _, version, _, _, bic, name, account, amount, purpose, reference, text, info = (
        lines + [""] * (12 - len(lines))
    )
    if (
        not name.strip() or len(name) > 70
        or (bic and not _BIC.fullmatch(bic))
        or (purpose and not re.fullmatch(r"[A-Z0-9]{4}", purpose))
        or len(reference) > 35 or len(text) > 140 or len(info) > 70 or (reference and text)
    ):
        return "UNREADABLE", None, None
    if not re.fullmatch(r"[A-Z]{2}[0-9]{2}[A-Z0-9]{1,30}", account):
        return "UNREADABLE", None, None
    if not bic and (version == "001" or account[:2] in {"GB", "CH"}):
        return "UNREADABLE", None, None
    status, iban, _ = _iban(account)
    if status != "VALID":
        return "UNREADABLE", None, None

    amount_minor = None
    if amount:
        match = _EPC_AMOUNT.fullmatch(amount)
        if not match:
            return "UNREADABLE", None, None
        amount_minor = 100 * int(match[1]) + int((match[2] or "").ljust(2, "0"))
        if amount_minor == 0:
            return "UNREADABLE", None, None
    return "PARSED", iban, amount_minor


def _is_minor(value):
    return type(value) is int and abs(value) <= _MAX_MINOR


def _compare_qr(review, printed_iban, iban_format):
    if review.get("qr_unreadable") is True:
        return "UNREADABLE", "UNREADABLE"
    state, qr_iban, qr_amount = _epc(review.get("qr_payload"))
    if state != "PARSED":
        return state, state

    if printed_iban is not None:
        payee = "MATCH" if printed_iban == qr_iban else "MISMATCH"
    else:
        payee = "FIELD_ABSENT" if iban_format == "ABSENT" else "UNREADABLE"

    amount = review.get("printed_amount_minor")
    currency = review.get("currency")
    if qr_amount is None or amount is None or currency is None:
        return payee, "FIELD_ABSENT"
    if not _is_minor(amount) or not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
        return payee, "UNREADABLE"
    return payee, "MATCH" if (qr_amount, "EUR") == (amount, currency) else "MISMATCH"


def _arithmetic(review):
    """Optional line_items_minor must represent the complete signed sum for the total."""
    if "line_items_minor" not in review:
        return "NOT_CHECKED"
    lines = review["line_items_minor"]
    total = review.get("printed_amount_minor")
    if not isinstance(lines, (list, tuple)) or not lines or len(lines) > 1000:
        return "UNREADABLE"
    if not _is_minor(total) or not all(_is_minor(value) for value in lines):
        return "UNREADABLE"
    return "MATCH" if sum(lines) == total else "MISMATCH"


def _reference_status(record, day):
    if not isinstance(record.source_url, str) or not isinstance(record.source_sha256, str):
        return "UNREVIEWED"
    try:
        url = urlsplit(record.source_url)
    except ValueError:
        return "UNREVIEWED"
    if (
        record.review_status != "REVIEWED" or url.scheme != "https" or not url.hostname
        or url.username is not None or url.password is not None
        or not re.fullmatch(r"[0-9a-f]{64}", record.source_sha256)
        or not all(type(value) is date for value in (record.retrieved_on, record.review_by))
        or any(type(value) is not date for value in (record.effective_from, record.effective_until)
               if value is not None)
    ):
        return "UNREVIEWED"
    if not record.retrieved_on <= day <= record.review_by:
        return "OUT_OF_DATE"
    if (record.effective_from and day < record.effective_from) or (
        record.effective_until and day > record.effective_until
    ):
        return "OUT_OF_DATE"
    return "CURRENT"


def _account_reference(records, scope, iban, day):
    if not iban:
        return "NOT_CHECKED", "verification_required", []
    sources = []
    accounts = set()
    for record in records:
        if scope is None or (record.issuer_id, record.payment_purpose) != scope:
            continue
        status = _reference_status(record, day)
        _, account, _ = _iban(record.iban)
        if status == "UNREVIEWED" or account is None:
            continue
        if status == "CURRENT":
            accounts.add(account)
        sources.append({
            "issuer_id": record.issuer_id, "payment_purpose": record.payment_purpose,
            "source_url": record.source_url, "source_sha256": record.source_sha256,
            "retrieved_on": record.retrieved_on.isoformat(),
            "review_by": record.review_by.isoformat(), "status": status,
            "effective_from": record.effective_from.isoformat() if record.effective_from else None,
            "effective_until": record.effective_until.isoformat() if record.effective_until else None,
        })
    if not accounts:
        return "NO_TRUSTED_RECORD", "verification_required", sources
    if len(accounts) > 1:
        return "NOT_CHECKED", "verification_required", sources
    if iban in accounts:
        return "MATCHED_TRUSTED_RECORD", "scoped_source_match", sources
    return "DIFFERS_FROM_TRUSTED_RECORD", "source_conflict", sources


def check_invoice(review: dict, *, trusted_records=(), trusted_scope=None, as_of=None) -> dict:
    """Compare local observations without mutating them or establishing the debt.

    Only the caller's independent catalog and exact (issuer_id, payment_purpose)
    tuple can supply a payee reference. The review dictionary supplies observations.
    """
    uncertain = review.get("evidence_conflict") is True or review.get("extraction_uncertain") is True
    iban_format, printed_iban, format_detail = _iban(review.get("printed_iban"))
    payee, amount = _compare_qr(review, printed_iban, iban_format)
    arithmetic = _arithmetic(review)
    if uncertain:
        if iban_format != "ABSENT":
            iban_format = "UNREADABLE"
        payee = "NOT_CHECKED"
        amount = "NOT_CHECKED"
        arithmetic = "NOT_CHECKED"
        printed_iban = None
        consistency = "ocr_confirmation_required"
    elif "MISMATCH" in (payee, amount, arithmetic) or iban_format == "INVALID":
        consistency = "inconsistent"
    elif (payee == amount == "MATCH" and arithmetic != "UNREADABLE") or (
        arithmetic == "MATCH" and (payee, amount) == ("NO_QR", "NO_QR") and iban_format == "VALID"
    ):
        consistency = "consistent"
    else:
        consistency = "not_checked"

    day = as_of if as_of is not None else date.today()
    reference, authentication, sources = _account_reference(
        trusted_records, trusted_scope, printed_iban, day,
    )
    debt = "not_determined"
    if review.get("debt_disputed") is True:
        debt = "user_disputed"
    elif review.get("supporting_documents_identified") is True:
        debt = "supporting_documents_identified"
    return {
        "internal_consistency": consistency,
        "issuer_authentication": authentication,
        "debt_validity": debt,
        "procedural_urgency": "not_assessed",
        "iban_format": iban_format,
        "iban_format_detail": format_detail,
        "printed_qr_payee": payee,
        "printed_qr_amount": amount,
        "payee_reference": reference,
        "payee_sources": sources,
        "arithmetic": arithmetic,
    }
