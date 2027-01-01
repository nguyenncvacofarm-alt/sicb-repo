# Đề xuất bảng bằng chứng chuẩn và quy trình tìm, lọc, trích, viết có kiểm chứng — BẢN NHÁP, CHƯA KHÓA

**Trạng thái:** đề xuất để chủ repo xem xét. **Không có hiệu lực** cho tới khi từng mục được hợp nhất vào `docs/TECHNICAL_SPEC.md` (nguồn chuẩn duy nhất). Mọi con số hoặc ngưỡng ghi **[GIẢ ĐỊNH]** chưa được kiểm chứng.
**Ngày:** 2026-12-27.
**Liên quan:** bổ sung cho `docs/proposals/FACT_VERIFIER_V2_PROPOSAL.md` (bộ ba bằng chứng, trạng thái đoạn trích, kiểm tra rút bài, bộ nhãn chuẩn) và mục 4.3, 9, 17.2 của spec.

## 1. Mục tiêu và ranh giới

- **Nhu cầu của chủ repo:** quy trình làm việc khoa học thủ công (tìm bài trên tạp chí quốc tế, đọc, lọc, rút ý, trích dẫn) tốn nhiều thời gian ở khâu tìm, đọc và lọc. Cần tự động hóa phần này mà không làm giảm độ chính xác.
- **Ý tưởng cốt lõi:** biến "đọc toàn bộ bài báo" thành "kiểm tra đoạn trích có vị trí trong một **bảng bằng chứng**" do chuyên gia thẩm định.
- **Ranh giới (giữ nguyên nguyên tắc của spec):** SICB là lớp biên tập và cổng kiểm soát (claim, duyệt, ghi vết). Việc tìm, trích và viết bài do workflow/skill bên ngoài làm, và SICB kiểm lại. Đề xuất này **giả định hướng "giữ ranh giới, nâng cấp skill viết"**; chủ repo chưa xác nhận hướng này nên phải chốt (mục 9).

## 2. Bài học từ một lần thử thủ công (chủ đề cordycepin, tháng 12/2026)

Đây là các kiểu lỗi quan sát được trong **một** lần thử, không phải thống kê. Chúng chỉ ra các trường mà bảng bằng chứng phải có:

| Mã | Quan sát | Hệ quả thiết kế |
|---|---|---|
| L1 | Dễ nhảy từ kết quả tế bào hoặc động vật sang "uống thì có tác dụng ở người". | Mỗi dòng ghi mức mô hình (`model_level`); claim về người không được dựa trên bằng chứng tế bào/động vật |
| L2 | Có thử nghiệm trên người, nhưng với **loài khác** (C. sinensis, chế phẩm lên men) hoặc chế phẩm nguyên sản phẩm chứ không phải hoạt chất tinh khiết. | Ghi loài (`organism_taxon`) và dạng chế phẩm (`preparation_type`); chuyển tiếp giữa loài/chế phẩm cần chuyên gia cho phép |
| L3 | Tổng quan 2021 mất hiệu lực một phần (câu "chưa có thử nghiệm lâm sàng" không còn đúng). | Ghi năm công bố, cửa sổ tìm kiếm và ngày tìm; bắt buộc tìm lại nguồn gần đây |
| L4 | Một bài tổng quan đã bình duyệt vẫn có một câu mâu thuẫn với chính bảng của nó (nói "bệnh nhân" trong khi bảng ghi mô hình chuột) và một câu kết luận về độ an toàn không dẫn nguồn. | Ưu tiên dữ liệu gốc; mỗi câu trích từ tổng quan phải kiểm lại với nguồn gốc mà nó dẫn |
| L5 | Hai nguồn đồng ý ở kết luận nhưng khác ở con số (không phát hiện được so với một nồng độ rất thấp). | Ghi cả hai, tách "đồng thuận về kết luận" khỏi "khác nhau về con số" |
| L6 | Các trang web tổng hợp trích dẫn thử nghiệm cụ thể nhưng không thể kiểm từ trang đó. | Trang thứ cấp chỉ là gợi ý tìm nguồn chính, không phải bằng chứng |
| L7 | Tên loài/chế phẩm cho cùng một thử nghiệm không nhất quán giữa các nguồn. | Trường loài/chế phẩm có trạng thái `uncertain` và chuyên gia phải chốt |

## 3. Bảng bằng chứng chuẩn (mở rộng `claim_evidence`, cùng một bản ghi với FV-1)

Nhóm cột **[GIẢ ĐỊNH]**, tên cột chưa khóa:

- **Nguồn:** `doi`, `pmid` hoặc mã đăng ký thử nghiệm, `title`, `journal`, `year_published`, `source_type` (`primary_study | systematic_review | narrative_review | trial_registry | protocol | secondary_web`).
- **Phạm vi áp dụng:** `organism_taxon`, `preparation_type` (`purified_compound | extract | whole_product | fermented_product | unknown`), `analyte` (hoạt chất đo), `dose_route_duration` (văn bản).
- **Mức mô hình:** `model_level` (`in_silico | in_vitro | ex_vivo | animal | human_observational | human_rct_placebo | human_rct_active | human_open_label | human_other`), `population`, `sample_size`.
- **Loại kết cục:** `endpoint_type` (`clinical | surrogate_marker | mechanistic | pharmacokinetic | safety`).
- **Kết quả:** `finding` (diễn đạt lại bằng lời mình), `direction` (`supports | no_effect | contradicts | mixed`).
- **Truy vết (theo FV-1):** `locator_type`, `locator_value`, `excerpt`, `excerpt_check_state`, `source_content_sha256`, `access` (`open_access | abstract_only | paywalled`), `full_text_read` (đúng/sai).
- **Thời gian:** `retrieved_at`, `search_window` (khoảng thời gian đã tìm), `retraction_check` (theo FV-4).
- **Cờ khả năng áp dụng (`transfer_flags`)**, mỗi cờ là một lý do hạn chế: `species_mismatch`, `preparation_mismatch`, `unrealistic_dose`, `surrogate_only`, `short_duration`, `small_n`, `active_comparator_only`, `open_label`, `possible_conflict_of_interest`.
- **Thẩm định:** `reviewer`, `reviewer_decision`, `reviewed_at`, `notes`.

**Ví dụ minh họa (diễn đạt lại; đoạn trích ngắn đọc được trong toàn văn mở):**

| Trường | Dòng A | Dòng B |
|---|---|---|
| Nguồn | Lee và cộng sự, *Sci Rep* 2019, DOI 10.1038/s41598-019-52254-x | Radhi và cộng sự, *Molecules* 2021, DOI 10.3390/molecules26195886 (PMID 34641429) |
| Loại / mức | `primary_study` / `animal` (chuột) | `systematic_review` / tổng hợp `in_vitro` và `animal` |
| Phát hiện | Khi uống, cordycepin nguyên dạng không phát hiện được trong huyết tương chuột; một chất chuyển hóa thì được hấp thu | Tác dụng chủ yếu ghi nhận trên tế bào và mô hình động vật; hiệu quả ở người cần chờ thử nghiệm lâm sàng (nhận định tại thời điểm 2021) |
| Đoạn trích (ngắn) | "intact cordycepin was not absorbed following oral administration to rats" | "await the reports of clinical trials" |
| Vị trí | Abstract | Phần Discussion |
| Cờ | `animal` không suy cho người | `year_published=2021`, cần tìm lại nguồn gần đây |
| Trạng thái đoạn trích | Xác nhận thủ công khi đọc toàn văn; **chưa có kiểm tra tự động** | Như bên trái |

## 4. "Thang chuyển từ bằng chứng sang câu viết"

- Mỗi claim khai `population_scope` (`cell | animal | human`), `taxon_scope` và `preparation_scope`.
- **Quy tắc đề xuất [GIẢ ĐỊNH]:**
  1. Bằng chứng `in_silico`, `in_vitro`, `animal` chỉ ủng hộ claim có cùng phạm vi ("trong tế bào nuôi cấy...", "ở chuột..."). Claim về người dựa trên chúng không được vượt `hypothesis_only` (theo FV-5).
  2. Bằng chứng từ loài hoặc chế phẩm khác chỉ được dùng cho claim của loài/chế phẩm đang bàn khi chuyên gia ghi `read_across_allowed` kèm lý do.
  3. Kết cục thay thế (chỉ dấu miễn dịch, v.v.) không ủng hộ claim lâm sàng ("phòng bệnh", "điều trị").
  4. Thử nghiệm nhãn mở hoặc chỉ có nhóm so sánh hoạt chất không đủ để nói "hiệu quả hơn giả dược".
- Người đặt và sửa các quy tắc này là chuyên gia có tên của kênh; SICB chỉ thực thi và ghi vết.

## 5. Quy trình đề xuất

| Bước | Máy làm | Người (chuyên gia) làm |
|---|---|---|
| P1 Đặt vấn đề | | Chốt câu hỏi: đối tượng, chế phẩm, so sánh, kết cục, loài, khoảng thời gian |
| P2 Tìm | Gọi các nguồn có API (PubMed/PMC, Europe PMC, OpenAlex, Crossref, Unpaywall, sổ đăng ký thử nghiệm); ghi truy vấn, ngày, số kết quả | |
| P3 Lọc | Gợi ý giữ hoặc loại theo tiêu chí, ghi lý do | Quyết định cuối |
| P4 Trích | Đọc toàn văn mở, điền bảng, kèm đoạn trích và vị trí; **code kiểm đoạn trích có thật trong bản lưu** | |
| P5 Thẩm định | | Gán `model_level`, cờ khả năng áp dụng, `read_across`, chốt từng dòng |
| P6 Viết | Skill viết chỉ dùng các dòng đã chốt (Fact-Box là một chế độ xem của bảng) | |
| P7 Kiểm lại | SICB kiểm: số trong bản thảo có trong bảng; `assertion_strength` không vượt mức cho phép; trích dẫn lập từ siêu dữ liệu API, không do AI tự gõ | |
| P8 Làm mới | Chạy lại tìm kiếm trong cửa sổ gần đây trước khi xuất bản; gắn cờ bằng chứng cũ | Xem lại các dòng bị gắn cờ |

- Nguồn tìm **chỉ gồm nguồn có API hoặc cho phép truy cập tự động**. Không scrape Google Scholar. Điều khoản, giới hạn tốc độ và độ phủ của từng API **chưa được xác minh** ở đây; cần kiểm khi triển khai.
- Trang web tổng hợp chỉ dùng để gợi ý từ khóa tìm, không đưa vào bảng như bằng chứng.

## 6. Tích hợp với SICB

- Bảng bằng chứng là phần mở rộng của `claim_evidence` (mục 4.3) cộng bản ghi lần tìm (`literature_search_runs`: truy vấn, nguồn, ngày, số kết quả, **[ĐỀ XUẤT]** bảng mới).
- Brief giữ `claim_ids`; chế độ xem cho người thẩm định ở Sheets chỉ là bản chiếu, nguồn sự thật vẫn là Neon (mục 17.1).
- Quy tắc làm mới (P8): bằng chứng cũ hơn **24 tháng** (**[GIẢ ĐỊNH]**) cho chủ đề đang chuyển động nhanh phải được tìm lại trước khi duyệt.

## 7. Giới hạn của đề xuất

- Bài trả phí thường chỉ lấy được phần tóm tắt; các dòng tương ứng phải ghi `abstract_only` và không dùng để chốt claim rủi ro cao nếu chưa có người đọc toàn văn.
- Máy không thay thế việc đánh giá chất lượng nghiên cứu (thiết kế, cỡ mẫu, thiên lệch), việc đó thuộc chuyên gia.
- Không thay thế thẩm định pháp lý về quảng cáo.
- Đoạn trích phải ngắn và bản lưu nguồn tuân thủ bản quyền (xem mục 4 của đề xuất FV v2).
- Dịch từ tiếng Anh sang lời viết tiếng Việt vẫn có rủi ro mất sắc thái; đối chiếu bằng đoạn trích gốc.

## 8. Kiểm chứng bằng một ca thử

- Dùng chủ đề cordycepin làm ca thử đầu tiên: bảng làm tay là tham chiếu.
- Đo **[GIẢ ĐỊNH]**: thời gian của chuyên gia so với làm hoàn toàn thủ công; tỷ lệ dòng do máy điền bị chuyên gia sửa; số lỗi (nhảy mô hình, sai loài, đoạn trích không có trong nguồn) máy bắt được hoặc bỏ sót.
- Chỉ mở rộng sang chủ đề khác khi số lỗi bỏ sót đủ thấp theo ngưỡng do chuyên gia chốt (chưa đặt).

## 9. Điểm cần chủ repo quyết

1. Hướng A (giữ ranh giới, nâng cấp skill viết) hay hướng B (đưa tìm và viết vào SICB)?
2. Nguồn dữ liệu nào được dùng sau khi kiểm điều khoản và giới hạn API?
3. Ai là chuyên gia thẩm định (chủ repo, có cần người thứ hai không)?
4. Cho phép chuyển tiếp giữa loài/chế phẩm (`read_across_allowed`) theo điều kiện nào?
5. Nửa đời làm mới bằng chứng (24 tháng hay khác) và phạm vi chủ đề áp dụng.
6. Phạm vi lưu toàn văn (chỉ bài truy cập mở, đoạn trích, hay chỉ băm và siêu dữ liệu).

## 10. Ngoài phạm vi đề xuất

Tự động đánh giá chất lượng nghiên cứu; thay thế chuyên gia; tư vấn pháp lý; viết và đăng bài.
