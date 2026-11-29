# Lộ trình Tổng thể Cải tổ Engine Video 2.5D & Hệ thống Đồ vật (`2d-long-form`)

> **Tài liệu thiết kế gốc (Spec):** [2026-11-29-engine-25d-scene-prop-overhaul-design.md](../specs/2026-11-29-engine-25d-scene-prop-overhaul-design.md)

Toàn bộ cuộc cải tổ engine theo **Phương án 1** được chia nhỏ thành **4 giai đoạn độc lập (12 Task vừa sức)**. Mỗi giai đoạn giải quyết dứt điểm một nhóm bệnh cụ thể, có bộ `unittest` riêng, giữ tương thích ngược 100% và cho ra kết quả kiểm chứng bằng mắt ngay sau khi hoàn thành.

---

## Sơ đồ Phụ thuộc & Thứ tự Triển khai

```mermaid
flowchart LR
    P1["Phase 1: Prop Engine 2.0\n(SVG/PNG + Smart Props + props_sheet)"] --> P2["Phase 2: Scene Graph 2.5D\n(4 lớp Z-depth + Bàn/Quầy + Contrast Guard)"]
    P1 --> P3["Phase 3: Camera Điện ảnh\n(OTS / POV / Split + Bố cục 1/3)"]
    P2 --> P3
    P1 --> P4["Phase 4: World Modifiers & Audit\n(Tilt / Weather / Freeze + Stills phụ đề)"]
    P3 --> P4
```

*(Lưu ý: **Phase 1** và **Phase 2** gần như độc lập ở tầng code, nhưng nên làm tuần tự **Phase 1 → Phase 2 → Phase 3 → Phase 4** để mỗi chặng có ảnh xuất ra kiểm tra trực quan rõ ràng nhất.)*

---

## Chi tiết 4 Giai đoạn Chia nhỏ

| Giai đoạn | File Kế hoạch Chi tiết | Giải quyết Bệnh gì | Đầu ra Kiểm chứng Ngay (Deliverables) |
| :--- | :--- | :--- | :--- |
| **Phase 1**<br>*(3 Tasks)* | [2026-11-29-phase1-prop-engine-visual-qa.md](2026-11-29-phase1-prop-engine-visual-qa.md) | **Đồ vật sai / xấu / quay loạn**: bỏ kiểu vẽ mù bằng vài hình cơ bản hoặc lấy bừa icon không đúng nội dung. | - `engine/assets.py`: Nạp & cache `.svg` (`skia.SVGDOM`) + `.png` tách nền.<br>- `engine/smart_props.py`: Đồng hồ chạy đúng giờ/tốc độ (`rate=0.9`, `0.0`), cốc nghiêng sóng sánh, màn hình tự co chữ, xe quay bánh theo dốc + 10 file SVG chuẩn đầu tiên.<br>- Lệnh mới `python -m engine props <P>` xuất `props_sheet.jpg` duyệt mắt từng đồ vật kèm câu thoại trước khi render. |
| **Phase 2**<br>*(3 Tasks)* | [2026-11-29-phase2-25d-layers-depth-sets.md](2026-11-29-phase2-25d-layers-depth-sets.md) | **Hình phẳng 1 lớp, đè nhân vật & mất chữ**: nhân vật đè lên trước quầy/bàn, đèn che biển hiệu `CÀ PHÊ`, chữ sáng chìm trên nền kem. | - `engine/layers.py`: Tách 4 lớp `far` (parallax cửa sổ/trời) → `mid` → `occluders` (bàn/quầy che thân dưới người đứng sau) → `fg` tiền cảnh.<br>- Sửa toàn bộ nhóm set chính (`cafe`, `office`, `home`, `workshop`, `market`, `station`, `street`) có `signs` safe-zone không bao giờ bị đèn che.<br>- `engine/fx.py`: Tự động bảo đảm tương phản chữ `>= 4.5` và né mặt nhân vật/biển hiệu. |
| **Phase 3**<br>*(3 Tasks)* | [2026-11-29-phase3-cinematic-camera-framing.md](2026-11-29-phase3-cinematic-camera-framing.md) | **Góc máy sân khấu ngang nhàm chán**: mọi cảnh đều nhìn thẳng trực diện, `closeup` chỉ phóng to cùng một hình. | - `engine/camera.py`: Tự đặt nhân vật vào điểm mạnh 1/3 có khoảng nhìn (`lead room`) + góc máy `low` / `high` / `dutch` / `wide_establish`.<br>- 3 Shot Kinds điện ảnh mới: `"ots"` (cận qua vai hội thoại), `"pov"` (góc nhìn thứ nhất cầm đồ vật), `"split"` (chia khung 2 không gian song song). |
| **Phase 4**<br>*(3 Tasks)* | [2026-11-29-phase4-world-modifiers-story-audit.md](2026-11-29-phase4-world-modifiers-story-audit.md) | **Phải viết tay 700 dòng `custom_shots.py` & lọt lỗi lệch lời–hình** khi gặp kịch bản giả định/hành động lạ. | - `engine/modifiers.py`: Khai báo thẳng trong `story.json` hiệu ứng `world_tilt` (nghiêng trọng lực), `weather` (`rain`/`storm`/`snow`/`fog`), `time_fx` (`freeze` trừ nhân vật chính, `slow_mo`).<br>- 6 hành động `insert` phổ quát dùng được với **mọi đồ vật** (`hold_inspect`, `surface_slide`, `pour_spill`, `press_toggle`, `open_reveal`, `measure_compare`).<br>- `stills` in luôn lời thoại dưới từng ô ảnh + lệnh `python -m engine audit <P>` rà độ khớp danh từ đồ vật & hành động. |

---

## Tiêu chí Nghiệm thu Thực chiến (Sau Phase 4)

1. Chạy `unittest discover -s tests -v` xanh 100% (bao gồm test hồi quy cho dự án cũ).
2. Chạy thử nghiệm đối chứng lại trên một dự án giàu đồ vật & biến đổi (ví dụ nâng cấp `work/dong-ho-cham-10-phan-tram` hoặc dự án mẫu mới) **mà không cần viết `custom_shots.py`**:
   - `props_sheet.jpg` hiển thị 100% đồ vật đúng mô tả câu chuyện, đồng hồ hiển thị đúng giờ và tốc độ chậm 10%.
   - Nhân vật trong quán cà phê đứng đúng phía sau quầy, không còn lỗi đèn đè chữ `CÀ PHÊ` hay chữ `KIM ĐỒNG HỒ` mờ tịt trên nền kem.
   - Có đủ nhịp điệu góc máy `wide` → `ots` → `pov` → `insert` → `split`, và `sheet_*.jpg` in rõ câu thoại khớp 1–1 với khung hình phía trên.
