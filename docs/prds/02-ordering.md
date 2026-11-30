# PRD 02 · Table entry, cart, and staff acknowledgment

**Milestone and packages:** M1, B1 and B2  
**Depends on:** PRD 01 shared contracts and fixtures. Integration uses its bootable stack.  
**Traceability:** [P01, P04, P05](../product.md#confirmed-prototype-requirements) · Q4, Q6, Q8, Q10, Q14, Q16, Q19, Q21, Q42 · [I01–I06](../invariants.md)

## Objective and scope

Prove a working order between one guest phone and a staff view before introducing model decisions. Give direct-order diners menu access, editable quantity and variant controls, a reviewed summary, and a clear confirmation. The same cart operations will serve conversational edits in PRD 03. Service and bill requests arrive in PRD 04.

## Stages and interfaces

| Package | Work | Integration contract |
| --- | --- | --- |
| B1 · API and operations | Implement staff sign-in, visit issuance and claim, guest access, menu read, cart edits, quote review, order creation, and staff acknowledgment. Check pending modification and dietary state at the write boundary. | Use the staff, guest, cart, review, and order endpoints in the [starter API](../architecture.md#starter-api-contract). Test SQLite transactions and retries independently. |
| B2 · Diner and staff screens | Build staff sign-in and QR issuance, mobile claim and cart screens, the explicit confirmation, and the staff queue with acknowledgment. Start on A1 fixtures. | Display unit menu prices and matching line IDs in cart review. Show the aggregate in the bill flow. Use an idempotency key per confirmation attempt and retain it across an uncertain network result. Poll committed order status while visible. |
| M1 · Integrate | Replace mocks for the direct-order path and run it on a real phone and a separate staff screen. | Capture the submitted order ID, line variants, and the staff acknowledgment that appears on the phone. |

The guest UI must distinguish an editable cart, a reviewed quote, a pending request, and a committed order. Show variants on separate lines when their modifiers differ. Staff acknowledgment means staff received the order. The API and UI retain any unresolved modification request on the line. Unsupported ordinary requests carry a visible handoff. Strict unverified dietary requirements block the affected item.

## Edge cases

Check first and repeated claim, simultaneous scans, reload, stale cart revision, changed price or availability, double tap, timeout after commit, conflicting retry keys, and failed queue refresh. Keep the reviewed quote invalid until explicitly refreshed when a change affects what the diner saw. A closed guest session cannot read the order or recover a confirmation response.

## Acceptance and evidence

- [ ] Engineering scenarios T01, T02, T04–T06, T08, and T13 pass for the covered routes using the [evaluation fixture](../evaluation.md).
- [ ] A real phone reaches a direct order from staff-issued QR without answering preference questions.
- [ ] The server creates one order and advances the cart atomically, including concurrent submissions.
- [ ] One authenticated staff acknowledgment appears on the diner screen. Scope, refresh, and failure messages are verified.

Record outstanding language and discovery checks for PRD 03. PRD 04 reuses staff and guest credentials, committed orders, and line snapshots.
