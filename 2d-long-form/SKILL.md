---
name: 2d-long-form
description: "Create faceless long-form 2D animated videos in a flat ink-on-paper cartoon style for English, Vietnamese, French or German audiences. Supports factual stories, fiction, explainers, education, history, science, psychology, how-tos and other topics that can be drawn in 2D. Develops ideas and a spoken script, aligns the user's voiceover, then renders an MP4 with original characters, motion, music and SFX. Use when the user wants a topic, script, storyboard or finished animated video. Always talks to the user in Vietnamese."
---

# 2D Long Form

Turns a topic into a finished, fully animated 16:9 video in five steps: **market → ideas → length → script → voiceover → MP4**. The look: flat cel-shaded original puppets with one thick ink outline, moody night lighting or bright day sets, a moving camera, hand-lettered labels, documents, charts, counters, maps and split screens when the subject calls for them. A polaroid ending is an option, not a requirement. The user's voice drives the timing; original music and sound effects sit under it. Everything is drawn with code (skia-python + ffmpeg): no paid tools and no stock footage.

You don't write drawing code. You write a **`story.json` storyboard** (shot kinds plus fields), and the engine in `engine/` aligns it to the voiceover word by word and renders it.

## Hard rules

- **Visual QA gates before render:** `sentences → align → story.json → props → audit → stills → render`. Run `python -m engine props <P>` and inspect `<P>/work/props_sheet.jpg`. Run `python -m engine audit <P>` and resolve missing props; review noun gaps, static actions and repetitive framing. Run `python -m engine stills <P>` and compare every frame with the spoken caption below it (`[silent card]` for pauses). Render after these three gates. Audit is phrase-based and advisory; a clear report still requires visual inspection.
- **Prefer declarative staging:** project/core SVG/PNG props and smart states, 2.5D layers, `angle`, `ots`/`pov`/`split`, world `modifiers` and universal inserts. See `references/story-format.md` for fields and examples.

- **Always talk to the user in Vietnamese** (every reply, question, idea list, progress update, recording tip and delivery note), whatever the market language is. Address the user as "anh" and yourself as "em".
- **Market language decides the content, not the conversation.** The spoken script, titles, thumbnail text, on-screen labels, chapter cards and the speech model all follow the chosen market (en, vi, fr or de). The conversation stays in Vietnamese.
- **Original characters only.** Copy the *style*, never another channel's characters, logos, thumbnails, series names or videos shot for shot. Real people are generic puppets with a name tag, never a likeness. No brand mascots.
- **Facts:** check the key facts of anything presented as true with a web search before pitching or scripting it. Tell the user which facts were not checked. Never invent statistics for charts or counters.
- **Never edit the voice.** The picture follows the voiceover. Silent chapter cards shift it later in time; they never cut it.
- **Look before the long render.** Render contact sheets of every shot, look at them, fix problems, then do one full render.
- **Keep the ink look while adding depth.** Use the engine's cached foreground shading and actor grounding shadows. Add scene detail behind the actors; keep label and face areas readable. Inspect a day, night, indoor, and outdoor still when changing a shared drawing helper.
- You can't hear audio or watch playback. Verify through alignment numbers, frame checks and loudness readings, and tell the user to watch once for timing.
- Keep the user informed with a task list. The 10-15 min renders take a while, so give progress updates.

## Stage 0: Confirm the market

Use the market the user already specified. If it is not clear from their request, script or voiceover, ask with **AskUserQuestion** (plain text if that tool is missing): **"Anh muốn làm video cho thị trường nào?"** with four options:

| option | code | script, labels, voice | speech model (setup) |
|---|---|---|---|
| **Tiếng Anh (English)** | `en` | English | Parakeet TDT v2 |
| **Tiếng Việt** | `vi` | Vietnamese | Zipformer Vietnamese |
| **Tiếng Pháp (Français)** | `fr` | French | Parakeet TDT v3 |
| **Tiếng Đức (Deutsch)** | `de` | German | Parakeet TDT v3 |

- If an attached voiceover or script is clearly in another of these languages than the one picked, say so in one line and ask which is right.
- Remember the code: write it to `<P>/lang.txt` as soon as the project folder exists (or pass `--lang <code>` once to any engine command). Every engine command reads it: the speech model, the word-rate estimate and the fonts follow it (Vietnamese uses fonts with full Vietnamese accents).
- If the user later sends a voiceover in a different language, ask whether to switch the market before aligning.

## Stage 1: Ideas when needed

- If the user attached a voiceover **and** gave the script text, go straight to Stage 4. With a script but no voiceover, go to Stage 3's delivery step. With a voiceover but no script, ask for the script text (the timing needs it).
- If the user gives a topic and asks for a script or finished video, develop that topic and continue to Stage 2; do not make them choose from 10 near-duplicate ideas. Offer a few angles only when the topic genuinely has different viable directions.
- If the user asks for ideas or has no topic, read `references/ideas-and-scripts.md` and reply with **10 numbered ideas** for the chosen market. Each gets a title, thumbnail image/text, hook, payoff, why a viewer would care, fitting length and fact status. Stay within a genre the user named; otherwise mix genres and formats rather than favouring money or high-RPM topics. Verify key facts before suggesting an idea presented as true.
- After an idea list, ask them to reply with a number, "thêm ý tưởng", or their own topic.

## Stage 2: Pick the length

Khi bắt đầu một video mới, hỏi người dùng chọn kiểu nhân vật chính: **1. Nhân vật đầu tròn gốc** (`style: "original"` hoặc bỏ trường `style`); **2. Người que nét vẽ, khăn quàng** (`style: "stick"`). Có thể dùng màu khăn `scarf` khác nhau để phân biệt các nhân vật. Giữ lựa chọn xuyên suốt video; các tư thế, biểu cảm và khẩu hình dùng chung với engine. Nếu người dùng đã chọn rõ thì không hỏi lại.

Once the video direction is clear, use a length they already specified or ask **"Video dài bao nhiêu?"** with **3 phút**, **5 phút**, **10 phút**, **15 phút**, placing the recommended length first. A custom length is acceptable when requested. If the story cannot fill the chosen length honestly, explain why and suggest a better length; follow the user's choice without padding.

## Stage 3: Script

Write it in the market language following `references/ideas-and-scripts.md`: choose the structure for the video's actual form, aim for the word count for that language and length (English and French about 150 words per minute, German about 130, Vietnamese about 170 spoken words/syllables per minute), write natural spoken sentences, re-hook when a real question or situation changes, and spell numbers as they will be read.

1. Make a project folder: `<workspace>/work/<slug>/`, where `<workspace>` is the directory containing `2d-long-form/` and `setup_video.py`. Keep every video as a normal, independent engine project inside this shared `work/` folder. Write the market code to `lang.txt`. Save the script as `script.txt` (UTF-8), one paragraph per line, with chapter-card titles on their own lines starting with `# `.
2. Run `python3 -m engine sentences <P>` (see Setup for how to run it) to confirm the word count and estimated length for that language. Adjust until you're within ±5 % of the target.
3. Reply (in Vietnamese) with:
   - the **spoken script** in one copyable block, without the `#` chapter lines (that's exactly what they record), in the market language;
   - word count, estimated length, and the chapter card titles;
   - a 3-5 line visual plan (main characters, key scenes, the ending);
   - facts you verified and any you couldn't;
   - recording tips (from the reference file): one native-sounding voice for the market, no music, read the final text exactly, mp3/wav/m4a;
   - the ask: **"Khi nào có file giọng đọc [ngôn ngữ thị trường] thì anh gửi lên, em làm video hoàn chỉnh."**

If they record a changed version, ask for the final text and update `script.txt`.

## Stage 4: Build the video (after the voiceover arrives)

Work through to the end without stopping. Ask only if something can't be resolved (for example, the voiceover doesn't match the script at all, or it is in another language than the market).

### 4.0 Setup (once per session, per market language)
- Use the folder containing this `SKILL.md` as `<skill>`. Use its parent as `<workspace>` and the video's `<workspace>/work/<slug>` as `<P>`.
- On Windows, use `<workspace>/setup_video.py` to check and prepare the local environments; for non-Vietnamese speech models, use `<skill>/scripts/setup.sh <lang>` in a compatible shell. On Linux, run `bash <skill>/scripts/setup.sh <lang>` (`en`, `vi`, `fr` or `de`). It installs skia-python, numpy, scipy, soundfile and sherpa-onnx, and downloads that language's offline speech model. If the model download fails, the engine falls back to pause detection: say so, because cue timing gets looser.
- Run every command from the skill folder: `cd <skill> && python3 -m engine <command> <P>`. All output goes into the project folder `<P>`.

### 4.1 Voiceover → timing
- Copy the upload to `<P>/voice.<ext>` (mp3, wav or m4a). For several parts, run `python3 -m engine join <P> part1.mp3 part2.mp3 ...`, which writes `voice.wav`.
- Run `python3 -m engine align <P>`. It reports `[lang] ... method=asr matched=NN%`. 85 % or more is normal (Vietnamese often reads 75-90 % because of name spellings); below 70 % usually means the recording differs from `script.txt` (ad-libs, a different draft) or the wrong market language, so check `lang.txt` and ask for the final text. Very short sentences get flagged; that's fine.

### 4.2 Storyboard (`<P>/story.json`)
Read `references/story-format.md` fully, and look at `examples/marshmallow/story.json` (a tested 2:20 video using every shot kind). Then run `python3 -m engine sentences <P>` and write `story.json`:
- **`template` first (choose visual grammar by genre):**
  - `"template": "story"` for narrative fiction, family, survival, drama: **no neon `poplabel`, no `counter`/`chart`, no corporate `doc_letter`**. Before writing `story.json`, build a **Sentence-to-Action map** (`Câu thoại -> Hành động vật lý -> Set / Insert / Interaction / Posture`) so every spoken verb (*kéo ngăn tủ, đặt thư lên quầy, viết thư lên tờ giấy bên trong rồi dán tem lên phong bì bên cạnh, thả vào khe, ngồi xuống, quay lưng nhìn biển, đặt tay lên vai...*) is actually performed on screen via `kind: "insert"`, `interactions`, `posture` (`sit`/`kneel`), `view` (`back`), and `props` grounded with `"on": "<anchor>"`.
  - `"template": "explainer"` for finance, breaking news, science, how-to (enables `chart`, `counter`, `versus`, `table`, `poplabel`, `stamp`).
  - `"template": "essay"` for psychology/philosophy stories (uses `"story"` grammar for narrative beats and opens `versus`/`list`/`icon` only during analytical segments).
- `cast`: 2-5 original characters with distinct silhouettes and colours. Never reuse a main character introduced in a later chapter to stand in for a minor character earlier in the story — give minor recurring roles their own distinct `cast` entry.
- `shots`: cover every sentence number once, in order, usually one shot per 3-8 s (3 min ≈ 35 shots, 15 min ≈ 170). Follow the relevant pacing rules at the end of the reference: vary world shots and graphics, give spoken figures a visual only when useful, use reactions and chapter cards where they improve the story. Match the ending to the genre; a polaroid is optional.
- **Every on-screen text is in the market language** (labels, tags, lower thirds, documents, stamps, chapter cards, counters' units, polaroid caption, **and set signs/props**). Always pass explicit market-language `shop` (for `street`), `sign` (for `station`), `calendar` (for `office`) and `menu` (for `cafe`) on **both `wide` and `closeup`** shots of the same location so backgrounds stay consistent and never leak default English text (`CAFE`, `PLATFORM 1`, `MAY 12`).
- **Match sets, props, time-of-day, and flashback logic to the script:** never substitute mismatched stock icons/sets for story-critical visuals (e.g., floating `book` for a red mailbox, `port` containers for a lighthouse/ocean, mountain photo for a lighthouse photo). Use the dedicated sets/props (`lighthouse`, `coast`/`storm`, `mailbox`, `envelope`, `radio`, `photo` `subject`, `letter` `lines`), or extend the engine following the style bible before the final render. Keep `time` (`day`/`dusk`/`night`) coherent with real life and continuous scenes, and do not place present-day characters inside past flashbacks where they were not present.
- **No empty graphic openings & no unreadable late cues:**
  - On `table`, `icon`, and `counter` shots, the **first item/value must appear at shot start** (omit `at` or use `at: 0` / an opening word within `< 0.8s`) so viewers never stare at an empty desk or blank screen.
  - Cue mid-shot events (`labels`, `stamp`, `lower_third`, `ring_at`, second `table` item) with **words from that shot's sentences** (`"at": "fortune"`), written exactly as in the script (accents are fine), **at least 1.5 s before the shot ends** — never cue text on the final 2-3 words of a shot where it flashes too briefly to read.
- **Prevent overlaps, stiff acting & repetition:**
  - Avoid putting both `tag` and `lower_third` on the same shot (put `tag` on the establishing wide and `lower_third` on the following shot; the engine also auto-stacks them if combined).
  - For multi-character `walk` shots, stagger `walk: [x0, x1]` (the engine auto-offsets by 280 px if omitted, never stack characters at identical coordinates).
  - Set `talk` only on direct spoken dialogue, never on third-person narration. Match `pose` intensity to the beat (avoid `celebrate` for gentle gestures). Avoid two consecutive `map` shots or two consecutive identical `closeup` shots of the same character on the same set.
- `mood` to match the topic and emotional tone (use `calm` for warm/reflective stories, `mystery` for upbeat investigative energy).
- For 10-15 min videos, write the shots in chunks (for example, one chapter at a time) and run `plan` after each chunk.

### 4.3 Plan check
Run `python3 -m engine plan <P>`. It prints the shot table (times, length, whips) and warnings: uncovered sentences, cue words not found, shots shorter than 6 frames, empty `table` starts (`> 0.8s`), late `label`/`stamp`/`lower_third` cues (`< 1.1s` before cut), `tag`+`lower_third` collisions, and consecutive duplicate `closeup`/`map` shots. Fix every warning. Split shots longer than about 9-10 s, and merge fragments shorter than 1.5 s into a neighbour.

### 4.4 Look check (before the long render)
- Run `python3 -m engine stills <P> --fracs .2,.55,.85`. Inspecting early (`.2`), mid (`.55`), and late (`.85`) frames catches empty starts, mid-shot physical transitions (`drawer_pull`, `handover`, `slot_drop`, `vanish_at`), late cues, overlaps, and **semantic narration-to-visual mismatch**. For tricky shots inspect further with `--shots 3,8,12 --fracs .15,.5,.85`.
- Open and look at every sheet. Check **both** visual quality and **strict narration-to-visual fidelity**: does the frame actually show the physical action and setting spoken in that sentence (not a generic street/standing puppet with a floating icon)? Also check for empty tables/screens, labels covering faces/documents or clipped at frame edges, leaked English defaults (`CAFE`, `PLATFORM 1`, `MAY 12`), wrong casting or time-of-day, missing/broken accents, detached arms or floating props, and back-to-back repeated framing.
- Send the sheet(s) to the user with a one-line summary, then start the render without waiting.

### 4.5 Render
- Run `python3 -m engine render <P>` **in the background** (`run_in_background`, or `nohup ... > <P>/work/render.log 2>&1 &`) and check progress every few minutes. It prints `[done/total] ... ETA`. It uses all CPU cores but one, renders shots in parallel, and **resumes** after an interruption (finished shots are cached, so re-run the same command). If you change one shot, only that shot re-renders.
- **Speed (measured, 8 cores):** 1080p takes about 3-4 minutes of rendering per minute of video, and `--res 720` about 2. Render time scales with cores: on 2 cores, expect about 3-4x that. Before starting, check `nproc` and estimate. If a 1080p render would take more than about 60-90 minutes (for example a 10-15 min video on a 2-4 core sandbox), tell the user the estimate and offer `--res 720` (1280x720: same look, half the time, fine for YouTube), and let them choose. Pass the same `--res` to `render`, `audio`, `final` and `all`. A 720p file gets a `_720p` suffix.
- To fix a few shots after the full render: edit `story.json`, run `render <P> --shots 12,13`, which also re-joins the video.

### 4.6 Sound + final
- `python3 -m engine audio <P>` builds the music bed (original, synthesized from the `mood`, with an arrangement that changes every 8 bars), adds SFX from the shot events (pops on labels, thuds on stamps, whooshes on whips, paper on documents, ticks on counters, footsteps on walks, a boom under chapter cards, a shutter and sting on the polaroid), ducks the music under speech, and masters to about -14 to -15 LUFS. The voice is untouched. It prints the levels: music should read about -18 to -21 dB against the voice during speech (it rises in pauses). Use `--music-db -20` for a quieter bed or `--mood calm` to change the style.
- `python3 -m engine final <P>` muxes `<P>/out/<title>.mp4`.
- Or run everything after the storyboard is written: `python3 -m engine all <P>`.

### 4.7 Verify and deliver
- `ffprobe` the MP4: 1920x1080, 30 fps, with a duration matching the voiceover plus chapter cards plus about 1 s.
- Pull 6-8 frames at cue moments (`ffmpeg -ss <t> -i out.mp4 -frames:v 1 f.jpg`) and look at them: is the label up, did the stamp land, is the mouth moving on dialogue, are the accents drawn correctly.
- Deliver the MP4 (SendUserFile, or the file path) with, in Vietnamese: the market, the length, a few lines on the shots, the facts that weren't checked, and an offer of tweaks ("đổi shot nào thì anh báo số") or the next idea from the list. Remind them to watch once for timing.

## Engine map (for edits beyond story.json)

- `engine/kit.py`: colours, easing, ink shapes, lighting (`night()` multiply darkness with punched light pools), grade and quarter-res bloom, and the puppet `draw_char()` (outfits, hair, hats, expressions, arm poses, walk cycle). Fonts ship in `fonts/` (OFL/Apache) and are picked by market language (`RM_LANG`): Caveat Brush, Kalam and Permanent Marker for en/fr/de; Patrick Hand, Mali and Sedgwick Ave Display for vi.
- `engine/sets.py`: office, home, street, cafe, lab, station, hospital, market, rooftop, factory, port, skyline, board, table, void, black and map sets, with time-of-day variants for world scenes.
- `engine/props.py`: table documents and icons. Add a new icon as `ic_name(c, t, o)` drawn about 300 px wide around (0,0), and register it in `ICONS`.
- `engine/fx.py`: pop labels, stamps, tags, lower thirds, typed cards, bubbles and badges.
- `engine/shots.py`: shot kinds (`KINDS`). A new kind subclasses `Shot`, draws in `world()` (lit), `over()` (unlit overlay) and `screen()` (after the grade). Supports optional per-project `<P>/custom_shots.py` (`register(Shot, Actor, kinds)`).
- `engine/templates.py`: genre templates (`story`, `explainer`, `essay`, `legacy`) and semantic action-verb lints. `engine/interactions.py`: bounded 2-bone arm reach, set anchor grounding, `work`/`handover`/`place`/`shoulder_touch`. `engine/inserts.py`: parameterized close-up physical `insert` shot kind (8 actions).
- `engine/timing.py`: sentence splitting, ASR word timestamps aligned to the script (accent-insensitive matching; model chosen by `RM_LANG`), and the pause-based fallback. `engine/timeline.py`: shot times, cues and silent-card gaps.
- `engine/render.py`: camera, whips, shake, polaroid, parallel segment render, contact sheets. `engine/audio.py`: music, SFX, mix and loudness.
- **Performance rule:** CPU skia is very slow at full-frame gradients, blend modes, colour filters, blur filters and rotated image draws (hundreds of ms per frame). Anything static goes into the per-shot caches built in `Shot.prepare()` (background, light map, glow map). Full-frame effects run in numpy (`finish`, `multiply_into`, `add_into`, `hblur` in `kit.py`). Per-frame drawing should be vector shapes and axis-aligned image blits only. Frame buffers are premultiplied native-format numpy arrays (`np_surface`); other formats trigger a slow conversion.

Style bible (keep it when extending): one uniform near-black ink line (#18161B, 6 px at 1080p) on everything; flat fills with one hard shadow; subtle cached foreground shading and grounded actor shadows add depth without hiding faces or captions; poses snap with overshoot; every shot slowly pushes in; navy night with warm lamp pools, or a soft cream-paper day; lime and cream hand-lettering with a thick ink stroke; red marker rings and stamps; black chapter cards typed in white handwriting.

---
*2D Long Form. Third-party credits: `CREDITS.md`.*
