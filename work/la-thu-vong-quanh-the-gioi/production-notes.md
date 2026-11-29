# Ghi chú sản xuất

- Đã bổ sung trực tiếp vào engine các set và đạo cụ từng thiếu:
  - Set `lighthouse` (ngọn hải đăng ở mũi biển, hỗ trợ `lit: false/true` và các khung giờ `day`/`dusk`/`night`).
  - Set `coast` (bờ biển / đường ven biển, hỗ trợ `storm: true` cho cảnh hồi ức cơn bão làm sập cầu và cuốn trôi thùng thư).
  - Đạo cụ `mailbox` (hòm thư đỏ), `envelope` (phong bì vàng ố), `radio` (radio cổ) và `doc_photo` hỗ trợ `subject: "lighthouse"`.
  - Sửa `doc_letter` để vẽ vòng khoanh đỏ (`ring_at`) và hỗ trợ chữ viết tay nhiều dòng (`lines`).
  - Sửa `Walk` tự giãn khoảng cách khi nhiều nhân vật đi cùng nhau, `Shot.screen` tự tránh đè `tag` và `lower_third`, `Table` tránh đè nhãn lên tờ giấy, và bản địa hóa chữ mặc định theo `lang.txt`.
- Đã thêm nhân vật riêng cho chú nhân viên bưu điện (`postal`) và bà chủ quán bánh (`baker`) để không dùng trùng ông Minh ở phần đầu.
- Giọng đọc giữ nguyên bản gốc Korva TTS, voice `hoang_nam`, tốc độ `1.0` (không chỉnh sửa voice).
