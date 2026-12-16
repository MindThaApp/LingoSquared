# Local TTS plan: pre-rendered lesson audio

Status: evaluation and prototype (2026-12-14). No production code has changed.

## Why

Lesson audio is synthesised on demand by `backend/app/services/tts.py`:
Google Cloud TTS for 14 languages, Azure for `fa`, and nothing for `prs`
(the browser voice is used instead). Every `/tts` call goes to the provider.
There is no server-side cache, and calls are capped by the monthly
character budget (`TTSUsage`).

Lesson text is fixed, so almost all of it can be rendered once, offline,
with free local models on the render machine, then served as static files.
Only text that is genuinely dynamic (Endless Practice) still needs a live
voice.

## What gets spoken today

- The frontend posts `{text, language_code, speaking_rate}` to `POST /tts`
  (`frontend/src/api/tts.ts`). The response is `audio/mpeg`, or JSON
  `{use_browser_tts: true, reason}` when the language is unsupported,
  over budget or the provider fails.
- The text comes from target-language `text_blocks` in lesson exercises and
  teach cards, plus `audio_text` in Endless Practice prompts
  (`backend/app/practice/service.py`). Practice gates `listen_*` items on
  `tts_actually_configured()`.
- Realization files already declare `media_assets` (content_key, text,
  voice_hint) and `scripts/audio_manifest.py` aggregates them:
  3,142 entries, 264k characters.
- All unique target-language text in `docs/content/realizations/` adds up
  to about **1.1 M characters** across 13 languages (en 227k, nl 136k,
  prs 115k, fa 101k, fr 83k, hi 77k, ro 72k, pl 68k, es 52k, it 50k,
  de 45k, ru 39k, ar 35k). zh, ja and ko have lexicons but no realization
  sentences yet.

## Models evaluated

Only models whose weights allow commercial use are eligible for the shipped
app. Non-commercial (NC) models are listed for completeness and marked.

| Model | Licence (weights) | Languages we need | Runs on | Notes |
|---|---|---|---|---|
| Piper (VITS, ONNX), per-voice | Varies per voice: CC0, CC-BY, public domain, **some NC or unknown** | ar, de, en, es, fa, fr, it, nl, pl, ro, ru (+hi/ja/ko/zh voices, NC or unknown) | CPU, very fast | Clear but flat, robotic prosody. The only commercial option found for fa (and fa voices reading prs text). |
| Chatterbox Multilingual 0.5B (Resemble) | MIT | ar, de, en, es, fr, hi, it, ja, ko, nl, pl, ru, zh | AMD GPU (ROCm 7.2) or CPU | Natural prosody. No fa, prs or ro. Adds an inaudible PerTh watermark. |
| Qwen3-TTS 1.7B CustomVoice | Apache-2.0 | zh, en, ja, ko, de, fr, ru, es, it | GPU | Installed, render on hold. Native preset voices for zh, ja, ko and en only; other languages borrow one of those voices. Best candidate for zh/ja/ko/ru. |
| Gooya Bozorg v1.5 (= Thomcles/Chatterbox-TTS-Persian-Farsi) | CC BY-NC 4.0 (**NC**) | fa (and prs text) | GPU | Persian fine-tune of Chatterbox. Installed, weights verified against its manifest, render on hold. |
| MOSS-TTS-Nano 100M | Tagged Apache-2.0, but the card says "not yet licensed for redistribution" and no LICENSE file is published | includes fa, ar, ko, ja, zh | CPU/GPU | Watch: the only small multilingual model listing fa. Re-check once a LICENSE file appears. |
| XTTS-v2 / ParsVoice-XTTS | Coqui CPML (**NC**) | many incl. ar, zh, ja, ko; ParsVoice adds fa | GPU | Personal use only. |
| MMS-TTS (Meta) | CC-BY-NC 4.0 (**NC**) | very wide, incl. Persian | CPU | Personal use only. |
| F5-TTS, Fish/OpenAudio, Pocket-TTS Farsi | **NC** | various | GPU | Personal use only. |

Piper voice licences, read from each voice's MODEL_CARD:

| Voice | Licence |
|---|---|
| fa_IR-amir-medium, fa_IR-ganji-medium, fa_IR-reza_ibrahim-medium | CC0 |
| fa_IR-gyro-medium, ar_JO-kareem-medium | "see URL" (unclear, check before use) |
| de_DE-thorsten-high, es_ES-davefx-medium, it_IT-paola-medium, nl_NL-ronnie-medium, pl_PL-gosia-medium, ro_RO-mihai-medium | CC0 |
| en_US-ljspeech-high | public domain |
| fr_FR-siwis-medium | CC-BY 4.0 (credit required) |
| hi_IN-priyamvada-medium, ja_JP-hi_fi_captain-medium, ko_KR-kss-medium | **CC BY-NC-SA (NC)** |
| ru_RU-irina-medium, zh_CN-huayan-medium | unknown (do not ship) |

## Per-language choice

Measured on the render machine, 2026-12-14/16. "CER" is the character error
rate when Whisper large-v3-turbo transcribes the clip back (mean of 5
sentences; 0 is perfect). It measures intelligibility and runaway output,
not naturalness, so listen before choosing. Values over 1.0 mean the model
spoke far more than the text (repeats or babble).

| Lang | Today | Piper (CPU) voice, licence, CER | Chatterbox (MIT), CER | Choice now | Upgrade to test |
|---|---|---|---|---|---|
| en | Google Neural2 | en_US-ljspeech-high, public domain, 0.00 | 0.13 (babble on 2/5) | Piper, or Chatterbox with a retry gate | Qwen3-TTS (Aiden) |
| nl | Google WaveNet | nl_NL-ronnie-medium, CC0, 0.00 | 0.05 | Chatterbox with gate; Piper fallback | - |
| fr | Google Neural2 | fr_FR-siwis-medium, CC-BY 4.0, 0.01 | 0.04 | Chatterbox with gate; Piper fallback (credit) | Qwen3-TTS |
| de | Google Neural2 | de_DE-thorsten-high, CC0, 0.00 | 0.28 (repeats a sentence) | Piper | Qwen3-TTS |
| it | Google Neural2 | it_IT-paola-medium, CC0, 0.04 | 0.01 | Chatterbox with gate | Qwen3-TTS |
| es | Google Neural2 | es_ES-davefx-medium, CC0, 0.00 | 0.00 | Chatterbox with gate | Qwen3-TTS |
| ru | Google WaveNet | ru_RU-irina-medium, licence unknown, 0.00 | 10.9 (endless loop) | **Keep Google** | Qwen3-TTS |
| pl | Google WaveNet | pl_PL-gosia-medium, CC0, 0.00 | 0.12 | Piper | - |
| ro | Google WaveNet | ro_RO-mihai-medium, CC0, 0.00 | not supported | Piper (only option) | - |
| ar | Google WaveNet | ar_JO-kareem-medium, licence "see URL", 0.00 | 0.10 | Chatterbox with gate (check kareem licence for fallback) | - |
| hi | Google Neural2 | hi_IN-priyamvada-medium, **NC**, 0.05 | 0.66 (garbled) | **Keep Google**, or Piper NC while free | - |
| zh | Google WaveNet | zh_CN-huayan-medium, licence unknown, 0.00 | 0.04 (2/5 clips hit a GPU fault) | **Keep Google** until Qwen3 is tested | Qwen3-TTS (Serena) |
| ja | Google Neural2 | ja_JP-hi_fi_captain, **NC**, did not run | 0.44 (babble) | **Keep Google** | Qwen3-TTS (Ono_Anna) |
| ko | Google Neural2 | ko_KR-kss-medium, **NC**, 0.00 | 0.00 | Chatterbox with gate | Qwen3-TTS (Sohee) |
| fa | Azure DilaraNeural | fa_IR-ganji-medium, CC0, 0.01 (amir 0.14, reza_ibrahim 0.12) | not supported | Piper ganji vs Azure: decide by listening | Gooya (**NC**) |
| prs | browser voice | fa_IR-ganji-medium, CC0, 0.20 (Iranian accent) | not supported | Piper ganji: first real voice for Dari | Gooya (**NC**) |

zh, ja and ko scores use stand-in A1 sentences (see Gaps). For prs, Whisper
only knows Iranian Persian, so part of its higher CER is spelling, not
pronunciation.

"With gate" means every rendered clip is transcribed by Whisper and
re-rendered with a new seed (up to 3 times) when CER is above 0.10. If it
still fails, fall back to the Piper voice for that one clip. Chatterbox's
main failure is babbling or repeating after short sentences with its
default voice, and a gate catches that reliably.

Not rendered yet: Qwen3-TTS 1.7B (Apache-2.0) and Gooya (CC BY-NC) are
installed but their renders are on hold. GPU jobs next to the shared language-model
server coincided with amdgpu hangs on 14-15/12, so GPU TTS runs only in an
agreed daytime window, one model under 20 GB at a time.

### Non-commercial voices

LingoSquared is free, with no ads, premium tier or sponsorship (owner,
2026-12-14). On that basis non-commercial (NC) voices may be used, under
these conditions:

- Commercially licensed models stay the default. NC is used only where it
  clearly sounds better (today: Gooya for fa/prs if it wins the listening
  test, and Piper hi as an option).
- If the app ever adds ads, a paid tier or sponsorship, every NC-rendered
  file must be re-rendered with a permissive model first. The manifest
  records the engine per file, so this is a filtered re-render.
- Some people read "non-commercial" strictly, even for free apps
  published by a company that sells other apps. While the app stays free,
  the risk is low, but it is not zero.
- CC BY and CC BY-NC require attribution. Add a credit line in the app's
  About/Credits screen for every voice used. For example: "Persian voice:
  Chatterbox-TTS-Persian-Farsi by Thomcles (CC BY-NC 4.0), based on
  Chatterbox by Resemble AI (MIT)"; "French voice: Piper fr_FR-siwis
  (SIWIS dataset, CC BY 4.0)". CC0 and public-domain voices need no
  credit, but listing them is good practice.

## Pre-render pipeline

1. **Extract.** A script walks `docs/content/realizations/**` and collects
   every target-language string that the app can speak: `text_blocks` and
   teach-card text whose language matches the file's target language, plus
   declared `media_assets`. The output is a list of `(language, text)` pairs.
2. **Normalise and key.** Text is normalised the same way `tts.py` will
   look it up: Unicode NFC, trimmed, inner whitespace collapsed.
   `key = sha256(language + "\n" + normalised_text)` as hex. The voice is
   *not* part of the key, so the app never needs to know which model made
   a file.
3. **Render** on the render machine, at speaking rate 1.0 only. The
   frontend already applies slower speeds client-side with
   `HTMLMediaElement.playbackRate` (pitch is preserved by default), so no
   per-rate variants are needed. Output: mono MP3, 48–64 kbit/s, loudness-
   normalised to about -16 LUFS so all voices sit at the same level.
4. **Manifest.** `tts-manifest.json` maps `key -> {language, engine,
   voice, model_version, bytes, duration_s}`. It is regenerated on every
   run, and unchanged keys are skipped (incremental: only new or edited
   text is rendered).
5. **Store.** Files go to object storage (or the backend's media volume)
   at `tts/<language>/<key[:2]>/<key>.mp3`, uploaded with
   `Cache-Control: public, max-age=31536000, immutable`. Because the key is
   a content hash, an edited sentence gets a new file and old URLs never
   serve stale audio. Estimated size: about 1.1 M characters at roughly
   13 characters per second of speech is about 23 hours of audio, which is
   about 0.6–0.7 GB at 64 kbit/s.
6. **Serve.** nginx or the CDN serves the files directly. The backend
   loads the manifest's key set at startup.

Re-rendering a language with a better model later only replaces files and
the manifest; no app change is needed.

## How `tts.py` would use it

In the `/tts` route, before rate-limit budget reservation:

1. Normalise the text and compute the key.
2. If the key is in the pre-render manifest, return the file (a
   `FileResponse` from the media volume, or a 302 to the CDN URL). This
   costs no provider characters and is not counted against
   `TTSUsage`, though the per-user rate limit still applies.
3. Otherwise fall through to the existing path: Google, Azure for `fa`,
   or `{use_browser_tts: true}`.

`speaking_rate` is ignored for pre-rendered hits because the client applies
`playbackRate`. The one code path in `frontend/src/api/tts.ts` that sends
`speaking_rate` to the server, and skips playbackRate when it does, must
switch to the playbackRate path when the response comes from the
pre-render store. A response header such as `X-TTS-Source: prerendered`
lets the client tell the two apart.

`tts_actually_configured()` stays as it is for Endless Practice, because
that text is generated and will not be in the manifest.

Endless Practice (dynamic text) options, in order of preference:

- Keep Google/Azure for dynamic text only. Volume drops to the small share
  of practice prompts that are not already lesson sentences, which should
  stay well inside the free tier.
- For `fa`/`prs` (and `ro` if wanted), run Piper on the backend itself. The
  voices are about 60 MB each and render at hundreds of characters per
  second on one CPU core, so on-demand synthesis is cheap. Run them through
  `sherpa-onnx` (Apache-2.0), which loads Piper ONNX voices, to avoid the
  GPL licence of the current `piper-tts` package inside the backend image.
  This would also give `prs` a real voice for practice for the first time.

## Rendering time estimate

Course text: about 1.1 M unique characters (13 languages with
realizations), about 23 hours of audio.

| Engine | Measured speed | Full course |
|---|---|---|
| Piper, CPU | 90-735 chars/s per core (zh/ko slowest, it/es fastest) | about 70 min on one core; under 5 min across 16+ cores |
| Chatterbox, GPU (ROCm 7.2, shared with the language-model server, fused Triton kernels off) | about 1.7 chars/s, 5-6x slower than real time | about 117 GPU-hours for the 0.81 M characters it covers, plus about 20% for gate retries |
| Qwen3-TTS 1.7B | not measured yet (on hold) | - |
| Whisper gate, CPU | about 1 clip/s | about 3-4 h for all clips (can run on the GPU when allowed) |

Chatterbox's speed is the main cost. Batching several sentences per call,
re-enabling the Triton kernels once the ROCm build is fixed, and running
only on an idle GPU should each help, but none of that is proven yet. A
realistic first pass is Piper for everything (minutes), then replacing
languages one at a time with a better model as the listening tests
approve them. Because files are keyed by text, replacing a language is a
re-render plus manifest swap.

zh, ja and ko add their own text once those realizations exist. At the
same per-character rates that is roughly another 10-15% of the total.

## Gaps and open questions

- **prs (Dari):** no open model has a Dari voice. The Iranian Persian (fa)
  voices read Dari text intelligibly, but with an Iranian accent and
  Iranian vowel quality. Recommended: use the fa voice for prs now, labelled
  in the UI as Persian pronunciation, and record a native Dari speaker for
  the A1 `media_assets` set (248 entries, 23k characters) as the long-term
  fix.
- **fa:** Piper's CC0 voices are understandable but noticeably synthetic
  next to Azure's neural voice. Listen to the samples before dropping Azure.
- **ro:** only Piper (CC0) covers Romanian; Chatterbox and Qwen3-TTS do not.
- **zh/ja/ko:** samples use stand-in A1 sentences, because those courses
  have no realization sentences yet.
- **Speaker identity:** Chatterbox uses its built-in default voice. A
  per-language reference voice (licensed or self-recorded) would make each
  course sound consistent and native. Never clone a real person's voice
  without their written consent.

## Samples

Rendered samples are in `artifacts/tts-samples/<lang>/` (not committed).
File names: `NN_piper_<voice>.mp3` and `NN_chatterbox.mp3`, where `NN` is
the sentence number in `artifacts/tts-samples/sentences.json`.
Per-clip Whisper transcripts are in `artifacts/tts-samples/asr_check.json`.
No Google samples were rendered (that would be a paid call), so compare
them with the live app's voice for the same sentence.
