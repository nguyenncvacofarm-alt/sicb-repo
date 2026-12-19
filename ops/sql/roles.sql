-- SICB — roles và quyền tối thiểu trên Neon
-- Chạy bằng role neondb_owner, qua chuỗi DIRECT (không dùng -pooler).
-- Thử trên branch staging trước; KHÔNG chạy trên production trong Phase 0.
--
-- Cách chạy (sinh mật khẩu vào biến shell trước để còn lưu lại, không ghi vào file, không commit):
--   APP_PW="$(openssl rand -hex 24)"; RO_PW="$(openssl rand -hex 24)"
--   psql "$DATABASE_URL_DIRECT" -v app_pw="$APP_PW" -v ro_pw="$RO_PW" -f sicb_roles.sql
--   # lưu APP_PW / RO_PW vào secret manager hoặc .env (ngoài git), rồi xóa khỏi shell history
-- Chuỗi kết nối runtime sẽ có dạng:
--   postgresql+psycopg://sicb_app:<APP_PW>@<host-pooler>/neondb?sslmode=require
--
-- Phần 1 chạy một lần. Phần 2 (append-only) chạy lại sau MỖI migration Alembic,
-- hoặc đưa vào chính migration bằng op.execute().

-- ============ PHẦN 1: ROLES ============

SELECT format('CREATE ROLE sicb_app LOGIN PASSWORD %L', :'app_pw')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sicb_app') \gexec

SELECT format('CREATE ROLE sicb_readonly LOGIN PASSWORD %L', :'ro_pw')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'sicb_readonly') \gexec

GRANT CONNECT ON DATABASE neondb TO sicb_app, sicb_readonly;
GRANT USAGE ON SCHEMA public TO sicb_app, sicb_readonly;

-- Role runtime không được tạo/sửa schema
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE CREATE ON SCHEMA public FROM sicb_app, sicb_readonly;

-- Bảng/sequence do neondb_owner (Alembic) tạo sau này tự cấp quyền cho các role
ALTER DEFAULT PRIVILEGES FOR ROLE neondb_owner IN SCHEMA public
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO sicb_app;
ALTER DEFAULT PRIVILEGES FOR ROLE neondb_owner IN SCHEMA public
  GRANT USAGE, SELECT ON SEQUENCES TO sicb_app;
ALTER DEFAULT PRIVILEGES FOR ROLE neondb_owner IN SCHEMA public
  GRANT SELECT ON TABLES TO sicb_readonly;

-- Cấp cho bảng ĐÃ tồn tại (nếu chạy file sau khi migration đã chạy)
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO sicb_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO sicb_app;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO sicb_readonly;

-- ============ PHẦN 2: APPEND-ONLY (chạy lại sau mỗi migration) ============
-- Spec: weights_versions, scoring_runs, claim_reviews, approval_audit_log
-- chỉ INSERT. Thêm llm_usage, feedback_metrics vì đây là bản ghi sự kiện.
-- Đối chiếu mục 4.4 của TECHNICAL_SPEC.md và bổ sung nếu spec thêm bảng bất biến.

DO $$
DECLARE
  t text;
  append_only text[] := ARRAY[
    'weights_versions', 'scoring_runs', 'claim_reviews',
    'approval_audit_log', 'llm_usage', 'feedback_metrics',
    'dispatch_checks', 'render_events'
  ];
BEGIN
  FOREACH t IN ARRAY append_only LOOP
    IF to_regclass('public.' || t) IS NOT NULL THEN
      EXECUTE format('REVOKE UPDATE, DELETE, TRUNCATE ON public.%I FROM sicb_app', t);
    ELSE
      RAISE NOTICE 'Bảng % chưa tồn tại, bỏ qua', t;
    END IF;
  END LOOP;
END $$;

-- ============ KIỂM TRA SAU KHI CHẠY ============
-- Kết nối bằng sicb_app rồi thử (phải lỗi permission denied):
--   UPDATE scoring_runs SET tier = 'priority';
--   DELETE FROM claim_reviews;
-- Xem quyền thực tế:
--   SELECT table_name, privilege_type FROM information_schema.role_table_grants
--   WHERE grantee = 'sicb_app' AND table_schema = 'public' ORDER BY 1, 2;
