# new_sets/setNNN.py 의 세트를 검증 fixture(verify)와 마이그레이션에 반영한다. 시드 파일은 쓰지 않는다 (docs/specs/spec_seed_snapshot.md). 사용: python3 emit_new_sets.py 505 506 ...
import importlib.util, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gen_pilot_sets as g
sys.path.insert(0, os.path.join(HERE, 'new_sets'))
import review_fixes
# 모드: 기본 = 새 세트(마이그레이션이 이미 있으면 멈춤), --rewrite = 아직 푸시 전인 세트를 다시 씀, --sync=이름 = 배포된 세트의 변경을 새 마이그레이션으로
REWRITE = '--rewrite' in sys.argv  # 아직 푸시하지 않은 세트의 verify·마이그레이션·로컬 DB 를 다시 쓴다
SYNC = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--sync=')), None)
unknown = [a for a in sys.argv[1:] if a.startswith('--') and a != '--rewrite' and not a.startswith('--sync=')]
if unknown:
    sys.exit(f'알 수 없는 옵션: {" ".join(unknown)} (동기화는 --sync=YYYY-MM-DD_설명.sql 처럼 = 로 붙여 씁니다)')
if SYNC == '':
    sys.exit('--sync= 뒤에 마이그레이션 이름을 적어 주세요 (예: --sync=2026-11-24_sync_gap_quests.sql).')  # 배포된 세트의 내용 변경을 서버에 보낼 마이그레이션 파일 이름 (예: --sync=2026-11-22_sync_gap_quests.sql)
SYNCED = []
ROOT = g.ROOT
NUMS = list(dict.fromkeys(a for a in sys.argv[1:] if not a.startswith('--')))  # 같은 번호를 두 번 주면 하나로
MIGS = {n: f'2026-11-19_gap_set{n}.sql' for n in NUMS}
if not NUMS:
    sys.exit('세트 번호를 하나 이상 적어 주세요 (예: python3 emit_new_sets.py --sync=2026-11-24_sync_gap_quests.sql 557)')
def new_migration_path(name):
    """--sync 출력: 마이그레이션 디렉터리 바로 아래의 새 이름만 허락한다 (경로 구분자·날짜 없는 이름·세트 생성용 이름·이미 있거나 Git 이 아는 이름 거부)."""
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}_[A-Za-z0-9_.-]+\.sql', name) or '..' in name:
        sys.exit(f'마이그레이션 이름은 YYYY-MM-DD_설명.sql 형식이어야 합니다 (경로 없이): {name}')
    if re.search(r'_gap_(pilot_)?set\d+\.sql$', name):
        sys.exit(f'{name} 는 세트를 만드는 마이그레이션 이름입니다. 동기화에는 다른 이름을 쓰세요.')
    if g.tracked(name):
        sys.exit(f'{name} 가 이미 있습니다(작업 트리나 Git). 적용된 마이그레이션은 다시 실행되지 않으므로 새 이름을 쓰세요.')
    return os.path.join(ROOT, 'backend/db/migrations', name)
# 쓰기 전에 모든 세트를 먼저 검사한다 (일부만 쓰고 멈추지 않게)
sync_path = new_migration_path(SYNC) if SYNC is not None else None
if REWRITE and not SYNC:
    done = [m for m in MIGS.values() if g.pushed(m)]
    if done:
        sys.exit(f'이미 푸시된 세트: {", ".join(done)}. 같은 이름을 고쳐도 서버는 다시 실행하지 않으니 --sync=YYYY-MM-DD_설명.sql 로 새 마이그레이션을 만드세요.')
if not REWRITE and not SYNC:
    g.ensure_new(MIGS.values(), '푸시 전 세트는 --rewrite, 배포된 세트는 --sync=새이름.sql 을 쓰세요.')
for n in NUMS:
    p = os.path.join(HERE, 'new_sets', f'set{n}.py')
    spec = importlib.util.spec_from_file_location(f'set{n}', p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    review_fixes.apply(m.b)
    SYNCED.append(m.b)
    mig = MIGS[n]
    rows, answers = g.rows_of(m.b)
    if SYNC:
        # 배포된 세트: 세트의 원래 마이그레이션은 서버가 다시 실행하지 않으므로 건드리지 않는다. fixture 와 동기화 마이그레이션만 쓴다
        json.dump(dict(setId=m.b.sid, answers=answers), open(f'{g.ROOT}/backend/verify/set{n}.json', 'w'), ensure_ascii=False, indent=2)
    elif REWRITE:  # 푸시 여부는 위에서 모두 검사했다
        json.dump(dict(setId=m.b.sid, answers=answers), open(f'{g.ROOT}/backend/verify/set{n}.json', 'w'), ensure_ascii=False, indent=2)
        open(f'{g.ROOT}/backend/db/migrations/{mig}', 'w').write(g.mig_sql(m.b, rows))
        g.preview(m.b)
    else:
        g.emit(m.b, mig)
if SYNC:
    open(sync_path, 'w').write(g.sync_sql(SYNCED))
    print('sync migration', SYNC, len(SYNCED))
