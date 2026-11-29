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

## Decisions that changed or closed

- The founders authorized setup. Use the confirmed FastAPI and React stack in separate workspaces in one repository.
- The M0 database migration persists the catalog fixture. B1 introduces staff sign-in and visit and order records. Keep local staff secret generation with sign-in so the credential has one documented purpose.
- Q24 replaces amounts in paise with exact rupees. Q25 adds multilingual profiles and console tuning. Review the revised shared amounts and payloads with the frontend developer before they build against them.

## Outstanding verification

- Review the order API example payloads and fixture IDs with both developers before finalizing the shared contract.
- Run the console's English and Hinglish flows with the operator's mic and speakers. Verify reply language, modifiers, and menu grounding. Compare the modular candidate with a duplex model before final selection and verify the leading option on a phone.
- Verify order, access, staff acknowledgment, and feedback through their implementation gates. The current no-key checkout serves a menu preview.
- Confirm the submission cutoff and joint integration windows when available. Verify the public repo, video, and PDF when those artifacts exist.

## Next executable tasks

1. Use `npm run dev:mock` in `web/` for the diner and staff screens. Align with the backend on [ordering exchanges](../contracts/ordering-examples.json).
2. Implement B1 visit and order operations, then integrate the first order at the M1 checkpoint.
3. Run the hands-on [console test](../README.md#hosted-voice-smoke-test) and record the results against the [bilingual fixture](evaluation.md#ai-and-voice-quality).

At each checkpoint, record the work package, owner, observed result, unresolved issue, and next task.
