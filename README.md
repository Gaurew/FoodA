# FoodA

FoodA is a planned voice-first dining prototype for independent restaurants and cafés in India. A guest scans a table QR, describes what they feel like eating, reviews the suggested dishes, and places an order that restaurant staff can acknowledge. With consent, dish feedback from that visit can help a later diner decide.

The foundation is available locally. It serves a labeled demo menu from SQLite. See the [current milestone](docs/progress.md) for feature and verification status.

## Start the local stack

With Docker and Docker Compose running, use the repository root:

```sh
docker compose up --build
```

Open [FoodA](http://localhost:5173). The same origin serves [API docs](http://localhost:5173/api/docs) and [health](http://localhost:5173/api/health). No API credentials are required. SQLite uses the Compose volume `fooda-data`. The first boot populates the [synthetic catalog](contracts/demo-catalog.json).

## Frontend development

Use Node 22.12 or newer. From the repository root:

```sh
cd web
npm ci
npm run dev:mock -- --port 5174
```

Open [the mock preview](http://localhost:5174). It reads the same catalog fixture as the API and works while the API is offline. Design the QR, cart, and staff states using the [proposed ordering exchanges](contracts/ordering-examples.json). The examples are fixtures for frontend work, and live ordering arrives in M1.

To run both services directly, use Python 3.12 and uv in one terminal (`cd api`, `uv sync --locked`, `uv run uvicorn fooda.main:app --reload`) and `cd web`, `npm ci`, `npm run dev` in another. Stop Compose before using port 5173 directly.

## Hosted voice smoke test

Add `SARVAM_API_KEY` to a local `.env` in the repository root, using [.env.example](.env.example) as a template. Git and Docker builds exclude the local file. From `api/`:

```sh
uv sync --locked --extra voice
uv run --locked --extra voice --env-file ../.env python -m fooda.voice_smoke console
```

The local console uses the computer mic and speakers and one Sarvam key for STT, LLM, and TTS. It reads the fictional catalog and can discuss a draft order. Try “Do chicken ramen, ek mild” followed by “Actually, make that three.” Check the transcript and whether the spoken reply keeps exactly one mild. The console uses voice activity detection to end the local test turn. Phone tap-to-speak is a separate integration check. Use only synthetic utterances. See [LiveKit startup modes](https://docs.livekit.io/agents/server/startup-modes/) and the [voice evaluation plan](docs/evaluation.md#ai-and-voice-quality).

| Document | Use it for |
| --- | --- |
| [Product](docs/product.md) | Users, scenarios, requirements, scope, and assumptions |
| [Architecture](docs/architecture.md) and [invariants](docs/invariants.md) | System boundaries, example contracts, and properties every path must preserve |
| [Decision ledger](docs/decisions.md) and [ADRs](docs/adr/) | Discovery outcomes and architectural trade-offs |
| [Implementation PRDs](docs/prds/) | [Foundation](docs/prds/01-foundation.md), [ordering](docs/prds/02-ordering.md), [discovery and voice](docs/prds/03-discovery-and-voice.md), [dining lifecycle and delivery](docs/prds/04-dining-lifecycle.md) |
| [Evaluation](docs/evaluation.md) | Engineering, AI, usability, and submission gates |
| [Glossary](GLOSSARY.md) | Dining terminology |

The submission target is a complete text-and-tap journey without API credentials and a configured hosted voice demo on a phone. The [evaluation plan](docs/evaluation.md#submission-gates) defines the evidence required for the public repository, video, and PDF pitch deck.
