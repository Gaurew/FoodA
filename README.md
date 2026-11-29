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
uv run --locked --extra voice --env-file ../.env python -m fooda.voice_smoke console --text
```

The console starts with the microphone off. Press **Ctrl+T** to switch to audio mode, allow mic access if your operating system asks, and say one line at a time. A short pause ends the turn. Press **Ctrl+C** to exit.

- **English:** “I'd like two chicken ramen. Make one of the two bowls mild.” Then “Actually, make that three.”
- **Hinglish:** “Do chicken ramen chahiye. Dono mein se ek bowl mild rakhna.” Then “Actually, teen kar do.”

Start a fresh console for each language. Check the displayed transcript and listen for three bowls total, two regular and one mild. This is a draft-order voice test using the fictional catalog. Phone tap-to-speak and order submission have their own checks.

One `SARVAM_API_KEY` covers transcription, chat, and speech. With `FOODA_VOICE_LANGUAGE=auto`, the console uses the first meaningful turn to choose the reply language and keeps that choice for the session. A greeting like “hi” leaves the choice open. Set the variable to a catalog code such as `hinglish`, `mr-IN`, or `ta-IN` to test a particular language. In the [voice catalog](api/fooda/voice_languages.py), you can change the preferred speakers. A blank `FOODA_SARVAM_TTS_SPEAKER` uses that catalog, and an explicit speaker overrides it. Malayalam and Odia use a cross-language persona with their respective synthesis codes. [Sarvam voice catalog](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/voices)

Use `FOODA_VOICE_PAUSE_SECONDS` to give a diner more time to finish, `FOODA_VOICE_INTERRUPT_SECONDS` to change how quickly a correction interrupts playback, and `FOODA_VOICE_PACE` to slow down or speed up speech. Restart the console after changing settings. Use synthetic utterances for this test. [LiveKit turn tuning](https://docs.livekit.io/agents/logic/turns/tuning/) · [FoodA evaluation plan](docs/evaluation.md#ai-and-voice-quality)

To try the experimental Rajasthani profile, set `FOODA_VOICE_LANGUAGE=rajasthani` and restart the console. The assistant is prompted to reply in Marwari, and Saaras and Bulbul use their Hindi speech settings. Select this profile explicitly. Use the console's text mode if the transcript loses local words. [Sarvam transcription languages](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/how-to/specify-language-codes) · [Sarvam synthesis languages](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/how-to/set-the-language)

| Document | Use it for |
| --- | --- |
| [Product](docs/product.md) | Users, scenarios, requirements, scope, and assumptions |
| [Architecture](docs/architecture.md) and [invariants](docs/invariants.md) | System boundaries, example contracts, and properties every path must preserve |
| [Decision ledger](docs/decisions.md) and [ADRs](docs/adr/) | Discovery outcomes and architectural trade-offs |
| [Implementation PRDs](docs/prds/) | [Foundation](docs/prds/01-foundation.md), [ordering](docs/prds/02-ordering.md), [discovery and voice](docs/prds/03-discovery-and-voice.md), [dining lifecycle and delivery](docs/prds/04-dining-lifecycle.md) |
| [Evaluation](docs/evaluation.md) | Engineering, AI, usability, and submission gates |
| [Glossary](GLOSSARY.md) | Dining terminology |

The submission target is a complete text-and-tap journey without API credentials and a configured hosted voice demo on a phone. The [evaluation plan](docs/evaluation.md#submission-gates) defines the evidence required for the public repository, video, and PDF pitch deck.
