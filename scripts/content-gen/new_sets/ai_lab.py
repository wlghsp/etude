# AI 분야 실습 공통 도구 (docs/specs/spec_ai_category.md). 세트 원본(setNNNN.py)이 import 한다.
# 샌드박스 linux-ai: 실습용 가짜 LLM 서버(/opt/etude-ai/fake_llm.py)를 setup 이 설정 파일과 함께 `llm-lab-start` 로 띄운다.
# 서버의 답은 설정 규칙으로 정해져 늘 같다. 채점은 학습자 결과 파일과 요청 기록(/var/log/etude-ai/requests.jsonl)을 함께 본다.
import base64, json

L = '/srv/lab'
LOG = '/var/log/etude-ai/requests.jsonl'
DOCS = [{"title": "OpenAI API 문서: Chat Completions", "url": "https://platform.openai.com/docs/api-reference/chat/create"}]
TOOL_DOCS = [{"title": "OpenAI API 문서: Function calling", "url": "https://platform.openai.com/docs/guides/function-calling"}]
# 첫 실습들이 쓰는 안내 한 줄 (문제마다 붙인다)
SERVER = ('이 터미널에는 실습용 LLM 서버가 떠 있습니다(주소 `$OPENAI_BASE_URL` = `http://127.0.0.1:8080/v1`, 키 `$OPENAI_API_KEY`). '
          '진짜 모델이 아니라 정해진 규칙으로 답하는 서버라 같은 요청에는 같은 답이 옵니다.')


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def conf(rules, fallback='죄송합니다. 그 질문에는 답할 수 없습니다.', models=None, **extra):
    c = {'keys': ['sk-etude-local'], 'models': models or {'etude-mini': {'context': 2048}, 'etude-large': {'context': 8192}},
         'rules': rules, 'fallback': fallback}
    c.update(extra)
    return c


# 공통: 앞 문제의 파일을 지우고 설정을 쓴 뒤 서버를 새로 띄운다(요청 기록도 비워진다). body 는 그 뒤에 도는 셸.
COMMON = r'''set -e
cd /
rm -rf /srv/lab /var/tmp/.lab_*; mkdir -p /srv/lab
'''


def setup(llm_conf, body='', files=None, after=''):
    """llm_conf: dict(서버 설정) 또는 셸에서 만드는 경우 None(body 가 /srv/lab/llm.json 을 쓴다). files: {경로: 내용}.
    after: 서버가 뜬 뒤 도는 셸. 그 안에서 서버를 부르면 끝에 요청 기록을 비워 학습자 기록과 섞이지 않게 한다."""
    s = COMMON
    for p, t in (files or {}).items():
        d = p.rsplit('/', 1)[0]
        s += (f'mkdir -p {d} && ' if d != L else '') + put(p, t) + '\n'
    if llm_conf is not None:
        s += put(f'{L}/llm.json', json.dumps(llm_conf, ensure_ascii=False)) + '\n'
    s += body + '\nllm-lab-start >/dev/null\n'
    if after:
        s += after + f'\n: > {LOG}\n'
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def logq(expr):
    """요청 기록에 jq 조건이 참인 줄이 있다 (-s 로 배열 하나로 읽는다)."""
    return f"[ -s {LOG} ] && jq -se '{expr}' {LOG} >/dev/null"


# ---- RAG 단원(163~) 이 함께 쓰는 사내 위키. (문서 id, 팀, 제목, 문단들). 문단 하나가 청크 하나다(빈 줄로 나눈다).
# 검색은 가짜 서버의 임베딩(겹치는 말 기반)으로 하므로, 문제의 질문은 답이 든 문단과 말이 겹치게 쓴다.
WIKI = [
    ('hr-leave', 'hr', '휴가 규정', [
        '연차 휴가는 입사일을 기준으로 매년 15일이 생기고, 다음 해로 최대 5일까지 넘길 수 있다.',
        '휴가 신청은 쓰려는 날의 일주일 전까지 사내 포털에서 팀장 승인을 받아야 한다.',
        '병가는 하루까지 증빙 없이 쓸 수 있고, 이틀 넘게 쓰면 진단서를 제출한다.']),
    ('hr-trip', 'hr', '출장 규정', [
        '국내 출장 숙박비는 1박에 10만 원까지 실비로 정산한다.',
        '출장 정산은 다녀온 뒤 14일 안에 영수증 사진을 첨부해 신청한다.']),
    ('hr-salary', 'hr-only', '급여 기준표', [
        '급여 등급표와 직급별 연봉 범위는 인사팀만 열람할 수 있다.',
        '성과급 지급률은 회사 실적에 따라 연봉의 0에서 20 퍼센트 사이에서 정한다.']),
    ('it-password', 'it', '계정과 비밀번호', [
        '사내 계정 비밀번호는 90일마다 바꾸고, 최근 5개와 같은 비밀번호는 쓸 수 없다.',
        '비밀번호를 5번 틀리면 계정이 30분 동안 잠기며, 급하면 헬프데스크에 잠금 해제를 요청한다.']),
    ('it-vpn', 'it', 'VPN 접속', [
        '재택 근무 때는 VPN 에 접속해야 사내 시스템을 쓸 수 있고, 접속 앱은 사내 포털에서 받는다.',
        'VPN 접속이 자꾸 끊기면 앱을 최신 버전으로 올리고 와이파이 대신 유선 연결로 다시 시도한다.']),
    ('ops-disk', 'ops', '디스크 알림 대응', [
        '디스크 사용률이 80 퍼센트를 넘으면 경고 알림이, 95 퍼센트를 넘으면 긴급 알림이 온다.',
        '디스크가 가득 차면 먼저 오래된 로그를 지우고, 그래도 부족하면 볼륨 증설을 요청한다.']),
    ('ops-deploy', 'ops', '배포 절차', [
        '운영 배포는 화요일과 목요일 오후 2시에서 5시 사이에만 하고, 금요일에는 하지 않는다.',
        '배포 뒤 30분 동안 오류율이 1 퍼센트를 넘으면 바로 이전 버전으로 되돌린다.']),
    ('ops-backup', 'ops', '백업과 복구', [
        '운영 데이터베이스는 매일 새벽 4시에 전체 백업을 받고 14일 동안 보관한다.',
        '복구 훈련은 분기마다 한 번, 백업 파일로 새 서버에 되살려 걸린 시간을 기록한다.']),
]


def wiki_files(base=L + '/wiki', docs=None):
    """{경로: 내용}: 문서마다 md 파일 하나(첫 줄 제목, 빈 줄로 나눈 문단)."""
    out = {}
    for did, team, title, paras in (docs or WIKI):
        out[f'{base}/{did}.md'] = f'# {title}\n\n' + '\n\n'.join(paras) + '\n'
    return out


def wiki_chunks(docs=None):
    """[(청크 id, 문서 id, 팀, 글)] — 청크 id 는 '문서id#번호'(1부터)."""
    return [(f'{did}#{i + 1}', did, team, p) for did, team, _, paras in (docs or WIKI) for i, p in enumerate(paras)]


# ---- 채점 기준값을 세트를 만들 때 미리 계산한다: 이미지에 든 서버와 같은 코드(backend/docker/ai/fake_llm.py)를 쓴다.
def _fake():
    import os, sys
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'backend', 'docker', 'ai')
    if p not in sys.path:
        sys.path.insert(0, p)
    import fake_llm
    return fake_llm


def top_ids(query, chunks=None, k=3, min_score=None):
    """[(id, 글)] 가운데 질문과 유사도(내적) 큰 순서 k 개의 id. 같은 점수는 id 역순(학습자 코드의 (점수, id) 정렬과 같다)."""
    emb = _fake().embed
    q = emb(query)
    pairs = sorted(((sum(a * b for a, b in zip(q, emb(t))), cid) for cid, t in (chunks or [(c[0], c[3]) for c in wiki_chunks()])), reverse=True)[:k]
    return [cid for s, cid in pairs if min_score is None or s >= min_score]


def rag_answer(context_lines, question, none='자료에서 찾을 수 없습니다.', min_overlap=2):
    """서버의 rag 규칙이 낼 답: context_lines 는 "[id] 글" 줄 목록."""
    f = _fake()
    br = f.Brain.__new__(f.Brain)
    br.conf = {'synonyms': []}
    msgs = [{'role': 'user', 'content': '\n'.join(context_lines) + '\n\n질문: ' + question}]
    return br.ground(msgs, {'none': none, 'min_overlap': min_overlap})


# ---- MCP 단원(166~): 실습 MCP 서버는 이미지의 /opt/etude-ai/mini_mcp.py 를 쓴다(2026-07-28 개정판 일부, stdio).
MCP_LOG = '/var/log/etude-ai/mcp.jsonl'
MCP_RESET = f'rm -f {MCP_LOG}'
MCP_META = '{"io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcontextprotocol/clientCapabilities": {}}'
MCP_DOCS = [{"title": "MCP 명세 2026-07-28: Tools", "url": "https://modelcontextprotocol.io/specification/2026-07-28/server/tools"},
            {"title": "MCP 명세 2026-07-28: 개요(_meta, 오류 코드)", "url": "https://modelcontextprotocol.io/specification/2026-07-28/basic/index"}]


def mcp_logq(expr):
    """MCP 서버 기록에 jq 조건이 참이다."""
    return f"[ -s {MCP_LOG} ] && jq -se '{expr}' {MCP_LOG} >/dev/null"


# ---- 단원마다 세 번째·네 번째 세트(1570~)가 함께 쓰는 도구. 값은 setup 때마다 무작위로 만들어 답을 외워 적을 수 없게 한다.
GEN_PRE = r'''import json, os, random, sys
sys.path.insert(0, '/opt/etude-ai')
from fake_llm import embed, count_tokens, Brain
r = random.Random()
L = '/srv/lab'
def w(name, text):
    p = name if name.startswith('/') else L + '/' + name
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w').write(text)
def jl(rows): return ''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in rows)
def ans(name, v): w('/var/tmp/.lab_' + name, v if isinstance(v, str) else json.dumps(v, ensure_ascii=False))
def wconf(rules, fallback='죄송합니다. 그 질문에는 답할 수 없습니다.', **extra):
    c = {'keys': ['sk-etude-local'], 'models': {'etude-mini': {'context': 2048}, 'etude-large': {'context': 8192}}, 'rules': rules, 'fallback': fallback}
    c.update(extra)
    w('llm.json', json.dumps(c, ensure_ascii=False))
def dot(a, b): return sum(x * y for x, y in zip(a, b))
'''


def gsetup(code, files=None, body=''):
    """code: setup 때 도는 파이썬(GEN_PRE 의 r·w·jl·ans·wconf 를 쓴다). 서버 설정은 wconf 로 쓴다(안 부르면 빈 규칙)."""
    f = {f'{L}/llm.json': json.dumps(conf([]), ensure_ascii=False)}
    f.update({(k if k.startswith('/') else f'{L}/{k}'): v for k, v in (files or {}).items()})
    return setup(None, put('/var/tmp/.g.py', GEN_PRE + code) + '\npython3 /var/tmp/.g.py\nrm -f /var/tmp/.g.py\n' + body, files=f)


def task(name, src, run='', note=''):
    """정답 원본 하나에서 (학습자 뼈대, 정답 풀이 글)을 만든다. `#[` 와 `#]` 사이가 채울 곳이고,
    그 안의 `#? 글` 은 뼈대에 남는 안내 주석, `#= 코드` 는 뼈대에만 있는 임시 코드, 나머지는 정답 코드다."""
    skel, pairs, blk = [], [], None
    for line in src.strip('\n').split('\n'):
        t = line.strip()
        if t == '#[':
            blk = ([], [])
        elif t == '#]':
            pairs.append(blk); skel += blk[0]; blk = None
        elif blk is None:
            skel.append(line)
        elif t.startswith('#?'):
            blk[0].append(line.replace('#?', '#', 1))
        elif t.startswith('#='):
            blk[0].append(line.replace('#= ', '', 1))
        else:
            blk[1].append(line)
    text = '\n'.join(skel) + '\n'
    out = ["python3 - <<'EOF'", f"p = '{L}/{name}'", 's = open(p).read()']
    for old, new in pairs:
        o, n = '\n'.join(old) + '\n', '\n'.join(new) + '\n'
        assert text.count(o) == 1 and '"""' not in o + n, (name, o)
        out.append(f's = s.replace(r"""{o}""", r"""{n}""")')
    out += ["open(p, 'w').write(s)", 'EOF']
    compile(text, name, 'exec')
    return text, '\n'.join(out) + '\n' + run.strip('\n') + ('\n\n# ' + note if note else '')


def A(name):
    return f'/var/tmp/.lab_{name}'


def jeq(path, name):
    """두 JSON 파일의 값이 같다 (jq -e 는 빈 입력을 통과시키므로 파이썬으로 비교한다)."""
    p = path if path.startswith('/') else f'{L}/{path}'
    return f'python3 -I -c "import json,sys; sys.exit(json.load(open(sys.argv[1])) != json.load(open(sys.argv[2])))" {p} {A(name)} 2>/dev/null'


def pychk(name, code):
    """채점용 파이썬을 숨은 파일로 쓰고 돌린다. code 는 실패하면 0 이 아닌 코드로 끝난다(assert 가능)."""
    return put(A(name + '.py'), 'import json, os, re, subprocess, sys\nsys.path.insert(0, "/opt/etude-ai")\nL = "/srv/lab"\n'
               'def jl(p): return [json.loads(x) for x in open(p) if x.strip()]\n'
               'def A(n): return open("/var/tmp/.lab_" + n).read()\n'
               'def J(n): return json.loads(A(n))\n'
               f'LOG = "{LOG}"\n'
               'def clear(): open(LOG, "w").close()\n'
               'def chat(): return [x for x in jl(LOG) if x["path"] == "/v1/chat/completions"]\n'
               'def run(*a, **k):\n'
               '    e = dict(os.environ, **k.get("env", {}))\n'
               '    return subprocess.run(["python3"] + [str(x) for x in a], cwd=L, env=e, input=k.get("input"), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=12)\n'
               'def out(*a, **k): return run(*a, **k).stdout.strip()\n' + code) + f' && python3 {A(name + ".py")} >/dev/null 2>&1'
