# Graph Report - 2d-long-form  (2026-11-29)

## Corpus Check
- Corpus is ~39,408 words - fits in a single context window. You may not need a graph.

## Summary
- 410 nodes · 1396 edges · 23 communities (11 shown, 12 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS · INFERRED: 4 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Audio Mixing & CLI
- Text & Graphic Overlays
- Document & Prop Drawing
- Letter Physical Scenes
- Interior Set Props
- Skia Shading & City Views
- Character Look & Charts
- Base Shot Caching
- Timeline & Cue Mapping
- Puppet Actor & Animation
- Night Lighting & Vignette
- Table Shot & Camera
- Polygon & Bus Set
- Closeup Shot
- Crowd Shot
- Icon Shot
- ListItem Shot
- Wide & Walk Shots
- Counter Shot
- Map Shot
- Skyline Shot
- Set Foreground Depth
- Environment Setup Script

## God Nodes (most connected - your core abstractions)
1. `rect()` - 66 edges
2. `fp()` - 61 edges
3. `ink()` - 52 edges
4. `circ()` - 48 edges
5. `line()` - 47 edges
6. `label()` - 47 edges
7. `poly()` - 40 edges
8. `Shot` - 32 edges
9. `fit_size()` - 24 edges
10. `shape()` - 20 edges

## Surprising Connections (you probably didn't know these)
- `main()` --calls--> `rect()`  [EXTRACTED]
  scripts/preview_sets.py → engine/kit.py
- `set_black()` --calls--> `fp()`  [EXTRACTED]
  engine/sets.py → engine/kit.py
- `main()` --calls--> `label()`  [EXTRACTED]
  scripts/preview_sets.py → engine/kit.py
- `main()` --calls--> `fit_size()`  [EXTRACTED]
  scripts/preview_sets.py → engine/kit.py
- `stamp()` --calls--> `ink()`  [EXTRACTED]
  engine/fx.py → engine/kit.py

## Import Cycles
- None detected.

## Communities (23 total, 12 thin omitted)

### Community 0 - "Audio Mixing & CLI"
Cohesion: 0.05
Nodes (64): bass(), boom(), bp(), brush(), build(), ding(), hp(), hz() (+56 more)

### Community 1 - "Text & Graphic Overlays"
Cohesion: 0.08
Nodes (35): bubble(), lower_third(), number_badge(), poplabel(), ring(), stamp(), tag(), typed() (+27 more)

### Community 2 - "Document & Prop Drawing"
Cohesion: 0.10
Nodes (32): ink(), shape(), arrow(), doc_contract(), doc_letter(), doc_newspaper(), doc_phone(), doc_receipt() (+24 more)

### Community 3 - "Letter Physical Scenes"
Cohesion: 0.13
Nodes (24): circ(), line(), rect(), cabinet(), envelope(), install(), build_bg(), world() (+16 more)

### Community 4 - "Interior Set Props"
Cohesion: 0.13
Nodes (24): oval(), shade(), ic_coins(), banker_lamp(), calendar(), frame_pic(), monitor(), old_phone() (+16 more)

### Community 5 - "Skia Shading & City Views"
Cohesion: 0.24
Nodes (23): blur_begin(), fp(), hx(), linear(), sp(), doc_photo(), block(), city_view() (+15 more)

### Community 6 - "Character Look & Charts"
Cohesion: 0.21
Nodes (3): make_look(), Chart, Versus

### Community 8 - "Timeline & Cue Mapping"
Cohesion: 0.27
Nodes (4): fr(), G_after(), srange(), Timeline

### Community 9 - "Puppet Actor & Animation"
Cohesion: 0.28
Nodes (4): blink(), walk_legs(), __init__(), Actor

### Community 10 - "Night Lighting & Vignette"
Cohesion: 0.32
Nodes (6): add_light(), C(), col(), night(), radial(), vignette()

### Community 12 - "Polygon & Bus Set"
Cohesion: 0.33
Nodes (5): poly(), ic_house(), ic_target(), set_bus(), street_lamp()

## Knowledge Gaps
- **12 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `fp()` connect `Skia Shading & City Views` to `Audio Mixing & CLI`, `Text & Graphic Overlays`, `Document & Prop Drawing`, `Letter Physical Scenes`, `Interior Set Props`, `Puppet Actor & Animation`, `Night Lighting & Vignette`?**
  _High betweenness centrality (0.084) - this node is a cross-community bridge._
- **Should `Audio Mixing & CLI` be split into smaller, more focused modules?**
  _Cohesion score 0.05393939393939394 - nodes in this community are weakly interconnected._
- **Why does `Shot` connect `Base Shot Caching` to `Text & Graphic Overlays`, `Character Look & Charts`, `Table Shot & Camera`, `Closeup Shot`, `Crowd Shot`, `Icon Shot`, `ListItem Shot`, `Wide & Walk Shots`, `Counter Shot`, `Map Shot`, `Skyline Shot`?**
  _High betweenness centrality (0.062) - this node is a cross-community bridge._
- **Should `Text & Graphic Overlays` be split into smaller, more focused modules?**
  _Cohesion score 0.0803312629399586 - nodes in this community are weakly interconnected._
- **Why does `rect()` connect `Letter Physical Scenes` to `Text & Graphic Overlays`, `Document & Prop Drawing`, `Interior Set Props`, `Skia Shading & City Views`, `Polygon & Bus Set`?**
  _High betweenness centrality (0.060) - this node is a cross-community bridge._
- **Should `Document & Prop Drawing` be split into smaller, more focused modules?**
  _Cohesion score 0.10099573257467995 - nodes in this community are weakly interconnected._
- **Should `Letter Physical Scenes` be split into smaller, more focused modules?**
  _Cohesion score 0.12762762762762764 - nodes in this community are weakly interconnected._