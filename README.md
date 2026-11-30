# FoodA

FoodA is a planned voice-first dining prototype for independent restaurants and cafés in India. A guest scans a table QR, describes what they feel like eating, reviews the suggested dishes, and places an order that restaurant staff can acknowledge. With consent, dish feedback from that visit can help a later diner decide.

The local stack serves the clickable diner and staff walkthrough with a labeled demo menu from SQLite. See the [current milestone](docs/progress.md) for feature and verification status.

## Deploy the hosted walkthrough on Railway

The repository-root `Dockerfile` builds the production Vite site and serves it from the FastAPI process at one origin. Deploy one Railway service from this repository with the root directory `/` and the detected root Dockerfile. Add a persistent Railway volume mounted at `/data` and set `SARVAM_API_KEY` in the service's Variables tab. Railway supplies `PORT`; the container listens on it. In Settings → Public Networking, generate a domain. Check `/api/health` for `{"status":"ok"}` and `/api/demo/voice` for `{"enabled":true}`, then open `/?table=table_1` on a phone and try a spoken menu question. Keep the key in Railway variables, never in Git or browser build variables.

This is a public rehearsal: diner visits, orders, staff actions, and reviews still live in browser memory, and the staff view is a preview without production sign-in. The volume preserves the SQLite demo catalog. Do not use this deployment for real restaurant operations. The existing Vercel deployment built with `--mode mock` remains a static fallback until its domain is moved or redirected to the Railway service.

## Start the local stack

With Docker and Docker Compose running, use the repository root:

```sh
docker compose up --build
```

Open [the Table 1 demo link](http://localhost:5173/?table=table_1) and tap **Start dining** to enter as a guest. The menu comes from the API. The visit, orders, staff actions, and reviews are simulated in browser memory and reset on reload. The same origin serves [API docs](http://localhost:5173/api/docs) and [health](http://localhost:5173/api/health). No API credentials are required. SQLite uses the Compose volume `fooda-data`. The first boot seeds the [Izipizi Street catalog](contracts/izipizi-catalog.json). Upgrading an older volume replaces its previous demo catalog automatically.

### Izipizi Street menu

The guest preview and standalone mock use the Izipizi Street menu for Kalyani Nagar, Pune. The [catalog file](contracts/izipizi-catalog.json) supplies the mock menu, the voice console menu, and the seed for new databases. The [source notes](docs/izipizi-menu-sources.md) link to the published pages and record the import date. Availability is unknown, and entries without a listed price show “Ask staff.”

The voice console startup output should say `FoodA menu: Izipizi Street`. Try asking “How much is the Tori Paitan Ramen?” or “Tom Yum Soup mein prawns add karne ka kitna hai?”

## Frontend development

Use Node 22.12 or newer. From the repository root:

```sh
cd web
npm ci
npm run dev:mock -- --port 5174
```

Open [the Table 1 mock preview](http://localhost:5174/?table=table_1) and tap **Start dining**. Try the guided conversation or search the food and drinks menu. To rehearse a special request, add Tori Paitan Ramen, choose **Edit request**, and enter “Can you make it mild?” to send a note for staff review. Use **Profile → Switch to staff preview** in the same tab to update the order, handle table tasks, and send the bill. **Pay with staff** requests a server and lets the diner confirm after dispatch. **Simulate payment** waits for admin confirmation. After staff mark every order served, **Get the bill** opens Chulbuly’s optional dish review. Guests can share feedback before or after simulated payment. The bill total appears on the separate **Bill** screen once staff send it.

To open the mock on a phone, connect both devices to the same trusted Wi-Fi network. Run `npm run dev:mock -- --host 0.0.0.0 --port 5174` in `web/` and open the Vite Network URL on the phone with `?table=table_1` appended.

The walkthrough uses illustrative dish photos and in-memory visit state. Table links select a labeled demo table. In mock mode and without a Sarvam key, Chulbuly answers typed questions with local menu matching. The sample microphone control loads an editable example. QR redemption, staff sign-in, and bill settlement are simulated. Use the [proposed ordering exchanges](contracts/ordering-examples.json) for API integration.

To run both services directly, use Python 3.12 and uv in one terminal (`cd api`, `uv sync --locked`, `uv run uvicorn fooda.main:app --reload`) and `cd web`, `npm ci`, `npm run dev` in another. Stop Compose before using port 5173 directly.

## Browser voice rehearsal

Evaluators can open the preview sidebar and use **Sarvam API key → Save & refresh** to enable hosted voice with their own key. On phones, open with `?table=table_1&preview=1` to reveal the preview controls. The key is kept in server memory for up to eight hours, scoped to the browser, and cleared by **Remove key** or a backend restart. Use HTTPS for a public preview. A public evaluator instance can leave `SARVAM_API_KEY` empty.

Set `SARVAM_API_KEY` in the root `.env` and run `docker compose up --build` from the repository root. If running the API directly from `api/`, start it with `uv run --locked --env-file ../.env uvicorn fooda.main:app --reload`. The web app uses the same-origin API and the server holds the key. Leave `FOODA_SARVAM_TTS_SPEAKER` blank for Simran in English, Hindi, and Hinglish.

Open [Table 1](http://localhost:5173/?table=table_1), choose **Start dining**, then tap **Ask Chulbuly**. Chulbuly opens in Hinglish, names the restaurant, and follows the diner’s language on later turns. Opening the craving panel starts the voice conversation. Allow microphone access when the browser asks. Speak when you’re ready, including during the greeting. The panel shows listening status while you speak. Ask “What were we thinking of ordering?” for a recap of the discussion, cart, and submitted orders. Speak during a reply to stop playback and ask a follow-up. Tap the microphone again to stop, or use **Type instead** to switch to typing. Correct a transcript by saying or typing a follow-up. Try “Sukuna ki price kitni hai?”, “Two Sukuna”, then “Actually, make that three.” Clear choices and corrections update **Review cart** as you speak. Say “Add these” to put the dishes just shown in your cart and review them. Say “Let’s place this order” to open your existing cart or add the dishes just shown if your cart is empty. In **Review cart**, you can edit or dictate a request before tapping **Place order**. The aggregate appears in the bill flow.

On wider screens, use the left panel to switch between Phone, iPad, and Website previews within the same table visit. Narrow screens show the walkthrough full-width. Add `preview=1` to show the switcher there as well.

Recording requires localhost or an HTTPS origin and browser microphone permission. This local rehearsal sends the short recording, menu context, recent dialogue, and reply text to Sarvam for recognition, chat, and synthesis. Tap the mic to stop capture. FoodA keeps audio request-scoped. The browser cart is the in-memory rehearsal cart, and Izipizi’s published menu snapshot has unverified current stock. Public guest access and durable ordering use the later B1 work package.

To watch the API’s voice outcomes while testing, run this from the repository root. The events show whether speech was recognized, a turn stayed silent, or reply audio was ready. The transcript and audio are excluded from these logs.

```sh
docker compose logs -f api | rg 'voice\.'
```

## SMS sign-in integration

The no-key demo starts as a guest with no sign-in. The separate SMS UI can be enabled in the web process with `VITE_DINER_SIGN_IN=sms` once the backend endpoints are available. SMS mode hides the demo admin switch. Provider credentials belong on the server.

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
FOODA_VOICE_LANGUAGE=en-IN uv run --locked --extra voice --env-file ../.env python -m fooda.voice_smoke console --text
FOODA_VOICE_LANGUAGE=hinglish uv run --locked --extra voice --env-file ../.env python -m fooda.voice_smoke console --text
```

Run one command at a time. In English, ask “Can you tell me the price of the chicken ramen on the menu, please?” and check for ₹645. In Hinglish, ask “Tom Yum Soup mein prawns add karne ka kitna hai?” and check for an extra ₹50.

One `SARVAM_API_KEY` covers transcription, chat, and speech. With `FOODA_VOICE_LANGUAGE=auto`, the console speaks a Hinglish welcome naming the restaurant, then chooses a reply profile from the first meaningful turn. Start with an order or a menu question. A greeting like “hi” leaves the choice open. The console then keeps that language and speaker for the session. Pin `en-IN`, `hi-IN`, `hinglish`, or `rajasthani` to hear a spoken welcome in the same voice as the replies. A blank `FOODA_SARVAM_TTS_SPEAKER` uses the [voice catalog](api/fooda/voice_languages.py), and an explicit speaker overrides it. [Sarvam voice catalog](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/voices)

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
