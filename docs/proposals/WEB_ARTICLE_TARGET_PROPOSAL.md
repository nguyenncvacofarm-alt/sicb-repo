# Đề xuất mục tiêu `web_article` và hồ sơ chấm điểm theo mục tiêu nội dung — BẢN NHÁP, CHƯA KHÓA

**Trạng thái:** đề xuất để chủ repo xem xét. **Không có hiệu lực** cho tới khi từng mục được hợp nhất vào `docs/TECHNICAL_SPEC.md` (nguồn chuẩn duy nhất). Mọi con số ghi **[GIẢ ĐỊNH]** chưa được kiểm chứng bằng dữ liệu thật.
**Ngày:** 2026-12-24.
**Phạm vi:** mở rộng SICB từ "chọn chủ đề cho video" sang "chọn chủ đề cho bài viết website chuẩn SEO". SICB vẫn **không viết bài và không đăng bài** (cùng nguyên tắc "SICB không sinh scene").

## 1. Quyết định của chủ repo đã nhận

- Đưa bài viết SEO cho website vào SICB, làm demo trên **cả hai site**, theo thứ tự: `trungthaovaco.com` (Vacofarm) trước, rồi `tunguyenhub.io.vn`.
- Cần chấm điểm riêng cho bài SEO bền (evergreen) và cho chủ đề đang lên (trend). Công thức hiện tại (mục 7) thiên về chủ đề đang lên.

## 2. Quan sát hai site (tại 2026-12-24; chỉ ghi điều đã đọc được trên trang)

| | trungthaovaco.com (Vacofarm) | tunguyenhub.io.vn |
|---|---|---|
| Loại site | Cửa hàng bán hàng (nền tảng Sapo), có mục "Tin tức - Tư vấn" | Trang giới thiệu sản phẩm "tự động hoá TikTok" và công cụ (đăng video, gỡ watermark) |
| Blog | Có; phần lớn là tin sự kiện công ty; trong danh sách hiển thị có một bài kiến thức (ngâm rượu đông trùng hạ thảo) | Chưa thấy mục bài viết |
| Chủ đề tiềm năng | Đông trùng hạ thảo, rượu đông trùng, yến sào, trà thảo mộc, sâm bố chính | Đăng và lên lịch TikTok, an toàn khi kết nối OAuth, gỡ watermark |
| Rủi ro nội dung | Claim sức khỏe trong bối cảnh thương mại; rượu có quy định riêng | Claim bảo mật/hiệu quả; chính sách nền tảng TikTok; công cụ gỡ watermark có thể chạm bản quyền |
| Dữ liệu tìm kiếm | Trang có mã xác minh Google Search Console, chưa rõ chủ repo có quyền truy cập | Chưa biết |

Hai site có khán giả, rủi ro và `brand_boundaries` khác nhau, nên là **hai kênh riêng**, và cũng khác kênh video Vua Nấm (kiến thức giáo dục, không bán hàng trực tiếp).

## 3. Các đề xuất

### WA-1. Hồ sơ chấm điểm theo mục tiêu nội dung (`scoring_profile`)

- Thay "một bộ trọng số" bằng một **hồ sơ chấm điểm** gắn với kênh (và có thể với topic): `video_trend`, `evergreen_seo`. Mỗi hồ sơ có file riêng trong `config/weights/`, có version, và quy định: trọng số năm chỉ số, nửa đời freshness, cách tính momentum, ngưỡng `fit_min`.
- Phần dùng chung giữ nguyên: cổng bằng chứng, claim, duyệt, ghi vết, quy tắc "Confidence nằm ngoài tổng điểm".
- Khởi đầu **[GIẢ ĐỊNH]** cho `evergreen_seo`: nửa đời freshness dài (khoảng 365 ngày), momentum trọng số thấp hoặc `null`, trọng số lớn hơn cho nhu cầu tìm kiếm (Demand), khoảng trống so với các trang đang xếp hạng và so với bài sẵn có của chính site (Content Gap), và độ phù hợp thương hiệu (Channel Fit). Con số cụ thể chưa đặt; chỉ chốt sau khi có dữ liệu thật.
- `topic_horizon` (`evergreen | trend | seasonal`) là thuộc tính gợi ý chọn hồ sơ; cách gán (tay hay LLM đề xuất, người duyệt) cần quyết.

### WA-2. Target mới `web_article` (target thứ tư)

- Giữ nguyên ADR-006: mỗi kênh đúng một target. Thêm `web_article` cho hai kênh mới: `vacofarm_web`, `tunguyenhub_web`.
- Đầu ra **không có scene, không có renderer**. Vòng đời brief dùng lại state machine hiện có (`approved → produced → published → measured`); `produced` nghĩa là bài đã được viết xong, `published` khi có URL đăng.
- `production_contract` của brief web gồm các trường **[GIẢ ĐỊNH]**: `primary_keyword`, `secondary_keywords[]`, `search_intent` (`informational | commercial | transactional | navigational`), `suggested_title`, `meta_description` (giới hạn độ dài), `suggested_slug`, `outline` (H2/H3), `faq[]`, `internal_link_targets[]`, `claim_ids[]`, `content_type`, `word_count_range`.
- `render_jobs`, `scenes`, dispatch-check và reconcile (mục 17.2–17.7) **không áp dụng** cho `web_article`. Cần quyết: dùng bản ghi xuất bản đơn giản (`publication_record` với URL, thời điểm, người đăng) hay chỉ cập nhật brief.

### WA-3. Chống trùng với bài đã có của chính site (keyword cannibalization)

- Topic Memory của kênh web nạp danh sách trang/bài hiện có của chính site (qua sitemap hoặc xuất từ CMS, đây là dữ liệu của chủ site).
- Một chủ đề đã có bài xếp hạng tốt cho cùng ý định tìm kiếm không nên có brief mới, trừ khi đề xuất **cập nhật** bài cũ. Cần loại brief: `new_article | update_existing`.

### WA-4. Nguồn dữ liệu cho SEO

| Nguồn | Dùng để | Điều kiện |
|---|---|---|
| Google Search Console của chính site | Truy vấn thật, hiển thị, vị trí, trang đích | Cần quyền truy cập của chủ site; dữ liệu first-party; site mới có thể rất ít dữ liệu |
| Google Trends | Mức quan tâm tương đối theo thời gian | Như mục 3.3; là chỉ số tương đối, **không phải lượng tìm kiếm** |
| Danh sách bài/trang của chính site | Chống trùng (WA-3) | Dữ liệu của chủ site |
| Dữ liệu trang kết quả tìm kiếm (SERP) đối thủ | Đánh giá Content Gap | **Nguồn chưa chọn**; cần kiểm tra điều khoản của từng nhà cung cấp trước khi bật (theo cơ chế Source Registry mục 3.5); không né hạn chế bằng scraping |

Nếu không có dữ liệu SERP, Content Gap là `null` và theo quy tắc mục 7.3 tier tối đa là `standard`; brief phải ghi limitation.

### WA-5. Hồ sơ claim và chính sách cho nội dung thương mại

- Thêm profile chính sách **theo kênh** trong tệp chính sách theo kênh (dự kiến ở spec mục 2, chưa có trong repo), tách khỏi kênh giáo dục Vua Nấm:
  - `vacofarm_web` (sức khỏe, thương mại): claim công dụng cho sản phẩm là mức rủi ro cao, mặc định **không được** đi tiếp nếu chưa có người có chuyên môn pháp lý/chuyên môn duyệt; claim kiến thức chung vẫn cần bằng chứng theo mục 9 và đề xuất Fact Verifier v2; nội dung về rượu có quy tắc riêng.
  - `tunguyenhub_web` (công nghệ): các loại claim `product_claim` (bảo mật, độ ổn định), `platform_policy` (điều khoản TikTok/Google), rủi ro bản quyền của công cụ gỡ watermark.
- **Quy định quảng cáo thực phẩm bảo vệ sức khỏe và rượu ở Việt Nam cần được người có chuyên môn pháp lý xác nhận**; đề xuất này không phải tư vấn pháp lý và chưa khẳng định nội dung nào hợp lệ.

### WA-6. Ranh giới tên miền và quyền

- `trungthaovaco.com` thuộc Vacofarm (khách hàng). Trước khi đưa vào hệ thống cần xác nhận quyền: dùng dữ liệu Search Console, danh sách bài, và ai chịu trách nhiệm duyệt/xuất bản. SICB không đăng bài lên site.

## 4. Nếu chấp nhận, cần sửa những gì

`docs/TECHNICAL_SPEC.md` (mục 0.1, 1.1, 7, 8.1, 9, 10, 15, 17.7), `config/weights/` (hồ sơ mới), `config/channels/` (hai kênh mới), tệp chính sách theo kênh (dự kiến ở spec mục 2, chưa có trong repo), `contracts/contract-rules.yaml` (`channel_targets`, enum target), `contracts/json-schema/` (brief cho `web_article`), DDL và Pydantic (Phụ lục D, E), tests hợp đồng, và `tools/validate_repo.py` (mục C4). Bản đề xuất này **chưa sửa** các file đó.

## 5. Điểm cần chủ repo quyết (sẽ chuyển thành câu hỏi mở nếu chấp nhận)

1. Chủ repo có quyền truy cập Google Search Console của `trungthaovaco.com` và `tunguyenhub.io.vn` không? Vacofarm có đồng ý đưa site vào hệ thống không?
2. Nguồn dữ liệu SERP/từ khóa nào được dùng (hoặc chấp nhận Content Gap là `null` ở demo)?
3. Ai là người có chuyên môn pháp lý/chuyên môn duyệt claim thương mại cho `vacofarm_web`?
4. `topic_horizon` do ai gán (người duyệt hay đề xuất tự động có duyệt)?
5. Brief web kết thúc ở `produced`/`published` bằng bản ghi xuất bản đơn giản hay chỉ cập nhật brief?
6. `tunguyenhub.io.vn` chưa có mục bài viết: ai tạo mục này (ngoài phạm vi SICB)?

## 6. Ngoài phạm vi đề xuất

Tự viết bài, tự đăng lên website, xây liên kết ngoài (backlink), kiểm tra SEO kỹ thuật, và tối ưu tốc độ trang.
