#!/usr/bin/env python3
"""Thử DDL của TECHNICAL_SPEC Phụ lục D trên một Postgres CỤC BỘ tạm (pgserver), không phải Neon.
Kiểm: DDL chạy được, chạy lại lần hai không lỗi (idempotent), các ràng buộc của approval_audit_log chặn/cho đúng.
Giới hạn: bản pgserver không có extension pg_trgm nên bỏ `CREATE EXTENSION pg_trgm` và index gin_trgm (kiểm trên Neon staging, OQ-01).
Không chạy ops/sql/roles.sql (cần psql meta-command). Công cụ kiểm repo, không phải mã ứng dụng.
Cài: pip install -r requirements-ddl-check.txt   Chạy từ thư mục gốc repo: python tools/ddl_smoke_test.py
"""
import re,pathlib,tempfile,json
import pgserver, psycopg2
t=pathlib.Path('docs/TECHNICAL_SPEC.md').read_text(encoding='utf-8')
a=t.index('## Phụ lục D'); b=t.index('## Phụ lục E')
blocks=re.findall(r'```sql\n(.*?)```',t[a:b],re.S)
# bản pgserver không có pg_trgm: bỏ extension và index gin_trgm (ghi rõ trong báo cáo)
skipped=[]
def strip(blk):
    blk,n1=re.subn(r'CREATE EXTENSION IF NOT EXISTS pg_trgm;\n','',blk)
    stmts=[s for s in re.split(r';\s*\n',blk)]
    keep=[]
    for s in stmts:
        if 'gin_trgm_ops' in s: skipped.append(s.strip().split('\n')[0][:80]); continue
        keep.append(s)
    return ';\n'.join(keep)
srv=pgserver.get_server(tempfile.mkdtemp(),cleanup_mode='delete')
conn=psycopg2.connect(srv.get_uri()); conn.autocommit=True; cur=conn.cursor()
res={"blocks":[], "constraints":[]}
ok=True
for i,blk in enumerate(blocks,1):
    try:
        cur.execute(strip(blk)); res["blocks"].append((i,"OK"))
    except Exception as e:
        ok=False; res["blocks"].append((i,"FAIL: "+str(e).strip().split('\n')[0]))
print("blocks:",res["blocks"]); print("bỏ qua do thiếu pg_trgm:",skipped)
cur.execute("select count(*) from information_schema.tables where table_schema='public'"); print("số bảng tạo được:",cur.fetchone()[0])
cur.execute("select table_name from information_schema.tables where table_schema='public' order by 1"); names=[r[0] for r in cur.fetchall()]
print("có approval_audit_log/reconciliation_*:", all(x in names for x in ['approval_audit_log','reconciliation_runs','reconciliation_findings']), "| còn brief_status_history/render_approvals:", any(x in names for x in ['brief_status_history','render_approvals']))
# chạy lại lần 2 để kiểm tính idempotent (IF NOT EXISTS)
try:
    for blk in blocks: cur.execute(strip(blk))
    print("chạy lại lần 2: OK (idempotent)")
except Exception as e: ok=False; print("chạy lại lần 2 FAIL",e)
def attempt(name,sql,expect):
    global ok
    try: cur.execute(sql); got=True
    except Exception as e: got=False; msg=str(e).strip().split('\n')[0]
    good = got==expect
    ok &= good
    print(("OK  " if good else "BAD "),name,"-> chấp nhận" if got else "-> bị chặn")
ins="insert into approval_audit_log(entity_type,entity_id,step,action,{x}actor,actor_source,reason{y}) values {v}"
A=[("reason rỗng bị chặn","('brief','B1','brief_approval','approve','u','api','  ')",False,"",""),
 ("hệ thống không thể duyệt","('brief','B1','brief_approval','approve','system','system','auto')",False,"",""),
 ("entity/step lệch bị chặn","('brief','B1','render_approval','approve','u','api','ok')",False,"",""),
 ("approve_render thiếu chữ ký bị chặn","('render_job','J1','render_approval','approve_render','u','api','ok')",False,"",""),
 ("brief approve hợp lệ","('brief','B1','brief_approval','approve','u','api','đủ bằng chứng','R1')",True,"",",request_ref"),
 ("trùng request_ref bị chặn","('brief','B1','brief_approval','reject','u','api','x','R1')",False,"",",request_ref"),
 ("system expire hợp lệ","('brief','B3','brief_approval','expire','system','system','quá expires_at')",True,"",""),
 ("denied thiếu mã lỗi bị chặn","('brief','B1','brief_approval','approve','denied','u','sheets_request','thiếu claim')",False,"outcome,",""),
 ("denied có mã lỗi hợp lệ","('brief','B2','brief_approval','approve','denied','[\"G3\"]','u','sheets_request','gate G3 chưa đạt')",True,"outcome,",""),
 ("hệ thống duyệt được khi có phiên bản luật","('brief','B4','brief_approval','approve','v1','system','system','lane1')",True,"auto_policy_version,",""),
]
for name,v,exp,x,y in A:
    sql=ins.format(x=x,y=y,v=v)
    if 'mã lỗi hợp lệ' in name: sql=sql.replace("outcome,actor,","outcome,denial_codes,actor,")
    attempt(name,sql,exp)
# roles.sql
print("ALL_OK" if ok else "HAS_FAILURES")
