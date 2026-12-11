"""Plain-text German drafts generated locally from explicitly confirmed facts.

Select a DRAFT_CATALOG key in review["draft_family"]. Put the slot values in
the same flat review and name the fields the user confirmed in
review["draft_confirmed_fields"] (a list of field names). The catalog describes
required and conditional slots. A confirmation checkbox must be a JSON true
where specified. Dates use YYYY-MM-DD. Other text slots are single lines.

Render only the current case revision. Place body_de and warnings in a
plain-text view, or escape them when exporting to a markup format. Neither
text entry nor the generated draft records a filing or establishes eligibility.
"""

from dataclasses import dataclass

from .rules import parse_civil_date


_MAHN_HELP = "https://www.mahngerichte.de/service/hilfe/"
_AO_357 = "https://www.gesetze-im-internet.de/ao_1977/__357.html"
_AO_361 = "https://www.gesetze-im-internet.de/ao_1977/__361.html"
_LEA = "https://www.berlin.de/einwanderung/ueber-uns/kontakt/"


@dataclass(frozen=True)
class DraftTemplate:
    kinds: tuple[str, ...]
    required_fields: tuple[str, ...]
    conditional_fields: tuple[str, ...]
    clause_ids: tuple[str, ...]
    sources: tuple[str, ...]
    version: str = "1"
    review_status: str = "UNQUALIFIED"
    reviewer: str | None = None


DRAFT_CATALOG = {
    "lea_cover_letter": DraftTemplate(
        ("LEA_REQUEST",),
        ("recipient_name", "case_reference", "document_date", "supplied_documents"),
        ("supplied_documents is a list of the document names actually being supplied.",),
        ("lea_cover_reference", "lea_cover_enclosures"),
        (_LEA,),
    ),
    "lea_clarification_extension": DraftTemplate(
        ("LEA_REQUEST",),
        ("recipient_name", "case_reference", "request_type"),
        (
            "request_type=clarification requires question.",
            "request_type=extension requires explicit_response_date, requested_extension_date "
            "and extension_reason. The requested date must be later than the stated date.",
        ),
        ("lea_clarification", "lea_extension"),
        (_LEA,),
    ),
    "tax_objection": DraftTemplate(
        ("TAX_DECISION",),
        ("recipient_name", "case_reference", "document_date", "rights_instruction_confirmed", "objection_scope"),
        (
            "rights_instruction_confirmed must be true for the tax Einspruch route.",
            "objection_scope must be full or partial. partial requires disputed_part.",
        ),
        ("tax_objection_full", "tax_objection_partial"),
        (_AO_357, _AO_361),
    ),
    "tax_suspension_request": DraftTemplate(
        ("TAX_DECISION",),
        (
            "recipient_name", "case_reference", "document_date", "rights_instruction_confirmed",
            "objection_submitted", "objection_submission_date", "suspension_review_confirmed",
            "suspension_review_reference", "suspension_scope", "suspension_reason",
        ),
        (
            "rights_instruction_confirmed, objection_submitted and suspension_review_confirmed must be true.",
            "suspension_review_reference identifies a separate review of the request and its grounds.",
            "suspension_scope and suspension_reason contain the facts covered by that review.",
        ),
        ("tax_suspension_with_reviewed_scope",),
        (_AO_361,),
    ),
    "broadcasting_enquiry": DraftTemplate(
        ("BROADCASTING_REMINDER", "BROADCASTING_DECISION"),
        ("recipient_name", "case_reference", "enquiry_type", "enquiry_facts"),
        ("enquiry_type must be household or exemption.",),
        ("broadcast_household_enquiry", "broadcast_exemption_enquiry"),
        ("https://www.rundfunkbeitrag.de/buergerinnen-und-buerger/formulare/kontakt",),
    ),
    "collection_itemization_dispute": DraftTemplate(
        ("COLLECTION_NOTICE", "PRIVATE_REMINDER"),
        ("recipient_name", "case_reference", "collection_action"),
        ("collection_action must be itemization or dispute. dispute requires disputed_part and dispute_reason.",),
        ("collection_itemization", "collection_targeted_dispute"),
        ("https://www.gesetze-im-internet.de/rdg/__13a.html",),
    ),
    "court_form_guidance": DraftTemplate(
        ("MAHNBESCHEID", "VOLLSTRECKUNGSBESCHEID"),
        (
            "court_name", "case_reference", "rights_instruction_confirmed",
            "competent_court_confirmed", "objection_scope",
        ),
        (
            "rights_instruction_confirmed and competent_court_confirmed must be true.",
            "objection_scope must be full or partial. partial requires disputed_part.",
            "A Vollstreckungsbescheid also requires document_date.",
        ),
        ("court_widerspruch_form", "court_einspruch_guidance", "court_submission_guidance"),
        (_MAHN_HELP, "https://www.service.justiz.de/mahnbescheid-erhalten"),
    ),
    "invoice_verification": DraftTemplate(
        ("PRIVATE_INVOICE", "OFFICIAL_LOOKING_INVOICE", "REGISTER_OFFER"),
        (
            "verified_issuer_name", "case_reference", "discrepancy",
            "contact_route_verified", "verified_contact_route",
        ),
        (
            "contact_route_verified must be true after independent verification.",
            "verified_contact_route is the verified issuer's enquiry channel, "
            "which the sender checks before using the draft.",
        ),
        ("invoice_discrepancy_verification",),
        ("https://www.berlin.de/gerichte/amtsgericht-charlottenburg/das-gericht/besucherinformationen/",),
    ),
}

_DATE_FIELDS = {
    "document_date", "explicit_response_date", "requested_extension_date", "objection_submission_date",
}
_TRUE_FIELDS = {
    "rights_instruction_confirmed", "objection_submitted", "suspension_review_confirmed",
    "competent_court_confirmed", "contact_route_verified",
}
_DRAFT_WARNING = "Review the German text, sender details and accepted recipient channel before using it."


def _single_line(value: object) -> str | None:
    if isinstance(value, str) and len(value) <= 500 and value.isprintable():
        return value.strip() or None
    return None


def _confirmed_value(field: str, review: dict) -> str | tuple[str, ...] | bool | None:
    value = review.get(field)
    if field in _DATE_FIELDS:
        day = parse_civil_date(value)
        return day.isoformat() if day else None
    if field in _TRUE_FIELDS:
        return True if value is True else None
    if field == "supplied_documents":
        if not isinstance(value, list) or not 1 <= len(value) <= 12:
            return None
        documents = tuple(_single_line(item) for item in value)
        return documents if all(documents) else None
    return _single_line(value)


def _letter(recipient: str, title: str, *paragraphs: str) -> str:
    return "\n\n".join((
        f"An {recipient}\n{title}", "Sehr geehrte Damen und Herren,", *paragraphs, "Mit freundlichen Grüßen",
    ))


def _lea_cover(fields: dict) -> str:
    documents = "\n".join(f"- {name}" for name in fields["supplied_documents"])
    return _letter(
        fields["recipient_name"], f"Nachreichung von Unterlagen zum Aktenzeichen {fields['case_reference']}",
        f"Zu Ihrem Schreiben vom {fields['document_date']} reiche ich folgende Unterlagen ein\n{documents}",
        "Bitte bestätigen Sie den Eingang der Unterlagen.",
    )


def _lea_request(fields: dict) -> str:
    reference = fields["case_reference"]
    if fields["request_type"] == "clarification":
        return _letter(
            fields["recipient_name"], f"Rückfrage zum Aktenzeichen {reference}", fields["question"],
        )
    return _letter(
        fields["recipient_name"], f"Bitte um Fristverlängerung zum Aktenzeichen {reference}",
        f"Für die Antwort auf Ihr Schreiben ist der {fields['explicit_response_date']} angegeben. "
        f"Ich bitte um eine Fristverlängerung bis zum {fields['requested_extension_date']}.",
        f"Begründung meines Antrags\n{fields['extension_reason']}",
        "Bitte teilen Sie mir Ihre Entscheidung schriftlich mit.",
    )


def _tax_objection(fields: dict) -> str:
    scope = "in vollem Umfang" if fields["objection_scope"] == "full" else (
        f"beschränkt auf folgenden Teil des Bescheids\n{fields['disputed_part']}"
    )
    return _letter(
        fields["recipient_name"], f"Einspruch zum Vorgang {fields['case_reference']}",
        f"Hiermit lege ich gegen den Steuerbescheid vom {fields['document_date']} Einspruch ein, {scope}.",
        "Bitte bestätigen Sie mir den Eingang.",
    )


def _tax_suspension(fields: dict) -> str:
    return _letter(
        fields["recipient_name"], f"Antrag auf Aussetzung der Vollziehung zum Vorgang {fields['case_reference']}",
        f"Zu meinem Einspruch vom {fields['objection_submission_date']} gegen den Steuerbescheid "
        f"vom {fields['document_date']} beantrage ich die Aussetzung der Vollziehung nach § 361 AO.",
        f"Beantragter Umfang der Aussetzung\n{fields['suspension_scope']}",
        f"Begründung meines Antrags\n{fields['suspension_reason']}",
        "Bitte teilen Sie mir Ihre Entscheidung schriftlich mit.",
    )


def _broadcasting_enquiry(fields: dict) -> str:
    topic = "zur Zuordnung meiner Wohnung" if fields["enquiry_type"] == "household" else (
        "zu den Voraussetzungen einer Befreiung"
    )
    return _letter(
        fields["recipient_name"], f"Anfrage zum Vorgang {fields['case_reference']}",
        f"Ich bitte um Auskunft {topic}.",
        f"Angaben zu meiner Anfrage\n{fields['enquiry_facts']}",
        "Bitte teilen Sie mir mit, welche Unterlagen Sie hierfür benötigen.",
    )


def _collection_action(fields: dict) -> str:
    if fields["collection_action"] == "itemization":
        action = ()
    else:
        action = (f"Ich bestreite folgenden Teil der geltend gemachten Forderung\n{fields['disputed_part']}",
                  f"Begründung meines Einwands\n{fields['dispute_reason']}")
    return _letter(
        fields["recipient_name"], f"Anfrage zur geltend gemachten Forderung, Vorgang {fields['case_reference']}",
        *action,
        "Bitte nennen Sie mir die Gläubigerin oder den Gläubiger und den Grund der Forderung. "
        "Bitte schlüsseln Sie die Hauptforderung, Zinsen und etwaige Kosten getrennt auf und "
        "übersenden Sie mir die dazugehörigen Belege.",
    )


def _court_guidance(kind: str, fields: dict) -> str:
    if kind == "MAHNBESCHEID":
        title = "Formularhilfe zum Widerspruch gegen einen Mahnbescheid"
        document = "Nutzen Sie das mitgelieferte Widerspruchsformular und prüfen Sie die Hinweise des Gerichts."
    else:
        title = "Hinweise zum Einspruch gegen einen Vollstreckungsbescheid"
        document = (
            f"Bezeichnen Sie den Vollstreckungsbescheid vom {fields['document_date']} und prüfen Sie "
            "die Hinweise des Gerichts zur Erklärung des Einspruchs."
        )
    scope = (
        "Sie haben den gesamten Bescheid für Ihre Prüfung ausgewählt. "
        "Geben Sie den vollen Umfang nur an, wenn er Ihrer Entscheidung entspricht."
        if fields["objection_scope"] == "full" else
        "Sie haben einen Teil ausgewählt. Prüfen Sie, wie der Teil eindeutig zu bezeichnen ist. "
        f"Ihre Angabe\n{fields['disputed_part']}"
    )
    return "\n\n".join((
        title,
        f"Zuständiges Gericht für die Einreichung\n{fields['court_name']}\n"
        f"Gerichtliche Geschäftsnummer\n{fields['case_reference']}",
        document,
        scope,
        "Achten Sie auf den rechtzeitigen Eingang über einen vom Gericht zugelassenen Weg. "
        "Eine gewöhnliche E-Mail genügt in der Regel nicht. Prüfen Sie bei einem Online-Angebot, "
        "ob es ein Ausdruckformular erstellt oder die Erklärung wirksam übermittelt.",
    ))


def _invoice_verification(fields: dict) -> str:
    return _letter(
        fields["verified_issuer_name"], f"Bitte um Überprüfung eines Schreibens, Vorgang {fields['case_reference']}",
        f"Bei der Prüfung des Schreibens ist mir Folgendes aufgefallen\n{fields['discrepancy']}",
        "Bitte bestätigen Sie, ob das Schreiben von Ihnen stammt, welchen Auftrag oder Vorgang "
        "es betrifft und welche Angaben Sie zu diesem Vorgang bestätigen können.",
    )


_LETTER_RENDERERS = {
    "lea_cover_letter": _lea_cover,
    "lea_clarification_extension": _lea_request,
    "tax_objection": _tax_objection,
    "tax_suspension_request": _tax_suspension,
    "broadcasting_enquiry": _broadcasting_enquiry,
    "collection_itemization_dispute": _collection_action,
    "invoice_verification": _invoice_verification,
}
_WARNINGS = {
    "tax_objection": "A tax Einspruch generally does not suspend collection.",
    "tax_suspension_request": "The authority must grant suspension before this request can affect collection.",
    "invoice_verification": "Use the independently verified enquiry channel and review any data before sharing.",
}
_CHOICES = {
    "lea_clarification_extension": (
        "request_type",
        {"clarification": ("question",), "extension": ("explicit_response_date", "requested_extension_date", "extension_reason")},
    ),
    "tax_objection": ("objection_scope", {"full": (), "partial": ("disputed_part",)}),
    "court_form_guidance": ("objection_scope", {"full": (), "partial": ("disputed_part",)}),
    "broadcasting_enquiry": ("enquiry_type", {"household": (), "exemption": ()}),
    "collection_itemization_dispute": (
        "collection_action", {"itemization": (), "dispute": ("disputed_part", "dispute_reason")},
    ),
}

DRAFT_SLOT_FIELDS = frozenset(
    field for template in DRAFT_CATALOG.values() for field in template.required_fields
) | frozenset(
    field for _, options in _CHOICES.values() for fields in options.values() for field in fields
)
DRAFT_DATE_FIELDS = frozenset(_DATE_FIELDS)
DRAFT_CONFIRMATION_FIELDS = frozenset(_TRUE_FIELDS)


def render_draft(kind: str, review: dict, result: dict) -> dict | None:
    """Render a selected family once its facts and choices are confirmed."""
    family = review.get("draft_family")
    template = DRAFT_CATALOG.get(family) if isinstance(family, str) else None
    confirmed = review.get("draft_confirmed_fields")
    if template is None or kind not in template.kinds or not isinstance(confirmed, list):
        return None

    required = template.required_fields
    choice = _CHOICES.get(family)
    if choice is not None:
        slot, options = choice
        extra = options.get(_single_line(review.get(slot)))
        if extra is None:
            return None
        required += extra
    if family == "court_form_guidance" and kind == "VOLLSTRECKUNGSBESCHEID":
        required += ("document_date",)

    fields = {field: _confirmed_value(field, review) for field in required if field in confirmed}
    if len(fields) != len(required) or any(value is None for value in fields.values()):
        return None
    if family == "tax_suspension_request" and fields["objection_submission_date"] < fields["document_date"]:
        return None

    warnings = [_DRAFT_WARNING, "The German template is pending independent wording and scope review."]
    if family in _WARNINGS:
        warnings.append(_WARNINGS[family])
    if family == "lea_clarification_extension" and fields["request_type"] == "extension":
        if fields["requested_extension_date"] <= fields["explicit_response_date"]:
            return None
        warnings.append("Keep the stated response date until the authority grants an extension.")
    if family == "court_form_guidance":
        body = _court_guidance(kind, fields)
        if result.get("calculated_deadline") is None:
            warnings.append("Check formal service evidence and the court's instructions promptly.")
        if kind == "VOLLSTRECKUNGSBESCHEID":
            warnings.append("An Einspruch does not automatically stop enforcement.")
    else:
        body = _LETTER_RENDERERS[family](fields)
    return {
        "family": family,
        "body_de": f"Entwurf zur Prüfung\n\n{body}",
        "status": "DRAFT_CREATED",
        "warnings": warnings,
        "template_version": template.version,
        "template_review_status": template.review_status,
    }
