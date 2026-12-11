import http.client
import json
import struct
import tempfile
import threading
import unittest
import zlib
from contextlib import closing
from pathlib import Path
from urllib.parse import quote

from amtlotse.case import CaseStore
from amtlotse.qualification import build_receipt
from amtlotse.runtime import load_profile, runtime_status
from amtlotse.web import AmtLotseServer


ROOT = Path(__file__).resolve().parents[1]


def _chunk(kind, payload):
    return (
        struct.pack(">I", len(payload)) + kind + payload
        + struct.pack(">I", zlib.crc32(kind + payload))
    )


PNG = (
    b"\x89PNG\r\n\x1a\n"
    + _chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
    + _chunk(b"IDAT", zlib.compress(b"\x00\xff\xff\xff"))
    + _chunk(b"IEND", b"")
)


class LocalWorkflowTest(unittest.TestCase):
    def setUp(self):
        self.data = tempfile.TemporaryDirectory()
        self.addCleanup(self.data.cleanup)
        profile = load_profile(ROOT / "config" / "target.json")
        cases = CaseStore(Path(self.data.name), runtime_status(profile))
        self.server = AmtLotseServer(0, cases)
        self.addCleanup(self.server.server_close)
        thread = threading.Thread(target=self.server.serve_forever)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.server.shutdown)
        self.origin = self.server.origin
        status, body, headers = self.request("GET", "/api/session")
        self.assertEqual(status, 200)
        self.cookie = headers["Set-Cookie"].split(";", 1)[0]
        self.token = json.loads(body)["csrf_token"]

    def request(self, method, path, body=None, headers=None):
        with closing(http.client.HTTPConnection(*self.server.server_address, timeout=5)) as conn:
            conn.request(method, path, body=body, headers=headers or {})
            reply = conn.getresponse()
            return reply.status, reply.read(), dict(reply.getheaders())

    def action_headers(self):
        return {
            "Origin": self.origin,
            "Cookie": self.cookie,
            "X-CSRF-Token": self.token,
        }

    def upload(self, name="Sample.png", data=PNG, mime="image/png"):
        headers = {
            **self.action_headers(),
            "X-Document-Name": quote(name),
            "Content-Type": mime,
        }
        status, body, _ = self.request("POST", "/api/cases", data, headers)
        self.assertEqual(status, 201, body)
        return json.loads(body)

    def post_json(self, path, values):
        status, body, _ = self.request(
            "POST", path, json.dumps(values),
            {**self.action_headers(), "Content-Type": "application/json"},
        )
        return status, json.loads(body)

    def test_invoice_review_preserves_original_and_minimizes_preview(self):
        original = self.upload("Private sample.png")
        case_id = original["identity"]["case_id"]
        path = f"/api/cases/{case_id}"
        iban = "DE36000000000000000000"
        qr = f"BCD\n002\n1\nSCT\n\nSynthetic Payee\n{iban}\nEUR10.00"
        status, reviewed = self.post_json(f"{path}/review", {
            "case_revision": 1,
            "kind": "OFFICIAL_LOOKING_INVOICE",
            "printed_iban": iban,
            "printed_amount_minor": 1000,
            "currency": "EUR",
            "qr_payload": qr,
        })
        self.assertEqual(status, 200, reviewed)
        self.assertEqual(reviewed["identity"]["case_revision"], 2)
        self.assertEqual(reviewed["identity"]["sha256"], original["identity"]["sha256"])
        self.assertEqual(reviewed["invoice_axes"]["internal_consistency"], "consistent")
        self.assertEqual(reviewed["invoice_axes"]["issuer_authentication"], "verification_required")
        self.assertEqual(reviewed["invoice_axes"]["debt_validity"], "not_determined")
        stored = next(Path(self.data.name).glob(f"*/{case_id}/original"))
        self.assertEqual(stored.read_bytes(), PNG)

        status, packet = self.post_json(f"{path}/preview", {
            "case_revision": 2, "purpose": "INVOICE_SECOND_LOOK",
        })
        self.assertEqual(status, 200, packet)
        self.assertEqual(packet["status"], "DISABLED")
        self.assertEqual(packet["mode"], "OFFLINE_LOCAL")
        outbound = packet["outbound_json"]
        self.assertEqual(json.loads(outbound)["checks"]["printed_qr_payee"], "MATCH")
        for private in (iban, "Synthetic Payee", "Private sample.png", "1000", case_id, original["identity"]["sha256"]):
            self.assertNotIn(private, outbound)

        status, _ = self.post_json(f"{path}/preview", {
            "case_revision": 1, "purpose": "INVOICE_SECOND_LOOK",
        })
        self.assertEqual(status, 409)
        status, _, _ = self.request("DELETE", path, headers=self.action_headers())
        self.assertEqual(status, 204)
        self.assertFalse(stored.exists())

    def test_court_date_and_draft_require_confirmations(self):
        original = self.upload()
        path = f"/api/cases/{original['identity']['case_id']}/review"
        facts = {
            "kind": "MAHNBESCHEID",
            "delivery_method": "FORMAL_SERVICE_DE",
            "document_date": "2026-11-20",
            "calendar_jurisdiction": "DE-BE",
            "court_name": "Amtsgericht Mitte",
            "competent_court_confirmed": True,
            "rights_instruction_confirmed": True,
            "draft_family": "court_form_guidance",
        }
        status, awaiting = self.post_json(path, {"case_revision": 1, **facts})
        self.assertEqual(status, 200, awaiting)
        self.assertEqual(awaiting["legal_result"]["status"], "NEEDS_CONFIRMATION")
        self.assertIn("formal_service_date", awaiting["legal_result"]["missing"])
        self.assertIsNone(awaiting["draft"])

        status, reviewed = self.post_json(path, {
            "case_revision": 2,
            "formal_service_date": "2026-12-01",
            "case_reference": "SYNTHETIC-EVIDENCE",
            "objection_scope": "partial",
            "disputed_part": "einen Teil der Hauptforderung",
            "draft_confirmed_fields": [
                "court_name", "case_reference", "rights_instruction_confirmed",
                "competent_court_confirmed", "objection_scope", "disputed_part",
            ],
        })
        self.assertEqual(status, 200, reviewed)
        self.assertEqual(reviewed["legal_result"]["status"], "CALCULATED_CONDITIONAL")
        self.assertEqual(reviewed["delivery"]["calculated_deadline"], "2026-12-15")
        self.assertIn("Widerspruch", reviewed["draft"]["body_de"])
        self.assertEqual(reviewed["draft"]["case_revision"], 3)

        status, edited = self.post_json(path, {
            "case_revision": 3, "case_reference": "CORRECTED-SYNTHETIC-EVIDENCE",
        })
        self.assertEqual(status, 200, edited)
        self.assertIsNone(edited["draft"])

    def test_origin_token_and_upload_checks(self):
        status, _, headers = self.request("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
        headers = {
            **self.action_headers(), "X-Document-Name": "x.png", "Content-Type": "image/png",
        }
        for invalid in (
            {"Origin": "http://example.test"},
            {"X-CSRF-Token": "unknown"},
            {"Host": "example.test"},
        ):
            status, _, _ = self.request("POST", "/api/cases", PNG, {**headers, **invalid})
            self.assertEqual(status, 403)
        status, _, _ = self.request("POST", "/api/cases", b"not an image", headers)
        self.assertEqual(status, 400)
        self.assertEqual(list(Path(self.data.name).iterdir()), [])


class QualificationReceiptTest(unittest.TestCase):
    def test_catalog_is_declared_but_live_execution_is_unmeasured(self):
        profile = load_profile(ROOT / "config" / "target.json")
        fixtures = json.loads((ROOT / "fixtures" / "acceptance.json").read_text(encoding="utf-8"))
        receipt = build_receipt(profile, fixtures)
        self.assertEqual(receipt["status"], "REQUESTED_STACK_BLOCKED")
        self.assertEqual(receipt["fixtures"]["catalog_count"], 24)
        self.assertEqual(receipt["fixtures"]["executed_count"], 0)
        self.assertEqual(receipt["fixtures"]["missing_required_ids"], [])
        self.assertEqual(receipt["measurements"]["cold_trials"], 0)
        self.assertEqual(receipt["measurements"]["warm_trials"], 0)


if __name__ == "__main__":
    unittest.main()
