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
        s += put(p, t) + '\n'
    if llm_conf is not None:
        s += put(f'{L}/llm.json', json.dumps(llm_conf, ensure_ascii=False)) + '\n'
    s += body + '\nllm-lab-start >/dev/null\n'
    if after:
        s += after + f'\n: > {LOG}\n'
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def logq(expr):
    """요청 기록에 jq 조건이 참인 줄이 있다 (-s 로 배열 하나로 읽는다)."""
    return f"[ -s {LOG} ] && jq -se '{expr}' {LOG} >/dev/null"
