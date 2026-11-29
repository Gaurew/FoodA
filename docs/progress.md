# Progress

**Current milestone:** M0 · Foundation and contracts.  
**Work in progress:** A1 contract review with both developers and C1 hosted voice comparison.  
**Blockers:** The hosted console needs a local Sarvam API key for live inference. No fixed build budget or submission cutoff has been set.

## Completed

- Confirmed the discovery decisions in the [ledger](decisions.md) and prepared the [planning documents](../README.md).
- Added separate FastAPI and React + Vite workspaces, dependency lockfiles, a same-origin Compose setup, and a persistent SQLite demo catalog.
- Added a [shared menu fixture](../contracts/demo-catalog.json) and [proposed visit and ordering exchanges](../contracts/ordering-examples.json). The frontend has a standalone mock mode for working against the fixture.
- Verified the frontend build, both previews in a browser, API health and OpenAPI from the frontend origin, and a fresh no-key Compose boot. A synthetic catalog change survived replacement of the API container against the existing volume.
- Added the optional LiveKit console harness with a read-only synthetic menu tool. Verified the local CLI, missing-key message, and construction of the three Sarvam adapters without a provider call. Production voice adapter selection remains open.

## Decisions that changed or closed

- The founders authorized setup. Use the confirmed FastAPI and React stack in separate workspaces in one repository.
- The M0 database migration persists the catalog fixture. B1 introduces staff sign-in and visit and order records. Keep local staff secret generation with sign-in so the credential has one documented purpose.

## Outstanding verification

- Review the order API example payloads and fixture IDs with both developers before finalizing the shared contract.
- Run the console harness with the configured key. Compare the modular candidate with a duplex model and verify the leading option on a phone.
- Verify order, access, staff acknowledgment, and feedback through their implementation gates. The current no-key checkout serves a menu preview.
- Confirm the submission cutoff and joint integration windows when available. Verify the public repo, video, and PDF when those artifacts exist.

## Next executable tasks

1. Use `npm run dev:mock` in `web/` for the diner and staff screens. Align with the backend on [ordering exchanges](../contracts/ordering-examples.json).
2. Implement B1 visit and order operations, then integrate the first order at the M1 checkpoint.
3. Start the hosted console after the local key is configured and record the results against the [bilingual fixture](evaluation.md#ai-and-voice-quality).

At each checkpoint, record the work package, owner, observed result, unresolved issue, and next task.
