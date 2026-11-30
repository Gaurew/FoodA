# Select the hosted voice stack using a bilingual test

**Status:** Accepted selection method in Q5, Q9, and Q17. Provider choice pending.

Compare a modular STT → LLM → TTS setup with an integrated voice model, using the same English and Hinglish inputs. A modular setup can isolate transcription and interpretation errors. Integrated voice may reduce time to the first spoken response. Either option must preserve explicit mic activation, transcript correction, scoped tools, and the same backend operations.

Terminal experiments can narrow the candidates. A phone browser is required for the final decision. Record measured results, chosen framework and model identifiers, and the fallback in the [evaluation plan](../evaluation.md#ai-and-voice-quality) before committing to the hosted adapter.

## Browser rehearsal on November 30, 2026

The configured pipeline used Saaras v4 REST with automatic detection and codemix, Sarvam 105B with medium reasoning, and Bulbul v4 Flash. Ten synthetic turns in English and Hinglish resolved to the intended price, draft choice, correction, recommendation, conversation reply, or staff handoff. Three clips with added synthetic chatter preserved the two price questions and one draft selection. The quiet replay took a median 1.55 s and a maximum 2.76 s from starting the provider calls to receiving audio. The chatter replay took a median 1.69 s and a maximum 2.74 s. These timings exclude browser endpointing and playback.

Earlier short synthetic English clips were mistranscribed, including “Two Sukuna” as “to soup.” Removing keyterms, replacing them with dish names, and supplying an English language hint each failed to recover the two problematic clips. A separate six-turn text comparison on the same connection scored 6/6 for Sarvam 105B at medium and low reasoning, with medians of 0.52 s and 0.54 s respectively. The dialogue variant scored 5/6 at 0.23 s median and offered a drink during unrelated conversation. Keep the current model for the browser rehearsal. Phone microphone and speaker behavior and a duplex comparison remain open.

## Browser category and cart replay

Compared three configurations on the same six English and Hinglish text turns covering non-veg, beverages, a prawn add-on price, a portion follow-up, and an unclear fragment. Sarvam 105B medium took 0.63 s median and missed the price. Sarvam 105B high took 1.80 s median and returned the price without the dish name. DeepSeek V4.1 Flash 1017 high took 1.10 s median and returned both the named ₹50 add-on and the correct named portion. Its non-veg reply also included a purchase nudge, which prompted a regression test and reply filter update. These times cover reply generation and exclude recognition and synthesis.

The Compose browser rehearsal uses DeepSeek V4.1 Flash 1017 high. A deployed Chromium replay compared Sukuna and Naruto and opened the review cart with both items. Cart changes are validated by application rules. Saaras v4 and Bulbul v4 Flash remain the recognition and synthesis adapters. The console retains its configured model. Physical phone and duplex checks remain open. [Sarvam model configuration](https://docs.sarvam.ai/api/token-factory/models/deepseek-v4.1-flash-1017)
