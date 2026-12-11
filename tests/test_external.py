import hashlib
import json
import unittest
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from threading import Barrier, Event

from amtlotse.external import (
    ApprovalBinding,
    TicketRegistry,
    build_packet,
    packet_bytes,
    validate_response,
)


CHECKS = {
    "extraction_quality": "SUFFICIENT",
    "claimed_issuer_directory": "MATCHED_CLAIM",
    "payee_reference": "NO_TRUSTED_RECORD",
    "iban_format": "VALID",
    "printed_qr_payee": "MATCH",
    "printed_qr_amount": "MATCH",
    "visible_embedded_text": "NO_TEXT_LAYER",
    "transaction_recognized": "NO",
    "pressure_language": "OBSERVED",
    "deadline_inputs": "INCOMPLETE",
}
PURPOSE = "INVOICE_SECOND_LOOK"
PII = "Synthetic Person, Demo Street 12, 2026-12-11, 12.34 EUR, invoice.pdf"


class PacketTests(unittest.TestCase):
    def test_exact_canonical_packet(self):
        checks = dict(reversed(list(CHECKS.items())))
        packet = build_packet("REGISTER_OFFER", checks, PURPOSE)
        packet = dict(reversed(list(packet.items())))
        packet["checks"] = dict(reversed(list(packet["checks"].items())))
        self.assertEqual(
            packet_bytes(packet),
            b'{"schema_version":"amtlotse.cloud-review.v1","purpose":"INVOICE_SECOND_LOOK",'
            b'"jurisdiction":"DE_BE","document_kind":"OFFICIAL_LOOKING_INVOICE",'
            b'"checks":{"extraction_quality":"SUFFICIENT","claimed_issuer_directory":"MATCHED_CLAIM",'
            b'"payee_reference":"NO_TRUSTED_RECORD","iban_format":"VALID","printed_qr_payee":"MATCH",'
            b'"printed_qr_amount":"MATCH","visible_embedded_text":"NO_TEXT_LAYER",'
            b'"transaction_recognized":"NO","pressure_language":"OBSERVED",'
            b'"deadline_inputs":"INCOMPLETE"},"requested_outputs":["ALTERNATIVE_INTERPRETATIONS",'
            b'"MISSING_EVIDENCE","FOLLOWUP_QUESTIONS"]}',
        )

    def test_local_kind_mapping(self):
        groups = {
            "ADMINISTRATIVE_NOTICE": (
                "TAX_DECISION", "LEA_REQUEST", "BROADCASTING_REMINDER", "BROADCASTING_DECISION",
            ),
            "INVOICE": ("PRIVATE_INVOICE",),
            "PRIVATE_REMINDER": ("PRIVATE_REMINDER",),
            "COLLECTION_NOTICE": ("COLLECTION_NOTICE",),
            "OFFICIAL_LOOKING_INVOICE": ("OFFICIAL_LOOKING_INVOICE", "REGISTER_OFFER"),
            "COURT_DOCUMENT": ("MAHNBESCHEID", "VOLLSTRECKUNGSBESCHEID"),
            "UNKNOWN": ("OTHER", "UNKNOWN"),
        }
        for expected, kinds in groups.items():
            for kind in kinds:
                with self.subTest(kind=kind):
                    packet = build_packet(kind, CHECKS, "TRIAGE_COMPLETENESS")
                    self.assertEqual(packet["document_kind"], expected)
        for invalid in ("unrecognized", "COURT_DOCUMENT", None):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                build_packet(invalid, CHECKS, PURPOSE)

    def test_each_check_is_mandatory_and_enum_only(self):
        for field in CHECKS:
            incomplete = CHECKS.copy()
            incomplete.pop(field)
            with self.subTest(missing=field), self.assertRaises(ValueError):
                build_packet("PRIVATE_INVOICE", incomplete, PURPOSE)
            for invalid in (PII, CHECKS[field].lower(), True, None, [CHECKS[field]]):
                with self.subTest(check=field, invalid=invalid), self.assertRaises(ValueError):
                    build_packet("PRIVATE_INVOICE", CHECKS | {field: invalid}, PURPOSE)

    def test_extra_properties_and_mutated_preview_are_rejected(self):
        packet = build_packet("PRIVATE_INVOICE", CHECKS, PURPOSE)
        for key in ("ocr", "filename", "amount", "source_hash", "history", "token"):
            with self.subTest(key=key):
                with self.assertRaises(ValueError):
                    build_packet("PRIVATE_INVOICE", CHECKS | {key: PII}, PURPOSE)
                with self.assertRaises(ValueError):
                    packet_bytes(packet | {key: PII})
        for field, invalid in {
            "schema_version": "2",
            "purpose": PII,
            "jurisdiction": "DE_HH",
            "document_kind": "PRIVATE_INVOICE",
            "checks": CHECKS | {"iban_format": PII},
            "requested_outputs": list(reversed(packet["requested_outputs"])),
        }.items():
            with self.subTest(field=field), self.assertRaises(ValueError):
                packet_bytes(packet | {field: invalid})


class ResponseTests(unittest.TestCase):
    def setUp(self):
        self.packet = build_packet("PRIVATE_INVOICE", CHECKS, PURPOSE)
        self.response = {
            "schema_version": "amtlotse.cloud-review-result.v1",
            "alternatives": [{
                "hypothesis": "INSUFFICIENT_EVIDENCE",
                "interpretation": "COMPATIBLE",
                "evidence_refs": ["payee_reference", "printed_qr_payee"],
            }],
            "missing_evidence": ["INDEPENDENT_PAYEE_CONFIRMATION"],
            "question_codes": ["CHECK_ORIGINAL_ORDER"],
        }

    def test_bounded_response_from_dict_or_json(self):
        for response in (self.response, json.dumps(self.response).encode("utf-8")):
            with self.subTest(input_type=type(response)):
                validated = validate_response(response, self.packet)
                self.assertEqual(validated, self.response)
                self.assertIsNot(validated["alternatives"], self.response["alternatives"])

    def test_context_specific_questions(self):
        for local_kind, code, applies in (
            ("PRIVATE_REMINDER", "CHECK_ORIGINAL_ORDER", True),
            ("COLLECTION_NOTICE", "CHECK_ORIGINAL_ORDER", True),
            ("REGISTER_OFFER", "CHECK_ORIGINAL_ORDER", True),
            ("TAX_DECISION", "CHECK_ORIGINAL_ORDER", False),
            ("TAX_DECISION", "SUPPLY_SERVICE_OR_DISPATCH_EVIDENCE", True),
            ("VOLLSTRECKUNGSBESCHEID", "SUPPLY_SERVICE_OR_DISPATCH_EVIDENCE", True),
            ("PRIVATE_INVOICE", "SUPPLY_SERVICE_OR_DISPATCH_EVIDENCE", False),
            ("OTHER", "SUPPLY_SERVICE_OR_DISPATCH_EVIDENCE", False),
        ):
            with self.subTest(local_kind=local_kind, code=code):
                packet = build_packet(local_kind, CHECKS, "TRIAGE_COMPLETENESS")
                response = self.response | {"question_codes": [code]}
                if applies:
                    self.assertEqual(validate_response(response, packet), response)
                else:
                    with self.assertRaises(ValueError):
                        validate_response(response, packet)

    def test_unknown_extra_repeated_and_oversized_values(self):
        alternative = self.response["alternatives"][0]
        invalid_responses = [
            self.response | {"url": "https://example.invalid"},
            self.response | {"missing_evidence": [PII]},
            self.response | {"missing_evidence": ["CLEARER_IMAGE"] * 2},
            self.response | {"missing_evidence": ["CLEARER_IMAGE"] * 6},
            self.response | {"question_codes": ["CHECK_ORIGINAL_ORDER"] * 2},
            self.response | {"alternatives": [alternative] * 2},
            self.response | {"alternatives": [alternative] * 5},
        ]
        for change in (
            {"notes": PII},
            {"interpretation": "QUALIFIED"},
            {"evidence_refs": ["source_file"]},
            {"evidence_refs": ["iban_format"] * 2},
            {"evidence_refs": []},
            {"evidence_refs": list(CHECKS)[:5]},
        ):
            invalid_responses.append(self.response | {"alternatives": [alternative | change]})
        for response in invalid_responses:
            with self.subTest(response=response), self.assertRaises(ValueError):
                validate_response(response, self.packet)

    def test_malformed_json_and_duplicate_keys(self):
        for raw in (
            b'{"schema_version":',
            b'\xff',
            '{"schema_version":"a","schema_version":"b"}',
            json.dumps(self.response).replace('"hypothesis":', '"hypothesis":"a","hypothesis":'),
            " " * 9000 + json.dumps(self.response),
        ):
            with self.assertRaises(ValueError):
                validate_response(raw, self.packet)
        packet = deepcopy(self.packet)
        packet["checks"]["filename"] = PII
        with self.assertRaises(ValueError):
            validate_response(self.response, packet)


class TicketTests(unittest.TestCase):
    def setUp(self):
        self.now = 10.0
        self.binding = ApprovalBinding(
            3, 5, "CLOUD_SECOND_OPINION", PURPOSE, "provider-profile", "a" * 64, "test-model",
        )
        self.body = packet_bytes(build_packet("PRIVATE_INVOICE", CHECKS, PURPOSE))
        self.registry = TicketRegistry(guard=lambda binding, body: True, clock=lambda: self.now)

    def test_exact_bytes_and_replay(self):
        approval = self.registry.issue(self.binding, self.body)
        self.assertEqual(approval.outbound_body_sha256, hashlib.sha256(self.body).hexdigest())
        self.assertEqual((approval.expires_at - approval.approved_at).total_seconds(), 300)
        self.assertTrue(self.registry.consume(approval.ticket, self.binding, self.body))
        self.assertFalse(self.registry.consume(approval.ticket, self.binding, self.body))

    def test_issue_requires_the_closed_request_and_matching_purpose(self):
        mismatched_binding = replace(self.binding, purpose="TRIAGE_COMPLETENESS")
        for binding, body in (
            (self.binding, json.dumps({"filename": PII}).encode("utf-8")),
            (self.binding, self.body + b"\n"),
            (mismatched_binding, self.body),
        ):
            with self.assertRaises(ValueError):
                self.registry.issue(binding, body)

    def test_one_byte_and_context_edits_invalidate_approval(self):
        changed_body = self.body.replace(b'"transaction_recognized":"NO"',
                                         b'"transaction_recognized":"N0"')
        self.assertEqual(sum(a != b for a, b in zip(self.body, changed_body)), 1)
        edits = [(self.binding, changed_body)]
        for field, value in {
            "case_revision": 4,
            "export_revision": 6,
            "purpose": "TRIAGE_COMPLETENESS",
            "provider_profile_id": "other-profile",
            "provider_profile_hash": "b" * 64,
            "model_id": "other-model",
        }.items():
            edits.append((replace(self.binding, **{field: value}), self.body))
        for binding, body in edits:
            with self.subTest(binding=binding, edited_body=body != self.body):
                ticket = self.registry.issue(self.binding, self.body).ticket
                self.assertFalse(self.registry.consume(ticket, binding, body))
                self.assertFalse(self.registry.consume(ticket, self.binding, self.body))

    def test_expiry_and_offline_revocation(self):
        expired = self.registry.issue(self.binding, self.body).ticket
        nearly_expired = self.registry.issue(self.binding, self.body).ticket
        self.now = 309.99
        self.assertTrue(self.registry.consume(nearly_expired, self.binding, self.body))
        self.now = 310.0
        self.assertFalse(self.registry.consume(expired, self.binding, self.body))
        first = self.registry.issue(self.binding, self.body).ticket
        second = self.registry.issue(self.binding, self.body).ticket
        self.registry.revoke(first)
        self.assertFalse(self.registry.consume(first, self.binding, self.body))
        self.registry.revoke()
        self.assertFalse(self.registry.consume(second, self.binding, self.body))
        with self.assertRaises(ValueError):
            replace(self.binding, mode="OFFLINE_LOCAL")

    def test_guard_must_affirm_qualification(self):
        def broken_guard(binding, body):
            raise RuntimeError("qualification check unavailable")

        for guard in (None, lambda binding, body: False, broken_guard):
            with self.subTest(guard=guard):
                registry = TicketRegistry(guard=guard)
                ticket = registry.issue(self.binding, self.body).ticket
                self.assertFalse(registry.consume(ticket, self.binding, self.body))

    def test_concurrent_consumers_have_one_success(self):
        barrier = Barrier(2, timeout=5)

        def qualify(binding, body):
            self.assertEqual(binding, self.binding)
            self.assertEqual(body, self.body)
            barrier.wait()
            return True

        registry = TicketRegistry(guard=qualify)
        ticket = registry.issue(self.binding, self.body).ticket
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(registry.consume, ticket, self.binding, self.body) for _ in range(2)]
            self.assertEqual(sorted(future.result() for future in futures), [False, True])

    def test_revocation_during_qualification_blocks_consumption(self):
        started = Event()
        finished = Event()

        def qualify(binding, body):
            started.set()
            return finished.wait(timeout=5)

        registry = TicketRegistry(guard=qualify)
        ticket = registry.issue(self.binding, self.body).ticket
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(registry.consume, ticket, self.binding, self.body)
            try:
                self.assertTrue(started.wait(timeout=5))
                registry.revoke()
            finally:
                finished.set()
            self.assertFalse(future.result())
