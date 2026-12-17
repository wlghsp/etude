# 서비스 간 통신 분야 실습 공통 도구 (docs/specs/spec_comm_nosql_sandbox.md). 세트 원본(setNNNN.py)이 import 한다.
# 샌드박스 linux-comm: setup 이 `comm-lab-start [http] [grpc] [tls]` 로 실습 서버를 띄운다.
#   http 127.0.0.1:8080 (aiohttp, HTTP/1.1), grpc 127.0.0.1:50051, tls 127.0.0.1:8443(HAProxy, ALPN h2·http/1.1) + 8081(평문 h2).
# 문제마다 다른 HAProxy 설정이 필요하면 haproxy_lab() 이 두 번째 HAProxy 를 띄운다(PID 파일로 끄고, 기록은 /var/log/commlab/lab-haproxy.log).
import base64, json

L = '/srv/lab'
LOGD = '/var/log/commlab'
LABLOG = f'{LOGD}/lab-haproxy.log'
DOCS = [{"title": "MDN: HTTP 의 진화", "url": "https://developer.mozilla.org/ko/docs/Web/HTTP/Guides/Evolution_of_HTTP"},
        {"title": "RFC 9113 HTTP/2", "url": "https://www.rfc-editor.org/rfc/rfc9113"}]


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# 공통: 앞 문제의 두 번째 HAProxy 를 PID 파일로 끄고(명령줄 패턴으로 찾지 않는다), 실습 파일을 지운다
COMMON = r'''set -e
cd /
if [ -f /run/commlab/lab-haproxy.pid ]; then
  p=$(cat /run/commlab/lab-haproxy.pid)
  if kill -0 "$p" 2>/dev/null && grep -q haproxy /proc/$p/cmdline 2>/dev/null; then kill -9 "$p" 2>/dev/null || true; fi
  rm -f /run/commlab/lab-haproxy.pid
fi
rm -rf /srv/lab /var/tmp/.lab_* /tmp/*.txt; mkdir -p /srv/lab
'''

LAB_HAPROXY_START = r'''mkdir -p /run/commlab
nohup sh -c 'exec haproxy -db -f /run/commlab/lab-haproxy.cfg' >/var/log/commlab/lab-haproxy.log 2>&1 &
echo $! > /run/commlab/lab-haproxy.pid
'''


def haproxy_cfg(frontends, globals_=''):
    """두 번째 HAProxy 설정. frontends: 'frontend ...' 블록 글. 백엔드 app 은 8080(comm-lab-start http)."""
    return ('global\n    log stdout format raw local0\n' + globals_ +
            'defaults\n    mode http\n    log global\n    option httplog\n    timeout connect 5s\n    timeout client 60s\n    timeout server 60s\n'
            + frontends + 'backend app\n    server app 127.0.0.1:8080\n')


def wait_ports(ports):
    return ''.join(f'i=0; until nc -z 127.0.0.1 {p} 2>/dev/null; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.2; done\n' for p in ports)


def setup(services='http', body='', files=None, after=''):
    """services: comm-lab-start 인자. body: 서버를 띄우기 전 셸(설정 파일 쓰기). after: 띄운 뒤 셸.
    files: {경로: 내용}."""
    s = COMMON
    for p, t in (files or {}).items():
        s += put(p, t) + '\n'
    s += body + f'\ncomm-lab-start {services} >/dev/null\n' + after
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def same(f, ans):
    return f'[ -s /var/tmp/{ans} ] && [ "$(tr -d "[:space:]" < {f})" = "$(tr -d "[:space:]" < /var/tmp/{ans})" ]'
