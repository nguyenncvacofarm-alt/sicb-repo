# Technical Specification v1.2 (nháp) — Channel & Topic Intelligence Repo (SICB)

**Phiên bản:** 1.2.0-draft (chờ chủ repo duyệt)  
**Ngày cập nhật:** 2026-12-31  
**v1.2:** mục 18 (tự động theo rủi ro) thắng mọi đoạn cũ nói phải có người duyệt.  
**Trạng thái:** Bản hợp nhất: spec FINAL (rà soát lần 2) cộng kiến trúc Neon/Sheets bridge, quy trình tạo scene và duyệt hai bước (mục 17). Đủ làm chuẩn để bắt đầu Phase 0. Các giá trị ghi **[GIẢ ĐỊNH]** phải được kiểm chứng bằng eval/backtest trước khi dùng làm quyết định tự động.

> Đây là nguồn chuẩn duy nhất cho schema, scoring, trạng thái và API contract. Module không được tự định nghĩa lại các quy tắc đã nêu ở đây. Bản này thay thế `1.0-draft`, `1.0-revised-draft` và bản `1.0` có mục 15 "Kiến trúc lưu trữ" (lưu ở `docs/archive/`). Thay đổi xem Phụ lục C, F, G, H (1.1.1), I (1.1.2). Với lưu trữ, Sheets bridge, tạo scene và duyệt thì mục 17 là nguồn chuẩn. Các điểm chưa thể khóa vì phụ thuộc dữ liệu thực tế được ghi rõ trong mục 16.

---

## 0. Phạm vi và quyết định đã khóa

### 0.1. Phạm vi MVP

| Hạng mục | Quyết định v1.0 |
|---|---|
| Channel | Ba channel profile: `vua_nam` (sản xuất chính, 4 cảnh), `reviewhub` (video bán hàng TikTok Shop, 5 cảnh), `radar` (nghiên cứu, 8 cảnh). Mỗi channel đúng một `Pipeline_Target` (ADR-006) |
| Nguồn tín hiệu | YouTube Data API trong phạm vi được phép; Google Trends qua API nếu được cấp quyền, nếu không dùng CSV/thủ công; dữ liệu nội bộ Review Hub (metric thực có: OQ-15) |
| Quan hệ hệ thống | SICB bổ sung lớp Intelligence; không thay WF2.5 AI Director, Knowledge_DB hoặc Review Hub 2.0 |
| Database | Neon PostgreSQL (nguồn sự thật nghiệp vụ); không cài Postgres/Redis cho SICB trên VPS; chưa pgvector, microservices |
| Signal | Chuẩn hóa đa nguồn, lưu provenance, thời gian và trạng thái ToS |
| Topic Memory | Chống trùng theo channel, lưu lịch sử topic và angle |
| Angle Generator | Discovery → Evidence Validation |
| Scoring | 6 chỉ số hiển thị; 5 chỉ số tạo Opportunity Score, Evidence Confidence là hard gate độc lập |
| Fact Verifier | Claim-level; Phase 2: review thủ công có audit (người duyệt gắn nguồn, SICB validate); Phase 6: tự động retrieval/đối chiếu |
| Policy Filter | Tách biệt Fact Verifier |
| Editorial Brief | JSON schema v1.1; duyệt tay |
| Approval | Hai bước (duyệt brief, duyệt render); người duyệt gửi yêu cầu qua Google Sheets, quyết định chỉ có hiệu lực khi SICB xác nhận và ghi vào Neon (mục 17.3) |
| Scene authoring | Workflow sáng tạo bên ngoài (chưa xác định, OQ-02) tạo scene từ brief đã duyệt; SICB mở cổng nhận scene trung lập và chỉ validate scene contract + claim refs (mục 17.2) |
| Render bridge | Google Sheets `SICB_RENDER_BRIDGE` (OUTBOX/SCENES/EVENTS + tab review); adapter vào/ra trong workflow render hiện hữu; Drive lưu snapshot/evidence |
| API | Job ID, Idempotency-Key, API key tối giản, webhook HMAC |
| Feedback | Chỉ nhận contract cơ bản ở MVP; phân tách Editorial và Creative |
| Weight Tuner | Chỉ thiết kế khả năng đề xuất; không tự áp dụng trong MVP |

### 0.2. Ba quyết định kiến trúc bất biến

1. **Confidence không nằm trong tổng điểm.** Confidence là chỉ số thứ sáu được hiển thị và là hard gate. Điểm Opportunity cao không thể bù cho bằng chứng yếu.
2. **Không tự học trong MVP.** Trọng số, rubric và prompt đều có version. Thay đổi chỉ qua backtest và phê duyệt thủ công.
3. **SICB không thay hệ thống hiện tại.** SICB nghiên cứu và phát hành Editorial Brief; workflow sáng tạo (OQ-02) tạo scene; Knowledge_DB là nguồn tri thức/claim nội bộ; Review Hub sản xuất và ghi nhận hiệu suất sáng tạo.

### 0.3. Ngoài phạm vi MVP

- Viết hook/kịch bản, tạo scene (do workflow sáng tạo làm, OQ-02), dựng video hoặc đăng video. SICB chỉ cấp brief và validate scene.
- Thay thế WF2.5, Knowledge_DB hoặc Review Hub.
- Scraping TikTok tự động hoặc thu thập bằng cách né giới hạn nền tảng.
- Tự động duyệt claim rủi ro `high`/`critical` (mục 18).
- pgvector, Redis, multi-tenant isolation, phân quyền doanh nghiệp.
- Pillar Balancer, Series Planner, Editorial Calendar nâng cao.
- Tự động tối ưu trọng số/prompt.

---

## 1. System Architecture và ranh giới hệ thống

```text
n8n (cron / webhook / adapter)
   │ POST /api/v1/jobs  (Idempotency-Key)
   ▼
SICB API (VPS, nhẹ) ───► Neon PostgreSQL = nguồn sự thật
   │                      jobs / signals / topics / scores / claims / briefs
   ▼                      render_jobs / scenes / approvals / events / audit
SICB Worker (hướng sự kiện)
   ingest → normalize → cluster → angles → score/gates → brief
   │ brief.pending_approval
   ▼
[Duyệt 1] Duyệt brief: người duyệt gửi yêu cầu (Sheets), SICB xác thực và ghi quyết định
   │ brief.approved  → tạo render_job
   ▼
Workflow sáng tạo (chưa xác định, OQ-02): TẠO SCENE từ brief + claim đã duyệt
   │ POST /api/v1/render-jobs/{id}/scenes
   ▼
SICB: validate scene contract + Claim_IDs → tính Fact/Policy status
   │ ghi SICB_OUTBOX / SICB_SCENES (Sheets, cột thuộc SICB)
   ▼
[Duyệt 2] Duyệt render: Human_Approval=APPROVED + Approval_Signature (chỉ SICB ghi)
   │
   ▼
n8n adapter ── POST /render-jobs/{id}/dispatch-check (SICB đánh giá lại mọi gate)
   │ allowed → upsert PRODUCTION_WIDE theo Video_ID
   ▼
Renderer hiện hữu: Review Hub (5 scene) / Vua Nấm (4 scene, OQ-18) / RADAR (8 scene)
   │ SICB_EVENTS + Drive link
   ▼
SICB reconcile (SICB_EVENTS → Neon)  +  /feedback (editorial / creative)

Knowledge_DB ── adapter chỉ đọc ──► SICB Fact/Claim references
Google Drive: snapshot, evidence, export, pg_dump hằng ngày
```

### 1.1. Phân định trách nhiệm

| Hệ thống | Sở hữu | Không sở hữu |
|---|---|---|
| SICB | Market signals, topic clusters, opportunity scoring, evidence references, Editorial Brief; validate scene và claim refs; render approval; dispatch-check; ghi cột thuộc SICB trên Sheets bridge | Viết kịch bản/hook/scene, dựng video, đăng video |
| Workflow sáng tạo (OQ-02; WF2.5 AI Director nếu được dùng lại) | Tạo hook/script/scene từ brief đã duyệt và gửi vào cổng nhận scene của SICB | Nghiên cứu thị trường chuyên sâu, kho claim khoa học, quyết định duyệt |
| Knowledge_DB | Tài liệu sản phẩm, hồ sơ, claim đã có, nguồn nội bộ | Topic discovery và scoring |
| Review Hub 2.0 | Hook, script, scene, retention/creative workflow, production metrics | Nhu cầu thị trường và quyết định topic |
| n8n | Lịch chạy, chuyển trạng thái, webhook, kết nối các hệ thống | Logic scoring hoặc nghiệp vụ nội bộ SICB |

SICB chỉ đọc Knowledge_DB qua adapter (hợp đồng đọc: OQ-03). Không sao chép toàn bộ Knowledge_DB thành một kho thứ hai. Khi có thể, lưu `knowledge_ref`/`claim_ref` thay vì nhân bản tài liệu.

### 1.2. Pipeline

`collect → normalize → deduplicate → cluster → angle_discovery → angle_validation → score → gates → brief`

- `architecture` không nằm trong pipeline MVP; pillar/series/calendar để phase sau.
- Sau `approved`: scene authoring (workflow sáng tạo, OQ-02) → scene validation (SICB) → duyệt render → dispatch (mục 17). Các bước này chạy ngoài pipeline nghiên cứu.
- Một nguồn lỗi không làm sập toàn bộ job. Stage ghi `degraded`, ghi nguồn thiếu và tiếp tục nếu các stage còn lại đủ dữ liệu.
- Nếu thiếu nguồn bắt buộc hoặc dữ liệu không đủ để chấm, tạo kết quả `needs_evidence` hoặc job `degraded`; không tự điền dữ liệu giả.

### 1.3. Worker

Một Python worker xử lý bảng `jobs` bằng transaction và `SELECT ... FOR UPDATE SKIP LOCKED`; không cần Redis. Worker **hướng sự kiện**: API kích worker khi có job mới, chỉ quét job kẹt/hết lease theo chu kỳ thưa (mặc định 30 phút) để Neon có thể scale-to-zero (mục 17.8). Job có lease/lock timeout để phục hồi khi worker chết. n8n không chờ request dài; API trả `202 + job_id`.

---

## 2. Repository Structure

```text
channel-intelligence-repo/
├── config/
│   ├── channels/
│   │   ├── vua_nam.yaml
│   │   ├── reviewhub.yaml
│   │   └── radar.yaml
│   ├── weights/<weights_version>.yaml
│   ├── sources/sources.example.yaml   # bản thật: sources.yaml cùng thư mục
│   └── policies.yaml
├── sicb/
│   ├── ingestion/
│   │   ├── youtube_data_api.py
│   │   ├── google_trends.py
│   │   ├── review_hub_adapter.py
│   │   ├── signal_normalizer.py
│   │   └── comment_miner.py          # Phase 6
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
│   │   ├── claim_review.py           # Phase 2: review thủ công, validate evidence, audit
│   │   ├── fact_verifier.py          # retrieval tự động Phase 6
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
| PubMed/Europe PMC | Claim y sinh/sức khỏe ở Phase 6 | Duyệt thủ công | Không dùng một bài báo đơn lẻ để xác nhận claim sản phẩm/điều trị |

### 3.2. YouTube API compliance gate (OQ-12)

YouTube API có quota mặc định theo tài liệu hiện hành: `search.list` có bucket 100 request/ngày; các endpoint còn lại có tổng quota mặc định 10.000 units/ngày. Quota có thể thay đổi và phải kiểm tra trong Google Cloud Console của project thực tế.

**Ràng buộc quan trọng:** Developer Policies giới hạn việc tổng hợp API Data giữa các content owner khác nhau, trừ các trường hợp được phép theo chính sách. Vì vậy:

1. Không xây scoring thị trường dựa trên việc gom API Data của nhiều kênh/đối thủ trước khi xác nhận use case phù hợp chính sách.
2. Dữ liệu hiệu suất nội bộ của kênh do người dùng quản lý được lưu theo channel và mục đích đã khai báo.
3. Với nghiên cứu đối thủ, nếu quyền tổng hợp API Data chưa rõ, dùng nguồn được cấp phép phù hợp hoặc dữ liệu người vận hành nhập thủ công; không né hạn chế bằng scraping.
4. Không tải/lưu bản sao audiovisual content từ YouTube bằng API.
5. Lưu `tos_review_status`, `tos_reviewed_at`, `data_scope` cho từng source adapter. Source chưa được duyệt không được bật trong production.

Quota mặc định là thông tin tham khảo, không phải cam kết quota của project. Lập quota budget trong `config/sources/sources.example.yaml` (mẫu; bản thật đặt cùng thư mục, bỏ hậu tố `.example`); theo dõi request, units, lỗi và ngày reset.

### 3.3. Google Trends (OQ-13)

Tài liệu Google hiện mô tả Trends API ở giai đoạn alpha và yêu cầu đăng ký quyền truy cập. Vì thế adapter phải hỗ trợ hai chế độ:

- `api`: chỉ bật khi project được cấp quyền.
- `csv_manual`: nhập dữ liệu đã xuất từ giao diện Google Trends, lưu query, geography, time range, collected_at và file reference.

Nếu không có dữ liệu Trends, ghi `source_status=unavailable`; không thay bằng dữ liệu suy đoán.

### 3.4. NCBI E-utilities

Ở Phase 6, PubMed retrieval dùng E-utilities. Mặc định không vượt 3 request/giây/IP; nếu cần cao hơn, dùng API key và tuân thủ giới hạn NCBI (mặc định 10 request/giây với key). Luôn gửi `tool` và `email`, cache PMID/DOI, truy vấn theo batch/History khi phù hợp.

### 3.5. Source Registry (ToS và quota từng nguồn: OQ-14)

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

Các bảng của bản gốc được giữ: `channels`, `sources`, `signals`, `topics`, `topic_signals`, `comment_insights`, `angles`, `claims`, `weights_versions`, `scoring_runs`, `briefs`, `jobs`, `webhook_deliveries`, `feedback_metrics`. Thêm: `source_lineage`, `claim_evidence`, `eval_items`, `approval_audit_log` (audit duyệt hợp nhất, append-only, thay bảng `brief_status_history` cũ), `claim_reviews` (bằng chứng review claim, append-only) và `llm_usage` (token/chi phí theo lần gọi, phục vụ `max_cost_usd`). DDL đầy đủ ở Phụ lục D.

### 4.2. Bổ sung/sửa trường bắt buộc

**`channels`**
- `channel_id` PK; `config_version`; `config jsonb`; `active`.
- Channel profile phải định nghĩa `role` (`production | research`), audience, pillars, brand stance, prohibited topics/claims, language, geography, refresh cadence.

**`sources`**
- Bổ sung `provider`, `data_scope`, `tos_review_status`, `tos_reviewed_at`, `reliability_rationale`, `retention_policy`, `refresh_interval`, `enabled`.
- `reliability_score` là đánh giá vận hành có lý do và ngày rà soát, không phải sự thật khách quan bất biến.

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
- `fact_status` không được gộp với `policy_status`. `verification_status` là trạng thái quy trình review (`not_started | auto_extracted | in_human_review | reviewed | expired`), khác với kết luận `fact_status`.

**`scoring_runs`**
- Giữ append-only. Bổ sung `score_interval`, `unstable_score`, `model_version`, `prompt_version`, `input_hash`, `cost_input_tokens`, `cost_output_tokens`, `estimated_cost_usd`.
- `sub_scores` có đủ 6 chỉ số; `opportunity_score` (tên cũ `final_score`) chỉ tính từ 5 chỉ số Opportunity, không bao gồm Confidence. Bổ sung `missing_metrics` (danh sách chỉ số null bị bỏ khi tính).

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
- Mọi transition của Brief ghi vào `approval_audit_log` (`step=brief_approval`, `reason` bắt buộc; ADR-007).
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

## 6. Comment Miner — Phase 6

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
- Aggregate bằng code theo `aggregation_basis`, không theo tổng comment thô. Dùng `author` khi ≥ 80% mục sau dedup có `author_hash` **[GIẢ ĐỊNH]**; nếu không, dùng `source_family`; nếu cả hai đều thiếu, dùng `content_hash` (mục khác nội dung sau dedup). Lưu `aggregation_basis` vào `input_snapshot` và brief. Khi basis là `content_hash`, Demand và Emotional Intensity bị cắt trần ở 60 **[GIẢ ĐỊNH]** và brief phải ghi limitation rằng chưa đếm được người độc lập.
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

`pillar_adjustment = 1.0` trong MVP. Không áp dụng pillar balancing ở Phase 1–5.

**Chỉ số `null`:** `demand` và `channel_fit` là bắt buộc; `momentum`, `emotional_intensity`, `content_gap` có thể `null` (thiếu dữ liệu). Khi có chỉ số `null`, bỏ chỉ số đó và chuẩn hóa lại các trọng số còn lại về tổng 1; ghi `missing_metrics` vào `scoring_runs` và brief; không gán giá trị mặc định như 50. Nếu từ 2 chỉ số trở lên `null`, tier tối đa là `standard` **[GIẢ ĐỊNH]**. Hàm tham chiếu: `compute_opportunity_score` (Phụ lục E).

### 7.4. Tier

- `rejected`: hard fail policy, channel fit hoặc claim gate không thể khắc phục.
- `needs_evidence`: Opportunity Score ≥ `standard_min` nhưng thiếu confidence/independence/claim evidence. Confidence 50–69: tạo brief trạng thái `needs_evidence`. Confidence dưới 50: **không tạo brief**; chỉ lưu `scoring_run` và giữ topic ở state `candidate` với `status_reason='low_evidence'` để thu thập thêm.
- Brief `emerging_hypothesis` (G2 chưa đạt): tier tối đa `standard`, không bao giờ `priority`, và bắt buộc có `experiment.hypothesis`.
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

Giá trị khởi tạo **[GIẢ ĐỊNH]**: `N_target=5` source families; `half_life_days=30`. `N_target` cố ý cao hơn ngưỡng G2 (tối thiểu 3): ba nguồn độc lập đủ qua G2 nhưng mới đạt `independence=60`, nên cần thêm nguồn để confidence đạt 70. Nếu đặt `N_target=3`, chỉ số này bão hòa ngay tại ngưỡng gate và mất khả năng phân biệt. Có thể cấu hình khác theo loại topic, nhưng mọi thay đổi phải version hóa.

Confidence index này chính là `market_signal_confidence` (mục 8.3) và được lưu thành `sub_scores.evidence_confidence`; trong brief hai giá trị phải bằng nhau.

`source_quality` chỉ tính từ source đã `tos_review_status=approved`; source chưa được duyệt không đóng góp điểm. `agreement` phải xét cả bằng chứng trái chiều; không loại bỏ tín hiệu mâu thuẫn để tăng confidence.

### 8.2. Gate

| Gate | Điều kiện khởi tạo | Hành động |
|---|---|---|
| G1 Confidence | `confidence >= 70` | ≥ 70: đủ điều kiện tier priority/standard. 50–69: tier `needs_evidence`, tạo brief `needs_evidence`. Dưới 50: tier `needs_evidence`, **không tạo brief**, chỉ lưu `scoring_run` và candidate (`status_reason='low_evidence'`) |
| G2 Independence | `independent_source_count >= 3` | Nếu chưa đủ, chỉ có thể đi tiếp dạng `emerging_hypothesis` với experiment rõ ràng và không được gắn `strong_evidence`; tier tối đa `standard` |
| G3 Claim | Claim bắt buộc xác minh phải ở trạng thái được phép theo risk policy | Hard gate trước `approved` |
| G4 Policy | `policy_status != blocked` | Hard gate |
| G5 Fit | `channel_fit >= fit_min` | Hard gate |
| G6 Provenance | Có source refs, collected_at và source scope hợp lệ | Hard gate để tạo Brief có bằng chứng |

`gate_results` luôn có đủ khóa `G1`…`G6` với giá trị `true`, `false` hoặc `null` (`null` = chưa đánh giá, coi như chưa đạt khi xét chuyển sang `approved`).

Ngưỡng 70 và số nguồn tối thiểu 3 là **[GIẢ ĐỊNH]**, cần kiểm tra false-positive trên eval set. Ngách nhỏ được phép tạo `emerging_hypothesis`, nhưng phải trình bày rõ độ bất định và mục tiêu thử nghiệm; không được mô tả như kết luận đã được thị trường xác nhận.

### 8.3. Ba confidence không được gộp

- `market_signal_confidence`: độ mạnh bằng chứng cho thấy người xem quan tâm.
- `claim_evidence_confidence`: độ phù hợp/chất lượng bằng chứng cho một claim cụ thể.
- `classification_confidence`: độ chắc chắn của tác vụ phân loại LLM.

Không dùng market demand để chứng minh claim khoa học. Không dùng classification confidence thay source evidence. Ở MVP, `claim_evidence_confidence` không có điểm số; nó được biểu diễn bằng `fact_status` cùng `relevance_status` của từng bản ghi `claim_evidence`.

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
- `financial_investment` (dự báo, khuyến nghị, hàm ý lợi nhuận hoặc rủi ro đầu tư)
- `market_data` (giá, chỉ số, số liệu thị trường, số liệu công bố)

Mỗi claim có `risk_level`: `low | medium | high | critical`. Mức mặc định theo loại **[GIẢ ĐỊNH]**: `scientific_health`, `certificate_compliance`, `legal_regulatory`, `financial_investment` → `high`; `product_composition`, `statistic`, `market_data`, `platform_policy` → `medium`; `experience_testimonial`, `opinion` → `low`. Người duyệt được nâng mức; hạ xuống dưới mặc định phải ghi lý do. Ngoại lệ tự động duy nhất: `scientific_health` mô tả đúng phạm vi một nghiên cứu (`claim_intent=research_finding`) là `medium` (mục 18.1).

Mỗi channel khai báo `claim_type_policies` trong YAML. Ví dụ `radar`: không đưa khuyến nghị mua/bán cụ thể, bắt buộc disclaimer, `financial_investment` có hàm ý khuyến nghị mặc định `critical`. Nguồn cho `market_data`: dữ liệu công bố chính thức hoặc nhà cung cấp có giấy phép, ghi thời điểm dữ liệu; không dùng bài đăng mạng xã hội làm nguồn số liệu.

### 9.4. Fact Verifier workflow

**Phase 2 — review thủ công có audit (bắt buộc trong Core MVP):** claim extraction, Knowledge_DB references và hàng đợi review. Không triển khai PubMed retrieval tự động trong Core MVP, nhưng phải có đường để claim đi từ `unverified` đến trạng thái được phép.

- Claim extraction tạo bản ghi `claims` với `fact_status=unverified`, `verification_status=auto_extracted` và đưa vào hàng đợi review (Workflow F, mục 12).
- Người duyệt tìm nguồn ngoài SICB (PubMed, Knowledge_DB, văn bản chính thức, hồ sơ kiểm nghiệm...) rồi gọi `POST /api/v1/claims/{claim_id}/review` với `actor`, `fact_status`, `policy_status`, `reason` và `evidence[]` (mỗi mục là một bản ghi `claim_evidence`).
- SICB validate: `supported` cần ≥ 1 evidence `direct`; `limited` cần ≥ 1 evidence `direct` hoặc `partial`; `conflicting` và `rejected` cần `reason`; claim `high`/`critical` cần `actor` có tên (không phải `system`) và `reviewed_at`; claim `critical` chỉ được `supported` khi có ≥ 2 evidence độc lập, nếu không giữ ở `limited`/`unverified` hoặc bị policy chặn.
- Mọi thay đổi ghi vào `approval_audit_log` (`step=claim_review`, `reason` bắt buộc) và `claim_reviews` (bằng chứng; append-only). Claim quá `valid_until` hoặc có nguồn thay đổi chuyển `verification_status=expired`, quay về `unverified`, và SICB gắn cờ các brief chưa `produced` liên quan để duyệt lại.
- LLM không được tự đặt `fact_status`; ở chế độ tự động, `fact_status` do luật trong code đặt từ kết quả các kiểm tra (mục 18.2). Claim thiếu căn cứ không được xuất hiện như khẳng định thực tế.

**Phase 6:** triển khai retrieval và evidence matching:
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
  aggregation_basis: author | source_family | content_hash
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
  pipeline_target: review_hub | vua_nam | radar   # = channel_targets[channel_id]
  target_duration_sec: integer | null   # suy từ target, không phải số tự do
  format: string
  pacing: string | null
  engine: string                         # theo target; review_hub: Review_Hub_2.0; vua_nam, radar: chưa xác nhận (OQ-18, OQ-10)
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
draft | needs_evidence | pending_approval | approved → expired (theo expires_at)
Terminal: rejected | measured | expired. Từ `produced` trở đi brief không hết hạn.
```

`approved` là duyệt biên tập: kích tạo `render_job` và scene authoring tại workflow sáng tạo (OQ-02), **chưa** cho phép render. Render cần duyệt bước hai và `dispatch-check` (mục 17.3–17.4). Approval là thao tác người dùng, trừ khi channel bật tự động (mục 18). SICB kiểm tra lại mọi gate khi transition sang `approved`; giá trị trong Sheets chỉ là yêu cầu, không được tin.

### 10.2. Idempotent Brief identity

Không nên chỉ dùng `(channel_id, topic_id, angle_id)` làm unique vĩnh viễn vì topic có thể được tái nghiên cứu sau khi evidence thay đổi. Dùng `brief_fingerprint = hash(channel_id + topic_id + angle_id + research_window + scoring_version)` hoặc quy tắc tương đương; cho phép tạo brief mới khi evidence materially changed hoặc qua `republish_after_months`.

---

## 11. API và Webhook Contract

### 11.1. Authentication (cách expose API: OQ-05)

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
| `GET /api/v1/claims?channel_id=&status=` | Hàng đợi claim cần review |
| `POST /api/v1/claims/{claim_id}/review` | Gửi kết quả review thủ công (`actor`, `fact_status`, `policy_status`, `reason`, `evidence[]`); SICB validate rồi ghi `claim_reviews` |
| `GET /api/v1/render-jobs/{id}` | Trạng thái render job, gate, lineage |
| `POST /api/v1/render-jobs/{id}/scenes` | Producer scene (workflow sáng tạo, OQ-02; cổng trung lập) gửi scene (`SceneBatch`, schema `sicb-scene-batch-v1.1`); SICB validate, trả lý do cụ thể nếu sai; idempotent theo hash nội dung |
| `POST /api/v1/render-jobs/{id}/approve` · `/reject` | Duyệt/từ chối render; cần `actor`, `reason`; SICB ghi `approval_audit_log` (`step=render_approval`), tính `Approval_Signature` |
| `POST /api/v1/render-jobs/{id}/dispatch-check` | Adapter gọi trước khi upsert `PRODUCTION_WIDE`; trả `allowed` + lý do; ghi `dispatch_checks` |
| `POST /api/v1/render-events` | Tùy chọn: n8n gửi callback render ký HMAC (ngoài đối soát qua `SICB_EVENTS`) |
| `POST /api/v1/bridge/reconcile` | Kích đối soát `SICB_EVENTS` → Neon (n8n cron, chỉ khi có render job hoạt động) |
| `POST /api/v1/scoring/recompute` | Backtest/recompute từ snapshot cũ; không thay lịch sử |

### 11.3. Idempotency và retry

- Cùng `Idempotency-Key` + cùng request hash: trả job cũ.
- Cùng key + request khác: `409`.
- Retry chỉ áp dụng lỗi transient; lỗi schema/policy không retry vô hạn.
- Job lưu attempts, stage, last_error, lock expiry và timestamps.

### 11.4. Webhook

- HMAC SHA-256 trên raw request body: `X-SICB-Signature: sha256=...`.
- `X-SICB-Timestamp`; reject timestamp quá 5 phút; chống replay bằng event ID đã nhận.
- Events: `job.completed`, `job.failed`, `claim.review_required`, `brief.pending_approval`, `brief.approved`, `brief.rejected`, `render_job.scenes_ready`, `render_job.awaiting_approval`, `render_job.approved`, `render_job.dispatched`, `render_job.completed`, `render_job.failed`.
- Retry có backoff; lưu status, HTTP status, payload hash, attempt, next retry.
- Webhook không chứa dữ liệu cá nhân hoặc raw comments không cần thiết.

### 11.5. Feedback contract

`layer=editorial`: topic, pillar, angle, save/share, audience response, click/order nếu có.

`layer=creative`: hook, script structure, duration, pacing, visual, voice, editing. Creative feedback thuộc Review Hub; SICB chỉ tham chiếu, không dùng để tự chỉnh điểm topic trong MVP.

---

## 12. n8n Integration

- **Workflow A – Research:** Cron → `POST /jobs` với channel_id và idempotency key theo channel/ngày.
- **Workflow B – Hàng đợi duyệt brief:** job completed → đọc brief `pending_approval` → ghi hàng xem xét (bằng chứng, điểm, gate, claim, giới hạn) vào tab `SICB_REVIEW_BRIEFS`; cột kết quả do SICB sở hữu.
- **Workflow C – Yêu cầu duyệt:** người duyệt điền `Reviewer_Action` (+ ghi chú) trên Sheets → n8n đọc yêu cầu và gọi SICB (`/briefs/{id}/transition`, `/claims/{id}/review`, `/render-jobs/{id}/approve`); SICB xác thực lại toàn bộ gate và ghi `SICB_Result`. Yêu cầu bị từ chối vẫn được ghi lại.
- **Workflow D – Tạo scene:** `brief.approved` → xác minh HMAC → workflow sáng tạo (OQ-02) đọc brief + claim qua API, tạo scene → `POST /render-jobs/{id}/scenes`; sai contract thì producer nhận lý do và sửa. Sau PASS, SICB ghi `SICB_OUTBOX`/`SICB_SCENES`.
- **Workflow E – Feedback:** sau 48 giờ và 7 ngày, lấy metric qua connector hiện có rồi gửi `/feedback`.
- **Workflow F – Review claim:** event `claim.review_required` (hoặc cron) → ghi claim vào tab `SICB_REVIEW_CLAIMS` → người duyệt điền bằng chứng và trạng thái đề xuất → n8n gọi `POST /claims/{id}/review`; SICB từ chối nếu thiếu evidence theo mục 9.4. Brief chỉ sang `approved` khi các claim bắt buộc đạt G3.
- **Workflow G – Dispatch adapter:** chạy trong workflow render hiện hữu, chèn sau cấu hình nhánh và trước `Đọc PRODUCTION_WIDE`: đọc hàng `SICB_OUTBOX` ứng viên → gọi `dispatch-check` → nếu `allowed`, validate scene theo target, map vào `PRODUCTION_WIDE`, upsert theo `Video_ID` (không ghi đè `PROCESSING`/`SUCCESS`) → ghi `Dispatch_Status` và `SICB_EVENTS`. Adapter ra: sau các node progress/completion/error ghi `SICB_EVENTS` và các cột renderer, giữ lineage. Fail-closed với job mới, không ảnh hưởng job đang chạy.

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
8. Claim `high`/`critical` không thể sang `supported`/`limited` nếu thiếu reviewer có tên và bản ghi `claim_reviews`; kiểm ở cả API lẫn ràng buộc DB.
9. `supported` không được ghi nếu không có evidence `direct`.
10. Confidence dưới 50 không tạo brief; brief `emerging_hypothesis` không bao giờ có tier `priority`.
11. `evidence.market_signal_confidence` luôn bằng `scoring.sub_scores.evidence_confidence`; `opportunity_score` luôn khớp phép tính từ 5 chỉ số với `weights_version` đã lưu.
12. Không có render dispatch nếu `dispatch-check` trả `allowed=false`; sửa tay `Human_Approval`/gate trên Sheets không tạo được dispatch.
13. Scene sai số lượng, thời lượng (`review_hub`, `vua_nam`), thứ tự role (`vua_nam`, `radar`), channel không khớp target, thiếu prompt theo `Asset_Type`, hoặc dùng `Claim_IDs` ngoài brief bị từ chối với lý do cụ thể; scene có `Stat_Value` mà không có `Claim_IDs` bị từ chối.
14. Brief chỉ có claim `limited` có thể `approved` (duyệt biên tập) nhưng render job không đạt `VERIFIED`; brief không có claim cần xác minh cho `NOT_REQUIRED` và dispatch được.
15. Mỗi cột trên Sheets chỉ do đúng một tác nhân ghi; hàng `PROCESSING`/`SUCCESS` không bị ghi đè; `Event_ID` trùng bị bỏ qua; mất callback được `reconcile` sửa về đúng trạng thái trong Neon.
16. `production_contract.target_duration_sec` bằng 24 với `review_hub`, 28 với `vua_nam` (đã đối chiếu policy-guard 2026-12-16), và khớp tổng thời lượng scene.
17. Mỗi channel ánh xạ đúng một target; brief/job có `Pipeline_Target` khác `channel_targets[Channel_ID]` bị từ chối với `CHANNEL_TARGET_MISMATCH`; `policy_guard_sync` ở trạng thái `DRIFT` chặn bật dispatch production (hiện `IN_SYNC` với flowbridge-skills@016b341).
18. Mọi quyết định duyệt (kể cả yêu cầu bị từ chối) có đúng một dòng `approval_audit_log` với `reason` không rỗng; hệ thống (`actor_source=system`) chỉ duyệt được khi có `auto_policy_version`; cùng một `request_ref` không ghi hai lần.
19. Reconcile: gõ tay `APPROVED` hoặc sửa `Payload_Hash`/`SICB_SCENES` trên Sheets bị ghi lại theo Neon và tạo finding `high`; sự kiện đến muộn không hạ trạng thái cuối; chạy lại không tạo finding trùng (17.6.1).
20. `auto_approve=false` (mặc định) thì hệ thống không duyệt gì.
21. Claim `dosage`, `safety`, `treatment`, `health_effect` hoặc thiếu `claim_intent` là `high`, không bao giờ được tự duyệt.
22. Đoạn trích không khớp bản lưu nguồn, trạng thái rút bài là "chưa biết", model thứ hai bất đồng, hoặc bất kỳ kiểm tra nào lỗi: không tự duyệt.
23. Câu mạnh hơn bằng chứng được hạ giọng tối đa 2 lần, mỗi lần kiểm lại từ đầu; vẫn không đạt thì thành nháp.
24. Scene có khẳng định không gắn claim đã đạt thì không được tự duyệt render.

---

## 14. Chi phí, giới hạn và vận hành

### 14.1. Token budget khởi tạo (chọn model/provider: OQ-16)

Mục tiêu benchmark cho một research run **[GIẢ ĐỊNH]**: 30 topic candidates, tối đa 300 comments được phân loại (Phase 6), tối đa 10 briefs.

| Công đoạn | Input tokens | Output tokens |
|---|---:|---:|
| Comment classification | 60k–100k | 10k–20k |
| Topic/angle analysis | 20k–35k | 5k–10k |
| Brief generation | 10k–20k | 5k–10k |
| Tổng | 90k–155k | 20k–40k |

Đây là capacity budget để benchmark, không phải token usage đã đo. Phase 1–5 không cần Comment Miner nên chi phí thực tế phải thấp hơn. Đo token thực tế theo model/provider rồi cập nhật.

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

Nguồn chuẩn về thứ tự và phạm vi là `docs/IMPLEMENTATION_ROADMAP.md`; bảng dưới đây khớp với tài liệu đó (cùng số Phase).

| Phase | Nội dung | Điều kiện hoàn thành |
|---|---|---|
| 0. Audit & kế hoạch (không code) | Audit workflow sáng tạo hiện có (WF2.5 nếu tìm lại được file; OQ-02), Knowledge_DB, Review Hub, RADAR, và file nguồn của policy-guard cho `vua_nam` (OQ-19); chốt data contract và mẫu scene thực tế; ToS/quota; `IMPLEMENTATION_PLAN.md` | Plan được duyệt; câu hỏi mở nặng đã có chủ |
| 1. Nền tảng | Scaffold Python, cấu hình, log, health; kết nối Neon, Alembic baseline, SQLAlchemy/Pydantic; roles; CI | Migration chạy trên branch staging; test xanh |
| 2. Core intelligence | Source registry, Signal, provenance, Topic Memory + dedup, scorer thuần code + gate, angle discovery, **claim registry + claim review thủ công có audit** | Tạo được candidate/scoring có version; claim đi được từ `unverified` đến trạng thái hợp lệ |
| 3. Brief, duyệt và eval v0 | Brief v1.1, state machine, API/idempotency/webhook HMAC, hàng đợi duyệt trên Sheets, **eval set v0 + replay lịch sử** | Brief hợp lệ; không brief nào `approved` khi thiếu claim xác minh; có số đo false approval ban đầu |
| 4. Scene authoring + render adapter | Scene API và validator; Sheets bridge; adapter vào/ra cho Review Hub, Vua Nấm (OQ-18) và RADAR; reconcile; dry-run → staging → bật production sau feature flag | Một job approved đi hết vòng staging cho từng target; lineage và callback đúng |
| 5. Feedback và hardening | Feedback editorial/creative, backtest, quan sát, backup/restore, runbook | Backup khôi phục thử thành công; backtest chạy lặp được |
| 6. Mở rộng | Comment Miner 4 tầng, fact retrieval tự động (PubMed/Europe PMC), pillar/series/calendar, weight tuner chế độ đề xuất | Chỉ khi đủ dữ liệu; không tự áp dụng |

Ước lượng solo developer 3–4 giờ/ngày (sơ bộ, chưa đo): Phase 0 3–5 ngày làm việc; Phase 1 3–5 ngày; Phase 2 10–15 ngày; Phase 3 8–12 ngày; Phase 4 10–15 ngày (phụ thuộc mức khó của workflow render hiện hữu); Phase 5 5–8 ngày. Tổng khoảng 10–14 tuần lịch cho đến khi bật dispatch production. Ước lượng thay đổi theo kết quả audit Phase 0 và quyền truy cập API/Sheets.

**Cổng bật production dispatch:** eval v0 đã chạy, backup khôi phục thử thành công, staging bridge đã kiểm chứng cho từng target, `policy_guard_sync` không ở trạng thái `DRIFT`, rollback (tắt dispatch, quy trình thủ công vẫn dùng được) đã ghi tài liệu. Có người duyệt tay ở cả hai bước nên việc bật dispatch trước khi hoàn tất backtest đầy đủ là chấp nhận được, nhưng ngưỡng vẫn là **[GIẢ ĐỊNH]**.

---

## 16. Quyết định còn mở trước khi khóa implementation

Danh sách đầy đủ, mã `OQ-xx`, mức chặn và trạng thái nằm ở `docs/OPEN_DECISIONS.md` (nguồn duy nhất). Không lặp lại nội dung ở đây để tránh lệch số thứ tự.

**Đã chốt:** duyệt hai bước qua SICB API với Sheets là bề mặt yêu cầu (17.3, ADR-002); fact/policy ánh xạ và dispatch gate (17.4); Neon làm database chính, worker hướng sự kiện (17.8); callback ở triển khai đầu = Sheets events + SICB reconcile (17.6, 17.6.1); SICB không sinh scene và mở cổng nhận scene trung lập (17.2, ADR-001); mỗi channel một target, ba target (17.7, ADR-006).

**Chưa chốt, ảnh hưởng thiết kế:** workflow tạo scene (OQ-02); renderer/adapter của target `vua_nam` (OQ-18); đồng bộ với policy-guard (OQ-19); danh tính kênh `reviewhub` (OQ-20); ngưỡng Evidence Confidence và trọng số, đều **[GIẢ ĐỊNH]** (OQ-11).

Các mục còn lại không làm đổi kiến trúc tổng thể, nhưng phải có người chịu trách nhiệm trước khi bật production (xem bảng ở `OPEN_DECISIONS.md`).

---

## 17. Lưu trữ, Sheets bridge, tạo scene và duyệt (khóa 2026-12-13, sửa 2026-12-15)

Mục này là nguồn chuẩn cho mọi nội dung về lưu trữ, cầu nối Google Sheets, ai tạo scene và luồng duyệt. Nếu mục khác mâu thuẫn, mục này thắng. Quy tắc máy đọc được nằm ở `contracts/contract-rules.yaml`; tích hợp n8n chi tiết ở `docs/INTEGRATION_SPEC.md`; ghi nhận lý do ở `docs/ARCHITECTURE_DECISIONS.md`.

### 17.1. Phân vai lưu trữ

| Thành phần | Vai trò | Không dùng để |
|---|---|---|
| Neon PostgreSQL | Nguồn sự thật nghiệp vụ: jobs, signals, topics, scores, claims, briefs, render_jobs, scenes, approvals, events, feedback, audit | Không chạy trên VPS |
| Google Sheets `SICB_RENDER_BRIDGE` | Mặt phẳng trao đổi với n8n/renderer và nơi người duyệt gửi **yêu cầu** duyệt | Không phải database; không phải nơi quyết định duyệt |
| Google Drive | Snapshot thô, export JSON/CSV, file bằng chứng, bản `pg_dump` hằng ngày | Không làm database |
| VPS | SICB API/worker nhẹ, n8n và dịch vụ hiện hữu | Không cài PostgreSQL/Redis cho SICB |

Sheets có thể bị người dùng sửa tay, nên **không giá trị nào đọc từ Sheets được tin cho quyết định dispatch**: SICB đánh giá lại từ Neon (mục 17.4).

### 17.2. Quyết định 1 — Ai tạo nội dung scene

**SICB không sinh scene.** Một workflow sáng tạo bên ngoài sinh scene từ brief đã duyệt rồi gửi vào SICB để validate. **Workflow nào** thì chưa chốt (OQ-02): WF2.5 AI Director từng được xây nhưng chỉ sinh góc sáng tạo và Director Brief, không sinh scene, và file không tìm thấy. SICB vì vậy mở **cổng nhận scene trung lập**: producer nào có credential cũng gửi được, định danh ở `authored_by`. Lý do giữ ranh giới: SICB là lớp biên tập/nghiên cứu (nguyên tắc 0.2.3); nếu SICB viết scene thì phá ranh giới và gánh luôn trách nhiệm sáng tạo.

Luồng:

1. Brief `approved` (duyệt biên tập) → SICB tạo `render_job` ở trạng thái `awaiting_scenes` và phát webhook `brief.approved` kèm `render_job_id`.
2. n8n gọi workflow sáng tạo; workflow đọc brief và claim đã duyệt qua API, tạo đúng số scene của target (5 cho `review_hub`, 4 cho `vua_nam`, 8 cho `radar`).
3. Producer gọi `POST /api/v1/render-jobs/{id}/scenes` (`SceneBatch`, schema `sicb-scene-batch-v1.1`). SICB validate scene contract (mục 17.7) và đảm bảo scene chỉ dựa vào claim thuộc brief đã duyệt (`Claim_IDs`).
4. Scene hợp lệ → `Scene_Validation_Status=PASS`; SICB tính `Fact_Verification_Status`, `Policy_Status` từ các claim được tham chiếu, rồi ghi hàng `SICB_OUTBOX` + `SICB_SCENES` vào Sheets (SICB là writer của các cột thuộc SICB).
5. Scene sai → `FAILED`, trả lý do cụ thể cho producer; không ghi hàng dispatch được.

Quy tắc chống "thêm claim lén": scene có `Stat_Value` bắt buộc có `Claim_IDs`; `Claim_IDs` phải thuộc brief. Phát biểu mới không có claim tương ứng không được SICB tự công nhận; người duyệt render là chốt chặn cuối (17.3); ở chế độ tự động là bước đối chiếu lời thoại (18.3).

### 17.3. Quyết định 2 — Duyệt hai bước, chỉ có hiệu lực khi đi qua SICB

| Bước | Duyệt gì | Điều kiện | Kết quả |
|---|---|---|---|
| 1. Duyệt brief | Chủ đề, góc, bằng chứng, claim | G1–G6 đạt, claim bắt buộc xác minh đạt G3 | `brief.status=approved`, tạo `render_job` |
| 2. Duyệt render | Gói scene thực tế sẽ được dựng và đăng | `Scene_Validation_Status=PASS`, fact `VERIFIED`/`NOT_REQUIRED`, policy `PASS` | `Human_Approval=APPROVED` + chữ ký |

Lý do có bước 2: voiceover và on-screen text mới là nội dung sẽ xuất bản, và chỉ tồn tại sau khi producer scene (workflow sáng tạo) viết. Đặc biệt với nội dung sức khỏe, không thể chỉ duyệt brief rồi tin kịch bản.

**Cơ chế:** người duyệt có thể dùng Sheets, nhưng cột `Reviewer_Action` (tab `SICB_REVIEW_BRIEFS`, `SICB_REVIEW_CLAIMS`, `SICB_OUTBOX`) chỉ là **yêu cầu**. n8n đọc yêu cầu rồi gọi SICB API (`/briefs/{id}/transition`, `/claims/{id}/review`, `/render-jobs/{id}/approve`). SICB xác thực lại mọi gate, ghi quyết định vào Neon (kèm `actor`, `reason`) rồi ghi kết quả vào cột `SICB_Result`/`Human_Approval` do SICB sở hữu. Cột `Human_Approval`, `Approved_By`, `Approved_At`, `Approval_Signature` là protected range: chỉ service account sửa. Nếu ai đó gõ tay `APPROVED`, adapter vẫn bị chặn ở `dispatch-check`.

Danh tính người duyệt: `actor` phải thuộc danh sách reviewer cấu hình theo channel (OQ-06). Nếu Sheets không cho biết ai sửa ô, dùng reviewer mặc định theo channel và Sheets version history làm phụ chứng; ghi rõ giới hạn này trong runbook.

Khi channel bật tự động, hai bước duyệt vẫn tồn tại nhưng do luật ở mục 18 thực hiện; `dispatch-check` không đổi.

### 17.4. Dispatch gate và ánh xạ trạng thái

Adapter n8n không tự đánh giá gate. Trước khi upsert `PRODUCTION_WIDE`, adapter gọi `POST /api/v1/render-jobs/{id}/dispatch-check` với `SICB_Job_ID`, `Video_ID`, `Payload_Hash`, `Approval_Signature`. SICB tính lại từ Neon và trả `allowed=true|false` kèm danh sách lý do; adapter **fail-closed** (lỗi mạng/timeout = không dispatch job mới, job đang chạy không bị ảnh hưởng).

Ánh xạ giữa mô hình SICB (chữ thường) và Sheets/renderer (chữ hoa):

| Đại lượng | Quy tắc |
|---|---|
| `Fact_Verification_Status` | Chỉ xét claim mà scene tham chiếu và **cần xác minh** (không phải `experience_testimonial`/`opinion`, hoặc `risk_level` high/critical). Có `rejected`/`conflicting` → `FAILED`; có `unverified` → `PENDING`; có `limited` → `HUMAN_REVIEW`; tất cả `supported` → `VERIFIED`; không có claim cần xác minh → `NOT_REQUIRED` |
| Dispatch cho phép | `VERIFIED` hoặc `NOT_REQUIRED`. `limited` **không** đủ để dispatch (G3 cho phép duyệt brief với `limited`, nhưng render cần `supported` hoặc bỏ claim khỏi scene) |
| `Policy_Status` | Worst-of trên brief + claim + scene: `blocked`→`BLOCKED` > `review_required`→`HUMAN_REVIEW` > chưa đánh giá→`PENDING` > `passed`→`PASS`. Dispatch chỉ cho `PASS` |
| `Evidence_Confidence` | Số cùng giá trị `sub_scores.evidence_confidence`; ngưỡng lấy từ `weights_version`, không từ Sheets |
| `Human_Approval` | `PENDING_APPROVAL` → `APPROVED`/`REJECTED`, chỉ do SICB ghi |
| `Pipeline_Target` | Phải bằng `channel_targets[Channel_ID]` trong `contract-rules.yaml`; lệch → `CHANNEL_TARGET_MISMATCH`, không dispatch |

`NOT_REQUIRED` do SICB tính, không được nhập tay. Điểm Opportunity không bao giờ thay thế Confidence; `Policy PASS` không bao giờ có nghĩa `VERIFIED`.

### 17.5. Quyền ghi cột và toàn vẹn dữ liệu trên Sheets

Sheets không có giao dịch đa tab và không có compare-and-swap. Thay vì "một writer cho mỗi job" (không đúng thực tế), mỗi **cột** có đúng một chủ sở hữu (danh sách đầy đủ trong `contracts/contract-rules.yaml`):

- **SICB:** nhận dạng, lineage, approval, các gate, `Payload_Hash`, `Approval_Signature`.
- **Adapter:** `Dispatch_Status`, `Dispatched_At`, `Dispatch_Check_At`, `Run_Date`.
- **Renderer callback:** `Renderer_Status`, `Drive_Link`, `Retry_Count`, `Error_*`.
- **Người duyệt:** chỉ `Reviewer_Action`, `Reviewer_Note` (và các cột đề xuất trong tab review).

Mỗi bên chỉ cập nhật theo **vùng ô** của cột mình, không ghi đè cả hàng. `SICB_EVENTS` append-only; `Event_ID` là sha1 xác định nên bản ghi trùng bị bỏ qua. `Payload_Hash` (sha256 nội dung scene + nhận dạng) và `Approval_Signature` (HMAC) làm bằng chứng sửa đổi sau khi duyệt.

### 17.6. Callback, đối soát và tính nhất quán

- Callback chính ở triển khai đầu: renderer ghi `SICB_EVENTS` và các cột của mình; **SICB đối soát** (`reconcile`) bằng cách đọc `SICB_EVENTS` từ con trỏ đã lưu và cập nhật `render_events`/`render_jobs` trong Neon, chạy khi còn render job đang hoạt động (không chạy khi không có việc, để Neon được ngủ).
- Webhook ký HMAC từ n8n về SICB là tùy chọn bổ sung, không bắt buộc ở triển khai đầu.
- Neon luôn là nguồn sự thật. Nếu Sheets và Neon lệch, Neon thắng; SICB ghi lại Sheets theo cột thuộc SICB và ghi cảnh báo. Quy tắc chi tiết ở 17.6.1.
- Sự kiện render đã `SUCCESS` là cơ sở để chuyển brief `approved → produced`; `published` khi nhận `video_id` đăng và `/feedback`.

### 17.6.1. Reconciliation worker (đối soát ba chiều)

Mục đích: sửa mọi lệch do callback mất, ô bị sửa tay, ghi dở (Sheets không có giao dịch đa tab) và sự kiện trùng/đến muộn, mà không để bên ngoài ghi đè quyết định duyệt. Kích bằng `POST /api/v1/bridge/reconcile` (n8n cron), **chỉ khi có render job hoạt động** (`dispatched`/`rendering`) cộng một lượt quét "kẹt" thưa; không poll liên tục để Neon được ngủ (17.8). Tham số chu kỳ/ngưỡng/kênh cảnh báo: OQ-22.

**Ba nguồn đối soát**

| Nguồn | Đọc gì | Vai trò |
|---|---|---|
| Neon | `render_jobs`, `render_events`, `approval_audit_log` | Nguồn sự thật cho nhận dạng, lineage, duyệt, gate, `Payload_Hash` |
| Sheets bridge | `SICB_OUTBOX` (mọi cột), `SICB_SCENES`, `SICB_EVENTS` (phần mới từ `bridge_cursor`) | Bề mặt trao đổi; có thể bị sửa tay |
| Bằng chứng renderer | Hàng `PRODUCTION_WIDE` theo `Video_ID` (trạng thái, Drive link, retry) và sự tồn tại file trên Drive | Quan sát độc lập về việc render có xảy ra |

**Một lượt đối soát** (`reconciliation_runs`, chỉ một lượt `running` tại một thời điểm):

1. Đọc `SICB_EVENTS` từ con trỏ; bỏ bản ghi trùng `event_id`; sự kiện thiếu lineage (`SICB_Job_ID`/`Video_ID` không khớp job) → finding `UNMATCHED_EVENT`, không nhập.
2. Nhập vào `render_events` các sự kiện hợp lệ và các quan sát từ bằng chứng renderer mà Neon còn thiếu.
3. Áp dụng quy tắc trạng thái đơn điệu để cập nhật `render_jobs`.
4. So từng trường theo bảng quy tắc bên dưới; mỗi lệch là một `reconciliation_findings`.
5. Sửa theo hành động của quy tắc; ghi `repaired`/`repair_detail`. Chạy lại không tạo finding trùng (unique trên finding đang mở theo `sicb_job_id`, `kind`, `field`).
6. Cập nhật `bridge_cursor`, đóng lượt. Lỗi giữa chừng → lượt `partial`; con trỏ chỉ tiến tới sự kiện đã nhập xong.

**Quy tắc sửa**

| Kind | Điều kiện phát hiện | Hành động | Mức |
|---|---|---|---|
| `MISSED_EVENT` | Renderer/`PRODUCTION_WIDE` cho thấy tiến triển hoặc kết quả (`SUCCESS`, `FAILED`, `RETRY`) mà Neon không có sự kiện tương ứng | Chèn sự kiện `event_source='reconciler'` kèm bằng chứng, cập nhật `render_jobs`; **không** ghi ô của renderer | warn |
| `STATE_REGRESSION` | Sự kiện/quan sát có thứ hạng thấp hơn trạng thái Neon (`PENDING<PROCESSING<RETRY<SUCCESS/FAILED`). `SUCCESS` là cuối cùng. `FAILED` chỉ rời trạng thái cuối khi có `RENDER_RETRY` với `Retry_Count` lớn hơn đã lưu **[GIẢ ĐỊNH — xác nhận khi audit renderer, OQ-10]** | Bỏ qua, giữ nguyên Neon | warn |
| `SHEET_DRIFT` | Ô cột thuộc SICB (gate, lineage, `Evidence_Confidence`…) khác Neon | Ghi lại ô theo Neon bằng cập nhật theo vùng ô | warn |
| `TAMPERED_APPROVAL` | `Human_Approval`, `Approved_By/At`, `Approval_Signature` hoặc `Payload_Hash` trên Sheets khác Neon | Ghi lại theo Neon; `dispatch-check` vẫn dựa trên Neon; cảnh báo | high |
| `SCENES_DRIFT` | Hàng `SICB_SCENES` có băm khác `payload_hash` của Neon (SICB là chủ duy nhất của tab này) | Ghi đè lại toàn bộ hàng scene từ Neon **trước** khi adapter được phép đọc | high |
| `DISPATCH_WITHOUT_CHECK` | Cột adapter báo `DISPATCHED` nhưng Neon không có `dispatch_checks.allowed=true` hoặc không có sự kiện `DISPATCHED` | Không dừng render đang chạy (không phá pipeline sản xuất); chặn dispatch mới của job đó; cảnh báo, cần người xem xét | critical |
| `RENDERER_ORPHAN` | `PRODUCTION_WIDE` có `Video_ID` của SICB nhưng Neon không có `render_job` hợp lệ | Không sửa; cảnh báo | critical |
| `STUCK_JOB` | Job `dispatched`/`rendering` quá ngưỡng không có sự kiện mới (OQ-22) | Không tự đánh `failed`; cảnh báo | warn |
| `UNMATCHED_EVENT` | Sự kiện không khớp job/lineage | Bỏ vào dead-letter (finding), không nhập | warn |

Nguyên tắc: (a) SICB chỉ ghi ô thuộc cột `sicb` (17.5); ô của adapter/renderer chỉ được đọc; (b) quan sát từ renderer được nhập khi hợp lệ và đơn điệu, sau đó Neon thắng cho phần SICB sở hữu; quan sát **không bao giờ** thay đổi duyệt, gate hay `Payload_Hash`; (c) mọi sửa idempotent; (d) finding `high`/`critical` bắt buộc có cảnh báo.

**Kiểm thử bắt buộc (Phase 4):** callback mất rồi đối soát về đúng `SUCCESS`; sự kiện trùng bị bỏ; sự kiện đến muộn không hạ trạng thái cuối; gõ tay `APPROVED` hoặc sửa `Payload_Hash` bị ghi lại và `dispatch-check` vẫn `allowed=false`; sửa tay `SICB_SCENES` bị ghi đè; ghi dở giữa `OUTBOX` và `SCENES` được hoàn tất ở lượt sau.

### 17.7. Mẫu theo target và thời lượng

| Target | Số scene | Quy tắc | Nguồn |
|---|---|---|---|
| `review_hub` | 5 | Role `hook,product_intro,social_proof,price,cta`; thời lượng `4,6,6,4,4` giây (tổng 24); số chữ 11–14 (cảnh 4 giây), 18–21 (cảnh 6 giây); map vào `S1..S5` của `PRODUCTION_WIDE` (tên cột vẫn theo OQ-10) | `flowbridge-policy-guard` (`CHANNEL_PROFILES.reviewhub`, bí danh `tiktok-shop-affiliate`), đã đối chiếu 2026-12-16 |
| `vua_nam` | 4 | Role `hook,mechanism,evidence,takeaway`; thời lượng `6,8,8,6` giây (tổng 28); số chữ mỗi cảnh 15–18 (cảnh 6 giây), 21–24 (cảnh 8 giây); `Asset_Type` chưa audit (OQ-18) | `flowbridge-policy-guard` (`CHANNEL_PROFILES.vua_nam`), đã đối chiếu 2026-12-16 |
| `radar` | 8 | Role theo thứ tự `hook,context,data,mechanism,explain,impact,angle,takeaway`; `Asset_Type` (video/image) theo config RADAR, không suy từ tên role | `flowbridge-policy-guard` (`gatekeeper_radar.js` `PLAN`), đã đối chiếu 2026-12-16: không cố định giây; số chữ theo role (hook 20–32, context 26–38, data 26–38, mechanism 24–36, explain 30–42, impact 26–38, angle 22–34, takeaway 24–36); cảnh CTA thứ 9 nằm ngoài 8 cảnh |

`production_contract.target_duration_sec` của Brief **được suy ra từ target** (24 cho `review_hub`; 28 cho `vua_nam` sau khi đối chiếu policy-guard; `null` cho `radar` đến khi audit), không phải số tự do. Mỗi channel dùng đúng một target (`channel_targets`); đồng bộ giá trị với policy-guard bằng `policy_guard_sync` và `tools/check_policy_guard_drift.py`. Cross-row (đúng số scene, đúng thời lượng/role, `Scene_No` liên tục) kiểm bằng code validator; JSON Schema chỉ kiểm từng hàng.

### 17.8. Vận hành Neon

- **Hai chuỗi kết nối:** `DATABASE_URL` (runtime, role `sicb_app`, host `-pooler`) và `DATABASE_URL_DIRECT` (Alembic, `neondb_owner`, không pooling). Tránh tính năng cấp phiên (advisory lock, `LISTEN/NOTIFY`, `SET`) trên chuỗi pooled; `SKIP LOCKED` trong transaction thì dùng được.
- **Role tối thiểu:** `ops/sql/roles.sql` tạo `sicb_app` và `sicb_readonly`, thu hồi `UPDATE/DELETE/TRUNCATE` của `sicb_app` trên các bảng append-only (chạy lại sau mỗi migration).
- **Worker hướng sự kiện:** API kích worker khi có job; chỉ quét job kẹt thưa (mặc định 30 phút). Không poll liên tục vì sẽ giữ compute Neon luôn bật.
- **Sao lưu:** gói Free có history retention ngắn (6 giờ tại thời điểm cấu hình), nên cần `pg_dump` hằng ngày lên Drive; chạy thử khôi phục trước khi tin.
- **Branch `staging`:** chạy thử mọi migration trên child branch trước production. Không chạy migration production trong Phase 0.
- Giới hạn gói (compute-giờ, dung lượng, extension như `pg_trgm`) cần đối chiếu tài liệu chính thức của Neon; spec không giả định.

### 17.9. Giữ nguyên renderer hiện hữu

Sheet ID production, service account và protected range: OQ-04. Radar v3.5 hiện tự chọn tin và tự sinh scene nên chồng chức năng với SICB; thay hay chạy song song là OQ-17 (hai đường cùng ghi `PRODUCTION_WIDE` dễ lệch, không bật cả hai cho cùng một kênh khi chưa chốt).

Giữ WF A, Flow Bridge, credit logic, retry, compose scripts, GWR, Drive upload và post queue. Tích hợp adapter vào/ra trong workflow hiện tại trước, chưa tách workflow. Adapter upsert theo `Video_ID`, không ghi đè hàng `PROCESSING`/`SUCCESS`. Selector hiện hữu phải mang lineage xuyên suốt; `OnScreen_Text` của Review Hub cần đọc từ cột sheet thay vì hardcode rỗng. Không sửa JSON workflow render nếu chưa được yêu cầu rõ.

---

## 18. Tự động theo rủi ro (v1.2)

Áp dụng theo channel bằng cấu hình `auto_approve` (mặc định `false`). Chỉ bật sau khi chạy song song trên bộ claim đã được người kiểm; ngưỡng đạt chưa chốt.

### 18.1. `claim_intent` và mức rủi ro
| `claim_intent` | Ví dụ | `risk_level` |
|---|---|---|
| `research_finding` | "Ở chuột, cordycepin làm giảm chỉ số viêm" | `medium` |
| `health_effect` (mặc định) | "Đông trùng hạ thảo giúp chống viêm" | `high` |
| `treatment`, `dosage`, `safety` | chữa/phòng bệnh, liều, an toàn | `high` |

`research_finding` phải nêu trong chính câu đó đối tượng (người, loài vật hoặc tế bào), chất hoặc chế phẩm, và không suy rộng sang người hay sản phẩm. Không xác định chắc được thì dùng `health_effect`.

### 18.2. Ba làn
1. **Tự qua:** claim `low`/`medium`; có evidence `direct`; code khớp được đoạn trích với bản lưu nguồn; kiểm tra rút bài sạch; model thứ hai đồng ý. Đặt `fact_status=supported`.
2. **Tự hạ giọng:** câu mạnh hơn bằng chứng thì viết lại đúng phạm vi, tạo claim mới và kiểm lại từ đầu, tối đa 2 lần. Thiếu bằng chứng thì tìm thêm trước.
3. **Nháp:** claim `high`/`critical`, nguồn mâu thuẫn, hoặc còn lại. Brief giữ `pending_approval` cho người xem sau.

### 18.3. Đối chiếu lời thoại
Trước khi tự duyệt render, mọi khẳng định trong voiceover và on-screen text phải khớp một claim đã đạt, không mạnh hơn claim đó. Lỗi hoặc không chắc thì không duyệt.

### 18.4. Audit và giám sát
Quyết định tự động ghi `actor=system`, `actor_source=system`, `auto_policy_version`, `reason`. Chủ repo xem ngẫu nhiên 3 video tự qua mỗi tuần **[GIẢ ĐỊNH]**; một lỗi nặng thì đặt `auto_approve=false`.

---

## 19. Bảng bằng chứng và quy trình tìm, lọc, trích (v1.2)

Gộp từ `docs/proposals/EVIDENCE_TABLE_AND_LITERATURE_PIPELINE_PROPOSAL.md`. Bước chuyên gia duyệt từng dòng được thay bằng các làn ở mục 18.

### 19.1. Quy trình
| Bước | Việc | Ghi vào |
|---|---|---|
| Tìm | Chỉ nguồn có API hoặc cho phép truy cập tự động (PubMed/PMC, Europe PMC, OpenAlex, Crossref, Unpaywall, sổ đăng ký thử nghiệm). Không scrape Google Scholar. Điều khoản và quota: OQ-14 | `literature_search_runs` |
| Lọc | Giữ hoặc loại theo tiêu chí, có lý do. Trang web tổng hợp chỉ để gợi ý từ khóa | `literature_search_runs` |
| Trích | Điền bằng chứng kèm đoạn trích ngắn và vị trí | `claim_evidence` |
| Kiểm | Khớp đoạn trích, rút bài, độ mạnh câu, model thứ hai, đối chiếu lời thoại | `claim_checks` (append-only) |

### 19.2. Điều kiện của làn tự qua (bổ sung 18.2)
Cần ít nhất một dòng `direct` có đủ: `source_type=primary_study`, `access=open_access`, `full_text_read=true`, `excerpt_check_state=matched`, `retraction_check=clear`, và không có cờ `species_mismatch` hoặc `preparation_mismatch`. Không đạt thì thành nháp.

### 19.3. Thang bằng chứng sang câu viết **[GIẢ ĐỊNH]**
- `in_silico`, `in_vitro`, `animal` chỉ ủng hộ câu cùng phạm vi ("trong tế bào…", "ở chuột…").
- Kết cục thay thế hoặc cơ chế không ủng hộ câu lâm sàng ("phòng bệnh", "điều trị").
- Không suy chéo giữa loài hoặc dạng chế phẩm khi chưa có người cho phép.
- Nguồn có kết quả trái chiều thì ghi cả hai; kết luận mâu thuẫn thành nháp.

Đánh giá chất lượng nghiên cứu (thiết kế, thiên lệch) không tự động hóa được; đây là rủi ro đã chấp nhận.

---

## Phụ lục A — Thứ tự triển khai code

1. Audit hệ thống hiện tại và khóa data contracts (Phase 0).
2. Alembic migrations và Pydantic models.
3. Source registry, config loader và Signal normalizer.
4. Topic Memory + dedup + provenance.
5. Scorer thuần code + confidence gate + unit tests.
6. Job worker + FastAPI + idempotency.
7. Angle discovery/validation + claim schema + claim review thủ công (endpoint, `claim_reviews`).
8. Brief builder + approval state machine + webhook.
9. Scene API + validator (`SceneBatch`), render job và duyệt hai bước, `dispatch-check`; Sheets bridge + adapter vào/ra cho Review Hub và RADAR (dry-run → staging).
10. Comment Miner và automated Fact Verifier ở Phase 6.
11. Eval set, historical replay và backtest; chỉ sau đó mới hiệu chỉnh trọng số.

## Phụ lục B — Nguồn tài liệu chính thức đã tham chiếu

- YouTube Data API overview/quota: https://developers.google.com/youtube/data/getting-started
- YouTube quota calculator: https://developers.google.com/youtube/data/determine_quota_cost
- YouTube API Developer Policies: https://developers.google.com/youtube/terms/developer-policies
- YouTube API Terms of Service: https://developers.google.com/youtube/terms/api-services-terms-of-service
- Google Trends API alpha: https://developers.google.com/search/apis/trends
- NCBI E-utilities usage guidelines: https://eutilities.github.io/site/API_Key/usageandkey/

---

## Phụ lục C — Nhật ký thay đổi so với bản 1.0-draft (bản revised-draft; thay đổi của bản final ở Phụ lục F)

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

---

## Phụ lục D — Neon PostgreSQL DDL tham chiếu cho Core MVP

Đây là DDL tham chiếu để triển khai Alembic migration trên Neon (xem mục 17.8: chạy thử trên branch staging, dùng chuỗi direct, role `neondb_owner`). Migration thực tế phải chạy qua Alembic; không chạy trực tiếp trên database production mà chưa backup và review. DDL không thay thế việc kiểm tra schema của workflow sáng tạo/Review Hub vì các hệ thống đó có database riêng.

Thay đổi so với bản revised-draft: thêm `pg_trgm` và index fingerprint; đổi `reliability` → `reliability_score`; đổi `final_score` → `opportunity_score`; thêm `missing_metrics`; thêm CHECK cho `tier`, `status`, `claim_type`; thêm `claim_reviews` và `llm_usage`; đổi `ON DELETE CASCADE` của `topic_signals` thành `RESTRICT` để không xóa provenance; thêm ràng buộc DB cho claim `high`/`critical`.

```sql
CREATE EXTENSION IF NOT EXISTS pg_trgm;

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
  reliability_score numeric(4,3),
  reliability_rationale text,
  reliability_reviewed_at timestamptz,
  tos_review_status text NOT NULL DEFAULT 'pending',
  tos_reviewed_at timestamptz,
  retention_policy jsonb NOT NULL DEFAULT '{}'::jsonb,
  refresh_interval interval,
  quota_limit jsonb NOT NULL DEFAULT '{}'::jsonb,
  cost_model jsonb NOT NULL DEFAULT '{}'::jsonb,
  enabled boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK (reliability_score IS NULL OR reliability_score BETWEEN 0 AND 1),
  CHECK (tos_review_status IN ('pending','approved','restricted','blocked')),
  CHECK (NOT enabled OR tos_review_status = 'approved')
);

CREATE TABLE IF NOT EXISTS source_lineage (
  source_family_id text PRIMARY KEY,
  canonical_source_url text,
  publisher_id text,
  parent_source_id text,
  relationship text NOT NULL,
  assessed_by text NOT NULL,
  assessed_at timestamptz NOT NULL DEFAULT now(),
  CHECK (relationship IN ('original','repost','syndication','unknown')),
  CHECK (assessed_by IN ('rule','human'))
);

CREATE TABLE IF NOT EXISTS signals (
  signal_id text PRIMARY KEY,
  channel_id text NOT NULL REFERENCES channels(channel_id),
  source_id text NOT NULL REFERENCES sources(source_id),
  source_family_id text REFERENCES source_lineage(source_family_id),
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
  UNIQUE(channel_id, fingerprint),
  CHECK (state IN ('candidate','briefed','produced','published','retired'))
);

CREATE INDEX IF NOT EXISTS idx_topics_fingerprint_trgm
  ON topics USING gin (fingerprint gin_trgm_ops);

CREATE TABLE IF NOT EXISTS topic_signals (
  topic_id text NOT NULL REFERENCES topics(topic_id) ON DELETE RESTRICT,
  signal_id text NOT NULL REFERENCES signals(signal_id) ON DELETE RESTRICT,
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
  claim_intent text NOT NULL DEFAULT 'health_effect'
    CHECK (claim_intent IN ('research_finding','health_effect','treatment','dosage','safety')),
  risk_level text NOT NULL DEFAULT 'medium',
  fact_status text NOT NULL DEFAULT 'unverified',
  verification_status text NOT NULL DEFAULT 'auto_extracted',
  policy_status text NOT NULL DEFAULT 'review_required',
  knowledge_ref text,
  review_required boolean NOT NULL DEFAULT true,
  reviewer text,
  reviewed_at timestamptz,
  valid_until timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK (claim_type IN (
    'scientific_health','product_composition','certificate_compliance',
    'statistic','legal_regulatory','platform_policy',
    'experience_testimonial','opinion','financial_investment','market_data')),
  CHECK (fact_status IN ('supported','limited','conflicting','unverified','rejected')),
  CHECK (verification_status IN ('not_started','auto_extracted','in_human_review','reviewed','expired')),
  CHECK (policy_status IN ('passed','review_required','blocked')),
  CHECK (risk_level IN ('low','medium','high','critical')),
  -- claim rủi ro cao chỉ được supported/limited khi có reviewer có tên
  CHECK (
    NOT (fact_status IN ('supported','limited') AND risk_level IN ('high','critical'))
    OR (reviewer IS NOT NULL AND reviewer <> 'system' AND reviewed_at IS NOT NULL)
  )
);

CREATE TABLE IF NOT EXISTS claim_evidence (
  claim_evidence_id text PRIMARY KEY,
  claim_id text NOT NULL REFERENCES claims(claim_id) ON DELETE RESTRICT,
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
  source_type text,
  model_level text,
  organism_taxon text,
  preparation_type text,
  endpoint_type text,
  access text,
  full_text_read boolean NOT NULL DEFAULT false,
  excerpt text,
  locator text,
  source_content_sha256 text,
  excerpt_check_state text NOT NULL DEFAULT 'unchecked',
  retraction_check text NOT NULL DEFAULT 'unknown',
  transfer_flags jsonb NOT NULL DEFAULT '[]'::jsonb,
  CHECK (relevance_status IN ('direct','partial','indirect','irrelevant')),
  CHECK (source_type IN ('primary_study','systematic_review','narrative_review','trial_registry','protocol','secondary_web')),
  CHECK (model_level IN ('in_silico','in_vitro','ex_vivo','animal','human_observational','human_rct_placebo','human_rct_active','human_open_label','human_other')),
  CHECK (preparation_type IN ('purified_compound','extract','whole_product','fermented_product','unknown')),
  CHECK (endpoint_type IN ('clinical','surrogate_marker','mechanistic','pharmacokinetic','safety')),
  CHECK (access IN ('open_access','abstract_only','paywalled')),
  CHECK (excerpt_check_state IN ('unchecked','matched','not_found')),
  CHECK (retraction_check IN ('unknown','clear','retracted','concern'))
);

CREATE TABLE IF NOT EXISTS literature_search_runs (
  search_run_id text PRIMARY KEY,
  source_name text NOT NULL,
  query text NOT NULL,
  result_count integer NOT NULL CHECK (result_count >= 0),
  decisions jsonb NOT NULL DEFAULT '[]'::jsonb,   -- giữ/loại kèm lý do
  searched_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS claim_checks (
  claim_check_id bigserial PRIMARY KEY,
  claim_id text NOT NULL REFERENCES claims(claim_id) ON DELETE RESTRICT,
  claim_evidence_id text REFERENCES claim_evidence(claim_evidence_id) ON DELETE RESTRICT,
  check_type text NOT NULL CHECK (check_type IN ('excerpt_match','retraction','strength','second_model','narration')),
  result text NOT NULL CHECK (result IN ('pass','fail','unknown')),
  model text,
  auto_policy_version text NOT NULL,
  input_sha256 text NOT NULL,
  checked_at timestamptz NOT NULL DEFAULT now()
);

-- Audit duyệt hợp nhất (ADR-007): thay brief_status_history và render_approvals. Append-only.
-- Ghi MỌI quyết định, kể cả yêu cầu bị từ chối (outcome='denied'). reason bắt buộc, không rỗng.
CREATE TABLE IF NOT EXISTS approval_audit_log (
  audit_id bigserial PRIMARY KEY,
  entity_type text NOT NULL,            -- brief | claim | render_job
  entity_id text NOT NULL,              -- brief_id | claim_id | sicb_job_id (đa hình nên không có FK; app kiểm tồn tại)
  step text NOT NULL,                   -- brief_approval | claim_review | render_approval
  action text NOT NULL,
  outcome text NOT NULL DEFAULT 'accepted',
  from_status text,
  to_status text,
  actor text NOT NULL,
  actor_source text NOT NULL,           -- api | sheets_request | system
  reason text NOT NULL,
  denial_codes jsonb NOT NULL DEFAULT '[]'::jsonb,
  payload_hash text,
  approval_signature text,
  auto_policy_version text,
  request_ref text,                     -- vd 'SICB_REVIEW_BRIEFS!R12' hoặc id execution n8n; chống ghi trùng cùng một yêu cầu
  at timestamptz NOT NULL DEFAULT now(),
  CHECK (entity_type IN ('brief','claim','render_job')),
  CHECK (step IN ('brief_approval','claim_review','render_approval')),
  CHECK ((entity_type, step) IN (('brief','brief_approval'),('claim','claim_review'),('render_job','render_approval'))),
  CHECK (action IN ('transition','approve','reject','expire','review_claim','approve_render','reject_render')),
  CHECK (outcome IN ('accepted','denied')),
  CHECK (actor_source IN ('api','sheets_request','system')),
  CHECK (length(btrim(reason)) > 0),
  CHECK (outcome <> 'denied' OR jsonb_array_length(denial_codes) > 0),
  -- hệ thống chỉ duyệt khi có phiên bản luật tự động (mục 18)
  CHECK (actor_source <> 'system' OR action IN ('transition','expire') OR auto_policy_version IS NOT NULL),
  CHECK (actor <> 'system' OR actor_source = 'system'),
  CHECK (action <> 'approve_render' OR outcome <> 'accepted'
         OR (payload_hash IS NOT NULL AND approval_signature IS NOT NULL))
);

CREATE INDEX IF NOT EXISTS idx_audit_entity ON approval_audit_log(entity_type, entity_id, at);
CREATE UNIQUE INDEX IF NOT EXISTS uq_audit_request
  ON approval_audit_log(entity_type, entity_id, request_ref) WHERE request_ref IS NOT NULL;

-- Append-only: bằng chứng của mọi lần review thủ công claim (Phase 2). Người duyệt và reason nằm ở approval_audit_log.
CREATE TABLE IF NOT EXISTS claim_reviews (
  review_id bigserial PRIMARY KEY,
  audit_id bigint NOT NULL UNIQUE REFERENCES approval_audit_log(audit_id),
  claim_id text NOT NULL REFERENCES claims(claim_id),
  from_fact_status text,
  to_fact_status text NOT NULL,
  from_policy_status text,
  to_policy_status text NOT NULL,
  evidence_ids jsonb NOT NULL DEFAULT '[]'::jsonb,
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (to_fact_status IN ('supported','limited','conflicting','unverified','rejected')),
  CHECK (to_policy_status IN ('passed','review_required','blocked'))
);

CREATE INDEX IF NOT EXISTS idx_claim_reviews_claim
  ON claim_reviews(claim_id, created_at DESC);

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
  missing_metrics text[] NOT NULL DEFAULT '{}',
  opportunity_score numeric(5,2) NOT NULL,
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
  scored_at timestamptz NOT NULL DEFAULT now(),
  CHECK (tier IN ('priority','standard','needs_evidence','rejected')),
  CHECK (opportunity_score BETWEEN 0 AND 100)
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
  updated_at timestamptz NOT NULL DEFAULT now(),
  CHECK (status IN ('draft','needs_evidence','pending_approval','approved',
                    'rejected','produced','published','measured','expired'))
);

CREATE INDEX IF NOT EXISTS idx_briefs_channel_status
  ON briefs(channel_id, status);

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
  CHECK (status IN ('queued','running','succeeded','failed','degraded')),
  CHECK (type IN ('research','analyze','generate_briefs','run_all'))
);

CREATE INDEX IF NOT EXISTS idx_jobs_status_created
  ON jobs(status, created_at);

CREATE TABLE IF NOT EXISTS llm_usage (
  usage_id bigserial PRIMARY KEY,
  job_id text REFERENCES jobs(job_id),
  stage text NOT NULL,
  provider text NOT NULL,
  model_version text NOT NULL,
  prompt_version text,
  input_tokens integer NOT NULL,
  output_tokens integer NOT NULL,
  cache_hit boolean NOT NULL DEFAULT false,
  estimated_cost_usd numeric(12,6),
  actual_cost_usd numeric(12,6),
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_llm_usage_job ON llm_usage(job_id);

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
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE(event_id, target, attempt),
  CHECK (status IN ('pending','delivered','failed','dead'))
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

**D.2 — Bổ sung v1.1: render job, scene, approval, event (cầu nối Sheets)**

Các bảng này là nguồn sự thật cho luồng mục 17; Sheets chỉ phản chiếu. `render_events` và `dispatch_checks` là append-only; duyệt render ghi vào `approval_audit_log` (D.1, ADR-007).

```sql
CREATE TABLE IF NOT EXISTS render_jobs (
  sicb_job_id text PRIMARY KEY,
  video_id text NOT NULL UNIQUE,
  brief_id text NOT NULL REFERENCES briefs(brief_id),
  channel_id text NOT NULL REFERENCES channels(channel_id),
  pipeline_target text NOT NULL,
  status text NOT NULL DEFAULT 'awaiting_scenes',
  scene_validation_status text NOT NULL DEFAULT 'PENDING',
  fact_verification_status text NOT NULL DEFAULT 'PENDING',
  policy_status text NOT NULL DEFAULT 'PENDING',
  human_approval text NOT NULL DEFAULT 'PENDING_APPROVAL',
  approved_by text,
  approved_at timestamptz,
  approval_reason text,
  approval_signature text,
  payload_hash text,
  payload_version text NOT NULL,
  schema_version text NOT NULL,
  target_duration_sec numeric,
  dispatch_status text NOT NULL DEFAULT 'NOT_READY',
  renderer_status text NOT NULL DEFAULT 'PENDING',
  drive_link text,
  retry_count integer NOT NULL DEFAULT 0,
  error_code text,
  error_log text,
  bridge_cursor text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  dispatched_at timestamptz,
  CHECK (pipeline_target IN ('review_hub','vua_nam','radar')),
  CHECK (status IN ('awaiting_scenes','scene_invalid','awaiting_render_approval',
                    'approved','dispatched','rendering','succeeded','failed','cancelled')),
  CHECK (scene_validation_status IN ('PENDING','PASS','FAILED')),
  CHECK (fact_verification_status IN ('NOT_REQUIRED','PENDING','VERIFIED','FAILED','HUMAN_REVIEW')),
  CHECK (policy_status IN ('PENDING','PASS','BLOCKED','HUMAN_REVIEW')),
  CHECK (human_approval IN ('PENDING_APPROVAL','APPROVED','REJECTED')),
  CHECK (dispatch_status IN ('NOT_READY','READY','DISPATCHED','DUPLICATE','ERROR')),
  CHECK (renderer_status IN ('PENDING','PROCESSING','RETRY','SUCCESS','FAILED')),
  CHECK (human_approval <> 'APPROVED' OR
         (approved_by IS NOT NULL AND approved_at IS NOT NULL AND approval_reason IS NOT NULL
          AND approval_signature IS NOT NULL AND payload_hash IS NOT NULL))
);

CREATE TABLE IF NOT EXISTS render_scenes (
  sicb_job_id text NOT NULL REFERENCES render_jobs(sicb_job_id),
  scene_no integer NOT NULL,
  scene_order integer NOT NULL,
  scene_role text NOT NULL,
  asset_type text NOT NULL,
  duration_sec numeric,
  voiceover text NOT NULL,
  video_prompt text,
  image_prompt_1 text,
  image_prompt_2 text,
  on_screen_text text,
  character_refs text,
  stat_value text,
  stat_label text,
  claim_ids text[] NOT NULL DEFAULT '{}',
  authored_by text NOT NULL,            -- định danh producer đã gửi scene (workflow sáng tạo chưa xác định, OQ-02); SICB không tự viết scene
  authored_at timestamptz NOT NULL DEFAULT now(),
  scene_version integer NOT NULL DEFAULT 1,
  PRIMARY KEY (sicb_job_id, scene_no, scene_version),
  CHECK (asset_type IN ('video','image'))
);
-- Mỗi lần producer gửi lại scene tạo scene_version mới; render_jobs chỉ dùng phiên bản mới nhất đã PASS.
-- Giữ nhất quán: UNIQUE(sicb_job_id, scene_order, scene_version) khi triển khai.

CREATE TABLE IF NOT EXISTS dispatch_checks (
  id bigserial PRIMARY KEY,
  sicb_job_id text NOT NULL REFERENCES render_jobs(sicb_job_id),
  allowed boolean NOT NULL,
  reasons jsonb NOT NULL DEFAULT '[]'::jsonb,
  payload_hash text,
  checked_by text NOT NULL,
  checked_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS render_events (
  event_id text PRIMARY KEY,            -- sha1 xác định theo contract-rules.yaml; trùng thì bỏ qua
  sicb_job_id text NOT NULL REFERENCES render_jobs(sicb_job_id),
  video_id text NOT NULL,
  pipeline_target text NOT NULL,
  event_type text NOT NULL,
  event_source text NOT NULL,
  renderer_status text,
  event_at timestamptz NOT NULL,
  payload jsonb NOT NULL DEFAULT '{}'::jsonb,
  received_at timestamptz NOT NULL DEFAULT now(),
  CHECK (event_type IN ('DISPATCHED','RENDER_PROGRESS','RENDER_RETRY','RENDER_FAILED',
                        'RENDER_SUCCEEDED','DRIVE_UPLOADED','COMPOSE_FAILED')),
  CHECK (event_source IN ('sicb','adapter','renderer','reconciler'))   -- 'reconciler' chỉ ghi ở Neon (17.6.1), không bao giờ xuất hiện trên Sheets
);

CREATE INDEX IF NOT EXISTS idx_render_events_job ON render_events(sicb_job_id, event_at);
CREATE INDEX IF NOT EXISTS idx_render_jobs_status ON render_jobs(status);
```

Danh sách bảng append-only trong `ops/sql/roles.sql` gồm `approval_audit_log`, `dispatch_checks`, `render_events` (D.2) và, với ràng buộc riêng ở D.3, `reconciliation_findings` (chỉ cho cập nhật các cột nêu ở D.3).

**D.3 — Bổ sung v1.1.1: reconciliation (mục 17.6.1)**

```sql
CREATE TABLE IF NOT EXISTS reconciliation_runs (
  run_id bigserial PRIMARY KEY,
  trigger text NOT NULL,                -- cron | manual | stuck_sweep
  started_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  status text NOT NULL DEFAULT 'running',
  cursor_before text,
  cursor_after text,
  stats jsonb NOT NULL DEFAULT '{}'::jsonb,
  CHECK (trigger IN ('cron','manual','stuck_sweep')),
  CHECK (status IN ('running','ok','partial','failed'))
);
-- chỉ một lượt running tại một thời điểm
CREATE UNIQUE INDEX IF NOT EXISTS uq_recon_one_running ON reconciliation_runs((status)) WHERE status = 'running';

CREATE TABLE IF NOT EXISTS reconciliation_findings (
  finding_id bigserial PRIMARY KEY,
  run_id bigint NOT NULL REFERENCES reconciliation_runs(run_id),
  sicb_job_id text REFERENCES render_jobs(sicb_job_id),   -- NULL cho UNMATCHED_EVENT/RENDERER_ORPHAN không có job
  video_id text,
  kind text NOT NULL,
  field text NOT NULL DEFAULT '',
  source_a text NOT NULL,               -- neon | sheets | renderer
  value_a text,
  source_b text NOT NULL,
  value_b text,
  severity text NOT NULL,
  repair_action text NOT NULL DEFAULT 'none',
  repaired boolean NOT NULL DEFAULT false,
  repair_detail jsonb NOT NULL DEFAULT '{}'::jsonb,
  detected_at timestamptz NOT NULL DEFAULT now(),
  resolved_at timestamptz,
  CHECK (kind IN ('MISSED_EVENT','STATE_REGRESSION','SHEET_DRIFT','TAMPERED_APPROVAL','SCENES_DRIFT',
                  'DISPATCH_WITHOUT_CHECK','RENDERER_ORPHAN','STUCK_JOB','UNMATCHED_EVENT')),
  CHECK (source_a IN ('neon','sheets','renderer') AND source_b IN ('neon','sheets','renderer')),
  CHECK (severity IN ('warn','high','critical')),
  CHECK (repair_action IN ('none','insert_event','rewrite_sheet_cells','rewrite_scene_rows','block_dispatch','alert_only'))
);

-- finding đang mở là duy nhất theo (job, kind, field): chạy lại không tạo trùng
CREATE UNIQUE INDEX IF NOT EXISTS uq_recon_open_finding
  ON reconciliation_findings(coalesce(sicb_job_id, ''), kind, field) WHERE resolved_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_recon_findings_job ON reconciliation_findings(sicb_job_id, detected_at);
```

`reconciliation_findings` là append-only trừ các cột `repaired`, `repair_detail`, `resolved_at`; `reconciliation_runs` chỉ cập nhật `finished_at`, `status`, `cursor_after`, `stats`.


Append-only (`weights_versions`, `scoring_runs`, `claim_reviews`, `approval_audit_log`, và ở D.2: `dispatch_checks`, `render_events`) được bảo vệ ở tầng database bằng `GRANT/REVOKE` trong `ops/sql/roles.sql` và ở tầng ứng dụng; DDL trên không tự đảm bảo điều đó.

Lưu ý: DDL trên là schema đích khởi tạo; trước khi chạy cần đối chiếu phiên bản PostgreSQL, Alembic conventions và các bảng/field đã tồn tại trên Neon. Không chạy `DROP` hoặc overwrite bảng hiện hữu.

## Phụ lục E — Pydantic contract tối thiểu

Đây là contract mức đặc tả; implementation phải dùng cùng tên trường và enum. Có thể bổ sung validators nhưng không được đổi ngữ nghĩa mà không tăng `schema_version`. Các block của Brief là kiểu có cấu trúc (không phải `dict`) để hệ thống khác (n8n, workflow sáng tạo, Review Hub) validate được.

```python
from datetime import datetime
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

ClaimType = Literal[
    'scientific_health', 'product_composition', 'certificate_compliance',
    'statistic', 'legal_regulatory', 'platform_policy',
    'experience_testimonial', 'opinion', 'financial_investment', 'market_data',
]
RiskLevel = Literal['low', 'medium', 'high', 'critical']
FactStatus = Literal['supported', 'limited', 'conflicting', 'unverified', 'rejected']
PolicyStatus = Literal['passed', 'review_required', 'blocked']
VerificationStatus = Literal['not_started', 'auto_extracted', 'in_human_review', 'reviewed', 'expired']
AngleStatus = Literal['verified_angle', 'partially_supported', 'hypothesis', 'rejected']
Tier = Literal['priority', 'standard', 'needs_evidence', 'rejected']
BriefStatus = Literal[
    'draft', 'needs_evidence', 'pending_approval', 'approved',
    'rejected', 'produced', 'published', 'measured', 'expired',
]
AggregationBasis = Literal['author', 'source_family', 'content_hash']


class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Signal(StrictModel):
    signal_id: str
    channel_id: str
    source_id: str
    source_family_id: str | None = None
    parent_source_id: str | None = None
    raw_topic: str
    pain_point: str | None = None
    emotional_trigger: str | None = None
    source_url: HttpUrl | None = None
    source_scope: str
    published_at: datetime | None = None
    observed_at: datetime
    collected_at: datetime
    valid_until: datetime | None = None
    author_hash: str | None = None
    author_hash_method: str | None = None
    engagement_velocity: float | None = None   # null nếu nguồn không có; không điền 0
    raw_payload_ref: str | None = None
    content_hash: str
    dedup_key: str


class CommentAggregation(StrictModel):
    unique_author_count: int | None = Field(default=None, ge=0)
    total_comment_count: int = Field(ge=0)
    source_video_count: int = Field(ge=0)
    independent_source_count: int = Field(ge=0)
    aggregation_basis: AggregationBasis
    intent_distribution: dict[str, float]
    excluded_spam_count: int = Field(default=0, ge=0)


class TopicCandidate(StrictModel):
    topic_id: str
    channel_id: str
    topic_core: str
    pillar: str | None = None
    signal_ids: list[str]
    memory_match: Literal['new', 'similar_angle_new', 'duplicate']
    emerging_hypothesis: bool = False


class ClaimEvidence(StrictModel):
    claim_evidence_id: str
    source_id: str | None = None
    external_id: str | None = None
    source_url: HttpUrl | None = None
    evidence_level: str | None = None
    population: str | None = None
    intervention_or_subject: str | None = None
    outcome: str | None = None
    limitations: list[str] = Field(default_factory=list)
    relevance_status: Literal['direct', 'partial', 'indirect', 'irrelevant']
    source_type: Literal['primary_study','systematic_review','narrative_review','trial_registry','protocol','secondary_web'] | None = None
    model_level: Literal['in_silico','in_vitro','ex_vivo','animal','human_observational','human_rct_placebo','human_rct_active','human_open_label','human_other'] | None = None
    organism_taxon: str | None = None
    preparation_type: Literal['purified_compound','extract','whole_product','fermented_product','unknown'] | None = None
    endpoint_type: Literal['clinical','surrogate_marker','mechanistic','pharmacokinetic','safety'] | None = None
    access: Literal['open_access','abstract_only','paywalled'] | None = None
    full_text_read: bool = False
    excerpt: str | None = None
    locator: str | None = None
    source_content_sha256: str | None = None
    excerpt_check_state: Literal['unchecked','matched','not_found'] = 'unchecked'
    retraction_check: Literal['unknown','clear','retracted','concern'] = 'unknown'
    transfer_flags: list[str] = Field(default_factory=list)


class Claim(StrictModel):
    claim_id: str
    text: str
    claim_type: ClaimType
    claim_intent: Literal['research_finding','health_effect','treatment','dosage','safety'] = 'health_effect'
    risk_level: RiskLevel
    fact_status: FactStatus = 'unverified'
    verification_status: VerificationStatus = 'auto_extracted'
    policy_status: PolicyStatus = 'review_required'
    knowledge_ref: str | None = None
    review_required: bool = True
    reviewer: str | None = None
    reviewed_at: datetime | None = None
    valid_until: datetime | None = None
    evidence: list[ClaimEvidence] = Field(default_factory=list)

    @model_validator(mode='after')
    def check_review_rules(self):
        if self.fact_status in ('supported', 'limited') and self.risk_level in ('high', 'critical'):
            if not self.reviewer or self.reviewer == 'system' or not self.reviewed_at:
                raise ValueError('claim high/critical cần reviewer có tên và reviewed_at')
        if self.fact_status == 'supported' and not any(
            e.relevance_status == 'direct' for e in self.evidence
        ):
            raise ValueError('supported cần ít nhất một evidence direct')
        if self.fact_status == 'limited' and not any(
            e.relevance_status in ('direct', 'partial') for e in self.evidence
        ):
            raise ValueError('limited cần ít nhất một evidence direct hoặc partial')
        return self


class ClaimReviewRequest(StrictModel):          # body của POST /claims/{claim_id}/review
    actor: str
    fact_status: FactStatus
    policy_status: PolicyStatus
    reason: str | None = None
    evidence: list[ClaimEvidence] = Field(default_factory=list)


class Angle(StrictModel):
    angle_id: str
    title: str
    thesis: str
    status: AngleStatus
    claims: list[Claim]
    validation_notes: list[str] = Field(default_factory=list)


class SubScores(StrictModel):
    demand: float = Field(ge=0, le=100)
    momentum: float | None = Field(default=None, ge=0, le=100)
    emotional_intensity: float | None = Field(default=None, ge=0, le=100)
    content_gap: float | None = Field(default=None, ge=0, le=100)
    channel_fit: float = Field(ge=0, le=100)
    evidence_confidence: float = Field(ge=0, le=100)   # hard gate, không vào weighted sum


OPPORTUNITY_KEYS = ('demand', 'momentum', 'emotional_intensity', 'content_gap', 'channel_fit')


def compute_opportunity_score(sub: SubScores, weights: dict[str, float]) -> tuple[float, list[str]]:
    """Chỉ 5 chỉ số; evidence_confidence KHÔNG được đưa vào.
    Chỉ số null bị bỏ và trọng số còn lại được chuẩn hóa về tổng 1 (xem mục 7.3).
    Trả về (opportunity_score, missing_metrics)."""
    present = {k: getattr(sub, k) for k in OPPORTUNITY_KEYS if getattr(sub, k) is not None}
    missing = [k for k in OPPORTUNITY_KEYS if k not in present]
    total_w = sum(weights[k] for k in present)
    score = sum(weights[k] * v for k, v in present.items()) / total_w
    return round(score, 2), missing


class ScoreResult(StrictModel):
    scoring_version: str
    weights_version: str
    input_snapshot: dict
    input_hash: str
    sub_scores: SubScores
    missing_metrics: list[str] = Field(default_factory=list)
    opportunity_score: float = Field(ge=0, le=100)
    gate_results: dict[str, bool | None]            # khóa G1..G6; None = chưa đánh giá
    tier: Tier
    score_interval: dict | None = None
    unstable_score: bool = False
    prompt_version: str | None = None
    model_version: str | None = None


class BriefTopic(StrictModel):
    topic_id: str
    topic_core: str
    pillar: str | None = None
    series_id: str | None = None
    episode_number: int | None = None
    prerequisite_brief_ids: list[str] = Field(default_factory=list)


class BriefEvidence(StrictModel):
    signal_ids: list[str]
    source_refs: list[str]
    independent_source_count: int = Field(ge=0)
    unique_author_count: int | None = Field(default=None, ge=0)
    aggregation_basis: AggregationBasis
    evidence_status: str
    market_signal_confidence: float = Field(ge=0, le=100)
    emerging_hypothesis: bool = False
    limitations: list[str] = Field(default_factory=list)


class BriefAngle(StrictModel):
    selected_angle_id: str
    selected_angle: str
    angle_status: AngleStatus
    alternative_angles: list[str] = Field(default_factory=list)
    thesis: str
    claim_ids: list[str]


class BriefScoring(StrictModel):
    run_id: str
    scoring_version: str
    weights_version: str
    sub_scores: SubScores
    missing_metrics: list[str] = Field(default_factory=list)
    opportunity_score: float = Field(ge=0, le=100)
    tier: Tier
    gate_results: dict[str, bool | None]
    unstable_score: bool = False


class BriefExperiment(StrictModel):
    hypothesis: str | None = None
    primary_metric: str | None = None
    secondary_metrics: list[str] = Field(default_factory=list)


class BriefGuardrails(StrictModel):
    fact_status: FactStatus
    policy_status: PolicyStatus
    claim_verification_required: bool
    avoid_phrases: list[str] = Field(default_factory=list)
    reviewer_notes: str | None = None


class ProductionContract(StrictModel):
    target_duration_sec: int | None = None
    format: str
    pacing: str | None = None
    pipeline_target: Literal['review_hub', 'vua_nam', 'radar']   # = channel_targets[channel_id]
    engine: str                          # theo target; review_hub: 'Review_Hub_2.0'; vua_nam, radar: OQ-18, OQ-10


class BriefLifecycle(StrictModel):
    created_at: datetime
    expires_at: datetime | None = None
    video_id: str | None = None


class EditorialBrief(StrictModel):
    brief_id: str
    schema_version: Literal['1.1.0']
    channel_id: str
    status: BriefStatus
    topic: BriefTopic
    evidence: BriefEvidence
    editorial_angle: BriefAngle
    scoring: BriefScoring
    experiment: BriefExperiment
    guardrails: BriefGuardrails
    production_contract: ProductionContract
    lifecycle: BriefLifecycle

    @model_validator(mode='after')
    def check_cross_fields(self):
        s = self.scoring
        if self.evidence.market_signal_confidence != s.sub_scores.evidence_confidence:
            raise ValueError('market_signal_confidence phải bằng sub_scores.evidence_confidence')
        if self.evidence.emerging_hypothesis and s.tier == 'priority':
            raise ValueError('emerging_hypothesis không được có tier priority')
        if self.evidence.emerging_hypothesis and not self.experiment.hypothesis:
            raise ValueError('emerging_hypothesis bắt buộc có experiment.hypothesis')
        if self.status == 'approved':
            if not all(s.gate_results.get(g) is True for g in ('G3', 'G4', 'G5', 'G6')):
                raise ValueError('approved không hợp lệ nếu G3/G4/G5/G6 chưa đạt')
        return self
```

**E.2 — Bổ sung v1.1: scene, render job, dispatch gate**

```python
import hashlib
import hmac
import json
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

PipelineTarget = Literal['review_hub', 'vua_nam', 'radar']
FactVerification = Literal['NOT_REQUIRED', 'PENDING', 'VERIFIED', 'FAILED', 'HUMAN_REVIEW']
PolicyStatusSheet = Literal['PENDING', 'PASS', 'BLOCKED', 'HUMAN_REVIEW']
HumanApproval = Literal['PENDING_APPROVAL', 'APPROVED', 'REJECTED']

TARGETS = {  # nguồn chuẩn: contracts/contract-rules.yaml
    'review_hub': {'count': 5, 'durations': [4, 6, 6, 4, 4],
                   'roles': ['hook', 'product_intro', 'social_proof', 'price', 'cta']},
    'vua_nam': {'count': 4, 'durations': [6, 8, 8, 6],
                'roles': ['hook', 'mechanism', 'evidence', 'takeaway']},   # đối chiếu policy-guard 2026-12-16
    'radar': {'count': 8, 'roles': ['hook', 'context', 'data', 'mechanism',
                                     'explain', 'impact', 'angle', 'takeaway']},
}
CHANNEL_TARGETS = {'vua_nam': 'vua_nam', 'reviewhub': 'review_hub', 'radar': 'radar'}   # contract-rules.yaml › channel_targets
EXEMPT_TYPES = {'experience_testimonial', 'opinion'}
POLICY_ORDER = ['BLOCKED', 'HUMAN_REVIEW', 'PENDING', 'PASS']
POLICY_MAP = {'passed': 'PASS', 'review_required': 'HUMAN_REVIEW',
              'blocked': 'BLOCKED', 'not_evaluated': 'PENDING'}


class Scene(BaseModel):
    model_config = ConfigDict(extra='forbid')
    scene_no: int = Field(ge=1, le=8)
    scene_order: int = Field(ge=1, le=8)
    scene_role: str
    asset_type: Literal['video', 'image']
    duration_sec: float | None = Field(default=None, ge=0)
    voiceover: str = Field(min_length=1)
    video_prompt: str | None = None
    image_prompt_1: str | None = None
    image_prompt_2: str | None = None
    on_screen_text: str | None = None
    character_refs: str | None = None
    stat_value: str | None = None
    stat_label: str | None = None
    claim_ids: list[str] = Field(default_factory=list)

    @model_validator(mode='after')
    def check_scene(self):
        if self.asset_type == 'video' and not self.video_prompt:
            raise ValueError('asset_type=video cần video_prompt')
        if self.asset_type == 'image' and not self.image_prompt_1:
            raise ValueError('asset_type=image cần image_prompt_1')
        if self.stat_value and not self.claim_ids:
            raise ValueError('scene có stat_value phải có claim_ids')
        return self


class SceneBatch(BaseModel):          # body của POST /render-jobs/{id}/scenes
    model_config = ConfigDict(extra='forbid')
    pipeline_target: PipelineTarget
    authored_by: str                   # định danh producer scene (OQ-02); SICB không giả định producer nào
    scenes: list[Scene]

    @model_validator(mode='after')
    def check_target_template(self):
        t = TARGETS[self.pipeline_target]
        scenes = sorted(self.scenes, key=lambda s: s.scene_no)
        if [s.scene_no for s in scenes] != list(range(1, t['count'] + 1)):
            raise ValueError(f"{self.pipeline_target} cần đúng {t['count']} scene liên tục từ 1")
        if len({s.scene_order for s in scenes}) != len(scenes):
            raise ValueError('scene_order không được trùng')
        if 'durations' in t and [s.duration_sec for s in scenes] != t['durations']:
            raise ValueError(f"thời lượng phải là {t['durations']}")
        if 'roles' in t and [s.scene_role for s in scenes] != t['roles']:
            raise ValueError(f"scene_role sai thứ tự role của target {self.pipeline_target}")
        return self


def needs_verification(claim_type: str, risk_level: str) -> bool:
    return claim_type not in EXEMPT_TYPES or risk_level in ('high', 'critical')


def fact_verification_status(claims: list[dict]) -> FactVerification:
    """claims: các claim mà scene tham chiếu, mỗi phần tử có claim_type, risk_level, fact_status."""
    req = [c for c in claims if needs_verification(c['claim_type'], c['risk_level'])]
    if any(c['fact_status'] in ('rejected', 'conflicting') for c in req):
        return 'FAILED'
    if any(c['fact_status'] == 'unverified' for c in req):
        return 'PENDING'
    if any(c['fact_status'] == 'limited' for c in req):
        return 'HUMAN_REVIEW'
    return 'VERIFIED' if req else 'NOT_REQUIRED'


def merge_policy(statuses: list[str]) -> PolicyStatusSheet:
    mapped = [POLICY_MAP[s] for s in statuses] or ['PENDING']
    return min(mapped, key=POLICY_ORDER.index)


def approval_signature(secret: str, job: dict) -> str:
    msg = '|'.join(job[k] for k in ('sicb_job_id', 'video_id', 'payload_hash', 'approved_by', 'approved_at'))
    return hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest()


def dispatch_check(job: dict, confidence_threshold: float, secret: str,
                   renderer_row_status: str | None) -> tuple[bool, list[str]]:
    """job: bản ghi render_jobs từ Neon (nguồn sự thật). Không đọc gì từ Sheets ngoài định danh.
    Trả (allowed, reason_codes); reason_codes thuộc contract-rules.yaml › dispatch_reason_codes."""
    why = []
    if job['human_approval'] != 'APPROVED': why.append('APPROVAL_MISSING_OR_NOT_APPROVED')
    elif not hmac.compare_digest(job['approval_signature'], approval_signature(secret, job)):
        why.append('HASH_OR_SIGNATURE_MISMATCH')
    if job['evidence_confidence'] < confidence_threshold: why.append('CONFIDENCE_BELOW_THRESHOLD')
    if job['fact_verification_status'] not in ('VERIFIED', 'NOT_REQUIRED'): why.append('FACT_STATUS_NOT_ALLOWED')
    if job['policy_status'] != 'PASS': why.append('POLICY_STATUS_NOT_PASS')
    if job['scene_validation_status'] != 'PASS': why.append('SCENE_VALIDATION_NOT_PASS')
    if job['pipeline_target'] not in TARGETS: why.append('TARGET_INVALID')
    elif CHANNEL_TARGETS.get(job['channel_id']) != job['pipeline_target']: why.append('CHANNEL_TARGET_MISMATCH')
    if renderer_row_status in ('PROCESSING', 'SUCCESS'): why.append('RENDERER_ROW_LOCKED')
    if job['dispatch_status'] == 'DISPATCHED': why.append('JOB_ALREADY_DISPATCHED')
    return (not why, why)
```

Pydantic trên khớp `contracts/contract-rules.yaml`; bộ test tham chiếu nằm ở `tests/contracts/`.

Các ràng buộc cần test thêm ở tầng service (không biểu diễn được trong model): `opportunity_score` khớp `compute_opportunity_score` với trọng số của `weights_version` đã lưu; `evidence_confidence` không nằm trong weighted sum; `gate_results` luôn đủ khóa `G1`…`G6`; brief `status` khớp `scoring.tier` theo mục 7.4 (confidence < 50 không có brief).

## Phụ lục F — Nhật ký thay đổi so với bản 1.0-revised-draft

**Sửa lỗi và lỗ hổng**

1. Thêm review claim thủ công có audit ở Phase 1 (mục 9.4, endpoint `claims/{id}/review`, bảng `claim_reviews`, Workflow F). Trước đó mọi claim sức khỏe đều kẹt ở `unverified` nên không brief nào qua được acceptance test 1.
2. Làm rõ G1: confidence 50–69 tạo brief `needs_evidence`; dưới 50 không tạo brief, chỉ lưu candidate.
3. Đổi `N_target` từ 3 → 5 để chỉ số `independence` không bão hòa tại ngưỡng G2; giải thích quan hệ giữa hai tham số.
4. Sửa tham chiếu sai "mục 14" → "mục 16" ở đầu tài liệu.
5. Thêm quy tắc dự phòng khi `author_hash` null (`aggregation_basis`), kèm giới hạn Demand/Emotional Intensity.
6. Thêm claim type `financial_investment`, `market_data`, mức rủi ro mặc định theo loại và `claim_type_policies` theo channel (cho `radar`).
7. Định nghĩa cách tính Opportunity Score khi có chỉ số `null` (chuẩn hóa lại trọng số, `missing_metrics`, tier tối đa `standard` khi thiếu từ 2 chỉ số).
8. Brief `emerging_hypothesis`: tier tối đa `standard`, bắt buộc có experiment.
9. Điều chỉnh ước lượng Phase 1 từ 7–10 lên 12–18 ngày làm việc và đề xuất chia mốc 1a/1b.

**Sửa ở Phụ lục D–E (DDL/Pydantic)**

10. Thống nhất tên: `reliability` → `reliability_score`; `final_score` → `opportunity_score`.
11. Thêm `CREATE EXTENSION pg_trgm` và GIN index cho `topics.fingerprint` (trước đó dùng `pg_trgm` nhưng không có trong DDL).
12. `topic_signals`, `claim_evidence`: `ON DELETE CASCADE` → `RESTRICT` để khớp nguyên tắc không xóa provenance.
13. Thêm CHECK cho `tier`, `briefs.status`, `topics.state`, `jobs.type`, `claim_type`, `verification_status`, `webhook_deliveries.status`; thêm ràng buộc DB cho claim high/critical và `enabled` chỉ khi `tos_review_status='approved'`.
14. Làm rõ `verification_status` là trạng thái quy trình review, khác `fact_status`.
15. Thêm bảng `claim_reviews`, `llm_usage`; thêm cột `missing_metrics`, `reliability_reviewed_at`.
16. Pydantic: bổ sung trường thiếu (`pain_point`, `emotional_trigger`, `engagement_velocity`, `aggregation_basis`, trường review của `Claim`); chuyển các block của Brief từ `dict` sang model có kiểu; thêm validator liên trường và hàm `compute_opportunity_score`; dùng `Field(default_factory=list)` thay cho `= []`.
17. Thêm `market_signal_confidence` = `sub_scores.evidence_confidence` (cùng một giá trị, hai tên) vào validator.

**Chưa kiểm chứng trong bản này**: quota và chính sách YouTube, trạng thái Google Trends API, giới hạn NCBI (Phụ lục B). Cần đối chiếu với trang chính thức trước khi bật production.

## Phụ lục G — Nhật ký thay đổi v1.1 so với bản FINAL và repo starter v1.0.0

1. Gộp spec FINAL vào `docs/TECHNICAL_SPEC.md`; Neon thay "PostgreSQL trên VPS" trong thân tài liệu (bản starter chỉ vá bằng mục 15 ở cuối); bỏ NocoDB.
2. Đổi số mục: Roadmap là mục 15 duy nhất; kiến trúc lưu trữ/bridge chuyển thành **mục 17**. Số Phase thống nhất với `IMPLEMENTATION_ROADMAP.md` (số Phase trong Phụ lục C và F là số của các bản cũ; trong thân tài liệu, review claim thủ công = Phase 2, Comment Miner và fact retrieval tự động = Phase 6).
3. Chốt "ai tạo scene": WF2.5. Bổ sung luồng, endpoint, validator và quy tắc `Claim_IDs` (mục 17.2); làm rõ `target_duration_sec` suy từ target.
4. Chốt duyệt hai bước, chỉ có hiệu lực qua SICB; Sheets chỉ là bề mặt yêu cầu. Thêm `dispatch-check`, `Payload_Hash`, `Approval_Signature` để chặn tự duyệt bằng sửa ô (17.3–17.4).
5. Ánh xạ enum chữ thường ↔ chữ hoa và quy tắc `VERIFIED`/`NOT_REQUIRED`/`HUMAN_REVIEW`; `limited` không đủ để dispatch (17.4).
6. Thay "một writer mỗi job" bằng quyền sở hữu theo cột (17.5); thêm reconcile và quy tắc Neon thắng (17.6).
7. Worker hướng sự kiện cho Neon scale-to-zero; roles tối thiểu; sao lưu `pg_dump`; branch staging (17.8).
8. DDL D.2 (`render_jobs`, `render_scenes`, `render_approvals`, `dispatch_checks`, `render_events`) và Pydantic E.2 (`SceneBatch`, `fact_verification_status`, `dispatch_check`), đã chạy thử.
9. Contracts v1.1: schema outbox/scene/event siết (`additionalProperties:false`, trường bắt buộc, điều kiện theo target/asset), `contract-rules.yaml`, tab review, ví dụ và 22 test.
10. Thêm câu hỏi mở 11–14 (mẫu scene thật, cột Thumbnail, giới hạn gói Neon, danh tính người duyệt).

## Phụ lục H — Nhật ký thay đổi v1.1.1 so với v1.1.0

1. **Ba target, ba channel (ADR-006).** Thêm target `vua_nam` (4 cảnh, `hook/mechanism/evidence/takeaway`, `6/8/8/6` giây) và channel `reviewhub` bên cạnh `vua_nam` và `radar`. Ánh xạ 1-1 ở `contract-rules.yaml › channel_targets`; thêm lý do `CHANNEL_TARGET_MISMATCH`. Sửa lỗi v1.1.0: kênh `vua_nam` bị gắn với target `review_hub` (5 cảnh). Số liệu `vua_nam` ghi theo file bàn giao ở bản 1.1.1; đã đối chiếu với policy-guard ở bản 1.1.2 (Phụ lục I).
2. **Sửa mục 3 của Phụ lục G.** "Ai tạo scene" **không** còn chốt là WF2.5: WF2.5 chỉ sinh góc sáng tạo/Director Brief, không sinh scene, và file không tìm thấy. Chốt thay: SICB không sinh scene và mở cổng nhận scene trung lập; workflow tạo scene là OQ-02 (ADR-001).
3. **Mã `OQ-xx` là nguồn duy nhất** cho câu hỏi mở (`OPEN_DECISIONS.md`); mục 16 chỉ trỏ tới. Số thứ tự cũ (14 mục ở mục 16, 12 mục ở `OPEN_DECISIONS.md`) lệch nhau và đã bỏ.
4. **Audit duyệt hợp nhất (ADR-007).** `approval_audit_log` thay `brief_status_history` và `render_approvals`; `reason` bắt buộc; ghi cả yêu cầu bị từ chối; hệ thống không thể duyệt. `claim_reviews` giữ bằng chứng và trỏ về `audit_id`.
5. **Reconciliation worker (mục 17.6.1, ADR-008, DDL D.3).** Đối soát ba chiều Neon/Sheets/renderer, bảng quy tắc sửa, `reconciliation_runs`, `reconciliation_findings`.
6. **Contract bổ sung:** JSON Schema cho hàng `SICB_REVIEW_BRIEFS`, `SICB_REVIEW_CLAIMS`, Editorial Brief, `SceneBatch`, phản hồi `dispatch-check`, snapshot policy-guard; `dispatch_check` trả mã lý do chuẩn hóa.
7. **Công cụ kiểm repo:** `tools/validate_repo.py` (link nội bộ, `OQ-xx`, nhất quán target) sinh `VALIDATION_REPORT.md` và `UNRESOLVED_REPORT.md`; `tools/check_policy_guard_drift.py`.
8. **Tách logic tham chiếu khỏi test:** `contracts/reference/` (không phải mã ứng dụng); tests chỉ gọi.
9. Lưu trữ bản cũ ở `docs/archive/v1.0.0/` và `docs/archive/v1.1.0-condensed-draft/`.

## Phụ lục I — Nhật ký thay đổi v1.1.2 so với v1.1.1

1. **Đối chiếu với `flowbridge-policy-guard` (OQ-19 đóng).** Đọc `flowbridge-skills@016b341` (policy-guard SKILL v3.13.1): `vua_nam` = 4 cảnh `6/8/8/6` giây, stages `HOOK, MECHANISM, EVIDENCE, TAKEAWAY`; `reviewhub` (bí danh `tiktok-shop-affiliate`) = 5 cảnh `4/6/6/4/4`, stages `HOOK, PRODUCT_INTRO, SOCIAL_PROOF, PRICE, CTA`; `radar` = 8 role đúng thứ tự `contract-rules.yaml`, không cố định giây. Số liệu bản 1.1.1 về `vua_nam` và `radar` đúng.
2. **Review Hub có `role_order`.** Trước đây `Scene_Role` của `review_hub` để tự do (`s1..s5` trong ví dụ); nay theo stages của policy-guard. Việc renderer Review Hub có dùng đúng tên này không vẫn là OQ-10.
3. **Số chữ mỗi cảnh vào hợp đồng.** `voiceover_words` cho ba target, lấy từ công thức của gatekeeper; được so trong `policy_guard_sync`. SICB **chưa** ép số chữ khi validate scene (gatekeeper của producer đã kiểm); nếu muốn ép, cần chốt cách đếm chữ (tách theo khoảng trắng và gạch nối) làm OQ mới.
4. **Công cụ:** `tools/export_policy_guard_snapshot.py` tạo snapshot từ bản checkout flowbridge-skills; snapshot lưu ở `contracts/policy-guard-snapshots/`; `policy_guard_sync.status = IN_SYNC`.
5. Hồ sơ `conam_review` và `healing_podcast` có trong policy-guard nhưng ngoài phạm vi SICB (`out_of_scope_profiles`).

## Phụ lục J — Nhật ký thay đổi v1.2 so với v1.1.2
1. Thêm mục 18 (tự động theo rủi ro), `claim_intent`, `auto_policy_version`; test 20–24.
2. Sửa 0.3, 9.3, 9.4, 10.1, 17.2, 17.3, test 18. Mặc định `auto_approve=false`.
3. Thêm mục 19 (bảng bằng chứng), `claim_checks`, `literature_search_runs`.
4. Chưa đưa vào: bài web, evergreen/trend.
