# new_sets/setNNN.py 의 세트를 검증 fixture(verify)와 마이그레이션에 반영한다. 시드 파일은 쓰지 않는다 (docs/specs/spec_seed_snapshot.md). 사용: python3 emit_new_sets.py 505 506 ...
import importlib.util, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_pilot_sets as g
sys.path.insert(0, os.path.join(HERE, 'new_sets'))
import review_fixes
REWRITE = '--rewrite' in sys.argv  # 이미 반영한 세트의 verify·마이그레이션·로컬 DB 를 다시 쓴다
SYNC = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--sync=')), None)  # 배포된 세트의 내용 변경을 서버에 보낼 마이그레이션 파일 이름 (예: --sync=2026-11-22_sync_gap_quests.sql)
SYNCED = []
ROOT = g.ROOT
def new_migration_path(name):
    """마이그레이션 디렉터리 바로 아래의 새 .sql 파일 경로만 허락한다 (경로 구분자·기존 파일·날짜 없는 이름 거부)."""
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}_[A-Za-z0-9_.-]+\.sql', name) or '..' in name:
        sys.exit(f'마이그레이션 이름은 YYYY-MM-DD_설명.sql 형식이어야 합니다 (경로 없이): {name}')
    path = os.path.join(ROOT, 'backend/db/migrations', name)
    if os.path.exists(path):
        sys.exit(f'{name} 가 이미 있습니다. 적용된 마이그레이션은 다시 실행되지 않으므로 새 이름을 쓰세요 (배포 전이면 그 파일을 지운 뒤 다시 만듭니다).')
    return path
sync_path = new_migration_path(SYNC) if SYNC else None  # 세트를 읽기 전에 이름부터 검사한다
for n in [a for a in sys.argv[1:] if not a.startswith('--')]:
    p = os.path.join(HERE, 'new_sets', f'set{n}.py')
    spec = importlib.util.spec_from_file_location(f'set{n}', p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    review_fixes.apply(m.b)
    SYNCED.append(m.b)
    if REWRITE:
        rows, answers = g.rows_of(m.b)
        import json
        json.dump(dict(setId=m.b.sid, answers=answers), open(f'{g.ROOT}/backend/verify/set{n}.json', 'w'), ensure_ascii=False, indent=2)
        open(f'{g.ROOT}/backend/db/migrations/2026-11-19_gap_set{n}.sql', 'w').write(g.mig_sql(m.b, rows))
        g.preview(m.b)
    else:
        g.emit(m.b, f'2026-11-19_gap_set{n}.sql')
if SYNC:
    open(sync_path, 'w').write(g.sync_sql(SYNCED))
    print('sync migration', SYNC, len(SYNCED))
