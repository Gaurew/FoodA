# PRD 04 · Dining lifecycle, feedback loop, and delivery

**Milestones and packages:** M3 and M4, D1, D2, E1, and E2  
**Depends on:** PRD 02 orders and visit identity. Feedback reuse integrates with PRD 03 evidence. Submission uses the full prototype.  
**Traceability:** [P01, P06–P08](../product.md#confirmed-prototype-requirements) · Q7, Q10, Q11, Q14, Q15, Q20–Q23 · [I02–I08](../invariants.md)

## Objective and scope

Complete the restaurant visit with actual service and billing actions. Capture one genuinely spoken, consented piece of dish feedback and make it available to a later recommendation. Package the reproducible no-key demo and hosted voice walkthrough for submission. Staff handle payment in person.

## Stages and interfaces

| Stage | Work | Verification |
| --- | --- | --- |
| D1 · Service and bill | Reuse cart and confirmation for additional orders. Add staff call, bill request, handled state, snapshot-based bill, and visit close. | Guest actions appear in the staff queue, pending requests deduplicate, and bill lines reconcile to submitted orders. A closed visit rejects guest access. |
| D2 · Dish feedback | Take a spoken or typed comment before close. Ask the diner to identify the ordered dish when needed and approve the text and consent. Persist original meaning, structured attributes, and provenance. | Use the feedback contract and evidence IDs in the [architecture](../architecture.md#example-payloads). Retries do not duplicate records. A fresh visit can retrieve the comment only as relevant, individually attributed evidence. |
| E1 · Verify and rehearse | Run [engineering, AI, and usability scenarios](../evaluation.md). Log defects and repeat the affected scenario after changes. Perform the no-key fresh checkout and actual phone voice rehearsal. | Save test results, any unverified items, and the sanitized demo sequence in progress. Mark observed behavior separately from assumptions. |
| E2 · Package and submit | Release the public repo with startup instructions, record the YouTube demo, and export the PDF pitch deck. Verify access and submit the required artifacts. | All [submission gates](../evaluation.md#submission-gates) pass. Add live deployment only if the required artifacts are ready. |

When one comment mentions several dishes, confirm the mapping before storing any dish-specific feedback. The thin slice can ask for one dish at a time. The original approved text remains available to ground derived descriptions and selection. Skip personal identity. If a diner declines consent, continue the closing experience without saving a feedback record.

In the browser preview, **Get the bill** becomes available after the first submitted order, with a note to use it after finishing the meal. It sends the bill request to staff and opens Chulbuly’s optional review invitation without showing the total. Guests select a dish from the submitted orders. Starting voice feedback plays a dish-specific question, then listens and puts the proposed review in the editable field. Diners can also type. Chulbuly thanks them after they explicitly share, and they can skip to the goodbye. Once staff send the bill, payment remains reachable during or after review. Guests may also leave feedback after settlement.

When recommending a dish, first match the diner's current preferences and constraints against the menu. If relevant consented feedback exists for that dish, add one concise piece of evidence. An individual comment stays individually attributed. For aggregates, compute distinct approved review counts from stored records after deduplicating retries. A positive count requires explicit positive feedback and should be given with the number of responses it came from, such as “20 में से 18 लोगों ने इसे पसंद किया.” An order count comes from confirmed order records and can be described as orders or ordering visits, according to what was counted. Report how many people ate a dish only if that was actually recorded. Keep sample data out of real aggregates and omit popularity language when evidence is missing.

## Edge cases

A changed menu price cannot alter a previously submitted order. Retrying an open staff call or bill request returns the existing request. An ambiguous dish, foreign order line, or lost feedback response uses a clarification or safe retry path. A closed visit cannot submit feedback through stale guest access. Sentiment extraction should preserve qualifiers such as “tender but less spicy than expected.”

## Acceptance and evidence

- [ ] T09–T12 pass. Staff can handle service requests and close the visit.
- [ ] Diner A's actual comment is captured with consent. Diner B in a fresh visit receives an appropriately attributed suggestion based on that new record. The seeded fixture is visibly distinct.
- [ ] The no-key journey uses real persistence and state transitions. Hosted mode uses real voice and the same business operations.
- [ ] The public repository, video of at most three minutes, and readable pitch PDF are verified and submitted. The progress doc links to the submitted artifacts.
