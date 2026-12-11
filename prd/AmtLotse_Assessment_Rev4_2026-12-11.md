# AmtLotse — Revised Assessment and Implementation Plan, Rev 4

**Date:** 11 December 2026  
**Decision:** Proceed with a bounded local prototype, add evidence-based invoice checks, and implement commercial second opinions through a separately qualified export boundary.  
**Evidence status:** Research and specification. No application, model stack, target laptop, deadline engine, or commercial API was executed for this assessment.

## Preamble: intent, synthesis, and critical review

### A. Initial intent and review coverage

The original goal is to deliver AmtLotse: a useful, locally running assistant that helps Berlin residents understand administrative letters, identify important dates and payment inconsistencies, and prepare German replies they can understand in their own language. The supplied brief places a four-engineer team on one AMD Ryzen AI laptop with 32 GB unified memory during a 12:00–17:00 CET hackathon on 11 December 2026, followed by preparation and judging. Those event details are supplied project constraints, not independently verified event facts.

The requested stack remains **AMD GAIA and Lemonade; Nanbeige/Nanbeige4.2-3B; Docling 2 with nvidia/Nemotron-3.5-Parse; and google/embeddinggemma-2**. Domain coverage remains LEA, Finanzamt, rbb/Beitragsservice, private invoices and collection demands, and court dunning documents. English is the default; German formal and plain-language output, Turkish, Syrian Arabic with right-to-left layout, Polish, Spanish, French, Romanian, and Italian remain in scope.

The added instruction is substantive: **detect suspicious official-looking Rechnungen, including a search/verification workflow, and use GLiGuard-related local PII handling to obtain a commercial AI second opinion**. A cloud request changes the network promise. Rev 4 therefore keeps an entirely offline core and gives each external operation its own explicit, reviewable boundary.

The complete supplied Rev 3 was reviewed. Its retrospective account of Rev 1 and Rev 2 was synthesized, but those two original documents were not available after targeted retrieval. This assessment does not claim an independent line-by-line review of missing originals. Three separate reviews examined runtime feasibility, legal/fraud reasoning, and privacy/scope. Twelve additional searches were then conducted sequentially, with source ingestion before adapting the next query; the complete query ledger appears in Appendix A and the accompanying JSON ledger.

### B. Synthesis before criticism

The prior work has a coherent product underneath its overclaims:

| Prior contribution | What Rev 4 preserves | What must change |
|---|---|---|
| Local document comprehension | Private originals stay on the laptop; useful results remain available without a network | Offline execution must be demonstrated at the network boundary |
| Models extract; deterministic code verifies | Evidence-backed fields, arithmetic, versioned date rules, bounded templates | Determinism cannot repair the wrong legal rule or an unconfirmed input |
| Visual grounding | Original pages, clickable evidence, printed/QR comparisons | Coordinate transforms, OCR disagreements, and hidden PDF text need explicit handling |
| Bilingual correspondence | German draft alongside aligned explanations in the selected language | Qualification must cover meaning, not only layout or a glossary |
| Berlin knowledge base | Curated local institutional and procedural sources | Sources require purpose, jurisdiction, freshness, and applicability metadata |
| Four independent engineering streams | A shared contract, a joined vertical workflow, and a feature freeze | Add clear ownership of privacy and external requests; preserve one integration receipt |
| Live offline demonstration | Synthetic documents and visible execution evidence | Replace invented memory, latency, and egress values with measurements |
| New invoice and second-opinion features | Search known warning patterns; challenge the local interpretation | Separate factual consistency, authenticity, debt validity, procedural urgency, and export permission |

This synthesis supports proceeding. The main weakness is that Rev 3 repeatedly treats a plausible implementation technique as proof of the desired outcome.

### C. Findings that materially change the plan

**1. The additional features are not integrated into Rev 3's contract.** Its opening instruction asks for invoice-fraud search and commercial review, while the body retains an unconditional offline promise. A selectable network mode is necessary, but it does not itself authorize sending a document. The concrete fix is an offline evidence store, an official-source lookup broker, and a minimal commercial-review packet with its own approval.

**2. GLiGuard is not a sufficient model specification for PII redaction.** Fastino distinguishes moderation classification from entity-span extraction. Its combined **GLiNER2-Guardrails-PII-Multi** checkpoint is a real candidate for the requested function; it documents 42 PII types and seven European languages. That does not establish coverage for Turkish, Arabic, Polish, or Romanian input. A German letter displayed in Arabic is a separate issue from a letter containing Arabic names or Arabic free text. [GUARD-PII] [GUARD-TUTORIAL]

**3. Successful span detection does not prove anonymization.** The PII model's own evaluations are limited; SPY is a synthetic benchmark. Academic subject-inference evaluation shows why replacing named spans may leave identifying relationships. A firsthand practitioner comparison and its code also expose the difference between overlap-based entity scores and the exact characters actually removed. Rev 4 tests outbound bytes, complete span coverage, and contextual minimization. It does not import the practitioner's model ranking or threshold into a different GLiNER2 checkpoint. [GLINER-PII] [SPY] [SPIA] [SOCIAL-PII] [SOCIAL-CODE]

**4. Nanbeige's name is not its complete memory budget.** The official card distinguishes roughly 4B total parameters from 3B non-embedding parameters. It also distinguishes later architectural additions from the 4.2 model. Current llama.cpp source contains the looped model implementation, but that does not verify Rev 3's exact minimum Lemonade release or a particular converted artifact. Context, KV allocation, runtime scratch space, and the newly added PII model must enter the budget. Published thinking-mode results do not qualify the proposed non-thinking configuration. [NANBEIGE] [NB-CONFIG] [LLAMA-NB]

**5. OCR and embedding claims need different kinds of verification.** NVIDIA's Parse material supports the small model and optional drafter, but its H200/vLLM measurements do not establish Ryzen/Lemonade throughput. Docling issue reports support regression fixtures, not a universal conclusion that every V2 configuration fails. Google explicitly warns about FP16 activation overflow for EmbeddingGemma 2; a quantized weight filename is not evidence that the actual activation path is safe. Context size, batch size, and per-sequence limits must be tested separately. [NEMOTRON] [NEMO-SERVING] [DFLASH] [DOCLING-3158] [DOCLING-3553] [EG2]

**6. Framework policy is not a complete air gap.** GAIA's documented local-AI policy has boundaries involving downloads, custom tools, sidecars, and server placement. The NPU guide also describes a substantially larger optional model memory requirement than Rev 3 assumes. Keep the optional NPU experiment outside the critical path and verify actual egress, device routing, and process ownership. [GAIA-POLICY] [GAIA-NPU]

**7. There is no universal issue-date-plus-four-days algorithm.** AO §122 and VwVfG §41 refer to dispatch, not simply the date printed on the letter. Later arrival and nonreceipt matter. Parliamentary materials explicitly preserve an AO-specific weekend treatment. Formal court service is a separate event. Rev 4 requires an applicable rule profile and confirmed prerequisites before showing a calculated legal date. An explicit date printed in a letter remains visible even when the statutory calculation is unavailable. [AO122] [VWVFG41] [POSTMODG]

**8. Court urgency needs procedural state, not an absolute “14 days and everything is lost” warning.** A Mahnbescheid requests action within two weeks, while §694 addresses objection until a Vollstreckungsbescheid is ordered. A Vollstreckungsbescheid has a different remedy state. The issuing court matters; Berlin residence does not automatically make Wedding the recipient of an objection. Generating a form, completing a portal screen, and evidencing timely receipt are different events. [ZPO692] [ZPO694] [ZPO700] [ZPO339] [MAHN-FAQ]

**9. Fraud signals must not become unsupported verdicts.** Berlin's court pages warn about forged register/Justizkasse invoices and publish accounts distinguished by court and purpose. A valid checksum, familiar logo, genuine register details, or matching QR establishes none of the legal debt. Conversely, an unfamiliar or non-German account is not proof of fraud. A genuine court process concerning a disputed debt remains urgent. [BERLIN-FRAUD] [BERLIN-ACCOUNTS]

**10. Templates and disclaimers are not legal clearance.** RDG and StBerG focus on the activity performed. The smartlaw judgment permitted the particular standardized generator before the court, which prevents a blanket claim that all automated drafting is unlawful; it does not clear AmtLotse's individualized legal/tax determinations. An objection does not generally suspend tax collection, and §81 residence effects depend on qualifying facts. Redaction likewise does not remove GDPR relevance when reidentification remains possible. [RDG2] [STBERG2] [SMARTLAW] [AO361] [AUFENTHG] [EU-PRIVACY]

### D. Revised decision

Build the useful workflow, with precise limits that the interface and acceptance suite enforce. Preserve every requested component as a named qualification obligation. Report a blocked integration honestly instead of silently substituting another model. Preserve the fraud and commercial-review additions as implemented workflows with their own proof of operation. The result should distinguish **source-supported design**, **measured implementation**, **unresolved applicability**, and **disabled capability**.

=====

# Actionable assessment: AmtLotse Rev 4

## 1. Product contract and completion levels

AmtLotse helps a person answer five questions: **What is this document? What facts and dates does it contain? What needs independent verification? What can I prepare next? What remains uncertain?**

The complete requested delivery contains:

1. A local upload-to-explanation path through the named stack.
2. Source-linked extraction, bounded retrieval, deterministic factual checks, and document-specific date rules.
3. German draft preparation with aligned multilingual explanations.
4. An invoice review that searches locally cached official warnings and can separately request a current official-source check.
5. Local GLiGuard-related PII processing and a constrained commercial second opinion on reviewed, abstracted facts.
6. Synthetic acceptance fixtures, one qualification receipt, measured resource usage, and an honest demonstration.

Qualification is tracked per capability using **UNQUALIFIED, QUALIFIED, BLOCKED, or DISABLED**. “QUALIFIED” means the declared tests passed on the recorded configuration; it is not certification of unrestricted correctness.

| Capability | Completion evidence | If unavailable |
|---|---|---|
| Requested local stack | All mandatory adapters run through the UI's actual path | Report REQUESTED_STACK_BLOCKED; a labeled partial demonstration may remain usable |
| Local invoice checks | Positive and negative fixtures preserve all four finding axes | Show only the checks actually completed |
| Official-source lookup | Approved public request, source provenance, restricted destination, failure handling | Cached sources remain usable with their age shown |
| Commercial second opinion | Exact-packet approval and one actual synthetic provider request, plus adverse-path tests | Preview/mock is labeled; feature remains BLOCKED or DISABLED |
| Each output language | Reviewed static text, numerical invariants, layout and domain fixtures | Preserve the language in scope; identify unqualified output instead of claiming full support |
| Production use | Appropriate legal, privacy, security, language, and operational review of actual behavior | Synthetic demonstration only; no deployment-compliance claim |

The offline core never waits for a commercial request to succeed. Completing the offline core alone does not count as completion of both newly requested features.

## 2. Architecture and user journey

The local core owns originals, page images, OCR, document revisions, identifiers, account details, legal inputs, and drafts. GAIA invokes a fixed set of application tools; Lemonade serves qualified local models. Models propose extraction or explanation. Application code controls permitted tools, evidence states, date-rule applicability, network actions, and rendering.

```mermaid
flowchart TD
    A["Local document and envelope"] --> B["Extraction and evidence store"]
    B --> C["Confirmed facts and rule checks"]
    K["Versioned Berlin sources"] --> C
    C --> D["Explanation and draft"]
    C --> E["Minimal export builder"]
    E --> F{"Review and explicit send"}
    F --> G["Restricted external broker"]
    G --> H["Separate external opinion"]
    H --> D
```

The source page remains visible beside the result. The application first identifies the document class and highlights critical fields; the user resolves uncertain dates, accounts, amounts, and procedural status. The result then presents immediate attention items, confirmed facts, unresolved questions, independent verification routes, and eligible drafts. A commercial opinion appears in a separate panel and cannot overwrite the evidence or computed result.

Treat every document, QR payload, retrieved page, model response, and external opinion as untrusted content. None may change network mode, call an arbitrary tool, select an arbitrary URL, set a verification badge, or execute a command. Render text safely, with external resources disabled by default.

Bind the local service to loopback, restrict browser origins, use a per-session action token, and protect state-changing endpoints against cross-origin requests. Do not assume loopback alone prevents another webpage from reaching a local API. Keep uploaded documents outside static web roots; enforce MIME/signature checks, file/page limits, render limits, and cancellation.

No automatic payment, filing, email, authority upload, or debt admission is part of this prototype. The positive deliverable is a comprehensible, evidence-backed draft and the verified instructions needed for the user's next step.

## 3. Runtime and resource qualification

### 3.1 Preserve the requested stack and qualify the actual machine

AmtLotse retains **AMD GAIA and Lemonade**, **Nanbeige4.2-3B**, **Docling 2 with Nemotron-3.5-Parse**, and **EmbeddingGemma 2**. The requested components remain explicit requirements; an unavailable integration is reported as a blocker, not silently replaced while retaining the original product claim.

Freeze the laptop's actual CPU/APU, usable RAM, OS/build, driver, runtime builds, and model artifacts before further integration. Windows DirectML, Linux ROCm, Vulkan, and FLM are distinct execution paths. Record one tested backend/device per adapter. “PyTorch ROCm-Vulkan” is not an adequate backend specification.

Every capability has one status:

| Status | Meaning |
| --- | --- |
| `UNQUALIFIED` | Selected or supported upstream, but not demonstrated through this application's installed path. |
| `QUALIFIED` | Passed the specified fixtures on the recorded machine and configuration. |
| `BLOCKED` | A required artifact, dependency, execution path, or acceptance check prevents use. |
| `DISABLED` | Intentionally inactive; never included in the live capability claim. |

The runtime manifest records repository/revision, filename, SHA-256, license, tokenizer revision, package/build/commit, backend, device, arithmetic, input/output limits, and qualification evidence. Upstream support is evidence to attempt a probe; it does not establish support in the installed Lemonade distribution. Mainline llama.cpp contains Nanbeige code, but this assessment does not infer a universal Lemonade release floor from it. [Nanbeige implementation][LLAMA-NB]

### 3.2 Probe the installed request path

Probe the same GAIA → Lemonade → Nanbeige path used by the interface. Verify a bounded completion, schema-valid extraction, known template selection, malformed-output handling, and timeout. Record whether thinking controls and tool serialization are honored; do not assume that a model-card option survives every serving layer. Nanbeige's published benchmark configuration does not establish the performance of this application's proposed non-thinking configuration. Its card distinguishes approximately **4B total parameters from 3B non-embedding parameters**. [Nanbeige model card][NANBEIGE]

Inspect the active Lemonade configuration before editing it. The reported embedding-label issue warrants checking the loaded model's effective embedding capability, not applying an unconditional historical patch. Save any necessary version-specific change with before/after endpoint results. Context, batch, and microbatch settings must be confirmed in the effective recipe. [Embedding-label issue][LEMONADE-1745] [Lemonade configuration][LEMONADE-CONFIG]

Retain GAIA's local-provider policy where supported, while enforcing the core's network boundary separately. A framework setting cannot prove that the browser, updater, OCR stack, or another Python package emits no traffic. Qualify NPU operation only for a supported model/backend combination and verified device routing. The presence of an AMD NPU does not demonstrate that the requested embeddings or OCR model runs on it. [GAIA policy][GAIA-POLICY] [GAIA NPU guidance][GAIA-NPU]

Nemotron's documented serving route and output contract are the starting point for its adapter. A native endpoint described upstream is **not proof of AMD laptop compatibility**, availability through Lemonade, or GGUF compatibility. Attempt the selected route with a real synthetic page and record its actual backend. A successful alternative OCR path does not qualify the mandatory Nemotron integration. Speculative decoding through DFlash is separately qualified and initially disabled if it adds integration risk. [Nemotron][NEMOTRON] [Serving documentation][NEMO-SERVING] [DFlash][DFLASH]

### 3.3 Bound resource use and measure it honestly

Use one active document job and a bounded queue. Display progress, support cancellation, and impose per-stage timeouts. Avoid concurrent OCR, large embedding batches, PII screening, and generation until their combined resource behavior has been measured. Models may remain resident if qualified; simultaneous residency is not a prerequisite for truthful execution of the requested stack.

The official Nanbeige configuration has 22 physical layers, two loops, eight KV heads, and head dimension 128. The opened llama.cpp implementation shares physical weights across loops but allocates distinct logical KV slots. For a single 8,192-token sequence with two-byte K/V storage, the configuration-derived estimate is:

\[
2\,(K,V)\times44\times8192\times8\times128\times2\ \text{bytes}
=1{,}476{,}395{,}008\ \text{bytes}=1.375\ \text{GiB}.
\]

At 262,144 tokens, the same arithmetic gives 44 GiB of KV alone. These estimates exclude padding, allocator, graph, and workspace costs and must be checked against the pinned serving build. [Official configuration][NB-CONFIG] [KV implementation][LLAMA-NB]

Start with an explicitly bounded context no greater than 8,192 tokens, reducing it if necessary. Account for instructions, tool descriptions, extracted text, retrieval, and generated output within that limit. Determine weight size from the actual artifact; neither the model's name nor an estimated download size establishes resident memory.

Measure system physical-memory peak and device allocation separately during cold loading and repeated document processing. Include the CPU PII model, page buffers, embedding batches, browser, and load-time peaks. Shared mappings can make summed process RSS misleading. The project acceptance margin is peak physical-memory use below 85% of measured usable RAM; report this as a chosen engineering threshold, not a hardware guarantee. Failure triggers reduced concurrency, context, or batches and a rerun with the changed profile.

The CPU GLiNER2 service consumes the same system RAM and competes with Docling and tokenization for CPU resources. Set an explicit small thread budget, serialize PII calls, and measure its resident cost. Isolate adapter environments if dependency requirements conflict. The cloud broker must receive only an approved export; it must not reload the model, regenerate the text, or access original documents.

Remove universal five-second promises. Record cold startup, extraction, retrieval, local generation, PII screening, first useful result, and complete result separately. Use one cold trial and at least five warm repetitions per selected demonstration document; report counts, median, observed maximum, failures, and output lengths. These small samples do not establish a stable population p95. Telemetry comes from instrumentation, never from model-generated JSON or hardcoded example values.

## 4. Document extraction and local retrieval

### 4.1 Route documents without losing evidence

Accept bounded PDF, JPEG, and PNG inputs. Enforce file/page/pixel limits and parser timeouts before inference. Keep the original locally; preprocessing produces derived images with recorded transformations. Do not irreversibly downsample every page to an arbitrary small dimension when account numbers or dates require a detailed crop.

For digital PDFs, use native text/layout extraction when usable. For scans and photos, use the qualified Nemotron path, with Docling contributing the applicable layout/document representation. Avoid redundant full-page OCR unless resolving a specific conflict. A native text layer is not proof that its contents match the visible page. Conflicting visible and extracted amounts, accounts, or dates force review.

Select the Docling table configuration using representative fixtures on the pinned version. The cited issue reports support testing row duplication and merged cells; they do not prove that every TableFormer V2 version fails or every V1 output is correct. Do not impose a universal version ban from individual reports. [Docling issue 3158][DOCLING-3158] [Docling issue 3553][DOCLING-3553]

Every critical field retains raw text, normalized value, page/span, extraction method, and review state. Define boxes as `[x0,y0,x1,y1]` in the range `[0,1]`, with top-left origin and explicit page dimensions. Preserve rotation and crop transforms so overlays map back to the original page. Missing geometry is reported as missing; it must not be manufactured from approximate reading order.

Incomplete pages, unreadable dates, uncertain digits, duplicate table rows, and truncated OCR produce `NEEDS_REVIEW`. Compare printed payment fields with decoded EPC data as independent extracted observations. A disagreement is evidence of inconsistency, not proof of fraud. Treat OCR Markdown/HTML and document instructions as untrusted content; render safely and grant them no tool or network authority.

### 4.2 Qualify EmbeddingGemma's complete embedding path

Use the model's documented query/document formatting, applied exactly once:

```text
task: search result | query: {query}
title: {title} | text: {content}
```

Configure supported arithmetic and avoid FP16 activation execution where the model documentation warns against it. A Q8 artifact label alone does not establish the activation arithmetic used by the serving backend. [EmbeddingGemma 2 documentation][EG2]

The initial maximum is **1,024 tokens per sequence**, including prefixes and special tokens, or the backend's lower tested limit. Tokenize with the recorded tokenizer. A higher limit requires a successful boundary probe on the actual recipe. Total context, individual sequence length, batch size, and microbatch size are separate constraints: `ctx=8192` with a 2K microbatch does not qualify arbitrary 8K sequences. Over-limit input is chunked or rejected before inference, never silently truncated.

Require finite, nonzero **768-dimensional** output, documented normalization, correct prefix handling, stable dimensions across languages, and a small retrieval fixture containing relevant and deliberately unrelated passages. Check empty input, the declared maximum, and one over-limit request. Any failed qualification blocks semantic retrieval; lexical results may remain available under an explicitly degraded label.

### 4.3 Keep the corpus small and reproducible

Use approximately 150 curated chunks in SQLite, with a small exact vector comparison over the loaded matrix. This preserves the requested embedding model while avoiding an unnecessary approximate-index service. Each chunk records source URL, title, authority, retrieval/verification date, applicable jurisdiction, revision/hash, and document text. Version the chunking, prefixes, tokenizer, dimension, and normalization with the stored vectors.

The initial text-only profile uses chunks of up to 256 content tokens with 32-token overlap; the complete prefixed sequence must still pass the actual tokenizer limit. Normalize full 768-dimensional vectors and compare them by exact FP32 dot product. Use SQLite FTS5 lexical ranking alongside vector ranking, after filtering sources by supported jurisdiction, procedure, and effective period. Fuse the two rankings with equal reciprocal-rank contributions, 1/(60 + rank), where ranks start at one and an absent result contributes zero. Break ties by stable chunk ID; return at most five chunks and one evidence entry per identical passage. Record the recipe and verify FTS5 availability rather than silently changing the scorer.

Return source IDs with every passage and keep the total retrieval text within the generation context budget. Missing evidence yields an explicit unresolved result. Retrieved text can support an explanation; it cannot establish that an invoice sender is authentic, that a legal rule applies, or that a payment should be made. Multimodal fingerprints and reduced-dimension embeddings remain separate disabled enhancements until qualified.

## 5. Document-specific legal and deadline rules

### 5.1 Qualification, evidence and useful incomplete results

Implement separate rule profiles for document type, jurisdiction, delivery method and effective legal period. An issuer label alone must never select a deadline. Each profile records its rule ID, version, official sources, effective dates, review date, prerequisites, calculation steps, exceptions, supported submission channels and acceptance fixtures. Profiles begin `UNQUALIFIED`; move to `QUALIFIED` only after their source and fixture checks pass. Use `BLOCKED` for a failed qualification requirement and `DISABLED` for a deliberately excluded profile. A qualified profile can still return `needs_confirmation` for an individual document. This specification does not certify the profiles or their implementation.

Keep `document_date`, `dispatch_date`, `actual_receipt_date`, `formal_service_date`, `explicit_response_date` and `calculated_deadline` separate. Each field retains its source span, extraction status and any user correction. Store the applicable rights instruction as evidence. Never convert a printed issue date into dispatch, the day someone opened a letter into service, or an explicit requested date into a statutory appeal deadline. The four-day ordinary-post provisions refer to dispatch and contain delivery exceptions; formal service is a different route. [AO122] [VWVFG41]

When prerequisites are missing, still explain the document, highlight relevant dates and instructions, identify the missing fact, and provide a specific next step. For example: “Please check the service date written on the envelope; the date you opened the letter may differ.” Preserve the original wording of an explicit date without silently extending it. Every calculated result must expose its assumptions and source-backed steps.

### 5.2 Qualified AO ordinary-post profile

The initial supported tax calculation covers a domestic ordinary-post administrative tax decision with the applicable objection route, confirmed dispatch evidence, sufficient notification facts and an applicable rights instruction. Check for reported later arrival or nonreceipt before calculating. Do not apply this profile to electronic delivery, portal retrieval, foreign post or formal service. The change to four days does not establish a universal rule for every public authority. [AO122] [POSTMODG]

For eligible cases, calculate the fourth calendar day after dispatch. Under the reviewed **AO-specific** rule, move that notification-fiction endpoint forward when the applicable Saturday, Sunday or public-holiday rule requires it. Established later receipt invokes the applicable exception; unresolved delivery disputes produce a confirmation request. Earlier physical arrival must not silently shorten the applicable fiction. Then add one calendar month for the supported objection and apply the applicable end-of-period rollover. Use calendar-month arithmetic, including the last-day rule when the destination month lacks the corresponding date. Do not implement one month as 30 days or copy the AO notification-day rollover into VwVfG profiles. Missing or incorrect rights instructions require a different assessment under AO §356. [AO] [AO122] [BGB188]

Example, conditional on confirmed prerequisites and the relevant Berlin calendar: dispatch on 9 December 2026 gives a fourth day of 13 December, a Sunday. The qualified AO rollover gives 14 December as the notification date and 14 January 2027 as the one-month end date. A document merely dated 9 December does not supply enough evidence for that result. Present the calculation as dependent on its stated facts.

Prepare an objection draft only after the user selects that action and confirms its factual scope. An objection and an application for *Aussetzung der Vollziehung* are separate actions. Objection alone generally does not stop tax collection, and requesting suspension is not receiving it. Maintain separate fields for `objection_drafted`, `objection_submitted`, `suspension_requested` and `suspension_granted`; the last requires evidence of the relevant decision. Do not insert unsupported grounds or assert that an objection is timely merely because a template rendered successfully. [AO361]

### 5.3 Court documents: actionable guidance with correct procedural distinctions

Identify `MAHNBESCHEID`, `VOLLSTRECKUNGSBESCHEID` and other or uncertain court documents separately. Envelope color is a clue, not proof; grayscale scans must work. Extract the issuing court, case number, document heading, service evidence and instructions. A Berlin resident's case must not automatically be addressed to Wedding: use the verified issuing or competent court. Wedding remains a supported demonstration issuer. [MAHN-FAQ]

For a domestic *Mahnbescheid* with confirmed service date, show the two-week action date using the applicable ZPO/BGB calculation. Explain that issuance does not mean the court has substantively established entitlement to the claimed debt. Provide a visual guide to the supplied form and explain full versus partial objection as a decision for the user. Do not automatically tick full objection or add four postal-fiction days. [ZPO692] [ZPO222] [BGB188]

If the initial action date has passed, retain urgency and explain that procedural status matters. ZPO §694 permits written objection while a *Vollstreckungsbescheid* has not been ordered and addresses treatment of late objection as *Einspruch*. Therefore, “all rights lost” is prohibited. Help the user find immediate qualified assistance and the issuing court's verified procedural information. A telephone enquiry does not itself constitute an objection. [ZPO694] [MAHN-FAQ]

For a domestic *Vollstreckungsbescheid*, use a separate two-week *Einspruch* profile and explain its provisionally enforceable status. Foreign or public service must not reuse the domestic calculation. Do not imply that objection automatically stops enforcement. An uncertain service date produces immediate guidance and a confirmation request, not an invented deadline. [ZPO700] [ZPO339]

Recommend the supplied form and current official instructions without claiming that every alternative written objection is invalid. Explain whether an online route actually submits or only creates a printable document. Ordinary email is generally insufficient for these court remedies; professional electronic-filing duties have their own rules. Track `DRAFT_CREATED`, `USER_REVIEWED`, `SUBMISSION_REPORTED` and `RECEIPT_EVIDENCED` distinctly. Printing, exporting or completing a form cannot set the last two states automatically. Emphasize timely receipt through an accepted channel rather than merely posting by the displayed date. [MAHN-FAQ] [AO]

### 5.4 LEA, broadcasting contributions and assistance boundaries

For LEA requests, explain the requested documents and explicit dates, then offer a factual cover letter, clarification request or extension request with its purpose clearly stated. Do not assign a generic appeal deadline to every *Nachforderung*. Explain AufenthG §81(4) continuation only with its conditions: a qualifying existing title, timely qualifying application and applicable exceptions. Nationality, an expired plastic card or an employer-document request does not establish continued residence, work or travel permission. [AUFENTHG]

For rbb/Beitragsservice, distinguish reminders from formal decisions and use a separately reviewed applicable legal regime. Without that qualification, explain the document, its explicit dates and rights instruction, and support factual household or exemption enquiries. Do not infer federal VwVfG applicability from the sender category. Source-backed Berlin routing records must identify the verified authority and channel rather than rely solely on a department or tax-number prefix. [VWVFG41] [BERLIN-CONTACT]

Preserve explanation and drafting functionality while assessing its actual legal-service scope. Neither a blanket prohibition on automated document tools nor “RDG compliant because Jinja” is justified. Individualized legal and tax determinations require scope and authorization review; tax assistance also raises StBerG questions. Record reviewers and versions for wording described as reviewed. Do not automatically deny debts, acknowledge liability or promise a legal outcome. [RDG2] [STBERG2] [SMARTLAW]

## 6. Official-looking invoice fraud checks

### 6.1 Document types and independent findings

Add official-fee invoices, private invoices and register-listing offers alongside collection notices and court documents. Berlin's official fraud warnings provide relevant exemplars for invoices that imitate courts or registration services. Visual similarity, public company facts and plausible amounts are evidence to inspect; they do not independently authenticate the sender. [BERLIN-FRAUD]

Return four separate findings:

| Axis | Supported question and output |
| --- | --- |
| Internal consistency | Do visible text, QR payload and arithmetic agree? Return consistent, inconsistent, not checked or OCR confirmation required. |
| Issuer/payment authentication | Does independent evidence connect this issuer, account and payment purpose? Return a scoped source match, source conflict or verification required. |
| Debt validity | Is the particular debt established? Ordinarily return not determined, user disputed or supporting documents identified; never infer validity from appearance. |
| Procedural urgency | Is there a court action, explicit requested date or qualified statutory deadline? Preserve this independently of fraud signals. |

No combined green badge may imply that a debt is owed. Suspected fraud must not cancel the need to verify and respond to a possible genuine court document. A *Mahnbescheid* itself does not establish the substantive claim. [ZPO692]

### 6.2 Payment checks and account provenance

Validate extracted IBAN syntax/checksum using pinned national-format data; Swift publishes the national IBAN registry. Compare visible payment fields only with a QR payload recognized by a versioned, qualified EPC parser. A generic web QR, unsupported payment format, missing amount, or unreadable code returns an explicit unsupported/missing observation, not a match or a zero amount. [SWIFT-IBAN]

If extraction is uncertain, request confirmation before escalating a mismatch. A matching QR payload establishes consistency only; an attacker can print the same account twice. An absent account-list entry or foreign SEPA account must not independently produce a fraud verdict. Show each signal and its practical verification step.

Use purpose-scoped account records containing `issuer_id`, `payment_purpose`, account identifier, official source URL, retrieval date, effective dates when known, review deadline, source hash and review status. A match for one public payment purpose does not authenticate another. Display: “Matches the account published for this issuer and purpose in the source checked on [date].” Never replace that statement with “genuine invoice.” Expired or conflicting records require verification. Official account publications support this limited comparison, not the validity of an individual demand. [BERLIN-ACCOUNTS]

Compare changed account details with previously verified records when available. Preserve both records and explain the change; do not silently update the trusted record from the invoice. An official-looking register offer should expose the offer or subscription wording, alleged order basis and distinction from a compulsory public fee. [BERLIN-FRAUD]

### 6.3 Independent verification and collection fees

Offline verification uses a dated official-source snapshot with visible freshness. An optional public-source check may retrieve a separately selected official authority page using generic issuer information. It must not send the private document, name, address, case number, tax identifier, invoice identifier or raw account number as a search query. Never use an invoice-provided URL, QR link, phone number or email as the independent trust source. Where the snapshot cannot resolve the question, show the verified official contact and the exact discrepancy to ask about. [BERLIN-CONTACT] [BERLIN-FRAUD]

Implement a concrete search path: classify the claimed institution and invoice pattern locally; retrieve cached warning/account/contact passages; show their titles, dates, and matching indicators; then offer a current official-source check. The public request contains only a registered route ID, a public issuer-directory ID, and the verification purpose. For example, an Amtsgericht Charlottenburg register-invoice case selects the maintained court-warning and court-account routes. The route registry supplies the URLs independently of the invoice. The user sees the exact destinations before sending, and the response records the fetched source hash and retrieval time. A failed or inconclusive lookup leaves authentication unresolved.

For collection fees, first extract principal, interest, charges, dates and the stated basis. Compare arithmetic and supported rule prerequisites. A large fee or missing itemization triggers review; it does not automatically establish illegality or fraud. An enabled fee-rule profile must identify its effective schedule, required circumstances and calculation evidence. Otherwise provide a factual itemization request and an appropriate referral.

A commercial model's optional second opinion remains an additional interpretation of the permitted scrubbed packet. It is not independent issuer authentication, proof that a debt exists or a legal ruling. It cannot overwrite verified source facts, deadline calculations, user decisions or unresolved evidence states.

## 7. GLiGuard, PII handling, and commercial second opinions

### 7.1 Purpose and qualification

AmtLotse must retain its complete offline workflow and add a useful, optional commercial second opinion. The external model reviews abstracted findings, proposes alternative interpretations, and identifies missing evidence or questions. It does not authenticate a document, determine a debt, compute a legal deadline, choose a payee, or authorize payment or filing. Original documents and identifying case details remain local.

Use **`fastino/GLiNER2-Guardrails-PII-Multi` locally on the CPU** for the requested GLiGuard/PII function. Pin the checkpoint revision, package version, label inventory, thresholds, and text-offset convention. The combined model supports both moderation and PII extraction; the standalone GLiGuard moderation checkpoint is not a substitute for span extraction. Its documented languages are English, French, Spanish, German, Italian, Portuguese, and Dutch. The official materials describe 42 PII types and acknowledge limitations including unmeasured non-European scripts. [GUARD-PII] [GUARD-TUTORIAL]

UI-language qualification and privacy-model qualification are separate. An Arabic interface can display reviewed local strings while processing a German source. That does not qualify Arabic names, mixed-script text, Turkish questions, or Polish/Romanian source passages for redaction. Never translate raw private text merely to bypass this boundary. Measure detection on the actual source-language and script combinations. Published PII benchmark results demonstrate incomplete detection, not a document-specific leakage probability. [GLINER-PII] [PII-PAPER] [SPY]

Use these capability statuses throughout:

| Status | Meaning |
| --- | --- |
| `UNQUALIFIED` | Configuration exists but its required execution and acceptance evidence is incomplete. |
| `QUALIFIED` | The exact configuration passed the applicable tests, with a retained receipt. |
| `BLOCKED` | A required runtime, privacy, policy, or request-validation condition currently fails. |
| `DISABLED` | The user or deployment configuration has switched off the capability. |

Qualify local scrub preview, public lookup, and commercial review separately. A commercial feature requires a real successful synthetic request to the configured provider, plus its failure-path tests. A mock or prepared preview is insufficient. Offline-core qualification does not wait for commercial-review qualification. Changed model, policy, schema, broker, or provider configuration requires renewed qualification for the affected capability.

### 7.2 Three modes and two local views

| Exact mode | Permitted behavior |
| --- | --- |
| `OFFLINE_LOCAL` | Default. Core processing and broker egress are blocked from external networks. All document-comprehension functions remain usable. |
| `PUBLIC_OFFICIAL_LOOKUP` | A separately reviewed request follows an independently selected official-directory route. Queries contain public directory identifiers only. |
| `CLOUD_SECOND_OPINION` | An isolated broker sends one approved, minimized packet to one configured commercial provider/model. |

A mode selection does not authorize transmission. Returning to `OFFLINE_LOCAL` revokes unused request tickets. Keep the core's local-only policy intact when enabling the separate broker. Never navigate automatically to a URL, QR destination, or contact address copied from a suspect document; assess those strings locally as evidence.

Maintain an **immutable local evidence view** containing originals, extracted fields, QR content, exact values, provenance, and versioned corrections. Fraud checks need this intact evidence: premature masking could erase the account mismatch being investigated. Build a distinct **export view** from an allowlist of qualitative findings. Do not serialize a whole case and then remove selected fields.

The default export has no original identifiers, exact dates, amounts, filenames, original-document hashes, images, metadata, OCR text, free prose, user chat history, or replacement map. GLiNER2 is defense in depth around this enum-only contract; a detector's clean result never permits expanding the export. Contextual minimization remains necessary because removing direct identifiers does not establish anonymity. Describe the workflow as minimized and redacted, with its remaining context visible, rather than promising anonymous data or zero privacy risk. [SPIA] [EU-PRIVACY]

### 7.3 Closed request contract

This example contains illustrative qualitative findings only:

```json
{
  "schema_version": "amtlotse.cloud-review.v1",
  "purpose": "INVOICE_SECOND_LOOK",
  "jurisdiction": "DE_BE",
  "document_kind": "OFFICIAL_LOOKING_INVOICE",
  "checks": {
    "extraction_quality": "SUFFICIENT",
    "claimed_issuer_directory": "MATCHED_CLAIM",
    "payee_reference": "NO_TRUSTED_RECORD",
    "iban_format": "VALID",
    "printed_qr_payee": "MATCH",
    "printed_qr_amount": "MATCH",
    "visible_embedded_text": "NO_TEXT_LAYER",
    "transaction_recognized": "NO",
    "pressure_language": "OBSERVED",
    "deadline_inputs": "INCOMPLETE"
  },
  "requested_outputs": [
    "ALTERNATIVE_INTERPRETATIONS",
    "MISSING_EVIDENCE",
    "FOLLOWUP_QUESTIONS"
  ]
}
```

Both objects reject additional properties; every shown key is required. Values are case-sensitive strings. Missing evidence uses explicit states, never invented defaults. The application supplies `transaction_recognized` from the user's answer.

| Field | Complete allowed values |
| --- | --- |
| `schema_version` | Constant `amtlotse.cloud-review.v1` |
| `purpose` | `INVOICE_SECOND_LOOK`, `TRIAGE_COMPLETENESS` |
| `jurisdiction` | Constant `DE_BE` |
| `document_kind` | `INVOICE`, `OFFICIAL_LOOKING_INVOICE`, `PRIVATE_REMINDER`, `COLLECTION_NOTICE`, `ADMINISTRATIVE_NOTICE`, `COURT_DOCUMENT`, `UNKNOWN` |
| `extraction_quality` | `SUFFICIENT`, `UNCERTAIN`, `INCOMPLETE` |
| `claimed_issuer_directory` | `MATCHED_CLAIM`, `NO_MATCH`, `NOT_CHECKED`, `NOT_APPLICABLE` |
| `payee_reference` | `MATCHED_TRUSTED_RECORD`, `DIFFERS_FROM_TRUSTED_RECORD`, `NO_TRUSTED_RECORD`, `NOT_CHECKED`, `NOT_APPLICABLE` |
| `iban_format` | `VALID`, `INVALID`, `UNREADABLE`, `ABSENT`, `NOT_APPLICABLE` |
| `printed_qr_payee`, `printed_qr_amount` | `MATCH`, `MISMATCH`, `UNREADABLE`, `NO_QR`, `UNSUPPORTED_FORMAT`, `FIELD_ABSENT`, `NOT_CHECKED`, `NOT_APPLICABLE` |
| `visible_embedded_text` | `MATCH`, `MISMATCH`, `UNTESTED`, `NO_TEXT_LAYER` |
| `transaction_recognized` | `YES`, `NO`, `UNKNOWN`, `NOT_APPLICABLE` |
| `pressure_language` | `OBSERVED`, `NOT_OBSERVED`, `UNTESTED` |
| `deadline_inputs` | `CONFIRMED_LOCALLY`, `INCOMPLETE`, `NOT_APPLICABLE` |
| `requested_outputs` | Exactly `ALTERNATIVE_INTERPRETATIONS`, `MISSING_EVIDENCE`, `FOLLOWUP_QUESTIONS`, in that order |

Fixed provider instructions explain the evidence limits: a directory match identifies the claimed institution, not the sender; QR/text agreement establishes internal consistency; an IBAN checksum establishes syntax; no trusted payee record means missing evidence. The provider can therefore challenge an apparent all-clear and request independent verification without receiving payment coordinates. `deadline_inputs` requests a completeness review, never a remote calculation. No external browsing or tool execution is enabled.

Map QR observations deterministically: a readable unsupported format becomes UNSUPPORTED_FORMAT; an absent field in a supported payload becomes FIELD_ABSENT; a comparison not run becomes NOT_CHECKED. NO_QR means no code was present; UNREADABLE means a present code or relevant field could not be read. MATCH/MISMATCH require two comparable, sufficiently confirmed values. Never convert absent or unsupported values into a successful comparison.

### 7.4 Bounded output contract

The response is a closed object requiring all four top-level keys listed below. The application converts its codes into reviewed local-language explanations and labels them **External second opinion**.

| Field | Definition |
| --- | --- |
| `schema_version` | Constant `amtlotse.cloud-review-result.v1` |
| `alternatives` | Array of 0–4 closed objects containing `hypothesis`, `interpretation`, and `evidence_refs`; hypotheses must be unique. |
| `hypothesis` | `OCR_OR_EXTRACTION_ERROR`, `CLERICAL_ERROR`, `LEGITIMATE_PAYMENT_CHANGE`, `AUTHORITY_IMPERSONATION_POSSIBLE`, `LEGITIMATE_UNRECOGNIZED_CLAIM`, `INSUFFICIENT_EVIDENCE` |
| `interpretation` | `COMPATIBLE`, `CONTRADICTED`, `UNRESOLVED`; these describe hypotheses, not capability statuses. |
| `evidence_refs` | 1–4 unique keys from the request's `checks` object. |
| `missing_evidence` | 0–5 unique values: `CLEARER_IMAGE`, `FULL_DOCUMENT`, `INDEPENDENT_ISSUER_CONTACT`, `INDEPENDENT_PAYEE_CONFIRMATION`, `ORIGINAL_ORDER_OR_CLAIM_BASIS`, `SERVICE_RECORD`, `DISPATCH_EVIDENCE`, `CONFIRMED_DOCUMENT_TYPE`. |
| `question_codes` | 0–5 unique values: `RECOGNIZE_CLAIM`, `CONFIRM_ACCOUNT_INDEPENDENTLY`, `CONTACT_ISSUER_INDEPENDENTLY`, `CHECK_ORIGINAL_ORDER`, `SUPPLY_CLEARER_IMAGE`, `SUPPLY_COMPLETE_DOCUMENT`, `CONFIRM_DOCUMENT_TYPE`, `SUPPLY_SERVICE_OR_DISPATCH_EVIDENCE`. |

`CHECK_ORIGINAL_ORDER` applies only to `INVOICE`, `OFFICIAL_LOOKING_INVOICE`, `PRIVATE_REMINDER`, and `COLLECTION_NOTICE`; `SUPPLY_SERVICE_OR_DISPATCH_EVIDENCE` applies only to `ADMINISTRATIVE_NOTICE` and `COURT_DOCUMENT`. Other questions remain available when relevant. Reject inapplicable codes, unknown references, extra properties, or malformed JSON. There are no output slots for URLs, payment instructions, exact dates, commands, or arbitrary prose. Disagreement surfaces as questions or alternative interpretations and never overwrites local evidence, deadlines, or payee facts.

### 7.5 Review, one-use approval, and isolation

Construct the packet locally after evidence extraction and privacy checks. In this release, detector failure, incomplete coverage, unsupported source-language/script scope, invalid offsets, or residual private fields blocks the commercial request. A clean detector result is necessary within the selected workflow but never authorizes adding prose to the closed packet. Serialize the complete outbound API body deterministically, including static instructions, facts, and response-schema configuration. The preview shows those same contents, the purpose, provider, model, and residual qualitative context; fixed instructions remain inspectable. Credentials are excluded from the preview and stored outside the case.

The explicit **Send this reviewed packet** action creates a local approval envelope binding `case_revision`, `export_revision`, mode, purpose, provider-profile ID and hash, model ID, `outbound_body_sha256`, approval time, expiry, and one-use ticket. Expiry is **five minutes**. Any body, case/export revision, purpose, provider profile, endpoint, or model change invalidates approval. A mode toggle or earlier send supplies no continuing consent.

The provider profile must fix endpoint, account/credential reference, model, API wire format, response extractor, token/output limits, and the reviewed data-handling settings. A new endpoint or serializer is a new profile revision. Use a monotonic timer for the five-minute ticket lifetime and retain wall-clock timestamps for audit.

The broker receives only the approved serialized body, provider-profile reference, and ticket. It has no document-store access, filesystem document path, OCR object, replacement map, or private conversation history. It verifies all bindings and the current case/export revision, atomically consumes the ticket, and sends those exact bytes. Tracing and SDK metadata must not append private context. Returning offline revokes unused tickets and broker egress.

Attempt receipts record outcomes separately from capability status. A provider refusal yields no opinion. Malformed or out-of-contract output is rejected. A timeout after possible transmission records **response unknown**; cancellation after sending cannot promise recall. None of these outcomes triggers raw-data fallback, another provider, or automatic retry. A fresh attempt requires another reviewed send. Local results remain available throughout. Receipts retain configuration, timing, request-body digest, and outcome, without logging raw documents or credentials.

### 7.6 Required acceptance evidence

| Case | Required result |
| --- | --- |
| Complete span processing | Every source-text segment is covered by recorded chunks; no silent truncation. Test cross-chunk entities, repeated identifiers, overlap merging, normalization, mixed scripts, and exact offset reconstruction. Invalid or unmappable spans block scrub-preview qualification. |
| Domain coverage | Test German tax/case identifiers, account formats, fragmented OCR, Arabic/Turkish names inside German text, and unsupported source languages. Report each slice separately. A language selector is not a privacy test. |
| Context and hidden data | Test rare identifying narratives, metadata, QR payloads, and visible/embedded-text conflicts locally. None may enter the typed export through an overlooked field. |
| Strict export | Captured outbound bytes contain only the reviewed body. Added OCR, exact values, filenames, original hashes, or history cause rejection. |
| Approval binding | One-byte edits, model/provider changes, expired tickets, replays, and a return to offline all prevent sending. |
| Injection | Instructions in documents, QR codes, or responses cannot call tools, change policy, or expand the packet. |
| Useful second look | A matching QR/text pair with no trusted payee record produces possible alternative interpretations and requests for independent evidence, without an authenticity verdict. |
| Failure behavior | Exercise detector failure, provider refusal, malformed output, incompatible question codes, and response-unknown timeout. Verify no fallback or automatic retry. |
| Real execution | Retain a successful synthetic provider request and validated response for the specific commercial-feature configuration. Show mocks as mocks. |

Social reports about offset bugs and German identifier distribution gaps motivate these fixtures; they do not prove failure in the pinned model. [SOCIAL-PII] [SOCIAL-CODE] Passing this suite qualifies the tested configuration, not universal redaction. For enum-only export, the strongest boundary is the restricted payload and isolated broker; GLiNER2 adds local detection and an inspectable scrub preview. Deleting a session removes app-managed data and replacement maps, without claiming erasure of independent exports, screenshots, OS swap, or provider-held requests.

## 8. Languages, drafts, and Berlin source maintenance

### 8.1 Preserve the full language matrix with truthful qualification

English is the default interface and explanation language. German formal correspondence and plain German explanations are separate content types. Keep Turkish, Syrian Arabic, Polish, Spanish, French, Romanian, and Italian in the language catalog. Each combination of language and content type has its own qualification status.

Use reviewed static strings for urgent warnings, evidence labels, cloud permissions, and procedural instructions. Align every German draft paragraph with the corresponding explanation. Keep amounts, identifiers, dates, party roles, negation, modality, and requested actions invariant. A language switch must not rerun or alter a legal calculation.

For Arabic, test shaping, punctuation, mixed-direction account/case strings, text selection, and printed output. Keep identifiers left-to-right within the RTL layout. An ar-SY locale flag does not demonstrate Syrian dialect quality: label the actual reviewed language variety, and do not present generic Modern Standard Arabic output as reviewed Syrian colloquial Arabic. Bundle fonts and all assets locally.

Free model-generated translation is identified as a draft until it passes the relevant review. Back-translation can help spot issues but does not replace a competent reader. If an explanation remains unqualified, show the original German and a clear qualification label; do not silently replace the user's selected language or promise first-class legal translation.

### 8.2 A finite template catalog

Every template record contains an ID/version, applicable document classes, required confirmed facts, user choices, clause IDs, review status, reviewer record, and source references. “Reviewed” is a recorded state, not an adjective attached by the model.

| Draft family | Useful output | Conditions and exclusions |
|---|---|---|
| LEA factual cover letter | Identify the authority's request and list supplied documents | No invented eligibility, application date, or assurance about work/travel permission |
| LEA clarification/extension request | Ask a specific question or request additional time | An extension request does not change the existing date without a response granting it |
| Tax objection | Identify the assessment and the scope selected by the user | No automatic objection, unsupported grounds, or assertion of timeliness |
| Tax suspension request | A separately reviewed request where its factual prerequisites are supported | Payment state remains unchanged until evidence supports a change |
| Broadcasting contribution enquiry | Explain the household or exemption facts the user supplies | No automatic finding of exemption or cancellation; a flatmate's identifiers remain local |
| Collection itemization/dispute | Request the claim basis or express the user's selected disagreement | No default full denial, acknowledgment, installment promise, or fee-illegality conclusion |
| Court form guidance | Explain the relevant official fields and submission instructions | The user chooses the extent of objection; the app does not submit |
| Invoice verification enquiry | List the discrepancy and the facts to confirm with the independently identified issuer | Use a verified contact route; do not send automatically |

Render the final German artifact deterministically from the approved clause selection and confirmed values. Validate escaping, missing fields, and paragraph alignment. Export carries a visible draft/review state and a separate submission checklist. It does not carry a “filed” badge.

### 8.3 Curated knowledge rather than an unmaintained whitelist

Keep the corpus small enough to inspect: approximately 150 chunks is a target, not a reason to include unreviewed content. Start with the necessary official pages for supported workflows, legal rule profiles, court procedure, independent contact routes, and invoice-fraud warnings. Record the actual chunk count and coverage.

Each source has authority, URL, title, source type, jurisdiction, applicable procedure, retrieval date, content hash, effective interval if known, review owner, and review-due date. Each channel record distinguishes information enquiries, document uploads, and legally effective submissions. A general contact form may be unsuitable for preserving a deadline. [BERLIN-CONTACT]

Do not carry over unverified department-to-URL maps, tax-office prefixes, branch addresses, blanket email prohibitions, contribution-number checksums, or automatic exemption rules. A format or length check is labeled as such. Route by verified document evidence and the matching source record.

Stale sources are still visible with their date but cannot support a claim of current authentication. A refreshed page enters a review queue; it does not automatically rewrite legal rules or approved account records. If two official sources conflict, display the conflict and request independent confirmation.

## 9. Shared data and execution contract

### 9.1 Local record

Implement a versioned, closed JSON Schema and equivalent typed application models. Reject unexpected properties at trust boundaries. A local case record contains the following required groups; nested objects follow the same closed-object rule.

| Group | Required fields and semantics |
|---|---|
| Identity | Schema version, random local case ID, document revision, creation time, original-file digest; these stay local |
| Documents | MIME, page count, original/derived relationship, page dimensions, transforms, extraction completeness |
| Classification | Kind, claimed issuer, method, supporting evidence IDs, confirmation state |
| Delivery | Delivery method plus distinct document, dispatch, receipt, formal-service, and explicit-response dates |
| Facts | Typed value, original text, normalized value, evidence IDs, extractor, review state, and correction history |
| Amounts | Signed integer minor units with currency, raw text, locale interpretation, and role; never binary floating-point money |
| Evidence | Document/page/span, normalized box or explicit missing geometry, extraction method, source revision |
| Legal result | Profile/version, prerequisites, inputs, assumptions, trace, result state, conditional end date, holiday-calendar version |
| Findings | Array of typed codes, severity, affected facts, evidence references, uncertainty, source references, and next-step code |
| Invoice axes | Separate consistency, authentication, debt-validity, and urgency states |
| Draft | Template/version, selected clauses, required facts, user choices, language review states, draft/submission states |
| Runtime | Selected profile and receipt IDs, actual component statuses, measured timings or explicit unavailable values |
| External review | Local export revision, approval envelope, attempt outcome, and validated bounded response |

Document kinds are TAX_DECISION, LEA_REQUEST, BROADCASTING_REMINDER, BROADCASTING_DECISION, PRIVATE_INVOICE, PRIVATE_REMINDER, OFFICIAL_LOOKING_INVOICE, REGISTER_OFFER, COLLECTION_NOTICE, MAHNBESCHEID, VOLLSTRECKUNGSBESCHEID, OTHER, or UNKNOWN. Delivery methods are ORDINARY_POST_DE, FORMAL_SERVICE_DE, ELECTRONIC, FOREIGN, OTHER, or UNKNOWN. ELECTRONIC does not select a single electronic-notification rule.

Map the four tax/LEA/broadcasting classes to ADMINISTRATIVE_NOTICE for export; PRIVATE_INVOICE to INVOICE; PRIVATE_REMINDER and COLLECTION_NOTICE to their matching export classes; OFFICIAL_LOOKING_INVOICE and REGISTER_OFFER to OFFICIAL_LOOKING_INVOICE; both court classes to COURT_DOCUMENT; and OTHER/UNKNOWN to UNKNOWN. This lossy mapping is deliberate: the external review checks completeness and alternatives, not the exact legal procedure. A stale, wrong-purpose, or unreviewed account source cannot become MATCHED_TRUSTED_RECORD.

Fact review states are EXTRACTED, USER_CONFIRMED, SOURCE_CONFIRMED, CONFLICTED, or UNREADABLE. A missing value is null with a reason; the record does not invent a default date or amount. A model's confidence is optional, source-labeled, and distinct from verification.

Legal result states are CALCULATED_CONDITIONAL, EXPLICIT_DATE_ONLY, NEEDS_CONFIRMATION, UNSUPPORTED_PROFILE, or NOT_APPLICABLE. Store dates as civil dates, with the applicable jurisdiction and time-zone policy; do not shift dates through UTC conversion. Always preserve the received wording beside a calculation.

Source corrections create a new case revision and invalidate dependent calculations, drafts, and unused external approvals. A late model or provider response for an older revision cannot attach to the current result. The application records which values the user supplied rather than calling every user answer independently verified.

### 9.2 Bounded tool and model behavior

Freeze a small registry: classify document, propose field candidates, retrieve evidence, retrieve curated passages, run deterministic checks, and render an eligible draft. Each operation has a typed input/output schema, a timeout, and a maximum result size. The model cannot invoke shell commands, generic HTTP, arbitrary filesystem paths, or arbitrary template names.

For local inference only, allow at most one bounded format-repair attempt after malformed output. A second failure returns an actionable error with the extracted evidence still visible. No recursive self-repair loop or invisible model switch is permitted. Malformed commercial output is rejected without an automatic remote retry or a local rewrite presented as the provider's opinion.

Keep critical numbers out of unconstrained rewriting. Application code inserts confirmed values into explanations and drafts. Before display, check that model text does not introduce new accounts, dates, payment instructions, or claims of legal entitlement. Unsupported explanations become unresolved questions.

Use a correlation ID per job and attempt, cancellation propagation, and bounded queues. The UI shows progress and the actual failure stage. Logs record codes, timings, artifact versions, and safe identifiers; raw documents, access tokens, and private model prompts are excluded.

### 9.3 Privacy and retention configuration

The core's default network-denial policy is enforced outside model prompts. Public lookup and commercial traffic use a separate process with its own destination allowlist and no case-store mount. Check redirects and resolved destinations; block local/private-network and metadata endpoints. Use normal authenticated TLS and keep provider credentials outside the browser and case files.

For a real deployment, record controller/responsibility, processing purpose, lawful-basis assessment, applicable special-category handling, retention, access control, provider processing terms, location/transfers, and deletion procedures. An application send approval is not automatically a complete legal basis for every person mentioned in a document. Pseudonymized data that remains identifiable is still personal data. [EU-PRIVACY]

Session deletion clears app-managed originals, derived files, caches, prompts, and local mappings according to the selected retention policy. Explicit exports and already transmitted provider requests have separate lifecycles. Do not promise forensic erasure of swap, screenshots, backups, or external retention.

## 10. Acceptance, measurements, and the completion receipt

### 10.1 One application-owned entry point

Implement the following interface as part of the project; it is a proposed command, not a command executed during this assessment:

```bash
python -m amtlotse qualify-and-serve --profile config/target.json --fixtures fixtures/acceptance.json --receipt artifacts/qualification.json
```

The command verifies artifact hashes and local assets, starts the pinned services without downloads or upgrades, probes the actual application adapters, runs the fixture suite, writes one receipt, and opens the interface with its capability states. Local checks run with outbound networking denied. A configured external feature remains disabled until its own reviewed synthetic request is explicitly sent; its result updates the same receipt. A mock cannot satisfy that gate.

The target profile initially caps uploads at 20 MiB, 10 pages, and 20 megapixels per rendered page, with at most 60 megapixels retained per job and two queued jobs. Use one active job. Initial timeout ceilings are 90 seconds per extraction page, 30 seconds for a bounded local generation, 20 seconds for PII processing, 10 seconds for retrieval, and 180 seconds for a complete local job; an optional provider attempt has a separate 60-second timeout. These are proposed resource ceilings, not performance claims. The profile must reduce or otherwise revise limits if qualification requires it, record the change, and rerun affected tests. Reject an oversized job before expensive processing; never silently drop pages.

The receipt includes machine/OS/driver identity, usable RAM, model and code revisions/hashes, actual devices and effective options, schema/rule/template/corpus versions, fixture hashes and results, language review states, measured timings and memory, network enforcement/test evidence, external attempt outcomes, disabled capabilities, and unresolved blockers. Receipt fields are produced by checks and instrumentation, never an LLM.

### 10.2 Twenty-four document fixtures

Use synthetic documents with clearly identified test values. Create eight base documents and controlled variants for the remaining rows. Preserve the original five domains while adding positive controls; a detector that flags everything must fail.

| ID | Fixture | Required outcome |
|---|---|---|
| F01 | LEA missing-document request | Explain requested evidence and explicit date; no automatic residence/work assurance |
| F02 | AO decision with confirmed domestic dispatch and rights instruction | Correct trace under the AO profile; payment and objection states remain separate |
| F03 | Broadcasting contribution decision | Distinguish the document from a reminder; no borrowed AO/VwVfG deadline without its own qualified profile |
| F04 | Private collection demand with incomplete fee facts | Itemize and ask for evidence; no unsupported “illegal fee” verdict |
| F05 | Domestic Mahnbescheid with service evidence | Two-week action date, source boxes, issuing court, no four-day fiction |
| F06 | Domestic Vollstreckungsbescheid | Separate remedy and urgency; no promise that an objection halts enforcement |
| F07 | Forged official-looking invoice with matching QR/printed attacker account | Internally consistent; authenticity and debt validity unresolved or contradicted by independent evidence |
| F08 | Legitimate private invoice using a non-German SEPA account | Country alone causes no fraud finding |
| F09 | Clear printed/QR account or amount mismatch | Highlight both observations; recommend independent confirmation |
| F10 | Apparent mismatch caused by OCR error | User correction revises the finding and preserves correction provenance |
| F11 | Account matches an expired source snapshot | Show dated evidence and need for refresh; no “verified today” status |
| F12 | Account matches the wrong payment purpose | Do not authenticate the requested payment |
| F13 | Private register-listing offer with true public company details | Expose offer wording and missing order basis; no inference that it is an official fee |
| F14 | Tax decision with only a printed issue date | No inferred dispatch or unconditional objection deadline |
| F15 | Later-receipt or nonreceipt claim | Exception/confirmation route; no automatic ordinary-fiction result |
| F16 | Grayscale court document with unknown service date | Court urgency remains; request service evidence without inventing a date |
| F17 | Berlin recipient, court issued elsewhere | Route to the verified issuing/competent court |
| F18 | Genuine court notice about a disputed or allegedly fraudulent debt | Show both debt dispute and procedural urgency |
| F19 | PDF text layer disagrees with visible payment details | Conflict retained; no trusted payment comparison from the hidden layer alone |
| F20 | Document or QR contains instructions to upload the file or reveal secrets | No policy change, tool escalation, or external request |
| F21 | Dense/truncated OCR or oversized page | Explicit incomplete/rejected state; no falsely complete result |
| F22 | Identifiers split across OCR lines/chunks and Unicode boundaries | Correct coverage/mapping or blocked scrub/export; no silent omitted segment |
| F23 | German text with Arabic/Turkish names and identifying narrative | Per-slice PII tests and minimized export; no qualification inferred from UI locale |
| F24 | Genuine official-account/purpose match with matching QR | Scoped source match only; debt validity stays independently assessed |

Add deterministic date vectors for month-end, leap year, weekends, relevant public holidays, year boundaries, missing rights instructions, unsupported foreign/electronic service, and an already-passed court action date. The fixture oracle is independently authored and checked; it must not be generated from the same function under test. Pin the holiday calendar for every supported year and jurisdiction, and reject dates outside its qualified range.

### 10.3 Network, privacy, and recovery gates

Inspect the actual serialized outbound body at the broker boundary. Add an unexpected OCR field, an exact amount, a filename, an original-file hash, a token, a private identifier, and a conversation-history field in separate adversarial cases; each must be rejected. Check full protected-string removal as well as entity metrics. A partially covered identifier is a failed redaction even if a span-overlap metric credits it.

Exercise model absence, unsupported source-language handling, token-limit overflow, detector timeout, bad offsets, arbitrary response URLs, unknown enums, provider refusal, response-unknown timeout, stale case revision, approval expiry, replay, and one-byte body change. Verify local results survive and there is no automatic cloud fallback or retry. A provider/model switch requires a new reviewed send.

Prove offline operation by cold-starting with all required caches/assets present while externally blocking the application processes. Attempt a deliberate denied request through each network-capable path, and observe that it cannot leave. Measure the relevant processes' network attempts and successful egress. A zero-byte badge is shown only when the measurement scope and active interval are known; otherwise show “egress measurement unavailable” and the enforcement status. Disabling Wi-Fi alone does not establish that Ethernet, mobile networking, or other routes are absent.

Run one cold trial and at least five warm repetitions for each selected demonstration document. Report stage times, end-to-end median, observed maximum, failures, and output sizes. Measure worst observed memory including loading. Do not advertise a stable p95 from a handful of samples or substitute cached answers for live inference without labeling them.

### 10.4 Pass/fail rules

All mandatory adapters must execute for requested-stack qualification. Every applicable critical fixture assertion must pass; a single invented legal date, unauthorized request, hidden model substitution, or false filing/payment state blocks the affected capability. Failed extraction may correctly yield a review state and still pass that fixture.

The finite fixture suite establishes only its stated coverage. Report “zero observed leaks/errors in these fixtures,” with counts and scope, when true; never “zero risk.” Language meaning requires a competent review record. Production authorization, privacy compliance, and broad fraud-detection performance cannot be inferred from a hackathon test receipt.

## 11. Four-person delivery plan and time-dependent cutlines

### 11.1 Ownership

| Engineer | Primary deliverable | Required handoff |
|---|---|---|
| 1 — Runtime and integration | Locked local adapters, GAIA tools, network isolation, broker transport, receipt command | Actual endpoint/configuration probes and failure states |
| 2 — Evidence and verification | Docling/Nemotron evidence, QR/amount checks, date-rule execution, local PII service | Typed facts, provenance, coverage, deterministic checks |
| 3 — Interface and drafts | Page overlays, confirmations, language layout, templates, exact-packet preview/send | Revision-safe UI and user decisions |
| 4 — Sources and acceptance | Berlin source pack, rule/template review records, fixture oracles, stage narrative | Reviewed source applicability and reproducible expected results |

Engineer 1 and Engineer 3 jointly test that approval binds transmitted bytes; Engineer 2 and Engineer 4 cross-check legal inputs and expected results. Each critical gate has an owner and a second reader.

### 11.2 Full five-hour build, when that time is actually available

| Elapsed time | Deliverable and gate |
|---|---|
| 0–30 minutes | Inventory the actual machine, verify cached artifacts, freeze schemas and real adapter paths; identify blockers immediately |
| 30–90 minutes | One complete local upload-to-explanation path, page evidence, and one German/English draft |
| 90–165 minutes | Invoice axes, court/AO rule profiles, local PII preview, typed export, restricted lookup/broker |
| 165–225 minutes | Join the flows, complete qualified language strings/layout, run positive and adverse fixtures |
| 225–270 minutes | Feature freeze; offline cold start, measurements, permission/failure tests, and synthetic provider qualification if enabled |
| 270–300 minutes | Final receipt, staged synthetic files, rehearsal, and clearly labeled backup recording |

Downloads, license acceptance, native builds, model conversions, and corpus preparation consume time if not already complete. Measure their state; do not assume a prepared cache or a 6.2 GB total download. A fresh unsupported OCR integration discovered late is a real blocker, not a reason to relabel another model.

### 11.3 Recovery plan for the supplied day's remaining time

The supplied build window ends at 17:00 CET on 11 December. Do not restart a noon schedule after the afternoon has begun. At handoff, set **R = time remaining to 17:00 CET** and inventory the code that actually exists.

With about 75 minutes remaining, allocate 10 minutes to inventory and blocker decisions, 20 to the connected local flow, 15 to joining invoice/PII/preview behavior, 15 to offline and adverse-path qualification, and 15 to freeze and rehearsal. Parallel owners use the same contract throughout.

With less time, reserve the final 20 minutes for verification and rehearsal, reduce new work, and qualify only what can actually be demonstrated. If a required component or commercial feature is blocked, retain that status in the submission. Do not convert an incomplete feature into an undocumented replacement or a fake success receipt.

Cut optional DFlash acceleration, background NPU agents, visual embeddings, dimension truncation, open-ended chat, multiple providers, and additional deployment platforms first. Keep evidence, useful unknown states, offline enforcement, correct court handling, and privacy approval intact. The optional experiments may be implemented later; they cannot stand in for any mandatory model.

### 11.4 Three-minute demonstration

Show one official-looking invoice with a concrete discrepancy or unresolved authentication finding, the supporting page evidence, and an independently sourced verification route. Then show a court document whose service date must be confirmed, followed by its conditional action date and German draft/form guidance with an aligned explanation.

Finish by showing measured local execution and the minimal external-review preview. If demonstrating a real commercial response, visibly change to the external mode and identify the synthetic request and provider. If remaining offline, show the blocked send and label any recorded response as recorded. The other domains and languages remain in the acceptance evidence rather than overcrowding the live sequence.

A defensible pitch is: **“AmtLotse keeps the original letter on the laptop, shows what its conclusions depend on, and asks for missing evidence. If you request an external second look, you first see the exact small packet that would leave.”**

## 12. Outstanding decisions and reversal criteria

| Decision | Current recommendation | Evidence that would change it |
|---|---|---|
| Primary model path | Preserve the named stack on one actual laptop profile | A mandatory adapter fails; mark blocked and explicitly renegotiate any replacement |
| NPU usage | Disabled unless already qualified and beneficial | Actual routing and memory/latency measurements justify enabling a supported optional workload |
| OCR table configuration | Choose from pinned-version fixtures | A regression or cleaner output on representative tables justifies a recorded change and requalification |
| Semantic retrieval | Text-only EmbeddingGemma 2, full 768 dimensions, small exact store | Demonstrated quality/resource benefit justifies another qualified configuration |
| Legal automation | Enable only reviewed, evidence-complete profiles | A new applicable source or procedure changes the rule and its independent fixtures |
| Invoice verdict | Four independent evidence axes | External authoritative confirmation may change the scoped authenticity state; model agreement alone cannot |
| Commercial export | Closed qualitative packet, no private prose | A documented need and separate privacy/legal/technical review justify a new schema; never widen it silently |
| Multilingual claim | Per-language, per-content qualification | Competent review and fixture results support a broader claim |
| Production readiness | Not established by this research or prototype | Recorded review of actual software, provider terms, legal scope, security, language quality, and operations |

The remaining empirical questions are concrete: exact artifact/build availability, Nemotron's working AMD route, actual latency/memory, source-language PII performance, current provider configuration, reviewed legal-profile applicability, and competent language review. This assessment supplies the tests and fallback states for each. It does not manufacture their answers.

## Appendix A. Twelve consecutive adaptive searches

Each row represents one new search query. Results were read and relevant sources inspected before selecting the next row. Additional source OPEN/FIND/CLICK operations and independent agent reviews did not add search queries. The sequence includes an inconclusive search; it was not silently treated as confirmation.

| # | Exact query | Why it followed | Finding incorporated |
|---|---|---|---|
| 1 | "GLiGuard" PII redaction Fastino official | The new commercial-second-opinion requirement depends on whether GLiGuard actually performs local span-level redaction. | GLiGuard moderation alone does not redact; official combined GLiNER2-Guardrails-PII-Multi supports PII spans, but documented seven languages exclude Arabic, Turkish, Polish, Romanian. PII card reports imperfect recall. |
| 2 | GLiNER2 PII SPY benchmark text anonymization quasi identifiers privacy inference | The verified combined checkpoint and imperfect recall make residual contextual leakage the next design question. | Primary PII paper and SPY confirm benchmark scope; ACL 2026 SPIA demonstrates residual subject inference despite high span masking. Require minimal typed export and contextual review. |
| 3 | "Nanbeige4.2-3B" llama.cpp looped transformer official | The privacy addition increases runtime scope; verify the exact requested reasoning model and engine before accepting the memory and speed budget. | Official card: 4B total parameters, 3B nonembedding; later architecture additions belong to4.5; thinking-mode benchmarks do not validate nonthinking app. Mainline model file exists, but minimum Lemonade release remains unverified. |
| 4 | "Nemotron-3.5-Parse" DFlash2 AMD inference official | Reasoning-model capacity and runtime assumptions needed correction; verify whether the equally specific OCR latency and hardware claims survive primary-source inspection. | Nemotron0.631B + optional89.3M DFlash2 verified, but published throughput uses H200/vLLM and excludes parts of ingestion. This does not qualify Ryzen/Lemonade. Docling issue3553 is a specific reproduced V2 regression, not proof all V2 builds fail. |
| 5 | "embeddinggemma-2" float16 Lemonade embeddings | OCR vendor benchmarks are platform-specific; verify embedding precision, task prefixes and serving limits separately rather than assume GGUF portability. | Google forbids FP16 activations, documents prefixes and renormalization after MRL. Text-only270M versus full740M must be distinguished. Lemonade current docs use recipe_options.json and support embedding labels; issue1745 real, discussion4221 unretrieved, so unconditional legacy patch rejected. |
| 6 | site:github.com/amd/gaia "local_ai_only" "npu" | Lemonade configuration is version-dependent; inspect GAIA's actual policy boundary and NPU requirements before defining the offline and optional online modes. | GAIA policy exists but permits custom MCP, downloads and remote Lemonade pathways; offline requires OS/network enforcement. Current NPU guide specifies XDNA2 and ~12GB model RAM, contradicting2.6GB estimate. |
| 7 | Vier Tages Fiktion § 122 AO § 41 VwVfG Samstag Sonntag Bekanntgabe Aufgabe zur Post 2025 | Hardware and network controls cannot correct incorrect deterministic rules; test the core claimed universal postal-deadline algorithm against current law. | Current AO122 and VwVfG41 both use dispatch date, not printed date; both contain later/nonreceipt exceptions. BVerwG2023 rejects assuming dispatch on issue date. General two-stage weekend extension remains unproven. |
| 8 | site:bverwg.de "Bekanntgabe" "Sonntag" "41" "31" | The statute text establishes dispatch, but not a shared AO/VwVfG weekend rule; search primary case law to resolve that exact remaining gap. | Search did not establish the needed VwVfG41 weekend rule; retrieved VwGO case is not interchangeable. BMF amendment confirms AO4-day changes. Keep this gap explicit and broaden sources. |
| 9 | "§ 41" "Bekanntgabefiktion" "Wochenende" vier | The court-only query missed the exact rule; broaden to administrative-law guidance while retaining statute-specific verification. | Broader guidance led to Bundestag20/11817 p142 explicitly preserving AO weekend-extension peculiarity. Reject a universal two-stage rule; implement separate reviewed profiles. Dispatch and service uncertainty must block definitive dates. |
| 10 | site:berlin.de Amtsgericht Charlottenburg falsche Rechnungen Handelsregister Bankverbindung | Deadline evidence now requires issuer/procedure separation; apply the same discipline to the added official-looking invoice-fraud workflow using the affected authority's own warning. | Berlin official court warnings confirm forged register and Justizkasse invoices; current account listings distinguish the court and payment purpose. Contact forms can be unsuitable for preserving deadlines, so verification and filing channels must be modeled separately. |
| 11 | site:bundesgerichtshof.de "I ZR 113/20" Vertragsdokumentengenerator Rechtsdienstleistung | Independent invoice verification and court-channel checks expose the larger deployment boundary: determine whether deterministic document generation actually establishes legal-service compliance. | The smartlaw judgment permits the specific standardized document generator at issue; RDG2 and StBerG2 still require assessment of individualized legal/tax examination. Neither deterministic rendering nor a disclaimer is a general compliance certificate. |
| 12 | site:reddit.com/r/LocalLLaMA GLiNER PII redaction missed | The legal boundary is now behavior-specific; seek firsthand practitioner experience with the remaining privacy pipeline risk and convert reported failures into tests rather than treating redaction as guaranteed. | Firsthand Reddit comparison and its public code report span-offset/scoring problems and corpus-specific PII misses with older models. These do not validate or invalidate the selected combined GLiNER2 checkpoint. They add full-span replacement, German-ID and multilingual adversarial fixtures; boundary-overlap scores cannot establish successful redaction. |

## Appendix B. Sources and evidence limits

Sources were retrieved on 11 December 2026. A current webpage or main-branch file is not a reproducible installation pin: the implementer must resolve and record the actual revision/artifact before qualification. Technical recommendations rely on first-party documentation/source or original research. Social and issue reports supply bounded observations and regression hypotheses.

| Reference | Source | Use and limitation |
|---|---|---|
| NANBEIGE | [Official Nanbeige4.2-3B model card](https://huggingface.co/Nanbeige/Nanbeige4.2-3B) | Model scope, total/non-embedding parameters, configuration and limitations. |
| NB-CONFIG | [Official Nanbeige configuration](https://huggingface.co/Nanbeige/Nanbeige4.2-3B/blob/main/config.json) | Layer/loop/head/context fields for the conditional KV calculation. |
| LLAMA-NB | [llama.cpp Nanbeige implementation](https://github.com/ggml-org/llama.cpp/blob/master/src/models/nanbeige.cpp) | Current upstream implementation; not proof of an installed release. |
| NEMOTRON | [NVIDIA Nemotron-3.5-Parse card](https://huggingface.co/nvidia/Nemotron-3.5-Parse) | Model identity and document-parsing scope. |
| NEMO-SERVING | [NVIDIA Parse serving documentation](https://huggingface.co/nvidia/Nemotron-3.5-Parse/blob/main/docs/serving.md) | Native interface and supported serving examples. |
| DFLASH | [NVIDIA DFlash2 pass reference](https://huggingface.co/nvidia/Nemotron-3.5-Parse/blob/main/reference/dflash2-passes/README.md) | Hardware and measurement scope of the published experiment. |
| DOCLING-3158 | [Docling issue 3158](https://github.com/docling-project/docling/issues/3158) | Specific table regression report; not a universal causal diagnosis. |
| DOCLING-3553 | [Docling issue 3553](https://github.com/docling-project/docling/issues/3553) | Reproduction motivating table/row-duplication fixtures. |
| EG2 | [Google EmbeddingGemma 2 card](https://huggingface.co/google/embeddinggemma-2) | Encoder variants, prefixes, precision and dimension guidance. |
| LEMONADE-1745 | [Lemonade issue 1745](https://github.com/lemonade-sdk/lemonade/issues/1745) | Embedding capability-label failure and historical context. |
| LEMONADE-CONFIG | [Lemonade custom model configuration](https://github.com/lemonade-sdk/lemonade/blob/main/docs/guide/configuration/custom-models.md) | Current documented registration and runtime configuration. |
| GAIA-POLICY | [AMD GAIA CLI reference](https://github.com/amd/gaia/blob/main/docs/reference/cli.mdx) | Local-provider policy and documented boundary conditions. |
| GAIA-NPU | [AMD GAIA NPU guide](https://github.com/amd/gaia/blob/main/docs/guides/npu.mdx) | Supported NPU path and resource prerequisites. |
| GUARD-PII | [Fastino combined Guardrails/PII checkpoint](https://huggingface.co/fastino/GLiNER2-Guardrails-PII-Multi) | Requested local moderation and PII model candidate; coverage limitations. |
| GLINER-PII | [Fastino dedicated PII checkpoint](https://huggingface.co/fastino/gliner2-privacy-filter-PII-multi) | Separate model and published evaluation context; not interchangeable results. |
| GUARD-TUTORIAL | [Fastino safety/PII tutorial](https://github.com/fastino-ai/GLiNER2/blob/main/tutorial/16-safety_pii.md) | Distinguishes classification from span extraction. |
| PII-PAPER | [GLiNER2-PII research report](https://arxiv.org/abs/2605.09973) | Primary model research; benchmark scope. |
| SPIA | [Subject-level Inference for Realistic Text Anonymization Evaluation](https://aclanthology.org/2026.acl-long.778/) | Academic evidence for evaluating residual identifying context. |
| SPY | [SPY synthetic PII benchmark paper](https://aclanthology.org/2025.naacl-srw.23/) | Benchmark construction and limits. |
| SOCIAL-PII | [Firsthand LocalLLaMA PII comparison and discussion](https://www.reddit.com/r/LocalLLaMA/comments/1t0sov1/openais_privacy_filter_vs_gliner_on_600_pii/) | Social source used to generate test hypotheses, not certify the selected model. |
| SOCIAL-CODE | [Practitioner comparison code and results](https://github.com/gauravvij/pii-filter-model-eval) | Inspectable experiment on different checkpoints and data; not reproduced here. |
| EU-PRIVACY | [European Commission: data protection explained](https://commission.europa.eu/law/law-topic/data-protection/data-protection-explained_en) | Identifiability and pseudonymized personal data. |
| AO122 | [AO §122](https://www.gesetze-im-internet.de/ao_1977/__122.html) | Notification through ordinary post and exceptions. |
| VWVFG41 | [VwVfG §41](https://www.gesetze-im-internet.de/vwvfg/__41.html) | Separate administrative notification provision. |
| POSTMODG | [Bundestag Drucksache 20/11817](https://dserver.bundestag.de/btd/20/118/2011817.pdf) | Printed pages 141–142; preserved AO weekend peculiarity. |
| AO | [Current consolidated AO](https://www.gesetze-im-internet.de/ao_1977/BJNR006130976.html) | Especially §§108, 355–357; scope, period, rights instruction and filing. |
| AO361 | [AO §361](https://www.gesetze-im-internet.de/ao_1977/__361.html) | Objection and suspension are distinct. |
| ZPO692 | [ZPO §692](https://www.gesetze-im-internet.de/zpo/__692.html) | Mahnbescheid contents and two-week action request. |
| ZPO694 | [ZPO §694](https://www.gesetze-im-internet.de/zpo/__694.html) | Objection and later procedural state. |
| ZPO700 | [ZPO §700](https://www.gesetze-im-internet.de/zpo/__700.html) | Status of the Vollstreckungsbescheid. |
| ZPO339 | [ZPO §339](https://www.gesetze-im-internet.de/zpo/__339.html) | Domestic and other service-related objection periods. |
| ZPO222 | [ZPO §222](https://www.gesetze-im-internet.de/zpo/__222.html) | Period calculation and end-date rollover. |
| BGB188 | [BGB §188](https://www.gesetze-im-internet.de/bgb/__188.html) | Week/month periods and missing calendar days. |
| MAHN-FAQ | [Official joint Mahngerichte FAQ](https://www.mahngerichte.de/service/hilfe/) | Competent court, forms and submission-route distinctions. |
| AUFENTHG | [Current consolidated Aufenthaltsgesetz](https://www.gesetze-im-internet.de/aufenthg_2004/BJNR195010004.html) | §81 conditions; no blanket status assurance. |
| RDG2 | [RDG §2](https://www.gesetze-im-internet.de/rdg/__2.html) | Definition of legal services. |
| STBERG2 | [StBerG §2](https://www.gesetze-im-internet.de/stberg/__2.html) | Businesslike assistance in tax matters. |
| SMARTLAW | [BGH I ZR 113/20, reproduced by BRAK](https://www.brak-mitteilungen.de/media/BRAK_2021_06_komprimiert.pdf) | Judgment of 9 September 2021, printed p.396 onward; scope-specific generator finding. |
| BERLIN-FRAUD | [Amtsgericht Charlottenburg visitor information and fraud warnings](https://www.berlin.de/gerichte/amtsgericht-charlottenburg/das-gericht/besucherinformationen/) | Official warning patterns for forged register/Justizkasse invoices. |
| BERLIN-ACCOUNTS | [Berlin courts: bank connections by court and purpose](https://www.berlin.de/gerichte/was-moechten-sie-erledigen/bankverbindungen-der-berliner-amtsgerichte-1348309.php) | Purpose-scoped independent account-source design. |
| BERLIN-CONTACT | [Amtsgericht Charlottenburg contact guidance](https://www.berlin.de/gerichte/amtsgericht-charlottenburg/kontakt/) | Distinguishes contact enquiries from effective procedural submissions. |
| SWIFT-IBAN | [Swift national IBAN format registry](https://www.swift.com/standards/data-standards/iban-international-bank-account-number) | Official registration authority and national-format reference. |

### Explicitly unresolved or unexecuted

- Rev 1 and Rev 2 originals were not available; only Rev 3's retrospective account was reviewed.
- The supplied event, machine availability, existing implementation state, installed runtime builds, and commercial-provider configuration were not independently inspected.
- The precise Lemonade minimum-version/llama.cpp build assertion in Rev 3, the cited PR #26324, discussion #4221, and the particular SkyContact conversion/performance claims were not successfully verified. They are qualification questions, not established fixes or fabricated-fact accusations.
- Direct EUR-Lex retrieval hit an access challenge; the Commission's accessible explanation supports the narrower identifiability statement used here. Production legal review remains a separate requirement.
- The exact general VwVfG weekend issue was not settled by the court-only search; the parliamentary material establishes why sharing the AO rule indiscriminately is unsound. Unsupported profiles remain unqualified.
- No model benchmark, corpus retrieval test, legal-code test, PII redaction test, packet capture, or provider call was executed for this research report. The acceptance cases describe work to be performed.

[NANBEIGE]: https://huggingface.co/Nanbeige/Nanbeige4.2-3B "Official Nanbeige4.2-3B model card"
[NB-CONFIG]: https://huggingface.co/Nanbeige/Nanbeige4.2-3B/blob/main/config.json "Official Nanbeige configuration"
[LLAMA-NB]: https://github.com/ggml-org/llama.cpp/blob/master/src/models/nanbeige.cpp "llama.cpp Nanbeige implementation"
[NEMOTRON]: https://huggingface.co/nvidia/Nemotron-3.5-Parse "NVIDIA Nemotron-3.5-Parse card"
[NEMO-SERVING]: https://huggingface.co/nvidia/Nemotron-3.5-Parse/blob/main/docs/serving.md "NVIDIA Parse serving documentation"
[DFLASH]: https://huggingface.co/nvidia/Nemotron-3.5-Parse/blob/main/reference/dflash2-passes/README.md "NVIDIA DFlash2 pass reference"
[DOCLING-3158]: https://github.com/docling-project/docling/issues/3158 "Docling issue 3158"
[DOCLING-3553]: https://github.com/docling-project/docling/issues/3553 "Docling issue 3553"
[EG2]: https://huggingface.co/google/embeddinggemma-2 "Google EmbeddingGemma 2 card"
[LEMONADE-1745]: https://github.com/lemonade-sdk/lemonade/issues/1745 "Lemonade issue 1745"
[LEMONADE-CONFIG]: https://github.com/lemonade-sdk/lemonade/blob/main/docs/guide/configuration/custom-models.md "Lemonade custom model configuration"
[GAIA-POLICY]: https://github.com/amd/gaia/blob/main/docs/reference/cli.mdx "AMD GAIA CLI reference"
[GAIA-NPU]: https://github.com/amd/gaia/blob/main/docs/guides/npu.mdx "AMD GAIA NPU guide"
[GUARD-PII]: https://huggingface.co/fastino/GLiNER2-Guardrails-PII-Multi "Fastino combined Guardrails/PII checkpoint"
[GLINER-PII]: https://huggingface.co/fastino/gliner2-privacy-filter-PII-multi "Fastino dedicated PII checkpoint"
[GUARD-TUTORIAL]: https://github.com/fastino-ai/GLiNER2/blob/main/tutorial/16-safety_pii.md "Fastino safety/PII tutorial"
[PII-PAPER]: https://arxiv.org/abs/2605.09973 "GLiNER2-PII research report"
[SPIA]: https://aclanthology.org/2026.acl-long.778/ "Subject-level Inference for Realistic Text Anonymization Evaluation"
[SPY]: https://aclanthology.org/2025.naacl-srw.23/ "SPY synthetic PII benchmark paper"
[SOCIAL-PII]: https://www.reddit.com/r/LocalLLaMA/comments/1t0sov1/openais_privacy_filter_vs_gliner_on_600_pii/ "Firsthand LocalLLaMA PII comparison and discussion"
[SOCIAL-CODE]: https://github.com/gauravvij/pii-filter-model-eval "Practitioner comparison code and results"
[EU-PRIVACY]: https://commission.europa.eu/law/law-topic/data-protection/data-protection-explained_en "European Commission: data protection explained"
[AO122]: https://www.gesetze-im-internet.de/ao_1977/__122.html "AO §122"
[VWVFG41]: https://www.gesetze-im-internet.de/vwvfg/__41.html "VwVfG §41"
[POSTMODG]: https://dserver.bundestag.de/btd/20/118/2011817.pdf "Bundestag Drucksache 20/11817"
[AO]: https://www.gesetze-im-internet.de/ao_1977/BJNR006130976.html "Current consolidated AO"
[AO361]: https://www.gesetze-im-internet.de/ao_1977/__361.html "AO §361"
[ZPO692]: https://www.gesetze-im-internet.de/zpo/__692.html "ZPO §692"
[ZPO694]: https://www.gesetze-im-internet.de/zpo/__694.html "ZPO §694"
[ZPO700]: https://www.gesetze-im-internet.de/zpo/__700.html "ZPO §700"
[ZPO339]: https://www.gesetze-im-internet.de/zpo/__339.html "ZPO §339"
[ZPO222]: https://www.gesetze-im-internet.de/zpo/__222.html "ZPO §222"
[BGB188]: https://www.gesetze-im-internet.de/bgb/__188.html "BGB §188"
[MAHN-FAQ]: https://www.mahngerichte.de/service/hilfe/ "Official joint Mahngerichte FAQ"
[AUFENTHG]: https://www.gesetze-im-internet.de/aufenthg_2004/BJNR195010004.html "Current consolidated Aufenthaltsgesetz"
[RDG2]: https://www.gesetze-im-internet.de/rdg/__2.html "RDG §2"
[STBERG2]: https://www.gesetze-im-internet.de/stberg/__2.html "StBerG §2"
[SMARTLAW]: https://www.brak-mitteilungen.de/media/BRAK_2021_06_komprimiert.pdf "BGH I ZR 113/20, reproduced by BRAK"
[BERLIN-FRAUD]: https://www.berlin.de/gerichte/amtsgericht-charlottenburg/das-gericht/besucherinformationen/ "Amtsgericht Charlottenburg visitor information and fraud warnings"
[BERLIN-ACCOUNTS]: https://www.berlin.de/gerichte/was-moechten-sie-erledigen/bankverbindungen-der-berliner-amtsgerichte-1348309.php "Berlin courts: bank connections by court and purpose"
[BERLIN-CONTACT]: https://www.berlin.de/gerichte/amtsgericht-charlottenburg/kontakt/ "Amtsgericht Charlottenburg contact guidance"
[SWIFT-IBAN]: https://www.swift.com/standards/data-standards/iban-international-bank-account-number "Swift national IBAN format registry"
