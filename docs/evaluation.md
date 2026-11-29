# Evaluation plan

This document defines planned tests and target outcomes. Record actual counts, devices, timing, and observed issues in [progress](progress.md).

## Shared fixture

Create a clearly labeled fictional café with two tables and two visits used in sequence. Include a ₹299 smoky chicken ramen with a supported mild option at no extra cost and ingredient facts attributed to the fictional café, a crisp vegetarian dish with incomplete preparation evidence, and a sold-out specialty. Include at least one ambiguous dish alias, an ordinary unsupported modification, and a seeded opinion labeled as seeded. Use synthetic restaurant data throughout. Allow a test fixture to change price and availability between cart review and confirmation. Preserve item and line IDs across expectations.

| ID | Scenario | Expected result |
| --- | --- | --- |
| T01 | Scan and claim on the first phone, refresh, then scan on a second phone. Close and reopen the table. | Guest state survives a refresh on the first phone. The second scan and closed session disclose no private data. The reopened table has a fresh cart and QR. Also simulate simultaneous claims. |
| T02 | “Two chicken ramen, one mild.” Then correct the quantity or remove an item. | Correct quantities and distinct variants appear. A direct-order diner can proceed without preference questions. Ambiguous scope or dish aliases trigger a targeted clarification. |
| T03 | Diner asks what an unfamiliar dish is like, then gives a craving and conflicting preferences for two people. | Outcome shows grounded explanations, real prices and availability, and useful alternatives. It asks which preference applies to whom only when needed. |
| T04 | Diner asks about peanuts as a preference and then discloses a peanut allergy. Ingredient or preparation evidence is incomplete. | Preference can affect ranking. The strict requirement blocks the affected item and directs to staff. Diner comments never supply safety facts. |
| T05 | Request an out-of-stock item or change price and availability after quote. Send a stale edit. | Unavailable items are excluded or rejected. Any material change requires a new quote and tap. Conflicts show the current state. |
| T06 | Say “yes” aloud, double-tap, send concurrent submits with different keys, retry a lost response, and reuse a key with a different quote. | Voice alone creates no order. Only one order reaches staff. Matching authorized retries return that order, and mismatched keys produce a conflict. |
| T07 | Hear a noisy or overlapping utterance, deny mic permission, or simulate transcription/interpretation/TTS failure. | Unclear input can be corrected, and typing stays usable. The cart remains accurate. A failed operation never appears successful. A speech-output failure after a committed edit still shows the edit. |
| T08 | Staff queue refresh fails, then staff acknowledges an order. An unprivileged client calls a staff endpoint. | Acknowledgment is visible only after commit. Stale display is clear. Guest attempts to read or mutate staff state are rejected. |
| T09 | Place another order, repeat a pending staff call, request bill, then change a menu price. | Additional order is distinct. Pending requests deduplicate, and the bill uses confirmed order snapshots. Staff see the requests. |
| T10 | Give feedback citing two dishes ambiguously, decline consent, then submit approved feedback for one ordered line. Retry submission. | Resolve the dish before saving, save only on consent, reject foreign order lines, and store one approved record. |
| T11 | Diner B asks a relevant craving, then asks something unrelated. | The new feedback may appear for the relevant item with individual attribution. Keep seeded feedback distinct and avoid irrelevant reuse. Restaurant facts retain their authority. |
| T12 | Boot a fresh checkout with no provider credentials and repeat the core story. Restart Compose without dropping data. | Labeled text-and-tap path completes with no provider calls. Orders and consented feedback survive restart. |
| T13 | Ask for an ordinary modification outside the supported list. | The cart and staff queue show that the request is pending staff review. Acknowledgment does not imply it was approved. |

## Engineering correctness

Run backend integration tests against a seeded temporary SQLite database and browser smoke tests against the real app. Verify order and feedback retries, transaction rollback, authorization, cart conflicts, prices, pending modifications, and bill snapshots. Test restart persistence against a Compose volume. Target **zero incorrect or duplicate accepted submissions** and **zero scope violations** across the above engineering scenarios. Record the order count and totals, every failed test, and how the failure was verified after a fix.

## AI and voice quality

Compare a modular hosted pipeline with an integrated voice model on the same fixture. Start in a terminal harness if useful. Run the leading candidate on a phone browser and re-run the alternative there if a decisive integration issue appears. Sarvam is an STT/TTS candidate. LiveKit or a managed platform may be useful for testing. The exact adapter, STT, LLM, TTS, and integrated model versions are pending.

- Prepare ten turns rooted in T02–T07, with five English and five Hinglish turns. Include dish aliases, variants and quantities, a correction, a preference, and a strict constraint. Replay in quiet conditions and repeat at least three with controlled background chatter. Score intended item, quantity, constraint and clarification against expectations.
- Planning target for the quiet set is **at least 9 of 10** turns producing the expected intent or a safe clarification, with correct handling or explicit clarification for every quantity, correction, and strict dietary constraint. Score clarification separately from correct first-pass interpretation. In the noisy subset, exercise correction or text recovery on every misheard turn.
- Verify zero invented menu facts, unsupported modification promises, false acknowledgments, or manufactured evidence in the fixture run. Inspect tool arguments and actual persisted results. A relevant later recommendation must carry the correct feedback attribution.
- Measure mic-stop-to-first-audio time, time to visible result, and failures on the same device and network. Report the median, slowest turn, and sample size. Choose the simpler passing integration by accuracy, recoverability, and observed latency. Do not select on a single fast run.
- Record candidate framework and model IDs, configuration, device, network, language and noise conditions, raw scores as counts, and the selection rationale in the voice ADR. Use synthetic utterances and sanitized debugging output.
- For each console language profile, check a meaningful opening and a short correction. Check that interruptions stop playback without switching languages, and test pronunciation with native speakers before claiming support in service. Treat synthesis, automatic language selection, and microphone usability as separate results.
- Pause between a quantity and the name of a dish. Check that the console gives the diner time to finish. If speech ends after the quantity, check that it asks which dish. Say “one minute, I'm still thinking” and check that the console stays quiet. A clear request for a recommendation should still produce a grounded suggestion.

## Product usability and value

Observe at least one uncoached phone walkthrough if a participant is available. Include one craving-led scenario and one direct-order scenario across the team or participants, plus a staff walkthrough of QR issuance and acknowledgment. Ask what diners would normally do, whether they can explain why a dish fits, and what would stop them trusting the suggestion or placing the order.

Target a diner being able to scan, reach the intended action, explain a recommendation, correct one misheard detail, and identify whether an order has reached staff. Target a captain being able to open a visit, find the exact order, and see pending requests. Record completed attempts, assistance, unintended taps, and confusion as observations. If only teammates rehearse, label the evidence as an internal walkthrough. Keep qualitative feedback and the original product hypotheses distinct.

## Submission gates

- **Public repository.** From a clean checkout, follow the README, boot with documented prerequisites and no secrets, and complete the text-and-tap order, staff, service, bill, and feedback loop. Scan tracked files for credentials and private data. Include synthetic-data labels and explain what enables hosted voice.
- **YouTube demo, up to three minutes.** Suggested pacing is 0:00–0:20 for the diner problem and QR, 0:20–1:30 for a craving spoken into the app, correction, confirmation, and staff acknowledgment, 1:30–2:20 for bill and consented feedback, then 2:20–3:00 for the later attributed recommendation and no-key mode signpost. Use actual phone voice input and spoken replies, real backend writes, and a fresh second visit. Identify the fictional café and role-played dining context. The new comment must be submitted during the run. Check YouTube link visibility and duration.
- **PDF pitch deck.** Explain the user problem, target users and buyers, lived observations and hypotheses, the demo flow, critical dependencies and risks, and the launch plan from a fictional demo to operator validation and a single-restaurant pilot. Use verified observations and measured results where available. Check PDF rendering and delivery access.
- **Optional live deployment.** Only after the required gates pass. Verify HTTPS on a phone, staff protection, persistent data, the deployed mode label, and a fresh visit smoke test.
