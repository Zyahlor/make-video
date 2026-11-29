# Ideas and scripts

## Audience and editorial aim

The creator makes faceless, code-drawn 2D videos for a general audience in the chosen market (en, vi, fr or de). Find a reason to watch that fits the subject: a question worth answering, a person making a choice, a mechanism becoming clear, a practical result, an emotional change, or an unfamiliar world. Money, business and monetization are possible subjects, not defaults. Use examples and cultural references that make sense to the chosen audience without turning every topic into a financial comparison.

## Choose an honest form

Pick the main form before pitching or scripting:

| form | engine of interest | useful shape |
|---|---|---|
| Factual story / history | evidence, decisions and consequences | question → context → causal events → what is known and disputed → answer |
| Fiction / thought experiment | coherent world rules and costly choices | premise → human need → escalating choices → earned consequence |
| Science / education / explainer | a real question and increasing understanding | observation → simple model → deeper mechanism → test/example → limits |
| How-to | a result the viewer can achieve | goal → prerequisites → steps → checks → mistakes and boundaries |
| Psychology / life / family | recognizable behaviour with more than one interpretation | situation → action → consequence → insight without diagnosis or sermon |
| Comparison / argument | fair criteria and strong alternatives | criteria → best case for each → tradeoffs → conditional conclusion |
| Discovery / list / entertainment | varied, memorable entries | selection rule → escalating entries → synthesis |

Mix forms when it serves the topic. A video does not need a twist, skit, joke, money comparison, personified brand, or moral lesson. Re-hook when the viewer receives a genuine new fact, choice, question or change of perspective. Keep the ending faithful to the opening promise.

Prefer subjects that can be shown as places, people, processes, objects, maps, experiments, before/after states, or diagrams. An abstract idea is still usable if the script supplies concrete visual examples. If a required setting or prop does not exist in the engine, mark it as needing drawing work rather than pretending it already exists.

## The idea reply

When the user has no topic, give 10 substantially different ideas. When they already have a topic, develop that topic and offer a few distinct angles only if useful. Each idea should have:

- A short title in the market language, with a Vietnamese gloss when needed.
- A thumbnail image concept and no more than four words of thumbnail text, distinct from the title.
- The first spoken hook or visual opening, specific to the video rather than generic hype.
- What the viewer will understand, feel or be able to do by the end.
- The central question, conflict or process, and why this idea can sustain its recommended length.
- The form, fitting length, and factual status: verified, disputed, needs research, or clearly fictional.

When the user names a genre or niche, follow it. Otherwise span several genres and forms. Rank by clarity of promise, originality, drawable scenes and strength of payoff, not by RPM. Do not invent search volumes, trends or likely view counts. Verify key claims for real-world ideas before presenting them as facts.

Avoid copying another channel's distinctive series, characters, episode structure or title. For real people, do not invent private conversations or motives. Sensitive subjects require accurate, contextual treatment; fictional dialogue must not masquerade as a quotation.

## Script length

Spoken words per minute vary by narrator: English and French about 150, German about 130, Vietnamese about 170 space-separated words/syllables. These are estimates; measure with the final voiceover.

| length | indicative shots | silent chapter cards | English / French words | German words | Vietnamese words |
|---|---:|---:|---:|---:|---:|
| 3 min | 30-40 | 0-1 | 430-470 | 370-410 | 490-530 |
| 5 min | 50-65 | 0-2 | 720-780 | 630-670 | 820-880 |
| 10 min | 100-130 | 2-4 if useful | 1,450-1,550 | 1,250-1,350 | 1,650-1,750 |
| 15 min | 150-190 | 3-6 if useful | 2,200-2,300 | 1,900-2,000 | 2,500-2,600 |

Use `python -m engine sentences <P>` to check the script in the language set by `lang.txt`. A custom duration is fine if the user requests it. Recommend a shorter video when the material cannot support the requested length without repetition. Do not pad with false urgency or extra facts that do not change understanding.

## Story structure by length

For a short video, reach the question or action quickly, develop a few distinct beats and pay off the opening. A longer video needs several real changes of state: a decision and consequence, an experiment and result, a new piece of evidence, a stronger objection, or a practical step with a failure mode. Each chapter should answer something and create the next useful question. Slower scenes are welcome when they let a significant moment land.

For factual stories, order events so the viewer understands causes and uncertainty. For fiction, establish world rules before relying on them; a reversal needs planted clues. For explainers, move from an observable example to a model and then its limits. For how-tos, include prerequisites and checks, not only steps. For psychology, describe behaviour without diagnosing viewers or real people. For comparisons, use the same criteria for each side.

Use an opening image, object or question as a callback only when it gains new meaning. Do not force a callback or polaroid if another ending better serves the video. Do not make a chapter title or subscribe line carry the actual payoff.

## Lines for the ear and for the engine

- Write natural spoken language for the chosen market. Usually keep one idea per sentence; vary sentence length so the voice does not sound mechanical. The engine uses sentences as timing units and visual beats.
- Write numbers and dates as the narrator will say them. Explain a large number with a comparison only when the comparison improves understanding; do not convert everything to money.
- Use the market's punctuation so sentence splitting works. Keep names and technical terms consistent with the final recording.
- Do not narrate what the picture already shows plainly. Do not insert headings, stage directions, source URLs, cue codes or `[bracketed notes]` into spoken copy.
- Silent chapter cards go into `script.txt` as lines beginning `# `. Exclude them from the text given to the voice actor; list titles separately.
- Avoid fixed “you” moments, skits, jokes or re-hooks when they disrupt the topic's natural rhythm. Use them when they genuinely aid clarity or connection.
- Retain factual caveats where they matter to the claim. Put supporting citations in a separate fact table, not in the voice text unless the source itself is part of the story.
- A call to subscribe is optional, short, and comes after the promised conclusion.

## Recording tips to give the user in Vietnamese

- Record one clear voice without music or effects, as WAV, MP3 or M4A. Read the final spoken text exactly; if words change, update `script.txt` before alignment.
- Use a native-sounding voice for the market language. Give sentences room to breathe and leave natural pauses at thought boundaries.
- One continuous file is simplest. Numbered parts are acceptable; the engine can join them. Record in a quiet room at a stable mic distance.
