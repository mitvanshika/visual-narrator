# Visual Narrator for Lecture Videos

**An AI audio describer for blind and low-vision students, voiced by [Gradium](https://gradium.ai).**
Built for the Gradium × TensorTonic Voice Challenge.

Lecturers say *"as you can see from this graph…"* and never say what the graph shows. A blind student hears nothing during the most important part of the lesson. Screen readers cannot see inside a video, and human audio description is expensive and almost never made for lecture videos.

Visual Narrator watches a lecture, finds the moments that depend on a graph, **pauses the video and explains the graph aloud** in a Gradium narrator voice, then lets the student **ask follow-up questions by voice**.

### Lectures used
| Clip | Source | Part used |
|---|---|---|
| **roses** | [MIT OCW 14.01 Principles of Microeconomics, Fall 2023 — Lecture 1](https://ocw.mit.edu/courses/14-01-principles-of-microeconomics-fall-2023/resources/lec-1-introduction-to-principles-of-microeconomics-and-supply-demand/) | 15:06 – 16:36 |
| **wages** | [MIT OCW 14.310x Data Analysis for Social Scientists, Spring 2023 — Lecture 23](https://ocw.mit.edu/courses/14-310x-data-analysis-for-social-scientists-spring-2023/14310x-lecture-23_360p_16_9.mp4) | from 38:52 |
| **syn_coffee**, **supply_shift** | Synthetic lectures drawn in the notebook (every number known) | — |

MIT OpenCourseWare content is licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

MIT OpenCourseWare content is licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).

## Demo

Click a clip to open or download it.

| Narrated clip | Lecture | Length |
|---|---|---|
| [`roses`](demo/roses.mp4) | MIT 14.01, Lecture 1 (Jonathan Gruber): supply and demand for roses | 2:27 |
| [`wages`](demo/wages.mp4) | MIT 14.310x, Lecture 23 (Esther Duflo): a hard-to-read 3D bar chart of wage changes | 2:23 |
| [`supply_shift`](demo/supply_shift.mp4) | Synthetic: market for wheat, supply shifts left after a frost | 1:34 |
| [`syn_coffee`](demo/syn_coffee.mp4) | Synthetic: market for coffee, supply shifts right | 1:58 |

Listen for: the teacher → the video freezes on the graph → a soft two-note chime → the AI narrator describes the graph → the lecture continues.

All narrated clips are in [`demo/`](demo/).

## What makes it different

| | |
|---|---|
| **Never invents a number** | Every spoken number must be printed on the slide or said by the teacher; a number guard removes anything else. Scored against exact answer keys. |
| **Never talks over the teacher** | Pause mode (extended audio description, WCAG 1.2.7): the video freezes at a real pause while the narrator speaks. |
| **A chime marks the narrator** | A soft two-note chime before every description, so a blind listener always knows the AI narrator, not the teacher, is speaking. |
| **Describes only what changed** | When a curve moves (a supply shift), it narrates the change, not the whole graph again. |
| **Checks its own voice** | Every narration goes back through Gradium speech-to-text to confirm the numbers were spoken correctly. |
| **Talks back** | Recorded student question → Gradium STT → answer from the graph → Gradium TTS. It says so when the graph cannot answer. |
| **A designed narrator** | Two narrator voices created with Gradium voice design; the narrator matches the teacher's gender. |
| **An accessible video file** | The output MP4 has a chapter per graph, the descriptions as a text track for screen readers and braille displays, and an AI disclosure in its metadata. |

## How it works

1. **Load a clip** (cut straight from a lecture's video link with ffmpeg).
2. **Transcribe the teacher** with Gradium STT; find cue phrases ("as you can see") and real pauses.
3. **Find visual moments**: a new picture counts when many pixels change and then hold still for 2 s.
4. **Read the graph** with Gemini (frame + what the teacher said) → chart type, axes, curves, values with confidence. A changed graph is described as the change only.
5. **Number guard**: drop any sentence with a number not printed on the slide or said by the teacher.
6. **Speak** with a Gradium designed voice (numbers and symbols written as words first), then **self-check** with Gradium STT.
7. **Build the narrated video**: freeze at the next real pause, chime, narrate, resume. Export MP4, WAV, WebVTT descriptions and an accessible MP4 with chapters.
8. **Talk-back**: recorded student questions answered aloud from the graph's data.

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
| Graph moments found | 4 / 4 |
| Facts spoken correctly (as heard back by STT) | 24 / 26 (92%) |
| Invented numbers in the final narration | 1 ("1,000" heard back as "ten thousand"; fixed by saying numbers as words, see Finding 2) |
| Overlap with the teacher's speech | 0 s on every clip |
| Word error rate of the spoken narration | 0–1 % |
| Talk-back questions answered correctly | 11 / 13 |

## Findings: where Gradium's voice worked and where it failed

| # | Finding | Session ID |
|---|---|---|
| 1 | **Keyword boosting fixes real lecture mishearings.** Without boosting, STT wrote "the price of *rose* is low/high" (the professor said "roses"), on two runs. With `keywords` boost 3 both were correct and nothing was inserted wrongly; boost 6 gave no further gain. WER 10.1% → 9.4%. | VUltbotDygg |
| 2 | **"1,000" came back wrong.** "The number of roses from 0 to 1,000" was heard back as "from 0 to 10,000". Writing "one thousand" fixed it, so numbers are now spoken as words. | _wKGHl8Rx-A |
| 3 | **Greek letters are misread; a pronunciation dictionary fixes them.** "The angle θ is 45° and π is about 3.14" was heard as "The angle *thuff*… and *pH* is about 3.14". Mean WER over 4 symbol sentences: raw 7%, `rewrite_rules` 5%, our normaliser 2%, Gradium pronunciation dictionary 2%. | Da7CeBWm0-Y, 4FURq7YltQo |

## Run it

The notebook runs on the TensorTonic hosted notebook (or any Jupyter with Python 3.11 and ffmpeg).

1. Add `GRADIUM_API_KEY` and `GEMINI_API_KEY` as environment variables (never in code).
2. In CELL 1, set `CLIP_ID` (`roses`, `wages`, `supply_shift`, `syn_coffee`), or fill in the **TRY IT ON YOUR OWN LECTURE** block with any `.mp4` link and a start time.
3. Run all. Every Gradium and Gemini result is cached, so re-runs cost almost nothing.

## Limitations

- English only (Gradium supports English, French, Spanish, Portuguese, German).
- The vision model is the weakest link: the number guard removes unsupported numbers but cannot add missing facts.
- Pause mode adds time to the lecture (about 57% on the `wages` clip), the accepted trade-off of extended audio description.
- Slide-change thresholds were tuned on four clips; two real lecture clips so far, at 360p.

## Licences and credits

| Clip | Source | Licence |
|---|---|---|
| `roses` | MIT OpenCourseWare 14.01 Principles of Microeconomics, Fall 2023, Lecture 1 (Prof. Jonathan Gruber), 15:06–16:36 | CC BY-NC-SA 4.0 |
| `wages` | MIT OpenCourseWare 14.310x Data Analysis for Social Scientists, Spring 2023, Lecture 23 (Prof. Esther Duflo), 38:52–40:22; chart from Ottaviano and Peri (2008) | CC BY-NC-SA 4.0 |
| `syn_coffee`, `supply_shift` | Made in the notebook (matplotlib + Gradium voice) | own work |

The narrated MIT clips are adaptations shared under CC BY-NC-SA 4.0. Graph descriptions are written by an AI vision model (Gemini) and spoken by an AI voice (Gradium).
