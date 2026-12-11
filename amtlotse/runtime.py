"""Contracts for the requested stack and a local status report.

Installed adapters accept only explicitly provisioned artifacts. Before any
case processing, record the repository revision, artifact filename, SHA-256,
license, tokenizer revision, package/build/commit, backend, device, arithmetic,
effective limits, and retained probe results in `verified_installation`.
In this scaffold, loading a profile and reporting status are local operations.
"""

from copy import deepcopy
from ipaddress import ip_address
import json
from pathlib import Path
import re
from urllib.parse import urlsplit


_REQUESTED_ADAPTERS = {
    "gaia": (
        "amd/gaia",
        "Wire the six typed tools into the installed local GAIA path and verify dispatch, "
        "timeout, cancellation, and network policy.",
    ),
    "lemonade": (
        "lemonade-sdk/lemonade",
        "Verify the preinstalled server and its effective device, context, batch, and microbatch configuration.",
    ),
    "nanbeige": (
        "Nanbeige/Nanbeige4.2-3B",
        "Pin the served artifact and probe bounded generation, schema handling, and thinking controls "
        "via GAIA and Lemonade.",
    ),
    "docling": (
        "docling-project/docling",
        "Pin Docling 2 and qualify native text and layout against visible pages and table regression fixtures.",
    ),
    "nemotron": (
        "nvidia/Nemotron-3.5-Parse",
        "Qualify the native adapter on the target backend with synthetic page input, provenance, "
        "truncation checks, and crop/rotation transforms.",
    ),
    "embeddinggemma": (
        "google/embeddinggemma-2",
        "Pin the tokenizer and text recipe, verify non-FP16 activations and the effective embedding capability, "
        "and probe prefix, size, and finite vector output.",
    ),
    "gliner2": (
        "fastino/GLiNER2-Guardrails-PII-Multi",
        "Pin the local CPU package, checkpoint, label inventory, thresholds, and offset convention, "
        "then test complete span coverage by source language and script.",
    ),
}
_OFFLINE = "OFFLINE_LOCAL"
_LIMIT_CEILINGS = {
    "upload_bytes": 20 * 1024 * 1024,
    "pages_per_upload": 10,
    "pixels_per_page": 20_000_000,
    "retained_pixels_per_job": 60_000_000,
    "active_jobs": 1,
    "queued_jobs": 2,
    "extraction_page_seconds": 90,
    "generation_seconds": 30,
    "pii_seconds": 20,
    "retrieval_seconds": 10,
    "local_job_seconds": 180,
    "provider_attempt_seconds": 60,
    "generation_context_tokens": 8192,
    "embedding_sequence_tokens": 1024,
    "local_format_repair_attempts": 1,
    "pii_cpu_threads": 2,
}


def _object(**fields: dict) -> dict:
    return {
        "type": "object",
        "properties": fields,
        "required": list(fields),
        "additionalProperties": False,
    }


def _array(items: dict, max_items: int) -> dict:
    return {"type": "array", "items": items, "maxItems": max_items}


def _enum(*values: str) -> dict:
    return {"type": "string", "enum": list(values)}


_ID = {"type": "string", "pattern": "^[A-Za-z0-9_][A-Za-z0-9_-]{0,63}$", "maxLength": 64}
_PAGE = {"type": "integer", "minimum": 1, "maximum": 10}
_TEXT = {"type": "string", "maxLength": 4096}
_EVIDENCE_IDS = _array(_ID, 16)
_CASE = {"case_id": _ID, "case_revision": {"type": "integer", "minimum": 1}}
_KIND = _enum(
    "TAX_DECISION", "LEA_REQUEST", "BROADCASTING_REMINDER", "BROADCASTING_DECISION",
    "PRIVATE_INVOICE", "PRIVATE_REMINDER", "OFFICIAL_LOOKING_INVOICE", "REGISTER_OFFER",
    "COLLECTION_NOTICE", "MAHNBESCHEID", "VOLLSTRECKUNGSBESCHEID", "OTHER", "UNKNOWN",
)
_FIELD = _enum(
    "claimed_issuer", "document_date", "dispatch_date", "actual_receipt_date",
    "formal_service_date", "explicit_response_date", "rights_instruction",
    "case_reference", "printed_payee_account", "printed_amount", "qr_payee_account",
    "qr_amount", "requested_action",
)
_DRAFT_ACTION = _enum(
    "lea_document_response", "tax_objection", "suspension_request",
    "request_itemization", "request_payment_verification",
)


def _tool(input_schema: dict, output_schema: dict, timeout_seconds: int, max_result_bytes: int) -> dict:
    return {
        "input_schema": input_schema,
        "output_schema": output_schema,
        "timeout_seconds": timeout_seconds,
        "max_result_bytes": max_result_bytes,
    }


_GAIA_TOOLS = {
    "classify_document": _tool(
        _object(**_CASE),
        _object(kind=_KIND, evidence_ids=_EVIDENCE_IDS),
        30, 4096,
    ),
    "propose_field_candidates": _tool(
        _object(**_CASE, fields=_array(_FIELD, 13)),
        _object(candidates=_array(_object(field=_FIELD, raw_text=_TEXT, evidence_ids=_EVIDENCE_IDS), 20)),
        30, 24 * 1024,
    ),
    "retrieve_evidence": _tool(
        _object(**_CASE, evidence_ids=_EVIDENCE_IDS),
        _object(evidence=_array(_object(id=_ID, page=_PAGE, text=_TEXT), 16)),
        10, 24 * 1024,
    ),
    "retrieve_curated_passages": _tool(
        _object(**_CASE, query={"type": "string", "minLength": 1, "maxLength": 1024}),
        _object(passages=_array(_object(source_id=_ID, passage_id=_ID, text=_TEXT), 5)),
        10, 24 * 1024,
    ),
    "run_deterministic_checks": _tool(
        _object(**_CASE),
        _object(findings=_array(_object(code=_ID, evidence_ids=_EVIDENCE_IDS), 24)),
        10, 24 * 1024,
    ),
    "render_eligible_draft": _tool(
        _object(**_CASE, action=_DRAFT_ACTION),
        _object(
            state=_enum("DRAFTED", "INELIGIBLE", "NEEDS_CONFIRMATION"),
            paragraphs_de=_array(_TEXT, 12),
            evidence_ids=_EVIDENCE_IDS,
        ),
        10, 24 * 1024,
    ),
}


def gaia_tool_registry() -> dict:
    """Return closed tool schemas and per-call ceilings for the installed adapter.

    The adapter must bind exactly these names, validate both schemas and count
    serialized UTF-8 bytes before returning a result. Pass the current case
    and cancellation context outside model control, enforce the lower job,
    stage and call limits, and reject stale/foreign case references. Draft
    actions require local eligibility and user selection. IDs refer only to
    app-owned records. Retrieved text stays local and has no dispatch authority.
    """
    return deepcopy(_GAIA_TOOLS)


def validate_loopback_endpoint(endpoint: str) -> None:
    """Accept an explicit local HTTP(S) listener without DNS or user info.

    Future adapters must disable proxy and redirect handling, use an explicit
    timeout and prove that the local peer is the preinstalled service. A local
    address alone does not establish process identity or block service egress.
    """
    if not isinstance(endpoint, str) or not re.fullmatch(r"[!-~]+", endpoint):
        raise ValueError("Adapter endpoint must be a loopback HTTP(S) URL")
    try:
        parts = urlsplit(endpoint)
        address = ip_address(parts.hostname or "")
        port = parts.port
    except ValueError:
        raise ValueError("Adapter endpoint requires a numeric loopback address and explicit port") from None
    host = f"[{address}]" if address.version == 6 else str(address)
    if (
        parts.scheme not in {"http", "https"}
        or not address.is_loopback
        or port is None or port == 0
        or "%" in parts.netloc
        or parts.netloc != f"{host}:{port}"
        or not re.fullmatch(r"(?:/[A-Za-z0-9_-]+)*/?", parts.path)
        or "?" in endpoint or "#" in endpoint
    ):
        raise ValueError("Adapter endpoint must use a canonical loopback address and a plain path")


def _validate_profile(profile: dict) -> None:
    if not isinstance(profile, dict) or profile.get("schema_version") != "amtlotse.target.v1":
        raise ValueError("Expected an amtlotse.target.v1 profile")
    if not isinstance(profile.get("id"), str) or not re.fullmatch(_ID["pattern"], profile["id"]):
        raise ValueError("Invalid target profile ID")
    if profile.get("default_network_mode") != _OFFLINE:
        raise ValueError("The target profile must default to OFFLINE_LOCAL")
    limits = profile.get("limits")
    if not isinstance(limits, dict) or limits.keys() != _LIMIT_CEILINGS.keys():
        raise ValueError("The target profile must declare all stage limits")
    for key, ceiling in _LIMIT_CEILINGS.items():
        minimum = 0 if key in {"queued_jobs", "local_format_repair_attempts"} else 1
        if type(limits[key]) is not int or not minimum <= limits[key] <= ceiling:
            raise ValueError(f"{key} must be an integer between {minimum} and {ceiling}")
    adapters = profile.get("adapters")
    if not isinstance(adapters, dict) or adapters.keys() != _REQUESTED_ADAPTERS.keys():
        raise ValueError("The target profile must declare the exact requested adapter set")
    for adapter_id, (repository, _) in _REQUESTED_ADAPTERS.items():
        adapter = adapters[adapter_id]
        if not isinstance(adapter, dict) or adapter.get("repository") != repository:
            raise ValueError(f"{adapter_id} requires {repository}")
        if adapter.get("endpoint") is not None:
            validate_loopback_endpoint(adapter["endpoint"])


def load_profile(path: Path) -> dict:
    """Read the explicit target manifest without discovering or contacting a runtime."""
    profile = json.loads(path.read_text(encoding="utf-8"))
    _validate_profile(profile)
    return profile


def _adapter_rows(profile: dict) -> list[dict]:
    # Pin Lemonade's actual llama.cpp build before probing Nanbeige. Check
    # effective embedding labels (Lemonade issue #1745) before any recipe repair.
    # Probe the native Nemotron page interface on the chosen AMD backend and
    # use Docling issues #3158 and #3553 as TableFormer regression fixtures.
    return [
        {
            "id": adapter_id,
            "repository": repository,
            "status": "BLOCKED",
            "reason": reason,
            "required_for_local_stack": adapter_id != "gliner2",
            "endpoint": profile["adapters"][adapter_id].get("endpoint"),
            "license": profile["adapters"][adapter_id].get("license"),
            "requested_options": deepcopy(profile["adapters"][adapter_id].get("requested_options", {})),
            "verified_installation": None,
        }
        for adapter_id, (repository, reason) in _REQUESTED_ADAPTERS.items()
    ]


def _network_status() -> dict:
    return {
        "mode": _OFFLINE,
        "core_external_egress_allowed": False,
        "core_os_enforcement": "UNVERIFIED",
        "broker_egress_allowed": False,
        "broker_modes": {
            "PUBLIC_OFFICIAL_LOOKUP": {
                "status": "DISABLED",
                "requires": [
                    "isolated broker with a destination allowlist and no case-store mount",
                    "registered official route ID, public issuer-directory ID, and verification purpose",
                    "review and one-use approval of the exact request",
                ],
            },
            "CLOUD_SECOND_OPINION": {
                "status": "DISABLED",
                "requires": [
                    "isolated broker with a pinned provider profile and no case-store mount",
                    "qualified local PII coverage and minimized closed-schema request",
                    "one-use exact-body approval bound to the current revisions and provider/model",
                ],
            },
        },
        "approval_ttl_seconds": 300,
        "revoke_unused_approvals_on_offline": True,
        "automatic_retry": False,
        "shared_broker_requirements": [
            "authenticated TLS and destination checks including redirects and resolved addresses",
            "deny private-network and metadata destinations",
            "keep original documents, free text, and private identifiers in the local core",
        ],
    }


def runtime_status(profile: dict) -> dict:
    """Report the scaffold's capability and policy gates without probing services."""
    _validate_profile(profile)
    adapters = _adapter_rows(profile)
    return {
        "schema_version": "amtlotse.runtime-status.v1",
        "profile": profile["id"],
        "status": "REQUESTED_STACK_BLOCKED",
        "capabilities": [
            {"id": "requested_local_stack", "status": "BLOCKED", "reason": "The requested adapters have not been verified through the application on the target."},
            *({key: row[key] for key in ("id", "status", "reason")} for row in adapters),
            {"id": "local_invoice_checks", "status": "UNQUALIFIED", "reason": "No end-to-end fixture execution is recorded by this scaffold."},
            {"id": "local_scrub_preview", "status": "BLOCKED", "reason": "Local GLiNER2 span coverage has not been qualified."},
            {"id": "public_official_lookup", "status": "DISABLED", "reason": "The isolated public lookup broker is disabled."},
            {"id": "commercial_second_opinion", "status": "DISABLED", "reason": "The isolated provider transport is disabled."},
            {"id": "optional_npu", "status": "DISABLED", "reason": "No model and backend routing was verified for the target NPU."},
            {"id": "nemotron_dflash", "status": "DISABLED", "reason": "DFlash is outside the initial Nemotron recipe."},
        ],
        "adapters": adapters,
        "limits": dict(profile["limits"]),
        "network": _network_status(),
        "gaia_tools": gaia_tool_registry(),
        "reference_builds": deepcopy(profile.get("reference_builds", {})),
    }
