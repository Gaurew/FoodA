# Tune the FoodA voice console

LiveKit runs the conversation. Silero listens for the start and end of speech. Sarvam Saaras turns audio into text, the Sarvam chat model writes a reply using FoodA’s prompt and menu, and Sarvam Bulbul turns that reply into audio.

## Which setting to change first

Edit the root `.env` using [the example file](../.env.example) as a reference. Change one line, restart the console, and use the same words and mic position to hear the difference. The values below are starting points for your own A/B test.

| What you notice | First thing to try |
| --- | --- |
| It replies before you finish speaking | Raise `FOODA_VOICE_PAUSE_SECONDS` from `0.9` in small steps if you need longer pauses. Say “Two … Tori Paitan Ramen” with a deliberate pause. Check whether both parts stay in the same turn. |
| It waits too long after you finish | Check whether your launch command or .env sets a longer pause. Repeat the same test with a deliberate pause before the dish name so you can detect a new cutoff. If the transcript appears promptly but the reply still takes time, check reply generation and speech buffering separately. |
| It keeps talking through your correction | Lower `FOODA_VOICE_INTERRUPT_SECONDS` from `0.30` to `0.25`. While it reads an order back, say “Actually, make that three.” |
| A cough or nearby conversation stops its reply | Raise the interrupt setting to `0.40`. Try a brief sound and then a deliberate correction to see what still interrupts. |
| The voice starts on time but talks too fast | Lower `FOODA_VOICE_PACE` from `0.98` to `0.90`. If it feels too slow, try `1.05`. |
| It mishears a dish name or misses the first word | Look at the transcript. If audio picks up late or clips the start, inspect speech detection. If the whole phrase is captured but the spelling is wrong, try a pinned language or adjust Saaras keyterms. |
| The transcript is right but it picks a dish you never asked for | Type the exact same request in text mode. Check the menu, aliases, [voice prompt](../api/fooda/voice_prompt.py), and [turn rules](../api/fooda/voice_turns.py). The chat model sees text in both cases, so this isolates the reply behavior from transcription. |
| It speaks in the wrong language or sounds like the wrong person | Pin `FOODA_VOICE_LANGUAGE` to `en-IN`, `hinglish`, or another [profile](../api/fooda/voice_languages.py). Leave the speaker blank to hear that profile’s voice, or set an explicit compatible speaker ID. |

If you’re timing a reply, note when you finish the sentence, when the final transcript appears, and when you hear the first audio. Check whether the transcript itself is correct before judging the answer. Use [the console startup command](../README.md#hosted-voice-smoke-test) and press **Ctrl+T** to switch between text and audio.

FoodA looks up at most six matching menu entries in Python before asking the chat model to reply. Names, aliases, recent turns, menu categories and ingredient highlights guide the lookup. If a dish comes back under the wrong name, start with the catalog’s aliases or the [menu lookup](../api/fooda/voice_menu.py). This lookup uses the existing menu data and makes no additional provider call.

## Every voice setting in `.env`

| Setting | FoodA default | What you control |
| --- | --- | --- |
| `SARVAM_API_KEY` | Set locally | One credential for Saaras, the Sarvam chat model, and Bulbul. |
| `FOODA_CATALOG` | `demo` | Which menu the console reads. Use `izipizi` for the Pune menu snapshot. The catalog supplies names, aliases, prices, ingredients, and available modifier data for the reply. |
| `FOODA_SARVAM_STT_MODEL` | `saaras:v4` | Which recognizer converts your voice to text. It affects what words and dish names FoodA hears. |
| `FOODA_SARVAM_LLM_MODEL` | `sarvam-105b` | Which model interprets the transcript and writes a reply. Compare models on the same typed turns for things like corrections, ambiguity, and menu accuracy. |
| `FOODA_SARVAM_TTS_MODEL` | `bulbul:v4-flash` | Which engine turns the written reply into audio. Check compatible speakers when changing models. |
| `FOODA_VOICE_LANGUAGE` | `auto` | `auto` picks the reply language and voice from the first meaningful turn and keeps them for that session. A “hi” leaves the choice open. A profile code pins the reply language and speaker from startup. |
| `FOODA_SARVAM_TTS_SPEAKER` | Blank | Blank uses the profile voice with Bulbul v4 Flash. For Bulbul v3, FoodA uses `simran` when this is blank. An explicit speaker ID overrides the voice for the session. |
| `FOODA_VOICE_PAUSE_SECONDS` | `0.9` seconds | How much silence normally ends a spoken diner turn. This setting does not end playback. Total time to first audio also depends on the transcript, chat, and speech steps. |
| `FOODA_VOICE_INTERRUPT_SECONDS` | `0.30` seconds | How long detected speech should last before stopping the agent while it speaks. Smaller feels quicker to interrupt and can react more to background noise. |
| `FOODA_VOICE_PACE` | `0.98`× | How fast Bulbul reads the reply. `1.0` is normal speed, and Bulbul v4 Flash accepts `0.5`–`2.0`. |

With Bulbul v4 Flash, English defaults to `simran_en_customer`, Hindi to `simran_hi_assistant`, and Hinglish to `simran_enhi_customer`. Auto mode opens with the Hinglish voice and switches to the chosen profile after the first meaningful turn. The console has spoken greetings for pinned English, Hindi, Hinglish, and Marwari. [FoodA profiles](../api/fooda/voice_languages.py) · [Sarvam voices](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/voices) · [Bulbul pace](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/how-to/adjust-the-speed)

## Numbers and switches in Python

These are set in [`create_session()`](../api/fooda/voice_smoke.py#L51). Edit that function to experiment with them.

| Setting | Current value | What it does |
| --- | --- | --- |
| Silero `min_speech_duration` | `0.08` seconds | Roughly 80 ms of detected speech to start a speech segment. Lower values can pick up very short starts and more brief noises. |
| Silero `min_silence_duration` | `0.40` seconds | How long it takes Silero to mark the speech segment as ended once it detects silence. In LiveKit’s VAD mode, this and the reply pause overlap. Treat the larger of the two as the usual minimum silence, with additional time possible for STT and reply processing. |
| LiveKit `turn_detection` | `"vad"` | Uses detected speech and silence for turn-taking. VAD means voice activity detection. |
| LiveKit `endpointing.min_delay` and `max_delay` | `pause` and `max(2.5, pause)` | The configured minimum and upper delay for endpointing. At the defaults these are 0.9 s and 2.5 s. The current VAD-only path normally uses the minimum. The upper value is used by LiveKit when an optional end-of-turn detector judges the thought may be unfinished. |
| LiveKit interruption `enabled`, `mode`, `min_duration`, `min_words` | `True`, `"vad"`, `0.30` seconds from `.env`, `1` word | Lets the diner talk over the assistant after Saaras recognizes at least one word. |
| LiveKit `resume_false_interruption` | `True` | Allows LiveKit to resume the original reply if a detected interruption yields no recognized speech. The pinned LiveKit version defaults to a 2 s false-interruption timeout. |
| LiveKit preemptive generation | `False` | The chat model starts after the turn is committed. Enabling it can prepare a reply from an earlier transcript and may require discarding and restarting that reply if the diner continues. |
| Saaras STT `language` | `"unknown"` in auto mode | Gives Sarvam a language hint. A pinned profile normally supplies its language code. Pinned Hinglish uses `unknown` for mixed input, and pinned Marwari uses `hi-IN` for recognition and synthesis with Marwari instructions for the reply. |
| Saaras STT `mode` | `"codemix"` | Controls how the transcript is written. A mixed sentence can appear as “दो Tori Paitan Ramen चाहिए”, with English terms in Latin script. This can also affect FoodA’s auto language choice because it examines the transcript’s script. |
| Saaras STT `keyterms` | Eight selected terms with `saaras:v4` | Hints the recognizer toward terms such as “dim sum,” “Tom Yum,” and “soju.” Edit `menu_terms` in `create_session()` to tune these hints. Menu search still checks the full selected catalog. |
| Bulbul TTS `target_language_code` | From the profile | Gives Bulbul pronunciation and reading conventions for things like words and numbers. It is distinct from the speaker ID and the language the chat model writes in. |
| Bulbul TTS `min_buffer_size` | `35` characters | How much reply text Sarvam generally buffers before streaming speech. A smaller buffer can start speech sooner, while a larger one gives synthesis more text to shape a phrase. The pinned plugin accepts 30–200 characters. |

[LiveKit turn tuning](https://docs.livekit.io/agents/logic/turns/tuning/) · [Sarvam transcription modes](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/overview) · [Sarvam keyterms](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/how-to/keyterms) · [LiveKit Sarvam Python reference](https://docs.livekit.io/reference/python/livekit/plugins/sarvam/index.html)

### The rest of the Saaras constructor

FoodA leaves the following optional STT arguments at the plugin or Sarvam defaults. They can be passed to `sarvam.STT(...)` in Python. The speech and silence thresholds here operate at Sarvam’s transcription service. LiveKit and Silero have their own turn-taking settings.

| Argument | What it does |
| --- | --- |
| `high_vad_sensitivity` | Sarvam preset that can close transcription segments sooner. |
| `positive_speech_threshold` | How confident Sarvam has to be that an audio frame is speech. Raising it makes speech onset harder to trigger. |
| `negative_speech_threshold` | Frames below this confidence count as silence. Raising it can make quiet speech count as silence sooner. |
| `min_speech_frames`, `first_turn_min_speech_frames` | Speech-frame counts needed to recognize speech onset in general and at the beginning of the first turn. |
| `negative_frames_count`, `negative_frames_window` | How many quiet frames Sarvam needs inside the rolling frame window to close a transcription segment. Frames are short slices of audio. |
| `start_speech_volume_threshold` | Minimum volume in decibels for speech onset. Quieter input can be ignored when a threshold is set. |
| `interrupt_min_speech_frames` | Speech frames Sarvam needs to detect an interruption on its side. Use the LiveKit interruption setting first for playback behavior in FoodA. |
| `pre_speech_pad_frames` | Keeps a little audio from before detected speech onset to preserve the start of words. |
| `num_initial_ignored_frames` | Skips audio frames at the start of the connection. Increasing it can cut off someone who starts speaking immediately. |
| `flush_signal` | Supports explicitly asking Sarvam to finalize buffered transcription. |
| `sample_rate`, `input_audio_codec` | Input audio settings. The plugin defaults to 16,000 samples per second. The codec describes how the audio bytes are encoded. |
| `with_timestamps` | Asks for word timing in the plugin’s REST path. |
| `prompt` | The plugin documents this for STT translation. The [FoodA voice prompt](../api/fooda/voice_prompt.py) controls the chat reply. |
| `api_key`, `base_url`, `http_session` | Credentials, alternate service URL, and the HTTP client. The plugin reads `SARVAM_API_KEY` when an explicit key is omitted. |

Bulbul also has Python arguments for pitch, loudness, audio sample rate, codec, and a pronunciation dictionary. Pitch changes how high or low the same voice sounds. Loudness changes its output volume. The sample rate and codec change the audio representation. A pronunciation dictionary can tell Bulbul how to say a repeated dish name. FoodA currently uses the plugin defaults for these. [Saaras WebSocket settings](https://docs.sarvam.ai/api/api-guides-tutorials/speech-to-text/streaming-api) · [Bulbul v4 Flash settings](https://docs.sarvam.ai/api/api-guides-tutorials/text-to-speech/best-practices)

## Change what the agent says

- **Greeting and voice.** Edit `GREETINGS` in [`voice_smoke.py`](../api/fooda/voice_smoke.py) and the selected profile’s speaker, script, or language codes in [`voice_languages.py`](../api/fooda/voice_languages.py). The profile’s `cities` field is descriptive.
- **Style and decisions.** Edit `VOICE_PROMPT` and `VOICE_EXAMPLES` in [`voice_prompt.py`](../api/fooda/voice_prompt.py). Use this for shorter replies, how many recommendations to offer, or how to read a correction back.
- **Wait, clarify, and stop guessing.** [`voice_turns.py`](../api/fooda/voice_turns.py) has the recognized wait phrases, quantity-only patterns, and several localized replies. [`llm_node()`](../api/fooda/voice_smoke.py) decides when those rules answer directly. For instance, “one minute, I’m still thinking” stays quiet, and “two bowls” with no previous dish asks which dish.
- **Menu facts.** Edit [the demo catalog](../contracts/demo-catalog.json) or [Izipizi catalog](../contracts/izipizi-catalog.json). Use `aliases` for alternative names a diner might say and `modifiers` for supported choices. Ingredient highlights from the published menu are partial.
