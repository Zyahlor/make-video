# Nâng cấp đồ họa engine video và tổ chức workspace

## Mục đích

Giữ nhận diện hoạt hình 2D nét mực hiện tại, tăng chiều sâu và chi tiết của hình ảnh. Tập trung các dự án video vào một thư mục `work/` để quản lý và chuẩn bị đưa mã nguồn lên GitHub.

## Hiện trạng

- Một engine đồ họa nằm trong `2d-long-form/engine/`; TTS là công cụ âm thanh riêng.
- Engine nhận đường dẫn dự án bất kỳ. Mỗi dự án có `script.txt`, `story.json`, `lang.txt`, giọng đọc, `work/` tạm và `out/`.
- `setup_video.py` mới tìm dự án ngay dưới `E:/video` hoặc `2d-long-form`.
- Engine có 27 bối cảnh; công cụ xuất preview chỉ khai báo 22, nên không thể xuất bộ preview hiện tại.
- `E:/video` chưa là Git repository. Môi trường ảo và model tải về chiếm nhiều GB.

## Phương án

1. Chỉnh từng bối cảnh: kiểm soát chi tiết cao nhưng khó giữ ánh sáng và độ sâu đồng nhất, công bảo trì lớn.
2. Tạo lớp xử lý hình ảnh chung, rồi tăng chi tiết ở các bối cảnh trống: hiệu quả cho toàn engine và vẫn giữ đặc trưng mỗi cảnh. **Chọn phương án này.**
3. Thay hẳn phong cách hoặc dùng tài nguyên ảnh ngoài: không phù hợp với yêu cầu giữ nét mực và cách render bằng mã hiện tại.

## Thiết kế

### Đồ họa

- Giữ viền mực, bảng màu, nhân vật và định dạng `story.json` hiện tại.
- Bổ sung chiều sâu bằng lớp gần/xa, bóng tiếp xúc, highlight và texture nhẹ ở các hàm vẽ dùng chung, tránh hiệu ứng nặng trên từng frame.
- Chỉnh các bối cảnh quá trống và bảo đảm cảnh mới cũng xuất được preview. Không thay đổi nội dung của dự án ví dụ.
- Tạo lại toàn bộ ảnh preview và contact sheet sau khi cập nhật danh sách bối cảnh; bộ cũ chỉ có 22 cảnh. Kiểm tra ít nhất cảnh ngày, đêm, nội thất, ngoại cảnh và các bối cảnh vừa thêm. So sánh bằng mắt với bản cũ để phát hiện chữ khó đọc, quá tối, hoặc chi tiết che nhân vật.

### Thư mục dự án

```text
E:/video/
  2d-long-form/          # engine và skill
  korva-tts/             # công cụ TTS, không gồm venv/model trong Git
  work/
    <ten-du-an>/
      lang.txt
      script.txt
      story.json
      voice.*
      timing.json
      work/              # cache render riêng của dự án
      out/               # video riêng của dự án
```

- `work/` là thư mục tổng; mỗi thư mục con vẫn là một dự án engine bình thường. Không đổi API đường dẫn dự án.
- Cập nhật `setup_video.py` để nhận dự án trong `work/` khi liệt kê và dọn dữ liệu; cập nhật skill và tài liệu hướng dẫn tạo dự án mới ở đó.
- Giữ các dự án sẵn có tại vị trí cũ nếu có; không tự di chuyển hay xóa dữ liệu.

### Chuẩn bị GitHub

- Thêm `.gitignore` cho `venv`, `__pycache__`, model tải về, cache render, voice/video đầu ra và file nén tạo sẵn. Các đầu vào nhỏ trong `work/<ten-du-an>/` (`lang.txt`, `script.txt`, `story.json`) vẫn theo dõi được bằng Git. Giữ mã nguồn, skill, font có giấy phép và ví dụ.
- Thêm hướng dẫn cài đặt ngắn và lệnh chạy với `work/<ten-du-an>`. Không tự tạo remote hoặc đẩy lên GitHub.

## Giới hạn và kiểm tra

- Không đổi pipeline âm thanh, timing hay định dạng `story.json`.
- Xác nhận engine import và xuất preview; kiểm tra số ảnh bằng số bối cảnh. Chạy kiểm tra một hoặc vài khung hình đại diện nếu môi trường có đủ dependency.
- Kiểm tra đường dẫn dự án và quy tắc ignore bằng công cụ Git trước khi hoàn tất.
