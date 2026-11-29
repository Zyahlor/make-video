# Thiết kế Hệ thống Template Engine & Dàn cảnh Khớp Lời Thoại (`2d-long-form`)

## 1. Mục đích và Lý do (Intent & Why)

Hiện tại engine `2d-long-form` có lõi căn lời ASR (`timing.py`), timeline, ánh sáng ban đêm/chiều/ngày, render song song NVENC và xử lý âm thanh `-14 LUFS` hoạt động tốt, nhưng **tầng dàn cảnh (`shots`, `sets`, `props`, `kit`) đang mang ngữ pháp thuyết trình / tài chính (infographic)**: nhân vật chỉ đứng thẳng nhìn camera, đạo cụ hiện lơ lửng không điểm tựa, mọi giấy tờ rơi vào mẫu công văn A4 (`doc_letter`), và lạm dụng chữ pop-up neon / bộ đếm số lớn.

Khi áp dụng vào các dòng nội dung kể chuyện (chuyện đời sống/gia đình như *Lá thư vòng quanh thế giới*, sinh tồn/giả định như *Công ty xác sống*, hoặc truyện tâm lý/triết lý), người xem nghe lời thoại tả hành động vật lý cụ thể (*dọn tủ gỗ, kéo ngăn dưới, phong bì trượt đến mũi giày, đặt thư lên quầy rồi biến mất, ông Hải dừng tay trên tua vít rồi ngồi xuống, ông Minh đặt tay lên vai Hải nhìn ra biển*) nhưng trên màn hình lại thấy nhân vật đứng đơ ngoài phố kèm chữ nổi — gây cảm giác **lời một đằng, hình một nẻo**. Ngược lại, cách viết code tọa độ cứng cho riêng một phim (`engine/letter_scenes.py`) không tái sử dụng được cho các dự án tiếp theo.

Thiết kế này bổ sung **Hệ thống Template theo thể loại + Bộ Rig hành động có điểm neo + Nhóm Shot cận cảnh vật thể (`insert`) tham số hóa** ngay trên chung một engine `2d-long-form`, giúp hình ảnh diễn đúng hành động trong lời thoại chỉ bằng `story.json` mà vẫn giữ 100% tương thích ngược.

---

## 2. Mục tiêu, Phi mục tiêu và Phản mục tiêu

### Mục tiêu (Goals)
1. **Chế độ Template cấp dự án (`"template"` trong `story.json`)**:
   - `"story"` (kể chuyện đời sống, gia đình, giả định, sinh tồn): ưu tiên hành động vật lý, tương tác nhân vật, cận cảnh vật thể (`insert`) và chữ thuộc thế giới truyện (biển hiệu, mặt thư, trang giấy, màn hình); chặn/cảnh báo các yếu tố infographic lệch tông (`poplabel` chữ neon, `counter`, `chart`, `versus`, mẫu công văn `doc_letter`).
   - `"explainer"` (tài chính, tin nóng, giải thích kiến thức): mở toàn bộ đồ họa thuyết trình (`chart`, `counter`, `versus`, `list`, `table`, `poplabel`, `stamp`, `map`).
   - `"essay"` (tâm lý, triết lý lồng trong truyện): dùng quy tắc `"story"` cho các chặng kể chuyện và cho phép `versus`, `list`, `title` câu hỏi ở các chặng phân tích tâm lý/triết học.
   - Không khai báo `"template"` (`None` / `"legacy"`): giữ nguyên hành vi cũ 100% cho các dự án đã có.
2. **Điểm neo vật lý trong bối cảnh (`anchors` trên `SETS`) & Bối cảnh nội thất kể chuyện**:
   - Mọi bối cảnh có bàn, quầy, ghế, cửa sổ, hòm thư hoặc sàn đều trả về `anchors: dict[str, tuple[float, float]]` trong `info` (ví dụ `bench`, `counter`, `table`, `chair`, `sofa`, `window`, `floor_center`, `slot`). Đạo cụ trong `wide` có thể đặt `"on": "<anchor>"` để nằm đúng mặt phẳng vật lý thay vì bay lơ lửng.
   - Bổ sung 4 bối cảnh kể chuyện dùng chung vào `SETS` (cùng `lighthouse` và `coast` đã thêm, tổng cộng cập nhật đầy đủ vào `scripts/preview_sets.py`):
     - `workshop`: tiệm/xưởng sửa đồ thủ công (bàn thợ, dụng cụ, đồng hồ, tủ gỗ có ngăn kéo).
     - `post_counter`: quầy giao dịch / bưu điện nội thất (mặt quầy gỗ, bản đồ treo tường, kệ bưu phẩm).
     - `station_room`: phòng thư / phòng trực ga tàu (cửa sổ nhìn ra đường ray tuyết rơi, bàn phân loại thư, băng ghế).
     - `keeper_house`: căn nhà nhỏ dưới chân hải đăng / vùng biển (cửa sổ nhìn ra biển đêm/sương thay vì chung cư thành phố, bàn gỗ sửa đồ, ghế ngồi).
3. **Diễn xuất cơ thể & tương tác có đích (`Actor` + `interactions.py`)**:
   - Tư thế thân người (`posture`): `"stand"` (mặc định), `"sit"` (ngồi trên ghế/sofa/băng ghế, gập chân tự nhiên), `"kneel"` (quỳ/cúi thấp thao tác ngăn tủ dưới hoặc sàn), `"walk"`.
   - Hướng nhìn cơ thể (`view`): `"front"` (mặc định 3/4 trước), `"back"` (quay lưng / 3/4 sau nhìn ra biển, cửa sổ, bảng hiệu mà không vẽ mắt/miệng phía sau gáy).
   - Tương tác tay khớp khuỷu giới hạn tầm với (`action` trong `chars` hoặc cấp shot):
     - `reach` / `work`: một cánh tay có khớp khuỷu gắn chặt vào vai nhân vật (`hide_right_arm`/`hide_left_arm`), vươn tới tọa độ `target` hoặc `anchor` (giới hạn độ dài `2 * bone`, không bao giờ đứt lìa khỏi vai hay kéo giãn vô lý), có thể cầm đạo cụ nhỏ (`tool`: `envelope`, `screwdriver`, `cloth`, `pen`, `cup`, `key`).
     - `handover`: nhân vật A trao vật (`prop`: `envelope`, `key`, `photo`, `book`) sang tay nhân vật B theo tiến trình `at` (từ/cụm từ trong câu).
     - `place` / `vanish`: nhân vật đặt vật lên `anchor` (quầy/bàn), hoặc vật trên `anchor` biến mất sau cue `at` (ví dụ khi nhân vật quay lưng đi rồi quay lại).
     - `shoulder_touch`: nhân vật A đặt bàn tay lên vai nhân vật B (ví dụ cảnh chia sẻ/an ủi nhìn ra biển).
4. **Shot Cận cảnh Hành động & Vật thể tham số hóa (`kind: "insert"`)**:
   - Thay thế hoàn toàn nhu cầu dùng `table` công văn A4 cho phim kể chuyện bằng 8 mẫu cận cảnh vật lý (`insert_type` / `action`), hoạt động với mọi truyện thông qua tham số JSON:
     1. `drawer_pull`: cận cảnh tủ gỗ mở ngăn kéo tại cue `at`, vật thể (`envelope` / `photo` / `key` / `box`) rơi và trượt trên sàn tới mũi giày.
     2. `envelope`: cận cảnh phong bì thật (mặt trước `side: "front"` hoặc mặt sau `side: "back"`, nắp đóng hoặc mở `opened: true`, tem năm `stamp_year`, địa chỉ viết tay `lines`, con dấu bưu điện đóng chồng `postmarks: [{"shape": "circle"|"ship"|"mountain", "text": "...", "at": "..."}]`).
     3. `note_read`: cận cảnh tờ giấy thư ngả màu đặt trên bàn/tay cầm, hiện từng dòng chữ viết tay `lines` theo tiến độ câu đọc (hoặc cue `at` từng dòng).
     4. `hand_write`: cận cảnh từ trên xuống bàn tay cầm bút viết từng dòng `lines` lên giấy thư, tuỳ chọn dán tem tại cue `stamp_at`.
     5. `slot_drop`: cận cảnh bàn tay đưa phong bì/thẻ đút vào khe hòm thư/khe cửa tại cue `at` (vật thu nhỏ/khuất dần vào khe kèm âm thanh).
     6. `counter_item`: cận cảnh mặt quầy/bàn với bàn tay đặt vật xuống hoặc vật biến mất khi khung hình cắt/chuyển tại cue `at`.
     7. `bench_work`: cận cảnh bàn tay cầm dụng cụ (`screwdriver`, `cloth`, `pen`) đang thao tác trên vật thể (`radio`, `clock`, `box`) rồi dừng lại tại cue `stop_at`.
     8. `window_travel`: cảnh phương tiện di chuyển (`train`, `bus`, `ship`) nhìn từ ngoài vào các ô cửa sáng đèn lướt qua hoặc nhìn qua khung cửa sổ thấy cảnh/tuyết trôi qua.
5. **Van thoát hiểm cho cảnh cực đặc thù (`<project>/custom_shots.py`)**:
   - Nếu một dự án có file `<project>/custom_shots.py` định nghĩa `register(Shot, Actor, KINDS)`, engine tự nạp riêng cho dự án đó (và tính hash nội dung file vào `seg_hash` để tự vô hiệu hóa cache khi sửa code cảnh riêng), không làm phình `engine/` chung. Giữ `engine/letter_scenes.py` hiện có để không làm gãy `la-thu-vong-quanh-the-gioi-v2` và `v3`.
6. **Cổng kiểm khớp nghĩa Lời thoại ↔ Hình ảnh (`Semantic & Template Lint`)**:
   - `engine plan` kiểm tra: (a) vi phạm quy tắc `template` (ví dụ dùng `poplabel`, `counter`, `doc_letter` trong `"template": "story"`), (b) câu có động từ hành động vật lý mạnh (*kéo, rơi, đặt, đưa, mở, viết, thả, ngồi, nhìn ra...*) nhưng shot chỉ là nhân vật đứng tĩnh `pose: "idle"/"think"` không có `action`, `beats`, `walk` hay `insert`, (c) tham chiếu `anchor` hoặc `insert` thiếu tham số bắt buộc.
   - Cập nhật `SKILL.md`, `references/story-format.md` và `MASTER-PROMPT.txt` bắt buộc lập **Bảng ánh xạ Câu → Hành động khung hình** trước khi xuất `story.json`.
7. **Nghiệm thu thực chiến trên `work/la-thu-vong-quanh-the-gioi`**:
   - Viết lại `work/la-thu-vong-quanh-the-gioi/story.json` sang `"template": "story"` dùng đúng các `insert`, `anchors`, `posture` (`sit`, `kneel`, `back`), `handover`, `shoulder_touch` và 4 set nội thất mới; render lại Full HD 1080p và đối chiếu từng chặng câu thoại với khung hình thực tế.

### Phi mục tiêu (Non-goals)
- Không thay đổi bộ nhận diện giọng nói ASR (`timing.py`), cách ghép âm thanh/LUFS (`audio.py`) hay pipeline Korva TTS.
- Không chuyển sang engine 3D, xương lưới phức tạp (skeletal mesh deformation) hay dùng ảnh/video stock ngoài.

### Phản mục tiêu (Anti-goals — coi là thất bại dù code không lỗi)
- Nhân vật đứng ngoài đường phố trong khi lời kể tả cảnh bên trong tiệm, phòng thư hoặc nhà riêng.
- Đạo cụ (radio, phong bì, hòm thư, sách) lơ lửng giữa không trung không nằm trên `anchor` hoặc trong tay nhân vật.
- Cánh tay vươn tới đồ vật bị đứt rời khỏi vai hoặc dài gấp đôi cơ thể.
- Xuất hiện giấy công văn A4 logo tròn xanh, chữ neon pop-up hoặc bộ đếm số kiểu tài chính trong một phim `"template": "story"`.

---

## 3. Ràng buộc Kỹ thuật & Hiệu năng (Constraints)

1. **Tương thích ngược**: Mọi dự án cũ không khai báo `"template"` (`examples/marshmallow`, `la-thu-vong-quanh-the-gioi-v2`, `v3`) phải chạy `plan` và `stills` không lỗi.
2. **Hiệu năng CPU Skia**:
   - Nền tĩnh của 4 set mới và nền tĩnh của `insert` phải vẽ một lần trong `Shot.prepare()` (`build_bg`), tận dụng hệ thống cache `bg`, `mask` (`night`), `glow` sẵn có.
   - Tuyệt đối không thêm full-frame blur, shader toàn màn hình hay xoay ảnh toàn khung hình theo từng frame.
3. **Đồng bộ Preview & Cache**:
   - `set(NAMES) == set(SETS)` trong `2d-long-form/scripts/preview_sets.py` phải luôn đúng (tất cả 33 set xuất đủ ảnh preview).
   - Mọi thay đổi ở tham số `template`, `insert`, `interactions` hoặc `custom_shots.py` phải đi vào `seg_hash` để render lại đúng các đoạn bị ảnh hưởng.
4. **Kiểm thử trên Windows**: Môi trường Python chuẩn là `E:\video\local-tts\venv\Scripts\python.exe`, chạy test bằng `unittest` tích hợp sẵn (không phụ thuộc `pytest`).

---

## 4. Các phương án đã cân nhắc (Approaches)

1. **Phương án 1 (Đã chọn)**: Xây dựng `template` (`story` | `explainer` | `essay`) + Bộ Rig hành động có điểm neo (`anchors`, `posture`, `view`, `reach`/`handover`/`shoulder_touch`) + Shot `"insert"` 8 hành động cận cảnh tham số hóa ngay trong core `2d-long-form/engine/`, kèm hook tuỳ chọn `<project>/custom_shots.py`.
   - *Lý do chọn:* Giải quyết tận gốc sự lệch pha lời–hình bằng dữ liệu JSON tái sử dụng được cho hàng loạt video tiếp theo, giữ phong cách nét mực đồng nhất và kiểm soát được chất lượng hình học bằng unit test.
2. **Phương án 2 (Loại làm trục chính, chỉ giữ làm hook phụ)**: Mỗi video tự sinh code Skia riêng kiểu `letter_scenes.py`.
   - *Lý do không chọn làm trục chính:* Tốn công code/debug tọa độ lại từ đầu cho mỗi video, dễ phát sinh lỗi tay rời vai, lệch tỷ lệ và không kiểm chứng tự động được.
3. **Phương án 3 (Loại)**: Chỉ thêm icon/set tĩnh và siết câu chữ trong prompt.
   - *Lý do loại:* Không thể diễn tả các động từ vật lý trong câu chuyện (ngồi, quay lưng, mở ngăn kéo, trao thư, đặt tay lên vai).

---

## 5. Thiết kế Giao diện Dữ liệu (`story.json` Mở rộng)

### 5.1 Khai báo cấp dự án
```json
{
  "title": "La Thu Vong Quanh The Gioi",
  "template": "story",
  "mood": "calm",
  "cast": { ... },
  "shots": [ ... ]
}
```

### 5.2 Nhân vật & Tương tác trong `wide` (`chars` + `interactions`)
```json
{
  "kind": "wide",
  "s": [60, 61],
  "set": "coast",
  "time": "dusk",
  "chars": [
    {"id": "minh", "x": 780, "view": "back", "emotion": "calm"},
    {"id": "hai", "x": 1020, "view": "back", "emotion": "calm"}
  ],
  "interactions": [
    {"kind": "shoulder_touch", "from": "minh", "to": "hai", "at": "đặt tay"}
  ]
}
```
Các trường mới tùy chọn trên phần tử trong `chars`:
- `"posture"`: `"stand"` (mặc định) | `"sit"` | `"kneel"` (hỗ trợ đổi trong `beats`: `{"at": "ngồi xuống", "posture": "sit"}`).
- `"view"`: `"front"` (mặc định) | `"back"` (quay lưng nhìn về hậu cảnh: biển, cửa sổ, ngọn hải đăng).
- `"seat"`: tên điểm neo ghế trong set (ví dụ `"chair"`, `"sofa_left"`, `"bench"`), tự động căn `x, y` theo `anchors` của set nếu không truyền `x`.

Các phần tử trong `"interactions"` (danh sách trên shot `wide`):
- `{"kind": "work", "who": "hai", "anchor": "table", "tool": "screwdriver", "stop_at": "dừng lại"}`
- `{"kind": "handover", "from": "an", "to": "hai", "item": "envelope", "at": "đưa phong bì"}`
- `{"kind": "place", "who": "postal", "anchor": "counter", "item": "envelope", "at": "đặt thư", "vanish_at": "biến mất"}`
- `{"kind": "shoulder_touch", "from": "minh", "to": "hai", "at": "đặt tay"}`

Đạo cụ gắn điểm neo trong `props`:
- `{"icon": "radio", "on": "table", "s": 0.72, "at": 0}` — tự lấy `(x, y)` mặt phẳng từ `info["anchors"]["table"]` và đặt đế đạo cụ chạm đúng mặt bàn (không lơ lửng, không vẽ bóng đất sai chỗ).

### 5.3 Shot cận cảnh vật lý (`kind: "insert"`)
```json
{
  "kind": "insert",
  "s": [2, 3],
  "action": "drawer_pull",
  "pull_at": "kéo",
  "drop_at": "cộp",
  "item": "envelope",
  "who": "an",
  "sfx": [{"name": "paper", "at": "kéo"}, {"name": "thud", "at": "cộp"}]
}
```
8 `action` chuẩn của `kind: "insert"`:
- `"drawer_pull"`: `pull_at`, `drop_at`, `item` (`"envelope"` | `"key"` | `"photo"`), `who` (lấy màu áo/da tay).
- `"envelope"`: `side` (`"front"` | `"back"`), `opened` (`bool`), `stamp_year` (`"1946"`), `lines` (`list[str]`), `destination` (`str`), `postmarks` (`[{"shape": "circle"|"ship"|"mountain", "text": str, "at": cue}]`).
- `"note_read"`: `header` (`str` tuỳ chọn), `lines` (`list[str]`), `reveal` (`"progressive"` | `"all"`), `paper_col` (`"#EFE2C2"`).
- `"hand_write"`: `who`, `greeting` (`str`), `lines` (`list[str]`), `stamp_at` (cue dán tem góc phong bì nếu có).
- `"slot_drop"`: `who`, `target` (`"mailbox"` | `"door"`), `at` (cue đút phong bì vào khe), `label` (`"THƯ"`).
- `"counter_item"`: `who`, `item` (`"envelope"` | `"key"` | `"photo"`), `place_at` (cue đặt xuống, `0` nếu đã nằm sẵn), `vanish_at` (cue biến mất, tuỳ chọn), `surface` (`"counter"` | `"floor_door"` | `"desk"`).
- `"bench_work"`: `who`, `prop` (`"radio"` | `"clock"`), `tool` (`"screwdriver"` | `"cloth"`), `stop_at` (cue bàn tay khựng lại).
- `"window_travel"`: `vehicle` (`"train"` | `"bus"`), `weather` (`"dusk"` | `"night"` | `"snow"`), `chars` (danh sách id nhân vật ngồi bên cửa sổ).

---

## 6. Những phần dành cho Builder quyết định (Builder's Calls)

- Tọa độ chi tiết các hình đa giác trong 4 bối cảnh mới (`workshop`, `post_counter`, `station_room`, `keeper_house`) miễn tuân thủ viền mực `LW = 6.0`, bảng màu ấm/lạnh của `kit.py`, trả về đủ `floor`, `ambient`, `lights`, `bulbs`, `anchors`, và chạy qua `_with_depth`.
- Đường cong Bezier cụ thể của chân khi `posture == "sit"` và `"kneel"`, miễn khớp tỉ lệ đầu tròn gốc (`style: "original"`) lẫn người que (`style: "stick"`).
- Từ điển động từ tiếng Việt / Anh / Pháp / Đức dùng cho cảnh báo gợi ý hành động trong `templates.py` (dạng `WARNING` định hướng trong `engine plan`, không làm crash render của các câu ẩn dụ).
