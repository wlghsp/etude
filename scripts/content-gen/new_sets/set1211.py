import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1211: Elasticsearch 단원 153(운영) 실습 — 스냅샷 저장소 등록·스냅샷 고르기·이름 바꿔 복원, 인덱스 템플릿 우선순위, alias 전환, 하루 데이터량으로 샤드 수 정하기.
#   단원 끝(1115 뒤)에 둔다.
# 근거: 2026-12-15 미들웨어 나누기(docs/specs/spec_middleware_split.md) 뒤 Elasticsearch 분야 실습 비율 29%.
#   백로그 gap_middleware.md E1("스냅샷 저장소 등록 / 스냅샷 생성·목록 / 복원 / 인덱스 템플릿·alias") 과 3차 후보 "ES 용량 산정(일 데이터량 → 샤드 수)".
# 샌드박스 linux: Elasticsearch 는 없다. 응답·설정과 같은 꼴의 파일을 읽고 요청 본문(JSON)을 만든다(1019·1115 와 같은 방식).
#   값은 setup 마다 무작위이고 기대값은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 71(ILM 퀴즈: rollover·정책과 템플릿의 차이·삭제 단위), 1019(ILM ERROR·보관 기간·복제 포함 디스크 계산·50gb 넘는 샤드 찾기),
#   76(순차 재시작·리밸런싱 퀴즈), 1115(_bulk·slowlog·힙·매핑 폭발·thread_pool), 88:4(ILM 정책 빈칸), 113(미할당·워터마크·읽기 전용·삭제 명령).
#   스냅샷·복원·템플릿 우선순위·alias 는 분야 전체에 없었다. 용량은 1019:3(보관 기간 디스크)·1019:4(이미 큰 샤드)와 달리 "새 인덱스의 primary 샤드 수"를 정한다.

E = "/srv/es"
GEN = r'''import json, random, os
r = random.Random()
D = '/srv/es'; H = '/var/tmp'
os.makedirs(D, exist_ok=True)
def w(p, s):
    open(p, 'w').write(s)

# 1. 저장소 등록
root = r.choice(['/mnt/es-backup', '/data/snapshots', '/backup/elasticsearch', '/srv/es-snapshots'])
wrong = r.choice(['/var/backups/es/nightly', '/home/elastic/snapshots/nightly', '/tmp/es-nightly'])
w(f'{D}/elasticsearch.yml', f"""cluster.name: logs
node.name: es-master-1
path.data: /var/lib/elasticsearch
path.logs: /var/log/elasticsearch
#path.repo: ["/var/backups/es"]
path.repo: ["{root}"]
network.host: 0.0.0.0
discovery.seed_hosts: ["es-master-1", "es-master-2", "es-master-3"]
""")
w(f'{D}/repo_request.txt', 'PUT _snapshot/nightly\n' + json.dumps({"type": "fs", "settings": {"location": wrong}}, indent=2) + '\n')
msg = f"[nightly] location [{wrong}] doesn't match any of the locations specified by path.repo"
w(f'{D}/repo_error.json', json.dumps({"error": {"root_cause": [{"type": "repository_exception", "reason": msg}], "type": "repository_exception", "reason": msg}, "status": 500}, indent=2) + '\n')
w(f'{H}/.lab_root', root + '\n')

# 2~3. 스냅샷 목록과 복원
idx = 'orders-2026.12'
others = ['customers', 'payments-2026.12', 'logs-app-2026.12.08', 'products']
while True:
    days = sorted(r.sample(range(1, 14), 6))
    dele = days[-2] + 1
    if days[-1] > dele: break
snaps = []
kinds = ['ok'] * 6
kinds[-1] = 'after'
ans_i = r.choice([1, 2])
kinds[ans_i] = 'ok'
for k in range(ans_i + 1, 5):
    kinds[k] = r.choice(['partial', 'failed'])
if all(k == 'ok' for k in kinds[ans_i + 1:5]):
    kinds[4] = 'partial'
for i, (dd, kd) in enumerate(zip(days, kinds)):
    st = f'2026-12-{dd:02d}T01:00:{r.randint(10, 59):02d}.{r.randint(100, 999)}Z'
    en = f'2026-12-{dd:02d}T01:{r.randint(5, 40):02d}:{r.randint(10, 59):02d}.{r.randint(100, 999)}Z'
    ind = others[:] + [idx]
    r.shuffle(ind)
    s = {"snapshot": f"nightly-2026.12.{dd:02d}", "uuid": ''.join(r.choice('abcdefghijklmnopqrstuvwxyzABCDEFGHIJ0123456789_-') for _ in range(22)),
         "repository": "nightly", "version": "8.11.1", "indices": ind, "include_global_state": True,
         "state": {"partial": "PARTIAL", "failed": "FAILED"}.get(kd, "SUCCESS"), "start_time": st, "end_time": en,
         "shards": {"total": 12, "failed": 3 if kd in ('partial', 'failed') else 0, "successful": 9 if kd in ('partial', 'failed') else 12}}
    if kd == 'failed':
        s["shards"] = {"total": 12, "failed": 12, "successful": 0}; s["failures"] = [{"index": idx, "shard_id": 0, "reason": "IOException[No space left on device]", "status": "INTERNAL_SERVER_ERROR"}]
    if kd == 'partial':
        s["failures"] = [{"index": idx, "shard_id": r.randint(0, 2), "reason": "IndexShardSnapshotFailedException[primary shard is not allocated]", "node_id": "aH3kQ0tRS1mPq9Zx7c2LwA", "status": "INTERNAL_SERVER_ERROR"}]
    snaps.append(s)
w(f'{D}/snapshots.json', json.dumps({"snapshots": snaps, "total": len(snaps), "remaining": 0}, indent=2) + '\n')
w(f'{D}/incident.txt', f"2026-12-{dele:02d} 09:12 배치 스크립트가 {idx} 인덱스를 실수로 지웠다(DELETE {idx}).\n"
  f"2026-12-{dele:02d} 09:20 앱이 같은 이름의 빈 인덱스를 다시 만들어 새 주문을 쌓고 있다. 이 인덱스는 지우거나 닫지 않는다.\n")
w(f'{H}/.lab_snap', snaps[ans_i]['snapshot'] + '\n')
w(f'{H}/.lab_idx', idx + '\n')

# 4. 인덱스 템플릿 우선순위
pats = [("logs-common", ["logs-*"]), ("logs-app", ["logs-app-*"]), ("logs-app-payment", ["logs-app-payment-*"]), ("metrics", ["metrics-*"]), ("audit", ["audit-*", "logs-audit-*"])]
while True:
    pr = r.sample(range(1, 30), 5)
    prio = {n: p * 10 for (n, _), p in zip(pats, pr)}
    news = ['logs-app-payment-2026.12.15', 'logs-app-search-2026.12.15', 'logs-audit-2026.12.15', 'logs-nginx-2026.12.15', 'metrics-node-2026.12.15', 'traces-api-2026.12.15']
    r.shuffle(news)
    def pick(x):
        best = None
        for n, ps in pats:
            if any(x.startswith(p[:-1]) for p in ps):
                if best is None or prio[n] > prio[best]: best = n
        return best or '-'
    res = [(x, pick(x)) for x in news]
    # 낮은 우선순위의 더 구체적인 템플릿이 무시되는 경우가 하나 이상 있어야 한다
    if prio['logs-common'] > prio['logs-app'] or prio['logs-common'] > prio['audit'] or prio['logs-app'] > prio['logs-app-payment']:
        if len(set(t for _, t in res)) >= 4: break
tl = []
for n, ps in pats:
    tl.append({"name": n, "index_template": {"index_patterns": ps, "template": {"settings": {"index": {"number_of_shards": str(r.choice([1, 2, 3])), "number_of_replicas": "1"}}},
               "composed_of": [], "priority": prio[n]}})
r.shuffle(tl)
w(f'{D}/index_templates.json', json.dumps({"index_templates": tl}, indent=2) + '\n')
w(f'{D}/new_indices.txt', '\n'.join(news) + '\n')
w(f'{H}/.lab_tpl', ''.join(f'{x} {t}\n' for x, t in res))

# 5. alias 전환
v = r.randint(2, 7)
cnt = r.randint(1000000, 9000000)
w(f'{D}/cat_aliases.txt', 'alias       index           filter routing.index routing.search is_write_index\n'
  + f'orders      orders-v{v}       -      -             -              -\n'
  + f'orders-all  orders-v{v-1}       -      -             -              -\n'
  + f'orders-all  orders-v{v}       -      -             -              -\n'
  + f'customers   customers-v3    -      -             -              -\n')
w(f'{D}/cat_indices.txt', 'health status index        pri rep docs.count store.size\n'
  + f'green  open   orders-v{v-1}     3   1   {cnt - r.randint(50000, 90000):>10}     {r.randint(8, 12)}.{r.randint(1, 9)}gb\n'
  + f'green  open   orders-v{v}     3   1   {cnt:>10}     {r.randint(12, 15)}.{r.randint(1, 9)}gb\n'
  + f'green  open   orders-v{v+1}     6   1   {cnt:>10}     {r.randint(12, 15)}.{r.randint(1, 9)}gb\n'
  + 'green  open   customers-v3  1   1      482113      1.1gb\n')
w(f'{H}/.lab_alias', f'orders-v{v} orders-v{v+1}\n')

# 6. 하루 데이터량 → primary 샤드 수
while True:
    gb = r.randint(120, 900); mx = r.choice([30, 40, 50]); nodes = r.choice([3, 4, 5, 6])
    need = -(-gb // mx)
    ans = -(-need // nodes) * nodes
    if ans != need and ans // nodes >= 1 and need > nodes // 2: break
w(f'{D}/plan.txt', f"""# 새 로그 클러스터 계획
하루 색인량(primary 기준, 복제 제외): {gb} GB
인덱스: 하루에 하나 (logs-app-YYYY.MM.DD)
샤드 하나의 크기 상한: {mx} GB
데이터 노드: {nodes}대
샤드 수 규칙: 데이터 노드 수의 배수로 맞춰 노드마다 고르게 나눈다
""")
w(f'{D}/logs-template.json', json.dumps({"index_patterns": ["logs-app-*"], "priority": 200,
  "template": {"settings": {"number_of_shards": 1, "number_of_replicas": 1, "refresh_interval": "30s"},
               "mappings": {"properties": {"@timestamp": {"type": "date"}, "message": {"type": "text"}, "level": {"type": "keyword"}}}}}, indent=2) + '\n')
w(f'{H}/.lab_shards', f'{ans}\n')
'''
SETUP = (f"rm -rf {E} /tmp/*.txt /tmp/*.json /var/tmp/.lab_*; mkdir -p {E}; "
         f"echo {base64.b64encode(GEN.encode()).decode()} | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc")


def same(f, h):
    """빈 줄과 줄 끝 공백을 빼고 기대값과 같은지"""
    return f'[ -s {h} ] && [ "$(sed "s/[ \\t]*$//" {f} 2>/dev/null | grep .)" = "$(grep . {h})" ]'


def py(code):
    return f"echo {base64.b64encode(code.encode()).decode()} | base64 -d | python3 - 2>/dev/null"


REPOCHK = r'''import json, sys, os
root = open('/var/tmp/.lab_root').read().strip()
d = json.load(open('/tmp/repo.json'))
loc = d['settings']['location']
p = os.path.normpath(loc if loc.startswith('/') else os.path.join(root, loc))
ok = d['type'] == 'fs' and isinstance(loc, str) and p == root + '/nightly'
sys.exit(0 if ok else 1)
'''
RESTCHK = r'''import json, re, sys
idx = open('/var/tmp/.lab_idx').read().strip()
d = json.load(open('/tmp/restore.json'))
ind = d['indices']
if isinstance(ind, list):
    ind = ','.join(ind)
repl = re.sub(r'\$(\d+)', r'\\\1', d['rename_replacement'])
new = re.sub(d['rename_pattern'], repl, idx)
ok = ind.strip() == idx and d.get('include_global_state') is False and new == 'restored-' + idx
sys.exit(0 if ok else 1)
'''
ALIASCHK = r'''import json, sys
old, new = open('/var/tmp/.lab_alias').read().split()
d = json.load(open('/tmp/aliases.json'))
acts = d['actions']
PL = {'index': 'indices', 'alias': 'aliases'}
def one(x, k):
    v = x[k] if k in x else x.get(PL[k])
    if isinstance(v, list):
        return v[0] if len(v) == 1 else None
    return v
got = sorted((list(a)[0], one(list(a.values())[0], 'index'), one(list(a.values())[0], 'alias')) for a in acts)
ok = len(acts) == 2 and all(len(a) == 1 for a in acts) and got == sorted([('remove', old, 'orders'), ('add', new, 'orders')])
sys.exit(0 if ok else 1)
'''
TPLCHK = r'''import json, sys
n = int(open('/var/tmp/.lab_shards').read())
d = json.load(open('/srv/es/logs-template.json'))
s = d['template']['settings']
ok = (int(s['number_of_shards']) == n and int(s['number_of_replicas']) == 1 and s.get('refresh_interval') == '30s'
      and d['index_patterns'] == ['logs-app-*'] and d['priority'] == 200 and len(d['template']['mappings']['properties']) == 3)
sys.exit(0 if ok else 1)
'''

b = SetBuilder(1211, 'Elasticsearch 운영 손연습: 스냅샷 저장소·복원, 인덱스 템플릿 우선순위, alias 전환, 샤드 수 정하기',
               '데이터를 지켜 내고 인덱스를 바꿔 끼우는 운영 작업을 요청 본문으로 직접 만들어 봅니다. 스냅샷 저장소를 등록하고, 복원할 스냅샷을 골라 다른 이름으로 되살리고, '
               '새 인덱스에 붙을 템플릿을 가리고, alias 를 한 번에 옮기고, 하루 데이터량으로 샤드 수를 정합니다. 이 실습 환경에는 Elasticsearch 가 없어서 응답·설정과 같은 꼴의 파일을 다룹니다.',
               'linux', 'Elasticsearch', 153, 129, '💾',
               [{"title": "Elasticsearch: Snapshot and restore", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/snapshot-restore.html"},
                {"title": "Elasticsearch: Shared file system repository", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/snapshots-filesystem-repository.html"},
                {"title": "Elasticsearch: Index templates", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/index-templates.html"},
                {"title": "Elasticsearch: Aliases", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/aliases.html"},
                {"title": "샤드 크기 정하기", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/size-your-shards.html"}], 1211)
b.use_case = '인덱스를 실수로 지웠을 때 스냅샷에서 되살리고, 새 인덱스의 설정이 왜 엉뚱한지 템플릿으로 짚고, 서비스를 멈추지 않고 인덱스를 바꿔 끼울 수 있어요.'

b.nt('스냅샷 저장소 등록 요청 고치기',
     f'공유 디스크에 스냅샷을 남기려고 `{E}/repo_request.txt` 의 요청으로 `fs` 저장소 `nightly` 를 등록했더니 `{E}/repo_error.json` 오류가 났습니다. 노드 설정은 `{E}/elasticsearch.yml` 입니다.\n\n'
     '`fs` 저장소의 `location` 은 모든 노드의 `elasticsearch.yml` 에 적힌 `path.repo` 안에 있어야 합니다. 설정은 그대로 두고, `nightly` 라는 하위 디렉터리를 쓰도록 고친 요청 본문(JSON, `PUT _snapshot/nightly` 의 본문만)을 `/tmp/repo.json` 에 쓰세요.',
     '오류 메시지가 무엇과 비교했는지 알려 줍니다. `#` 으로 시작하는 줄은 주석이라 적용되지 않습니다. 본문 꼴은 원래 요청과 같고 `location` 값만 바뀝니다.',
     f"grep '^path.repo' {E}/elasticsearch.yml\nroot=$(grep '^path.repo' {E}/elasticsearch.yml | sed 's/.*\\[\"//; s/\".*//')\n"
     "printf '{\"type\": \"fs\", \"settings\": {\"location\": \"%s/nightly\"}}\\n' \"$root\" > /tmp/repo.json\ncat /tmp/repo.json\n\n"
     "# path.repo 는 노드를 다시 시작해야 바뀐다. 마스터·데이터 노드 모두 같은 공유 디스크(NFS 등)를 같은 경로에 마운트해야 한다\n"
     "# 등록할 때 모든 노드가 그 경로에 쓸 수 있는지 확인(verify)한다. 한 노드라도 못 쓰면 repository_verification_exception 이 난다",
     SETUP,
     [chk('본문이 올바른 JSON 이고 fs 저장소의 위치가 path.repo 안의 nightly 디렉터리다', py(REPOCHK))])

b.nt('되살릴 때 쓸 스냅샷 고르기',
     f'`{E}/incident.txt` 처럼 인덱스 하나가 실수로 지워졌습니다. `{E}/snapshots.json` 은 `GET _snapshot/nightly/_all` 의 응답입니다. '
     '지워지기 전의 데이터를 되살리려 합니다. **사고 시각보다 먼저** 찍혔고, 그 인덱스를 담고 있고, 모든 샤드가 성공한(`state` 가 `SUCCESS`) 스냅샷 중 **가장 최근 것**의 이름을 `/tmp/snap.txt` 에 쓰세요.',
     '`state` 가 `PARTIAL` 이면 일부 샤드가 빠졌고 `failures` 에 어느 인덱스인지 나옵니다. 사고 뒤에 찍은 스냅샷에도 같은 이름의 인덱스가 있지만, 앱이 다시 만든 빈 인덱스입니다. 스냅샷마다 `indices` 목록과 시각(`start_time`)을 사고 시각과 견주어 보세요.',
     f"python3 - <<'EOF' > /tmp/snap.txt\nimport json\nd = json.load(open('{E}/snapshots.json'))\n"
     f"day, hm = open('{E}/incident.txt').read().split()[:2]\nt0 = day + 'T' + hm\n"
     "ok = [s for s in d['snapshots'] if s['state'] == 'SUCCESS' and 'orders-2026.12' in s['indices'] and s['start_time'] < t0]\n"
     "print(max(ok, key=lambda s: s['end_time'])['snapshot'])\nEOF\ncat /tmp/snap.txt\n\n"
     "# _cat/snapshots/nightly?v 로도 상태와 시각을 한 줄씩 볼 수 있다. PARTIAL 스냅샷에서 빠진 샤드는 복원할 수 없다\n"
     "# 스냅샷 시각과 사고 시각 사이에 들어온 문서는 스냅샷에 없다. 그 구간은 원본(로그·DB)에서 다시 넣는다",
     SETUP,
     [chk('스냅샷 이름을 하나 썼다', '[ -s /tmp/snap.txt ] && [ "$(grep -c . /tmp/snap.txt)" = 1 ]'),
      chk('고른 스냅샷이 맞다', same('/tmp/snap.txt', '/var/tmp/.lab_snap'))])

b.nt('지금 인덱스를 건드리지 않고 다른 이름으로 복원하기',
     f'`{E}/incident.txt` 처럼 같은 이름의 새 인덱스가 이미 쓰이고 있어 그대로 복원하면 충돌합니다(열린 인덱스 위에는 복원할 수 없습니다). '
     '지워진 인덱스 하나만 `restored-` 를 앞에 붙인 이름(`restored-원래이름`)으로 복원하는 `POST _snapshot/nightly/스냅샷이름/_restore` 의 본문을 `/tmp/restore.json` 에 쓰세요.\n\n'
     '- `indices`: 복원할 인덱스(그 인덱스 하나만)\n'
     '- `rename_pattern` / `rename_replacement`: 인덱스 이름에 정규식을 적용해 바꿉니다. 괄호로 잡은 부분은 바꿀 값에서 `$1` 로 씁니다. 예: `"(.+)"` 와 `"copy-$1"`\n'
     '- `include_global_state`: 클러스터 전체 설정·템플릿까지 덮어쓰지 않도록 `false`',
     '정규식은 이름 전체를 잡아도 되고 앞부분만 잡아도 됩니다. 바꾼 결과가 정확히 `restored-` + 원래 이름이 되는지 머릿속으로 한 번 적용해 보세요.',
     "cat > /tmp/restore.json <<'EOF'\n{\n  \"indices\": \"orders-2026.12\",\n  \"rename_pattern\": \"(.+)\",\n  \"rename_replacement\": \"restored-$1\",\n  \"include_global_state\": false\n}\nEOF\ncat /tmp/restore.json\n\n"
     "# 복원한 뒤 두 인덱스를 함께 검색하거나(_reindex 로 옮기거나) alias 로 묶어 앱이 볼 수 있게 한다\n"
     "# 같은 이름으로 덮어 복원하려면 그 인덱스를 먼저 닫거나 지워야 한다. 지금처럼 새 데이터가 들어오는 인덱스는 건드리지 않는다",
     SETUP,
     [chk('본문이 올바른 JSON 이고 그 인덱스 하나만 restored- 이름으로 복원하며 전역 상태를 덮지 않는다', py(RESTCHK))])

b.nt('새 인덱스에 붙을 템플릿 가리기',
     f'`{E}/index_templates.json` 은 `GET _index_template` 의 응답입니다. `{E}/new_indices.txt` 의 인덱스들이 곧 만들어집니다. '
     '인덱스 하나에는 이름이 `index_patterns` 에 맞는 템플릿 중 **`priority` 가 가장 큰 템플릿 하나만** 적용됩니다(패턴이 더 구체적인지는 따지지 않습니다).\n\n'
     '`new_indices.txt` 의 순서대로 `인덱스이름 템플릿이름` 을 한 줄씩 `/tmp/templates.txt` 에 쓰세요. 맞는 템플릿이 없으면 템플릿 이름 자리에 `-` 를 씁니다.',
     '패턴의 `*` 는 아무 글자나 몇 개든 맞습니다. 인덱스마다 맞는 템플릿을 모두 고른 뒤 priority 가 가장 큰 것을 남깁니다.',
     f"python3 - <<'EOF' > /tmp/templates.txt\nimport json, fnmatch\nts = json.load(open('{E}/index_templates.json'))['index_templates']\n"
     f"for x in open('{E}/new_indices.txt').read().split():\n"
     "    m = [t for t in ts if any(fnmatch.fnmatch(x, p) for p in t['index_template']['index_patterns'])]\n"
     "    print(x, max(m, key=lambda t: t['index_template']['priority'])['name'] if m else '-')\nEOF\ncat /tmp/templates.txt\n\n"
     "# 더 구체적인 패턴(logs-app-*)이라도 priority 가 낮으면 넓은 패턴(logs-*)에 밀려 아예 적용되지 않는다. 구체적인 템플릿에 더 큰 priority 를 준다\n"
     "# 실제로 만들기 전에 POST _index_template/_simulate_index/인덱스이름 으로 어떤 설정이 붙을지 미리 볼 수 있다",
     SETUP,
     [chk('인덱스마다 적용될 템플릿이 순서대로 맞다', same('/tmp/templates.txt', '/var/tmp/.lab_tpl'))])

b.nt('alias 를 새 인덱스로 한 번에 옮기기',
     f'앱은 인덱스 이름 대신 alias `orders` 로 검색합니다. 샤드 수를 늘린 새 인덱스로 다시 색인(reindex)을 끝냈습니다. '
     f'`{E}/cat_aliases.txt` 는 `GET _cat/aliases?v`, `{E}/cat_indices.txt` 는 `GET _cat/indices?v` 의 출력입니다.\n\n'
     '`orders` 가 가리키는 인덱스를 지금 것에서 **다시 색인한 새 버전**으로 옮기는 `POST _aliases` 본문을 `/tmp/aliases.json` 에 쓰세요. '
     '앱이 alias 가 비는 순간을 보지 않도록 **한 요청 안에** `remove` 와 `add` 동작을 함께 넣습니다. 다른 alias(`orders-all` 등)는 건드리지 않습니다.\n\n'
     '본문 꼴: `{"actions": [{"remove": {"index": "...", "alias": "..."}}, {"add": {"index": "...", "alias": "..."}}]}`',
     '`orders` alias 가 지금 어느 인덱스를 가리키는지는 aliases 출력에서, 새 인덱스는 indices 출력에서 버전 번호와 샤드 수(pri)로 찾습니다.',
     f"old=$(awk '$1 == \"orders\" {{print $2}}' {E}/cat_aliases.txt)\nnew=$(awk 'NR > 1 && $3 ~ /^orders-v/ {{print $3}}' {E}/cat_indices.txt | sort -t v -k2 -n | tail -1)\necho \"$old -> $new\"\n"
     "printf '{\"actions\": [{\"remove\": {\"index\": \"%s\", \"alias\": \"orders\"}}, {\"add\": {\"index\": \"%s\", \"alias\": \"orders\"}}]}\\n' \"$old\" \"$new\" > /tmp/aliases.json\ncat /tmp/aliases.json\n\n"
     "# _aliases 의 actions 는 한 번에(원자적으로) 적용된다. remove 와 add 를 따로 보내면 그 사이에 alias 가 비어 검색이 실패한다\n"
     "# 옛 인덱스는 바로 지우지 않고 문제가 없는지 본 뒤 지운다. 되돌릴 때는 같은 요청을 반대로 보낸다",
     SETUP,
     [chk('본문이 올바른 JSON 이고 한 요청에서 orders 를 옛 인덱스에서 빼고 새 인덱스에 넣는다', py(ALIASCHK))])

b.nt('하루 데이터량으로 primary 샤드 수 정하기',
     f'새 로그 클러스터 계획이 `{E}/plan.txt` 에 있습니다. 하루 인덱스 하나의 primary 샤드 수를 계획의 규칙대로 정해, 인덱스 템플릿 `{E}/logs-template.json` 의 `number_of_shards` 를 고치세요. '
     '샤드 하나가 상한을 넘지 않는 가장 작은 수를 구한 뒤, 데이터 노드 수의 배수로 올립니다. 다른 설정은 그대로 두고 JSON 형식이 깨지면 안 됩니다.',
     '"하루 색인량 ÷ 샤드 상한" 을 올림하면 최소 샤드 수입니다. 그 수 이상인 노드 수의 배수 중 가장 작은 것을 고릅니다. 셸에서 올림 나눗셈은 `$(( (a + b - 1) / b ))` 입니다.',
     f"gb=$(awk -F': ' '/하루 색인량/{{print $2+0}}' {E}/plan.txt); mx=$(awk -F': ' '/크기 상한/{{print $2+0}}' {E}/plan.txt); nodes=$(awk -F': ' '/^데이터 노드/{{print $2+0}}' {E}/plan.txt)\n"
     "need=$(( (gb + mx - 1) / mx )); n=$(( (need + nodes - 1) / nodes * nodes )); echo \"$gb GB / $mx GB -> $need -> $n\"\n"
     f"sed -i \"s/\\\"number_of_shards\\\": [0-9]*/\\\"number_of_shards\\\": $n/\" {E}/logs-template.json\ncat {E}/logs-template.json\n\n"
     "# 샤드는 노드마다 고르게 나뉘어야 한 노드에 일이 몰리지 않는다. replica 까지 치면 노드마다 같은 수의 샤드가 놓인다\n"
     "# primary 샤드 수는 인덱스를 만든 뒤 바꾸기 어렵다(split·shrink·reindex). 그래서 템플릿에서 정하고, 하루에 하나씩 새 인덱스가 생길 때 적용된다",
     SETUP,
     [chk('number_of_shards 가 계획의 규칙에 맞고 다른 설정은 그대로다', py(TPLCHK))])

b.order('지금 쓰는 인덱스를 스냅샷으로 되돌리는 순서',
        '잘못된 대량 수정으로 망가진 인덱스 `orders-2026.11`(새 쓰기는 이미 멈춤)를 같은 이름 그대로 어제 스냅샷으로 되돌리려 합니다. 인덱스를 닫아 두는 시간을 짧게 하려고 **어느 스냅샷을 쓸지 먼저 정한 뒤** 닫습니다. '
        '복원은 닫힌 인덱스 위에만 할 수 있고, 앱은 복구가 끝난 것을 확인한 뒤에 다시 연결합니다. 앞에서 뒤로 놓으세요.',
        '복원 요청에 앞서 갖춰야 할 조건과, 복원 요청 뒤에 확인해야 할 것을 나눠 보세요.',
        ['`POST _snapshot/nightly/스냅샷/_restore` 로 그 인덱스를 복원한다',
         '앱이 그 인덱스를 다시 쓰게 한다',
         '`POST orders-2026.11/_close` 로 인덱스를 닫는다',
         '`GET _cat/snapshots/nightly?v` 로 쓸 스냅샷을 고른다',
         '`GET _cat/recovery/orders-2026.11?v` 로 샤드 복구가 끝났는지 본다'],
        [3, 2, 0, 4, 1],
        '스냅샷을 먼저 골라 닫힌 시간을 줄이고, 열린 인덱스에는 복원할 수 없으니 닫은 다음 `_restore` 를 보냅니다. 복원이 끝나면 인덱스는 자동으로 다시 열리지만 샤드가 다 복구될 때까지는 검색 결과가 비거나 상태가 red/yellow 일 수 있어 `_cat/recovery`(또는 `_cluster/health`)로 확인한 뒤 앱을 붙입니다.')

b.choice('오래된 스냅샷을 정리하는 방법',
         '스냅샷 저장소 디스크가 차서 오래된 스냅샷을 지우려 합니다. 저장소 디렉터리에서 날짜가 오래된 파일을 `rm` 으로 지우면 안 되는 이유로 가장 알맞은 것은?',
         '스냅샷이 매번 전체를 새로 복사하는지 생각해 보세요.',
         ['스냅샷은 증분이라 옛 파일을 새 스냅샷도 함께 쓴다. 스냅샷 삭제 API 로 지워야 한다',
          '저장소 파일은 압축돼 있어 rm 으로 지워지지 않고 압축 해제 API 를 먼저 불러야 한다',
          '스냅샷 파일은 노드 힙에 올라가 있어서 rm 으로 지워도 디스크 공간이 돌아오지 않는다',
          '저장소 파일은 모두 같은 날짜로 적혀 있어서 오래된 파일을 이름으로 가릴 수 없다'], 0,
         '스냅샷은 증분입니다. 두 번째 스냅샷부터는 앞 스냅샷에 없는 세그먼트 파일만 저장하고 나머지는 앞의 파일을 가리킵니다. 그래서 날짜가 오래된 파일도 최신 스냅샷이 쓰고 있을 수 있고, 손으로 지우면 최신 스냅샷까지 망가집니다. '
         '스냅샷 삭제 API(`DELETE _snapshot/저장소/스냅샷`)는 다른 스냅샷이 참조하지 않는 파일만 골라 지웁니다. 주기적인 정리는 SLM(스냅샷 수명 관리)의 보관 규칙(retention)에 맡깁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 앞에 # 이 붙은 줄은 쓰이지 않는 설정이다
grep path.repo /srv/es/elasticsearch.yml
cat /srv/es/repo_request.txt

# location 을 path.repo 의 경로 아래 nightly 로 바꾼다

echo '{"type": "fs", "settings": {"location": "/data/snapshots/nightly"}}' > /tmp/repo.json

# path.repo 는 노드를 다시 시작해야 바뀐다. 마스터·데이터 노드 모두 같은 공유 디스크(NFS 등)를 같은 경로에 마운트해야 한다
# 등록할 때 모든 노드가 그 경로에 쓸 수 있는지 확인(verify)한다. 한 노드라도 못 쓰면 repository_verification_exception 이 난다''',
    2: EX + '''cat /srv/es/incident.txt
grep -E '"snapshot"|orders-2026.12|"state"|"start_time"' /srv/es/snapshots.json

# 사고 시각보다 먼저 시작했고, orders-2026.12 가 들어 있고, SUCCESS 인 것 중 가장 늦은 것을 고른다

echo 'nightly-2026.12.04' > /tmp/snap.txt

# _cat/snapshots/nightly?v 로도 상태와 시각을 한 줄씩 볼 수 있다. PARTIAL 스냅샷에서 빠진 샤드는 복원할 수 없다
# 스냅샷 시각과 사고 시각 사이에 들어온 문서는 스냅샷에 없다. 그 구간은 원본(로그·DB)에서 다시 넣는다''',
    4: EX + '''cat /srv/es/new_indices.txt
grep -E '"name"|\\*"|"priority"' /srv/es/index_templates.json

# 인덱스마다 패턴이 맞는 템플릿을 모두 찾고, 그중 priority 가 가장 큰 것을 적는다

cat > /tmp/templates.txt <<'EOF'
logs-nginx-2026.12.15 logs-common
logs-app-payment-2026.12.15 logs-common
logs-app-search-2026.12.15 logs-common
metrics-node-2026.12.15 metrics
traces-api-2026.12.15 -
logs-audit-2026.12.15 audit
EOF

# 더 구체적인 패턴(logs-app-*)이라도 priority 가 낮으면 넓은 패턴(logs-*)에 밀려 아예 적용되지 않는다. 구체적인 템플릿에 더 큰 priority 를 준다
# 실제로 만들기 전에 POST _index_template/_simulate_index/인덱스이름 으로 어떤 설정이 붙을지 미리 볼 수 있다''',
    5: EX + '''# orders 가 지금 가리키는 인덱스를 본다. orders-all 은 다른 alias 다
cat /srv/es/cat_aliases.txt

# orders-v 로 시작하는 것 중 번호가 가장 큰 것이 새로 색인한 인덱스다
cat /srv/es/cat_indices.txt

echo '{"actions": [{"remove": {"index": "orders-v4", "alias": "orders"}}, {"add": {"index": "orders-v5", "alias": "orders"}}]}' > /tmp/aliases.json

# _aliases 의 actions 는 한 번에(원자적으로) 적용된다. remove 와 add 를 따로 보내면 그 사이에 alias 가 비어 검색이 실패한다
# 옛 인덱스는 바로 지우지 않고 문제가 없는지 본 뒤 지운다. 되돌릴 때는 같은 요청을 반대로 보낸다''',
    6: EX + '''cat /srv/es/plan.txt

# 846 / 50 의 몫은 16 이고, 상한을 넘지 않으려면 올림해 17 개가 필요하다
echo $((846 / 50)) $((846 % 50))

# 17 이상인 5 의 배수 중 가장 작은 수는 20 이다
```edit /srv/es/logs-template.json
     "settings": {
-      "number_of_shards": 1,
+      "number_of_shards": 20,
```

python3 -m json.tool /srv/es/logs-template.json

# 샤드는 노드마다 고르게 나뉘어야 한 노드에 일이 몰리지 않는다. replica 까지 치면 노드마다 같은 수의 샤드가 놓인다
# primary 샤드 수는 인덱스를 만든 뒤 바꾸기 어렵다(split·shrink·reindex). 그래서 템플릿에서 정하고, 하루에 하나씩 새 인덱스가 생길 때 적용된다''',
})

if __name__ == '__main__':
    preview(b)
