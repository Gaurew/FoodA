# Prototype architecture

## Components and dependencies

| Component | Responsibility |
| --- | --- |
| React + Vite web app | Guest and staff screens, explicit mic control and transcript correction, menu evidence, cart review, and polling for committed status. Use a single browser origin for the app and API. |
| FastAPI application | HTTP contracts, guest and staff access, conversation adapters, deterministic domain operations, and provider credential handling. |
| Domain operations | Own visits, catalog, carts, orders, service requests, bills, and feedback. Validate structured intents and apply changes transactionally. |
| SQLite | Single authoritative database on a persistent volume. Schema migrations and an idempotent synthetic seed run against a new checkout. |
| Conversation modes | A local guided-text interpreter and one configured hosted voice adapter. Each uses the same domain queries and cart operations. |

The web app calls the API. API routes and conversation adapters depend on domain operations, and domain operations use repositories within the API process. Business rules have no voice-provider dependency. For the prototype, use one API instance and query the database directly for queue state. See [deployment ADR](adr/0001-single-api-and-database.md) and [conversation boundary ADR](adr/0002-shared-domain-operations.md).

Host both browser views behind one origin. Docker Compose serves the app and API locally with a named database volume. The no-key mode starts by default and accesses no model endpoints. The recorded voice flow needs a phone-accessible HTTPS origin and server-side environment configuration or a browser-scoped evaluator key. The single-instance preview holds evaluator keys in memory for up to eight hours, using an opaque HttpOnly cookie. The browser can remove its key and a backend restart clears the store. If an integrated provider needs browser media transport, issue only short-lived scoped provider credentials. The optional live deployment uses the same single-instance design, an explicit staff secret, and persistent storage.

The current walkthrough keeps one [in-memory table visit](../web/src/dining/visit.ts) for diner and staff views. Its reducer handles cart changes, the explicit order confirmation, staff status updates, service requests, billing, and visit feedback. Both views receive the same order tickets and totals. The FastAPI entry point composes the [demo routes](../api/fooda/demo_routes.py). The hosted conversation uses [deterministic cart rules](../api/fooda/dining_draft.py) to resolve and validate choices before the walkthrough can add them to the cart. Staff authentication and persisted visits, carts, and orders remain B1 work.

## Records and lifecycles

| Record | Minimum shape and rules |
| --- | --- |
| Restaurant and table | Stable identifiers and display names. The preview uses one restaurant and two simulated tables. |
| Table visit | Table ID, open or closed state, and timestamps. At most one open visit per table. Starting a visit issues a short-lived, unguessable claim token. Claim consumes it atomically and establishes guest access on that browser. |
| Menu item | Stable ID, name and aliases, description, price in rupees, availability, portion, structured taste and texture attributes, chef-approved specialty, ingredient and preparation evidence with explicit unknowns, supported priced or free modifiers, and optional synthetic photo. |
| Cart | Stable cart ID, visit ID, revision, line IDs, item IDs, quantities, selected modifications, and applicable dietary constraints. Address lines by ID so two variants of a dish stay distinct. Open a fresh cart with a new ID after ordering. |
| Order | Visit ID, reviewed cart and quote IDs, idempotency key, snapshots of line names, quantities, modifiers and prices, submitted and acknowledgment times. Acknowledgment records receipt by staff. |
| Service request | Visit ID, staff or bill type, creation timestamp, and open or handled state for the staff queue. |
| Dish feedback | Order line reference and item ID, consent, approved text, derived attributes, source type, and anonymous public attribution. Recommendation evidence omits private visit or order details. |

Use server-side role and resource checks. A staff session is issued after sign-in. A guest session is bound to one visit and rejects every private request after that visit closes. Use secure cookies for deployed HTTPS and check the origin of state-changing requests. Remove the claim token from the browser URL after use, keep it out of logs and referrers, and treat it as a bearer secret before claim. A refresh uses the guest session. A device that loses its session asks staff for help. [Table access ADR](adr/0003-visit-scoped-guest-access.md).

When B1 adds staff sign-in, generate a local staff secret for no-key boot and make it available only to the operator in a protected local file. Document how to read it with the sign-in feature. A public deployment requires an explicitly configured staff secret. Keep the generated secret and local visit data outside version control.

Retain only the records needed to run and inspect the synthetic demo. Audio is transient in FoodA. After a turn, discard the audio and any unneeded dialogue text. Save only the diner-approved feedback text and derived fields for the learning loop. Before enabling a hosted adapter, verify its data retention settings, restrict what is sent, and document applicable handling for the demo.

## Starter API contract

The names and payloads below are the contract baseline for the first integration checkpoint. The two developers confirm error shapes, fixtures, and exact schema in M0 before either side depends on them. Use JSON over HTTP except for audio transport. Responses carry authoritative state. Mutating requests from a stale cart return the current state and a machine-readable conflict.

| Actor | Endpoint | Behavior |
| --- | --- | --- |
| Staff | `POST /api/staff/session` | Sign in and establish a staff session. |
| Staff | `POST /api/staff/visits` | Open a visit for a table, return its QR claim URL, or surface an existing open visit. |
| Staff | `GET /api/staff/queue` | Return orders, pending modification requests, and service requests for this restaurant. |
| Staff | `PATCH /api/staff/orders/{order_id}` | Acknowledge a submitted order. Repeating acknowledgment preserves the original timestamp. |
| Staff | `PATCH /api/staff/service-requests/{request_id}` | Mark a staff or bill request handled. |
| Staff | `POST /api/staff/visits/{visit_id}/close` | Close the visit, expire claims, and revoke guest access. |
| Guest entry | `POST /api/guest/claim` | Redeem a QR token and bind the browser to one visit. A consumed QR discloses no visit data. |
| Guest | `GET /api/guest/visit` | Read the current visit, authoritative cart, and submitted orders with actual staff status. |
| Guest | `GET /api/guest/menu` | Return available display facts and item details for the visit's restaurant. |
| Guest | `POST /api/guest/turn` | Interpret text and optional correction context. Return reply, evidence, authoritative cart, or a clarification. Audio transport is adapter-specific and yields the same turn shape. |
| Guest | `PATCH /api/guest/cart` | Apply a structured edit against the expected cart revision. |
| Guest | `POST /api/guest/cart/review` | Revalidate the requested revision, issue a quote ID tied to displayed content, and return server totals. |
| Guest | `POST /api/guest/orders` | Submit the reviewed revision and quote with a client-generated idempotency key reused on retry. |
| Guest | `POST /api/guest/service-requests` | Post a staff or bill request. Repeating a still-open request returns that request. |
| Guest | `GET /api/guest/bill` | Sum submitted order snapshots and identify any notes still pending staff review. |
| Guest | `POST /api/guest/feedback` | Save approved text and consent against an order line, deduplicating retries. |

### Example payloads

Cart edit request and later confirmation request for a simulated Izipizi visit:

```json
{
  "expected_cart_revision": 3,
  "edits": [
    {"op": "set_quantity", "line_id": "line_1", "quantity": 1}
  ]
}
```

```json
{
  "cart_revision": 4,
  "quote_id": "quote_4",
  "idempotency_key": "demo-confirm-1"
}
```

Success and a recoverable conflict:

```json
{
  "order_id": "order_101",
  "status": "submitted",
  "currency": "INR",
  "total_rupees": "1390.00"
}
```

```json
{
  "code": "QUOTE_CHANGED",
  "message": "The cart changed. Review the updated items and total.",
  "cart_revision": 5
}
```

Order updates must include or point to the latest authoritative state. Replaying an accepted confirmation returns the stored order before validating a newer cart revision, after validating visit access. Reusing an idempotency key with a different request payload is a conflict. Distinct keys cannot produce two orders from the same reviewed cart. Verify current availability and prices, insert the order, and advance the cart in one transaction. Use a unique constraint on the submitted cart identity and enforce active visits at the write boundary. Store and calculate money as exact decimal rupees and serialize amounts as decimal strings with up to two decimal places, such as `"299.00"`. The bill omits simulated taxes, discounts, and charges beyond the stored prices and approved priced modifiers.

Additional example messages for the integration fixtures:

| Operation | Example |
| --- | --- |
| Staff opens a visit | Request `{"table_id":"table_1"}`. Response `{"visit_id":"visit_a","claim_url":"/join#demo-claim-a"}`. The URL is fictional. |
| Guest claims a visit | Request `{"token":"demo-claim-a"}`. The response establishes the guest session and returns the visit ID and table label. |
| Staff acknowledges an order | Request `{"status":"acknowledged"}`. The response includes the order ID and the committed acknowledgment timestamp. |
| Guest submits feedback | Request `{"order_line_id":"ol_101","approved_text":"Tender chicken, less spicy than expected.","consent":true,"idempotency_key":"feedback-a-1"}`. |
| Recommendation uses feedback | Evidence object `{"item_id":"soup_noodles_tori_paitan_ramen","kind":"collected_feedback","label":"One diner’s experience","evidence_id":"feedback_1","text":"Tender chicken, less spicy than expected."}`. |

The feedback operation derives the item and source type from stored state. Staff queue rows include visit and table, line variants, state, and timestamps. Poll while the relevant screen is visible and retain a manual refresh path. During failed refresh, retain the last known state and mark it stale.

## Conversational execution

1. Receive an explicit guest turn. For audio, use the completed transcript as turn input and accept spoken or typed corrections. An ambiguous item, variant, or quantity leads to a clarification. Reject stale or overlapping cart changes with a visible refresh or redo.
2. Read scoped menu facts, available items, cart context, and relevant attributed feedback. The model can request these views or propose typed cart edits. Rules and tools validate model-provided IDs and data. Resolve prices and cited evidence IDs from server records when rendering. Treat menu and review text as data, including any embedded instructions.
3. Return backend-confirmed cart changes and evidence-linked suggestions. Show the current cart and errors visually. Speak short guidance when configured. If speaking fails after a commit, show the committed result and text reply. If interpretation fails before a commit, preserve the cart and offer typing or retry.
4. Keep the tap-to-confirm path outside model tool access. A correction after a cart edit is a new explicit edit, using the current revision. Cart review reflects any resulting changes before submission.

Use structured menu matching first. Filter by hard constraints and availability, then rank by current stated preference and relevant attributes. Use consented feedback as qualitative support. Offers to call staff are always available when the facts are incomplete. Use the [voice evaluation](evaluation.md#ai-and-voice-quality) to select the hosted provider. Record the exact framework, model identifiers, and configuration after comparison.

The hosted rehearsal arms the microphone before playing the greeting, subject to browser permission. The browser requests echo cancellation. The worklet requires stronger, sustained input while a welcome or reply is actually playing and discards unconfirmed playback audio when it ends. That signal stops playback and keeps the captured speech as the start of the next turn. The browser buffers short utterances, detects pauses locally, and sends each completed utterance to the existing transcription and turn endpoints. The Ask screen shows listening status while recognition is pending and shows the current reply. The completed transcription is the input to the conversation turn. Cart dictation and the follow-up request use transcription alone. After uninterrupted playback, the worklet briefly keeps the higher threshold to reject residual speaker pickup before returning to its normal threshold. Recent dialogue helps follow the diner’s language, and diners can correct what was heard in a later turn. The turn endpoint handles captured speech directly using the same menu lookup and speech profiles as the console. The existing `draft` request field carries the current review cart snapshot. The API validates explicit catalog-scoped selections and returns typed additions or replacements. A replacement with zero quantity removes the line. The visit reducer validates and applies the batch atomically. An empty reply snapshot signals explicit review navigation. The browser opens the cart after applying any edits successfully. An explicit placement request uses an existing review cart. With an empty cart, it uses the latest displayed dish IDs and validates the entire selection. The review screen owns optional staff requests. The console selects a language and speaker from the [voice catalog](../api/fooda/voice_languages.py) after the first meaningful turn. It uses a brief spoken readback, allows corrections to interrupt speech, and keeps its language across short follow-up turns. The console uses silence detection. The phone experience uses the craving panel entry as the explicit conversation start.

The conversation cart module decides how choices, corrections, removals, and checkout readiness affect the review cart. The diner voice module turns those decisions into spoken replies and handles menu questions. The Sarvam adapter owns provider protocols for recognition, completions, and synthesis. The caption relay owns browser origin checks, audio limits, and connection lifetime. [Conversation cart rules](../api/fooda/dining_draft.py) · [Diner voice](../api/fooda/diner_voice.py) · [Sarvam adapter](../api/fooda/sarvam_voice.py)

The browser stores question and reply pairs for the active table visit and sends the last 80 exchanges to the hosted turn route. The preview request accepts `history: [{"prompt":"Something comforting","text":"Tori Paitan Ramen has a rich broth.","dish_ids":["soup_noodles_tori_paitan_ramen"]}]`. For recap, `draft` supplies the review cart and `submitted_dish_ids` lists dish IDs from submitted tickets. Both are scoped to the browser visit. The same request can supply `shared_reviews: [{"item_id":"soup_noodles_tori_paitan_ramen","text":"The broth was rich."}]` from the preview’s explicit Share review action. These comments remain in the current browser app while it is open and are quoted individually. The server does not persist the preview conversation or use these client-supplied comments as verified restaurant-wide data. Durable feedback remains tied to authenticated order lines in the D2 contract.

The browser voice agent can call `edit_review_cart` to identify an existing cart item for an explicit quantity change or confirm scoped matches for shortened dish names. For additions, the backend resolves every requested name against the active catalog and computes quantities from the diner’s words. A tool result may only reference those matches. Cart validation accepts a mixed food and drink selection and checks dietary constraints for each item. The backend validates the target against the current cart and diner wording, computes the quantity, and preserves the requested variant count. Unlisted mildness for Tori Paitan Ramen becomes a pending staff request on the mild cart line. The visit reducer validates the whole edit before it changes the review cart.

Hosted feedback uses the stateless `POST /api/demo/voice/review` service. Requests provide a catalog item ID and a prompt, draft, or thanks phase. Draft requests also include the completed transcript and recognized language. The service returns assistant text, an optional editable draft, and optional audio. The browser submits only the review the diner explicitly shares through the existing visit action.

## Observability and operations

Use request correlation IDs and structured event logs for mode, operation, result, latency, and provider error category. Avoid raw mic audio, transcripts, feedback text, credentials, and full private payloads in logs. Capture coarse timings for transcription, interpretation, first audio, and commit where the provider exposes them. Provide a documented way to start from synthetic data and to reset the rehearsal database. Use locked dependencies and document exact supported runtimes at foundation implementation.
