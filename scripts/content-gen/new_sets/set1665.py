import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup, wait_ports, LAB_HAPROXY_START
# 세트 1665: 서비스 간 통신 단원 181(gRPC) 네 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, Jiho 승인(단원당 2세트 → 4세트 보강).
# 1651·1657·1664 와 겹치지 않게 클라이언트 쪽 채널 설정을 다룬다: 서비스 설정의 재시도 정책(retryPolicy), 클라이언트 부하 분산(pick_first 대 round_robin),
#   keepalive 핑으로 프록시 유휴 시간 제한 넘기기, 데드라인을 다음 서비스로 넘기기(전파). 1651 은 데드라인을 grpcurl 로 주는 것까지였고 전파는 퀴즈뿐이었다.
# 샌드박스 linux-comm: 실습 서버는 이미지의 생성 코드(/opt/commlab/gen, lab.Inventory)를 그대로 쓰는 작은 파이썬 서버(/srv/origin/isrv.py)를 PID 파일로 띄운다.
#   학습자는 채널 설정 JSON(/srv/lab/*.json)이나 앞단 서버 코드(/srv/lab/front.py)를 고친다. 채점은 그 설정을 읽는 자기 클라이언트(python3 -c)로 확인한다(학습자 스크립트에 기대지 않음).
# 실제로 확인한 것(grpcio 1.68.1): 서비스 설정 retryPolicy 로 다시 보낸 시도에는 grpc-previous-rpc-attempts 메타데이터(1, 2, 3...)가 붙어 서버에서 보인다. 재시도는 기본으로 켜져 있다.
#   대상 ipv4:a,b,c 에 기본(pick_first)은 한 서버로만, loadBalancingConfig round_robin 은 세 서버에 고르게 간다(처음 한두 호출은 연결되는 쪽으로 몰림).
#   HAProxy tcp 모드 timeout 2s 를 거치면 3초마다 메시지가 오는 서버 스트림이 "UNAVAILABLE: Socket closed" 로 끊기고, grpc.keepalive_time_ms 1000 이면 끝까지 받는다.
#   서버가 핑을 허용하지 않을 때(기본 min_recv_ping_interval_without_data 5분) 데이터 없이 핑이 잦으면 GOAWAY too_many_pings(ENHANCE_YOUR_CALM)로 끊는다.
#   파이썬 gRPC 서버 처리기에서 다른 서비스를 timeout 없이 부르면, 앞 클라이언트가 데드라인으로 떠나도 뒤 호출은 끝까지 돈다(deadline=none 로 기록).

DOCS = [{"title": "gRPC 문서: Retry", "url": "https://grpc.io/docs/guides/retry/"},
        {"title": "gRPC 문서: Keepalive", "url": "https://grpc.io/docs/guides/keepalive/"},
        {"title": "gRPC 문서: Custom Load Balancing Policies", "url": "https://grpc.io/docs/guides/custom-load-balancing/"},
        {"title": "gRPC 문서: Deadlines", "url": "https://grpc.io/docs/guides/deadlines/"}]

ISRV = r'''#!/usr/bin/env python3
# 세트 1665 실습 gRPC 서버. 사용: isrv.py 포트 모드(flaky|name|stream). 기록 /var/log/commlab/i.log, 설정 /srv/origin/conf.json, 서버 옵션 /srv/origin/server.json
import json, os, sys, time
from concurrent import futures
sys.path.insert(0, '/opt/commlab/gen')
import grpc
from grpc_reflection.v1alpha import reflection
import inventory_pb2 as pb, inventory_pb2_grpc as pbg

PORT, MODE = int(sys.argv[1]), sys.argv[2]
CONF = json.load(open('/srv/origin/conf.json')) if os.path.exists('/srv/origin/conf.json') else {}
OPTS = json.load(open('/srv/origin/server.json')) if os.path.exists('/srv/origin/server.json') else {}
seen = {}


def log(*a):
    with open('/var/log/commlab/i.log', 'a') as f:
        f.write('%.3f %d %s\n' % (time.time(), PORT, ' '.join(str(x) for x in a)))


class S(pbg.InventoryServicer):
    def GetItem(self, req, ctx):
        md = dict(ctx.invocation_metadata())
        prev = md.get('grpc-previous-rpc-attempts', '-')
        if MODE == 'flaky':
            seen[req.id] = seen.get(req.id, 0) + 1
            if seen[req.id] <= CONF.get('fail_first', 3):
                log('GetItem UNAVAILABLE id=%s prev=%s' % (req.id, prev))
                ctx.abort(grpc.StatusCode.UNAVAILABLE, 'warming up, try again')
        log('GetItem OK id=%s prev=%s' % (req.id, prev))
        return pb.Item(id=req.id, name='server-%d' % PORT, stock=seen.get(req.id, 1))

    def ListItems(self, req, ctx):
        n = 0
        for i in range(CONF.get('items', 3)):
            if i:
                time.sleep(req.interval_ms / 1000.0)
            if not ctx.is_active():
                break
            n += 1
            yield pb.Item(id='tick-%d' % i, name='server-%d' % PORT)
        log('ListItems', 'OK' if ctx.is_active() else 'CANCELLED', 'n=%d' % n)


server = grpc.server(futures.ThreadPoolExecutor(max_workers=8), options=list(OPTS.items()))
pbg.add_InventoryServicer_to_server(S(), server)
reflection.enable_server_reflection(('lab.Inventory', reflection.SERVICE_NAME), server)
server.add_insecure_port('127.0.0.1:%d' % PORT)
server.start()
server.wait_for_termination()
'''


def start(port, mode):
    """isrv 를 PID 파일로 새로 띄운다"""
    return (f'''if [ -f /run/commlab/isrv{port}.pid ]; then p=$(cat /run/commlab/isrv{port}.pid); if kill -0 "$p" 2>/dev/null && grep -q isrv /proc/$p/cmdline 2>/dev/null; then kill -9 "$p" 2>/dev/null || true; fi; rm -f /run/commlab/isrv{port}.pid; fi
i=0; while nc -z 127.0.0.1 {port} 2>/dev/null; do i=$((i+1)); [ $i -lt 25 ] || exit 1; sleep 0.2; done
nohup python3 /srv/origin/isrv.py {port} {mode} >/var/log/commlab/isrv{port}.out 2>&1 &
echo $! > /run/commlab/isrv{port}.pid
''')


# 앞 문제가 띄운 서버들을 모두 PID 파일로 끈다
STOP_ALL = r'''mkdir -p /run/commlab
for f in /run/commlab/isrv*.pid /run/commlab/front.pid; do [ -f "$f" ] || continue; p=$(cat "$f"); if kill -0 "$p" 2>/dev/null && grep -qE "isrv|front" /proc/$p/cmdline 2>/dev/null; then kill -9 "$p" 2>/dev/null || true; fi; rm -f "$f"; done
'''


def lab(prep='', servers=(), services='http', after='', files=None):
    body = STOP_ALL + 'rm -rf /srv/origin; mkdir -p /srv/origin\n' + put('/srv/origin/isrv.py', ISRV) + '\n' + prep
    a = ': >> /var/log/commlab/i.log\n' + ''.join(start(p, m) for p, m in servers) + wait_ports([p for p, _ in servers]) + after
    return setup(services, body=body, files=files, after=a)


# 채점용 클라이언트: 학습자가 고친 설정 파일만 읽고, 호출은 채점이 정한다(학습자 스크립트에 기대지 않음)
GC_HEAD = "import sys, json, grpc; sys.path.insert(0, '/opt/commlab/gen'); import inventory_pb2 as pb, inventory_pb2_grpc as pbg; "

b = SetBuilder(1665, 'gRPC 4: 재시도 정책, 클라이언트 부하 분산, keepalive, 데드라인 전파',
               'gRPC 클라이언트 채널의 설정을 직접 고칩니다. 서비스 설정(JSON)으로 잠깐 실패하는 서버를 자동으로 다시 부르게 하고, '
               '한 서버로만 몰리는 호출을 round_robin 으로 고르게 나누고, keepalive 핑으로 프록시가 조용한 스트림을 끊지 않게 하고, '
               '앞단 서비스가 받은 데드라인을 뒷단 호출로 넘겨 쓸모없는 일이 이어지지 않게 합니다.',
               'linux-comm', '서비스 간 통신', 181, 27, '🔁', DOCS, 1665)
b.use_case = 'gRPC 호출이 배포 중에 잠깐씩 실패하거나, 파드 하나에만 부하가 몰리거나, 오래 열어 둔 스트림이 몇 분마다 끊길 때 채널 설정으로 고칠 수 있어요.'

b.choice('쿠버네티스 Service 뒤의 gRPC 가 한 파드로 몰리는 이유',
         '쿠버네티스 Service(ClusterIP, L4)로 파드 3개 앞에 gRPC 서버를 두었더니, 클라이언트 파드 하나의 호출이 거의 한 파드로만 갑니다. 가장 알맞은 설명은?',
         'L4 부하 분산은 TCP 연결을 나눕니다. gRPC 는 연결을 어떻게 쓰나요?',
         ['오래 쓰는 HTTP/2 연결 하나에 호출이 실린다', 'gRPC 는 UDP 라 L4 분산이 되지 않는다', '쿠버네티스 Service 가 gRPC 를 첫 파드로만 보낸다', '파드마다 서비스 이름이 달라 하나만 찾는다'], 0,
         'gRPC 는 HTTP/2 연결 하나를 오래 열어 두고 그 위에 호출을 다중화합니다. L4 분산은 연결을 맺을 때 한 번만 파드를 고르므로 그 연결의 호출이 모두 한 파드로 갑니다. '
         '해결은 클라이언트 쪽 부하 분산(헤드리스 Service + round_robin), L7 프록시(Envoy·서비스 메시), 또는 서버의 연결 최대 수명(max_connection_age)으로 연결을 주기적으로 바꾸는 것입니다.')
b.choice('재시도 정책을 걸면 안 되는 호출',
         'gRPC 서비스 설정에 `UNAVAILABLE` 이면 최대 4번까지 다시 부르는 재시도 정책을 넣으려 합니다. 이 정책을 걸 때 가장 조심해야 하는 메서드는?',
         '서버가 요청을 처리한 뒤 응답만 잃어버린 경우를 생각해 보세요.',
         ['결제처럼 두 번 처리되면 안 되는 쓰기', '상품 하나를 id 로 읽어 돌려주는 조회', '재고 수를 여러 창고에서 모아 읽는 조회', '서버가 살아 있는지 묻는 헬스 체크'], 0,
         '재시도는 같은 요청을 다시 보냅니다. 조회는 몇 번 해도 결과가 같지만(멱등), 결제·주문 같은 쓰기는 첫 시도가 서버에서 처리된 뒤 연결만 끊긴 경우 중복 처리됩니다. '
         '이런 메서드는 재시도를 빼거나 멱등 키를 함께 보내 서버가 중복을 걸러야 합니다. gRPC 는 응답 머리글을 받은 뒤에는 재시도하지 않는 등 안전장치가 있지만 멱등성까지 보장하지는 않습니다.')
b.choice('keepalive 핑을 너무 자주 보내면',
         '클라이언트가 `keepalive_time` 을 1초로 두고 핑을 보내자, 서버가 연결을 `GOAWAY ... too_many_pings` 로 끊었습니다. 맞는 설명은?',
         '핑은 서버에도 일입니다. 서버에는 받아 줄 핑 간격의 하한이 있습니다.',
         ['허용 간격보다 잦은 핑이라 서버가 끊었다', '핑 응답이 늦어 클라이언트가 스스로 끊었다', '핑이 HTTP/2 흐름 제어 창을 다 써 버렸다', '핑마다 새 연결이 생겨 연결 수 한도에 걸렸다'], 0,
         'gRPC 서버는 데이터 없이 너무 잦은 핑을 받으면 "ping strike" 를 세다가 GOAWAY(ENHANCE_YOUR_CALM, too_many_pings)로 끊습니다. 기본 허용 간격은 5분이라, '
         '짧은 keepalive 를 쓰려면 서버의 `min_recv_ping_interval_without_data`(언어마다 이름이 조금 다름)와 `permit_without_calls` 를 함께 맞춰야 합니다. 핑은 흐름 제어 창을 쓰지 않습니다.')
b.fill('서비스 설정에 재시도 정책 쓰기',
       '`lab.Inventory` 의 모든 메서드를 `UNAVAILABLE` 일 때 최대 4번(처음 1번 포함)까지 부르게 하는 gRPC 서비스 설정입니다. 빈칸을 채우세요.',
       '하나는 처음 시도를 포함한 최대 횟수, 하나는 다시 부를 상태 코드 목록입니다.',
       '{"methodConfig": [{\n  "name": [{"service": "lab.Inventory"}],\n  "retryPolicy": {\n    "{0}": 4,\n    "initialBackoff": "0.1s", "maxBackoff": "1s", "backoffMultiplier": 2,\n    "{1}": ["UNAVAILABLE"]\n  }\n}]}',
       ['maxAttempts', 'retryableStatusCodes', 'maxRetries', 'retryOn', 'attempts', 'nonFatalStatusCodes'], [0, 1],
       '`maxAttempts` 는 첫 시도를 포함한 횟수(gRPC 가 5 로 상한을 둠), `retryableStatusCodes` 는 다시 부를 상태 코드입니다. 시도 사이 대기는 initialBackoff 에서 backoffMultiplier 배씩 maxBackoff 까지 늘고, 실제 대기는 그 안에서 무작위입니다. '
       '`nonFatalStatusCodes` 는 재시도가 아니라 헤징(hedgingPolicy)에서 쓰는 이름입니다.')

# ---- 실습 1: 재시도 정책
RETRY0 = '{"methodConfig": [{"name": [{"service": "lab.Inventory"}], "retryPolicy": {"maxAttempts": 2, "initialBackoff": "0.1s", "maxBackoff": "1s", "backoffMultiplier": 2, "retryableStatusCodes": ["DEADLINE_EXCEEDED"]}}]}\n'
CLIENT1 = r'''#!/usr/bin/env python3
# 주문 서비스의 재고 조회 클라이언트. 채널 설정은 /srv/lab/retry.json (gRPC 서비스 설정)
import json, sys, grpc
sys.path.insert(0, '/opt/commlab/gen')
import inventory_pb2 as pb, inventory_pb2_grpc as pbg
cfg = open('/srv/lab/retry.json').read()
ch = grpc.insecure_channel('127.0.0.1:50061', options=[('grpc.service_config', cfg)])
item = pbg.InventoryStub(ch).GetItem(pb.ItemRequest(id=sys.argv[1] if len(sys.argv) > 1 else 'A-100'), timeout=10)
print(item.id, item.name)
'''
P1 = 'echo "{\\"fail_first\\": $(( 2 + RANDOM % 2 ))}" > /srv/origin/conf.json\n'
G1 = ('I=g$$; python3 -c "' + GC_HEAD + "ch = grpc.insecure_channel('127.0.0.1:50061', options=[('grpc.service_config', open('/srv/lab/retry.json').read())]); "
      "print(pbg.InventoryStub(ch).GetItem(pb.ItemRequest(id='$I'), timeout=10).name)\" >/dev/null 2>&1 || exit 1; "
      'F=$(jq .fail_first /srv/origin/conf.json); '
      '[ "$(grep " GetItem [A-Z]* id=$I " ' + LOGD + '/i.log | sed "s/.* prev=//" | tr "\\n" " ")" = "$(echo - $(seq 1 $F) | tr "\\n" " ")" ]')
b.nt('잠깐 실패하는 서버를 재시도 정책으로 넘기기',
     '이 터미널의 `localhost:50061` gRPC 서버(`lab.Inventory`)는 막 떠서 준비 중이라, 호출마다 처음 몇 번은 `UNAVAILABLE` 로 거절하다가 그 뒤에 답합니다. '
     '`python3 /srv/lab/client.py` 는 이 서버를 부르는데 실패로 끝납니다. 서버 기록은 `/var/log/commlab/i.log` 입니다.\n\n'
     '클라이언트 코드는 고치지 말고, 채널의 **서비스 설정** `/srv/lab/retry.json` 만 고쳐 gRPC 가 **스스로 다시 불러** 성공하게 하세요. '
     '채점은 이 설정 파일로 새 채널을 만들어 부르고, 서버 기록에서 같은 호출이 재시도(`grpc-previous-rpc-attempts`)로 이어졌는지 봅니다(코드에 반복문을 넣는 방식은 인정하지 않음).',
     '서버 기록에서 한 호출이 몇 번 실패하고 성공하는지 세 보세요. `retryPolicy` 의 최대 시도 수와 재시도할 상태 코드 두 가지가 지금 맞지 않습니다.',
     'python3 /srv/lab/client.py; tail -5 /var/log/commlab/i.log         # UNAVAILABLE 이 몇 번 나는지\n'
     "jq '.methodConfig[0].retryPolicy.maxAttempts = 5 | .methodConfig[0].retryPolicy.retryableStatusCodes = [\"UNAVAILABLE\"]' /srv/lab/retry.json > /tmp/r.json && mv /tmp/r.json /srv/lab/retry.json\n"
     'python3 /srv/lab/client.py; tail -5 /var/log/commlab/i.log          # prev=- 1 2 ... 다음 OK\n\n'
     '# 재시도는 gRPC 라이브러리가 한다. 다시 보낸 시도에는 grpc-previous-rpc-attempts 메타데이터가 붙는다. maxAttempts 는 첫 시도 포함이고 5 가 상한이다',
     lab(P1, servers=[(50061, 'flaky')], files={f'{L}/retry.json': RETRY0, f'{L}/client.py': CLIENT1}),
     [chk('retry.json 으로 만든 채널이 gRPC 재시도로 성공한다', G1)])

# ---- 실습 2: round_robin
LB0 = '{"loadBalancingConfig": [{"pick_first": {}}]}\n'
TARGET = 'ipv4:127.0.0.1:50071,127.0.0.1:50072,127.0.0.1:50073'
G2 = ('I=lb$$; python3 -c "' + GC_HEAD + f"ch = grpc.insecure_channel('{TARGET}', options=[('grpc.service_config', open('/srv/lab/channel.json').read())]); "
      "st = pbg.InventoryStub(ch); [st.GetItem(pb.ItemRequest(id='$I'), timeout=5) for _ in range(30)]\" >/dev/null 2>&1 || exit 1; "
      'for p in 50071 50072 50073; do [ "$(grep -c "^[0-9.]* $p GetItem OK id=$I " ' + LOGD + '/i.log)" -ge 6 ] || exit 1; done')
b.nt('한 서버로만 가는 호출을 고르게 나누기',
     '`localhost` 의 `50071`, `50072`, `50073` 에 같은 gRPC 서버가 세 개 떠 있습니다. 클라이언트는 대상 주소 `' + TARGET + '` 로 세 서버를 모두 알고 있는데, '
     '호출이 한 서버로만 갑니다. 응답의 `name` 이 처리한 서버(`server-포트`)이고, 서버 기록 `/var/log/commlab/i.log` 에도 포트가 남습니다.\n\n'
     '채널의 서비스 설정 `/srv/lab/channel.json` 을 고쳐 호출이 **세 서버에 고르게** 가게 하세요. 채점은 이 설정으로 30번 불러 서버마다 6번 이상 갔는지 봅니다.\n\n'
     '시험용 한 줄:\n```\npython3 -c "import sys,grpc; sys.path.insert(0,\'/opt/commlab/gen\'); import inventory_pb2 as pb, inventory_pb2_grpc as pbg; '
     'ch=grpc.insecure_channel(\'' + TARGET + '\', options=[(\'grpc.service_config\', open(\'/srv/lab/channel.json\').read())]); '
     's=pbg.InventoryStub(ch); print([s.GetItem(pb.ItemRequest(id=\'x\')).name for _ in range(9)])"\n```',
     'gRPC 의 기본 부하 분산 정책은 주소 목록에서 처음 붙는 하나만 씁니다. 서비스 설정의 `loadBalancingConfig` 에 다른 정책 이름을 넣으세요.',
     "echo '{\"loadBalancingConfig\": [{\"round_robin\": {}}]}' > /srv/lab/channel.json\n"
     'python3 -c "import sys,grpc; sys.path.insert(0,\'/opt/commlab/gen\'); import inventory_pb2 as pb, inventory_pb2_grpc as pbg; '
     'ch=grpc.insecure_channel(\'' + TARGET + '\', options=[(\'grpc.service_config\', open(\'/srv/lab/channel.json\').read())]); '
     's=pbg.InventoryStub(ch); print([s.GetItem(pb.ItemRequest(id=\'x\')).name for _ in range(9)])"\n\n'
     '# pick_first 는 연결 하나에 모든 호출을 싣는다. round_robin 은 주소마다 연결(서브채널)을 맺고 호출을 돌아가며 보낸다. 쿠버네티스에서는 헤드리스 Service(dns:///)로 파드 주소를 모두 받는다',
     lab(servers=[(50071, 'name'), (50072, 'name'), (50073, 'name')], files={f'{L}/channel.json': LB0}),
     [chk('channel.json 으로 30번 부르면 세 서버에 6번 이상씩 간다', G2)])

# ---- 실습 3: keepalive
CFG3 = ('global\n    log stdout format raw local0\ndefaults\n    mode tcp\n    log global\n    option tcplog\n    timeout connect 5s\n    timeout client 2s\n    timeout server 2s\n'
        'frontend f\n    bind 127.0.0.1:9490\n    default_backend g\nbackend g\n    server s 127.0.0.1:50075\n')
P3 = ('echo \'{"items": 3}\' > /srv/origin/conf.json\n'
      'echo \'{"grpc.http2.min_recv_ping_interval_without_data_ms": 500, "grpc.http2.max_ping_strikes": 0}\' > /srv/origin/server.json\n')
G3 = ('python3 -c "' + GC_HEAD + "opts = list(json.load(open('/srv/lab/client.json')).items()); ch = grpc.insecure_channel('127.0.0.1:9490', options=opts); "
      "n = len(list(pbg.InventoryStub(ch).ListItems(pb.ListRequest(interval_ms=3000), timeout=12))); sys.exit(0 if n == 3 else 1)\" >/dev/null 2>&1")
b.nt('프록시가 끊는 조용한 스트림을 keepalive 로 지키기',
     '이 터미널의 gRPC 서버(`localhost:50075`)는 `lab.Inventory/ListItems` 로 메시지 3개를 요청의 `interval_ms` 간격으로 흘려보냅니다. '
     '클라이언트는 TCP 프록시 `localhost:9490` 을 거쳐 붙는데, 이 프록시는 **2초 동안 오가는 바이트가 없으면** 연결을 끊습니다(프록시는 고칠 수 없음). '
     '서버는 1초 간격의 클라이언트 핑까지 받아 주도록 설정되어 있습니다.\n\n'
     '`interval_ms: 3000` 으로 부르면 첫 메시지만 받고 `UNAVAILABLE` 로 끊깁니다. 클라이언트 채널 옵션 파일 `/srv/lab/client.json`(지금은 `{}`, 키는 gRPC 채널 인자 이름)을 고쳐 '
     '**3개를 모두 받게** 하세요. 채점은 이 옵션으로 프록시를 거쳐 `interval_ms: 3000` 스트림을 받아 봅니다.\n\n'
     '시험용 한 줄:\n```\npython3 -c "import sys,json,grpc; sys.path.insert(0,\'/opt/commlab/gen\'); import inventory_pb2 as pb, inventory_pb2_grpc as pbg; '
     'ch=grpc.insecure_channel(\'127.0.0.1:9490\', options=list(json.load(open(\'/srv/lab/client.json\')).items())); '
     '[print(i.id) for i in pbg.InventoryStub(ch).ListItems(pb.ListRequest(interval_ms=3000), timeout=12)]"\n```',
     '데이터가 없는 동안에도 HTTP/2 PING 을 주기적으로 보내면 프록시는 연결이 살아 있다고 봅니다. 핑 간격을 정하는 채널 인자는 `grpc.keepalive_` 로 시작합니다. 간격은 프록시의 2초보다 짧아야 합니다.',
     "echo '{\"grpc.keepalive_time_ms\": 1000, \"grpc.keepalive_timeout_ms\": 1000}' > /srv/lab/client.json\n"
     'python3 -c "import sys,json,grpc; sys.path.insert(0,\'/opt/commlab/gen\'); import inventory_pb2 as pb, inventory_pb2_grpc as pbg; '
     'ch=grpc.insecure_channel(\'127.0.0.1:9490\', options=list(json.load(open(\'/srv/lab/client.json\')).items())); '
     '[print(i.id) for i in pbg.InventoryStub(ch).ListItems(pb.ListRequest(interval_ms=3000), timeout=12)]"\n\n'
     '# keepalive 핑은 L4 프록시·NAT·방화벽이 조용한 연결을 지우는 것을 막고, 죽은 연결을 빨리 알아채게 한다. 서버가 그 간격의 핑을 허용해야 한다(아니면 too_many_pings)',
     lab(P3, servers=[(50075, 'stream')], files={f'{L}/client.json': '{}\n'},
         after=put('/run/commlab/lab-haproxy.cfg', CFG3) + '\n' + LAB_HAPROXY_START + wait_ports([9490])),
     [chk('client.json 옵션으로 프록시를 거친 3초 간격 스트림 3개를 모두 받는다', G3)])

# ---- 실습 4: 데드라인 전파
FRONT = r'''#!/usr/bin/env python3
# 앞단 서비스 (127.0.0.1:50081). GetItem 을 받아 재고 서비스(127.0.0.1:50051)에 그대로 물어 돌려준다
import sys
from concurrent import futures
sys.path.insert(0, '/opt/commlab/gen')
import grpc
from grpc_reflection.v1alpha import reflection
import inventory_pb2 as pb, inventory_pb2_grpc as pbg

backend = pbg.InventoryStub(grpc.insecure_channel('127.0.0.1:50051'))


class Front(pbg.InventoryServicer):
    def GetItem(self, request, context):
        try:
            return backend.GetItem(request)
        except grpc.RpcError as e:
            context.abort(e.code(), e.details())


server = grpc.server(futures.ThreadPoolExecutor(max_workers=8))
pbg.add_InventoryServicer_to_server(Front(), server)
reflection.enable_server_reflection(('lab.Inventory', reflection.SERVICE_NAME), server)
server.add_insecure_port('127.0.0.1:50081')
server.start()
server.wait_for_termination()
'''
RESTART4 = r'''#!/bin/sh
# 앞단 서비스(/srv/lab/front.py, 127.0.0.1:50081)를 다시 띄운다
if [ -f /run/commlab/front.pid ]; then p=$(cat /run/commlab/front.pid); if kill -0 "$p" 2>/dev/null && grep -q front /proc/$p/cmdline 2>/dev/null; then kill -9 "$p" 2>/dev/null || true; fi; rm -f /run/commlab/front.pid; fi
i=0; while nc -z 127.0.0.1 50081 2>/dev/null; do i=$((i+1)); [ $i -lt 25 ] || exit 1; sleep 0.2; done
nohup python3 /srv/lab/front.py >/var/log/commlab/front.out 2>&1 &
echo $! > /run/commlab/front.pid
i=0; until nc -z 127.0.0.1 50081 2>/dev/null; do i=$((i+1)); [ $i -lt 50 ] || { tail -5 /var/log/commlab/front.out >&2; exit 1; }; sleep 0.2; done
echo "front restarted"
'''
P4 = r'''python3 -c "import json; json.dump([{'id': 'A-100', 'name': 'keyboard', 'category': 'desk', 'stock': 5, 'price': 39000}], open('/srv/lab/items.json', 'w'))"
'''
# 1초·3초 두 번 불러 뒷단이 받은 데드라인이 매번 클라이언트 데드라인 안쪽인지 본다(고정 timeout 을 박으면 한쪽에서 떨어진다)
G4 = ('call() { n0=$(wc -l < ' + LOGD + '/grpc.log); '
      'grpcurl -plaintext -max-time $1 -d "{\\"id\\": \\"A-100\\", \\"slow_ms\\": $2}" localhost:50081 lab.Inventory/GetItem >/dev/null 2>&1; '
      'i=0; until tail -n +$((n0 + 1)) ' + LOGD + '/grpc.log | grep -q " GetItem CANCELLED "; do i=$((i+1)); [ $i -lt 15 ] || break; sleep 0.1; done; '
      'tail -n +$((n0 + 1)) ' + LOGD + '/grpc.log | awk -v lo=$3 -v hi=$4 \'$2 == "GetItem" && $3 == "CANCELLED" {split($4, d, "="); if (d[2] != "none" && d[2] + 0 > lo && d[2] + 0 <= hi) ok = 1} END {exit !ok}\'; }; '
      'call 1 4000 -1 1.0 && call 3 6000 2.0 3.0')
b.nt('앞단이 받은 데드라인을 뒷단으로 넘기기',
     '이 터미널에는 서비스 두 개가 있습니다.\n'
     '- 앞단 `localhost:50081`: `lab.Inventory/GetItem` 을 받아 뒷단에 그대로 물어 돌려준다. 코드 `/srv/lab/front.py`, 고친 뒤 `sh /srv/lab/restart-front.sh`.\n'
     '- 뒷단 `localhost:50051`: 재고 서비스. 요청의 `slow_ms` 만큼 늦게 답하고, 받은 데드라인과 결과를 `/var/log/commlab/grpc.log` 에 남긴다(`deadline=남은초|none`).\n\n'
     '클라이언트가 1초 데드라인으로 부르면:\n```\ngrpcurl -plaintext -max-time 1 -d \'{"id": "A-100", "slow_ms": 4000}\' localhost:50081 lab.Inventory/GetItem\n```\n'
     '클라이언트는 1초에 포기하는데, 뒷단 기록을 보면 데드라인 없이(`deadline=none`) 4초를 다 일합니다. 앞단을 고쳐 **받은 데드라인의 남은 시간을 뒷단 호출에 넘기게** 하세요. '
     '그러면 뒷단이 그 시간 안에 멈춥니다(`CANCELLED deadline=1.00` 안쪽). 채점은 데드라인을 1초·3초로 바꿔 가며 부릅니다(정해진 숫자를 박으면 틀림).',
     '파이썬 gRPC 서버 처리기의 `context.time_remaining()` 은 받은 데드라인까지 남은 초입니다. 스텁 호출에는 `timeout=초` 를 줄 수 있습니다.',
     "sed -i 's/return backend.GetItem(request)/return backend.GetItem(request, timeout=context.time_remaining())/' /srv/lab/front.py\n"
     'sh /srv/lab/restart-front.sh\n'
     'grpcurl -plaintext -max-time 1 -d \'{"id": "A-100", "slow_ms": 4000}\' localhost:50081 lab.Inventory/GetItem\n'
     'sleep 1; tail -2 /var/log/commlab/grpc.log        # GetItem CANCELLED deadline=0.99 쯤\n\n'
     '# 데드라인을 넘기지 않으면 앞 손님이 떠난 뒤에도 뒷단이 일을 계속해 스레드·연결이 쌓인다. Go·Java 는 받은 컨텍스트를 넘기면 자동으로 전파되지만 파이썬 서버는 직접 넘긴다',
     lab(P4, services='http grpc', files={f'{L}/front.py': FRONT, f'{L}/restart-front.sh': RESTART4},
         after=': >> /var/log/commlab/grpc.log\nchmod 755 /srv/lab/restart-front.sh\nsh /srv/lab/restart-front.sh >/dev/null\n'),
     [chk('앞단이 1초·3초 데드라인을 받으면 뒷단도 매번 그 안의 데드라인을 받아 중간에 멈춘다', G4)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    5: '''python3 /srv/lab/client.py
tail -n 5 /var/log/commlab/i.log         # UNAVAILABLE 이 몇 번 나는지 본다

# 다시 부를 상태 코드를 UNAVAILABLE 로, 횟수를 첫 시도까지 5번으로 바꾼다
```edit /srv/lab/retry.json
-{"methodConfig": [{"name": [{"service": "lab.Inventory"}], "retryPolicy": {"maxAttempts": 2, "initialBackoff": "0.1s", "maxBackoff": "1s", "backoffMultiplier": 2, "retryableStatusCodes": ["DEADLINE_EXCEEDED"]}}]}
+{"methodConfig": [{"name": [{"service": "lab.Inventory"}], "retryPolicy": {"maxAttempts": 5, "initialBackoff": "0.1s", "maxBackoff": "1s", "backoffMultiplier": 2, "retryableStatusCodes": ["UNAVAILABLE"]}}]}
```

python3 /srv/lab/client.py
tail -n 5 /var/log/commlab/i.log

# 재시도는 gRPC 라이브러리가 한다. 다시 보낸 시도에는 grpc-previous-rpc-attempts 메타데이터가 붙는다. maxAttempts 는 첫 시도 포함이고 5 가 상한이다''',
    8: '''# 앞단이 받은 데드라인의 남은 시간은 context.time_remaining() 이다. 이것을 뒷단 호출의 timeout 으로 준다
```edit /srv/lab/front.py
         try:
-            return backend.GetItem(request)
+            return backend.GetItem(request, timeout=context.time_remaining())
         except grpc.RpcError as e:
```

sh /srv/lab/restart-front.sh
grpcurl -plaintext -max-time 1 -d '{"id": "A-100", "slow_ms": 4000}' localhost:50081 lab.Inventory/GetItem
sleep 1; tail -n 2 /var/log/commlab/grpc.log        # GetItem CANCELLED deadline=0.99 쯤

# 데드라인을 넘기지 않으면 앞 손님이 떠난 뒤에도 뒷단이 일을 계속해 스레드·연결이 쌓인다. Go·Java 는 받은 컨텍스트를 넘기면 자동으로 전파되지만 파이썬 서버는 직접 넘긴다''',
})

if __name__ == '__main__':
    preview(b)
