# Progress

**Current milestone:** M0 · Foundation and contracts.  
**Work in progress:** A1 contract review with both developers and C1 hosted voice comparison.  
**Blockers:** Hands-on microphone and speaker testing is pending. No fixed build budget or submission cutoff has been set.

## Completed

- Confirmed the discovery decisions in the [ledger](decisions.md) and prepared the [planning documents](../README.md).
- Added separate FastAPI and React + Vite workspaces, dependency lockfiles, a same-origin Compose setup, and a persistent SQLite demo catalog.
- Added a [shared menu fixture](../contracts/demo-catalog.json) and [proposed visit and ordering exchanges](../contracts/ordering-examples.json). The frontend has a standalone mock mode for working against the fixture.
- Verified the frontend build, both previews in a browser, API health and OpenAPI from the frontend origin, and a fresh no-key Compose boot. A synthetic catalog change survived replacement of the API container against the existing volume.
- Added the optional LiveKit console harness with a read-only synthetic menu tool. Verified the local CLI, missing-key message, and construction of the three Sarvam adapters without a provider call. Production voice adapter selection remains open.
- Verified LiveKit 1.9.0 console startup in text mode and a live Sarvam WebSocket STT connection. Verified four synthetic turns through batch Saaras STT, the same LiveKit agent with `sarvam-105b`, and generated Bulbul v4 Flash audio with `shubh_enhi_ads`. The final two runs read back three bowls with one mild. The English run replied in Hinglish, the Hinglish correction transcript contained extra words, and only the English run called the menu tool. The `sarvam-105b-conversations` baseline also skipped the tool. These are smoke-test observations, not voice acceptance results.
- Migrated the menu, modifier prices, and ordering examples to decimal rupees. Verified existing and fresh SQLite databases, exact fractional conversion, the frontend build, and the rebuilt Compose preview using its existing volume.
- Added 12 console voice profiles. Bulbul returned audio for all 12. Synthetic openings detected and answered in English, Hinglish, Marathi, and Tamil. The final live streaming English and Hinglish runs each read back two ramen with one mild, then three with one mild after a correction. Each retained its voice. Mic behavior, interruptions in cafe noise, and native-speaker quality remain to be checked.
- Added an opt-in Rajasthani profile for Marwari replies with Hindi speech settings. A synthetic streaming run produced spoken replies for an order and correction. Saaras normalized or romanized several local words. Native-speaker testing is pending.
- Reproduced a premature Marwari turn in a streaming replay. The console replied after hearing the quantity, before hearing the dish, and offered unrelated names. Increased the endpointing pause and lowered the interruption threshold. Quantity-only turns without dish context now ask which dish, and explicit wait phrases are handled before reaching the model. All five regression tests passed. The updated streaming replay kept the quantity and dish in one turn across the inserted pause, then stayed quiet when asked to wait. Real-mic onset and restaurant-noise checks remain open.
- Fixed the console speaker switch. Auto mode shows a text welcome and picks a voice before speaking. A pinned Marwari profile has a spoken greeting. Streaming English, Hinglish, and pinned Marwari order-and-correction tests kept the selected profile and preserved one mild bowl.
- Reviewed [voice prompting sources](voice-prompt-research.md) and moved the operator-editable prompt into `api/fooda/voice_prompt.py`. Live prompt checks exposed unsolicited alternatives and an overly confident ingredient claim. Added direct handling for the tested off-menu request and explicit allergy handoffs.
- Imported 21 [published Izipizi Street menu pages](izipizi-menu-sources.md) as a selectable catalog snapshot. The fixture has 264 entries, including 257 with printed prices, and 81 modifier choices. Verified both browser previews on the rebuilt Compose stack, the API responses, the frontend build, and the offline voice menu lookup. All 12 existing backend tests passed. The published menu supplies list prices and partial ingredient information. Current stock and restaurant-side prices remain unverified.
- Added the [console tuning guide](voice-tuning.md) so the operator can adjust voice behavior and compare the same utterance across settings. Checked coverage of all ten environment settings and ran the 12 backend tests. The example values are starting points for hands-on testing.
- Reproduced the console loading Juniper Café from the first of two local catalog entries. Set a single local entry to Izipizi and verified the restaurant name at console startup. Removed demo dish names from the voice examples and made recognized chicken exclusions constrain recommendations from the selected catalog. Passed 17 backend tests and a live synthetic streaming replay with the pinned Marwari profile. The two responses suggested Spicy Tom Yum Soup Bowl and Sweetcorn and Asparagus Soup, with stock referred to staff. Retest with the operator's microphone using the [voice evaluation](evaluation.md#ai-and-voice-quality).
- Traced spoken “Draft readback: 1x” to model text. Added a plain readback for the reported choice, a staff handoff for uncertain fish ingredients, and a menu shortlist capped at six matches. Five turns in the supplied log took 1.76–1.81 s from end of speech to turn commit and reached the audio emitter at 2.74–2.95 s. In a Sarvam model-only comparison of three requests per variant, menu data went from 47,729 to 2,429 bytes and input tokens from 15,151 to 1,524. Median first-token time was 0.235 s with the full menu and 0.149 s with the shortlist. Cache coverage differed across requests. All 21 backend tests passed. Both corrected replies produced audio in a LiveKit replay starting from text. Retest end-to-end on the operator’s microphone before adjusting the pause threshold.
- Tried Saaras Realtime with explicit Done in the terminal. A provider final could arrive before Done, and live captions could invent repeated phrases before speech. Six seconds of digital silence sent directly to the Realtime endpoint produced 17 interim updates. The application’s single-word repetition filter also accepted the operator’s repeated “I mean” phrase. Retired the experimental client, API and dependency changes. The [Ctrl+T console](../README.md#hosted-voice-smoke-test) is the local baseline. All 21 backend tests passed and the API container rebuilt healthy. A live provider replay with synthetic audio stayed quiet before speech in English and Hinglish. English gave the ₹645 ramen price. The Hinglish reply spoke but picked the wrong dish for the Tom Yum Soup prawn add-on question. Capture the transcript as well as the reply during the operator’s retest.
- Replayed the dim sum, whisky, soju and repeat requests from the console report. The backend now searches the full selected catalog, prioritizes exact aliases and category matches, filters explicit dietary constraints, and sends up to six matches to the model. An acknowledgment handles explicit requests to stop repeating. All 26 backend tests passed. A LiveKit replay from text produced audio for the vegetarian dim sum with a spinach verification caveat, the ₹50 Tom Yum Soup prawn add-on, the unmatched soju names without substitutions, and the brief acknowledgment. Retest these cases with the operator’s microphone and record any unexpected recognition separately from the menu reply.

- Added the local search_menu tool to the Ctrl+T console. Exact, Hindi-script, and fuzzy matches ground the first model reply. When the model needs to refine a search, the tool returns up to three matches from the current catalog. All 29 backend tests passed, including the Sukuna variants, restaurant scope, diner constraints, and the tool fallback. Live provider tool selection and the microphone replay remain unverified.

- Adjusted the voice console after the Sukuna and Naruto mic session. Menu answers and recommendations are prompted to stop after the useful information. Standalone thinking sounds stay quiet, and explicit finalization gets a brief staff handoff. All 32 backend tests passed. The updated dialogue still needs an operator mic retest. Documented aggregate attribution for D2 and added evidence rules to the prompt. The current database has no submitted orders or consented dish feedback, so computing and serving real counts remains D2 work after ordering.

- Adjusted the console prompt to suggest dishes in conversational English and Hinglish using the current craving and one concrete menu detail. Relevant feedback can be woven into that recommendation when evidence is available. Verified the Sukuna and creamy-noodles lookups locally and ran all 32 backend tests. Review shortlist quality and the updated spoken wording during the next operator console test.

- Added five console-only Izipizi demo feedback notes, scoped to matched dishes. Browsing replies omit catalog prices unless requested, allow a brief conversational lead-in, and filter common purchase prompts from streamed output. The example pause is two seconds. All 35 backend tests passed. Retest the relaxed recommendation, labeled demo note, silence after playback, and an explicit price request with the operator's mic. Dish images belong to the later diner UI.

- Added a frontend-only diner and staff walkthrough in mock mode. Verified the frontend build and the browser path from craving to two ramen variants, staff updates, bill settlement, and a shared review appearing on a fresh visit. QR entry, staff sign-in, voice, and payment are simulated. Live API integration remains pending.

- The shared frontend now renders the walkthrough with the API catalog in normal mode and the fixture in mock mode. Dish photos are included in the web image. The frontend build and Compose configuration validation passed. Rebuilding the web container and checking the walkthrough at port 5173 remain unverified.

- Updated the Chulbuly demo with a responsive guest landing and craving layout, a separate staff route, menu quantity controls, and item-specific cart requests. Verified the craving layout at desktop and phone widths and the ramen split and kitchen note handoff in the browser. Live dictation and a rebuilt Docker container remain unverified.

- Added an optional Simon Tennessee demo sign-in, theme settings, and a staff-to-diner billing handoff. Verified the demo sign-in, theme switch, staff call re-enabling, staff-confirmed payment, and consented review in the browser. No live SMS, payment, or dictation provider was exercised.

- Added a demo-only admin switch in profile settings. Verified in the browser that switching from Simon Tennessee to the staff desk and back preserves the diner profile and active table. The frontend build passed. Live authorization and Docker runtime verification remain pending.

- Reused the gradient voice UI for ordered-dish reviews and removed the sample transcript. Verified named and anonymous reviews for separate dishes in one browser visit. The frontend build passed. Live device dictation and backend feedback integration remain unverified.

- Added staff-controlled minute estimates, order-linked reviews with an optional repeat-order preference, and current-visit transcript history. Browser checks covered the one-minute diner estimate, review mic toggle, both order views, history entry, and order layout at 320 px. The frontend build passed. Durable order history, live dictation and rebuilt Docker runtime verification remain pending.

- Added direct diner demo sign-in, a current-stage order tracker, saved estimates, and aligned staff tasks. Verified direct Table 1 entry, the 35-minute diner message, table-payment dispatch, digital confirmation, and review visibility in the staff desk. Docker runtime and production authentication and payment remain unverified.

- Added a gated mobile-number and SMS code sign-in UI. Both frontend configurations build. FastAPI handlers, a managed SMS verification provider, and end-to-end session checks are required before turning on SMS mode.

- Moved transcript history into a dedicated dialog with expandable entries and restored the light-only appearance. Verified opening, expanding, clearing, and closing history without leaving the diner screen. Frontend build passed. Docker runtime remains unverified.

- Updated the diner phone layout with a full-height welcome screen and bottom navigation. Verified welcome, craving, cart, and menu at 440 × 956 and the craving view at 320 px. The web build passed. Docker runtime remains unverified.

- Disabled bill requests until every submitted order is served. Verified in the browser that a new order clears an outstanding bill request and staff see the next request only after it is served. Frontend build passed.

- Combined the A2 catalog preview and C1 console changes with the diner and staff walkthrough from main. Verified the production and mock web builds, Compose configuration, all 35 voice tests, and both catalog endpoints with a temporary SQLite database. The combined browser routes and the hands-on voice evaluation remain unverified.

## Decisions that changed or closed

- The founders authorized setup. Use the confirmed FastAPI and React stack in separate workspaces in one repository.
- The M0 database migration persists the catalog fixture. B1 introduces staff sign-in and visit and order records. Keep local staff secret generation with sign-in so the credential has one documented purpose.
- Q24 replaces amounts in paise with exact rupees. Q25 adds multilingual profiles and console tuning. Review the revised shared amounts and payloads with the frontend developer before they build against them.
- Q30 keeps voice menu retrieval local and adds the read-only search tool for the console.

## Outstanding verification

- Review the order API example payloads and fixture IDs with both developers before finalizing the shared contract.
- Run the console's English and Hinglish flows with the operator's mic and speakers. Verify reply language, modifiers, and menu grounding. Compare the modular candidate with a duplex model before final selection and verify the leading option on a phone.
- Select `FOODA_CATALOG=izipizi` and ask the console for Tori Paitan Ramen and the prawn add-on for Tom Yum Soup. Check the readback against ₹645 and +₹50 before comparing live audio on English and Hinglish turns.
- Verify order, access, staff acknowledgment, and feedback through their implementation gates. The current no-key checkout serves a menu preview.
- Confirm the submission cutoff and joint integration windows when available. Verify the public repo, video, and PDF when those artifacts exist.

## Next executable tasks

1. Use `npm run dev:mock` in `web/` to check the Table 1 walkthrough, the staff entrance, and the Izipizi Street menu link. Align with the backend on [ordering exchanges](../contracts/ordering-examples.json).
2. Implement B1 visit and order operations, then integrate the first order at the M1 checkpoint.
3. Run the hands-on [console test](../README.md#hosted-voice-smoke-test) and record the results against the [bilingual fixture](evaluation.md#ai-and-voice-quality).

At each checkpoint, record the work package, owner, observed result, unresolved issue, and next task.
