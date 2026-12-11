import json
import unittest

from amtlotse.drafts import DRAFT_CATALOG, render_draft
from amtlotse.rules import evaluate_deadline


_TAX_REVIEW = {
    "delivery_method": "ORDINARY_POST_DE",
    "dispatch_date": "2026-12-09",
    "rights_instruction_confirmed": True,
    "later_receipt_disputed": False,
    "calendar_jurisdiction": "DE-BE",
}
_COURT_REVIEW = {
    "delivery_method": "FORMAL_SERVICE_DE",
    "formal_service_date": "2026-03-20",
    "court_name": "Amtsgericht Wedding",
    "rights_instruction_confirmed": True,
    "competent_court_confirmed": True,
    "calendar_jurisdiction": "DE-BE",
}


class DeadlineTests(unittest.TestCase):
    def test_tax_december_example_and_independent_stated_date(self):
        result = evaluate_deadline(
            "TAX_DECISION", {**_TAX_REVIEW, "explicit_response_date": "2026-12-24"}
        )
        self.assertEqual(result["status"], "CALCULATED_CONDITIONAL")
        self.assertEqual(result["calculated_deadline"], "2027-01-14")
        self.assertEqual(result["explicit_response_date"], "2026-12-24")
        self.assertEqual(result["deadline_type"], "statutory_remedy_deadline")
        self.assertIn("2026-12-13", result["trace"][0])
        self.assertIn("2026-12-14", result["trace"][1])
        self.assertEqual(result["profile"]["qualification"], "UNQUALIFIED")
        self.assertTrue(result["calendar_version"])
        json.dumps(result)

    def test_tax_month_end_leap_year_and_berlin_end_date_rollover(self):
        cases = {
            # Notification on January 31, then the last day of February.
            "2028-01-27": "2028-02-29",
            # Notification on February 8, then Berlin's March 8 holiday.
            "2027-02-04": "2027-03-09",
            # May 8 rolls to May 9. The next month's June 9 is Whit Monday.
            "2025-05-04": "2025-06-10",
        }
        for dispatch, deadline in cases.items():
            with self.subTest(dispatch=dispatch):
                result = evaluate_deadline("TAX_DECISION", {**_TAX_REVIEW, "dispatch_date": dispatch})
                self.assertEqual(result["calculated_deadline"], deadline)

    def test_tax_actual_arrival_earlier_or_established_later_on_a_saturday(self):
        early = evaluate_deadline("TAX_DECISION", {**_TAX_REVIEW, "actual_receipt_date": "2026-12-11"})
        late = evaluate_deadline("TAX_DECISION", {**_TAX_REVIEW, "actual_receipt_date": "2026-12-19"})
        self.assertEqual(early["calculated_deadline"], "2027-01-14")
        self.assertEqual(late["calculated_deadline"], "2027-01-19")
        self.assertIn("established later receipt", " ".join(late["trace"]))

    def test_tax_does_not_substitute_the_document_date_for_dispatch(self):
        result = evaluate_deadline(
            "TAX_DECISION", {**_TAX_REVIEW, "dispatch_date": None, "document_date": "2026-12-09"}
        )
        self.assertEqual(result["missing"], ["dispatch_date"])
        self.assertIsNone(result["calculated_deadline"])

    def test_tax_confirmation_and_conflict_gates(self):
        cases = (
            ({"later_receipt_disputed": True, "actual_receipt_date": "2026-12-19"}, "later_receipt_disputed"),
            ({"later_receipt_disputed": None}, "later_receipt_disputed"),
            ({"later_receipt_disputed": 0}, "later_receipt_disputed"),
            ({"rights_instruction_confirmed": False}, "rights_instruction_confirmed"),
            ({"rights_instruction_confirmed": 1}, "rights_instruction_confirmed"),
            ({"actual_receipt_date": "2026-12-08"}, "actual_receipt_date"),
            ({"actual_receipt_date": "20261219"}, "actual_receipt_date"),
            ({"formal_service_date": "2026-12-19"}, "delivery_method"),
            ({"dispatch_date": "2026-02-29"}, "dispatch_date"),
            ({"calendar_jurisdiction": None}, "calendar_jurisdiction"),
        )
        for patch, missing in cases:
            with self.subTest(patch=patch):
                result = evaluate_deadline("TAX_DECISION", {**_TAX_REVIEW, **patch})
                self.assertIn(missing, result["missing"])
                self.assertEqual(result["status"], "NEEDS_CONFIRMATION")
                self.assertIsNone(result["calculated_deadline"])

    def test_tax_unhandled_delivery_and_calendar_ranges(self):
        for patch in (
            {"delivery_method": "FORMAL_SERVICE_DE"},
            {"delivery_method": "ELECTRONIC"},
            {"delivery_method": "FOREIGN"},
            {"calendar_jurisdiction": "DE-BB"},
            {"dispatch_date": "2024-12-30"},
            {"dispatch_date": "2028-12-28"},
            {"dispatch_date": "2028-12-15"},
        ):
            with self.subTest(patch=patch):
                result = evaluate_deadline("TAX_DECISION", {**_TAX_REVIEW, **patch})
                self.assertEqual(result["status"], "UNSUPPORTED_PROFILE")
                self.assertIsNone(result["calculated_deadline"])

    def test_separate_court_profiles_roll_over_the_easter_weekend(self):
        mahnbescheid = evaluate_deadline("MAHNBESCHEID", _COURT_REVIEW)
        vollstreckungsbescheid = evaluate_deadline("VOLLSTRECKUNGSBESCHEID", _COURT_REVIEW)
        self.assertEqual(mahnbescheid["deadline_type"], "initial_action_date")
        self.assertEqual(vollstreckungsbescheid["deadline_type"], "statutory_remedy_deadline")
        self.assertNotEqual(mahnbescheid["profile"]["rule_id"], vollstreckungsbescheid["profile"]["rule_id"])
        for result in (mahnbescheid, vollstreckungsbescheid):
            self.assertEqual(result["calculated_deadline"], "2026-04-07")
            self.assertIn("2026-04-03", result["trace"][0])
        self.assertIn("§694", " ".join(mahnbescheid["notes"]))
        self.assertIn("provisionally enforceable", " ".join(vollstreckungsbescheid["notes"]))

    def test_court_requires_formal_service_and_confirmed_civil_route(self):
        for patch, missing in (
            ({"formal_service_date": None, "actual_receipt_date": "2026-03-20"}, "formal_service_date"),
            ({"rights_instruction_confirmed": False}, "rights_instruction_confirmed"),
            ({"court_name": " "}, "court_name"),
            ({"competent_court_confirmed": False}, "competent_court_confirmed"),
            ({"delivery_method": "UNKNOWN"}, "delivery_method"),
            ({"delivery_method": "FOREIGN"}, "delivery_method"),
            ({"delivery_method": "OTHER"}, "delivery_method"),
            ({"calendar_jurisdiction": "DE-BB"}, "calendar_jurisdiction"),
        ):
            with self.subTest(patch=patch):
                result = evaluate_deadline("MAHNBESCHEID", {**_COURT_REVIEW, **patch})
                self.assertIn(missing, result["missing"])
                self.assertIsNone(result["calculated_deadline"])
                self.assertIn("Act promptly", result["notes"][0])

    def test_lea_and_broadcasting_preserve_only_the_stated_date(self):
        for kind in ("LEA_REQUEST", "BROADCASTING_REMINDER", "BROADCASTING_DECISION"):
            result = evaluate_deadline(kind, {**_TAX_REVIEW, "explicit_response_date": "2027-03-08"})
            self.assertEqual(result["status"], "EXPLICIT_DATE_ONLY")
            self.assertEqual(result["explicit_response_date"], "2027-03-08")
            self.assertIsNone(result["calculated_deadline"])
            self.assertIsNone(result["profile"])


def _draft_review(family, **slots):
    return {"draft_family": family, "draft_confirmed_fields": list(slots), **slots}


class DraftTests(unittest.TestCase):
    def test_deterministic_catalog_and_eligible_families(self):
        common = {"recipient_name": "Teststelle", "case_reference": "TEST-123"}
        tax = {**common, "document_date": "2026-12-09", "rights_instruction_confirmed": True}
        cases = {
            "lea_cover_letter": (
                "LEA_REQUEST", {**common, "document_date": "2026-12-09", "supplied_documents": ["Wohnungsnachweis"]},
                "Wohnungsnachweis",
            ),
            "lea_clarification_extension": (
                "LEA_REQUEST", {**common, "request_type": "clarification", "question": "Welche Unterlagen fehlen?"},
                "Welche Unterlagen fehlen?",
            ),
            "tax_objection": ("TAX_DECISION", {**tax, "objection_scope": "full"}, "in vollem Umfang"),
            "tax_suspension_request": (
                "TAX_DECISION", {
                    **tax, "objection_submitted": True, "objection_submission_date": "2026-12-14",
                    "suspension_review_confirmed": True, "suspension_review_reference": "TEST-REVIEW-1",
                    "suspension_scope": "Vorauszahlung für Dezember", "suspension_reason": "Belegtest",
                }, "Aussetzung der Vollziehung nach § 361 AO",
            ),
            "broadcasting_enquiry": (
                "BROADCASTING_DECISION",
                {**common, "enquiry_type": "household", "enquiry_facts": "Eine gemeinsame Wohnung"},
                "Eine gemeinsame Wohnung",
            ),
            "collection_itemization_dispute": (
                "COLLECTION_NOTICE", {**common, "collection_action": "itemization"}, "Hauptforderung, Zinsen",
            ),
            "court_form_guidance": (
                "MAHNBESCHEID", {
                    "court_name": "Amtsgericht Coburg", "case_reference": "TEST-123",
                    "rights_instruction_confirmed": True, "competent_court_confirmed": True,
                    "objection_scope": "partial", "disputed_part": "Geltend gemachte Nebenforderung",
                }, "Amtsgericht Coburg",
            ),
            "invoice_verification": (
                "OFFICIAL_LOOKING_INVOICE", {
                    "verified_issuer_name": "Teststelle", "case_reference": "TEST-123",
                    "discrepancy": "Beträge weichen ab", "contact_route_verified": True,
                    "verified_contact_route": "Verifizierte Auskunftsstelle",
                }, "Beträge weichen ab",
            ),
        }
        self.assertEqual(set(cases), set(DRAFT_CATALOG))
        for family, (kind, slots, expected) in cases.items():
            with self.subTest(family=family):
                review = _draft_review(family, **slots)
                draft = render_draft(kind, review, {})
                self.assertEqual(draft, render_draft(kind, review, {}))
                self.assertEqual(draft["family"], family)
                self.assertEqual(draft["status"], "DRAFT_CREATED")
                self.assertIn(expected, draft["body_de"])
                self.assertEqual(draft["template_review_status"], "UNQUALIFIED")
                self.assertTrue(draft["warnings"])
                for field in slots:
                    incomplete = {**review, "draft_confirmed_fields": [key for key in slots if key != field]}
                    self.assertIsNone(render_draft(kind, incomplete, {}), field)

    def test_unselected_wrong_kind_and_missing_partial_scope(self):
        self.assertIsNone(render_draft("TAX_DECISION", {}, {}))
        review = _draft_review(
            "tax_objection", recipient_name="Finanzamt Test", case_reference="TEST-123",
            document_date="2026-12-09", rights_instruction_confirmed=True, objection_scope="partial",
        )
        self.assertIsNone(render_draft("TAX_DECISION", review, {}))
        self.assertIsNone(render_draft("PRIVATE_INVOICE", {**review, "objection_scope": "full"}, {}))
        self.assertIsNone(render_draft("TAX_DECISION", {**review, "draft_family": []}, {}))

    def test_extension_preserves_stated_date_and_cannot_request_a_shorter_period(self):
        review = _draft_review(
            "lea_clarification_extension", recipient_name="LEA Test", case_reference="TEST-123",
            request_type="extension", explicit_response_date="2026-12-18",
            requested_extension_date="2026-12-30", extension_reason="Testbeleg fehlt",
        )
        draft = render_draft("LEA_REQUEST", review, {})
        self.assertIn("2026-12-18", draft["body_de"])
        self.assertIn("2026-12-30", draft["body_de"])
        self.assertIn("until the authority grants", " ".join(draft["warnings"]))
        self.assertIsNone(render_draft("LEA_REQUEST", {**review, "requested_extension_date": "2026-12-17"}, {}))

    def test_printable_plain_text_slots_and_exact_booleans(self):
        review = _draft_review(
            "invoice_verification", verified_issuer_name="Teststelle", case_reference="TEST-123",
            discrepancy="<b>Test</b>", contact_route_verified=True, verified_contact_route="Auskunftsstelle",
        )
        self.assertIn("<b>Test</b>", render_draft("PRIVATE_INVOICE", review, {})["body_de"])
        for patch in (
            {"discrepancy": "Text\nEingeschobene Zeile"},
            {"discrepancy": "Test\u202e"},
            {"contact_route_verified": "true"},
            {"contact_route_verified": False},
        ):
            with self.subTest(patch=patch):
                self.assertIsNone(render_draft("PRIVATE_INVOICE", {**review, **patch}, {}))

    def test_enforcement_court_guidance_requires_its_own_document_date(self):
        review = _draft_review(
            "court_form_guidance", court_name="Amtsgericht Wedding", case_reference="TEST-123",
            rights_instruction_confirmed=True, competent_court_confirmed=True, objection_scope="full",
        )
        self.assertIsNone(render_draft("VOLLSTRECKUNGSBESCHEID", review, {}))
        review["document_date"] = "2026-12-04"
        review["draft_confirmed_fields"].append("document_date")
        draft = render_draft("VOLLSTRECKUNGSBESCHEID", review, {})
        self.assertIn("Vollstreckungsbescheid vom 2026-12-04", draft["body_de"])
        self.assertIn("does not automatically stop enforcement", " ".join(draft["warnings"]))


if __name__ == "__main__":
    unittest.main()
