# Two-person execution plan

The team will choose owners at each checkpoint. Packages are sized for either developer and for integration within a milestone. Estimates are **combined person-hours**, including verification, and serve as planning ranges. The founders set no fixed time budget. Change scope or estimates based on verified progress and provider test results.

## Milestones and integration gates

| Milestone | Work packages and combined effort | Done when |
| --- | --- | --- |
| M0 · Foundation and contracts | A1 shared contracts and fixtures (2–3 h), A2 no-key skeleton and seed (2–3 h). **4–6 h** | Both developers agree on example payloads, failures, and fixtures. A clean Compose boot shows a labeled synthetic restaurant and a health check. Diner and staff work can start against the same fixture set. |
| M1 · First real order | B1 visit, cart, ordering and staff operations (7–10 h), B2 diner and staff screens against examples and mocks (5–8 h). **12–18 h** | Staff issue a QR. A phone claims it, places an order once, and sees a real staff acknowledgment. Retry and second-phone checks pass. |
| M2 · Discovery and voice | C1 provider comparison and mic integration (8–12 h), C2 evidence, turn handling, and no-key interpreter (8–12 h). **16–24 h** | The same craving can produce grounded options and a correct cart through guided text and hosted voice. Verify on a phone in English and Hinglish with a correction. |
| M3 · Full dining lifecycle | D1 service, bill, and visit closure (4–6 h), D2 consented feedback and reuse (6–10 h). **10–16 h** | Diner A calls staff, places an additional order, requests the correct bill, and submits dish feedback. Diner B in a fresh visit sees the relevant attributed comment. |
| M4 · Submission | E1 rehearsals and acceptance fixes (5–8 h), E2 public repo instructions, pitch deck, video, and submission (5–8 h). **10–16 h** | The [submission gates](evaluation.md#submission-gates) pass. Fresh checkout evidence, the YouTube demo, and the PDF pitch deck are ready for submission. |

Total estimated effort is **52–80 person-hours**. Keep a shared integration checkpoint at the end of each milestone. Reserve recording and fixes as explicit work in M4. When a submission cutoff is known, schedule those shared blocks backward from it and update [progress](progress.md).

## Dependency graph

Arrows show prerequisites for a package or checkpoint to finish. Once A1 lands, either person can start against mocks before the dependencies of the integration gate are complete.

```mermaid
flowchart LR
  A1["A1 · Contracts and fixtures"] --> A2["A2 · Boot and seed"]
  A1 --> B1["B1 · Order and staff operations"]
  A1 --> B2["B2 · Diner and staff screens"]
  A1 --> C1["C1 · Voice comparison and adapter"]
  A1 --> C2["C2 · Evidence and turns"]
  A2 --> G1["M1 gate · Real order"]
  B1 --> G1
  B2 --> G1
  G1 --> G2["M2 gate · Phone voice order"]
  C1 --> G2
  C2 --> G2
  G1 --> D1["D1 · Service, bill, closure"]
  B1 --> D2["D2 · Feedback and reuse"]
  C2 --> D2
  G2 --> G3["M3 gate · Complete dining loop"]
  D1 --> G3
  D2 --> G3
  G3 --> E1["E1 · Rehearse and verify"]
  E1 --> E2["E2 · Record, package, submit"]
```

The expected critical path runs through the shared contract, real order, phone voice order, dining loop, rehearsal, and submission. If the provider comparison or feedback retrieval takes longer than expected, that branch becomes the dependency to clear first.

## Parallel sequence for two developers

1. **Agree on contracts together.** Use [architecture examples](architecture.md#starter-api-contract) and [evaluation fixtures](evaluation.md#shared-fixture). Establish order and visit IDs, revision and quote semantics, errors, the shared synthetic fixture, and two mockable boundaries: browser-to-API and conversation-to-domain operations. Record example requests and responses before consumers build.
2. **Split the first slice.** One person takes B1. The other takes B2 using mock responses for QR claim, cart review, order confirmation, and acknowledgment. Integrate one direct order as soon as the real endpoints exist. Do not wait for discovery to prove staff handoff.
3. **Split voice and evidence.** One person can test voice transport and the candidate models with a tiny fixture harness. The other can implement ranking, evidence, and guided text against deterministic operations. Wire the winner after it passes the phone smoke test. Keep the local text path usable during provider setup.
4. **Split the lifecycle.** D1 can start after the first order lands. D2 can build persistence against ordered-line fixtures while evidence retrieval is being finished. Integrate Diner A → Diner B when those are ready. Use the same currency, catalog IDs, and staff state in both branches.
5. **Rehearse and deliver.** While one person tests the fresh checkout and logs issues, the other drafts pitch visuals and demo cues using synthetic data. Do a joint end-to-end rehearsal before recording and final PDF export.

Shared files when implementation starts include the OpenAPI and browser payload definitions, seed/scenario fixtures, migrations, the Compose and environment files, guest/staff route entry points, and the progress document. Give each shared change one editor per milestone. Review changes with the consumer, update examples with the schema, and re-run the smoke path after merging. Keep mocks aligned with the same sample payloads and retire updated mocks when the real operation is available.

## Definition of done for a package

The package runs through its normal entry point or a named contract fixture. It passes its linked engineering, AI, or usability checks, including at least the relevant failure case. The browser shows committed or recoverable state. It records tested evidence and remaining issues in [progress](progress.md). Code is merged through the shared contract and the next developer can independently reproduce the result.

## Scope cuts

Protect the QR → craving → confirmed order → staff acknowledgment → consented dish feedback → later attributed recommendation chain and the public no-key path. Limit media and menu breadth first. Keep a single restaurant, two demonstration visits, one generic staff call, simple bill totals, one hosted adapter, and narrow guided text. Skip live deployment if it threatens verification or recording. Re-run the protected journey after each cut. If no provider passes the phone gate, fix the blocking interaction or test the alternative candidate. A text-only recording would leave the voice requirement unmet.

## Submission sequence

Run a fresh no-key checkout on a clean environment and rehearse the hosted flow on the actual phone and staff screen. Verify the repository contains only synthetic fixtures and safe configuration examples. Record the demonstration and check the actual runtime and playback. Export the pitch deck as PDF and verify its pages, legibility, and links. Submission is complete when the public repo, YouTube link, and PDF are accessible and delivered through the hackathon's submission channel.
