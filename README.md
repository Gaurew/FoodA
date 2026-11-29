# FoodA

FoodA is a planned voice-first dining prototype for independent restaurants and cafés in India. A guest scans a table QR, describes what they feel like eating, reviews the suggested dishes, and places an order that restaurant staff can acknowledge. With consent, dish feedback from that visit can help a later diner decide.

The local stack serves the clickable diner and staff walkthrough with a labeled demo menu from SQLite. See the [current milestone](docs/progress.md) for feature and verification status.

## Start the local stack

With Docker and Docker Compose running, use the repository root:

```sh
docker compose up --build
```

Open [the Table 1 demo link](http://localhost:5173/?table=table_1) and use code `123456` to sign in as Simon Tennessee. The menu comes from the API. The visit, orders, staff actions, and reviews are simulated in browser memory and reset on reload. The same origin serves [API docs](http://localhost:5173/api/docs) and [health](http://localhost:5173/api/health). No API credentials are required. SQLite uses the Compose volume `fooda-data`. The first boot populates the [synthetic catalog](contracts/demo-catalog.json).

## Frontend development

Use Node 22.12 or newer. From the repository root:

```sh
cd web
npm ci
npm run dev:mock -- --port 5174
```

Open [the Table 1 mock preview](http://localhost:5174/?table=table_1) and enter demo code `123456`. Try the chicken ramen craving or browse the menu. **Voice edit** opens a field for typing or device dictation. Enter “Make that two, one mild” to split the cart. Use **Profile → Switch to demo admin** in the same tab to update the order, handle table tasks, and send the bill. **Pay with staff** requests a server and lets the diner confirm after dispatch. **Simulate payment** waits for admin confirmation. Both paths open dish reviews.

The walkthrough uses the synthetic catalog, illustrative dish photos, and in-memory state. QR entry, staff sign-in, voice, and bill settlement are simulated. Use the [proposed ordering exchanges](contracts/ordering-examples.json) for API integration.

To run both services directly, use Python 3.12 and uv in one terminal (`cd api`, `uv sync --locked`, `uv run uvicorn fooda.main:app --reload`) and `cd web`, `npm ci`, `npm run dev` in another. Stop Compose before using port 5173 directly.

## SMS sign-in integration

The no-key demo uses Simon Tennessee and the displayed test code. The separate SMS UI can be enabled in the web process with `VITE_DINER_SIGN_IN=sms` once the backend endpoints are available. SMS mode hides the test code and demo admin switch. Provider credentials belong on the server.

The frontend currently targets these proposed same-origin endpoints. Review them with the backend developer before implementing the contract:

- `POST /api/diner/auth/request-code` with `phone` in international format and `table_id`. Return 204 when the provider accepts the send.
- `POST /api/diner/auth/verify-code` with `phone`, `code`, and `table_id`. Return 204 and set a visit-scoped session cookie after provider verification.
- `POST /api/diner/auth/sign-out`. Revoke the session and return 204.

Before enabling SMS mode for real diners, the backend must validate the active visit separately from the table label, rate-limit sends and verification, use an HttpOnly session cookie with production security settings, and enforce that session on real diner operations. The current walkthrough stores visit actions in browser memory.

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
