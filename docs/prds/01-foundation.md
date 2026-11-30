# PRD 01 · Foundation and shared contracts

**Milestone and packages:** M0, A1 and A2  
**Traceability:** [P01, P08](../product.md#confirmed-prototype-requirements) · Q3, Q11, Q18, Q21, Q23 · [I05, I08](../invariants.md)

## Objective and scope

Give both developers a reproducible starting point and one contract they can implement against. Provide a web and API skeleton, database initialization, a published Izipizi menu snapshot with simulated tables, and contract examples for downstream work. Implement the basic app entry points and no-key boot. Ordering and provider integration are delivered in later PRDs.

## Deliverables and interfaces

| Stage | Work | Validation |
| --- | --- | --- |
| A1 · Contract agreement | Review the [starter API](../architecture.md#starter-api-contract). Agree on guest and staff scopes, route groups, cart revisions and quote IDs, order and feedback retry IDs, status and error shapes, and fixture IDs. Include success and failure examples for the guest and staff consumers. | Each developer can predict the response to a stale cart, consumed QR, and lost order response. Mock UI and service fixtures use the same IDs and shapes. |
| A2 · Reproducible boot | Set up one repo with `web/` and `api/` as the proposed implementation roots. Add Compose, locked dependencies, a named volume, migrations, Izipizi catalog seed, health endpoint, and safe configuration examples. | A clean boot serves a health check and the labeled restaurant shell. Restart preserves the seed without creating duplicates. Empty provider configuration leaves the local app usable. |

Commit fixture examples with the contracts when implementation starts. Prefer typed FastAPI payloads as the source for the HTTP schema. Both developers review shared schema and fixture changes before depending on them. Keep the code for prompting and provider credentials out of the web bundle.

## Edge cases

Check existing and empty volumes, repeated migrations and seeds, missing optional configuration, and invalid combinations such as a hosted-mode flag with no credentials. Hosted-mode configuration errors must be visible and recoverable without damaging the no-key mode or filling logs with sensitive configuration.

## Acceptance and evidence

- [ ] Both developers sign off on the [shared fixture](../evaluation.md#shared-fixture), state transitions, errors, and sample payloads at the first checkpoint.
- [ ] Fresh checkout and restart prove the foundation portion of T12. Capture documented runtime versions and the boot command in the README.
- [ ] The shell labels the published menu snapshot and the rehearsal mode. Synthetic fixtures contain no real identifiers or credentials.
- [ ] Consumer and service mocks agree on the cart and order contract before B1 and B2 integrate.

B1 and B2 can start against A1 fixtures while A2 finishes. C1 can use the same menu and utterance fixtures to compare voice candidates.
