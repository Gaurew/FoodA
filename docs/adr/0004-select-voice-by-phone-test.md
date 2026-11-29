# Select the hosted voice stack using a bilingual test

**Status:** Accepted selection method in Q5, Q9, and Q17. Provider choice pending.

Compare a modular STT → LLM → TTS setup with an integrated voice model, using the same English and Hinglish inputs. A modular setup can isolate transcription and interpretation errors. Integrated voice may reduce time to the first spoken response. Either option must preserve explicit mic activation, transcript correction, scoped tools, and the same backend operations.

Terminal experiments can narrow the candidates. A phone browser is required for the final decision. Record measured results, chosen framework and model identifiers, and the fallback in the [evaluation plan](../evaluation.md#ai-and-voice-quality) before committing to the hosted adapter.
