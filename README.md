# Visual Narrator for Lecture Videos

**An AI audio describer for blind and low-vision students, voiced by [Gradium](https://gradium.ai).**
Built for the Gradium × TensorTonic Voice Challenge.

Lecturers say *"as you can see from this graph…"* and never say what the graph shows. A blind student hears nothing during the most important part of the lesson. Screen readers cannot see inside a video, and human audio description is expensive and almost never made for lecture videos.

Visual Narrator watches a lecture, finds the moments that depend on a graph, **pauses the video and explains the graph aloud** in a Gradium narrator voice, then **answers spoken follow-up questions** about it.

### Lectures used
| Clip | Source | Part used |
|---|---|---|
| **roses** | [MIT OCW 14.01 Principles of Microeconomics, Fall 2023 — Lecture 1](https://ocw.mit.edu/courses/14-01-principles-of-microeconomics-fall-2023/resources/lec-1-introduction-to-principles-of-microeconomics-and-supply-demand/) | 15:06 – 16:36 |
| **wages** | [MIT OCW 14.310x Data Analysis for Social Scientists, Spring 2023 — Lecture 23](https://ocw.mit.edu/courses/14-310x-data-analysis-for-social-scientists-spring-2023/14310x-lecture-23_360p_16_9.mp4) | from 38:52 |
| **syn_coffee**, **supply_shift** | Synthetic lectures drawn in the notebook (every number known) | — |

MIT OpenCourseWare content is licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

## Demo

[![Slide titled Market for Roses: a supply and a demand curve crossing at 3 dollars and 600 roses](ui/media/roses-graph.jpg)](demo/roses.mp4)

Click a clip to open or download it.

| Narrated clip | Lecture | Length |
|---|---|---|
| [`roses`](demo/roses.mp4) | MIT 14.01, Lecture 1 (Jonathan Gruber): supply and demand for roses | 2:26 |
| [`wages`](demo/wages.mp4) | MIT 14.310x, Lecture 23 (Esther Duflo): a hard-to-read 3D bar chart of wage changes | 2:32 |
| [`supply_shift`](demo/supply_shift.mp4) | Synthetic: market for wheat, supply shifts left after a frost. The second description covers only the change | 1:32 |
| [`syn_coffee`](demo/syn_coffee.mp4) | Synthetic: market for coffee, supply shifts right after a great harvest | 1:44 |

Listen for: a short AI introduction → the teacher → the video freezes on the graph → a soft two-note chime → the AI narrator describes the graph → the lecture continues.

## What makes it different

| | |
|---|---|
| **Guards every number** | A number guard drops any sentence with a number that the vision model did not read off the slide and the teacher did not say. Four clips are scored against answer keys. |
| **Never talks over the teacher** | Pause mode (extended audio description, WCAG 1.2.7): the video freezes while the narrator speaks, at a pause in the teacher's speech when there is one. |
| **A chime marks the narrator** | A soft two-note chime before every description, so a blind listener always knows the AI narrator, not the teacher, is speaking. |
| **Describes only what changed** | When a curve moves (a supply shift), it narrates the change, not the whole graph again. |
| **Checks its own voice** | Descriptions go back through Gradium speech-to-text to check that the numbers were spoken correctly. The upload app checks every description; the notebook checks the first graph and every scored one. |
| **Talks back** | Student question (typed in the notebook, voiced by Gradium) → Gradium STT → answer from the graph → Gradium TTS. It says so when the graph cannot answer. |
| **A designed narrator** | Two narrator voices created with Gradium voice design; the narrator is matched to the teacher's voice, male or female. |
| **An accessible video file** | The output MP4 has a chapter per graph, the descriptions as a text track for screen readers and braille displays, and an AI disclosure in its metadata. |

## How it works

1. **Load a clip** (cut from a lecture's video link or an uploaded file with ffmpeg).
2. **Transcribe the teacher** with Gradium STT; find cue phrases ("as you can see") and real pauses.
3. **Find visual moments**: a new picture counts when more than 2% of the pixels change and the picture then holds still for 2 s.
4. **Read the graph** with Gemini (frame + what the teacher said) → chart type, axes, curves, values with confidence. A changed graph is described as the change only. If a Gemini model is busy or out of quota, the next one is tried (see [Run it](#run-it)).
5. **Number guard**: drop any sentence with a number that was not read off the slide or said by the teacher.
6. **Speak** with a Gradium designed voice (every number and symbol is written as words first), then **self-check** with Gradium STT.
7. **Build the narrated video**: freeze at a pause once the teacher has finished with the graph, chime, narrate, resume. Export MP4, WAV, WebVTT descriptions and an accessible MP4 with chapters.
8. **Talk-back** (notebook only): student questions answered aloud from the graph's data and the teacher's words. Questions about your own lecture go to the first narrated graph, not to board text.
9. **Score** (clips with an answer key): a fact judge, which is an AI model, marks each fact of the answer key as stated, wrong or missing. It must quote the narration, and code checks that the quote is really there.

## Gradium features used

| Feature | What for |
|---|---|
| Text-to-speech | The narrator, talk-back answers, the synthetic "teachers" |
| Speech-to-text (streaming) | Transcribing the teacher, self-checking the narrator, hearing student questions |
| **Voice design** | Designing the narrator voices from a text description |
| **Pronunciation dictionary** | Finding: dictionary vs `rewrite_rules` vs our own normaliser |
| **Keyword boosting** | Finding: boosting lecture terms fixed real mishearings |
| `rewrite_rules` | Finding: Gradium's text normalisation vs our own |
| **Watermark detection** | The AI marker survives our video export |

## Results

4 clips: 2 real MIT lectures, 2 synthetic lectures (drawn with matplotlib, voiced by a Gradium "teacher") with exact answer keys.

| Measure | Result |
|---|---|
| Graph moments found | 6 / 6 |
| Facts spoken correctly (as heard back by STT, marked by the fact judge) | 38 / 38 (`roses` 7/7, `wages` 6/6, `supply_shift` 12/12, `syn_coffee` 13/13) |
| Invented numbers in the final narration | 0 |
| Overlap with the teacher's speech | 0 s on every clip |
| Word error rate of the spoken narration | 0–3 % |
| Talk-back questions answered correctly | 16 / 18 (`roses` 3/4, `wages` 4/4, `supply_shift` 5/5, `syn_coffee` 4/5) |

Because of daily free quotas, this run was read and judged mostly by the small models `gemini-3.5-flash-lite` and `gemini-3.1-flash-lite`.

The two talk-back misses: on `roses`, "How many roses were sold last year?" was answered with the graph's equilibrium quantity instead of saying it is not shown. On `syn_coffee`, the answer to "What changed in the new graph?" lost its first sentence to the number guard.

The fact scores for each clip are in [`scores/`](scores/).

## Findings: where Gradium's voice worked and where it failed

| # | Finding | Session ID |
|---|---|---|
| 1 | **Keyword boosting fixes real lecture mishearings.** Without boosting, STT wrote "the price of *rose* is low/high" (the professor said "roses"), on two runs. With `keywords` boost 3 both were correct and nothing was inserted wrongly; boost 6 gave no further gain. WER 10.1% → 9.4%. | VUltbotDygg |
| 2 | **"1,000" came back wrong.** "The number of roses from 0 to 1,000" was heard back as "from 0 to 10,000". Writing "one thousand" fixed it, so numbers are now spoken as words. | _wKGHl8Rx-A |
| 3 | **Greek letters are misread; a pronunciation dictionary fixes them.** "The angle θ is 45° and π is about 3.14" was heard as "The angle *thuff*… and *pH* is about 3.14". Mean WER over 4 symbol sentences: raw 7%, `rewrite_rules` 5%, our normaliser 2%, Gradium pronunciation dictionary 2%. | Da7CeBWm0-Y, 4FURq7YltQo |

## Run it

You need a [Gradium](https://gradium.ai) API key and a Gemini API key. The notebook and the app send the lecture's audio and still pictures to both services and use your credits. The pinned packages install on Python 3.10; ffmpeg comes with them.

```
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and fill in the keys. Never commit `.env` or put keys in code.

| Variable | Needed | What for |
|---|---|---|
| `GRADIUM_API_KEY` | yes | Speech-to-text and the voices |
| `GEMINI_API_KEY` | yes | Reading graphs, answering questions, judging facts |
| `GEMINI_MODEL` | no | The Gemini model to try first |
| `OPENROUTER_API_KEY` | no | Last backup when no Gemini model answers (not for the step that listens to the teacher's voice) |

After `GEMINI_MODEL`, the order is `gemini-3.6-flash`, `gemini-3.8-flash`, `gemini-3.7-flash`, `gemini-3.5-flash`, `gemini-3.5-flash-lite`, `gemini-3.1-flash-lite`, then OpenRouter. Models your key cannot use are skipped.

### The notebook

[`gradium-voice-challenge (10).ipynb`](<gradium-voice-challenge (10).ipynb>) runs on the TensorTonic hosted notebook or in your own Jupyter.

1. Give it the keys as environment variables. **The notebook does not read `.env` itself.**
   - On TensorTonic: add them in the notebook's key tab.
   - On your computer: start Jupyter from the repo folder with the keys loaded from `.env`:
     ```
     pip install jupyterlab
     python -m dotenv run -- python -m jupyter lab
     ```
2. In CELL 1, choose a clip:
   - `roses`, `supply_shift` or `syn_coffee`: set `CLIP_ID`.
   - `wages`: set `CLIP_ID`, and also change `VIDEO_URL` and `CLIP_START` to the values in the comment below them.
   - Your own lecture: fill in the **TRY IT ON YOUR OWN LECTURE** block with an `.mp4` link or file name and a start time.
3. Run all. Gradium and Gemini results are cached in `cache/`, so re-runs cost almost nothing. The narrated video is saved in `out/<clip>/`.

### The upload app

```
python ui/server.py
```

This opens http://127.0.0.1:8000, where you can upload a video (up to 300 MB) and watch or download the narrated version. It reads the keys from `.env`. It uses the first 90 seconds of the video, narrates one video at a time, and only listens on your own computer. It has no talk-back for your own video.

On a fresh clone the app uses two Gradium library voices. It uses the designed voices once the notebook has created them on your account (CELL 4c, saved in `cache/designed_voices.json`).

### The tests

```
python tests/test_notebook.py
```

They need both keys in `.env`. The fact judge test makes one or two real Gemini requests.

### Two limits you will hit

- **Gemini free tier:** 20 requests per day per model on the flash models we measured. When one model is used up, the next one is tried.
- **Gradium sessions:** the account we used allowed 2 sessions at once, so run one clip at a time.

## Limitations

- English only for now (Gradium itself supports English, French, Spanish, Portuguese, German).
- The vision model is the weakest link: the number guard removes unsupported numbers but cannot add missing facts. It trusts the vision model's reading of the printed values and only checks numbers written as digits. If it removes every sentence, the narrator says the visual could not be described reliably.
- Facts are judged by an AI model, so the scores are strong evidence, not proof. The prompts were also tuned on these four clips, so expect lower scores on new lectures.
- Pause mode adds time to the lecture (about 69% on the `wages` clip), the accepted trade-off of extended audio description.
- Slide-change thresholds were tuned on four clips; two real lecture clips so far, at 360p.

## Licences and credits

| Clip | Source | Licence |
|---|---|---|
| `roses` | MIT OpenCourseWare 14.01 Principles of Microeconomics, Fall 2023, Lecture 1 (Prof. Jonathan Gruber), 15:06–16:36 | CC BY-NC-SA 4.0 |
| `wages` | MIT OpenCourseWare 14.310x Data Analysis for Social Scientists, Spring 2023, Lecture 23 (Prof. Esther Duflo), 38:52–40:22; chart from Ottaviano and Peri (2008) | CC BY-NC-SA 4.0 |
| `syn_coffee`, `supply_shift` | Made in the notebook (matplotlib + Gradium voice) | own work |

The narrated MIT clips are adaptations shared under CC BY-NC-SA 4.0. Graph descriptions are written by an AI vision model (Gemini) and spoken by an AI voice (Gradium).
