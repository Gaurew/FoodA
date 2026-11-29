# FoodA

FoodA is a planned voice-first dining prototype for independent restaurants and cafés in India. A guest scans a table QR, describes what they feel like eating, reviews the suggested dishes, and places an order that restaurant staff can acknowledge. With consent, dish feedback from that visit can help a later diner decide.

The local stack serves the clickable diner and staff walkthrough with a labeled demo menu from SQLite. See the [current milestone](docs/progress.md) for feature and verification status.

## Start the local stack

With Docker and Docker Compose running, use the repository root:

```sh
docker compose up --build
```

Open [the Table 1 demo link](http://localhost:5173/?table=table_1) and use code `123456` to sign in as Simon Tennessee. The menu comes from the API. The visit, orders, staff actions, and reviews are simulated in browser memory and reset on reload. The same origin serves [API docs](http://localhost:5173/api/docs) and [health](http://localhost:5173/api/health). No API credentials are required. SQLite uses the Compose volume `fooda-data`. The first boot populates the [synthetic catalog](contracts/demo-catalog.json).

### Izipizi Street menu

Open the [Izipizi Street preview](http://localhost:5173/?catalog=izipizi) for the Kalyani Nagar, Pune menu, or use the same query in the mock preview. Edit the [catalog file](contracts/izipizi-catalog.json) to change menu entries. The [source notes](docs/izipizi-menu-sources.md) link to the published pages and record the import date. Availability is unknown, and entries without a listed price show “Ask staff.”

For the voice console, edit the existing catalog line in `.env` to `FOODA_CATALOG=izipizi` and restart it. The startup output should say `FoodA menu: Izipizi Street`. Try asking “How much is the Tori Paitan Ramen?” or “Tom Yum Soup mein prawns add karne ka kitna hai?”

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

For an Izipizi test, choose one language for the session:

```sh
FOODA_CATALOG=izipizi FOODA_VOICE_LANGUAGE=en-IN uv run --locked --extra voice --env-file ../.env python -m fooda.voice_smoke console --text
FOODA_CATALOG=izipizi FOODA_VOICE_LANGUAGE=hinglish uv run --locked --extra voice --env-file ../.env python -m fooda.voice_smoke console --text
```

Run one command at a time. In English, ask “Can you tell me the price of the chicken ramen on the menu, please?” and check for ₹645. In Hinglish, ask “Tom Yum Soup mein prawns add karne ka kitna hai?” and check for an extra ₹50.

For the fictional demo catalog, set `FOODA_CATALOG=demo` and use these turns:

- **English:** “I'd like two chicken ramen. Make one of the two bowls mild.” Then “Actually, make that three.”
- **Hinglish:** “Do chicken ramen chahiye. Dono mein se ek bowl mild rakhna.” Then “Actually, teen kar do.”

Start a fresh console for each language. Check the displayed transcript and listen for three bowls total, two regular and one mild.

One `SARVAM_API_KEY` covers transcription, chat, and speech. With `FOODA_VOICE_LANGUAGE=auto`, the console shows a text welcome and chooses its speaker before the first spoken reply. Start with an order or a menu question. A greeting like “hi” leaves the choice open. The console then keeps that language and speaker for the session. Pin `en-IN`, `hi-IN`, `hinglish`, or `rajasthani` to hear a spoken welcome in the same voice as the replies. A blank `FOODA_SARVAM_TTS_SPEAKER` uses the [voice catalog](api/fooda/voice_languages.py), and an explicit speaker overrides it. [Sarvam voice catalog](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/voices)

Edit the [voice prompt](api/fooda/voice_prompt.py) to change how the assistant speaks, asks questions, and reads orders back. The [research note](docs/voice-prompt-research.md) explains the choices and links to the source guides.

Use the [voice tuning guide](docs/voice-tuning.md) to look up every setting and see what to change for cutoffs, slow replies, interruptions, or misheard dish names. Restart the console after changing settings. Use synthetic utterances for this test. [FoodA evaluation plan](docs/evaluation.md#ai-and-voice-quality)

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
