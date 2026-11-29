# HANDOFF — Đã hoàn tất triển khai Engine 2.5D, chờ quyết định tích hợp

> Cập nhật ngày 2026-11-29. **Phần trạng thái này thay thế bản chụp cũ bên dưới.**

- Nhánh: `feat/engine-25d-overhaul`, chưa merge `main`, chưa push.
- Commit triển khai cuối: `c742da9` — universal inserts, audit, captioned stills và các bản sửa sau whole-branch review.
- Phase 1–4: đã triển khai đủ 12 task. Phase 4 Task 1 đã có tại `4d88bf4` trước khi tiếp nhận; không làm lại.
- Xác minh cuối: **85/85 unittest passing**, `-W error::ResourceWarning`, không có ResourceWarning; `git diff --check` sạch.
- Lệnh: từ `E:\video\2d-long-form`, chạy `..\local-tts\venv\Scripts\python.exe -W error::ResourceWarning -m unittest discover -s tests -v`.
- Không sửa `engine/timing.py`, `engine/audio.py` hay voice/timing của dự án thật.

## Kết quả mới

1. Sáu insert phổ quát: `hold_inspect`, `surface_slide`, `pour_spill`, `press_toggle`, `open_reveal`, `measure_compare`; giữ đủ tám action cũ. Hỗ trợ SVG dự án, smart states, cue, item options. `place`/`handover`/tool interactions cũng dùng registry cho prop mới và giữ hình vẽ nhỏ cũ khi phù hợp.
2. `python -m engine audit <P>` xuất JSON gồm missing props, noun gaps (xét shot hiện tại và hai shot liền kề), static actions, monotony, summary. Từ điển vi/en/fr/de; biết một số vật được vẽ ngầm trong built-in insert/letter_scene. Đây là kiểm tra theo cụm từ, cần người duyệt hình.
3. `stills`: footer 76px với kind/set/time và tối đa hai dòng lời trong `script.txt`, cắt bằng dấu `…`; cảnh im lặng có `[silent card]`.
4. Cập nhật SKILL, story-format và MASTER-PROMPT: `props → audit → stills → render`. `VERSION = rm11-universal-audit` làm mất hiệu lực cache render cũ.

## Whole-branch review và sửa lỗi

Reviewer độc lập đã kiểm tra toàn nhánh so với `5aeb56c`, đọc cả spec/plan và working tree. Đã xử lý đủ 7 phát hiện P1/P2 bằng test RED → GREEN, rồi chạy lại toàn suite:

- Kẹp lại viewport sau whip/shake ở cảnh nghiêng, tránh góc đen khi chuyển cảnh.
- Khôi phục bitmap nền đầy đủ cho custom shot gọi `draw_bg()`/`self.bg`; world compositor tiếp tục dùng các plane riêng.
- Freeze/weather áp dụng cho POV foreground, split và crowd; hero được miễn freeze vẫn chuyển động.
- Actor và prop hỗ trợ `z_y`, layer `behind_counter`/`behind`/`fore`; giữ thứ tự mặc định của prop cũ.
- Audit ghi nhận các đồ vật được built-in vẽ ngầm như đồng hồ trong bench_work và phong bì trong letter_scene.
- Interactions chấp nhận prop từ registry, gồm SVG dự án.
- `pour_spill` chỉ quay thân cốc một lần, dòng chất lỏng bắt đầu tại miệng cốc.

Các lỗi phụ đã sửa: SVG thiếu viewBox dùng kích thước số ban đầu; props QA chịu được XML lỗi; bỏ project_dir/depth metadata khỏi prop options; nullable color/weather intensity/freeze cue; đóng file cache khẩu hình và CLI timing; thu thập prop defaults/options/split panels. Bổ sung preset camera `top_down` (khung cao, zoom tối thiểu 1.3).

## Nghiệm thu hình và hiệu năng

- Dự án QA riêng (không đụng audio/timing dự án thật): `.superpowers/qa-project`, 12 shot. Chạy thành công cả CLI `props`, `audit`, `stills`; **0 missing props, 0 noun gaps, 0 static actions**. Bốn monotony warnings là do cố tình xếp sáu insert liên tiếp để so sánh.
- Đã mở và kiểm tra [sheet QA](.superpowers/qa-project/work/sheet_1.jpg): đủ action mới, OTS/POV/split, world tilt, rain/snow/freeze, phụ đề tiếng Việt và silent card.
- Dự án `work/dong-ho-cham-10-phan-tram`: props thành công; audit cuối: 40 shot, 10 prop, **0 missing props, 9 noun gaps, 1 static action, 1 monotony**. Đây là cảnh báo nội dung của storyboard hiện có, chưa chỉnh storyboard trong công việc engine này.
- CLI stills của dự án thật từ chối vì timing fingerprint cũ/không khớp. Giữ nguyên chốt kiểm tra; không align lại. Đã tạo và mở [ảnh chẩn đoán dùng timing đang lưu](work/dong-ho-cham-10-phan-tram/work/review_stored_timing_1.jpg) cho shot 0,4,15,30. Ảnh này không chứng nhận đồng bộ audio.
- Benchmark cảnh street/day một actor, 720p, 3 lượt × 60 frame: median nền `5aeb56c` khoảng 0.1643s/frame; bản hiện tại khoảng 0.1743s/frame (~6.1% chậm hơn, dưới ngưỡng 20% trên cảnh này). Đây là phép đo cục bộ một cảnh, không phải benchmark toàn phim; lượt nền có thời gian chạy chồng với phần cuối của test suite.
- Log kiểm thử, benchmark, audit và script tạo QA nằm trong `.superpowers/` (git-ignored).

## Quyết định đã áp dụng khi tiếp nhận

- Tiếp tục checkout/nhánh riêng đã được bàn giao; không tạo thêm worktree. Dùng PowerShell/Python thay các script Bash của workflow vì MSYS bị sandbox chặn. Đổi cách bookkeeping, không đổi yêu cầu kiểm thử.
- Gộp Task 2/3 và bản sửa review trong một commit vì cùng sửa prop collection và cùng file test; việc tách task vẫn được ghi vào ledger.
- Audit dùng cụm từ có dấu/ràng buộc từ; với ô/dù dùng cụm như “chiếc ô”, “cây dù” để tránh báo nhầm liên từ “dù”. Hệ quả: có thể bỏ sót cách gọi ngắn hoặc ít gặp.
- Chỉ ghi nhận đồ vật vẽ ngầm của built-in đã biết; custom drawing tùy ý vẫn cần xem ảnh. Chưa thể chứng nhận độ phủ ngữ nghĩa hoàn toàn bằng audit.
- Không tái căn lời dự án mẫu vì phạm vi bảo toàn audio/timing. Cần align lại có chủ đích trước khi render lại dự án đó.

## Minor còn để lại sau triage

Các mục sau không chặn phần triển khai, vẫn cần xem xét nếu muốn đánh bóng thêm: pivot khói mug lệch khoảng 10px; fallback vehicle không rõ loại dùng car thay vì bus; street chưa khai bbox cây trong fixtures; import fx_mod thừa trong test; góc angle phi chuỗi/actor x:null chưa đồng bộ toàn bộ guard; chưa thêm test riêng khởi tạo rot=15; độ lệch nhỏ baseline/bbox poplabel. Test hiện có đã bao phủ góc nghiêng 20/30 độ và transition ở 25 độ.

**Bước tiếp theo cần người dùng quyết định:** merge vào `main`, push/tạo PR, hoặc giữ nguyên nhánh. Không tự merge, xóa nhánh hay push.

---

# Bản chụp bàn giao cũ — chỉ giữ làm lịch sử

# HANDOFF — Tiến độ Cải tổ Engine Video 2.5D (`2d-long-form`)

> **Thời điểm chụp trạng thái:** `2026-11-29 18:00 (+07:00)`  
> **Mục đích:** Bàn giao đầy đủ ngữ cảnh để **Codex** tiếp tục triển khai liền mạch đúng thiết kế và quy trình khi phiên trước hết quota.

---

## 0. Thông tin Khởi động Nhanh cho Codex (Quick Resume)

- **Repository root:** `E:\video`
- **Nhánh đang làm việc:** `feat/engine-25d-overhaul` (tách từ commit nền `5aeb56c` trên `main` — giữ `main` sạch để rollback an toàn).
- **Commit sạch mới nhất đã review xong:** `a5afe0b` (**62/62 unit tests passing** — toàn bộ Phase 1, Phase 2, Phase 3 đã hoàn tất).
- **Working tree hiện tại:** Sạch (chỉ có file `HANDOFF.md` chưa track).
- **Python môi trường chuẩn (Windows):** `E:\video\local-tts\venv\Scripts\python.exe` (không có `pytest`, dùng `unittest` tích hợp sẵn).
- **Lệnh chạy test chuẩn (luôn chạy từ `E:\video\2d-long-form`):**
  ```powershell
  Push-Location E:\video\2d-long-form
  ..\local-tts\venv\Scripts\python.exe -W error::ResourceWarning -m unittest discover -s tests -v
  Pop-Location
  ```
  *(Lưu ý: 1 cảnh báo `ResourceWarning` cũ có sẵn từ trước ở `engine/shots.py:load_custom_shots` trong `test_story_templates.py` khi chạy không có filter; mọi code/test mới đều bắt buộc dùng `with open(...)` và pass sạch với `-W error::ResourceWarning`.)*
- **Các tài liệu chuẩn (đọc trước khi tiếp tục):**
  - Thiết kế tổng thể (Spec): `docs/superpowers/specs/2026-11-29-engine-25d-scene-prop-overhaul-design.md`
  - Lộ trình Master: `docs/superpowers/plans/2026-11-29-overhaul-roadmap.md`
  - Plan từng Phase:
    - Phase 1 (xong): `docs/superpowers/plans/2026-11-29-phase1-prop-engine-visual-qa.md`
    - Phase 2 (xong): `docs/superpowers/plans/2026-11-29-phase2-25d-layers-depth-sets.md`
    - Phase 3 (xong): `docs/superpowers/plans/2026-11-29-phase3-cinematic-camera-framing.md`
    - Phase 4 (chưa làm — bắt đầu ngay từ Task 1): `docs/superpowers/plans/2026-11-29-phase4-world-modifiers-story-audit.md`
  - Sổ theo dõi SDD (git-ignored): `.superpowers/sdd/engine-25d-overhaul/progress.md`
  - Brief đã chuẩn bị sẵn cho Task tiếp theo: `.superpowers/sdd/engine-25d-overhaul/p4-task-1-brief.md`

### Bước ĐẦU TIÊN khi Codex tiếp nhận
1. Chạy `git -C E:\video status --short` và `git -C E:\video log --oneline -n 5` để xác nhận trạng thái.
2. Đọc `.superpowers/sdd/engine-25d-overhaul/p4-task-1-brief.md` và triển khai ngay **Phase 4 — Task 1** (`engine/modifiers.py`), sau đó lần lượt làm **Phase 4 — Task 2**, **Phase 4 — Task 3**, và **Final Review toàn nhánh**.

---

## 1. Đã làm xong & Đã qua Review (9 / 12 Tasks — Hoàn tất Phase 1, 2, 3)

| Giai đoạn | Task | Commit(s) | Nội dung đã hoàn tất | Trạng thái |
| :--- | :--- | :--- | :--- | :--- |
| **Baseline** | Nền tảng | `5aeb56c` | Commit trạng thái gốc lên `main`, rẽ nhánh `feat/engine-25d-overhaul` (15/15 baseline tests). | Done |
| **Phase 1 — Task 1** | Prop Loader & Cache | `e49a33f`, `6a27be5` | Tạo `2d-long-form/engine/assets.py`: `SAFE_PROP_RE`, `resolve_prop_source` (`project_svg` → `project_png` → `core_svg` → `smart` → `legacy` → `missing`), `load_raster_prop` (`skia.SVGDOM` tự chuẩn hóa `viewBox` + bucket cache `(256, 384, 512, 768)`), `project_assets_digest`. | Done & Review clean |
| **Phase 1 — Task 2** | Smart Props & 10 Ink SVGs | `bccbc74` | Tạo `2d-long-form/engine/smart_props.py` (`smart_clock`, `smart_mug`, `smart_screen`, `smart_vehicle`), 10 SVG chuẩn viền mực `#18161B` trong `2d-long-form/assets/props/`, nâng cấp `draw_prop` trong `engine/props.py` (thẻ `MISSING: <name>` khi thiếu prop). | Done & Review clean |
| **Phase 1 — Task 3** | Visual Prop QA & Lint | `976fc28` | Thêm `collect_story_props`, `validate_story_props`, `render_props_sheet`; CLI `python -m engine props <P>` xuất `props_sheet.jpg`; truyền `project_dir` qua `Timeline`/`shots.py`/`fx.py`; đưa `assets_digest` vào `render.seg_hash`. (31/31 tests pass). | Done & Review clean |
| **Phase 2 — Task 1** | 2.5D Multi-Plane Cache | `74b568e` | Tạo `2d-long-form/engine/layers.py` (`SceneLayers`, `build_scene_layers`, `actor_sort_y`, `composite_world` với parallax `far=0.82`, `mid=1.0`, `occluders` sắp theo `z_y`, `fg=1.12`); giữ nguyên chữ ký 2 tham số `Shot.world(self, c, t)` bằng `shot._cam_offset` trong `render.py`. (38/38 tests pass). | Done & Review clean |
| **Phase 2 — Task 2** | Multi-Plane Sets & Safe-Zones | `1a97867`, `c0819f6` | Thêm `draw_set_flat` (`Medium`, `Closeup`, `preview_sets.py`); tách `occluders`/`far_fn`/`signs`/`fixtures` cho các set chính (`cafe`, `office`, `home`, `workshop`, `post_counter`, `station_room`, `keeper_house`, `hospital`, `market`, `station`, `street`); sửa đèn che biển `CÀ PHÊ` & cột che biển `GA TÀU`; thêm `is_behind_seat`; xuất lại toàn bộ 33 ảnh `preview-sets/`. (42/42 tests pass). | Done & Review clean |
| **Phase 2 — Task 3** | WCAG Contrast & Safe Placement | `978f4b9` | Thêm `luminance`, `contrast_ratio`, `ensure_readable_style`, `avoid_boxes` trong `engine/fx.py`; nối vào `Shot.over`, `Icon.world`, `Counter.world`; nâng `render.VERSION = "rm8-layers-contrast"`. (48/48 tests pass). | Done & Review clean |
| **Phase 3 — Task 1** | Camera Solver & Angles | `0a1eeab` | Tạo `2d-long-form/engine/camera.py` (`ANGLES`, `solve_actor_layout` bố cục 1/3 + `lead_room`, `apply_angle_offset` tự tăng zoom & kẹp góc xoay); nối vào `Shot.camera` và `Wide.__init__`. (55/55 tests pass). | Done & Review clean |
| **Phase 3 — Task 2** | `OTS` & `POV` Shots | `8735bb1` | Thêm `OTS` (cận qua vai hội thoại, validate `who`/`fore_who` khác nhau) và `POV` (góc nhìn thứ nhất có/không có `item` cầm tay qua `draw_prop`) vào `engine/shots.py` và `KINDS`. | Done & Review clean |
| **Phase 3 — Task 3** | `Split` Screen & Variety Lint | `a5afe0b` | Thêm `Split` (2 khung cảnh song song), cho phép `ots`/`pov`/`split` trong `templates.py`, cập nhật `WORLD`/`DEFAULT_SET` và `load_project` trong `render.py`, thêm `check_framing_variety(tl)` trong `camera.py` + `Timeline`. (62/62 tests pass). | Done & Review clean |

---

## 2. Chưa làm (3 / 12 Tasks — Toàn bộ Phase 4 + Review cuối & Nghiệm thu)

### 2.1. Phase 4 — Task 1: World Modifiers (`world_tilt`, `weather`, `time_fx`)
- **Brief sẵn có:** `.superpowers/sdd/engine-25d-overhaul/p4-task-1-brief.md`
- **Plan chi tiết:** `docs/superpowers/plans/2026-11-29-phase4-world-modifiers-story-audit.md` (Task 1)
- **Files:** Tạo `2d-long-form/engine/modifiers.py`, `2d-long-form/tests/test_phase4_modifiers_audit.py`; sửa `2d-long-form/engine/shots.py`, `2d-long-form/engine/render.py`
- **Cần làm:**
  - `resolve_modifiers(story, spec)` (gộp cấp dự án + override/xóa cấp shot).
  - `effective_time(mod, t, t0, entity_id=None)` (`freeze` kèm `except: [...]`, `slow_mo`, `timelapse`).
  - `tilt_camera_adjust(mod, u, z, rot)` (tự nâng zoom để khung xoay tới `25°` không hở góc đen) + `slide_offset(mod, t, slide_t)`.
  - `draw_weather(c, mod, t, seed)` (`rain`, `storm`, `snow`, `fog`, `dust`, `power_outage` bằng vector nhẹ `<= 140` primitives/frame, không blur toàn khung).
  - Đưa `story.get("modifiers")` vào `render.seg_hash`.

### 2.2. Phase 4 — Task 2: 6 Hành động `insert` Phổ quát với Mọi Prop
- **Plan chi tiết:** `docs/superpowers/plans/2026-11-29-phase4-world-modifiers-story-audit.md` (Task 2)
- **Files:** Sửa `2d-long-form/engine/inserts.py`, `2d-long-form/tests/test_phase4_modifiers_audit.py`
- **Cần làm:**
  - Giữ nguyên 8 action cũ (`drawer_pull`, `envelope`, `note_read`, `hand_write`, `slot_drop`, `counter_item`, `bench_work`, `window_travel`).
  - Bổ sung 6 action phổ quát gọi `draw_prop(..., project_dir=self.tl.project_dir, **item_opts)`:
    - `hold_inspect`, `surface_slide`, `pour_spill`, `press_toggle`, `open_reveal`, `measure_compare`.

### 2.3. Phase 4 — Task 3: Script-Captioned `stills`, `engine audit <P>` & Cập nhật Docs/Prompts
- **Plan chi tiết:** `docs/superpowers/plans/2026-11-29-phase4-world-modifiers-story-audit.md` (Task 3)
- **Files:** Tạo `2d-long-form/engine/audit.py`; sửa `2d-long-form/engine/render.py`, `2d-long-form/engine/__main__.py`, `2d-long-form/SKILL.md`, `2d-long-form/references/story-format.md`, `MASTER-PROMPT.txt`, `2d-long-form/tests/test_phase4_modifiers_audit.py`
- **Cần làm:**
  - `audit_project(project_dir)` kiểm tra: prop thiếu, độ phủ danh từ đồ vật cụ thể (tính cả shot kế cận `i-1`/`i+1` để tránh báo giả), hành động tĩnh, đơn điệu góc máy.
  - CLI `python -m engine audit <P>` trong `engine/__main__.py`.
  - Nâng cấp `render.stills`: tăng footer mỗi ô lên ~`76 px`, in `#i kind [set]  12.4s` ở dòng 1 và 1–2 dòng trích lời thoại `script.txt` (hoặc `[silent card]` khi `sents == []`) ngay bên dưới mỗi khung ảnh.
  - Cập nhật `SKILL.md`, `references/story-format.md`, `MASTER-PROMPT.txt` theo quy trình 3 cổng kiểm duyệt: `props` (`props_sheet.jpg`) → `audit` → `stills` (có phụ đề lời thoại) → `render`.

### 2.4. Final Whole-Branch Review, Triage Minor Findings & Nghiệm thu Thực chiến
1. **Chạy toàn bộ `unittest discover -s tests -v`** và xác nhận xanh 100%.
2. **Triage & xử lý (nếu đáng sửa trước khi merge) danh sách Minor đã ghi nhận từ các vòng review trước:**
   - `engine/assets.py:78-81`: Nếu SVG có `width`/`height` dạng số nhưng thiếu `viewBox`, suy ra `viewBox="0 0 W H"` trước khi ghi đè `width`/`height` bằng `bucket`.
   - `engine/assets.py:135-136,337-341`: Loại `"project_dir"` trong `_PROP_LAYOUT_KEYS`/`_ICON_LAYOUT_KEYS` và bắt thêm `ET.ParseError` trong `render_props_sheet`.
   - `engine/smart_props.py:803-804,1086-1088`: Khớp tâm xoay khói cà phê với pivot `(0, 10)` của ly; đồng bộ fallback `smart_vehicle`.
   - `engine/sets.py:510`: Thêm bbox của `organic_tree` vào `fixtures` của `street`.
   - `engine/shots.py:773-782,824,859`: Dùng `opts.setdefault("rot", ...)` trong `POV.world`, `self.spec.get("color") or "#F3E6C8"` phòng trường hợp `"color": null`; dọn `fx_mod` import thừa ở `tests/test_phase2_layers_depth.py:492`.
   - `engine/shots.py:961` (`load_custom_shots`): Đổi `open(path, "rb").read()` sang `with open(path, "rb") as fh:` để toàn bộ test suite chạy sạch 0 `ResourceWarning`.
   - `engine/render.py` / `engine/camera.py`: `panel.get("chars") or []` trong `render.py` và `str(raw_angle or "eye")` trong `camera.py`.
   - `tests/test_phase3_camera_shots.py`: Thêm case `rot=15.0` để test trực tiếp nhánh tăng zoom khi xoay lớn trong `apply_angle_offset`.
3. **Kiểm chứng thực chiến trên dự án mẫu** (ví dụ `work/dong-ho-cham-10-phan-tram`):
   - Chạy `python -m engine props ..\work\dong-ho-cham-10-phan-tram`
   - Chạy `python -m engine audit ..\work\dong-ho-cham-10-phan-tram`
   - Chạy `python -m engine stills ..\work\dong-ho-cham-10-phan-tram --shots 0,4,15,30` và mở ảnh `sheet_1.jpg` kiểm tra trực quan.
4. **Hỏi người dùng trước khi merge** nhánh `feat/engine-25d-overhaul` vào `main` (không tự ý xóa nhánh hay push remote nếu chưa được xác nhận).

---

## 3. Ràng buộc Cốt lõi Không được Phá vỡ (Invariants)

1. **Tương thích ngược 100%:** Các dự án cũ không khai báo `template`, `angle`, `modifiers`, `layer` vẫn chạy `plan`, `stills`, `render` bình thường; chữ ký `Shot.world(self, c, t)` không đổi.
2. **Hiệu năng CPU Skia:** Không parse SVG/XML, không decode PNG, không full-frame blur theo từng frame; mọi nền tĩnh (`far`, `mid`, `occluders`, `fg`) cache 1 lần trong `Shot.prepare()`, SVG/PNG cache 1 lần theo `(norm_path, mtime_ns, bucket)`.
3. **Cache invalidation:** Mọi thay đổi ở `assets/`, `custom_shots.py`, `template`, `modifiers`, hoặc `VERSION` đều phải đi vào `render.seg_hash`.
4. **Không sửa audio/timing:** Không chạm vào `timing.py` (ASR), `audio.py` (`-14 LUFS`), hay cắt/sửa `voice.*`.
5. **Báo cáo với người dùng bằng tiếng Việt** (xưng `em` — gọi `anh`).
