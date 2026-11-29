# Thiết kế Cải tổ Toàn diện Engine Đồ họa 2.5D, Hệ thống Đồ vật & Bố cục Khớp Nội dung (`2d-long-form`)

## 1. Mục đích và Bối cảnh (Intent & Why)

Engine `2d-long-form` hiện tại đã ổn định ở phần căn lời ASR (`timing.py`), dựng timeline (`timeline.py`), ghép âm thanh `-14 LUFS` (`audio.py`) và render phân đoạn song song NVENC (`render.py`). Tuy nhiên, qua thực tế sản xuất các dự án kể chuyện và giả định (`dong-ho-cham-10-phan-tram`, `trong-luc-nghieng-45-do`, `la-thu-vong-quanh-the-gioi`), tầng đồ họa và dàn cảnh bộc lộ **4 điểm nghẽn kiến trúc**:

1. **Đồ vật không chuẩn xác với nội dung video (`props.py`)**: Kho đồ vật chỉ có ~30 hàm `ic_*` vẽ bằng vài nét hình học sơ sài (`ic_bicycle` chỉ là 9 đoạn thẳng, `ic_clock` quay cứng theo `t * 4` bất kể câu chuyện nói mấy giờ hay đồng hồ chạy chậm 10%). Khi kịch bản cần vật thể mới, storyboard hoặc đánh tráo bằng một icon cũ sai ngữ cảnh, hoặc "vẽ mù" bằng tọa độ Python trong `custom_shots.py` mà không có cổng kiểm tra hình ảnh đồ vật riêng trước khi ghép vào phim.
2. **Bối cảnh phẳng 1 lớp & lỗi che khuất / mất tương phản (`sets.py`, `fx.py`)**: Toàn bộ bối cảnh vẽ bẹp vào một bitmap `self.bg` duy nhất — nhân vật luôn đè lên trước quầy cà phê/bàn ăn/ghế sofa, đèn trần che khuất chữ trên biển hiệu (`CÀ PHÊ`), và nhãn chữ sáng màu dễ chìm nghỉm trên nền sáng (`void` màu kem).
3. **Góc máy sân khấu ngang đơn điệu (`shots.py`)**: Các cảnh `wide` đều nhìn thẳng trực diện một mặt phẳng sàn; `closeup` chỉ phóng to cùng một nhân vật trên nền làm mờ; thiếu ngôn ngữ điện ảnh (cận qua vai `ots`, góc nhìn nhân vật `pov`, chia khung song song `split`, góc máy thấp/cao/trên xuống và bố cục 1/3 có khoảng nhìn `lead room`).
4. **Khoảng trống Kịch bản ↔ Khung hình cho các kịch bản giàu biến đổi**: Mỗi khi kịch bản có yếu tố vật lý/môi trường (trọng lực nghiêng, mưa bão, thời gian ngưng đọng, vật trượt đổ, cầm nắm săm soi đồ vật bất kỳ), người làm phải viết tay 700+ dòng code tọa độ riêng (`custom_shots.py`) hoặc chấp nhận cảnh nhân vật đứng đơ kèm icon lơ lửng; ảnh `stills` xuất ra cũng thiếu phụ đề lời thoại bên dưới nên rất dễ lọt lỗi lệch lời–hình.

Thiết kế này cải tổ engine theo **Phương án 1 (2.5D Scene Graph + Pipeline Đồ vật SVG/PNG/Smart-Rig có cổng duyệt ảnh + Camera Điện ảnh + World Modifiers)**, chia nhỏ thành **4 giai đoạn (Subsystems) độc lập**, mỗi giai đoạn đều chạy được ngay và giữ tương thích ngược 100% với các dự án cũ.

---

## 2. Mục tiêu, Phi mục tiêu và Phản mục tiêu

### Mục tiêu (Goals)
1. **Giai đoạn 1 — Prop Engine 2.0 & Cổng duyệt ảnh Đồ vật (`assets.py`, `smart_props.py`, `engine props`)**:
   - Nạp đồ vật thống nhất từ 3 nguồn: (a) file `.svg` vector chuẩn hóa qua `skia.SVGDOM` (`2d-long-form/assets/props/*.svg` và `<project>/assets/props/*.svg`), (b) sprite `.png`/`.webp` tách nền (`<project>/assets/props/*.png`) cho vật thể siêu đặc thù, và (c) **Smart Parametric Props** có trạng thái bám sát nội dung (`clock` nhận `start_time`/`rate`/`style`, `mug` nhận `fill`/`tilt_deg`/`steam`, `screen`/`sign`/`document` tự co chữ và kiểm tra độ tương phản, `vehicle` quay bánh theo vận tốc và độ dốc).
   - Cấm tự động thay thế ngầm bằng icon không liên quan; nếu gọi tên prop không tồn tại, `engine plan` báo lỗi rõ ràng.
   - Thêm lệnh `python -m engine props <P>` xuất bảng thẻ `<P>/work/props_sheet.jpg` (mỗi ô vẽ rõ từng đồ vật dùng trong phim kèm tên + câu thoại liên quan) để duyệt bằng mắt trước khi render cảnh.
2. **Giai đoạn 2 — Scene Graph 2.5D Đa Lớp, Chiều Sâu Z-Order & Chống Đè Chữ (`layers.py`, `sets.py`, `fx.py`)**:
   - Tách bối cảnh thành 4 lớp Z-depth có dịch chuyển thị sai (`parallax`) nhẹ theo camera: `far_bg` (`parallax=0.82`) → `mid_bg` (`1.0`) → `actors & grounded_props` (sắp xếp theo `z_y` và `layer`: `"behind_counter"`, `"mid"`, `"fore"`) → `fg_occluders` (`1.12`, mặt quầy, mặt bàn, lưng ghế sofa, tán cây/khung cửa tiền cảnh có kênh alpha cache sẵn trong `Shot.prepare()`).
   - Nâng cấp mỹ thuật các bối cảnh chính (`cafe`, `home`, `office`, `street`, `workshop`, `post_counter`, `station`, `hospital`, `market`): tách lớp tiền cảnh bàn/quầy, sửa dứt điểm lỗi đèn trần che biển hiệu bằng `safe_zones` (`info["signs"]`), làm mềm chi tiết cây cối/vật dụng và bàn tay nhân vật.
   - Bổ sung `ensure_readable_color` & `resolve_safe_rect` trong `fx.py` để mọi chữ/nhãn luôn đạt tỷ lệ tương phản `>= 4.5:1` so với nền ngay từ lúc bắt đầu hiện ra và không đè lên mặt nhân vật hay biển hiệu.
3. **Giai đoạn 3 — Camera Điện Ảnh & Bộ Giải Bố Cục Khung Hình (`camera.py`, `shots.py`)**:
   - Bổ sung 3 Shot Kinds điện ảnh mới:
     - `"ots"` (Over-The-Shoulder): vai/đầu mờ tối nhẹ của nhân vật tiền cảnh ở 1/3 trái hoặc phải, chủ thể đối diện ở điểm mạnh 1/3 còn lại.
     - `"pov"` (Point-of-View): nhìn từ mắt nhân vật ra bối cảnh hoặc vật thể trên tay (hỗ trợ 1–2 bàn tay tiền cảnh của nhân vật `who` cầm bất kỳ prop nào).
     - `"split"` (Chia khung song song): 2 khung cảnh độc lập chạy đồng thời (chia dọc/ngang/chéo) cho 2 không gian hoặc 2 góc nhìn đối chiếu theo thời gian thực.
   - Hỗ trợ góc máy `angle` (`"eye"`, `"low"`, `"high"`, `"dutch"`, `"top_down"`) và `CompositionSolver` tự đặt nhân vật/vật thể chính vào điểm mạnh 1/3 kèm `lead_room` theo hướng nhìn `face`.
4. **Giai đoạn 4 — Hiệu ứng Thế giới (`modifiers.py`), Hành động Phổ quát & Kiểm duyệt Lời–Hình (`audit`, `stills`)**:
   - Hỗ trợ khai báo trực tiếp trong `story.json` (cấp shot hoặc cấp toàn phim) các bộ biến đổi thế giới:
     - `world_tilt`: nghiêng trục thế giới/mặt sàn `tilt_deg` kèm vật thể trượt theo trọng lực.
     - `weather`: `"rain"`, `"storm"`, `"snow"`, `"fog"`, `"dust"`, `"power_outage"`.
     - `time_fx`: `"freeze"` (đóng băng cảnh và người phụ trừ danh sách `except`), `"slow_mo"`, `"timelapse"`.
   - Mở rộng `insert` và `interactions` nhận **bất kỳ prop nào từ `PropRegistry`** với các hành động phổ quát: `hold_inspect`, `surface_slide`, `pour_spill`, `press_toggle`, `open_reveal`, `measure_compare`.
   - Nâng cấp `engine stills <P>` in trực tiếp câu thoại rút gọn của shot ngay dưới mỗi ô ảnh trong `sheet_*.jpg`, và thêm lệnh `engine audit <P>` kiểm tra độ phủ danh từ đồ vật – hành động – nhịp điệu góc máy trên toàn kịch bản.

### Phi mục tiêu (Non-goals)
- Không sửa bộ căn lời ASR (`timing.py`), chuẩn âm lượng `-14 LUFS` (`audio.py`) hay môi trường TTS (`korva-tts`).
- Không phụ thuộc API tạo ảnh trả phí hay trình duyệt headless lúc render; mọi thứ chạy local trên `E:\video\local-tts\venv`.
- Không phá vỡ cấu trúc `story.json` của các dự án cũ đã hoàn thành.

### Phản mục tiêu (Anti-goals — coi là thất bại nếu xảy ra)
- Đồ vật vẽ bằng vài nét hình học méo mó không nhận ra hình thù, hoặc dùng sai đồ vật so với lời thoại (ví dụ thoại nói "ly cà phê trượt" lại hiện icon bóng đèn, thoại nói "đồng hồ chạy chậm 10% lúc 7h" nhưng kim đồng hồ quay loạn).
- Nhân vật bị dán đè lên trước quầy pha chế/bàn làm việc khi lẽ ra đang đứng/ngồi phía sau; đèn hoặc nhãn chữ che khuất mặt nhân vật hay biển hiệu quán.
- Chữ trắng/vàng nhạt hiển thị trên nền kem/trắng không đọc được.
- Per-frame full-screen Gaussian blur hoặc parse lại XML SVG trên từng frame làm tốc độ render tụt quá 20% so với hiện tại.

---

## 3. Các Phương án Đã Cân nhắc (Approaches)

1. **Phương án 1 (Đã chọn)**: **Scene Graph 2.5D 4 lớp + Prop Engine đa nguồn (`.svg` qua `skia.SVGDOM` + `.png` sprite + Smart Parametric Props) có cổng duyệt `props_sheet.jpg` + Camera Điện ảnh + World Modifiers**.
   - *Lý do chọn*: Trị tận gốc cả 4 bệnh từ gốc kiến trúc, giữ trọn tốc độ render CPU/NVENC offline và sự đồng nhất mỹ thuật nét mực `#18161B` xuyên suốt nhân vật – đồ vật – bối cảnh, đồng thời mở sẵn cổng nạp `.svg`/`.png` theo từng dự án mà không cần viết hàng trăm dòng code Skia mù tọa độ.
2. **Phương án 2 (Loại làm trục chính, giữ cổng nạp `.png` bổ trợ)**: Dùng AI sinh ảnh bitmap cho mọi đồ vật và bối cảnh.
   - *Lý do loại làm trục chính*: Tốn thời gian/tài nguyên sinh ảnh, dễ lệch chất liệu nét vẽ với nhân vật 2D.
3. **Phương án 3 (Loại)**: Giữ nền 1 lớp cũ, chỉ vẽ thêm icon trong `props.py`.
   - *Lý do loại*: Không sửa được lỗi đè lớp Z-order, góc máy phẳng và sự phụ thuộc vào `custom_shots.py`.

---

## 4. Kiến trúc Module & Phân rã 4 Giai đoạn

```text
2d-long-form/
  assets/
    props/                 # Kho SVG đồ vật chuẩn hóa viền mực dùng chung toàn engine
  engine/
    assets.py              # [Phase 1] PropRegistry: nạp & cache SVG (skia.SVGDOM) + PNG + fallback props.py, xuất props_sheet.jpg
    smart_props.py         # [Phase 1] Đồ vật có trạng thái bám nội dung (clock, mug, screen, sign, vehicle, gauge...)
    layers.py              # [Phase 2] SceneLayers (far, mid, fg_occluder), parallax blit, safe_zones & contrast guard
    camera.py              # [Phase 3] CompositionSolver (1/3 + lead room), góc máy angle, các shot OTS / POV / Split
    modifiers.py           # [Phase 4] World modifiers (world_tilt, weather, time_fx), universal insert actions & story audit
```

### Quy tắc Hiệu năng & Tương thích Bắt buộc (Constraints)
1. **Cache tĩnh trong `Shot.prepare()`**:
   - File `.svg` và `.png` chỉ parse/decode **1 lần duy nhất** theo `(path, scale_bucket)` thành `skia.Image` premultiplied trong bộ nhớ tiến trình worker.
   - Các lớp `far_bg`, `mid_bg`, và `fg_occluder` (nền trong suốt RGBA premultiplied) của bối cảnh được vẽ 1 lần trong `Shot.prepare()`, trong `world(c, t)` chỉ dùng `c.drawImage` tịnh tiến trục X/Y theo hệ số `parallax`.
2. **Tương thích ngược**:
   - Các hàm set cũ trong `sets.py` chỉ trả về `info` (chưa tách `far`/`fg`) vẫn tự động bọc vào lớp `mid_bg` qua adapter trong `layers.py` mà không cần sửa đồng loạt 33 set cùng lúc.
   - Mọi `story.json` cũ chạy `plan`, `stills`, `render` ra kết quả không gãy.
3. **Cập nhật `seg_hash` (`render.py`)**:
   - Băm kèm digest của `<project>/assets/` và phiên bản `VERSION` mới để khi thay file `.svg`/`.png` hoặc thêm lớp tiền cảnh, engine tự động render lại đúng những shot bị ảnh hưởng.
4. **Môi trường kiểm thử**:
   - Chạy bằng `E:\video\local-tts\venv\Scripts\python.exe -m unittest discover -s tests -v` từ `E:\video\2d-long-form`.

---

## 5. Lộ trình Chia nhỏ Thực thi (Sub-plans)

Để dễ kiểm soát chất lượng, test độc lập và nghiệm thu bằng mắt sau từng chặng, toàn bộ cải tổ được tách thành **4 bản kế hoạch thực thi riêng biệt**:

1. **Phase 1 (`2026-11-29-phase1-prop-engine-visual-qa.md`)**: Hệ thống Đồ vật 2.0 (`assets.py`, `smart_props.py`, bộ SVG chuẩn đầu tiên, lệnh `engine props <P>` xuất `props_sheet.jpg`, cấm sai/thiếu prop).
2. **Phase 2 (`2026-11-29-phase2-25d-layers-depth-sets.md`)**: Scene Graph 2.5D 4 lớp (`layers.py`), tách tiền cảnh quầy/bàn/ghế cho nhóm bối cảnh chính, sửa lỗi đèn đè biển hiệu và tự động bảo vệ độ tương phản chữ (`fx.py`).
3. **Phase 3 (`2026-11-29-phase3-cinematic-camera-framing.md`)**: Camera Điện ảnh (`camera.py`), Shot Kinds mới (`ots`, `pov`, `split`), góc máy `angle`, và `CompositionSolver` bố cục 1/3.
4. **Phase 4 (`2026-11-29-phase4-world-modifiers-story-audit.md`)**: Hiệu ứng thế giới (`world_tilt`, `weather`, `time_fx`), hành động cận cảnh phổ quát với mọi prop, phụ đề lời thoại trực tiếp trên `stills`, lệnh `engine audit <P>`, và cập nhật `SKILL.md` / `MASTER-PROMPT.txt`.
