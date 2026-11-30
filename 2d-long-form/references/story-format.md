# story.json reference

`story.json` is the whole video. The engine turns it into frames, timed to the voiceover. You never write drawing code for a normal video: you pick shot kinds and fill in their fields.

```json
{
  "title": "The Man Who Sold the Eiffel Tower",
  "mood": "mystery",
  "cast": { "victor": {"skin": "tan", "outfit": "suit", "color": "#3B4660", "hair": "slick", "moustache": true, "hat": "fedora"} },
  "shots": [ {"kind": "skyline", "s": [0, 1], "time": "night", "tag": "PARIS · 1925"}, ... ]
}
```

- `title` names the output file.
- `template` (optional, recommended for new projects): chooses the visual grammar and `plan` lint rules:
  - `"story"`: narrative fiction, family, survival, drama. Suppresses neon `poplabel` overlays and warns on infographic kinds (`counter`, `chart`, `list`, `versus`, corporate `table`) or static shots over physical-action sentences. Use `insert`, `interactions`, `posture`, `view`, and diegetic world text instead.
  - `"explainer"`: finance, breaking news, science, how-to. Enables all infographic kinds (`chart`, `counter`, `versus`, `list`, `table`, `poplabel`, `stamp`).
  - `"essay"`: psychology/philosophy stories. Uses `"story"` grammar for narrative beats while allowing `versus`, `list`, and `icon` for analytical segments.
  - Omitted: `"legacy"` mode (100% backwards compatible with older projects).
- `mood` picks the music: `mystery` (curiosity and investigation), `upbeat` (playful or energetic), `dramatic` (weighty turning points), `calm` (reflective or gentle), `tense` (uncertainty or a countdown). Choose by the scene's feeling, regardless of topic.
- `s` is the sentence range a shot covers, using the numbers printed by `python3 -m engine sentences <P>`: `[4]` is one sentence, `[4, 6]` covers 4, 5 and 6. Shots must cover every sentence once, in order. The shot starts just before its first sentence and ends just before the next shot's.
- A shot **without** `s` is silent. It inserts a pause of `hold` seconds (default 1.6) into the timeline. Use this only for chapter cards (`title`), at most one every 2-3 minutes. The voice is shifted, never cut.

## Cues: `at`

Anything that happens mid-shot has an `at`:
- a **word or short phrase** from the shot's own sentences: `"at": "fortune"` fires when that word is spoken (exact match first, then a prefix match).
- a **fraction** of the shot: `"at": 0.5`.
- **seconds** after the shot start: `"at": "+1.2"`.

Use words wherever you can: that is what makes the picture land on the voice. `plan` warns when a word is not found.

## Cast

Chọn kiểu nhân vật chính trước khi viết storyboard: `"style": "original"` (mẫu đầu tròn gốc, mặc định), `"style": "stick"` (người que khăn quàng), hoặc `"style": "minimal_glow"` (đầu tròn tối màu có rim light, chỏm tóc `tuft`, mắt trắng phát sáng đổi hình cảm xúc `^ ^`, `- -`, `> <`, `o o`, hỗ trợ `glasses: true`). Người que hỗ trợ `"scarf": "#D56842"`; tất cả dùng chung `pose`, `emotion`, `posture` (`stand`/`sit`/`kneel`/`crouch`/`slump`/`lie`) và `talk`.

Every character is an original round-head puppet. Real people are generic puppets plus a name tag (`lower_third`), never a likeness.

| key | values |
|---|---|
| `skin` | `light`, `fair`, `tan`, `olive`, `brown`, `dark` or a hex colour |
| `outfit` | `suit`, `hoodie`, `tshirt`, `sweater`, `dress` |
| `color` | main clothing colour (hex) |
| `shirt`, `tie` | suit shirt and tie colours; `"tie": "none"` for an open collar; `bowtie: true` |
| `hair` | `short`, `slick`, `bun`, `long`, `curly`, `bald`, `none` |
| `hair_col` | hex |
| `glasses`, `moustache`, `beard` | true/false |
| `hat` | `fedora`, `cap` (with `hat_col`) |

Give every main character a distinct silhouette and colour (hair shape plus outfit colour), so they read at a glance in wide shots. 2-4 recurring characters is the sweet spot. Kids use `"s": 0.75-0.85` in `chars`.

## Characters inside a shot (`chars`, `who`)

```json
{"id": "victor", "x": 1000, "s": 1.0, "face": -0.7, "emotion": "smug", "pose": "present",
 "talk": true, "enter": "left", "beats": [{"at": "sold", "pose": "celebrate", "emotion": "excited"}]}
```
- `x` is the feet position (0-1920), `s` the scale (1 = wide shot), `face` runs from -1 (looking left) to 1 (looking right).
- **posture**: `stand` (default), `sit` (seated legs, pairs with `seat: "<anchor>"` such as `"chair"`, `"sofa"`, `"bench"`), `kneel` (natural one-knee kneel facing `face`). Can transition mid-shot via `beats`.
- **view**: `front` (default 3/4 front) or `back` (back-of-head view looking away toward sea/window/horizon; suppresses eyes, glasses, beard and mouth).
- **emotion**: `neutral calm happy smile smug shocked nervous sad angry thinking excited tired confident worried embarrassed greedy`. Sweat drops and sparkles come with the emotion.
- **pose**: `idle present present_left explain think pockets celebrate shrug point hips hold tiphat wave arms_crossed facepalm stressed push`.
- **beats** change `pose`, `emotion`, `face`, `posture` or `view` on a cue, with a snap-and-overshoot plus squash. Two or three beats per shot keep characters alive. Beats can also sit at shot level with `"who"`.
- **talk**: `true` makes the mouth follow the voiceover during the shot's sentences; a list of sentence numbers limits it to those. Use it for dialogue lines and for a character "telling" the story to camera. Narration over a character usually looks better without it.
- `enter` / `exit`: `left` or `right` walks the character in or out. `walk: [x0, x1]` walks across the whole shot.
- Characters always idle-bob, blink and squash on cuts. You don't need to animate that.

## Shared fields (any shot)

| field | what it does |
|---|---|
| `labels` | `[{"text": "A FORTUNE", "at": "fortune", "color": "lime", "x": 1420, "y": 330, "size": 120, "font": "marker"}]`: hand-lettered pop-in words. Colours: `lime cream red gold sky pink white green orange` or hex. Positions default to the empty side of frame. Up to 3 per shot, 1-4 words each. |
| `stamp` | `{"text": "SOLD", "at": "sold", "x": .., "y": .., "color": "red", "size": 130}`: rubber stamp slam with camera shake and a thud. At most one per shot. |
| `tag` | `"PARIS · 1925"`: location/time tag, lower left, on the first shot in a new place or era. |
| `lower_third` | `{"name": "VICTOR LUSTIG", "sub": "CON MAN", "at": "lustig"}`: name card, the first time a person appears. |
| `props` | `[{"icon": "radio", "on": "table", "s": 0.65, "at": 0}]` or `[{"icon": "moneybag", "x": 1500, "y": 760, "s": 0.6, "at": "cash"}]`: world props. Prefer `"on": "<anchor>"` so props rest on a real surface instead of floating. |
| `interactions` | Physical actor-to-prop / actor-to-actor actions on `wide` shots (bounded 2-bone arm attached to shoulder): `work` (`who`, `anchor`, `tool`: `screwdriver`/`cloth`/`pen`, optional `stop_at`), `handover` (`from`, `to`, `item`: `envelope`/`photo`/`key`/`book`, `at`), `place` (`who`, `anchor` or `x`/`y`, `item`, `at`, optional `vanish_at` — lays flat on surface), `shoulder_touch` (`from`, `to`, `at`). |
| `bubble` | `{"who": "sam", "text": "What if...?", "icon": "bulb", "at": "idea", "thought": true}`: a thought or speech bubble. |
| `time` | `night` (default, moody), `dusk`, `day`. |
| `cam` | `{"zoom": [1.0, 1.12], "focus": [[960, 545], [1100, 500]]}`: override the default slow push-in. Avoid `rot` on world shots: a rotated full-frame draw is about 3x slower to render (table shots drift-rotate only the papers, which is cheap). |
| `whip` | `true`/`false`: force or stop a whip-pan out of this shot. By default whips happen only on a change of place between world shots. |
| `sfx` | `[{"name": "ding", "at": "idea"}]`: extra sounds: `pop thud whoosh tick shutter scribble boom ding paper step sting`. |
| `polaroid` | `{"at": "twice", "who": "victor", "caption": "SOLD IT... TWICE"}`: the ending. Camera flash, frame freezes into a tilted polaroid, red ring around the character, handwritten payoff. Put it on the last shot, cued 1-2 s before the end. |

## Shot kinds

### `wide`: a set with full-body characters
`set`: `office` (`era`: `modern`/`old`, `wall`, `calendar: "MAY 1925"`), `home` (living room, `wall`), `street` (`shop: "CAFE"`, `awning`), `cafe` (`menu`), `lab`, `station` (`sign`), `hospital`, `market`, `rooftop`, `factory`, `port`, `lighthouse` (`lit`: `true`/`false`), `coast` (`storm`: `true`/`false`), `workshop`, `post_counter` (`sign`), `station_room`, `keeper_house`, `ocean`, `space`, `corridor`, `studio`, `downstairs`, `guard`, `bus`, `sketch_ocean`, `sketch_space`, `sketch_lab`, `board`, `void`.
`wall` colours: `green blue plum teal sand grey cream brick`. 1-3 characters (default positions spread out). `dialogue` is an alias.

Key sets expose named surface `anchors` for `seat`, `props` (`"on"`), and `interactions`: `workshop` (`bench`, `cabinet`, `drawer`, `window`, `floor_center`), `post_counter` (`counter`, `map_wall`, `shelves`, `floor_center`), `station_room` (`desk`, `window`, `bench`, `floor_center`), `keeper_house` (`table`, `chair`, `window`, `floor_center`), `office` (`desk`, `window`, `floor_center`), `home` (`sofa`, `sofa_left`, `sofa_right`, `window`, `floor_center`), `street` (`sidewalk`, `curb`, `shop_door`), `cafe` (`counter`, `table_left`, `table_right`), `station` (`bench`, `sign`), `lighthouse` (`lookout`, `cottage_door`), `coast` (`rail`, `walkway`).

### `insert`: parameterized physical close-up (for `"template": "story"` / `"essay"`)
Replaces corporate `table` / floating icons whenever narration describes a concrete physical action with hands or objects. Fields: `action` (required) plus action-specific params:
- `drawer_pull`: `pull_at`, `drop_at`, `item` (`envelope`), `who` — hand pulls lower wooden drawer, envelope drops to floor and slides to shoe tip.
- `envelope`: `side` (`front`/`back`), `opened` (`true`/`false`, optional `open_at`), `stamp_year`, `lines` (handwritten address), `destination`, `postmarks` (`[{"shape": "circle"|"ship"|"mountain", "text": "...", "at": ...}]`).
- `note_read`: `header`, `lines` (progressively revealed handwritten lines), `reveal` (`progressive`/`all`), `paper_col`, `who`.
- `hand_write`: `who`, `greeting`, `lines`, optional `stamp_at` (places a separate envelope beside the ruled inner letter sheet and stamps the envelope, never the inner sheet).
- `slot_drop`: `who`, `target` (`mailbox`/`door`), `at`, `label` — hand pushes envelope cleanly inside the dark slot.
- `counter_item`: `who`, `surface` (`counter`/`desk`/`floor_door`), `side`, `stamp_year`, `lines`, optional `place_at`, optional `vanish_at`.
- `bench_work`: `who`, `prop` (`radio`/`clock`), `tool` (`screwdriver`/`cloth`), optional `stop_at` (hand freezes on tool at cue).
- `window_travel`: `vehicle` (`train`/`bus`), `weather` (`dusk`/`night`/`snow`/`day`), `chars` (list of cast ids seated looking out).

### Per-project custom shots (`<project>/custom_shots.py`)
For rare one-off shots not covered by built-in kinds, place a `custom_shots.py` file in `<P>` defining `register(Shot, Actor, kinds)`. The engine loads it automatically and hashes it into `seg_hash`.

Choose the set for the action: a conversation over coffee belongs in `cafe`, an experiment in `lab`, a departure in `station`, a treatment in `hospital`, a purchase in `market`, a coastal headland or lighthouse in `lighthouse`, a seaside road or storm flashback in `coast` (with `storm: true`), and a reflective skyline moment in `rooftop`. Use `time` (`day`, `dusk`, `night`) and a short `tag` to establish a new place or time. `street.shop`, `cafe.menu`, `office.calendar`, and `station.sign` are visible signs; keep them short, in the market language, and pass them on matching `closeup` shots too so blurred backgrounds stay consistent. `seed` changes some background building details.

### `closeup`: one character, big, over the blurred set
`who`, `side` (`left`/`right`), `set`, `time`, `emotion`, `pose`, `beats`, `talk`, `bubble`, `labels` (they go on the open side). Use it for reactions, a line of dialogue, the "you" moments, and after big claims. Avoid placing two consecutive closeups of the same character on the same set.

### `walk`: a character walks across a set (default `street`)
`chars` with no `x`; they walk from left to right unless you give `walk: [x0, x1]`. Multiple characters without explicit `walk` are automatically staggered by 280 px so they do not stack on top of each other. Footsteps come automatically. Use it for transitions in time ("one month later"), journeys and endings.

### `skyline`: establishing city shot
`time`, `tag`. Use it for the first shot in a city or a time jump.

### `crowd`: many small people
`count` (9-30), `emotion`, `highlight` (cast id, ringed at `at`), `set` (`void` default, or `street`). Use it for "millions of people", "most people", "everyone".

### `table`: top-down desk with documents sliding in
`items` (1-3): `{"type": "newspaper", "title": "THE DAILY", "text": "HEADLINE", "ring_at": "word", "at": "word", "stamp": {"text": "FAKE", "at": "word"}}`.
Types: `newspaper`, `letter` (`title`, `text`, optional `lines: [...]` handwritten lines, optional `ring_at`), `contract`, `receipt` (`rows: [["Rent", "$1,200"], ...]`, `text` = total), `photo` (`text` caption, optional `subject: "lighthouse"`), `cash` (`text`), `phone` (`messages: ["...", "..."]`). `hand`: cast id whose sleeve pushes the first item. Omit `at` (or use `0`) on the **first item** so the desk is never empty at shot start. This is the best shot for evidence, documents, bank balances and messages.

### `map`: dotted route between places
`places: [{"name": "PARIS", "x": 520, "y": 640}, {"name": "VIENNA"}]` (positions auto-spread if omitted), `vehicle`: `train plane ship car`, `at` starts the route. Avoid two consecutive `map` shots back-to-back.

### `chart`: chalkboard or whiteboard chart
`board`: `chalk`/`white`. `chart`: `{"type": "bar" | "line", "values": [..], "labels": [..], "title": "..", "unit": "$", "suffix": "%", "highlight": 1, "trend": "down", "show_values": true, "at": "word"}`. `who` adds a presenter pointing at it. Use real numbers or no numbers (`show_values: false`). Never invent data.

### `counter`: a big number counting up
`value: {"from": 0, "to": 244000, "prefix": "$", "suffix": "", "at": "word", "short": false}`, `caption`, `icon` (left), `compare: {"text": "THAT'S 6 YEARS OF RENT", "icon": "house", "at": "word"}`. Use for figures the audience needs to remember; compare with something familiar only when it improves understanding.

### `icon`: 1-3 big icons popping in on paper
`icons: [{"name": "bulb", "label": "THE IDEA", "at": "idea"}]`, optional small `chars` (one character at the side). Icons: `bulb brain clock moneybag coins house trophy heart lock hourglass warning laptop gift book phone chart_up chart_down calendar (top, text) target car money marshmallow shopping (text) mailbox (text) envelope radio`. Icons that take text (`calendar`, `laptop`, `book`, `shopping`, `mailbox`) take `text` and `top`.

### `list`: numbered point for listicles
`number`, `text` (2-6 words), `who`, `emotion`, `badge` colour. One per list item, then show the item with other kinds.

### `versus`: split screen, A vs B
`left` / `right`: `{"who": "rex", "title": "SPENDS IT ALL", "emotion": "happy", "pose": "..", "at": "spends"}`, `colors: ["#BFD9F2", "#F6C7B6"]`. This shot is the workhorse for psychology and self-improvement comparisons.

### `title`: black card with typed handwriting
Spoken (`s` given): the words type in with the voice, which suits punchlines like "Here's the strange part." Silent (no `s`): a chapter card, with `text` plus `sub` (for example "CHAPTER TWO"). The music cuts out under it with a low boom.

## 2.5D staging, cinematic shots and world modifiers

World sets cache far/mid/foreground planes and depth-sort actors with counters and seats. Actor `layer` supports `behind_counter`, `mid`, `fore`; use set anchors and `z_y` for explicit depth. Keep faces and objects clear of signs and fixtures. Project `assets/props/<name>.svg` or `.png`/`.webp` overrides core SVG, smart and legacy props. Missing names are reported. `item_opts` passes smart state, such as `{"start_time":"07:00","rate":0.9}` for a clock or `{"fill":0.7,"steam":true}` for a mug.

Camera `angle`: `eye`, `low`, `high`, `dutch`, `top_down`. `ots` needs distinct cast IDs `who` and `fore_who`. `pov` supports `who`, `hands` (`one`/`two`), optional `item`, `item_scale`, `item_opts`. `split` supports `layout` (`vertical`/`horizontal`/`diagonal`) with independent `left`/`right` (or `top`/`bottom`) scene descriptors containing `set`, `time`, `who` or `chars`, `props`, `tag`. Both scenes share the shot's time range; panels are scene descriptors, not nested shot kinds.

Story-level `modifiers` are inherited; a shot's `modifiers` shallow-overrides keys, and `"modifiers": null` clears inheritance. Shot-level `world_tilt`, `weather`, `time_fx` shorthands are accepted.

```json
{"modifiers": {
  "world_tilt": {"deg": 20, "ramp": true, "slide_props": true},
  "weather": {"mode": "rain", "intensity": 0.8},
  "time_fx": {"mode": "freeze", "at": "đứng lại", "except": ["minh"]}
}}
```

`world_tilt` accepts degrees or an object; camera zoom compensates automatically. Loose world props slide when enabled; `pinned: true` anchors a prop. Weather modes: `rain`, `storm`, `snow`, `fog`, `dust`, `power_outage` (outdoor precipitation is automatically clipped to window openings on indoor sets). Additional cinematic modifiers: `dof` (`true` or `{"far": 6, "mid": 0, "fg": 8}` — cached once per shot), `lighting_mood` (`exit_green`, `emergency_red_pulse`, `cold_fluorescent`, `amber_alley`), `shadow_mask` (`blinds`, `wire_mesh`, `bars`), and `hud` (`{"clock": "02:14", "sub": "NGÀY 13 · NƯỚC 55L", "accent": "#28FF9A"}` inherited from story or overridden per shot). New urban/survival sets: `convenience_store` (`glass_state`: `clean`/`taped`/`cracked`), `cybercafe`, `classroom` (`board_lines`), `alley_door`, `gas_station`, `bunker`. New tactical/UI shot kinds: `floorplan` (`rooms`, `furniture`, `route`, `markers`) and `ui_screen` (`mode`: `grid` or `rpg_choice`). Add `cutaway: true` on rapid 1.5–2.5s detail shots; `plan` exports YouTube `out/chapters.txt` automatically from `title` cards or shot `chapter` fields. Run `python -m engine thumb <P>` to render a `1280×720` thumbnail (`split_lightning` or `dramatic_single`). `time_fx` accepts `freeze`, `slow_mo`, `timelapse` or objects with `mode`, `rate`, `except`; freeze supports word/fraction cue `at`, absolute output `freeze_t`, or `freeze_offset` seconds after shot start. Voice timing is unchanged.

Universal `insert` actions accept any registered `item` (alias `prop`), `item_scale`, `item_opts`, `who` and cue `at`:

| Action | Parameters / behavior |
| --- | --- |
| `hold_inspect` | Hands lift and tilt the item at `at`. |
| `surface_slide` | `slide_at` (defaults to `at`), `distance` in pixels, `tilt_deg`. |
| `pour_spill` | Vessel tips, loses fill and pours a `liquid` color onto the surface. |
| `press_toggle` | Finger approaches and presses; indicator lights up. |
| `open_reveal` | A sliding cover opens to reveal `item`. |
| `measure_compare` | `left_item` / `right_item`, optional `plumb_angle_deg` pendulum. |

Default item: `coffee_mug`. The original eight actions remain supported.

## Visual QA workflow

Run `sentences → align → story.json → props → audit → stills → render` from the engine directory. Inspect `props_sheet.jpg`, review JSON from `python -m engine audit <P>`, then inspect `sheet_*.jpg`. Each still shows `#index kind [set] time` plus two lines from `script.txt`; `[silent card]` identifies pauses, and long text ends with an ellipsis. Audit checks vi/en/fr/de object phrases against the current shot and its immediate neighbors, missing props, physical verbs without motion and repeated framing. It is advisory and may miss uncommon nouns or semantic mismatches; compare frames to narration before rendering.

## Pacing rules that make long videos watchable

- **Shot length:** 3-8 s. 3 min is about 30-40 shots, 5 min 50-65, 10 min 100-130, 15 min 150-190. If a sentence runs longer than about 9 s, give it two beats or labels.
- **Vary the visual grammar when the story changes.** Rotate world shots (wide, closeup, walk) with graphics (icon, counter, chart, table, versus, list) when the subject calls for them; do not interrupt a continuous action just to alternate kinds.
- **Give each narrated event a place.** Start a new location with an establishing `wide`, `walk` or `skyline`, then vary the angle with a `closeup` or an evidence/detail shot. Reuse a location when the story returns there, but change the framing, time of day or action. Avoid treating an icon on a blank background as the only visual for an event that has people and a physical setting.
- **Fill the frame with story details.** In `wide` shots, use 1-3 characters with distinct poses and at least one meaningful prop, sign, or interaction when the script supports it. Cue 1-2 changes with spoken words (`beats`, `props`, `labels`) so a 6-8 second shot develops instead of holding a single tableau.
- **Show important numbers when useful.** Use a counter, chart or label for a figure the viewer needs to remember; do not make a graphic for every spoken number.
- **Use a reaction closeup when a person has something to react to.** For explainers or how-tos, a process, demonstration or detail shot may carry the beat better.
- **Re-hook when information changes.** A new question, result, consequence or counterexample is stronger than a title or stamp inserted on a timer.
- **Chapters:** silent `title` cards can help a long video change direction. Use only as many as the structure needs; do not interrupt a continuous scene to meet a quota.
- **Places:** `tag` a new place or era when viewers need help orienting. Give a `lower_third` for a real or named person when identification matters.
- **End** with a visual that fulfills the opening promise. A `polaroid` shot with a caption is one option for a character-driven payoff.
