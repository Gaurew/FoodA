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
| Q3 | Superseded by Q47 | Use a clearly labeled fictional restaurant, menu, and table setup for the public demo. A restaurant partner can help validate operational assumptions if available. |
| Q4 | Confirmed | Diners enter as guests by scanning a table QR code on their own phone. Discovery and direct ordering share the entry point. |
| Q5 | Confirmed | Use English and Hinglish as the first acceptance targets for the core voice flow. |
| Q6 | Confirmed | Use voice or text to build and correct a cart. A tap on the visible order summary explicitly submits the order. |
| Q7 | Confirmed | With consent, associate a spoken comment with a dish the diner ordered. Use a relevant comment in a later recommendation with attribution as one diner's experience. Clearly distinguish seeded examples from collected feedback. |
| Q8 | Confirmed | One phone manages ordering for the dining party. The experience supports multiple preferences through that phone. |
| Q9 | Confirmed | Use explicit microphone activation, visibly indicate listening, show what FoodA heard, and provide a typing fallback. Q36 updates the browser rehearsal to one start and stop per conversation. |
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
| Q33 | Confirmed | Put the synthetic-data notice in the terminal at startup and speak relevant evidence naturally. Seed recommendation counts for rehearsal. Base playback interruptions on recognized diner speech. |
| Q34 | Confirmed | Use the published Izipizi Street catalog and illustrative dish and drink photos for the default diner demo. A table link opens a welcome screen with a guest start action. From there, diners can browse directly or open a voice-first craving panel that begins with Chulbuly’s introduction, offers typing as a fallback, and displays the current reply and dish cards below the controls. Rehearsal orders stay in browser memory. Q47 supersedes the fallback catalog choice. |
| Q35 | Confirmed | Connect the craving CTA to hosted Chulbuly in the diner rehearsal. Open with the restaurant name in Hinglish using Simran, then follow the diner’s language. Explicit selections and clear corrections update the rehearsal cart. The diner reviews and taps to submit. |
| Q36 | Confirmed. Playback timing updated by Q43 | In the browser rehearsal, one tap opens a voice conversation and a second tap stops it. Pauses end individual utterances automatically. Chulbuly speaks and then resumes listening. Show the transcript and support spoken or typed corrections. Wrap the walkthrough in a Phone preview by default, with iPad and Website options in a collapsible left panel. |
| Q37 | Superseded by Q40 | The open browser conversation stays ready between utterances. Chulbuly can offer one grounded suggestion during menu-related table discussion. Diners can ask it to stay quiet until they say “Hey Chulbuly” or clearly ask for menu help. Quiet mode keeps the mic active while the conversation is open. Table discussion leaves the cart unchanged. |
| Q38 | Confirmed | Give diners time to finish before replying. The hosted browser assistant listens quietly during table discussion and uses the context when asked to help. Clear dish choices and corrections stay in the conversation draft. An explicit final request transfers the draft to the cart for review. A separate tap submits the order. |
| Q39 | Confirmed. Playback timing updated by Q43 | Opening the hosted craving panel starts the conversation. The microphone begins listening after the greeting, subject to browser permission. Diners can stop it with the mic button or switch to typing. |
| Q40 | Confirmed. Playback timing updated by Q43 | Use a direct turn-taking conversation in the hosted craving panel. Prepare mic input alongside the Hinglish greeting, accept speech immediately after playback, and use a 1.3 second pause before sending a turn. Remove wake phrases and table-talk classification. Keep conversation choices in the draft until explicit cart finalization. |
| Q41 | Confirmed | Use respectful direct address in Hindi and Hinglish. A clear spoken request for multiple dishes puts all validated choices in the draft. Ask for the dish names when a reference is unclear. Transfer the draft to the cart only when the diner finalizes. |
| Q42 | Confirmed | Show provisional captions while the diner speaks and use the completed transcript for the conversation turn. After finalizing the dish draft, ask once for additional requests. Keep those requests editable in cart review and pending for staff. Show unit menu prices at cart review and reserve the aggregate for the bill flow. |
| Q43 | Confirmed | With the browser microphone on, speaking can interrupt the welcome or any spoken reply. Stop the current audio and preserve the start of the interruption for the next turn. The mic button still stops capture and playback. |
| Q44 | Confirmed | Chulbuly welcomes diners with a brief offer of help. In the browser, it answers the current question, suggests dishes for a craving or a request for ideas, and asks for repetition when speech is unclear. Unrelated conversation gets a brief response. Diners set the pace for choosing and ordering. |
| Q45 | Confirmed | Apply clear selections, corrections, and removals directly to the review cart. Require clarification before changing any part of an unresolved selection. A separate tap still submits orders to staff. Show the completed transcript below the reply and dish cards, and keep mobile Back and cart actions accessible. Attribute simulated recommendation counts and comments to sample feedback. |
| Q46 | Confirmed | In the browser, use feminine first-person speech for Chulbuly. Keep simulated reviews and unverified photos out of Ask. A drinks request uses beverage cards, and a non-veg recommendation uses dishes with applicable menu evidence. A clear “add these” adds the referenced items and opens cart review. The separate order tap still submits to staff. |
| Q47 | Confirmed | Keep the full message history in the active browser visit. Use recent exchanges to remember cravings and produce a recap that distinguishes discussion, cart items, and submitted orders. When diners request review-based advice, reuse relevant comments explicitly shared in the preview. When review evidence is missing, explain a suitable option using menu facts. Mention uncertain stock when asked about availability. |
| Q47 | Confirmed | Use only the Izipizi Street menu snapshot in the browser, API, standalone mock, and voice console. Replace the former catalog in existing SQLite volumes. Keep table visits and lifecycle actions simulated in the preview. |
| Q48 | Confirmed | Let diners adjust review-cart quantities and variants by voice. Preserve a requested mild bowl when the diner changes the total. Carry unlisted ramen mildness as a pending staff request. Let the hosted model use a scoped function tool to resolve an explicit quantity change. |
| Q49 | Bill eligibility updated by Q52 | In the preview, enable Get the bill after all submitted orders are served. Open Chulbuly’s optional review invitation immediately, with the bill total on the separate Bill screen. Guests can review a dish from a served order while waiting for the bill or after settlement. Sharing thanks the diner. Skipping or finishing the review leaves the bill reachable. |

| Q50 | Confirmed | Keep Ask exchanges available for context within the visit and hide the conversation history from the diner interface. An explicit placement request opens the review cart. If the cart is empty, add the one to three dishes just shown when the selection is clear. Use menu orderability in place of routine stock caveats or waiter referrals. The diner submits with the separate Place order tap. |
| Q51 | Confirmed | Treat explicit requests to add named menu items “to the menu” as cart additions in Ask. Open cart review after a validated addition to the cart or a clear selection using shortened dish names. “Add both” may refer to the two distinct dishes shown individually in the last two exchanges. |
| Q52 | Confirmed | In the preview, Orders lists submitted dishes and offers Get the bill with a finished-meal note. The request opens Chulbuly’s optional dish review and queues the bill for staff. Ask uses the Cart tab for manual access. Hosted Ask and feedback have microphone toggles. |
| Q53 | Confirmed | Show completed Ask exchanges in a collapsed Transcript below the dish cards. For explicit review questions in hosted Ask, use relevant shared diner feedback first, then clearly labeled demo feedback when available. |
| Q54 | Confirmed | Ask uses shared diner feedback or menu facts. Named additions update the displayed quantities in Ask. The mic toggle controls capture independently of playback. |
| Q55 | Confirmed | Hosted dish feedback starts with a spoken question for the selected dish, then produces an editable draft and thanks the diner after they explicitly share it. |
| Q56 | Confirmed | For review questions in hosted Ask, use relevant shared diner comments first and attributed demo review quotes when none match. Keep demo quotes out of real popularity counts. |
| Q57 | Confirmed | Evaluators may supply their own Sarvam key in the preview sidebar. Refresh to enable voice for that browser. Keep the key in server memory with a time limit and provide a remove action. |

The frontend demo allows each submitted dish review to be anonymous or attributed to an explicitly entered public display name or nickname. The Share review action confirms the selected attribution. The persisted feedback contract is pending integration.

The demo provides diner-only transcript history in profile settings for up to 10 text entries from the current visit. Entries come from text received by the UI during craving submission, saved cart edits, and review dictation or submission. The list is held in memory and clears on reload, when staff open a fresh visit, or when the diner clears it. The demo does not collect raw audio.

### Walkthrough navigation

After table entry, the diner has five destinations while ordering is open. Home shows the restaurant’s starting choices. Ask opens Chulbuly. Menu is the direct-order path and retains its filters during the visit. Cart is the explicit order review. Orders shows submitted orders and table service, including staff help before the first order. Once staff send the bill, Orders and Bill remain available. After settlement, Orders and Review remain available.

The service desk offers a direct return to the diner view and section links for the order queue and available table tasks. The device preview switcher remains outside the diner and staff navigation.

The frontend demo allows each submitted dish review to be anonymous or attributed to an explicitly entered public display name or nickname. The Share review action confirms the selected attribution. The persisted feedback contract is pending integration.

The demo provides diner-only transcript history in profile settings for up to 10 text entries from the current visit. Entries come from text received by the UI during craving submission, saved cart edits, and review dictation or submission. The list is held in memory and clears on reload, when staff open a fresh visit, or when the diner clears it. The demo does not collect raw audio.

In the browser rehearsal, Leave table is available before any order is placed or after the bill is settled. It requires confirmation when an unsent cart would be discarded. Resume diner view keeps the active table and visit state.

## Deferred

Accounts and remembered taste, multi-phone carts, payment and POS integrations, and detailed preparation tracking are outside the prototype slice. See [product scope](product.md#scope-boundaries).

## Open decisions

| Status | Decision |
| --- | --- |
| Unresolved | Hosted voice framework and exact model identifiers, pending the comparison and phone gate. Q17 supplies the selection method. |
| Provisional | Route names, schema examples, fixture details, and prototype auth mechanics in [architecture](architecture.md) are planning defaults. Confirm the shared contract at M0. |
| Provisional | Combined effort ranges and numeric voice targets are planning estimates. Calibrate from the first implementation and voice measurements. |
| Unresolved | Submission cutoff and shared integration or recording windows have not been supplied. |
