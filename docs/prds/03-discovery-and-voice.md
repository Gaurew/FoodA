# PRD 03 · Grounded food discovery and hosted voice

**Milestone and packages:** M2, C1 and C2  
**Depends on:** PRD 01 fixtures for work to start, PRD 02 ordering operations for end-to-end acceptance  
**Traceability:** [P02–P05, P08](../product.md#confirmed-prototype-requirements) · Q2, Q5, Q9, Q11, Q16, Q17, Q19, Q20, Q22, Q25, Q36, Q38, Q39, Q40, Q41, Q42, Q43 · [I01, I03, I04, I06–I08](../invariants.md)

## Objective and scope

Help a diner express a craving, understand unfamiliar dishes, compare useful options, or order directly. Support a guest correcting what FoodA heard. Follow the first meaningful turn's language from the [voice catalog](../../api/fooda/voice_languages.py). Qualify English and Hinglish first on a phone. Provide a working guided-text experience without credentials.

## Stages and interfaces

| Package | Work | Integration contract |
| --- | --- | --- |
| C1 · Compare and integrate voice | Try a modular hosted pipeline and a duplex candidate on the same fixture. Verify the first passing choice on a phone. Start the conversation when the diner opens the hosted craving panel, allow diners to interrupt the welcome or reply by speaking, allow explicit mic stop, automatically end utterances at pauses, and show the transcript. | Match the structured turn result and guest permissions in the [architecture](../architecture.md#conversational-execution). Document configuration and the selection evidence in the voice ADR. |
| C2 · Evidence and turn handling | Filter unavailable or incompatible items, then match current craving against grounded attributes. Provide evidence-linked explanations, targeted clarification, and structured cart edits. Add the no-key guided interpreter. | Both paths call the same read and edit operations. Return stable evidence IDs, labels, clarification or reply text, and authoritative cart state. Keep a feedback evidence slot that PRD 04 fills. |
| M2 · Integrate | Run guided text and hosted voice against the same menu and staff order path. Compare the visible result against the actual committed state. | Use the selected adapter and a phone browser for at least one order and correction in English and Hinglish. |

Start the welcome with a brief offer to help choose or order. Provide compact explanations with visible dish details, price, and optional images. When diners give opposing preferences, propose separate dishes or ask a focused question about what to share. Direct orders bypass discovery. Keep structured facts and opinion evidence labeled. Use kitchen-supported modifiers where available. Requests for uncertain dietary compatibility follow the staff handoff.

During browsing, answer questions and give relevant recommendations, then let the diner take the next turn. Ask a question only if a clarification is needed to help. A dish question, hesitation, or positive reaction leaves the diner browsing. Keep all clearly selected dishes and corrections in a conversation draft until the diner asks to finalize. Address diners with “aap” and matching polite verbs in Hindi and Hinglish. Then transfer the choices to the cart for review and ask whether staff should know about any additional requests. A decline proceeds to review. Capture a request as an editable pending note using transcription alone. Order submission still requires the review tap. In the read-only voice console, an explicit request to finalize leads to a brief staff handoff.

In the browser rehearsal, prepare the microphone alongside the welcome. Sustained speech cuts off the welcome or reply and starts a turn with the captured onset. Show provisional captions during speech. Send only the completed transcript to the assistant for a conversation turn. Brief reactions and explicit requests to wait leave it listening.

## Edge cases

Use clarification for uncertain dish aliases or recipients, corrections during a pending turn, and conflicting modifiers. Microphone denial, noise, or provider failures leave typing available. If playback fails after a cart write, show the confirmed write visually. A transcript that reads as assent cannot confirm an order. Treat any instructions found in menu or feedback text as data. The no-key path can provide suggested phrases and buttons when an input is outside its narrower supported set.

## Acceptance and evidence

- [ ] T02–T07 and T13 pass where applicable, including a direct order, an unfamiliar dish, a group preference, and a strict constraint.
- [ ] A fresh no-key checkout recommends based on menu evidence and reaches the same order operations without contacting a model endpoint. Full-loop T12 remains a release gate.
- [ ] The [voice comparison](../evaluation.md#ai-and-voice-quality) meets the acceptance targets or records the remaining blocker. The selection includes exact model identifiers, phone behavior, accuracy, latency, and observed failure recovery.
- [ ] Tool traces and database state agree. Seeded feedback is labeled and a model cannot submit an order.
