# Technical Specification v1.0 — Channel & Topic Intelligence Repo (SICB)

**Phiên bản:** 1.0-revised-draft  
**Ngày cập nhật:** 2026-12-11  
**Trạng thái:** Bản hợp nhất sau rà soát; đủ làm chuẩn thiết kế và bắt đầu triển khai Phase 0. Các giá trị ghi **[GIẢ ĐỊNH]** phải được kiểm chứng bằng eval/backtest trước khi dùng làm quyết định tự động.

> Đây là nguồn chuẩn duy nhất cho schema, scoring, trạng thái và API contract. Module không được tự định nghĩa lại các quy tắc đã nêu ở đây. Bản này thay thế bản `1.0-draft` trước đó. Các điểm chưa thể khóa vì phụ thuộc dữ liệu thực tế được ghi rõ trong mục 14.

---

## 0. Phạm vi và quyết định đã khóa

### 0.1. Phạm vi MVP

| Hạng mục | Quyết định v1.0 |
|---|---|
| Channel | Hai channel profile: `vua_nam` (sản xuất chính), `radar` (nghiên cứu) |
| Nguồn tín hiệu | YouTube Data API trong phạm vi được phép; Google Trends qua API nếu được cấp quyền, nếu không dùng CSV/thủ công; dữ liệu nội bộ Review Hub |
| Quan hệ hệ thống | SICB bổ sung lớp Intelligence; không thay WF2.5 AI Director, Knowledge_DB hoặc Review Hub 2.0 |
| Database | PostgreSQL trên VPS hiện tại; chưa pgvector, Redis, microservices |
| Signal | Chuẩn hóa đa nguồn, lưu provenance, thời gian và trạng thái ToS |
| Topic Memory | Chống trùng theo channel, lưu lịch sử topic và angle |
| Angle Generator | Discovery → Evidence Validation |
| Scoring | 6 chỉ số hiển thị; 5 chỉ số tạo Opportunity Score, Evidence Confidence là hard gate độc lập |
| Fact Verifier | Claim-level; schema và cổng trạng thái từ Core MVP; tự động retrieval/đối chiếu ở Phase 2 |
| Policy Filter | Tách biệt Fact Verifier |
| Editorial Brief | JSON schema v1.1; duyệt tay |
| Approval | Sheets/NocoDB; SICB là nguồn sự thật cho trạng thái cuối cùng |
| API | Job ID, Idempotency-Key, API key tối giản, webhook HMAC |
| Feedback | Chỉ nhận contract cơ bản ở MVP; phân tách Editorial và Creative |
| Weight Tuner | Chỉ thiết kế khả năng đề xuất; không tự áp dụng trong MVP |

### 0.2. Ba quyết định kiến trúc bất biến

1. **Confidence không nằm trong tổng điểm.** Confidence là chỉ số thứ sáu được hiển thị và là hard gate. Điểm Opportunity cao không thể bù cho bằng chứng yếu.
2. **Không tự học trong MVP.** Trọng số, rubric và prompt đều có version. Thay đổi chỉ qua backtest và phê duyệt thủ công.
3. **SICB không thay hệ thống hiện tại.** SICB nghiên cứu và phát hành Editorial Brief; WF2.5 điều phối; Knowledge_DB là nguồn tri thức/claim nội bộ; Review Hub sản xuất và ghi nhận hiệu suất sáng tạo.

### 0.3. Ngoài phạm vi MVP

- Viết hook/kịch bản, tạo scene, dựng video hoặc đăng video.
- Thay thế WF2.5, Knowledge_DB hoặc Review Hub.
- Scraping TikTok tự động hoặc thu thập bằng cách né giới hạn nền tảng.
- Tự động duyệt claim sức khỏe rủi ro cao.
- pgvector, Redis, multi-tenant isolation, phân quyền doanh nghiệp.
- Pillar Balancer, Series Planner, Editorial Calendar nâng cao.
- Tự động tối ưu trọng số/prompt.

---

## 1. System Architecture và ranh giới hệ thống

```text
                 ┌──────────────────────────┐
                 │ n8n: orchestration       │
                 │ cron / approval / hooks  │
                 └────────────┬─────────────┘
                              │ POST /api/v1/jobs
                              ▼
                 ┌──────────────────────────┐
                 │ SICB FastAPI              │
                 │ job API / brief API       │
                 └────────────┬─────────────┘
                              ▼
                 ┌──────────────────────────┐
                 │ PostgreSQL                │
                 │ jobs / signals / topics   │
                 │ scores / claims / briefs  │
                 └────────────┬─────────────┘
                              ▼
                 ┌──────────────────────────┐
                 │ SICB Worker               │
                 │ ingest → normalize        │
                 │ → cluster → angles        │
                 │ → score/gates → brief     │
                 └────────────┬─────────────┘
                              │ pending_approval
                              ▼
                 ┌──────────────────────────┐
                 │ Sheets / NocoDB           │
                 │ human approval            │
                 └────────────┬─────────────┘
                              │ approved
                              ▼
                 ┌──────────────────────────┐
                 │ n8n → WF2.5 → Review Hub  │
                 │ production orchestration │
                 └────────────┬─────────────┘
                              │ video_id + metrics
                              ▼
                 ┌──────────────────────────┐
                 │ SICB feedback endpoint    │
                 │ editorial / creative      │
                 └──────────────────────────┘

Knowledge_DB ── read-only adapter ──► SICB Fact/Claim references
```

### 1.1. Phân định trách nhiệm

| Hệ thống | Sở hữu | Không sở hữu |
|---|---|---|
| SICB | Market signals, topic clusters, opportunity scoring, evidence references, Editorial Brief | Kịch bản, hook, dựng video, đăng video |
| WF2.5 AI Director | Điều phối workflow sản xuất và quyết định routing | Nghiên cứu thị trường chuyên sâu, kho claim khoa học |
| Knowledge_DB | Tài liệu sản phẩm, hồ sơ, claim đã có, nguồn nội bộ | Topic discovery và scoring |
| Review Hub 2.0 | Hook, script, scene, retention/creative workflow, production metrics | Nhu cầu thị trường và quyết định topic |
| n8n | Lịch chạy, chuyển trạng thái, webhook, kết nối các hệ thống | Logic scoring hoặc nghiệp vụ nội bộ SICB |

SICB chỉ đọc Knowledge_DB qua adapter. Không sao chép toàn bộ Knowledge_DB thành một kho thứ hai. Khi có thể, lưu `knowledge_ref`/`claim_ref` thay vì nhân bản tài liệu.

### 1.2. Pipeline

`collect → normalize → deduplicate → cluster → angle_discovery → angle_validation → score → gates → brief`

- `architecture` không nằm trong pipeline MVP; pillar/series/calendar để phase sau.
- Một nguồn lỗi không làm sập toàn bộ job. Stage ghi `degraded`, ghi nguồn thiếu và tiếp tục nếu các stage còn lại đủ dữ liệu.
- Nếu thiếu nguồn bắt buộc hoặc dữ liệu không đủ để chấm, tạo kết quả `needs_evidence` hoặc job `degraded`; không tự điền dữ liệu giả.

### 1.3. Worker

Một Python worker poll bảng `jobs`, dùng transaction và `SELECT ... FOR UPDATE SKIP LOCKED`. Không cần Redis. Job có lease/lock timeout để phục hồi khi worker chết. n8n không chờ request dài; API trả `202 + job_id`.

---

## 2. Repository Structure

```text
channel-intelligence-repo/
├── config/
│   ├── channels/
│   │   ├── vua_nam.yaml
│   │   └── radar.yaml
│   ├── weights/<weights_version>.yaml
│   ├── sources.yaml
│   └── policies.yaml
├── sicb/
│   ├── ingestion/
│   │   ├── youtube_data_api.py
│   │   ├── google_trends.py
│   │   ├── review_hub_adapter.py
│   │   ├── signal_normalizer.py
│   │   └── comment_miner.py          # Phase 2
│   ├── quality/
│   │   ├── deduplicator.py
│   │   ├── source_lineage.py
│   │   └── evidence_validator.py
│   ├── analysis/
│   │   ├── cluster_engine.py
│   │   ├── angle_generator.py
│   │   └── opportunity_scorer.py
│   ├── guardrails/
│   │   ├── claim_extractor.py
│   │   ├── fact_verifier.py          # retrieval Phase 2
│   │   └── policy_filter.py
│   ├── delivery/
│   │   ├── brief_builder.py
│   │   └── webhook_dispatcher.py
│   ├── api/                          # routes; no separate auth subsystem
│   ├── models/                       # Pydantic models
│   └── db/                           # Alembic + repositories
├── tests/{unit,integration,evaluation}/
├── scripts/{backtest.py,seed_eval_set.py}
└── pyproject.toml
```

MVP chỉ có API key middleware đơn giản đọc secret từ environment. Không xây module phân quyền, user/role, OAuth hoặc governance framework riêng. Không để API công khai không xác thực.

---

## 3. Data Sources, quota và tuân thủ

### 3.1. Source matrix

| Nguồn | MVP usage | Fallback | Điều kiện |
|---|---|---|---|
| YouTube Data API | Khám phá/đọc metadata trong phạm vi API được phép; dữ liệu kênh của chính mình qua nguồn phù hợp | CSV/manual import | Phải rà soát Developer Policies và API Terms trước khi tổng hợp dữ liệu nhiều chủ sở hữu nội dung |
| Google Trends | Tín hiệu quan tâm tìm kiếm | CSV export/thủ công | API hiện là alpha access; không giả định chắc chắn được cấp quyền |
| Review Hub | Metrics nội bộ của Vua Nấm và video được quản lý | CSV/Google Sheets export | Nguồn chính cho hiệu suất kênh; phân biệt `0` với `null` |
| Knowledge_DB | Claim/tài liệu/hồ sơ nội bộ | Gắn cờ thiếu nguồn | Read-only; giữ reference nguồn gốc |
| PubMed/Europe PMC | Claim y sinh/sức khỏe ở Phase 2 | Duyệt thủ công | Không dùng một bài báo đơn lẻ để xác nhận claim sản phẩm/điều trị |

### 3.2. YouTube API compliance gate

YouTube API có quota mặc định theo tài liệu hiện hành: `search.list` có bucket 100 request/ngày; các endpoint còn lại có tổng quota mặc định 10.000 units/ngày. Quota có thể thay đổi và phải kiểm tra trong Google Cloud Console của project thực tế.

**Ràng buộc quan trọng:** Developer Policies giới hạn việc tổng hợp API Data giữa các content owner khác nhau, trừ các trường hợp được phép theo chính sách. Vì vậy:

1. Không xây scoring thị trường dựa trên việc gom API Data của nhiều kênh/đối thủ trước khi xác nhận use case phù hợp chính sách.
2. Dữ liệu hiệu suất nội bộ của kênh do người dùng quản lý được lưu theo channel và mục đích đã khai báo.
3. Với nghiên cứu đối thủ, nếu quyền tổng hợp API Data chưa rõ, dùng nguồn được cấp phép phù hợp hoặc dữ liệu người vận hành nhập thủ công; không né hạn chế bằng scraping.
4. Không tải/lưu bản sao audiovisual content từ YouTube bằng API.
5. Lưu `tos_review_status`, `tos_reviewed_at`, `data_scope` cho từng source adapter. Source chưa được duyệt không được bật trong production.

Quota mặc định là thông tin tham khảo, không phải cam kết quota của project. Lập quota budget trong `config/sources.yaml`; theo dõi request, units, lỗi và ngày reset.

### 3.3. Google Trends

Tài liệu Google hiện mô tả Trends API ở giai đoạn alpha và yêu cầu đăng ký quyền truy cập. Vì thế adapter phải hỗ trợ hai chế độ:

- `api`: chỉ bật khi project được cấp quyền.
- `csv_manual`: nhập dữ liệu đã xuất từ giao diện Google Trends, lưu query, geography, time range, collected_at và file reference.

Nếu không có dữ liệu Trends, ghi `source_status=unavailable`; không thay bằng dữ liệu suy đoán.

### 3.4. NCBI E-utilities

Ở Phase 2, PubMed retrieval dùng E-utilities. Mặc định không vượt 3 request/giây/IP; nếu cần cao hơn, dùng API key và tuân thủ giới hạn NCBI (mặc định 10 request/giây với key). Luôn gửi `tool` và `email`, cache PMID/DOI, truy vấn theo batch/History khi phù hợp.

### 3.5. Source Registry

Mỗi source adapter phải có:

- `source_id`, `provider`, `source_type`, `data_scope`.
- `tos_review_status`: `pending | approved | restricted | blocked`.
- `reliability_score` 0–1, `reliability_rationale`, `reviewed_at`.
- `retention_policy`, `refresh_interval`, `quota_limit`, `cost_model`.
- `enabled` boolean.

Không bật source nếu `tos_review_status` là `pending`, `restricted` hoặc `blocked` mà chưa có rule giới hạn cụ thể.

---

## 4. PostgreSQL Schema — yêu cầu chuẩn hóa

Quy ước: ID có prefix (`SIG_`, `TOP_`, `ANG_`, `CLM_`, `RUN_`, `BRF_`, `JOB_`). Timestamps dùng `timestamptz`. Dữ liệu linh hoạt dùng `jsonb`. Các bảng nghiệp vụ phải có `created_at`; dữ liệu có thể cập nhật cần `updated_at`.

### 4.1. Bảng lõi

Các bảng của bản gốc được giữ: `channels`, `sources`, `signals`, `topics`, `topic_signals`, `comment_insights`, `angles`, `claims`, `weights_versions`, `scoring_runs`, `briefs`, `brief_status_history`, `jobs`, `webhook_deliveries`, `feedback_metrics`.

### 4.2. Bổ sung/sửa trường bắt buộc

**`channels`**
- `channel_id` PK; `config_version`; `config jsonb`; `active`.
- Channel profile phải định nghĩa `role` (`production | research`), audience, pillars, brand stance, prohibited topics/claims, language, geography, refresh cadence.

**`sources`**
- Bổ sung `provider`, `data_scope`, `tos_review_status`, `tos_reviewed_at`, `reliability_rationale`, `retention_policy`, `refresh_interval`, `enabled`.
- `reliability` là đánh giá vận hành có lý do và ngày rà soát, không phải sự thật khách quan bất biến.

**`signals`**
- Bổ sung `source_family_id`, `parent_source_id`, `published_at`, `collected_at`, `valid_until`, `source_scope`, `content_hash`, `author_hash_method`, `raw_retention_expires_at`.
- `observed_at` là thời điểm tín hiệu xảy ra/được đăng; `collected_at` là thời điểm SICB thu thập. Không dùng lẫn hai trường.
- `author_hash` chỉ lưu khi nguồn/API và chính sách cho phép; không cố tái nhận diện cá nhân. Nếu không có tác giả, để null.

**`topics`**
- Bổ sung `first_seen_at`, `last_seen_at`, `trend_direction`, `decay_half_life_days`, `status_reason`.
- Fingerprint + `pg_trgm` là phương pháp MVP; không dùng vector.

**`angles`**
- Bổ sung `created_by_model`, `prompt_version`, `validated_at`, `validation_notes`.

**`claims`**
- Bổ sung `risk_level`, `verification_status`, `knowledge_ref`, `review_required`, `reviewer`, `reviewed_at`, `valid_until`.
- `fact_status` không được gộp với `policy_status`.

**`scoring_runs`**
- Giữ append-only. Bổ sung `score_interval`, `unstable_score`, `model_version`, `prompt_version`, `input_hash`, `cost_input_tokens`, `cost_output_tokens`, `estimated_cost_usd`.
- `sub_scores` có đủ 6 chỉ số; `final_score` chỉ tính từ 5 chỉ số Opportunity, không bao gồm Confidence.

**`jobs`**
- Bổ sung `stage`, `progress`, `started_at`, `finished_at`, `locked_by`, `lock_expires_at`, `request_hash`, `callback_url`, `cost_summary`.
- `idempotency_key` unique; cùng key + cùng request hash trả job cũ; cùng key + body khác trả 409.

**`webhook_deliveries`**
- Bổ sung `event_id`, `payload_hash`, `response_excerpt`, `next_retry_at`, `status`.

### 4.3. Bảng nên thêm

```sql
CREATE TABLE source_lineage (
  source_family_id text PRIMARY KEY,
  canonical_source_url text,
  publisher_id text,
  parent_source_id text,
  relationship text NOT NULL, -- original | repost | syndication | unknown
  assessed_by text NOT NULL,  -- rule | human
  assessed_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE claim_evidence (
  claim_evidence_id text PRIMARY KEY,
  claim_id text NOT NULL REFERENCES claims,
  source_id text NOT NULL REFERENCES sources,
  external_id text,           -- PMID / DOI / legal document ID
  source_url text,
  evidence_level text,
  population text,
  intervention_or_subject text,
  outcome text,
  limitations jsonb NOT NULL DEFAULT '[]',
  relevance_status text NOT NULL, -- direct | partial | indirect | irrelevant
  retrieved_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE eval_items (
  eval_item_id text PRIMARY KEY,
  eval_set_version text NOT NULL,
  item_type text NOT NULL,    -- topic | comment | claim | brief
  input_snapshot jsonb NOT NULL,
  gold_labels jsonb NOT NULL,
  adjudication_status text NOT NULL DEFAULT 'unreviewed',
  created_at timestamptz NOT NULL DEFAULT now()
);
```

### 4.4. Bất biến dữ liệu

- `weights_versions` và `scoring_runs` append-only.
- Không update kết quả scoring cũ; tái tính tạo `run_id` mới từ snapshot cũ.
- Không xóa provenance khi topic/brief bị retire.
- Mọi transition của Brief ghi vào `brief_status_history`.
- Lưu raw data theo retention policy của từng nguồn; không mặc định lưu vô thời hạn.

---

## 5. Signal, Topic và Source Independence

### 5.1. Signal contract

```python
class Signal(BaseModel):
    signal_id: str
    channel_id: str
    source_id: str
    source_family_id: str | None
    parent_source_id: str | None
    raw_topic: str
    source_url: HttpUrl | None
    source_scope: str
    published_at: datetime | None
    observed_at: datetime
    collected_at: datetime
    valid_until: datetime | None
    author_hash: str | None
    raw_payload_ref: str | None
    content_hash: str
    dedup_key: str
```

Không buộc mọi source phải có author, comment hoặc engagement. Trường không áp dụng là `null`, không điền 0.

### 5.2. Deduplication

- Ưu tiên canonical URL + provider ID.
- Nếu không có URL ổn định: hash nội dung chuẩn hóa + source ID + time bucket.
- Dùng `source_family_id` để gom bản đăng lại/syndication cùng nguồn gốc.
- Không dùng một `dedup_key` chung cho mọi nền tảng nếu nội dung khác ngữ cảnh.
- Topic fingerprint dùng normalize text + PostgreSQL `pg_trgm`; ngưỡng ban đầu **[GIẢ ĐỊNH] 0.60**, phải hiệu chuẩn bằng tập topic trùng/không trùng đã gán nhãn.

### 5.3. Định nghĩa nguồn độc lập

Hai quan sát không tự động là hai nguồn độc lập chỉ vì khác URL hoặc khác người bình luận.

- `unique_author_count`: số tác giả khác nhau trong cùng phạm vi dữ liệu, sau dedup; không suy đoán danh tính từ dữ liệu ẩn danh.
- `independent_source_count`: số `source_family_id` độc lập hỗ trợ cùng một insight.
- Nguồn là phụ thuộc nếu là repost/syndication, cùng nội dung gốc, cùng chuỗi phân phối hoặc trích dẫn lại một nguồn duy nhất mà không có xác minh độc lập.
- Google Trends là một source family theo query/geography/time window; không quy đổi thành số tác giả.
- Metrics nội bộ Review Hub là nguồn first-party riêng, không được cộng như một nguồn thị trường độc lập nếu chỉ phản ánh hiệu suất video của chính kênh.
- Khi quan hệ không rõ, đánh `relationship=unknown`; không mặc định là độc lập.

**Nguyên tắc:** `unique_author_count`, `source_video_count` và `independent_source_count` là ba số khác nhau. Không cộng chúng thành một chỉ số.

---

## 6. Comment Miner — Phase 2

Bốn tầng bất biến:

1. **Raw:** lưu reference, comment text theo retention/ToS, video context, timestamp, source ID; không chỉ lưu diễn giải.
2. **Classification:** phân loại intent/pain/emotion; mỗi nhãn có `classification_confidence`, model/prompt version.
3. **Aggregation:** `total_comment_count`, `unique_author_count`, `source_video_count`, `independent_source_count`, phân phối intent; loại spam/duplicate có audit trail.
4. **Interpretation:** LLM tổng hợp insight, nêu evidence spans và limitations; không biến comment thành kết luận market demand tự động.

Nhãn tối thiểu: `question`, `complaint`, `skepticism`, `purchase_intent`, `comparison`, `experience_share`, `spam`, `irrelevant`.

**Nguyên tắc:** Comment → Pain Point → Market Demand là ba tầng suy luận khác nhau. Một comment là quan sát; pain point là diễn giải; market demand là giả thuyết cần tín hiệu độc lập hỗ trợ.

Không thu thập comment nếu API/ToS không cho phép. Không lưu thông tin định danh trực tiếp; hash author ID chỉ khi có cơ sở hợp lệ, dùng salt nội bộ và không nhằm tái nhận diện.

---

## 7. Opportunity Scoring Algorithm

### 7.1. Sáu chỉ số

| Chỉ số | Vai trò | Tính bằng | Ghi chú |
|---|---|---|---|
| Demand | Nhu cầu/tín hiệu quan tâm | Code | Không đồng nhất views với demand |
| Momentum | Tốc độ tăng/giảm | Code | So sánh cửa sổ thời gian tương đương |
| Emotional Intensity | Cường độ vấn đề/cảm xúc | LLM theo rubric + aggregation code | Không dùng self-reported confidence của LLM làm evidence confidence |
| Content Gap | Câu hỏi chưa được giải đáp tốt | Code + LLM | Phải lưu tập nội dung đối chiếu |
| Channel Fit | Mức phù hợp kênh | Rules + LLM rubric | Luật cứng có quyền loại |
| Evidence Confidence | Chất lượng bằng chứng | Code + provenance | Hard gate, không nằm trong final score |

### 7.2. Rubric và cách tính

Mọi sub-score nằm trong [0,100]. Rubric version được lưu cùng `scoring_version`.

**Demand**
- 0–19: không có tín hiệu đủ tin cậy hoặc chỉ có tín hiệu đơn lẻ.
- 20–39: có tín hiệu nhưng ít lặp lại/ít nguồn.
- 40–59: nhu cầu lặp lại ở một số nguồn hoặc nhiều tác giả.
- 60–79: nhiều tác giả/nguồn độc lập cùng thể hiện nhu cầu cụ thể.
- 80–100: tín hiệu lặp lại mạnh, có hành động/ý định rõ, được nhiều nguồn hợp lệ hỗ trợ.
- Code chuẩn hóa percentile trong cùng channel, geography, source type và time window; không so lượt xem tuyệt đối giữa kênh khác quy mô.
- Tín hiệu search interest, comment intent và first-party performance phải lưu thành feature riêng trước khi tổng hợp. Không để một nguồn đơn lẻ chi phối.

**Momentum**
- Code tính thay đổi của tín hiệu trong 7 ngày gần nhất so với baseline 28 ngày trước đó; dùng cùng loại metric và cùng nguồn.
- Nếu thiếu chuỗi thời gian, trả `null` hoặc `insufficient_data`, không gán 50.
- Winsorize/outlier handling và percentile mapping phải được version hóa.

**Emotional Intensity**
- LLM phân loại mức 0–4 theo rubric: 0 neutral; 1 quan tâm nhẹ; 2 vấn đề/câu hỏi rõ; 3 pain/urgency mạnh; 4 nhu cầu cấp thiết hoặc ý định hành động rõ.
- Aggregate bằng code theo tác giả độc lập và source family, không theo tổng comment thô.
- Chạy một lần cho phần lớn mẫu; chỉ re-run/đưa human review với mẫu mơ hồ. Không mặc định gọi LLM ba lần cho mọi item.
- Lưu `classification_confidence` riêng; đánh giá bằng human-labeled sample.

**Content Gap**
- 0–19: nội dung hiện có trả lời tốt, không thấy câu hỏi chưa được đáp ứng.
- 20–39: chỉ còn khác biệt nhỏ.
- 40–59: một số câu hỏi/đối tượng chưa được giải thích đầy đủ.
- 60–79: nhiều câu hỏi lặp lại nhưng nội dung hiện có thiếu chiều sâu, bằng chứng hoặc tính ứng dụng.
- 80–100: khoảng trống rõ, có bằng chứng người xem hỏi và corpus đối chiếu cho thấy thiếu câu trả lời hữu ích.
- LLM được phép phân loại chất lượng câu trả lời; code quản lý corpus, số lượng và nguồn. Không tuyên bố “chưa ai làm” nếu không có corpus tìm kiếm đủ rõ.

**Channel Fit**
- Chấm theo persona/audience, pillar, brand stance, năng lực sản xuất, relevance với channel role.
- Mỗi chiều có rubric 0–4; code quy đổi về 0–100. LLM chỉ đề xuất nhãn kèm lý do; rule cứng kiểm tra chủ đề cấm, claim không phù hợp và nguồn tri thức.
- `channel_fit < fit_min` là hard fail.

**Evidence Confidence**
- Công thức ở mục 8. Confidence không phải điểm tự tin do LLM tự khai báo và không phải xác suất thống kê cho đến khi được calibration.

### 7.3. Công thức Opportunity Score

Chỉ năm chỉ số đầu được tính:

```text
opportunity_score =
    0.30 * demand
  + 0.15 * momentum
  + 0.15 * emotional_intensity
  + 0.15 * content_gap
  + 0.25 * channel_fit
```

Đây là trọng số khởi tạo **[GIẢ ĐỊNH v0.1]**, chỉ dùng làm baseline backtest; không được coi là tối ưu hoặc bất biến. `sum(weights)=1`. Các trọng số thực tế nằm trong file versioned `config/weights/`.

`pillar_adjustment = 1.0` trong MVP. Không áp dụng pillar balancing ở Phase 1/2.

### 7.4. Tier

- `rejected`: hard fail policy, channel fit hoặc claim gate không thể khắc phục.
- `needs_evidence`: Opportunity Score có tiềm năng nhưng thiếu confidence/independence/claim evidence.
- `priority`: qua toàn bộ gate và `opportunity_score >= priority_min`.
- `standard`: qua toàn bộ gate và `opportunity_score >= standard_min`.
- Dưới `standard_min`: không tạo brief sản xuất; lưu candidate nếu còn giá trị theo dõi.

Ngưỡng khởi tạo **[GIẢ ĐỊNH]**: `priority_min=75`, `standard_min=60`, `fit_min=50`. Backtest phải có quyền thay đổi.

### 7.5. Độ bất định

LLM score phải lưu `score_interval` hoặc `classification_confidence`. Chỉ đánh `unstable_score` khi có phép đo lặp/độ bất định được định nghĩa rõ. Không gọi lặp ba lần mặc định chỉ để tạo min–max giả tạo. Phần code phải deterministic với cùng input và cùng version.

---

## 8. Evidence Confidence Gate

### 8.1. Confidence index

Confidence index 0–100 gồm:

```text
source_quality      = weighted mean of approved source reliability (0..100)
independence        = min(100, independent_source_count / N_target * 100)
agreement           = share of independent source families supporting the same interpretation
freshness           = 100 * exp(-age_days / half_life_days)
context_integrity   = score for preserved source context, timestamp, provenance and non-truncated evidence

confidence =
    0.25 * source_quality
  + 0.25 * independence
  + 0.20 * agreement
  + 0.15 * freshness
  + 0.15 * context_integrity
```

Giá trị khởi tạo **[GIẢ ĐỊNH]**: `N_target=3` source families; `half_life_days=30`. Có thể cấu hình khác theo loại topic, nhưng mọi thay đổi phải version hóa.

`source_quality` chỉ tính từ source đã `tos_review_status=approved`; source chưa được duyệt không đóng góp điểm. `agreement` phải xét cả bằng chứng trái chiều; không loại bỏ tín hiệu mâu thuẫn để tăng confidence.

### 8.2. Gate

| Gate | Điều kiện khởi tạo | Hành động |
|---|---|---|
| G1 Confidence | `confidence >= 70` | Mới đủ điều kiện tier priority/standard; 50–69 = needs_evidence; dưới 50 = low evidence |
| G2 Independence | `independent_source_count >= 3` | Nếu chưa đủ, chỉ có thể đi tiếp dạng `emerging_hypothesis` với experiment rõ ràng và không được gắn `strong_evidence` |
| G3 Claim | Claim bắt buộc xác minh phải ở trạng thái được phép theo risk policy | Hard gate trước `approved` |
| G4 Policy | `policy_status != blocked` | Hard gate |
| G5 Fit | `channel_fit >= fit_min` | Hard gate |
| G6 Provenance | Có source refs, collected_at và source scope hợp lệ | Hard gate để tạo Brief có bằng chứng |

Ngưỡng 70 và số nguồn 3 là **[GIẢ ĐỊNH]**, cần kiểm tra false-positive trên eval set. Ngách nhỏ được phép tạo `emerging_hypothesis`, nhưng phải trình bày rõ độ bất định và mục tiêu thử nghiệm; không được mô tả như kết luận đã được thị trường xác nhận.

### 8.3. Ba confidence không được gộp

- `market_signal_confidence`: độ mạnh bằng chứng cho thấy người xem quan tâm.
- `claim_evidence_confidence`: độ phù hợp/chất lượng bằng chứng cho một claim cụ thể.
- `classification_confidence`: độ chắc chắn của tác vụ phân loại LLM.

Không dùng market demand để chứng minh claim khoa học. Không dùng classification confidence thay source evidence.

---

## 9. Angle Generation và Fact/Policy Verification

### 9.1. Angle Discovery

Sinh 5–10 góc **[GIẢ ĐỊNH]** từ topic, theo các lăng kính: câu hỏi chưa được trả lời, so sánh, cơ chế, phản trực giác nếu có căn cứ, trải nghiệm/ứng dụng, hiểu lầm phổ biến. Không bắt buộc phải có góc phản trực giác.

### 9.2. Angle Validation

Với từng angle:
1. Trích từng claim và gán loại/risk level.
2. Gắn source refs hoặc `knowledge_ref`.
3. Đánh giá claim-level evidence.
4. Kiểm tra mâu thuẫn, giới hạn nghiên cứu và mức khớp với channel.
5. Gán angle status.

| Angle status | Điều kiện |
|---|---|
| `verified_angle` | Các claim trọng yếu được hỗ trợ trực tiếp; không còn claim rủi ro cao chưa giải quyết |
| `partially_supported` | Có phần được hỗ trợ, nhưng luận điểm còn giới hạn/thiếu nguồn |
| `hypothesis` | Giả thuyết có thể thử nghiệm, được gắn nhãn rõ và không trình bày như sự thật |
| `rejected` | Có claim bị bác bỏ, mâu thuẫn nghiêm trọng hoặc vi phạm policy không thể khắc phục |

### 9.3. Claim taxonomy

Tối thiểu:
- `scientific_health`
- `product_composition`
- `certificate_compliance`
- `statistic`
- `legal_regulatory`
- `platform_policy`
- `experience_testimonial`
- `opinion`

Mỗi claim có `risk_level`: `low | medium | high | critical`.

### 9.4. Fact Verifier workflow

**Phase 1:** có claim extraction/schema, Knowledge_DB references và trạng thái `unverified`; claim không đủ căn cứ không được phép xuất hiện như khẳng định thực tế. Không bắt buộc triển khai full PubMed retrieval trong Core MVP.

**Phase 2:** triển khai retrieval và evidence matching:
- Y sinh/sức khỏe: PubMed/NCBI E-utilities, Europe PMC, DOI/Crossref và nguồn hướng dẫn chính thức phù hợp.
- Thành phần/chỉ tiêu sản phẩm: hồ sơ kiểm nghiệm, công bố, specification và Knowledge_DB.
- Chứng nhận: tổ chức cấp, mã chứng nhận, phạm vi, chủ thể và thời hạn hiệu lực.
- Pháp lý/chính sách: văn bản chính thức, ngày hiệu lực và tình trạng còn hiệu lực.
- Trải nghiệm: chỉ là trải nghiệm được ghi nhận; không nâng thành kết luận nhân quả/khoa học.

Fact Verifier phải đối chiếu: đối tượng nghiên cứu, loài/người, can thiệp/chất, liều, kết cục, thiết kế nghiên cứu, giới hạn và khả năng suy rộng. Một nghiên cứu in-vitro/động vật không đủ để chứng minh hiệu quả lâm sàng ở người hoặc hiệu quả của sản phẩm thương mại.

LLM chỉ hỗ trợ claim extraction, search query và tóm tắt nguồn đã truy xuất. LLM không được tự xác nhận claim nếu không có source record. Không coi việc có DOI/PMID là bằng chứng tự động xác nhận.

### 9.5. Fact status và policy status

`fact_status`: `supported | limited | conflicting | unverified | rejected`.

`policy_status`: `passed | review_required | blocked`.

Hai trường độc lập. `policy_status=passed` không có nghĩa claim đúng.

**Human review bắt buộc:**
- Mọi claim `high` hoặc `critical` trước khi xuất hiện trong nội dung sản xuất.
- Claim sức khỏe có hàm ý điều trị, phòng bệnh, thay thế thuốc hoặc tác động sinh lý đáng kể.
- Claim chứng nhận/pháp lý không có bản gốc hoặc còn tranh chấp.
- Claim có nguồn mâu thuẫn hoặc chỉ có bằng chứng gián tiếp.

Claim critical có thể bị chặn theo policy; không được hợp thức hóa chỉ bằng một nghiên cứu đơn lẻ.

---

## 10. Editorial Brief Schema v1.1

```yaml
brief_id: BRF_YYYYMMDD_NNN
schema_version: '1.1.0'
channel_id: string
status: draft | needs_evidence | pending_approval | approved | rejected | produced | published | measured | expired
topic:
  topic_id: string
  topic_core: string
  pillar: string | null
  series_id: string | null
  episode_number: integer | null
  prerequisite_brief_ids: []
evidence:
  signal_ids: []
  source_refs: []
  independent_source_count: integer
  unique_author_count: integer | null
  evidence_status: string
  market_signal_confidence: number
  emerging_hypothesis: boolean
  limitations: []
editorial_angle:
  selected_angle_id: string
  selected_angle: string
  angle_status: verified_angle | partially_supported | hypothesis | rejected
  alternative_angles: []
  thesis: string
  claim_ids: []
scoring:
  run_id: string
  scoring_version: string
  weights_version: string
  sub_scores:
    demand: number
    momentum: number | null
    emotional_intensity: number | null
    content_gap: number | null
    channel_fit: number
    evidence_confidence: number
  opportunity_score: number
  tier: priority | standard | needs_evidence | rejected
  gate_results: {}
  unstable_score: boolean
experiment:
  hypothesis: string | null
  primary_metric: string | null
  secondary_metrics: []
guardrails:
  fact_status: string
  policy_status: string
  claim_verification_required: boolean
  avoid_phrases: []
  reviewer_notes: string | null
production_contract:
  target_duration_sec: integer | null
  format: string
  pacing: string | null
  engine: Review_Hub_2.0
lifecycle:
  created_at: datetime
  expires_at: datetime | null
  video_id: string | null
```

### 10.1. Brief state machine

```text
draft → needs_evidence | pending_approval
needs_evidence → pending_approval | rejected
pending_approval → approved | rejected
approved → produced → published → measured
any non-terminal state → expired (theo expires_at)
```

Chỉ `approved` được gửi sang WF2.5/Review Hub. Approval là thao tác người dùng; SICB không tự approve trong MVP. SICB kiểm tra lại gate khi transition sang `approved`, không chỉ tin vào giá trị từ Sheets/NocoDB.

### 10.2. Idempotent Brief identity

Không nên chỉ dùng `(channel_id, topic_id, angle_id)` làm unique vĩnh viễn vì topic có thể được tái nghiên cứu sau khi evidence thay đổi. Dùng `brief_fingerprint = hash(channel_id + topic_id + angle_id + research_window + scoring_version)` hoặc quy tắc tương đương; cho phép tạo brief mới khi evidence materially changed hoặc qua `republish_after_months`.

---

## 11. API và Webhook Contract

### 11.1. Authentication

- MVP dùng `X-API-Key` từ environment secret; không lưu key trong YAML/DB.
- Chỉ expose qua HTTPS/reverse proxy; giới hạn IP nếu hạ tầng hỗ trợ.
- Không xây auth service, user roles hoặc OAuth trong MVP.
- Không để endpoint transition/feedback public không xác thực.

### 11.2. Endpoints

| Endpoint | Mục đích |
|---|---|
| `POST /api/v1/jobs` | Tạo job `research | analyze | generate_briefs | run_all`; `Idempotency-Key` bắt buộc; trả 202 + job_id |
| `GET /api/v1/jobs/{job_id}` | Trạng thái, stage, progress, cost summary |
| `GET /api/v1/briefs/{brief_id}` | Lấy brief |
| `GET /api/v1/briefs?channel_id=&status=` | Liệt kê brief |
| `POST /api/v1/briefs/{brief_id}/transition` | approve/reject; cần actor/reason |
| `POST /api/v1/feedback` | Nhận metrics editorial/creative theo brief/video và window |
| `POST /api/v1/scoring/recompute` | Backtest/recompute từ snapshot cũ; không thay lịch sử |

### 11.3. Idempotency và retry

- Cùng `Idempotency-Key` + cùng request hash: trả job cũ.
- Cùng key + request khác: `409`.
- Retry chỉ áp dụng lỗi transient; lỗi schema/policy không retry vô hạn.
- Job lưu attempts, stage, last_error, lock expiry và timestamps.

### 11.4. Webhook

- HMAC SHA-256 trên raw request body: `X-SICB-Signature: sha256=...`.
- `X-SICB-Timestamp`; reject timestamp quá 5 phút; chống replay bằng event ID đã nhận.
- Events: `job.completed`, `job.failed`, `brief.pending_approval`, `brief.approved`, `brief.rejected`.
- Retry có backoff; lưu status, HTTP status, payload hash, attempt, next retry.
- Webhook không chứa dữ liệu cá nhân hoặc raw comments không cần thiết.

### 11.5. Feedback contract

`layer=editorial`: topic, pillar, angle, save/share, audience response, click/order nếu có.

`layer=creative`: hook, script structure, duration, pacing, visual, voice, editing. Creative feedback thuộc Review Hub; SICB chỉ tham chiếu, không dùng để tự chỉnh điểm topic trong MVP.

---

## 12. n8n Integration

- **Workflow A – Research:** Cron → `POST /jobs` với channel_id và idempotency key theo channel/ngày.
- **Workflow B – Approval queue:** job completed → đọc brief → ghi Sheets/NocoDB với evidence, score, gate, claim và trạng thái.
- **Workflow C – Manual approval:** thay đổi status trên Sheets/NocoDB → gọi transition endpoint; SICB xác thực lại toàn bộ gate.
- **Workflow D – Production:** `brief.approved` → xác minh HMAC → gửi production contract qua WF2.5; WF2.5 quyết định routing tới Review Hub.
- **Workflow E – Feedback:** sau 48 giờ và 7 ngày, lấy metric qua connector hiện có rồi gửi `/feedback`.

n8n gọi API cấp cao, không gọi module Python nội bộ. SICB lỗi không được làm nghẽn pipeline sản xuất đang hoạt động.

---

## 13. Eval Set, Testing và Backtesting

### 13.1. Eval set tối thiểu

Mục tiêu thu thập ban đầu **[GIẢ ĐỊNH]**:
- 50–100 topic candidates đã gán nhãn người duyệt.
- 500–1.000 comments nếu Comment Miner đã có dữ liệu hợp lệ.
- 100–200 claims cho Fact Verifier nếu có đủ claim đa dạng.
- 30–50 Editorial Brief để đánh giá mức hữu ích.

Nếu dữ liệu thực tế ít hơn, vẫn bắt đầu được nhưng phải báo rõ `sample_size` và không tuyên bố mô hình đã hiệu chuẩn.

### 13.2. Gold labels

Topic: `demand_label`, `market_evidence_label`, `channel_fit_label`, `editorial_value_label`.

Comment: intent, pain point, emotion level, spam/irrelevant.

Claim: fact status, risk level, source relevance, human-review requirement.

Brief: accept/reject, major_revision/minor_revision, reason codes.

Nhãn cần có người duyệt; ca tranh chấp phải được adjudicate. Không chỉ dùng nhãn tốt/tạm/dở nếu cần đánh giá riêng từng thành phần.

### 13.3. Chia tập

Chia theo thời gian để tránh leakage:
- Calibration/train: giai đoạn cũ.
- Validation: giai đoạn kế tiếp.
- Holdout: giai đoạn mới nhất, chỉ dùng đánh giá cuối.

Không dùng cùng một tập vừa tune weights vừa báo cáo performance cuối.

### 13.4. Metrics

| Module | Metrics |
|---|---|
| Comment classification | Macro-F1, per-class precision/recall, confusion matrix |
| Topic clustering | Pairwise precision/recall, duplicate false-positive/false-negative |
| Scoring | Precision@K, NDCG@K, rank agreement với người duyệt |
| Confidence gate | False-qualified rate; tỷ lệ evidence yếu lọt gate |
| Fact Verifier | False approval rate, false rejection rate, human-review rate |
| Brief | Approval rate, major revision rate, evidence completeness |

Với Fact Verifier, ưu tiên giảm false approval. Không tối ưu accuracy tổng thể nếu phải đánh đổi bằng việc duyệt nhầm claim rủi ro cao.

### 13.5. Backtest governance

Mỗi run lưu `scoring_version`, `weights_version`, `prompt_version`, `model_version`, `eval_set_version`, `input_snapshot`, cost. Chỉ thay đổi khi chạy so sánh trên cùng eval set và có review thủ công. Giữ holdout không bị dùng trong vòng tune.

Historical video performance không phải ground truth tuyệt đối cho topic: retention và views còn phụ thuộc hook, script, thời lượng, thời điểm đăng và chất lượng sản xuất. Vì vậy backtest dùng để loại cấu hình kém và kiểm tra tương quan, không chứng minh causal effect.

### 13.6. Acceptance tests MVP

1. Không Brief nào được `approved` nếu còn claim bắt buộc xác minh ở trạng thái `unverified`, `conflicting` hoặc `rejected`.
2. `policy_status=passed` không tự làm `fact_status` thành supported.
3. Cùng input + cùng code/rubric/weights version cho cùng điểm phần deterministic.
4. Recompute không sửa kết quả scoring cũ.
5. Idempotency không tạo job/brief trùng.
6. Source bị `tos_review_status` không hợp lệ không được dùng trong production scoring.
7. Job ghi rõ nguồn thiếu, token usage, chi phí ước tính và trạng thái degraded.

---

## 14. Chi phí, giới hạn và vận hành

### 14.1. Token budget khởi tạo

Mục tiêu benchmark cho một research run **[GIẢ ĐỊNH]**: 30 topic candidates, tối đa 300 comments được phân loại (Phase 2), tối đa 10 briefs.

| Công đoạn | Input tokens | Output tokens |
|---|---:|---:|
| Comment classification | 60k–100k | 10k–20k |
| Topic/angle analysis | 20k–35k | 5k–10k |
| Brief generation | 10k–20k | 5k–10k |
| Tổng | 90k–155k | 20k–40k |

Đây là capacity budget để benchmark, không phải token usage đã đo. Phase 1 không cần Comment Miner nên chi phí thực tế phải thấp hơn. Đo token thực tế theo model/provider rồi cập nhật.

### 14.2. Cost control

- Code dedup/filter trước LLM.
- Batch comments; không gọi một request cho mỗi comment.
- Cache theo `content_hash + prompt_version + model_version`.
- Model tiết kiệm cho classification; model mạnh chỉ cho angle/brief cần thiết.
- Giới hạn số topic được phân tích sâu và số brief mỗi job.
- Log `input_tokens`, `output_tokens`, model, estimated cost và actual billed cost nếu provider cung cấp.
- Job vượt `max_cost_usd` phải dừng hoặc chuyển `degraded`, không tự tiếp tục.

### 14.3. Ngân sách mục tiêu

Mục tiêu dự trù **[GIẢ ĐỊNH] 20–50 USD/tháng** cho LLM ở quy mô thử nghiệm nhỏ; không bao gồm công sức vận hành. Đây không phải báo giá cam kết. Chưa chọn model/provider nên chi phí chỉ được chốt sau benchmark 3–5 job thật.

YouTube quota không đồng nghĩa phí API theo request; phải theo dõi quota trong Cloud Console. Google Trends CSV và PubMed E-utilities ở quy mô MVP không dự kiến có phí API, nhưng phải tuân thủ điều kiện truy cập và rate limit của nhà cung cấp.

### 14.4. Observability tối thiểu

Mỗi job lưu: `job_id`, `channel_id`, source status, stage timings, record counts, dedup counts, LLM model/version, token usage, estimated cost, errors, retries, degraded reasons.

---

## 15. Roadmap triển khai

| Phase | Nội dung | Điều kiện hoàn thành |
|---|---|---|
| 0. Audit & Data Contract | Kiểm tra WF2.5, Knowledge_DB, Review Hub; chốt schema đầu vào/đầu ra; rà soát quyền API/ToS; lấy mẫu dữ liệu lịch sử | Data contract được xác nhận; source adapters có trạng thái compliance; xác định metric thực sự có |
| 1. Core MVP | PostgreSQL migrations; channel configs Vua Nấm/Radar; Signal; Topic Memory; dedup; angle discovery/validation schema; scorer 5 weighted metrics + confidence gate; Brief v1.1; API/worker; manual approval | Có thể tạo brief từ dữ liệu hợp lệ; không claim chưa xác minh được duyệt; tích hợp một đường từ SICB qua WF2.5 tới Review Hub |
| 2. Social Insight & Fact Retrieval | Comment Miner 4 tầng; source lineage nâng cao; unique_author_count; PubMed/Europe PMC/DOI retrieval; claim evidence matching; human review queue | Brief có comment evidence và claim records truy xuất được; đo được false approval trên eval |
| 3. Channel Architecture | Pillar balancer, series planner, calendar | Chỉ bắt đầu khi đủ lịch sử video và có nhu cầu thực tế |
| 4. Controlled Learning | Metrics ingestor đầy đủ, experiment tracker, weight tuner đề xuất | Đủ mẫu; chỉ đề xuất, không tự áp dụng |

Ước lượng solo developer 3–4 giờ/ngày: Phase 0 khoảng 3–5 ngày làm việc; Phase 1 khoảng 7–10 ngày; Phase 2 khoảng 7–12 ngày; Phase 3–4 chưa cam kết lịch. Đây là ước lượng sơ bộ, phụ thuộc chất lượng workflow/dữ liệu hiện có và quyền API.

---

## 16. Quyết định còn mở trước khi khóa implementation

Các mục dưới đây không làm thay đổi kiến trúc tổng thể, nhưng phải có người chịu trách nhiệm trước khi bật production:

1. **YouTube API compliance:** xác nhận cụ thể use case dữ liệu đối thủ/đa content owner có phù hợp Developer Policies; nếu chưa rõ, không aggregate dữ liệu đó vào market score.
2. **Google Trends:** xác nhận có quyền API alpha hay dùng CSV/manual trong MVP.
3. **WF2.5 contract:** endpoint/workflow nhận brief, payload thực tế và quy tắc retry.
4. **Knowledge_DB adapter:** định dạng reference, cách lấy tài liệu và trạng thái claim hiện có.
5. **Review Hub schema:** xác nhận các metrics hiện có; field không có phải để null.
6. **Approver/SLA:** ai duyệt brief Vua Nấm và Radar; `expires_at` được cấu hình theo SLA.
7. **Model/provider:** chọn sau benchmark; khóa giá theo model thực tế và ngân sách job.
8. **Rubric calibration:** trọng số, ngưỡng Confidence, N_target, half-life và fit_min vẫn là giả định cho tới khi có eval/backtest.

---

## Phụ lục A — Thứ tự triển khai code

1. Audit hệ thống hiện tại và khóa data contracts (Phase 0).
2. Alembic migrations và Pydantic models.
3. Source registry, config loader và Signal normalizer.
4. Topic Memory + dedup + provenance.
5. Scorer thuần code + confidence gate + unit tests.
6. Job worker + FastAPI + idempotency.
7. Angle discovery/validation + claim schema.
8. Brief builder + approval state machine + webhook.
9. Adapter WF2.5/Review Hub; chạy shadow mode.
10. Comment Miner và automated Fact Verifier ở Phase 2.
11. Eval set, historical replay và backtest; chỉ sau đó mới hiệu chỉnh trọng số.

## Phụ lục B — Nguồn tài liệu chính thức đã tham chiếu

- YouTube Data API overview/quota: https://developers.google.com/youtube/data/getting-started
- YouTube quota calculator: https://developers.google.com/youtube/data/determine_quota_cost
- YouTube API Developer Policies: https://developers.google.com/youtube/terms/developer-policies
- YouTube API Terms of Service: https://developers.google.com/youtube/terms/api-services-terms-of-service
- Google Trends API alpha: https://developers.google.com/search/apis/trends
- NCBI E-utilities usage guidelines: https://eutilities.github.io/site/API_Key/usageandkey/

---

## Phụ lục C — Nhật ký thay đổi so với bản 1.0-draft

1. Khóa nguồn MVP, vai trò Vua Nấm/Radar và quan hệ bổ sung với WF2.5, Knowledge_DB, Review Hub.
2. Sửa scoring: vẫn hiển thị 6 chỉ số nhưng chỉ 5 chỉ số tạo Opportunity Score; Evidence Confidence trở thành hard gate độc lập.
3. Bổ sung rubric từng chỉ số và phân định code/LLM.
4. Định nghĩa source family, source lineage, unique authors và independent sources; không đánh đồng các số đếm.
5. Bổ sung source compliance gate, quota và fallback Google Trends CSV.
6. Chuyển Comment Miner và automated Fact Verifier retrieval sang Phase 2 theo phạm vi MVP đã thống nhất.
7. Bổ sung claim taxonomy, risk levels, evidence matching và human-review rules.
8. Bổ sung eval set, gold labels, time split, false-approval metric và acceptance tests.
9. Bổ sung cost controls, token budget, per-job cap và observability.
10. Giữ API key tối giản nhưng không để API public không xác thực; không xây auth subsystem riêng.
11. Sửa brief dedup identity để cho phép tái nghiên cứu khi evidence thay đổi.
12. Thêm các quyết định còn mở có người chịu trách nhiệm; không tuyên bố mọi giả định đã được hiệu chuẩn.

## Phụ lục D — Neon PostgreSQL DDL tham chiếu cho Core MVP

Đây là DDL tham chiếu để triển khai Alembic migration trên Neon. Không chạy trực tiếp trên database production. Migration thực tế phải chạy qua Alembic; không chạy trực tiếp trên database production mà chưa backup và review. DDL không thay thế việc kiểm tra schema WF2.5/Review Hub vì các hệ thống đó có database riêng.

```sql
CREATE TABLE IF NOT EXISTS channels (
  channel_id text PRIMARY KEY,
  config_version text NOT NULL,
  config jsonb NOT NULL,
  active boolean NOT NULL DEFAULT true,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sources (
  source_id text PRIMARY KEY,
  provider text NOT NULL,
  kind text NOT NULL,
  data_scope text NOT NULL,
  reliability numeric(4,3),
  reliability_rationale text,
  tos_review_status text NOT NULL DEFAULT 'pending',
  tos_reviewed_at timestamptz,
  retention_policy jsonb NOT NULL DEFAULT '{}'::jsonb,
  refresh_interval interval,
  quota_limit jsonb NOT NULL DEFAULT '{}'::jsonb,
  cost_model jsonb NOT NULL DEFAULT '{}'::jsonb,
  enabled boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK (reliability IS NULL OR reliability BETWEEN 0 AND 1),
  CHECK (tos_review_status IN ('pending','approved','restricted','blocked'))
);

CREATE TABLE IF NOT EXISTS source_lineage (
  source_family_id text PRIMARY KEY,
  canonical_source_url text,
  publisher_id text,
  parent_source_id text,
  relationship text NOT NULL,
  assessed_by text NOT NULL,
  assessed_at timestamptz NOT NULL DEFAULT now(),
  CHECK (relationship IN ('original','repost','syndication','unknown'))
);

CREATE TABLE IF NOT EXISTS signals (
  signal_id text PRIMARY KEY,
  channel_id text NOT NULL REFERENCES channels(channel_id),
  source_id text NOT NULL REFERENCES sources(source_id),
  source_family_id text,
  parent_source_id text,
  raw_topic text NOT NULL,
  pain_point text,
  emotional_trigger text,
  source_url text,
  source_scope text NOT NULL,
  author_hash text,
  author_hash_method text,
  published_at timestamptz,
  observed_at timestamptz NOT NULL,
  collected_at timestamptz NOT NULL DEFAULT now(),
  valid_until timestamptz,
  engagement_velocity numeric,
  content_hash text NOT NULL,
  dedup_key text NOT NULL,
  raw_payload jsonb NOT NULL DEFAULT '{}'::jsonb,
  raw_payload_ref text,
  raw_retention_expires_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(channel_id, dedup_key)
);

CREATE INDEX IF NOT EXISTS idx_signals_channel_observed
  ON signals(channel_id, observed_at DESC);
CREATE INDEX IF NOT EXISTS idx_signals_source_family
  ON signals(source_family_id);
CREATE INDEX IF NOT EXISTS idx_signals_content_hash
  ON signals(content_hash);

CREATE TABLE IF NOT EXISTS topics (
  topic_id text PRIMARY KEY,
  channel_id text NOT NULL REFERENCES channels(channel_id),
  topic_core text NOT NULL,
  pillar text,
  fingerprint text NOT NULL,
  state text NOT NULL DEFAULT 'candidate',
  first_seen_at timestamptz NOT NULL DEFAULT now(),
  last_seen_at timestamptz NOT NULL DEFAULT now(),
  last_published_at timestamptz,
  trend_direction text,
  decay_half_life_days integer,
  status_reason text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(channel_id, fingerprint)
);

CREATE TABLE IF NOT EXISTS topic_signals (
  topic_id text NOT NULL REFERENCES topics(topic_id) ON DELETE CASCADE,
  signal_id text NOT NULL REFERENCES signals(signal_id) ON DELETE CASCADE,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY(topic_id, signal_id)
);

CREATE TABLE IF NOT EXISTS comment_insights (
  insight_id text PRIMARY KEY,
  topic_id text NOT NULL REFERENCES topics(topic_id),
  raw_refs jsonb NOT NULL,
  classification jsonb NOT NULL,
  aggregation jsonb NOT NULL,
  interpretation jsonb,
  classification_status text NOT NULL DEFAULT 'needs_validation',
  model_version text,
  prompt_version text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS angles (
  angle_id text PRIMARY KEY,
  topic_id text NOT NULL REFERENCES topics(topic_id),
  title text NOT NULL,
  thesis text,
  status text NOT NULL,
  rejection_reason text,
  created_by_model text,
  prompt_version text,
  validated_at timestamptz,
  validation_notes jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (status IN ('verified_angle','partially_supported','hypothesis','rejected'))
);

CREATE TABLE IF NOT EXISTS claims (
  claim_id text PRIMARY KEY,
  angle_id text REFERENCES angles(angle_id),
  text text NOT NULL,
  claim_type text NOT NULL,
  risk_level text NOT NULL DEFAULT 'medium',
  fact_status text NOT NULL DEFAULT 'unverified',
  verification_status text NOT NULL DEFAULT 'unverified',
  policy_status text NOT NULL DEFAULT 'review_required',
  knowledge_ref text,
  review_required boolean NOT NULL DEFAULT true,
  reviewer text,
  reviewed_at timestamptz,
  valid_until timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (fact_status IN ('supported','limited','conflicting','unverified','rejected')),
  CHECK (policy_status IN ('passed','review_required','blocked')),
  CHECK (risk_level IN ('low','medium','high','critical'))
);

CREATE TABLE IF NOT EXISTS claim_evidence (
  claim_evidence_id text PRIMARY KEY,
  claim_id text NOT NULL REFERENCES claims(claim_id) ON DELETE CASCADE,
  source_id text REFERENCES sources(source_id),
  external_id text,
  source_url text,
  evidence_level text,
  population text,
  intervention_or_subject text,
  outcome text,
  limitations jsonb NOT NULL DEFAULT '[]'::jsonb,
  relevance_status text NOT NULL,
  retrieved_at timestamptz NOT NULL DEFAULT now(),
  CHECK (relevance_status IN ('direct','partial','indirect','irrelevant'))
);

CREATE TABLE IF NOT EXISTS weights_versions (
  weights_version text PRIMARY KEY,
  channel_id text REFERENCES channels(channel_id),
  weights jsonb NOT NULL,
  gates jsonb NOT NULL,
  rubric_version text NOT NULL,
  note text,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS scoring_runs (
  run_id text PRIMARY KEY,
  topic_id text NOT NULL REFERENCES topics(topic_id),
  angle_id text REFERENCES angles(angle_id),
  scoring_version text NOT NULL,
  weights_version text NOT NULL REFERENCES weights_versions(weights_version),
  eval_set_version text,
  input_snapshot jsonb NOT NULL,
  input_hash text NOT NULL,
  sub_scores jsonb NOT NULL,
  final_score numeric(5,2) NOT NULL,
  score_interval jsonb,
  unstable_score boolean NOT NULL DEFAULT false,
  gate_results jsonb NOT NULL,
  tier text NOT NULL,
  llm_model text,
  model_version text,
  prompt_version text,
  cost_input_tokens integer,
  cost_output_tokens integer,
  estimated_cost_usd numeric(12,6),
  scored_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS briefs (
  brief_id text PRIMARY KEY,
  brief_fingerprint text NOT NULL UNIQUE,
  channel_id text NOT NULL REFERENCES channels(channel_id),
  topic_id text NOT NULL REFERENCES topics(topic_id),
  run_id text NOT NULL REFERENCES scoring_runs(run_id),
  schema_version text NOT NULL,
  status text NOT NULL,
  series_id text,
  episode_number integer,
  payload jsonb NOT NULL,
  video_id text,
  expires_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS brief_status_history (
  id bigserial PRIMARY KEY,
  brief_id text NOT NULL REFERENCES briefs(brief_id),
  from_status text,
  to_status text NOT NULL,
  actor text NOT NULL,
  reason text,
  at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS jobs (
  job_id text PRIMARY KEY,
  idempotency_key text NOT NULL UNIQUE,
  request_hash text NOT NULL,
  type text NOT NULL,
  params jsonb NOT NULL,
  status text NOT NULL DEFAULT 'queued',
  stage text,
  progress numeric(5,2) NOT NULL DEFAULT 0,
  result jsonb,
  error jsonb,
  attempts integer NOT NULL DEFAULT 0,
  locked_by text,
  locked_at timestamptz,
  lock_expires_at timestamptz,
  callback_url text,
  cost_summary jsonb NOT NULL DEFAULT '{}'::jsonb,
  started_at timestamptz,
  finished_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (status IN ('queued','running','succeeded','failed','degraded'))
);

CREATE INDEX IF NOT EXISTS idx_jobs_status_created
  ON jobs(status, created_at);

CREATE TABLE IF NOT EXISTS webhook_deliveries (
  id bigserial PRIMARY KEY,
  event_id text NOT NULL,
  brief_id text REFERENCES briefs(brief_id),
  target text NOT NULL,
  payload_hash text NOT NULL,
  attempt integer NOT NULL,
  status text NOT NULL,
  http_status integer,
  response_excerpt text,
  next_retry_at timestamptz,
  delivered_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS feedback_metrics (
  id bigserial PRIMARY KEY,
  brief_id text REFERENCES briefs(brief_id),
  video_id text NOT NULL,
  layer text NOT NULL,
  window_hours integer NOT NULL,
  metrics jsonb NOT NULL,
  received_at timestamptz NOT NULL DEFAULT now(),
  CHECK (layer IN ('editorial','creative'))
);

CREATE TABLE IF NOT EXISTS eval_items (
  eval_item_id text PRIMARY KEY,
  eval_set_version text NOT NULL,
  item_type text NOT NULL,
  input_snapshot jsonb NOT NULL,
  gold_labels jsonb NOT NULL,
  adjudication_status text NOT NULL DEFAULT 'unreviewed',
  created_at timestamptz NOT NULL DEFAULT now()
);
```

Lưu ý: DDL trên là schema đích khởi tạo; trước khi chạy cần đối chiếu phiên bản PostgreSQL, Alembic conventions và các bảng/field đã tồn tại trên VPS. Không chạy `DROP` hoặc overwrite bảng hiện hữu.

## Phụ lục E — Pydantic contract tối thiểu

Đây là contract mức đặc tả; implementation phải dùng cùng tên trường và enum. Có thể bổ sung validators nhưng không được đổi ngữ nghĩa mà không tăng `schema_version`.

```python
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, HttpUrl, Field

class Signal(BaseModel):
    signal_id: str
    channel_id: str
    source_id: str
    source_family_id: str | None = None
    parent_source_id: str | None = None
    raw_topic: str
    source_url: HttpUrl | None = None
    source_scope: str
    published_at: datetime | None = None
    observed_at: datetime
    collected_at: datetime
    valid_until: datetime | None = None
    author_hash: str | None = None
    author_hash_method: str | None = None
    content_hash: str
    dedup_key: str

class CommentAggregation(BaseModel):
    unique_author_count: int | None = Field(default=None, ge=0)
    total_comment_count: int = Field(ge=0)
    source_video_count: int = Field(ge=0)
    independent_source_count: int = Field(ge=0)
    intent_distribution: dict[str, float]
    excluded_spam_count: int = Field(default=0, ge=0)

class TopicCandidate(BaseModel):
    topic_id: str
    channel_id: str
    topic_core: str
    pillar: str | None = None
    signal_ids: list[str]
    memory_match: Literal['new', 'similar_angle_new', 'duplicate']
    emerging_hypothesis: bool = False

class ClaimEvidence(BaseModel):
    claim_evidence_id: str
    source_id: str | None = None
    external_id: str | None = None
    source_url: HttpUrl | None = None
    evidence_level: str | None = None
    population: str | None = None
    intervention_or_subject: str | None = None
    outcome: str | None = None
    limitations: list[str] = []
    relevance_status: Literal['direct', 'partial', 'indirect', 'irrelevant']

class Claim(BaseModel):
    claim_id: str
    text: str
    claim_type: Literal[
        'scientific_health', 'product_composition', 'certificate_compliance',
        'statistic', 'legal_regulatory', 'platform_policy',
        'experience_testimonial', 'opinion'
    ]
    risk_level: Literal['low', 'medium', 'high', 'critical']
    fact_status: Literal['supported', 'limited', 'conflicting', 'unverified', 'rejected']
    policy_status: Literal['passed', 'review_required', 'blocked']
    evidence: list[ClaimEvidence] = []
    review_required: bool = True

class Angle(BaseModel):
    angle_id: str
    title: str
    thesis: str
    status: Literal['verified_angle', 'partially_supported', 'hypothesis', 'rejected']
    claims: list[Claim]
    validation_notes: list[str] = []

class SubScores(BaseModel):
    demand: float = Field(ge=0, le=100)
    momentum: float | None = Field(default=None, ge=0, le=100)
    emotional_intensity: float | None = Field(default=None, ge=0, le=100)
    content_gap: float | None = Field(default=None, ge=0, le=100)
    channel_fit: float = Field(ge=0, le=100)
    evidence_confidence: float = Field(ge=0, le=100)

class ScoreResult(BaseModel):
    scoring_version: str
    weights_version: str
    input_snapshot: dict
    input_hash: str
    sub_scores: SubScores
    opportunity_score: float = Field(ge=0, le=100)
    gate_results: dict[str, bool]
    tier: Literal['priority', 'standard', 'needs_evidence', 'rejected']
    score_interval: dict | None = None
    unstable_score: bool = False
    prompt_version: str | None = None
    model_version: str | None = None

class EditorialBrief(BaseModel):
    brief_id: str
    schema_version: Literal['1.1.0']
    channel_id: str
    status: Literal[
        'draft', 'needs_evidence', 'pending_approval', 'approved',
        'rejected', 'produced', 'published', 'measured', 'expired'
    ]
    topic: dict
    evidence: dict
    editorial_angle: dict
    scoring: dict
    experiment: dict
    guardrails: dict
    production_contract: dict
    lifecycle: dict
```

Pydantic models trên cần validators bổ sung cho các quan hệ liên trường, ví dụ: `approved` không hợp lệ nếu G3/G4/G6 fail; `opportunity_score` phải khớp phép tính từ 5 weighted metrics; `evidence_confidence` không được đưa vào weighted sum.


## 15. Kiến trúc lưu trữ và tích hợp đã khóa (2026-12-12)

Phần này có hiệu lực cao hơn mọi mô tả lưu trữ cũ ở các mục trước và trong phụ lục.

### 15.1. Phân vai lưu trữ

| Thành phần | Vai trò | Không dùng để |
|---|---|---|
| Neon PostgreSQL | Database nghiệp vụ chính: jobs, signals, topics, scores, claims, briefs, approvals, feedback, audit | Không chạy trên VPS |
| Google Sheets `SICB_RENDER_BRIDGE` | Hàng đợi trao đổi/duyệt và adapter contract với n8n/render workflows | Không thay thế database chính |
| Google Drive | Raw snapshots, export JSON/CSV, evidence files, artefacts | Không làm database |
| VPS | Chạy SICB API/worker nhẹ, n8n và dịch vụ hiện hữu | Không cài PostgreSQL/Redis cho SICB MVP |

Sheets là giao diện trao đổi chính giữa SICB và renderer; Neon vẫn là nguồn sự thật nghiệp vụ. Trạng thái phê duyệt cuối cùng phải được xác thực lại tại SICB trước khi phát hành job.

### 15.2. Google Sheets render bridge

Spreadsheet: `SICB_RENDER_BRIDGE`

Tabs:
- `SICB_OUTBOX`: một hàng/job/video; trạng thái approval, dispatch, render, drive link và metadata truy vết.
- `SICB_SCENES`: một hàng/scene; payload scene theo target renderer.
- `SICB_EVENTS`: append-only event log; sự kiện tiến độ, retry, lỗi, thành công.

Các header TSV chuẩn nằm tại `contracts/sheets/`. Không tự đổi tên cột nếu chưa tăng `schema_version`.

### 15.3. Giữ nguyên renderer hiện hữu

- Review Hub: 5 scene, duration theo template hiện tại `4,6,6,4,4`.
- RADAR: 8 scene theo role plan hiện tại `hook,context,data,mechanism,explain,impact,angle,takeaway`; video/image asset type theo config renderer.
- Giữ nguyên WF A, Flow Bridge, credit logic, retry, compose scripts, GWR, Drive upload và post queue.
- Tích hợp adapter vào/ra trong workflow hiện tại trước; chưa tách workflow.
- Adapter chỉ tạo/cập nhật các hàng production hợp lệ theo `Video_ID`; không ghi đè job đang `PROCESSING` hoặc `SUCCESS`.
- `Human_Approval=APPROVED`, confidence gate đạt, fact verification `VERIFIED`, policy `PASS`, scene contract hợp lệ và ID duy nhất là điều kiện dispatch.

### 15.4. Metadata lineage bắt buộc

Mọi job phải giữ được liên kết: `SICB_Job_ID`, `Editorial_Brief_ID`, `Research_Run_ID`, `Source_Snapshot_ID`, `Topic_ID`, `Pillar_ID`, `Angle_ID`, `Channel_ID`, `Payload_Version`, `Scoring_Version`.

Selector hiện hữu phải giữ các trường lineage trong output item xuyên suốt render để event callback không mất liên kết. `OnScreen_Text` của Review Hub cần được đọc từ cột sheet thay vì hardcode rỗng nếu SICB cung cấp trường này.

### 15.5. Quy tắc an toàn và nhất quán

- Google Sheets không có transaction đa tab. Ghi tuần tự, một writer cho mỗi job, dùng deterministic `Event_ID` và kiểm tra trùng trước append.
- Upsert theo `Video_ID`; không overwrite PROCESSING/SUCCESS. Nếu chưa có thao tác append-or-update phù hợp trong n8n, read-by-key rồi append/update.
- SICB lỗi không được làm nghẽn pipeline render đang chạy; adapter fail-closed đối với job mới nhưng không dừng job cũ.
- Không gửi job khi bất kỳ gate nào chưa đạt. Không đồng nhất `Evidence_Confidence`, `Fact_Verification_Status` và `Policy_Status`.
- Mọi ngưỡng đánh dấu [GIẢ ĐỊNH] vẫn cần eval/backtest; không tự động điều chỉnh scoring trong MVP.

### 15.6. Database migration

Alembic là con đường duy nhất chạy schema. `DATABASE_URL` lấy từ secret manager/environment, không commit vào repo. Neon pooled connection có thể dùng cho runtime; migration nên dùng direct connection nếu cấu hình Neon yêu cầu. Bật SSL theo yêu cầu của Neon. Không chạy migration production trong Phase 0.
