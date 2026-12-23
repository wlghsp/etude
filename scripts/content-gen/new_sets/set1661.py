import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup
# 세트 1661: 서비스 간 통신 단원 185(통신 방식 고르기) 두 번째 세트. 객관식 3 + 빈칸 1 + 실습 3.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# 1655 는 HTTP/3·상황별 선택·포트 너머 프로토콜이었다. 여기서는 "같은 일을 다른 방식으로 하면 무엇이 달라지는가" 를 직접 잰다:
#   서로 기다릴 필요 없는 호출을 동시에 보내기(순차 → 병렬), 호출 N번을 서버 스트리밍 한 번으로, 같은 데이터의 JSON 과 protobuf 크기.
# 채점은 실행 시간(병렬 여부만 넉넉히), 서버 기록(http.log, grpc.log)의 호출 수, 채점 쪽이 직접 계산한 크기로 본다.
# 실제로 확인한 것: grpcurl 은 서버 스트리밍 응답을 JSON 객체 여러 개로 찍는다. proto3 JSON 은 0 인 필드를 빼므로 재고는 1 이상으로 만든다.

DOCS = [{"title": "gRPC 문서: Core concepts (RPC 종류)", "url": "https://grpc.io/docs/what-is-grpc/core-concepts/"},
        {"title": "Protocol Buffers 문서: Encoding", "url": "https://protobuf.dev/programming-guides/encoding/"},
        {"title": "curl 문서: --parallel", "url": "https://curl.se/docs/manpage.html#-Z"}]
NOTE = '이 터미널의 `http://localhost:8080` 은 실습 서버이고, 받은 요청은 `/var/log/commlab/http.log` 에 한 줄씩 남습니다.'
GNOTE = ('이 터미널의 `localhost:50051` 은 gRPC 재고 서비스(`lab.Inventory`, 평문, 리플렉션 켬)입니다. 호출 기록은 `/var/log/commlab/grpc.log` 에 남습니다. '
         'proto 원본은 `/opt/commlab/proto/inventory.proto` 입니다.')

b = SetBuilder(1661, '통신 방식 고르기 2: 병렬 호출, 스트리밍 한 번, JSON 대 protobuf',
               '같은 일을 다른 방식으로 하면 무엇이 달라지는지 직접 잽니다. 서로 기다릴 필요 없는 호출을 동시에 보내 응답 시간을 줄이고, '
               '여러 번의 단건 호출을 서버 스트리밍 한 번으로 바꾸고, 같은 데이터를 JSON 과 protobuf 로 만들어 크기를 비교합니다. '
               '이벤트로 알리기, 웹훅, 브라우저와 gRPC 같은 선택 기준도 정리합니다.',
               'linux-comm', '서비스 간 통신', 185, 55, '⚖️', DOCS, 1661)
b.use_case = '느린 API 를 "더 빠른 서버" 없이 호출 방식만 바꿔 줄이고, REST·gRPC·이벤트 중 무엇을 쓸지 숫자로 설명할 수 있어요.'

b.choice('주문 완료 뒤 할 일이 셋일 때',
         '주문이 끝나면 메일 발송, 포인트 적립, 통계 집계를 해야 합니다. 셋 다 주문 응답에 결과가 필요하지 않고, 하나가 죽어도 주문은 성공해야 합니다. 알맞은 방식은?',
         '주문 서비스가 세 곳의 응답을 기다려야 하는지 생각해 보세요.',
         ['"주문 완료" 이벤트를 발행하고 세 서비스가 각자 구독한다', '주문 API 안에서 세 서비스를 차례로 HTTP 호출한다', '세 서비스를 gRPC 로 동시에 부르고 모두 기다린다', '세 서비스가 주문 DB 를 1초마다 조회하게 한다'], 0,
         '응답에 결과가 필요 없고 실패가 주문을 막으면 안 되는 일은 이벤트로 알리는 것이 맞습니다. 주문 서비스는 받는 쪽을 몰라도 되고, 받는 쪽이 죽어 있어도 돌아와서 처리합니다. '
         '동기 호출(차례로든 동시든)은 가장 느리거나 죽은 서비스에 주문이 묶입니다. DB 조회는 결합도가 높고 지연·부하가 큽니다.')
b.choice('외부 결제사의 결과 받기',
         '외부 결제사가 결제 결과를 알려 주는 방법으로 웹훅(결제사가 우리 URL 로 POST)을 쓰기로 했습니다. 함께 해야 할 것으로 가장 알맞은 것은?',
         '웹훅은 인터넷의 누구나 우리 URL 로 보낼 수 있고, 결제사가 보낸 것이 유실될 수도 있습니다.',
         ['서명을 검증하고, 못 받은 건은 조회로 맞춘다', '웹훅만 믿고 결제사 조회 API 는 쓰지 않는다', '웹훅 URL 을 비밀로 해 두면 검증은 필요 없다', '받은 웹훅을 처리한 뒤에 200 을 늦게 돌려준다'], 0,
         '웹훅은 위조될 수 있으니 결제사가 준 비밀 키로 만든 서명(HMAC)을 확인합니다. 전달이 실패하거나 늦을 수 있으니 주기적으로 조회 API 로 상태를 맞추는 보정 작업을 둡니다. '
         '처리는 빨리 받은 것만 기록하고 200 을 돌려준 뒤 따로 처리해야 결제사의 재전송(같은 이벤트 중복)이 줄어듭니다. 중복은 이벤트 id 로 거릅니다.')
b.choice('브라우저에서 gRPC 서비스 부르기',
         '사내 gRPC 서비스를 웹 화면(브라우저 JavaScript)에서 직접 부르고 싶습니다. 맞는 설명은?',
         '브라우저 fetch 는 HTTP/2 프레임과 트레일러를 직접 다루게 해 주지 않습니다.',
         ['gRPC-Web 과 이를 바꿔 주는 프록시(Envoy 등)가 필요하다', '브라우저는 HTTP/2 를 쓰므로 gRPC 를 그대로 부를 수 있다', 'WebSocket 을 열면 gRPC 메시지를 그대로 주고받을 수 있다', 'protobuf 를 JSON 으로 바꾸면 gRPC 서버가 그대로 받아 준다'], 0,
         '표준 gRPC 는 HTTP/2 트레일러에 상태를 담는데 브라우저 API 로는 읽을 수 없습니다. 그래서 gRPC-Web 형식으로 보내고 Envoy 같은 프록시가 표준 gRPC 로 바꿉니다(클라이언트 스트리밍·양방향은 제한). '
         '화면용으로는 REST/JSON 게이트웨이(grpc-gateway)를 두거나 처음부터 REST 를 쓰기도 합니다.')
b.fill('URL 여러 개를 동시에 받기',
       'curl 한 번으로 세 URL 을 **동시에**(최대 3개씩) 받으려 합니다. 빈칸을 채우세요.',
       'curl 7.66 부터 있는 옵션입니다. 짧게는 `-Z`.',
       'curl -s {0} {1} 3 localhost:8080/slow?ms=500 localhost:8080/slow?ms=400 localhost:8080/slow?ms=300',
       ['--parallel', '--parallel-max', '--retry', '--max-time', '--next', '--compressed'], [0, 1],
       '`--parallel`(-Z) 은 URL 들을 동시에 받고 `--parallel-max` 로 동시 개수를 정합니다(기본 50). 위 명령은 약 0.5초에 끝나고, 차례로 받으면 1.2초입니다. '
       '셸에서는 `curl ... & curl ... & wait` 로도 같은 일을 합니다.')

# ---- 실습 1: 순차 → 병렬
CHECKOUT = '''#!/bin/sh
# 주문 확인 화면에 필요한 세 가지를 차례로 가져와 /srv/lab/out/ 에 저장하고 합쳐 찍는다.
# (실습 서버의 /slow 가 각 서비스 역할: 가격 0.7초, 재고 0.6초, 배송비 0.5초)
mkdir -p /srv/lab/out
curl -s "localhost:8080/slow?ms=700" > /srv/lab/out/price.json
curl -s "localhost:8080/slow?ms=600" > /srv/lab/out/stock.json
curl -s "localhost:8080/slow?ms=500" > /srv/lab/out/ship.json
cat /srv/lab/out/price.json /srv/lab/out/stock.json /srv/lab/out/ship.json
'''
PAR = ('rm -rf /srv/lab/out; B=$(wc -l < /var/log/commlab/http.log); S=$(date +%s%N); timeout 5 sh /srv/lab/checkout.sh > /var/tmp/.co 2>/dev/null; E=$(date +%s%N); '
       'MS=$(( (E - S) / 1000000 )); A=$(tail -n +$((B + 1)) /var/log/commlab/http.log | grep -c "GET /slow?ms="); '
       '[ $MS -lt 1100 ] && [ "$A" = 3 ] && '
       '[ "$(jq -r .slept_ms /srv/lab/out/price.json /srv/lab/out/stock.json /srv/lab/out/ship.json | tr "\\n" " ")" = "700 600 500 " ] && '
       '[ "$(jq -r .slept_ms /var/tmp/.co | tr "\\n" " ")" = "700 600 500 " ]')
b.nt('서로 기다릴 필요 없는 호출을 동시에 보내기',
     NOTE + '\n\n`/srv/lab/checkout.sh` 는 주문 확인 화면에 필요한 가격·재고·배송비를 **차례로** 가져와 약 1.8초가 걸립니다. 세 호출은 서로의 결과가 필요 없습니다.\n\n'
     '세 호출을 동시에 보내 **1.1초 안에** 끝나게 고치세요. 저장하는 파일(`/srv/lab/out/price.json`, `stock.json`, `ship.json`)과 마지막에 찍는 순서(가격, 재고, 배송비)는 그대로여야 합니다.',
     '셸에서 명령 끝에 `&` 를 붙이면 기다리지 않고 다음 줄로 갑니다. 셋을 모두 띄운 뒤 `wait` 로 기다렸다가 합쳐 찍으세요.',
     "cat > /srv/lab/checkout.sh <<'EOF'\n#!/bin/sh\nmkdir -p /srv/lab/out\n"
     'curl -s "localhost:8080/slow?ms=700" > /srv/lab/out/price.json &\ncurl -s "localhost:8080/slow?ms=600" > /srv/lab/out/stock.json &\n'
     'curl -s "localhost:8080/slow?ms=500" > /srv/lab/out/ship.json &\nwait      # 가장 느린 것(0.7초)만큼 걸린다\n'
     'cat /srv/lab/out/price.json /srv/lab/out/stock.json /srv/lab/out/ship.json\nEOF\ntime sh /srv/lab/checkout.sh\n\n'
     '# 응답 시간이 합(1.8초)에서 최댓값(0.7초)으로 준다. 단, 동시에 보내면 받는 쪽 부하가 순간적으로 몰리고, 하나가 실패했을 때 나머지를 어떻게 할지(취소·부분 응답)를 정해야 한다',
     setup('http', files={f'{L}/checkout.sh': CHECKOUT}),
     [chk('세 호출을 한 번씩, 1.1초 안에 받아 순서대로 찍는다', PAR)])

# ---- 실습 2: 단건 호출 N번 → 서버 스트리밍 한 번
ITEMS2 = r'''python3 - <<'PY'
import json, random
cats = ['desk'] * 18 + ['parts'] * 8 + ['light'] * 6
random.shuffle(cats)
items = []
for k, c in enumerate(cats):
    items.append({'id': '%s-%03d' % ('ABCDEFGH'[k % 8], 100 + k), 'name': 'item%d' % k, 'category': c, 'stock': random.randint(1, 90), 'price': random.randint(1, 99) * 1000})
json.dump(items, open('/srv/lab/items.json', 'w'))
desk = sorted([i for i in items if i['category'] == 'desk'], key=lambda i: i['id'])
open('/srv/lab/desk_ids.txt', 'w').write(''.join(i['id'] + '\n' for i in desk))
open('/var/tmp/.lab_ans', 'w').write(''.join('%s %d\n' % (i['id'], i['stock']) for i in desk))
PY
'''
REPORT = '''#!/bin/sh
# desk 분류 상품의 재고 보고서: /srv/lab/stock.txt 에 "id 재고" 를 id 순으로 적는다.
# 지금은 상품마다 GetItem 을 한 번씩 부른다.
: > /srv/lab/stock.txt
while read -r id; do
  grpcurl -plaintext -d "{\\"id\\": \\"$id\\"}" localhost:50051 lab.Inventory/GetItem | jq -r '"\\(.id) \\(.stock)"' >> /srv/lab/stock.txt
done < /srv/lab/desk_ids.txt
'''
STR = ('B=$(wc -l < /var/log/commlab/grpc.log); timeout 10 sh /srv/lab/report.sh >/dev/null 2>&1; '
       'tail -n +$((B + 1)) /var/log/commlab/grpc.log > /var/tmp/.g; '
       '[ "$(grep -c " ListItems OK n=18 " /var/tmp/.g)" = 1 ] && [ "$(grep -c . /var/tmp/.g)" = 1 ] && '
       '[ "$(cat /srv/lab/stock.txt)" = "$(cat /var/tmp/.lab_ans)" ]')
b.nt('상품마다 부르던 재고 조회를 스트리밍 한 번으로',
     GNOTE + '\n\n`/srv/lab/report.sh` 는 desk 분류 상품 18개의 재고를 `GetItem` 으로 **하나씩 18번** 불러 `/srv/lab/stock.txt` 에 적습니다. '
     '같은 결과를 **gRPC 호출 한 번**으로 만들도록 고치세요. `stock.txt` 의 형식(`id 재고`, id 순)은 그대로입니다.\n\n'
     '채점은 `report.sh` 를 실행해 grpc.log 에 새로 남은 호출이 딱 하나(`ListItems ... n=18`)인지와 `stock.txt` 를 봅니다.',
     '`inventory.proto` 를 보면 분류 하나의 상품을 흘려보내는 서버 스트리밍 RPC 가 있습니다. grpcurl 은 스트림의 메시지마다 JSON 객체를 하나씩 찍고, jq 는 객체마다 같은 식을 적용합니다.',
     "cat > /srv/lab/report.sh <<'EOF'\n#!/bin/sh\n"
     'grpcurl -plaintext -d \'{"category": "desk"}\' localhost:50051 lab.Inventory/ListItems | jq -r \'"\\(.id) \\(.stock)"\' > /srv/lab/stock.txt\nEOF\n'
     'time sh /srv/lab/report.sh; tail -3 /var/log/commlab/grpc.log\n\n'
     '# 단건 호출 N번은 왕복 지연이 N번 쌓이고(N+1 문제와 같은 모양), 서버 스트리밍은 한 번 열어 흘려받는다. '
     '목록이 아주 크면 페이지 나누기보다 스트리밍이 메모리에 유리하고, 작으면 단항 RPC 하나로 목록을 돌려주는 것(ListItemsResponse)도 좋다',
     setup('grpc', body=ITEMS2, files={f'{L}/report.sh': REPORT}),
     [chk('gRPC 호출 한 번으로 같은 보고서를 만든다', STR)])

# ---- 실습 3: JSON 대 protobuf 크기
ITEMS3 = r'''python3 - <<'PY'
import json, random
names = ['keyboard', 'monitor-arm', 'usb-c-hub', 'desk-lamp', 'cable-tray']
items = []
for k in range(3):
    items.append({'id': 'Z-%d' % random.randint(100, 999), 'name': random.choice(names), 'category': random.choice(['desk', 'parts']),
                  'stock': random.randint(1, 300), 'price': random.randint(1, 900) * 1000})
open('/srv/lab/items3.jsonl', 'w').write(''.join(json.dumps(i, separators=(',', ':')) + '\n' for i in items))
PY
'''
SZ_PY = r'''import json, subprocess, sys
sys.path.insert(0, '/opt/commlab/gen')
import inventory_pb2 as pb
exp = []
for line in open('/srv/lab/items3.jsonl'):
    d = json.loads(line)
    j = len(line.rstrip('\n').encode())
    p = len(pb.Item(id=d['id'], name=d['name'], category=d['category'], stock=d['stock'], price=d['price']).SerializeToString())
    exp.append('%s %d %d' % (d['id'], j, p))
got = [l.split() for l in open('/srv/lab/size.txt').read().split('\n') if l.strip()]
sys.exit(0 if [' '.join(g) for g in got] == exp else 1)
'''
import base64
SZ = f'[ -s /srv/lab/size.txt ] && python3 -c "$(echo {base64.b64encode(SZ_PY.encode()).decode()} | base64 -d)"'
b.nt('같은 상품을 JSON 과 protobuf 로 만들어 크기 재기',
     '`/srv/lab/items3.jsonl` 에 상품 3개가 한 줄에 하나씩 **압축 JSON**(공백 없음)으로 들어 있습니다. 각 상품을 `/opt/commlab/proto/inventory.proto` 의 `lab.Item` 메시지로 인코딩해 크기를 비교하세요.\n\n'
     '`/srv/lab/size.txt` 에 상품마다 한 줄씩, 파일 순서대로 적습니다.\n```\nid JSON바이트 protobuf바이트\n```\n'
     '- JSON 바이트: 그 줄의 길이(줄바꿈 제외)\n- protobuf 바이트: 같은 값을 `lab.Item` 으로 인코딩한 결과의 길이\n\n'
     'protobuf 컴파일러는 `python3 -m grpc_tools.protoc` 로 씁니다.',
     '`protoc --encode=lab.Item -I /opt/commlab/proto inventory.proto` 는 표준 입력으로 텍스트 형식(`id: "Z-1" name: "x" stock: 3 ...`)을 받아 바이너리를 찍습니다. '
     'jq 로 JSON 한 줄을 텍스트 형식으로 바꾸고 `wc -c` 로 세세요. JSON 줄 길이는 `printf %s "$line" | wc -c`.',
     'while read -r line; do\n'
     '  t=$(echo "$line" | jq -r \'"id: \\"\\(.id)\\" name: \\"\\(.name)\\" category: \\"\\(.category)\\" stock: \\(.stock) price: \\(.price)"\')\n'
     '  p=$(echo "$t" | python3 -m grpc_tools.protoc --encode=lab.Item -I /opt/commlab/proto inventory.proto | wc -c)\n'
     '  echo "$(echo "$line" | jq -r .id) $(printf %s "$line" | wc -c) $p"\ndone < /srv/lab/items3.jsonl > /srv/lab/size.txt\ncat /srv/lab/size.txt\n\n'
     '# protobuf 는 필드 이름 대신 번호(1바이트 태그)를, 숫자는 가변 길이 정수로 보낸다. 그래서 보통 JSON 의 절반 아래다. '
     '대신 스키마(.proto) 없이는 읽을 수 없다. gzip 을 걸면 차이가 줄어들기도 하니, 크기만이 아니라 스키마 관리·디버깅 편의까지 보고 고른다',
     setup('', after=ITEMS3),
     [chk('세 상품의 JSON·protobuf 크기가 맞다', SZ)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''# 줄 끝의 & 는 끝나기를 기다리지 않고 다음으로 넘어가게 한다. wait 가 셋이 모두 끝날 때까지 기다린다
```edit /srv/lab/checkout.sh
-curl -s "localhost:8080/slow?ms=700" > /srv/lab/out/price.json
-curl -s "localhost:8080/slow?ms=600" > /srv/lab/out/stock.json
-curl -s "localhost:8080/slow?ms=500" > /srv/lab/out/ship.json
+curl -s "localhost:8080/slow?ms=700" > /srv/lab/out/price.json &
+curl -s "localhost:8080/slow?ms=600" > /srv/lab/out/stock.json &
+curl -s "localhost:8080/slow?ms=500" > /srv/lab/out/ship.json &
+wait
 cat /srv/lab/out/price.json /srv/lab/out/stock.json /srv/lab/out/ship.json
```

time sh /srv/lab/checkout.sh

# 응답 시간이 합(1.8초)에서 최댓값(0.7초)으로 준다. 단, 동시에 보내면 받는 쪽 부하가 순간적으로 몰리고, 하나가 실패했을 때 나머지를 어떻게 할지(취소·부분 응답)를 정해야 한다''',
    6: '''# 분류를 주면 상품을 하나씩 흘려보내 주는 메서드가 있는지 본다
grpcurl -plaintext localhost:50051 describe lab.Inventory
grpcurl -plaintext localhost:50051 describe lab.ListRequest

# 18번 부르던 루프를 ListItems 한 번으로 바꾼다
```edit /srv/lab/report.sh
-: > /srv/lab/stock.txt
-while read -r id; do
-  grpcurl -plaintext -d "{\\"id\\": \\"$id\\"}" localhost:50051 lab.Inventory/GetItem | jq -r '"\\(.id) \\(.stock)"' >> /srv/lab/stock.txt
-done < /srv/lab/desk_ids.txt
+grpcurl -plaintext -d '{"category": "desk"}' localhost:50051 lab.Inventory/ListItems | jq -r '"\\(.id) \\(.stock)"' > /srv/lab/stock.txt
```

time sh /srv/lab/report.sh
tail -n 3 /var/log/commlab/grpc.log

# 단건 호출 N번은 왕복 지연이 N번 쌓이고(N+1 문제와 같은 모양), 서버 스트리밍은 한 번 열어 흘려받는다. 목록이 아주 크면 페이지 나누기보다 스트리밍이 메모리에 유리하고, 작으면 단항 RPC 하나로 목록을 돌려주는 것(ListItemsResponse)도 좋다''',
    7: EX + '''cat /srv/lab/items3.jsonl

# JSON 의 크기: 줄마다 줄바꿈을 빼고 센다
head -n 1 /srv/lab/items3.jsonl | tr -d '\\n' | wc -c
sed -n 2p /srv/lab/items3.jsonl | tr -d '\\n' | wc -c
sed -n 3p /srv/lab/items3.jsonl | tr -d '\\n' | wc -c

# protobuf 의 크기: 같은 값을 "이름: 값" 으로 적어 lab.Item 으로 인코딩하고 센다
cd /opt/commlab/proto
echo 'id: "Z-956" name: "desk-lamp" category: "desk" stock: 54 price: 379000' | python3 -m grpc_tools.protoc --encode=lab.Item -I . inventory.proto | wc -c
echo 'id: "Z-119" name: "keyboard" category: "parts" stock: 217 price: 81000' | python3 -m grpc_tools.protoc --encode=lab.Item -I . inventory.proto | wc -c
echo 'id: "Z-875" name: "desk-lamp" category: "parts" stock: 297 price: 416000' | python3 -m grpc_tools.protoc --encode=lab.Item -I . inventory.proto | wc -c

cat > /srv/lab/size.txt <<'EOF'
Z-956 77 30
Z-119 77 31
Z-875 79 32
EOF

# protobuf 는 필드 이름 대신 번호(1바이트 태그)를, 숫자는 가변 길이 정수로 보낸다. 그래서 보통 JSON 의 절반 아래다. 대신 스키마(.proto) 없이는 읽을 수 없다. gzip 을 걸면 차이가 줄어들기도 하니, 크기만이 아니라 스키마 관리·디버깅 편의까지 보고 고른다''',
})

if __name__ == '__main__':
    preview(b)
