# SICB v1.2 — Kiến trúc (BẢN NHÁP chờ chủ repo duyệt)

Ngày 2026-12-30. Phần tự động theo rủi ro đã đưa vào `docs/TECHNICAL_SPEC.md` mục 18 (chờ merge).

## 1. Nói đơn giản
SICB chọn chủ đề, gom bằng chứng, kiểm từng câu khẳng định và quyết định nội dung nào được đi tiếp. SICB không viết kịch bản, không dựng và không đăng video (phương án A).

## 2. Luồng Vua Nấm
| Bước | Ai làm | Đầu ra |
|---|---|---|
| 1. Chọn chủ đề | SICB | topic đã chấm điểm |
| 2. Tìm và lọc bài báo | SICB | danh sách nguồn, có ghi truy vấn và ngày tìm |
| 3. Trích bằng chứng | SICB | bảng bằng chứng, đoạn trích có vị trí |
| 4. Kiểm và xếp làn | SICB | claim + brief |
| 5. Viết kịch bản 4 scene | WF Cô Nấm | scene, mỗi scene kèm Claim_IDs |
| 6. Kiểm kịch bản | SICB | đạt / trả về sửa / nháp |
| 7. Dựng video | renderer | file |
| 8. Đăng | WF đăng bài | Youtube_ID trả về SICB |

## 3. Ba làn tự động
**Làn 1, tự qua.** Đủ tất cả:
- Code xác nhận đoạn trích có trong bản lưu của nguồn.
- Kiểm tra rút bài có kết quả sạch ("chưa biết" không tính là sạch).
- Câu viết không mạnh hơn bằng chứng (đối tượng, loài, dạng chế phẩm, loại kết cục).
- Model thứ hai kiểm độc lập và đồng ý.

**Làn 2, tự hạ giọng.** Câu mạnh hơn bằng chứng thì viết lại đúng phạm vi ("ở chuột…", "trong tế bào…") rồi kiểm lại từ đầu, tối đa 2 lần. Thiếu bằng chứng thì tìm thêm trước khi bỏ cuộc.

**Làn 3, lưu nháp.** Chữa/phòng bệnh, liều dùng, an toàn, công dụng sản phẩm trong nội dung thương mại, nguồn mâu thuẫn, hai model bất đồng, hết 2 lần sửa, hoặc lỗi hệ thống.

Kiểm kịch bản (bước 6) dò cả voiceover và chữ trên hình: khẳng định nào không gắn claim đã đạt thì không được dispatch.

## 4. Giám sát
- Mỗi tuần chủ repo xem ngẫu nhiên vài video đã tự qua (đề xuất 3).
- Phát hiện một lỗi nặng thì tắt tự động của kênh cho tới khi sửa xong.
- Theo dõi: tỷ lệ mỗi làn, lý do vào nháp, lỗi phát hiện khi xem mẫu.
- Mọi quyết định tự động đều ghi audit: luật, phiên bản, model, đầu vào.

## 5. Rủi ro còn lại
Đoạn trích có thật không bảo đảm AI hiểu đúng nghiên cứu, và model thứ hai có thể sai giống model đầu. Máy không đánh giá thay được chất lượng nghiên cứu. Tài liệu này không phải tư vấn pháp lý về quảng cáo thực phẩm bảo vệ sức khỏe.

## 6. Thứ tự xây
0 spec v1.2; 1 nền bằng chứng; 2 lõi quản trị; 3 nối Cô Nấm; 4 biên tập + bài web (Vacofarm trước); 5 nhu cầu + chấm điểm; 6 Review Hub/Radar.

Bật tự động chỉ sau khi chạy thử song song trên một bộ claim đã được người kiểm (ngưỡng đạt: chưa chốt).
