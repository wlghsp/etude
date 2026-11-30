# 생성기의 "이걸 배우면" 한 줄 SQL (docs/specs/spec_set_use_case.md 수용 조건 5). 실행: python3 scripts/content-gen/test_use_case_sql.py
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from gen_pilot_sets import USE_CASE_SQL


class B:
    pass


b = B()
assert USE_CASE_SQL(b, 900) == '', '문구가 없으면 아무것도 넣지 않는다'
b.use_case = "접속이 안 될 때 원인을 가려낼 수 있어요. 'x' 포함"
sql = USE_CASE_SQL(b, 900)
assert 'ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL' in sql, sql
assert "UPDATE quest_set SET use_case = '접속이 안 될 때 원인을 가려낼 수 있어요. ''x'' 포함' WHERE id = 900;" in sql, sql
print('ok')
