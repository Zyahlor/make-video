# Rà soát hình ảnh sau phản hồi

## Lỗi đã xác định ở V2

- Câu đầu nói về cuối phố nhưng hình bắt đầu trong tiệm; không có cảnh định vị không gian.
- Dùng ba đồng hồ treo tường để thay cho một tiệm có công việc sửa chữa cụ thể.
- Tay và bàn tay được vẽ bằng tọa độ độc lập với vai; có thể kéo dài tùy ý.
- Phong bì trong cảnh mở tủ và cảnh rơi khác tỷ lệ, khác vị trí; động tác bị cắt giữa chừng.
- Không có phản ứng cơ thể và máy quay đi theo vật rơi.
- Một mặt phong bì đồng thời có nắp gấp, địa chỉ và tem; năm được đặt bằng tọa độ toàn cảnh nên lệch khỏi tem.
- Chỉ xem khung giữa mỗi shot rồi kết luận video đã đạt yêu cầu. Cách kiểm tra này bỏ sót các lỗi chuyển động.

## Thay đổi V3

- Cảnh 0 là phối cảnh cuối phố và mặt tiền tiệm, không có nhân vật.
- Cảnh 1 thể hiện lau tủ trong tiệm; bối cảnh có bàn sửa, dụng cụ và một đồng hồ đang tháo sửa.
- Gộp câu 2–3 thành một cảnh liên tục. Một phong bì dùng cùng tỷ lệ xuyên suốt kéo tủ, rơi, trượt và dừng.
- Nhân vật ở tư thế quỳ khi mở ngăn dưới, chân chạm sàn; vai, tay và tay nắm nằm trong cùng hệ tọa độ.
- Máy quay dịch xuống và tiến gần khu vực giày/phong bì sau tiếng cộp.
- Mặt trước có tem và địa chỉ, mặt sau có nắp gấp. Năm được vẽ bên trong hệ tọa độ con tem.

## Quy tắc kiểm tra cho dự án

1. Đối chiếu từng câu với nơi chốn, hành động, vật thể và trạng thái trước/sau; hình phải kể đúng điều lời nói mô tả.
2. Với mỗi hành động, xem đầu, giữa, cuối và thời điểm tiếp xúc; chuyển động nhanh cần xem thêm các khung liền kề.
3. Không dùng kết quả plan/ASR để kết luận hình ảnh kể chuyện tốt. Chúng chỉ kiểm tra thời gian và dữ liệu.
4. Kiểm tra cùng một vật thể qua các lần cắt cảnh: mặt nào đang hướng ra ngoài, tỷ lệ so với người, nơi chạm tay và mặt đất.
5. Không tự thêm nhân vật vào cảnh định vị nếu nhân vật không có chức năng trong cảnh đó.
6. Không gọi video hoàn thiện chỉ vì encode và mux thành công. Nêu đúng phần đã xem và giới hạn còn lại.

Giọng Korva và lời kể giữ nguyên. Đây là sửa phần dựng hình; nội dung truyện và chất lượng diễn xuất giọng không được thay đổi trong lần này.

## Phạm vi kiểm tra thực tế

- Đã xem chuỗi khung hình xuất từ MP4 tại 9,9; 10,2; 10,5; 11,5 và 14 giây để theo dõi cú rơi và chuyển động camera, cùng các khung ở 0,5; 17; 27 giây để kiểm tra bối cảnh và phong bì.
- Đã xem đầu/cuối các cảnh còn lại qua contact sheet. Việc đó không tương đương xem và nghe trọn vẹn video theo thời gian thực.
- Các đoạn hội thoại vẫn có diễn xuất cơ thể đơn giản; góc nhìn trước/sau phong bì chuyển bằng cắt cảnh, chưa có động tác lật thư trong tay.
- Đã thay tay co giãn bằng hai đoạn có chiều dài cố định và khuỷu gập; chân/vai của thao tác mở ngăn dưới được dựng riêng.
