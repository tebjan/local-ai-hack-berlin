import hashlib
import shutil
import struct
import subprocess
import unittest
import zlib
from dataclasses import replace
from datetime import date
from io import BytesIO
from unittest.mock import patch

from amtlotse.evidence import MAX_UPLOAD_BYTES, inspect_upload
from amtlotse.invoice import TrustedPayeeRecord, check_invoice

try:
    from PIL import Image
except ImportError:
    Image = None


def _chunk(kind, payload):
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(
        ">I", zlib.crc32(kind + payload),
    )


def _png(width=1, height=1, image_data=b"\x00\xff\xff\xff"):
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + _chunk(b"IDAT", zlib.compress(image_data))
        + _chunk(b"IEND", b"")
    )


def _pdf(boxes, *, extra="", info=""):
    kids = " ".join(f"{page + 3} 0 R" for page in range(len(boxes)))
    objects = [
        "<</Type /Catalog /Pages 2 0 R>>",
        f"<</Type /Pages /Count {len(boxes)} /Kids [{kids}]>>",
        *(f"<</Type /Page /Parent 2 0 R /MediaBox [{box}] {extra}>>" for box in boxes),
        f"<</Title ({info})>>",
    ]
    data = b"%PDF-1.6\n"
    offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data += f"{index} 0 obj\n{obj}\nendobj\n".encode()
    xref = len(data)
    size = len(objects) + 1
    data += f"xref\n0 {size}\n0000000000 65535 f \n".encode()
    data += b"".join(f"{offset:010} 00000 n \n".encode() for offset in offsets)
    return data + (
        f"trailer\n<</Size {size} /Root 1 0 R /Info {size - 1} 0 R>>\nstartxref\n{xref}\n%%EOF\n"
    ).encode()


class EvidenceTest(unittest.TestCase):
    @unittest.skipUnless(Image, "requires installed Pillow")
    def test_png_jpeg_and_metadata(self):
        output = BytesIO()
        Image.new("RGB", (4, 3)).save(output, "JPEG")
        for data, mime, size in ((_png(), "image/png", (1, 1)), (output.getvalue(), "image/jpeg", (4, 3))):
            with self.subTest(mime=mime):
                result = inspect_upload(data, mime)
                self.assertEqual(result["sha256"], hashlib.sha256(data).hexdigest())
                self.assertEqual(result["mime"], mime)
                self.assertEqual(result["pages"], [{"page": 1, "width_px": size[0], "height_px": size[1]}])
                self.assertEqual(result["evidence_status"], "NOT_EXTRACTED")

    def test_mime_file_size_and_pdf_tools_fail_closed(self):
        for data, mime in [
            (_png(), "image/jpeg"), (_png(), "image/svg+xml"), (b"", "image/png"),
            (b"A" * (MAX_UPLOAD_BYTES + 1), "image/png"),
        ]:
            with self.subTest(mime=mime), self.assertRaises(ValueError):
                inspect_upload(data, mime)
        with patch("amtlotse.evidence.shutil.which", return_value=None):
            with self.assertRaisesRegex(ValueError, "requires local pdfinfo and prlimit"):
                inspect_upload(_pdf(["0 0 612 792"]), "application/pdf")

    @unittest.skipUnless(Image, "requires installed Pillow")
    def test_corrupt_png_invalid_jpeg_and_oversized_raster(self):
        for data, mime in [
            (_png()[:-12], "image/png"),
            (_png(image_data=b""), "image/png"),
            (b"\xff\xd8\xffnot a jpeg\xff\xd9", "image/jpeg"),
        ]:
            with self.subTest(mime=mime), self.assertRaises(ValueError):
                inspect_upload(data, mime)
        with self.assertRaisesRegex(ValueError, "20 megapixel"):
            inspect_upload(_png(5000, 5000), "image/png")
        output = BytesIO()
        Image.new("RGB", (2, 2)).save(
            output, "PNG", save_all=True, append_images=[Image.new("RGB", (2, 2), "red")],
        )
        with self.assertRaises(ValueError):
            inspect_upload(output.getvalue(), "image/png")

    @unittest.skipUnless(shutil.which("pdfinfo") and shutil.which("prlimit"), "requires Poppler and prlimit")
    def test_pdf_rotated_geometry_and_metadata(self):
        data = _pdf(
            ["0 0 612 792", "0 0 300 500"],
            extra="/Rotate 90 /CropBox [0 0 100 200]",
            info=r"Decoy\nPages: 93\nEncrypted: yes",
        )
        result = inspect_upload(data, "application/pdf")
        self.assertEqual(result["render_profile"], {"renderer": "pdftoppm", "dpi": 150, "box": "MediaBox"})
        first, second = result["pages"]
        self.assertEqual(first["rotation_degrees"], 90)
        self.assertEqual(second["page"], 2)
        self.assertGreaterEqual(first["width_px_upper_bound"], 1650)
        self.assertGreaterEqual(first["height_px_upper_bound"], 1275)

    @unittest.skipUnless(shutil.which("pdfinfo") and shutil.which("prlimit"), "requires Poppler and prlimit")
    def test_pdf_rejects_bad_geometry_and_excess_pages_or_pixels(self):
        cases = [
            (b"%PDF-1.5\n%%EOF\n", "geometry"),
            (_pdf(["0 0 612 792"] * 11), "10 pages"),
            (_pdf(["0 0 2200 2200"]), "20 megapixel"),
            (_pdf(["0 0 1900 1900"] * 4), "60 megapixel"),
            (_pdf(["0 0 612 792"], info="A" * 70_000), "preflight limits"),
        ]
        for payload, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                inspect_upload(payload, "application/pdf")

    def test_parser_timeout_reports_only_generic_failure(self):
        with (
            patch("amtlotse.evidence.shutil.which", side_effect=lambda name: f"/bin/{name}"),
            patch("amtlotse.evidence.subprocess.run", side_effect=subprocess.TimeoutExpired("pdfinfo", 5)),
            self.assertRaisesRegex(ValueError, "preflight limits"),
        ):
            inspect_upload(_pdf(["0 0 612 792"]), "application/pdf")


_IBAN = "DE36000000000000000000"
_AT_IBAN = "AT611904300234573201"
_REVIEW = {
    "printed_iban": "DE36 0000 0000 0000 0000 00",
    "printed_amount_minor": 1230,
    "currency": "EUR",
    "qr_payload": f"BCD\n002\n1\nSCT\n\nSynthetic payee\n{_IBAN}\nEUR12.3",
}
_DAY = date(2026, 12, 11)
_SCOPE = ("test-issuer", "test-purpose")
_RECORD = TrustedPayeeRecord(
    *_SCOPE, _IBAN, "https://example.test/official-accounts", date(2026, 12, 1),
    date(2026, 12, 31), "a" * 64, "REVIEWED",
)


class InvoiceTest(unittest.TestCase):
    def test_consistency_authentication_and_dispute_are_independent(self):
        result = check_invoice({**_REVIEW, "debt_disputed": True})
        self.assertEqual(result["internal_consistency"], "consistent")
        self.assertEqual(result["issuer_authentication"], "verification_required")
        self.assertEqual(result["debt_validity"], "user_disputed")
        self.assertEqual(result["procedural_urgency"], "not_assessed")
        self.assertEqual(result["payee_reference"], "NO_TRUSTED_RECORD")
        self.assertEqual(result["printed_qr_payee"], "MATCH")
        self.assertEqual(result["printed_qr_amount"], "MATCH")

    def test_foreign_account_and_epc_v1_with_crlf(self):
        result = check_invoice({
            **_REVIEW, "printed_iban": _AT_IBAN,
            "qr_payload": f"BCD\r\n001\r\n1\r\nSCT\r\nBANKATWW\r\nPayee\r\n{_AT_IBAN}\r\nEUR12.30",
        })
        self.assertEqual(result["iban_format"], "VALID")
        self.assertEqual(result["internal_consistency"], "consistent")

    def test_mismatches_and_arithmetic(self):
        result = check_invoice({
            **_REVIEW, "printed_iban": _AT_IBAN, "currency": "USD", "line_items_minor": [2000, -770],
        })
        self.assertEqual(result["printed_qr_payee"], "MISMATCH")
        self.assertEqual(result["printed_qr_amount"], "MISMATCH")
        self.assertEqual(result["arithmetic"], "MATCH")
        self.assertEqual(result["internal_consistency"], "inconsistent")
        self.assertEqual(check_invoice({**_REVIEW, "line_items_minor": [True]})["arithmetic"], "UNREADABLE")

    def test_unavailable_or_malformed_qr_and_iban(self):
        for payload, state in [
            (None, "NO_QR"),
            ("https://example.test", "UNSUPPORTED_FORMAT"),
            (_REVIEW["qr_payload"].replace("002\n1", "002\n2"), "UNSUPPORTED_FORMAT"),
            (_REVIEW["qr_payload"].replace("EUR12.3", "EUR0.00"), "UNREADABLE"),
            (_REVIEW["qr_payload"].replace("EUR12.3", "EUR12.300"), "UNREADABLE"),
            (_REVIEW["qr_payload"].replace("EUR12.3", ""), "FIELD_ABSENT"),
        ]:
            with self.subTest(state=state):
                self.assertEqual(check_invoice({**_REVIEW, "qr_payload": payload})["printed_qr_amount"], state)
        result = check_invoice({**_REVIEW, "printed_iban": "FI2112345600000785"})
        self.assertEqual(result["iban_format"], "UNREADABLE")
        self.assertEqual(result["iban_format_detail"], "COUNTRY_FORMAT_UNSUPPORTED")
        self.assertEqual(check_invoice({"printed_iban": "DE35000000000000000000"})["iban_format"], "INVALID")
        self.assertEqual(check_invoice({"printed_iban": "DE65A00000000000000000"})["iban_format"], "INVALID")

    def test_evidence_disagreement_blocks_even_a_scoped_reference(self):
        result = check_invoice({
            **_REVIEW, "evidence_conflict": True,
        }, trusted_records=[_RECORD], trusted_scope=_SCOPE, as_of=_DAY)
        self.assertEqual(result["internal_consistency"], "ocr_confirmation_required")
        self.assertEqual(result["printed_qr_payee"], "NOT_CHECKED")
        self.assertEqual(result["payee_reference"], "NOT_CHECKED")

    def test_reference_scope_conflict_and_freshness(self):
        different = replace(_RECORD, iban=_AT_IBAN)
        stale = replace(_RECORD, review_by=date(2026, 12, 10))
        cases = [
            ([_RECORD], _SCOPE, "MATCHED_TRUSTED_RECORD", "scoped_source_match"),
            ([different], _SCOPE, "DIFFERS_FROM_TRUSTED_RECORD", "source_conflict"),
            ([_RECORD], (_SCOPE[0], "other-purpose"), "NO_TRUSTED_RECORD", "verification_required"),
            ([_RECORD, different], _SCOPE, "NOT_CHECKED", "verification_required"),
            ([stale], _SCOPE, "NO_TRUSTED_RECORD", "verification_required"),
            ([replace(_RECORD, review_status="PENDING")], _SCOPE, "NO_TRUSTED_RECORD", "verification_required"),
        ]
        for records, scope, reference, authentication in cases:
            with self.subTest(reference=reference):
                result = check_invoice(_REVIEW, trusted_records=records, trusted_scope=scope, as_of=_DAY)
                self.assertEqual(result["payee_reference"], reference)
                self.assertEqual(result["issuer_authentication"], authentication)
                self.assertTrue(all("iban" not in source for source in result["payee_sources"]))
                if records == [stale]:
                    self.assertEqual(result["payee_sources"][0]["status"], "OUT_OF_DATE")

    def test_review_dictionary_cannot_inject_trusted_records(self):
        result = check_invoice({
            **_REVIEW, "trusted_records": [_RECORD], "trusted_scope": _SCOPE,
            "payee_reference": "MATCHED_TRUSTED_RECORD",
        })
        self.assertEqual(result["payee_reference"], "NO_TRUSTED_RECORD")


if __name__ == "__main__":
    unittest.main()
