import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup, wait_ports
# 세트 1664: 서비스 간 통신 단원 181(gRPC) 세 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, Jiho 승인(단원당 2세트 → 4세트 보강).
# 1651(리플렉션·서버 스트리밍·데드라인·메타데이터), 1657(protobuf 바이너리·모르는 필드·reserved·양방향)과 겹치지 않게
#   표준 헬스 체크(grpc.health.v1), 오류 상세(google.rpc.BadRequest), 최대 메시지 크기(양쪽 4 MiB 기본 한도), 복잡한 메시지(enum·oneof·map·중첩·int64)를 JSON 으로 만들기를 다룬다.
# 샌드박스 linux-comm: setup 이 proto 를 쓰고 grpc_tools.protoc 로 파이썬 코드를 만든 뒤(약 0.05초) 실습 서버(127.0.0.1:50052, /srv/origin/gsrv.py)를 PID 파일로 띄운다.
#   proto 파일 경로는 health.proto·rpc_status.proto·rpc_error_details.proto 처럼 평평하게 둔다. google/·grpc/ 폴더로 만들면 생성 코드가 설치된 google.protobuf·grpc 패키지를 가린다.
#   서버 기록 /var/log/commlab/g.log: "시각 메서드 상태 key=값...".
# 실제로 확인한 것(grpcurl 1.9.3, grpcio 1.68.1): grpc-status-details-bin 에 google.rpc.Status(details=[Any(BadRequest)])를 실어 끝내면 grpcurl 이 "Details:" 아래 JSON 으로 풀어 보여 준다.
#   응답이 4 MiB 를 넘으면 grpcurl 이 "ResourceExhausted: grpc: received message larger than max (N vs. 4194304)", -max-msg-sz 로 키우면 받는다.
#   서버로 보내는 메시지가 4 MiB 를 넘으면 "SERVER: Received message larger than max" 로 서버가 거절한다(grpc.max_receive_message_length 로 키움). 등록 안 된 서비스의 Health/Check 는 NOT_FOUND.

DOCS = [{"title": "gRPC 문서: Health Checking", "url": "https://grpc.io/docs/guides/health-checking/"},
        {"title": "gRPC 문서: Error handling", "url": "https://grpc.io/docs/guides/error/"},
        {"title": "gRPC 문서: Status codes", "url": "https://grpc.io/docs/guides/status-codes/"},
        {"title": "Protocol Buffers: ProtoJSON format", "url": "https://protobuf.dev/programming-guides/json/"}]

PROTOS = {
    'health.proto': '''syntax = "proto3";
package grpc.health.v1;
message HealthCheckRequest { string service = 1; }
message HealthCheckResponse {
  enum ServingStatus { UNKNOWN = 0; SERVING = 1; NOT_SERVING = 2; SERVICE_UNKNOWN = 3; }
  ServingStatus status = 1;
}
service Health {
  rpc Check(HealthCheckRequest) returns (HealthCheckResponse);
  rpc Watch(HealthCheckRequest) returns (stream HealthCheckResponse);
}
''',
    'rpc_status.proto': '''syntax = "proto3";
package google.rpc;
import "google/protobuf/any.proto";
message Status { int32 code = 1; string message = 2; repeated google.protobuf.Any details = 3; }
''',
    'rpc_error_details.proto': '''syntax = "proto3";
package google.rpc;
message BadRequest {
  message FieldViolation { string field = 1; string description = 2; }
  repeated FieldViolation field_violations = 1;
}
''',
    'shop.proto': '''syntax = "proto3";
package shop;
import "rpc_error_details.proto";

service Orders { rpc Create(OrderRequest) returns (OrderReply); }
message OrderRequest { string sku = 1; int32 qty = 2; string region = 3; }
message OrderReply { string order_id = 1; }

service Reports {
  rpc Get(ReportRequest) returns (Report);
  rpc Put(Report) returns (ReportRequest);
}
message ReportRequest { string id = 1; }
message Report { string id = 1; bytes data = 2; string sha256 = 3; }

service Shipping { rpc Quote(QuoteRequest) returns (QuoteReply); }
enum Speed { SPEED_UNSPECIFIED = 0; STANDARD = 1; EXPRESS = 2; SAME_DAY = 3; }
message Address { string city = 1; string zip = 2; }
message Parcel { int32 weight_g = 1; bool fragile = 2; }
message QuoteRequest {
  Address origin = 1;
  Address dest = 2;
  repeated Parcel parcels = 3;
  Speed speed = 4;
  oneof payer {
    string card_token = 5;
    int64 account_id = 6;
  }
  map<string, string> labels = 7;
}
message QuoteReply { string quote_id = 1; int64 price = 2; }
''',
}

GSRV = r'''#!/usr/bin/env python3
# 세트 1664 실습 gRPC 서버 (127.0.0.1:50052, 평문, 리플렉션 켬). 설정 /srv/origin/conf.json, 서버 옵션 /srv/lab/server.json, 기록 /var/log/commlab/g.log
import hashlib, json, os, random, sys, time
from concurrent import futures
sys.path.insert(0, '/srv/origin/gen')
import grpc
from grpc_reflection.v1alpha import reflection
import shop_pb2 as pb, shop_pb2_grpc as pbg
import health_pb2, health_pb2_grpc
import rpc_status_pb2, rpc_error_details_pb2
from google.protobuf import json_format

LOG = '/var/log/commlab/g.log'
CONF = json.load(open('/srv/origin/conf.json')) if os.path.exists('/srv/origin/conf.json') else {}
OPTS = json.load(open('/srv/lab/server.json')) if os.path.exists('/srv/lab/server.json') else {}
SERVICES = ['shop.Orders', 'shop.Reports', 'shop.Shipping']


def log(*a):
    with open(LOG, 'a') as f:
        f.write('%.3f %s\n' % (time.time(), ' '.join(str(x) for x in a)))


def bad_request(ctx, violations):
    br = rpc_error_details_pb2.BadRequest()
    for f, d in violations:
        br.field_violations.add(field=f, description=d)
    st = rpc_status_pb2.Status(code=grpc.StatusCode.INVALID_ARGUMENT.value[0], message='invalid request')
    st.details.add().Pack(br)

    class S(grpc.Status):
        code = grpc.StatusCode.INVALID_ARGUMENT
        details = 'invalid request'
        trailing_metadata = (('grpc-status-details-bin', st.SerializeToString()),)
    ctx.abort_with_status(S())


class Health(health_pb2_grpc.HealthServicer):
    def Check(self, req, ctx):
        try:
            st = json.load(open('/srv/origin/health.json'))
        except (OSError, ValueError):
            st = {}
        if req.service != '' and req.service not in st:
            log('Health/Check', 'NOT_FOUND', 'service=' + (req.service or '-'))
            ctx.abort(grpc.StatusCode.NOT_FOUND, 'unknown service')
        s = 'SERVING' if req.service == '' else st[req.service]
        log('Health/Check', 'OK', 'service=' + (req.service or '-'), 'status=' + s)
        return health_pb2.HealthCheckResponse(status=health_pb2.HealthCheckResponse.ServingStatus.Value(s))


class Orders(pbg.OrdersServicer):
    def Create(self, req, ctx):
        o = CONF.get('orders', {})
        v = []
        if not (1 <= req.qty <= o.get('max_qty', 5)):
            v.append(('qty', 'must be between 1 and %d' % o.get('max_qty', 5)))
        if req.region not in o.get('regions', ['kr-1']):
            v.append(('region', 'must be one of: %s' % ', '.join(o.get('regions', ['kr-1']))))
        if not req.sku.startswith('SKU-'):
            v.append(('sku', 'must start with SKU-'))
        if v:
            log('Orders/Create', 'INVALID_ARGUMENT', 'fields=' + ','.join(f for f, _ in v))
            bad_request(ctx, v)
        oid = 'o-%06d' % random.randint(0, 999999)
        log('Orders/Create', 'OK', 'sku=%s qty=%d region=%s id=%s' % (req.sku, req.qty, req.region, oid))
        return pb.OrderReply(order_id=oid)


class Reports(pbg.ReportsServicer):
    def Get(self, req, ctx):
        p = '/srv/origin/reports/%s.bin' % os.path.basename(req.id)
        if not os.path.isfile(p):
            log('Reports/Get', 'NOT_FOUND', 'id=' + req.id)
            ctx.abort(grpc.StatusCode.NOT_FOUND, 'no such report')
        d = open(p, 'rb').read()
        log('Reports/Get', 'OK', 'id=%s len=%d' % (req.id, len(d)))
        return pb.Report(id=req.id, data=d, sha256=hashlib.sha256(d).hexdigest())

    def Put(self, req, ctx):
        log('Reports/Put', 'OK', 'id=%s len=%d sha=%s' % (req.id, len(req.data), hashlib.sha256(req.data).hexdigest()))
        return pb.ReportRequest(id=req.id)


class Shipping(pbg.ShippingServicer):
    def Quote(self, req, ctx):
        want = CONF.get('quote')
        got = json.loads(json_format.MessageToJson(req, preserving_proto_field_name=True))
        diff = [k for k in sorted(set(want or {}) | set(got)) if (want or {}).get(k) != got.get(k)]
        if diff:
            log('Shipping/Quote', 'FAILED_PRECONDITION', 'differs=' + ','.join(diff))
            ctx.abort(grpc.StatusCode.FAILED_PRECONDITION, 'request does not match the order sheet: ' + ', '.join(diff) + ' differ')
        qid = 'q-%06d' % random.randint(0, 999999)
        log('Shipping/Quote', 'OK', 'id=' + qid)
        return pb.QuoteReply(quote_id=qid, price=sum(p.weight_g for p in req.parcels) * 3)


opts = [('grpc.max_receive_message_length', int(OPTS['max_receive_message_length']))] if 'max_receive_message_length' in OPTS else []
server = grpc.server(futures.ThreadPoolExecutor(max_workers=8), options=opts)
health_pb2_grpc.add_HealthServicer_to_server(Health(), server)
pbg.add_OrdersServicer_to_server(Orders(), server)
pbg.add_ReportsServicer_to_server(Reports(), server)
pbg.add_ShippingServicer_to_server(Shipping(), server)
reflection.enable_server_reflection(SERVICES + ['grpc.health.v1.Health', reflection.SERVICE_NAME], server)
server.add_insecure_port('127.0.0.1:50052')
server.start()
print('gsrv ready', flush=True)
server.wait_for_termination()
'''

# 서버를 다시 띄운다(학습자도 서버 옵션을 바꾼 뒤 부른다). PID 파일로 끈다
RESTART = r'''#!/bin/sh
# 실습 gRPC 서버(127.0.0.1:50052)를 /srv/lab/server.json 옵션으로 다시 띄운다
mkdir -p /run/commlab
if [ -f /run/commlab/gsrv.pid ]; then p=$(cat /run/commlab/gsrv.pid); if kill -0 "$p" 2>/dev/null && grep -q gsrv /proc/$p/cmdline 2>/dev/null; then kill -9 "$p" 2>/dev/null || true; fi; rm -f /run/commlab/gsrv.pid; fi
i=0; while nc -z 127.0.0.1 50052 2>/dev/null; do i=$((i+1)); [ $i -lt 25 ] || exit 1; sleep 0.2; done
: >> /var/log/commlab/g.log
nohup python3 /srv/origin/gsrv.py >/var/log/commlab/gsrv.out 2>&1 &
echo $! > /run/commlab/gsrv.pid
i=0; until nc -z 127.0.0.1 50052 2>/dev/null; do i=$((i+1)); [ $i -lt 50 ] || { tail -5 /var/log/commlab/gsrv.out >&2; exit 1; }; sleep 0.2; done
echo "server restarted"
'''


def lab(prep='', after=''):
    body = 'rm -rf /srv/origin; mkdir -p /srv/origin/gen /srv/origin/reports\n'
    for n, t in PROTOS.items():
        body += put(f'/srv/origin/{n}', t) + '\n'
    body += put('/srv/origin/gsrv.py', GSRV) + '\n' + put(f'{L}/restart-server.sh', RESTART) + '\nchmod 755 /srv/lab/restart-server.sh\n'
    body += 'cd /srv/origin && python3 -m grpc_tools.protoc -I. --python_out=gen --grpc_python_out=gen ' + ' '.join(PROTOS) + ' 2>/dev/null; cd /\n' + prep
    return setup('http', body=body, after='sh /srv/lab/restart-server.sh >/dev/null\n' + after)


NOTE = ('이 터미널의 `localhost:50052` 에 실습용 gRPC 서버가 떠 있습니다(TLS 없음, 서버 리플렉션 켬). '
        '`grpcurl -plaintext localhost:50052 list`, `describe 이름` 으로 서비스와 메시지 모양을 볼 수 있습니다. 서버 기록은 `/var/log/commlab/g.log` 입니다.')

b = SetBuilder(1664, 'gRPC 3: 표준 헬스 체크, 오류 상세, 최대 메시지 크기, 복잡한 메시지 만들기',
               'gRPC 서비스를 운영하며 자주 만나는 장치를 grpcurl 로 직접 다룹니다. 표준 헬스 체크로 준비 상태 점검 스크립트를 만들고, '
               '오류 상세(BadRequest)를 읽어 거절된 요청을 고치고, 4 MiB 메시지 한도를 받는 쪽·보내는 쪽에서 각각 풀고, enum·oneof·map 이 섞인 메시지를 JSON 으로 만들어 보냅니다.',
               'linux-comm', '서비스 간 통신', 181, 26, '🩺', DOCS, 1664)
b.use_case = 'gRPC 서비스의 준비 상태 점검(쿠버네티스 gRPC 프로브)을 만들고, "invalid argument" 나 "message larger than max" 오류가 날 때 어디를 고쳐야 하는지 바로 찾을 수 있어요.'

b.choice('헬스 체크를 표준으로 맞추는 이유',
         'gRPC 서버에 `grpc.health.v1.Health` 서비스(Check·Watch)를 붙였습니다. 각 팀이 제각각 `/healthz` 메서드를 만드는 것보다 나은 점은?',
         '서버를 점검하는 쪽(로드밸런서, 쿠버네티스, 서비스 메시)이 무엇을 부를지 미리 알아야 합니다.',
         ['점검 도구가 서비스마다 따로 맞추지 않고 부른다', '헬스 체크 호출이 TLS 없이도 안전하게 오간다', '서버가 죽으면 헬스 서비스가 대신 답한다', '헬스 체크가 업무 호출보다 먼저 처리된다'], 0,
         '표준 헬스 서비스는 이름·메서드·응답(SERVING, NOT_SERVING 등)이 정해져 있어, 쿠버네티스 gRPC 프로브·grpc_health_probe·Envoy 같은 도구가 서비스마다 따로 설정하지 않고 부릅니다. '
         '서비스 이름을 비우면 서버 전체, 이름을 주면 그 서비스의 상태입니다. 보안·처리 순서·대리 응답과는 상관이 없습니다.')
b.choice('오류 메시지 글 대신 상세를 싣는 이유',
         '검증 오류를 `INVALID_ARGUMENT` 와 함께 `google.rpc.BadRequest` 상세(필드 이름·설명 목록)로 돌려줍니다. 메시지 글 한 줄에 다 적는 것보다 나은 점은?',
         '오류를 받은 쪽이 사람인지 프로그램인지 생각해 보세요.',
         ['프로그램이 글을 파싱하지 않고 필드별로 읽는다', '상세를 실으면 상태 코드를 쓸 필요가 없어진다', '상세는 암호화되어 로그에 남지 않는다', '클라이언트가 상세를 보고 자동으로 재시도한다'], 0,
         '상세는 정해진 protobuf 메시지라 클라이언트가 문자열을 쪼개지 않고 `field_violations` 의 필드·설명을 꺼내 화면의 해당 칸에 표시할 수 있습니다. '
         '상태 코드는 그대로 써야 하고(분류는 코드, 내용은 상세), 상세는 트레일러 `grpc-status-details-bin` 에 실려 갈 뿐 암호화되지 않습니다. 재시도 여부도 상태 코드로 정합니다.')
b.choice('"larger than max" 는 어느 쪽 한도인가',
         'gRPC 클라이언트가 큰 응답을 받다가 `RESOURCE_EXHAUSTED: grpc: received message larger than max (5500074 vs. 4194304)` 를 받았습니다. 맞는 설명은?',
         '오류 문구의 "received" 가 누구 입장인지 보세요. gRPC 의 받기 한도 기본값은 4 MiB 입니다.',
         ['클라이언트의 받기 한도(4 MiB)에 걸렸다', '서버의 보내기 한도(4 MiB)에 걸려 잘렸다', 'HTTP/2 흐름 제어 창이 가득 찼다', '서버의 받기 한도에 걸려 요청이 거절됐다'], 0,
         'gRPC 는 받는 쪽마다 메시지 크기 한도(기본 4 MiB)를 둡니다. 큰 **응답**을 클라이언트가 받다 걸리면 클라이언트 옵션(max_receive_message_length, grpcurl 은 `-max-msg-sz`)을, '
         '큰 **요청**을 서버가 받다 걸리면 서버 옵션을 키웁니다(서버가 거절하면 문구에 SERVER 가 붙음). 보내기 한도는 기본이 무제한입니다. 근본적으로는 큰 데이터를 스트리밍으로 나눠 보냅니다.')
b.fill('헬스 체크 부르기',
       'grpcurl 로 `shop.Orders` 서비스의 상태를 묻는 명령입니다. 빈칸을 채우세요.',
       '요청 메시지의 필드 이름과, "패키지.서비스/메서드" 꼴의 표준 헬스 메서드입니다.',
       "grpcurl -plaintext -d '{\"{0}\": \"shop.Orders\"}' localhost:50052 {1}",
       ['service', 'grpc.health.v1.Health/Check', 'name', 'grpc.health.v1.Health/Watch', 'target', 'shop.Orders/Health'], [0, 1],
       '표준 헬스 요청 `HealthCheckRequest` 의 필드는 `service` 하나이고, 비우면 서버 전체 상태입니다. `Check` 는 지금 상태를 한 번 답하고, '
       '`Watch` 는 상태가 바뀔 때마다 흘려보내는 서버 스트리밍이라 프로브 스크립트에는 Check 가 맞습니다.')

# ---- 실습 1: 준비 상태 점검 스크립트
P1 = r'''python3 - <<'PY'
import json, random
sv = ['shop.Orders', 'shop.Reports', 'shop.Shipping']
down = random.sample(sv, random.randint(1, 2))
json.dump({s: ('NOT_SERVING' if s in down else 'SERVING') for s in sv}, open('/srv/origin/health.json', 'w'))
PY
'''
PROBE = r'''#!/bin/sh
# 사용: sh /srv/lab/probe.sh 서비스이름
# 그 서비스가 SERVING 이면 종료 코드 0, 아니면(NOT_SERVING, 없는 서비스, 서버 오류) 0 이 아닌 값으로 끝나야 한다
echo "TODO" >&2
exit 2
'''
C1 = ('cp /srv/origin/health.json /tmp/.h0; '
      'for round in 1 2; do set -- $(shuf -e shop.Orders shop.Reports shop.Shipping); printf "%s SERVING\\n%s NOT_SERVING\\n%s %s\\n" $1 $2 $3 $(shuf -n1 -e SERVING NOT_SERVING) > /tmp/.hs; '
      'jq -Rn "[inputs | split(\\" \\") | {(.[0]): .[1]}] | add" /tmp/.hs > /srv/origin/health.json; '
      'while read s st; do n0=$(grep -c "Health/Check" ' + LOGD + '/g.log); if sh /srv/lab/probe.sh $s >/dev/null 2>&1; then r=SERVING; else r=NOT_SERVING; fi; '
      '[ "$(grep -c "Health/Check" ' + LOGD + '/g.log)" -gt "$n0" ] || { echo "$s: probe did not call Health/Check"; cp /tmp/.h0 /srv/origin/health.json; exit 1; }; '
      '[ "$r" = "$st" ] || { echo "$s: want $st got $r"; cp /tmp/.h0 /srv/origin/health.json; exit 1; }; done < /tmp/.hs; done; '
      'cp /tmp/.h0 /srv/origin/health.json; n0=$(grep -c "Health/Check" ' + LOGD + '/g.log); ! sh /srv/lab/probe.sh shop.NoSuch >/dev/null 2>&1 && '
      '[ "$(grep -c "Health/Check NOT_FOUND" ' + LOGD + '/g.log)" -gt 0 ] && [ "$(grep -c "Health/Check" ' + LOGD + '/g.log)" -gt "$n0" ]')
b.nt('gRPC 준비 상태 점검 스크립트 만들기',
     NOTE + '\n\n이 서버는 표준 헬스 서비스 `grpc.health.v1.Health` 로 서비스마다 상태를 알려 줍니다. 배포 도구가 쓸 점검 스크립트 `/srv/lab/probe.sh` 를 완성하세요.\n\n'
     '- `sh /srv/lab/probe.sh 서비스이름` 으로 부른다.\n- 그 서비스가 `SERVING` 이면 종료 코드 **0**.\n- `NOT_SERVING` 이거나, 서버에 없는 서비스이거나, 서버에 붙지 못하면 **0 이 아닌** 종료 코드.\n\n'
     '지금 어떤 서비스가 `NOT_SERVING` 인지도 확인해 보세요. 채점은 서비스 상태를 여러 번 바꿔 가며 스크립트를 부릅니다(상태를 스크립트에 적어 두면 틀림).',
     '`grpcurl ... grpc.health.v1.Health/Check` 의 JSON 응답에서 `status` 를 꺼내 비교하세요. 없는 서비스는 grpcurl 이 오류로 끝나 표준 출력이 비어 있습니다. 그 경우도 0 이 아니게 끝나는지 꼭 확인하세요.',
     'grpcurl -plaintext localhost:50052 list\n'
     'for s in shop.Orders shop.Reports shop.Shipping; do echo "$s $(grpcurl -plaintext -d "{\\"service\\": \\"$s\\"}" localhost:50052 grpc.health.v1.Health/Check | jq -r .status)"; done\n'
     "cat > /srv/lab/probe.sh <<'EOF'\n#!/bin/sh\n"
     'st=$(grpcurl -plaintext -max-time 3 -d "{\\"service\\": \\"$1\\"}" localhost:50052 grpc.health.v1.Health/Check 2>/dev/null | jq -r .status)\n[ "$st" = SERVING ]\nEOF\n'
     'sh /srv/lab/probe.sh shop.Orders; echo $?\n\n'
     '# 쿠버네티스의 grpc 프로브(readinessProbe.grpc.service)도 같은 Health/Check 를 부른다. jq 1.6 의 -e 는 입력이 비면(grpcurl 실패) 0 으로 끝나니 값을 꺼내 비교한다',
     lab(P1, after=put(f'{L}/probe.sh', PROBE) + '\n'),
     [chk('서비스 상태를 바꿔 가며 불러도 SERVING 일 때만 0 이고, 없는 서비스는 0 이 아니다', C1)])

# ---- 실습 2: 오류 상세 읽고 주문 고치기
P2 = r'''python3 - <<'PY'
import json, random
regions = random.sample(['kr-1', 'kr-2', 'jp-1', 'us-1', 'eu-1', 'sg-1'], 4)
allow = regions[:2]; mq = random.randint(3, 9)
json.dump({'orders': {'max_qty': mq, 'regions': allow}}, open('/srv/origin/conf.json', 'w'))
sku = 'SKU-%05d' % random.randint(0, 99999)
json.dump({'sku': sku, 'qty': mq + random.randint(3, 20), 'region': regions[2]}, open('/srv/lab/order.json', 'w'))
open('/var/tmp/.lab_want', 'w').write('sku=%s qty=%d region=%s' % (sku, mq, allow[0]))
PY
'''
C2 = ('W=$(cat /var/tmp/.lab_want); I=$(tr -d "[:space:]" < /srv/lab/order_id.txt); [ -n "$I" ] && grep -q " Orders/Create OK $W id=$I$" ' + LOGD + '/g.log')
b.nt('오류 상세를 읽고 거절된 주문 고치기',
     NOTE + '\n\n`/srv/lab/order.json` 의 주문을 `shop.Orders/Create` 로 보내면 `InvalidArgument` 로 거절됩니다. 메시지 글은 "invalid request" 뿐이고, 무엇이 틀렸는지는 오류 **상세**에 들어 있습니다.\n\n'
     '상세를 읽고 주문을 고쳐 다시 보내 성공시키세요. 고칠 때:\n- `sku` 는 그대로 둔다.\n- 수량이 틀렸다면 **허용되는 가장 큰 수량**으로 줄인다.\n- 지역이 틀렸다면 허용 목록의 **첫 번째** 지역으로 바꾼다.\n\n'
     '성공 응답의 `order_id` 를 `/srv/lab/order_id.txt` 에 적으세요.',
     'grpcurl 은 오류 상세를 `Details:` 아래에 JSON 으로 풀어 보여 줍니다. `field_violations` 의 field·description 을 보세요. 주문 파일은 `-d @ < 파일` 로 보낼 수 있습니다.',
     'grpcurl -plaintext -d @ localhost:50052 shop.Orders/Create < /srv/lab/order.json\n'
     '# Details: field_violations: qty "must be between 1 and N", region "must be one of: a, b"\n'
     'jq \'.qty = 5 | .region = "kr-2"\' /srv/lab/order.json > /tmp/fixed.json      # 상세에 나온 N 과 첫 지역으로\n'
     'grpcurl -plaintext -d @ localhost:50052 shop.Orders/Create < /tmp/fixed.json | jq -r .order_id > /srv/lab/order_id.txt\ncat /srv/lab/order_id.txt\n\n'
     '# 상태 코드는 "어떤 종류의 실패인가", 상세(google.rpc.BadRequest)는 "어느 필드가 왜" 를 담는다. 상세는 트레일러 grpc-status-details-bin 에 protobuf 로 실린다',
     lab(P2),
     [chk('허용 최대 수량·첫 지역으로 고친 주문이 성공했고 그 order_id 를 적었다', C2)])

# 정답 풀이(검증용): 2번 실습의 허용 수량·지역은 문제마다 달라, 오류 상세를 읽어 고치는 명령으로 검증한다
b.Q[-1]['verify'] = ("python3 - <<'PY'\nimport json, re, subprocess\n"
                     "r = subprocess.run(['grpcurl', '-plaintext', '-d', '@', 'localhost:50052', 'shop.Orders/Create'], stdin=open('/srv/lab/order.json'), capture_output=True, text=True)\n"
                     "o = json.load(open('/srv/lab/order.json')); m = re.search(r'between 1 and (\\d+)', r.stdout + r.stderr)\n"
                     "if m: o['qty'] = int(m[1])\nm = re.search(r'must be one of: ([\\w-]+)', r.stdout + r.stderr)\nif m: o['region'] = m[1]\n"
                     "r = subprocess.run(['grpcurl', '-plaintext', '-d', json.dumps(o), 'localhost:50052', 'shop.Orders/Create'], capture_output=True, text=True)\n"
                     "print(r.stdout, r.stderr)\nopen('/srv/lab/order_id.txt', 'w').write(json.loads(r.stdout)['order_id'] + '\\n')\nPY")

# ---- 실습 3: 메시지 크기 한도 양쪽
P3 = r'''python3 - <<'PY'
import os, random, string
rid = 'r' + ''.join(random.choice(string.digits) for _ in range(5))
d = os.urandom(random.randint(4600000, 6000000))
open('/srv/origin/reports/%s.bin' % rid, 'wb').write(d)
open('/srv/lab/report_id.txt', 'w').write(rid + '\n')
import hashlib
open('/var/tmp/.lab_sha', 'w').write(hashlib.sha256(d).hexdigest())
u = os.urandom(random.randint(4600000, 5600000))
open('/srv/lab/upload.bin', 'wb').write(u)
open('/var/tmp/.lab_up', 'w').write('len=%d sha=%s' % (len(u), hashlib.sha256(u).hexdigest()))
PY
echo '{"max_receive_message_length": 4194304}' > /srv/lab/server.json
'''
C3A = '[ -s /var/tmp/.lab_sha ] && [ "$(tr -d "[:space:]" < /srv/lab/report_sha.txt)" = "$(cat /var/tmp/.lab_sha)" ] && grep -q " Reports/Get OK id=$(cat /srv/lab/report_id.txt) " ' + LOGD + '/g.log'
C3B = 'grep -q " Reports/Put OK id=up1 $(cat /var/tmp/.lab_up)$" ' + LOGD + '/g.log && [ "$(jq .max_receive_message_length /srv/lab/server.json)" -ge "$(stat -c %s /srv/lab/upload.bin)" ]'
b.nt('4 MiB 메시지 한도를 받는 쪽마다 풀기',
     NOTE + '\n\n1. `/srv/lab/report_id.txt` 의 보고서를 `shop.Reports/Get` 으로 받아, 응답의 `sha256` 값을 `/srv/lab/report_sha.txt` 에 적으세요.\n'
     '2. `/srv/lab/upload.bin` 을 `shop.Reports/Put` 으로 올리세요(`id` 는 `up1`, `data` 는 파일 내용, `sha256` 은 비워도 됨).\n\n'
     '둘 다 처음에는 크기 한도 오류가 납니다. 오류 문구를 보고 **어느 쪽의 받기 한도인지** 가려 그쪽을 키우세요. 서버의 옵션은 `/srv/lab/server.json` 이고, 바꾼 뒤 `sh /srv/lab/restart-server.sh` 로 다시 띄웁니다.',
     'grpcurl 은 받는 응답 크기 한도를 바꾸는 옵션이 있습니다(`grpcurl -help` 에서 max-msg). protobuf JSON 에서 `bytes` 필드는 base64 글자로 씁니다. 큰 JSON 은 명령 인자 대신 `-d @` 로 표준 입력에 넣으세요.',
     'ID=$(cat /srv/lab/report_id.txt)\ngrpcurl -plaintext -d "{\\"id\\": \\"$ID\\"}" localhost:50052 shop.Reports/Get | head -3     # received message larger than max (... vs. 4194304)\n'
     'grpcurl -plaintext -max-msg-sz 8388608 -d "{\\"id\\": \\"$ID\\"}" localhost:50052 shop.Reports/Get | jq -r .sha256 > /srv/lab/report_sha.txt\n'
     'printf \'{"id": "up1", "data": "%s"}\' "$(base64 -w0 /srv/lab/upload.bin)" > /tmp/up.json\n'
     'grpcurl -plaintext -d @ localhost:50052 shop.Reports/Put < /tmp/up.json        # SERVER: Received message larger than max\n'
     "echo '{\"max_receive_message_length\": 8388608}' > /srv/lab/server.json\nsh /srv/lab/restart-server.sh\n"
     'grpcurl -plaintext -d @ localhost:50052 shop.Reports/Put < /tmp/up.json\n\n'
     '# 한도는 받는 쪽에 있다. 큰 응답은 클라이언트가, 큰 요청은 서버가 늘려야 한다. 한도를 마냥 키우기보다 큰 데이터는 스트리밍으로 나눠 보내는 편이 낫다',
     lab(P3),
     [chk('보고서를 받아 sha256 을 맞게 적었다', C3A),
      chk('서버의 받기 한도를 키워 upload.bin 을 그대로 올렸다', C3B)])

# ---- 실습 4: 복잡한 메시지를 JSON 으로
P4 = r'''python3 - <<'PY'
import json, random
cities = ['Seoul', 'Busan', 'Incheon', 'Daegu', 'Gwangju', 'Daejeon', 'Ulsan', 'Suwon']
a, c = random.sample(cities, 2)
za, zc = '%05d' % random.randint(10000, 99999), '%05d' % random.randint(10000, 99999)
parcels = [{'weight_g': random.randint(100, 9000), 'fragile': random.random() < 0.5} for _ in range(random.randint(2, 3))]
speed = random.choice(['STANDARD', 'EXPRESS', 'SAME_DAY'])
acct = random.randint(9007199254740993, 9200000000000000000)
team = random.choice(['ops', 'sales', 'infra', 'qa']); ref = 'PO-%d' % random.randint(1000, 9999)
want = {'origin': {'city': a, 'zip': za}, 'dest': {'city': c, 'zip': zc},
        'parcels': [dict(p) for p in parcels], 'speed': speed, 'account_id': str(acct), 'labels': {'team': team, 'ref': ref}}
for p in want['parcels']:
    if not p['fragile']:
        del p['fragile']
json.dump({'quote': want}, open('/srv/origin/conf.json', 'w'))
sp = {'STANDARD': '보통', 'EXPRESS': '빠른', 'SAME_DAY': '당일'}[speed]
lines = ['배송 견적 요청서', '- 보내는 곳: %s, 우편번호 %s' % (a, za), '- 받는 곳: %s, 우편번호 %s' % (c, zc)]
for i, p in enumerate(parcels, 1):
    lines.append('- 상자 %d: %d g%s' % (i, p['weight_g'], ', 깨지기 쉬움' if p['fragile'] else ''))
lines += ['- 배송 속도: %s 배송 (%s)' % (sp, speed), '- 결제: 회사 계정 번호 %d 로 (카드 아님)' % acct, '- 꼬리표: team=%s, ref=%s' % (team, ref)]
open('/srv/lab/order_sheet.txt', 'w').write('\n'.join(lines) + '\n')
PY
'''
C4 = 'I=$(tr -d "[:space:]" < /srv/lab/quote_id.txt); [ -n "$I" ] && grep -q " Shipping/Quote OK id=$I$" ' + LOGD + '/g.log'
b.nt('enum·oneof·map 이 섞인 요청을 JSON 으로 만들기',
     NOTE + '\n\n`/srv/lab/order_sheet.txt` 의 배송 견적 요청서대로 `shop.Shipping/Quote` 를 부르세요. proto 파일은 주지 않습니다. 리플렉션으로 메시지 모양을 읽고 JSON 요청을 만드세요. '
     '요청서와 다르면 서버가 `FailedPrecondition` 과 함께 어느 필드가 다른지 알려 줍니다.\n\n'
     '성공 응답의 `quote_id` 를 `/srv/lab/quote_id.txt` 에 적으세요.',
     '`describe shop.QuoteRequest`, `describe shop.Speed` 처럼 안쪽 메시지·enum 도 하나씩 보세요. protobuf JSON 에서 enum 은 이름 글자로, oneof 는 고른 필드 하나만, map 은 JSON 객체로, repeated 는 배열로 씁니다. '
     'int64 는 JavaScript 숫자 범위를 넘을 수 있어 따옴표 문자열로 쓰는 것이 안전합니다.',
     'cat /srv/lab/order_sheet.txt\n'
     'grpcurl -plaintext localhost:50052 describe shop.QuoteRequest\ngrpcurl -plaintext localhost:50052 describe shop.Speed\n'
     "cat > /tmp/q.json <<'EOF'\n"
     '{"origin": {"city": "Seoul", "zip": "04524"}, "dest": {"city": "Busan", "zip": "48058"},\n'
     ' "parcels": [{"weight_g": 1200, "fragile": true}, {"weight_g": 800}],\n'
     ' "speed": "EXPRESS", "account_id": "9123456789012345678", "labels": {"team": "ops", "ref": "PO-1234"}}\nEOF\n'
     '# 위 값은 예시. 요청서의 값으로 바꿔 쓴다\n'
     'grpcurl -plaintext -d @ localhost:50052 shop.Shipping/Quote < /tmp/q.json | jq -r .quote_id > /srv/lab/quote_id.txt\n\n'
     '# 다른 필드를 알려 주는 오류가 나면 그 필드만 고친다. 기본값(false, 0, 빈 글자)은 protobuf 에서 "보내지 않음" 과 같다',
     lab(P4),
     [chk('요청서와 같은 견적 요청이 성공했고 그 quote_id 를 적었다', C4)])

# 정답 풀이(검증용): 4번 실습은 요청서 값이 문제마다 달라 위 풀이를 그대로 돌릴 수 없다. 검증은 요청서를 읽어 JSON 을 만드는 명령으로 한다
b.Q[-1]['verify'] = ("python3 - <<'PY'\nimport json, re, subprocess\nt = open('/srv/lab/order_sheet.txt').read()\n"
                     "a = re.search(r'보내는 곳: (\\w+), 우편번호 (\\d+)', t); c = re.search(r'받는 곳: (\\w+), 우편번호 (\\d+)', t)\n"
                     "ps = []\nfor w, f in re.findall(r'상자 \\d+: (\\d+) g(, 깨지기 쉬움)?', t):\n    p = {'weight_g': int(w)}\n    if f: p['fragile'] = True\n    ps.append(p)\n"
                     "q = {'origin': {'city': a[1], 'zip': a[2]}, 'dest': {'city': c[1], 'zip': c[2]}, 'parcels': ps,\n"
                     "     'speed': re.search(r'\\((\\w+)\\)', t)[1], 'account_id': re.search(r'계정 번호 (\\d+)', t)[1],\n"
                     "     'labels': dict(re.findall(r'(team|ref)=([\\w-]+)', t))}\n"
                     "r = subprocess.run(['grpcurl', '-plaintext', '-d', json.dumps(q), 'localhost:50052', 'shop.Shipping/Quote'], capture_output=True, text=True)\n"
                     "print(r.stdout, r.stderr)\nopen('/srv/lab/quote_id.txt', 'w').write(json.loads(r.stdout)['quote_id'] + '\\n')\nPY")

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''# 지금 상태를 본다. 응답의 status 가 SERVING 이나 NOT_SERVING 이다
grpcurl -plaintext -d '{"service": "shop.Orders"}' localhost:50052 grpc.health.v1.Health/Check
grpcurl -plaintext -d '{"service": "shop.Reports"}' localhost:50052 grpc.health.v1.Health/Check
grpcurl -plaintext -d '{"service": "shop.Shipping"}' localhost:50052 grpc.health.v1.Health/Check

# 응답에 "SERVING" 이 있으면 grep 이 0, 없으면 1 로 끝난다. 따옴표까지 찾아야 NOT_SERVING 이 걸리지 않는다
```edit /srv/lab/probe.sh
 # 그 서비스가 SERVING 이면 종료 코드 0, 아니면(NOT_SERVING, 없는 서비스, 서버 오류) 0 이 아닌 값으로 끝나야 한다
-echo "TODO" >&2
-exit 2
+grpcurl -plaintext -max-time 3 -d "{\\"service\\": \\"$1\\"}" localhost:50052 grpc.health.v1.Health/Check | grep -q '"SERVING"'
```

sh /srv/lab/probe.sh shop.Orders; echo $?
sh /srv/lab/probe.sh no.Such; echo $?

# 쿠버네티스의 grpc 프로브(readinessProbe.grpc.service)도 같은 Health/Check 를 부른다''',
    6: EX + '''# 오류의 Details 에 어느 필드가 왜 틀렸는지 나온다
grpcurl -plaintext -d @ localhost:50052 shop.Orders/Create < /srv/lab/order.json

# 허용되는 가장 큰 수량과 첫 번째 지역으로 바꾼 파일을 만들어 보낸다
jq '.qty = 3 | .region = "eu-1"' /srv/lab/order.json > /tmp/fixed.json
grpcurl -plaintext -d @ localhost:50052 shop.Orders/Create < /tmp/fixed.json | tee /tmp/created.json
jq -r .order_id /tmp/created.json > /srv/lab/order_id.txt

# 상태 코드는 "어떤 종류의 실패인가"를, 상세는 "어느 필드가 왜 틀렸는가"를 담는다''',
})

if __name__ == '__main__':
    preview(b)
