"""Build a scaffold receipt from local facts and explicit evidence gaps."""

from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import shutil

from .case import CASE_SCHEMA_VERSION
from .drafts import DRAFT_CATALOG
from .rules import CALENDAR_VERSION
from .runtime import runtime_status


_REQUIRED_FIXTURES = tuple(f"F{number:02d}" for number in range(1, 25))
_EXPLANATION_LANGUAGES = ("en", "de", "tr", "ar-SY", "pl", "es", "fr", "ro", "it")


def _json_sha256(value: object) -> str:
    canonical = json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(canonical.encode("ascii")).hexdigest()


def _usable_memory() -> dict:
    try:
        with Path("/proc/meminfo").open(encoding="ascii") as info:
            for line in info:
                field, _, value = line.partition(":")
                if field == "MemTotal":
                    return {"bytes": int(value.split()[0]) * 1024, "source": "/proc/meminfo MemTotal"}
    except OSError:
        pass

    try:
        pages = os.sysconf("SC_PHYS_PAGES")
        page_size = os.sysconf("SC_PAGE_SIZE")
        if pages > 0 and page_size > 0:
            return {"bytes": pages * page_size, "source": "sysconf physical pages"}
    except (AttributeError, OSError, ValueError):
        pass
    return {"bytes": None, "source": None}


def _cpu_model() -> str | None:
    try:
        with Path("/proc/cpuinfo").open(encoding="utf-8", errors="replace") as info:
            for line in info:
                field, _, value = line.partition(":")
                if field.strip() == "model name":
                    return value.strip()
    except OSError:
        pass
    return None


def _local_host() -> dict:
    host = platform.uname()
    return {
        "scope": "receipt_process_host",
        "os": host.system,
        "os_release": host.release,
        "os_build": host.version,
        "architecture": host.machine,
        "cpu_model": _cpu_model(),
        "logical_cpu_count": os.cpu_count(),
        "usable_ram": _usable_memory(),
        "python_implementation": platform.python_implementation(),
        "python_version": platform.python_version(),
        "software": _installed_software(),
    }


def _installed_software() -> dict:
    packages = {}
    for package in ("Pillow", "docling", "docling-core", "gliner2", "torch", "transformers"):
        try:
            packages[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            packages[package] = None
    return {
        "python_distributions": packages,
        "executables_on_path": {
            name: shutil.which(name) is not None
            for name in ("gaia", "lemonade", "lemond", "pdfinfo", "prlimit", "git", "gh")
        },
    }


def _local_code_hashes() -> dict:
    directory = Path(__file__).parent
    hashes = {}
    paths = sorted(directory.glob("*.py")) + [
        directory / "ui" / filename for filename in ("index.html", "app.js", "app.css")
    ]
    for path in paths:
        try:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            digest = None
        hashes["amtlotse/" + path.relative_to(directory).as_posix()] = digest
    return hashes


def _fixture_results(catalog: dict) -> dict:
    if not isinstance(catalog, dict) or not isinstance(catalog.get("fixtures"), list):
        raise ValueError("Expected a fixture catalog with a fixtures array")
    results = []
    seen = set()
    for fixture in catalog["fixtures"]:
        fixture_id = fixture.get("id") if isinstance(fixture, dict) else None
        if not isinstance(fixture_id, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]{0,63}", fixture_id):
            raise ValueError("Each fixture requires a valid ID")
        if fixture_id in seen:
            raise ValueError(f"Duplicate fixture ID {fixture_id}")
        seen.add(fixture_id)
        results.append({
            "id": fixture_id,
            "definition_sha256": _json_sha256(fixture),
            "status": "UNQUALIFIED",
            "result": "NOT_RUN",
        })
    return {
        "catalog_sha256": _json_sha256(catalog),
        "hash_scope": "canonical JSON definitions",
        "catalog_count": len(results),
        "executed_count": 0,
        "missing_required_ids": [fixture_id for fixture_id in _REQUIRED_FIXTURES if fixture_id not in seen],
        "results": results,
    }


def build_receipt(profile: dict, fixtures: dict) -> dict:
    """Report what was observed without training, serving, or fixture execution.

    Hashes cover the supplied JSON values and local application source files.
    Fixture PDF/image hashes and the target installation facts require a
    separate run against the actual artifacts and application path.
    """
    runtime = runtime_status(profile)
    return {
        "schema_version": "amtlotse.qualification.v1",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "status": runtime["status"],
        "profile": runtime["profile"],
        "profile_definition_sha256": _json_sha256(profile),
        "local_host": _local_host(),
        "target_host": {
            "status": "UNVERIFIED",
            "machine": None,
            "os_build": None,
            "usable_ram_bytes": None,
            "driver_versions": None,
        },
        "code_sha256": _local_code_hashes(),
        "runtime": runtime,
        "application_versions": {
            "case_schema": CASE_SCHEMA_VERSION,
            "date_rules": CALENDAR_VERSION,
            "templates": {name: template.version for name, template in DRAFT_CATALOG.items()},
            "corpus": None,
        },
        "fixtures": _fixture_results(fixtures),
        "language_review": [
            {"language": language, "content": "explanation", "status": "UNQUALIFIED"}
            for language in _EXPLANATION_LANGUAGES
        ] + [{"language": "de", "content": "formal_correspondence", "status": "UNQUALIFIED"}],
        "measurements": {
            "status": "UNMEASURED",
            "cold_trials": 0,
            "warm_trials": 0,
            "required_cold_trials_per_demo": 1,
            "required_warm_trials_per_demo": 5,
            "timings_ms": {
                "cold_startup": None,
                "extraction": None,
                "retrieval": None,
                "generation": None,
                "pii_screening": None,
                "first_useful_result": None,
                "complete_result": None,
            },
            "peak_physical_memory_bytes": None,
            "peak_device_allocation_bytes": None,
            "physical_memory_limit_pct_of_usable_ram": 85,
        },
        "network_evidence": {
            "enforcement": runtime["network"]["core_os_enforcement"],
            "egress_measurement": "UNMEASURED",
            "measurement_scope": None,
            "observed_attempts": None,
            "successful_egress_bytes": None,
        },
        "external_attempts": [],
        "disabled_capabilities": [row["id"] for row in runtime["capabilities"] if row["status"] == "DISABLED"],
        "blockers": [
            {"id": row["id"], "reason": row["reason"]}
            for row in runtime["capabilities"]
            if row["status"] == "BLOCKED"
        ],
    }
