# v1.1.2 → v1.2: cái gì đổi, cái gì giữ

## Đổi (đã được chủ repo đồng ý)
| Mục spec | Cũ | Mới |
|---|---|---|
| 0.1, 10.1, 17.3, ADR-002 | Người duyệt brief và render | SICB tự quyết theo ba làn |
| 0.3 | Không tự duyệt claim sức khỏe rủi ro cao | Giữ: rủi ro cao vào nháp |
| 9.3 | Mọi claim sức khỏe mặc định `high` | Câu mô tả nghiên cứu đúng phạm vi là `medium`; chữa/phòng bệnh, liều, an toàn vẫn `high` |
| 9.4 | Người gắn nguồn | Máy tìm, trích, kiểm |
| 13.6 (test 18) | Hệ thống không thể duyệt | Hệ thống duyệt được làn 1, bắt buộc ghi lý do |
| 17.2 | Producer chưa xác định | Vua Nấm: WF Cô Nấm |
| 15 | Fact Verifier tự động ở Phase 6 | Đưa lên bước 1–2 |

## Giữ
Neon là nguồn sự thật; Sheets chỉ để xem và gửi yêu cầu; dispatch-check fail-closed; cổng bằng chứng không bù bằng điểm tổng; renderer hiện có; 4 scene Vua Nấm, 5 Review Hub, 8 Radar.

## Chưa chốt (chưa đưa vào v1.2)
- Chấm điểm evergreen/trend và `topic_horizon`; tập tham chiếu percentile.
- Cách xử lý nếu không được tổng hợp dữ liệu YouTube nhiều kênh.
- Phạm vi lưu bản sao nguồn.
- Bài web: quyền Search Console, nguồn SERP, người duyệt pháp lý cho Vacofarm.
- Producer cho Review Hub và Radar.
