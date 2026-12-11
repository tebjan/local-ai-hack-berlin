"use strict";

const byId = (id) => document.getElementById(id);
const uploadForm = byId("upload-form");
const reviewForm = byId("review-form");
const previewForm = byId("preview-form");
const dateFields = {
  document_date: "Date printed on the document",
  dispatch_date: "Dispatch date",
  actual_receipt_date: "Actual receipt date",
  formal_service_date: "Formal service date",
  explicit_response_date: "Explicit response date",
  calculated_deadline: "Calculated deadline",
};
const invoiceKinds = new Set([
  "PRIVATE_INVOICE", "PRIVATE_REMINDER", "OFFICIAL_LOOKING_INVOICE", "REGISTER_OFFER", "COLLECTION_NOTICE",
]);
const courtKinds = new Set(["MAHNBESCHEID", "VOLLSTRECKUNGSBESCHEID"]);
const draftCatalog = {
  lea_cover_letter: {
    label: "Cover letter for supplied documents",
    kinds: ["LEA_REQUEST"],
    fields: ["recipient_name", "case_reference", "supplied_documents"],
    facts: ["document_date"],
  },
  lea_clarification_extension: {
    label: "Clarification or extension request",
    kinds: ["LEA_REQUEST"],
    fields: ["recipient_name", "case_reference", "request_type"],
    choice: "request_type",
    conditional: { clarification: ["question"], extension: ["requested_extension_date", "extension_reason"] },
    facts: ["explicit_response_date"],
  },
  tax_objection: {
    label: "Tax objection",
    kinds: ["TAX_DECISION"],
    fields: ["recipient_name", "case_reference", "objection_scope"],
    choice: "objection_scope",
    conditional: { partial: ["disputed_part"] },
    facts: ["document_date", "rights_instruction_confirmed"],
  },
  tax_suspension_request: {
    label: "Tax suspension request",
    kinds: ["TAX_DECISION"],
    fields: ["recipient_name", "case_reference", "objection_submitted", "objection_submission_date",
      "suspension_review_confirmed", "suspension_review_reference", "suspension_scope", "suspension_reason"],
    facts: ["document_date", "rights_instruction_confirmed"],
  },
  broadcasting_enquiry: {
    label: "Broadcasting contribution enquiry",
    kinds: ["BROADCASTING_REMINDER", "BROADCASTING_DECISION"],
    fields: ["recipient_name", "case_reference", "enquiry_type", "enquiry_facts"],
  },
  collection_itemization_dispute: {
    label: "Collection itemization or dispute",
    kinds: ["COLLECTION_NOTICE", "PRIVATE_REMINDER"],
    fields: ["recipient_name", "case_reference", "collection_action"],
    choice: "collection_action",
    conditional: { dispute: ["disputed_part", "dispute_reason"] },
  },
  court_form_guidance: {
    label: "Court form guidance",
    kinds: [...courtKinds],
    fields: ["case_reference", "objection_scope"],
    choice: "objection_scope",
    conditional: { partial: ["disputed_part"] },
    facts: ["court_name", "rights_instruction_confirmed", "competent_court_confirmed", "document_date"],
  },
  invoice_verification: {
    label: "Invoice verification enquiry",
    kinds: ["PRIVATE_INVOICE", "OFFICIAL_LOOKING_INVOICE", "REGISTER_OFFER"],
    fields: ["verified_issuer_name", "case_reference", "discrepancy", "verified_contact_route", "contact_route_verified"],
  },
};
const draftFieldSpecs = {
  recipient_name: ["Recipient name"],
  case_reference: ["Document reference"],
  supplied_documents: ["Supplied documents (one per line, up to 12)", "textarea"],
  request_type: ["Request", { clarification: "Clarification", extension: "Extension" }],
  question: ["Question for the authority"],
  requested_extension_date: ["Requested new date", "date"],
  extension_reason: ["Reason for requesting an extension"],
  objection_scope: ["Scope you chose", { full: "Full", partial: "Partial" }],
  disputed_part: ["Part you dispute"],
  objection_submitted: ["I have already submitted the objection.", "checkbox"],
  objection_submission_date: ["Date you submitted the objection", "date"],
  suspension_review_confirmed: ["I confirmed a separate review of this suspension request.", "checkbox"],
  suspension_review_reference: ["Reference for the separate review"],
  suspension_scope: ["Scope covered by the separate review"],
  suspension_reason: ["Reason covered by the separate review"],
  enquiry_type: ["Enquiry", { household: "Household", exemption: "Exemption" }],
  enquiry_facts: ["Facts for the enquiry"],
  collection_action: ["Response", { itemization: "Request itemization", dispute: "Dispute part of the demand" }],
  dispute_reason: ["Reason for disputing this part"],
  verified_issuer_name: ["Independently verified issuer"],
  discrepancy: ["Detail you want the issuer to check"],
  verified_contact_route: ["Independently verified contact channel"],
  contact_route_verified: ["I verified the contact channel independently.", "checkbox"],
};
const invoiceAxes = {
  internal_consistency: "Internal consistency",
  issuer_authentication: "Issuer and payment authentication",
  debt_validity: "Debt validity",
  procedural_urgency: "Procedural urgency",
};
const paymentSignals = {
  iban_format: "IBAN format",
  printed_qr_payee: "Printed and QR payee",
  printed_qr_amount: "Printed and QR amount",
  payee_reference: "Trusted payee reference",
};
const questions = [
  "What is this document?",
  "What facts and dates does it contain?",
  "What needs independent verification?",
  "What can I prepare next?",
  "What remains uncertain?",
];
const uploadTypes = new Map([
  ["pdf", "application/pdf"], ["jpeg", "image/jpeg"], ["jpg", "image/jpeg"], ["png", "image/png"],
]);
const validTypes = new Set(uploadTypes.values());

const packetEnums = {
  schema_version: ["amtlotse.cloud-review.v1"],
  purpose: ["INVOICE_SECOND_LOOK", "TRIAGE_COMPLETENESS"],
  jurisdiction: ["DE_BE"],
  document_kind: [
    "INVOICE", "OFFICIAL_LOOKING_INVOICE", "PRIVATE_REMINDER", "COLLECTION_NOTICE",
    "ADMINISTRATIVE_NOTICE", "COURT_DOCUMENT", "UNKNOWN",
  ],
};
const qrStates = [
  "MATCH", "MISMATCH", "UNREADABLE", "NO_QR", "UNSUPPORTED_FORMAT",
  "FIELD_ABSENT", "NOT_CHECKED", "NOT_APPLICABLE",
];
const checkEnums = {
  extraction_quality: ["SUFFICIENT", "UNCERTAIN", "INCOMPLETE"],
  claimed_issuer_directory: ["MATCHED_CLAIM", "NO_MATCH", "NOT_CHECKED", "NOT_APPLICABLE"],
  payee_reference: ["MATCHED_TRUSTED_RECORD", "DIFFERS_FROM_TRUSTED_RECORD", "NO_TRUSTED_RECORD", "NOT_CHECKED", "NOT_APPLICABLE"],
  iban_format: ["VALID", "INVALID", "UNREADABLE", "ABSENT", "NOT_APPLICABLE"],
  printed_qr_payee: qrStates,
  printed_qr_amount: qrStates,
  visible_embedded_text: ["MATCH", "MISMATCH", "UNTESTED", "NO_TEXT_LAYER"],
  transaction_recognized: ["YES", "NO", "UNKNOWN", "NOT_APPLICABLE"],
  pressure_language: ["OBSERVED", "NOT_OBSERVED", "UNTESTED"],
  deadline_inputs: ["CONFIRMED_LOCALLY", "INCOMPLETE", "NOT_APPLICABLE"],
};
const outputEnums = ["ALTERNATIVE_INTERPRETATIONS", "MISSING_EVIDENCE", "FOLLOWUP_QUESTIONS"];

let session = null;
let activeCase = null;
let reviewed = false;
let dirty = false;
let busy = false;
let imageUrl = null;

function node(tag, value) {
  const element = document.createElement(tag);
  if (value !== undefined) element.textContent = value;
  return element;
}

function array(value) {
  return Array.isArray(value) ? value : [];
}

function text(value, fallback = "") {
  if (typeof value === "number") return String(value);
  return typeof value === "string" && value.trim() ? value : fallback;
}

function humanize(value, fallback = "Unavailable") {
  const literal = text(value);
  if (!literal) return fallback;
  if (!/^[A-Z][A-Z_\d]+$/.test(literal) && !/^[a-z]+(?:_[a-z\d]+)+$/.test(literal)) return literal;
  const phrase = literal.toLowerCase().replaceAll("_", " ");
  return phrase[0].toUpperCase() + phrase.slice(1);
}

function detailText(value, fallback = "") {
  if (value === true) return "Yes";
  if (value === false) return "No";
  if (Array.isArray(value)) return value.map((item) => detailText(item)).filter(Boolean).join(" · ") || fallback;
  if (value && typeof value === "object") {
    return Object.entries(value)
      .map(([key, item]) => [humanize(key.toUpperCase()), detailText(item)])
      .filter(([, item]) => item)
      .map(([label, item]) => `${label}: ${item}`)
      .join(" · ") || fallback;
  }
  return text(value, fallback);
}

function row(label, value, note = "") {
  const item = node("div");
  const description = node("dd", value);
  if (note) description.append(node("small", note));
  item.append(node("dt", label), description);
  return item;
}

function setMessage(id, message) {
  const target = byId(id);
  target.textContent = message;
  target.hidden = !message;
}

function syncControls() {
  const caseOpen = Boolean(activeCase);
  byId("upload-panel").hidden = caseOpen;
  byId("review-panel").hidden = !caseOpen;
  byId("source-panel").hidden = !caseOpen;
  byId("results-panel").hidden = !reviewed || dirty;
  byId("preview-panel").hidden = !reviewed || dirty;
  byId("pending").hidden = !dirty;
  byId("retry-session").hidden = Boolean(session) || busy;

  for (const control of document.querySelectorAll(
    "#upload-form input, #review-form input, #review-form select, #review-form textarea, " +
    "#review-form button, #preview-form select, #preview-form button[type=submit], #delete-case",
  )) {
    control.disabled = busy || !session;
  }
  byId("upload").disabled = busy || !session;
}

async function api(path, { method = "GET", headers = {}, body } = {}) {
  const requestHeaders = new Headers(headers);
  if (method !== "GET") requestHeaders.set("X-CSRF-Token", session.csrf_token);
  const response = await fetch(path, {
    method,
    headers: requestHeaders,
    body,
    credentials: "same-origin",
    redirect: "error",
    cache: "no-store",
  });
  const result = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(text(result?.error, `Local request failed (HTTP ${response.status}).`));
  }
  if (result === null && response.status !== 204) throw new Error("The local service returned no usable data.");
  return result;
}

function postJson(path, data) {
  return api(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
}

function casePath() {
  return `/api/cases/${encodeURIComponent(activeCase.identity.case_id)}`;
}

function acceptCase(result, previous) {
  const identity = result?.identity;
  if (typeof identity?.case_id !== "string" || !identity.case_id ||
      !Number.isSafeInteger(identity.case_revision)) {
    throw new Error("The local service returned a case without a usable identity or revision.");
  }
  if (previous && (identity.case_id !== previous.case_id || identity.case_revision <= previous.case_revision)) {
    throw new Error("The local service returned an unexpected case revision.");
  }
  activeCase = result;
}

async function run(message, action) {
  if (busy) return;
  busy = true;
  setMessage("error", "");
  setMessage("notice", message);
  syncControls();
  try {
    setMessage("notice", await action());
  } catch (error) {
    setMessage("notice", "");
    setMessage("error", error instanceof Error ? error.message : "The local request failed.");
  } finally {
    busy = false;
    syncControls();
  }
}

function renderCapabilities() {
  const runtime = activeCase?.runtime ?? session?.runtime;
  const externalStatus = humanize(activeCase?.external_review?.status, "");
  byId("mode").textContent = session ? humanize(session.mode, "Mode unavailable") : "Local service unavailable";
  byId("capabilities").replaceChildren(
    row("Local service", session ? "Connected" : "Unavailable"),
    row("Requested runtime", humanize(runtime?.status ?? runtime, "Status unavailable")),
    row("Interface language", "English"),
    row("External sending", "Disabled", externalStatus === "Disabled" ? "" : externalStatus),
  );

  const capabilities = Array.isArray(runtime?.capabilities)
    ? runtime.capabilities
    : Object.entries(runtime?.capabilities ?? {}).map(([id, value]) => (
      value && typeof value === "object" ? { id, ...value } : { id, status: value }
    ));
  byId("runtime-items").replaceChildren(...capabilities.map((item) => {
    const title = humanize(item?.name ?? item?.id ?? item?.capability, text(item, "Runtime component"));
    return node("li", [title, humanize(item?.status), text(item?.reason ?? item?.detail)].filter(Boolean).join(" · "));
  }));

  const languages = session?.languages;
  const languageRows = Array.isArray(languages)
    ? languages.map((entry) => row(text(entry?.label ?? entry?.language ?? entry?.locale ?? entry, "Language"),
      detailText(entry?.status ?? entry?.qualification, "Qualification unavailable")))
    : Object.entries(languages ?? {}).map(([language, status]) => row(language, detailText(status, "Qualification unavailable")));
  byId("languages").replaceChildren(...languageRows);
  byId("runtime-detail").hidden = !capabilities.length && !languageRows.length;
}

async function connect() {
  await run("Connecting to the local service…", async () => {
    try {
      const result = await api("/api/session");
      if (typeof result?.csrf_token !== "string" || !result.csrf_token) {
        throw new Error("The local service did not issue a session token.");
      }
      session = result;
      return "";
    } finally {
      renderCapabilities();
    }
  });
}

function evidenceSource(item) {
  if (!item || typeof item !== "object") return "";
  const page = item.page ?? item.page_number;
  return [
    page == null ? "" : `Page ${text(page)}`,
    humanize(item.method ?? item.extraction_method ?? item.source ?? item.provenance, ""),
    humanize(item.review_state ?? item.status, ""),
  ].filter(Boolean).join(" · ");
}

function renderLocalDocument() {
  const documents = array(activeCase.documents);
  byId("documents").replaceChildren(...(documents.length ? documents.map((document) => {
    const entry = node("li", text(document?.filename, "Unnamed document"));
    const pages = Array.isArray(document?.pages) ? document.pages.length : document?.pages;
    const metadata = [
      text(document?.mime),
      typeof pages === "number" ? `${pages} ${pages === 1 ? "page" : "pages"}` : "",
      humanize(document?.status ?? document?.evidence_status, ""),
    ].filter(Boolean);
    if (metadata.length) entry.append(node("small", metadata.join(" · ")));
    return entry;
  }) : [node("li", "Document metadata unavailable.")]));

  const evidence = array(activeCase.evidence);
  byId("evidence").replaceChildren(...(evidence.length ? evidence.map((item) => {
    const label = humanize(text(item?.field ?? item?.key).toUpperCase(), "");
    const value = detailText(item?.raw_text ?? item?.value ?? item?.text ?? item?.normalized_value, text(item?.label));
    const content = [label, value, evidenceSource(item)].filter(Boolean).join(" · ");
    return node("li", content || detailText(item, "Evidence details unavailable."));
  }) : [node("li", "No evidence was recorded.")]));
}

function updateDraftOptions() {
  const select = byId("draft-family");
  const kind = reviewForm.elements.kind.value;
  const choices = Object.entries(draftCatalog).filter(([, template]) => template.kinds.includes(kind));
  select.replaceChildren(new Option("No draft selected", ""),
    ...choices.map(([family, template]) => new Option(template.label, family)));
  byId("calendar-label").hidden = kind !== "TAX_DECISION" && !courtKinds.has(kind);
  if (byId("calendar-label").hidden) reviewForm.elements.calendar_jurisdiction.value = "";
  renderDraftFields();
}

function renderDraftFields(retainValues = false) {
  const container = byId("draft-fields");
  const template = draftCatalog[byId("draft-family").value];
  const retained = retainValues
    ? new Map([...container.querySelectorAll("[name]")].map((control) => [
      control.name, control.type === "checkbox" ? control.checked : control.value,
    ]))
    : new Map();
  const conditional = template?.conditional?.[retained.get(template.choice)] ?? [];
  const fields = template ? [...template.fields, ...conditional] : [];
  container.replaceChildren(...fields.map((name) => {
    const [label, type = "text"] = draftFieldSpecs[name];
    const wrapper = node("label", label);
    const input = node(typeof type === "object" ? "select" : type === "textarea" ? "textarea" : "input");
    input.name = name;
    if (typeof type === "object") {
      input.append(new Option("Choose a response", ""), ...Object.entries(type).map(([value, name]) =>
        new Option(name, value)));
    } else if (type !== "textarea") {
      input.type = type;
    }
    if (type === "text") input.maxLength = 500;
    if (type === "textarea") {
      input.rows = 3;
      wrapper.className = "wide";
    }
    if (type === "checkbox") {
      wrapper.className = "wide checkbox";
      input.checked = retained.get(name) === true;
      wrapper.prepend(input);
    } else {
      input.value = retained.get(name) ?? "";
      wrapper.append(input);
    }
    return wrapper;
  }));
  container.hidden = !fields.length;
  byId("confirm-draft-label").hidden = !template;
  byId("confirm-draft").checked = false;
}

function setLocalImage(file, mime) {
  const img = byId("local-image");
  if (imageUrl) URL.revokeObjectURL(imageUrl);
  imageUrl = file && mime.startsWith("image/") ? URL.createObjectURL(file) : null;
  img.hidden = !imageUrl;
  if (imageUrl) img.src = imageUrl;
  else img.removeAttribute("src");
  byId("source-note").hidden = !file || Boolean(imageUrl);
}

byId("local-image").addEventListener("error", () => {
  if (!imageUrl) return;
  URL.revokeObjectURL(imageUrl);
  imageUrl = null;
  byId("local-image").hidden = true;
  byId("local-image").removeAttribute("src");
  byId("source-note").hidden = false;
});

uploadForm.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!session || activeCase || busy) return;
  const file = byId("document").files[0];
  if (!file) return;
  const extension = file.name.split(".").pop().toLowerCase();
  const mime = file.type || uploadTypes.get(extension) || "";

  run("Uploading to the local workspace…", async () => {
    if (!validTypes.has(mime)) throw new Error("Choose a PDF, JPEG, or PNG file.");
    acceptCase(await api("/api/cases", {
      method: "POST",
      headers: { "Content-Type": mime, "X-Document-Name": encodeURIComponent(file.name) },
      body: file,
    }));
    reviewForm.reset();
    reviewForm.elements.kind.value = activeCase.classification?.kind ?? "UNKNOWN";
    if (!reviewForm.elements.kind.value) reviewForm.elements.kind.value = "UNKNOWN";
    reviewForm.elements.delivery_method.value = activeCase.delivery?.method ?? "UNKNOWN";
    if (!reviewForm.elements.delivery_method.value) reviewForm.elements.delivery_method.value = "UNKNOWN";
    updateDraftOptions();
    setLocalImage(file, mime);
    uploadForm.reset();
    renderLocalDocument();
    renderCapabilities();
    syncControls();
    byId("review-heading").focus();
    return "Document uploaded. Confirm the facts you can verify from the original.";
  });
});

function reviewPayload() {
  const payload = { case_revision: activeCase.identity.case_revision };
  for (const control of reviewForm.elements) {
    if (!control.name) continue;
    if (control.name === "calendar_jurisdiction" && byId("calendar-label").hidden) {
      continue;
    } else if (control.name === "supplied_documents") {
      const names = control.value.split("\n").map((name) => name.trim()).filter(Boolean);
      if (names.length > 12 || names.some((name) => name.length > 500)) {
        throw new Error("Enter up to 12 supplied documents with no more than 500 characters per name.");
      }
      payload.supplied_documents = names.length ? names : null;
    } else if (control.type === "checkbox") {
      payload[control.name] = control.checked;
    } else if (control.name === "later_receipt_disputed") {
      payload[control.name] = control.value ? control.value === "true" : null;
    } else if (control.value && control.type === "number") {
      if (!Number.isSafeInteger(control.valueAsNumber)) {
        throw new Error("Enter the amount as a whole number within the supported range.");
      }
      payload[control.name] = control.valueAsNumber;
    } else if (control.value.trim()) {
      payload[control.name] = control.name === "currency" ? control.value.trim().toUpperCase() : control.value;
    } else {
      payload[control.name] = null;
    }
  }
  const template = draftCatalog[payload.draft_family];
  if (template) {
    const formFields = [...byId("draft-fields").querySelectorAll("[name]")];
    const fieldNames = [...(template.facts ?? []), ...formFields.map((control) => control.name)];
    payload.draft_confirmed_fields = byId("confirm-draft").checked
      ? fieldNames.filter((name) => payload[name] !== null && payload[name] !== undefined && payload[name] !== false)
      : [];
  }
  return payload;
}

function reviewValue(key) {
  const value = activeCase.delivery?.[key] ?? activeCase.facts?.confirmed?.[key];
  return value && typeof value === "object" ? value.value ?? value.normalized_value : value;
}

function dateProvenance(key) {
  if (key === "calculated_deadline") {
    return activeCase.legal_result?.calculated_deadline ? "Rule calculation. See the trace below." : "";
  }
  if (!reviewValue(key)) return "";
  const evidence = array(activeCase.evidence).find((item) => (item?.field ?? item?.key) === key);
  const date = activeCase.delivery?.[key];
  const manual = reviewForm.elements[key].value && reviewForm.elements[key].value === reviewValue(key);
  const parts = [manual ? "Entered by you" : "", evidenceSource(evidence ?? date)].filter(Boolean);
  return parts.join(" · ") || "Source details unavailable";
}

function addList(container, title, values) {
  const items = (Array.isArray(values) ? values : [values]).map((value) => detailText(value)).filter(Boolean);
  if (items.length) {
    const list = node("ul");
    list.append(...items.map((item) => node("li", item)));
    container.append(node("h4", title), list);
  }
}

function renderResults() {
  const findings = array(activeCase.findings);
  byId("findings").replaceChildren(...questions.map((question, index) => {
    const finding = findings.find((item) => item?.question === question) ?? findings[index];
    return row(text(finding?.question, question), detailText(finding?.answer, "No answer recorded."));
  }));

  const legal = activeCase.legal_result;
  byId("legal-status").textContent = legal?.status === "CALCULATED_CONDITIONAL"
    ? "Calculated (conditional)" : humanize(legal?.status, "Date assessment unavailable");
  byId("dates").replaceChildren(...Object.entries(dateFields).map(([key, label]) => {
    const value = key === "calculated_deadline" ? legal?.[key] : reviewValue(key);
    return row(label, text(value, "Unavailable"), dateProvenance(key));
  }));
  const detail = byId("legal-detail");
  detail.replaceChildren();
  const rule = [text(legal?.profile?.rule_id), humanize(legal?.profile?.qualification, ""),
    text(legal?.calendar_version)].filter(Boolean);
  if (rule.length) detail.append(node("p", rule.join(" · ")));
  addList(detail, "Notes", legal?.notes);
  addList(detail, "Still needed", legal?.missing);
  addList(detail, "Calculation trace", legal?.trace);
  addList(detail, "Rule sources", legal?.sources ?? legal?.official_sources ?? legal?.profile?.sources);

  const invoice = activeCase.invoice_axes;
  byId("invoice-axes").replaceChildren(...Object.entries(invoiceAxes).map(([key, label]) => {
    const axis = invoice?.[key];
    return row(label, humanize(axis?.status ?? axis, "Unavailable"), detailText(axis?.notes ?? axis?.detail));
  }));
  const signals = Object.entries(paymentSignals)
    .filter(([key]) => invoice?.[key] != null)
    .map(([key, label]) => row(label, humanize(invoice[key])));
  byId("payment-signals").replaceChildren(...signals);
  byId("payment-details").hidden = !signals.length;

  const savedDraft = activeCase.draft;
  const draft = savedDraft?.case_revision == null || savedDraft.case_revision === activeCase.identity.case_revision
    ? savedDraft : null;
  const draftBody = draft?.status === "DRAFT_CREATED" ? text(draft.body_de) : "";
  const draftReview = humanize(draft?.template_review_status, "");
  const draftFallback = byId("draft-family").value
    ? "No German draft is available. Check the draft fields and confirm its facts and scope."
    : "No German draft is available for the confirmed facts.";
  byId("draft-status").textContent = draftBody
    ? [humanize(draft.status, "Draft available"), draftReview, "Review before using."].filter(Boolean).join(" · ")
    : humanize(draft?.status, draftFallback);
  setMessage("draft-body", draftBody);
  const warnings = array(draft?.warnings).map((value) => node("li", detailText(value)));
  byId("draft-warnings").replaceChildren(...warnings);
  byId("draft-warnings").hidden = !warnings.length;
}

function clearPreview() {
  byId("preview").hidden = true;
  byId("preview-meta").replaceChildren();
  setMessage("packet-status", "");
  setMessage("packet", "");
  byId("instructions").textContent = "";
  byId("instructions-detail").hidden = true;
  byId("instructions-detail").open = false;
}

reviewForm.addEventListener("input", (event) => {
  if (event.target.name === "kind") updateDraftOptions();
  else if (event.target.name === "draft_family") renderDraftFields();
  else if (byId("draft-fields").contains(event.target) && event.target.tagName === "SELECT") {
    const name = event.target.name;
    renderDraftFields(true);
    reviewForm.elements[name].focus();
  }
  if (event.target.id !== "confirm-draft") byId("confirm-draft").checked = false;
  dirty = true;
  if (reviewed) setMessage("notice", "");
  clearPreview();
  syncControls();
});

reviewForm.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!activeCase || busy) return;
  run("Reviewing the confirmed facts…", async () => {
    const payload = reviewPayload();
    acceptCase(await postJson(`${casePath()}/review`, payload), activeCase.identity);
    reviewed = true;
    dirty = false;
    clearPreview();
    byId("purpose").value = invoiceKinds.has(activeCase.classification?.kind)
      ? "INVOICE_SECOND_LOOK" : "TRIAGE_COMPLETENESS";
    renderLocalDocument();
    renderCapabilities();
    renderResults();
    syncControls();
    byId("results-heading").focus();
    return "Confirmed facts saved.";
  });
});

function matchesEnums(value, enums, extraKeys = 0) {
  return Boolean(value && typeof value === "object" && !Array.isArray(value) &&
    Object.keys(value).length === Object.keys(enums).length + extraKeys &&
    Object.entries(enums).every(([key, values]) => Object.hasOwn(value, key) && values.includes(value[key])));
}

function verifiedPacket(outbound, purpose) {
  const serialized = typeof outbound === "string" ? outbound : JSON.stringify(outbound);
  if (!serialized) return "";
  let packet;
  try {
    packet = JSON.parse(serialized);
  } catch {
    return "";
  }
  if (!matchesEnums(packet, packetEnums, 2) || packet.purpose !== purpose ||
      !matchesEnums(packet.checks, checkEnums) ||
      !Array.isArray(packet.requested_outputs) || packet.requested_outputs.length !== outputEnums.length ||
      !outputEnums.every((value, index) => packet.requested_outputs[index] === value)) return "";
  const compact = serialized.replace(/("(?:[^"\\]|\\.)*")|[\t\n\r ]+/g, (_match, quoted) => quoted ?? "");
  if (compact !== JSON.stringify(packet)) return "";
  return serialized;
}

function renderPreview(result, purpose) {
  byId("preview-meta").replaceChildren(
    row("Status", humanize(result?.status, "Preview unavailable")),
    row("Mode", humanize(result?.mode ?? session?.mode)),
    row("Provider", text(result?.provider, "Unconfigured")),
    row("Model", text(result?.model, "Unconfigured")),
  );
  const serialized = verifiedPacket(result?.outbound_json, purpose);
  setMessage("packet", serialized);
  setMessage("packet-status", serialized ? "" : result?.outbound_json == null
    ? "The local service did not make a packet available."
    : "The returned packet could not be verified against the enum-only contract.");
  const instructions = text(result?.system_instructions);
  byId("instructions").textContent = instructions;
  byId("instructions-detail").hidden = !instructions;
  byId("preview").hidden = false;
}

byId("purpose").addEventListener("change", clearPreview);
previewForm.addEventListener("submit", (event) => {
  event.preventDefault();
  if (!activeCase || !reviewed || dirty || busy) return;
  clearPreview();
  run("Building the local preview…", async () => {
    const purpose = byId("purpose").value;
    const result = await postJson(`${casePath()}/preview`, {
      case_revision: activeCase.identity.case_revision,
      purpose,
    });
    renderPreview(result, purpose);
    return "";
  });
});

byId("delete-case").addEventListener("click", () => {
  if (!activeCase || busy || !window.confirm("Delete this case and its locally stored document?")) return;
  run("Deleting the local case…", async () => {
    await api(casePath(), { method: "DELETE" });
    activeCase = null;
    reviewed = false;
    dirty = false;
    reviewForm.reset();
    previewForm.reset();
    clearPreview();
    setLocalImage(null, "");
    byId("documents").replaceChildren();
    byId("evidence").replaceChildren();
    byId("findings").replaceChildren();
    byId("dates").replaceChildren();
    byId("legal-detail").replaceChildren();
    byId("invoice-axes").replaceChildren();
    byId("payment-signals").replaceChildren();
    setMessage("draft-body", "");
    byId("draft-warnings").replaceChildren();
    updateDraftOptions();
    renderCapabilities();
    syncControls();
    byId("upload-heading").focus();
    return "Case deleted.";
  });
});

byId("retry-session").addEventListener("click", connect);
connect();
