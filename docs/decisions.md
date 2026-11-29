# Decision ledger

| Status | Meaning |
| --- | --- |
| Confirmed | Agreed in discovery or supplied as a constraint in the brief. |
| Provisional | A working direction awaiting agreement or verification. |
| Deferred | Explicitly outside the current prototype scope. |
| Unresolved | A decision still to make. |

## Discovery rounds 1–6

| ID | Status | Decision and rationale |
| --- | --- | --- |
| Constraints | Confirmed | Two developers, one restaurant, a working voice-first prototype, a public repository that starts without secret keys, a YouTube demo up to three minutes, and a PDF pitch deck. Live deployment is optional. |
| Q1 | Confirmed | Use flexible build hours and no fixed time budget. Estimate effort by milestone and reserve explicit checkpoints for integration, verification, recording, and submission. |
| Q2 | Confirmed | Lead with craving-led discovery. Demonstrate a grounded recommendation, a diner-confirmed order reaching staff, and the use of later feedback. The idea that diners struggle to predict whether they will enjoy a dish remains a product hypothesis. |
| Q3 | Confirmed | Use a clearly labeled fictional restaurant, menu, and table setup for the public demo. A restaurant partner can help validate operational assumptions if available. |
| Q4 | Confirmed | Diners enter as guests by scanning a table QR code on their own phone. Discovery and direct ordering share the entry point. |
| Q5 | Confirmed | Use English and Hinglish as the first acceptance targets for the core voice flow. |
| Q6 | Confirmed | Use voice or text to build and correct a cart. A tap on the visible order summary explicitly submits the order. |
| Q7 | Confirmed | With consent, associate a spoken comment with a dish the diner ordered. Use a relevant comment in a later recommendation with attribution as one diner's experience. Clearly distinguish seeded examples from collected feedback. |
| Q8 | Confirmed | One phone manages ordering for the dining party. The experience supports multiple preferences through that phone. |
| Q9 | Confirmed | Use explicit tap-to-speak turns, visibly indicate listening, show what FoodA heard, and provide a typing fallback. |
| Q10 | Confirmed | Staff see submitted items and table details in a queue and can acknowledge an order. The diner sees that acknowledgment. |
| Q11 | Confirmed | The public no-key mode completes the core journey through text and taps. The configured voice mode uses hosted APIs. Both modes exercise the same cart, order, and feedback operations. Label the modes clearly. |
| Q12 | Confirmed | Use root-level `README.md`, `AGENTS.md`, and `GLOSSARY.md`. Keep `product.md`, `architecture.md`, `invariants.md`, `plan.md`, `evaluation.md`, `progress.md`, and this ledger in `docs/`, with `docs/adr/` and `docs/prds/`. Decide implementation PRD boundaries after defining shared contracts and parallel work. |
| Q13 | Provisional | The founders are considering a framework or managed platform to test a hosted STT, LLM, and TTS pipeline, and are open to an integrated duplex voice model. The framework, model choices, and comparison method are open. |
| Q14 | Confirmed | Staff open a visit and display a fresh QR. The first phone claims it and can recover access after a refresh. A second phone scanning the QR cannot read the visit's private details. Staff close the visit and expire the QR. |
| Q15 | Confirmed | Use the same cart and confirmation flow for additional orders. Offer a staff call and a bill request through the staff queue. The bill summary uses submitted orders, and payment is handled by staff. Staff acknowledgment is the diner-facing order status for the prototype. |
| Q16 | Confirmed | Restaurant-provided data supplies ingredient and modification facts. Dish feedback supplies subjective experience. If evidence is incomplete for a strict dietary requirement, direct the diner to staff and prevent submission of the affected item through FoodA. Show which ordinary modifications require staff confirmation. |
| Q17 | Confirmed | Compare one hosted STT → LLM → TTS setup with one integrated voice model. Use the same English and Hinglish test phrases, then verify the leading option on a phone. Check dish names, quantities, corrections, response time, and backend tool-call reliability. Both candidates must support explicit tap-to-speak. |
| Q18 | Confirmed | Use FastAPI, React + Vite, SQLite on a persistent volume, and Docker Compose in one repository. Run a single API instance for the prototype. |
| Q19 | Confirmed | Conversation proposes edits. The backend validates and commits them. An authorized retry returns the same order. Material cart changes require fresh review and confirmation. Ordinary modification requests that need approval stay visibly pending staff review. |
| Q20 | Confirmed | Use structured menu facts and attributed dish feedback directly. The public no-key path uses guided text and lightweight matching. The hosted path understands broader phrasing. Both paths use the same cart, order, and feedback operations. |
| Q21 | Confirmed | Use a separate staff sign-in and guest access scoped to one visit. FoodA stores no raw mic audio. Consented dish feedback stays available for anonymous individual attribution after closure. |
| Q22 | Confirmed | Gate submission on a complete fresh no-key checkout and real phone voice demo. Evaluate engineering correctness, bilingual interpretation and recovery, and whether diners can choose and explain a dish's fit. Live deployment is optional. |
| Q23 | Confirmed | Agree shared schemas, example payloads, and fixtures first. Split into independently testable packages, integrate at the first real order, then add discovery, feedback, and delivery. The developers will choose package ownership. |
| Planning authorization | Confirmed | Prepare the agreed planning documents and PRDs. Application implementation awaits a later instruction. |

## Implementation updates

| ID | Status | Decision and rationale |
| --- | --- | --- |
| Q24 | Confirmed | Express menu prices, modifier prices, and totals in exact decimal rupees. Convert saved demo catalogs in place so existing data remains available. |
| Q25 | Confirmed | Extend the hosted console to a language and speaker catalog for common Indian languages. Let the first meaningful turn set the language, and tune pauses, interruptions, pacing, and concise readbacks for restaurant conversation. English and Hinglish remain the first phone acceptance targets. |
| Q26 | Confirmed | Add Rajasthani to the voice catalog. The opt-in console profile starts with Marwari replies and uses the provider's Hindi speech settings while native Rajasthani speech support is unavailable. |
| Q27 | Confirmed | Keep one speaker per console session. Auto mode selects its speaker before the first spoken reply. A pinned profile can greet aloud with its configured speaker. |
| Q28 | Confirmed | Add the published Izipizi Street menu as a selectable, read-only snapshot. Show unlisted prices and unknown stock as such. Use the synthetic catalog for prototype ordering and acceptance tests. |
| Q29 | Confirmed | Return local microphone tests to the Ctrl+T console after the Saaras Realtime trial produced captions before speech. The C1 phone comparison remains pending. |
| Q30 | Confirmed | Give the Ctrl+T console a read-only menu search tool backed by the selected catalog. Match exact names, Hindi-script names, and likely typos in Python. Defer Qdrant. |
| Q31 | Confirmed | Let diners browse without purchase prompts and move toward an order only on explicit selection. Use relevant, consented dish feedback in recommendations and use verified counts with their original meaning. |
| Q32 | Confirmed | Keep spoken prices for price and budget requests. Use clearly labeled synthetic feedback in the terminal rehearsal. The future diner UI should display dish images while the assistant speaks about the matching dishes. |

The frontend demo allows each submitted dish review to be anonymous or attributed to an explicitly entered public display name or nickname. The Share review action confirms the selected attribution. The persisted feedback contract is pending integration.

The demo provides diner-only transcript history in profile settings for up to 10 text entries from the current visit. Entries come from text received by the UI during craving submission, saved cart edits, and review dictation or submission. The list is held in memory and clears on reload, when staff open a fresh visit, or when the diner clears it. The demo does not collect raw audio.

## Deferred

Accounts and remembered taste, multi-phone carts, payment and POS integrations, and detailed preparation tracking are outside the prototype slice. See [product scope](product.md#scope-boundaries).

## Open decisions

| Status | Decision |
| --- | --- |
| Unresolved | Hosted voice framework and exact model identifiers, pending the comparison and phone gate. Q17 supplies the selection method. |
| Provisional | Route names, schema examples, fixture details, and prototype auth mechanics in [architecture](architecture.md) are planning defaults. Confirm the shared contract at M0. |
| Provisional | Combined effort ranges and numeric voice targets are planning estimates. Calibrate from the first implementation and voice measurements. |
| Unresolved | Submission cutoff and shared integration or recording windows have not been supplied. |
