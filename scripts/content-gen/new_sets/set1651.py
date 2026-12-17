import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup
# 세트 1651: 서비스 간 통신 단원 181(gRPC) 첫 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md (2026-12-17 Jiho "진행"). 시범 1650 과 같은 방식.
# 샌드박스 linux-comm: setup 이 상품 데이터(/srv/lab/items.json, 문제마다 무작위)를 쓰고 comm-lab-start grpc 로 lab.Inventory(127.0.0.1:50051, 평문, 리플렉션 켬)를 띄운다.
#   서버 기록 /var/log/commlab/grpc.log: "시각 메서드 상태 deadline=받았을 때 남은 초|none rid=x-request-id". 리플렉션 호출은 남지 않는다.
# 실제로 확인한 것(grpcurl 1.9.3, grpcio 1.68.1): grpcurl -d @ 는 표준 입력의 JSON 여러 개를 클라이언트 스트림 메시지로 보낸다(AddStock n=2).
#   -max-time 0.3 으로 slow_ms 1000 을 부르면 "Code: DeadlineExceeded" 로 끝나고(종료 코드 68), 서버 기록에는 CANCELLED deadline=0.30 쯤이 남는다.
#   없는 id 는 "Code: NotFound"(종료 코드 69). -H 'x-request-id: 값' 은 서버 기록의 rid 에 남는다. int64 price 는 JSON 에서 문자열("39000")로 나온다.
# 겹침: 1650(HTTP/2 자체)은 gRPC 를 다루지 않는다. 시스템 설계 분야의 API 설계 세트에 gRPC 개념 퀴즈가 있으나 실습은 없다.

DOCS = [{"title": "gRPC 문서: Core concepts", "url": "https://grpc.io/docs/what-is-grpc/core-concepts/"},
        {"title": "gRPC 문서: Deadlines", "url": "https://grpc.io/docs/guides/deadlines/"},
        {"title": "grpcurl README", "url": "https://github.com/fullstorydev/grpcurl"}]
NOTE = ('이 터미널에는 실습용 gRPC 서버가 `localhost:50051` 에 떠 있습니다(TLS 없음, 서버 리플렉션 켬). '
        '`grpcurl -plaintext localhost:50051 list` 로 서비스를, `describe 이름` 으로 메서드와 메시지 모양을 볼 수 있습니다.')

# 상품 데이터: 분류 3개, 상품 12개, id·재고·값은 문제마다 다르다
ITEMS = r'''python3 - <<'PY'
import json, random
cats = ['desk', 'parts', 'net']
names = ['keyboard', 'mouse', 'monitor', 'cable', 'adapter', 'switch', 'router', 'stand', 'hub', 'lamp', 'fan', 'dock']
ids = random.sample(range(100, 999), 12)
stocks = random.sample(range(0, 81), 12)
items = [dict(id='%s-%d' % ('ABC'[i % 3], ids[i]), name=names[i], category=cats[i % 3], stock=stocks[i], price=random.randint(5, 300) * 100) for i in range(12)]
json.dump(items, open('/srv/lab/items.json', 'w'))
PY
'''

b = SetBuilder(1651, 'gRPC 1: 리플렉션, 스트리밍, 데드라인, 메타데이터',
               '서비스 사이 호출에 많이 쓰는 gRPC 를 grpcurl 로 직접 불러 봅니다. 서버 리플렉션으로 메서드를 찾고, 서버 스트리밍 응답을 모으고, '
               '클라이언트 스트리밍으로 변경을 한 번에 보내고, 데드라인과 상태 코드, 요청 ID 메타데이터를 다룹니다.',
               'linux-comm', '서비스 간 통신', 181, 20, '📡', DOCS, 1651)
b.use_case = 'gRPC 서비스가 응답하지 않거나 느릴 때 grpcurl 로 직접 불러 상태 코드·데드라인·요청 ID 를 확인하고 문제를 좁힐 수 있어요.'

b.choice('REST(JSON) 대신 gRPC 를 고르는 이유',
         '사내 서비스끼리 초당 수천 번 부르는 호출을 REST(JSON over HTTP/1.1)에서 gRPC 로 바꾸려 합니다. 기대할 수 있는 점으로 가장 알맞은 것은?',
         'gRPC 가 무엇 위에서 어떤 형식으로 메시지를 보내는지 떠올려 보세요.',
         ['이진 메시지와 HTTP/2 다중화로 크기·연결 비용이 준다', '브라우저에서 별도 프록시 없이 바로 부를 수 있다', '서버가 죽어도 요청이 저절로 다른 서버로 넘어간다', '메시지 모양을 미리 정하지 않아 필드를 자유롭게 바꾼다'], 0,
         'gRPC 는 Protocol Buffers 로 직렬화한 이진 메시지를 HTTP/2 스트림으로 보냅니다. JSON 보다 작고 빠르게 풀리며, 연결 하나로 여러 호출을 동시에 보냅니다. '
         '반대로 메시지 모양(.proto)을 미리 정해야 하고, 브라우저는 gRPC 를 바로 못 불러 gRPC-Web 같은 프록시가 필요합니다. 장애 조치는 클라이언트·로드밸런서 설정의 몫입니다.')
b.choice('데드라인을 다음 서비스로 넘기기',
         '클라이언트가 주문 서비스 A 를 데드라인 2초로 부르고, A 는 처리 중에 재고 서비스 B 를 부릅니다. A 가 B 를 부를 때 데드라인으로 가장 알맞은 것은?',
         '클라이언트는 2초가 지나면 이미 포기하고 떠납니다.',
         ['받은 데드라인에서 이미 쓴 시간을 뺀 남은 시간', 'B 는 빠르니 데드라인 없이 끝까지 기다린다', '클라이언트와 같은 2초를 B 에도 새로 준다', '실패를 줄이려고 B 에는 30초처럼 넉넉히 준다'], 0,
         '클라이언트가 2초 뒤 포기하면 그 뒤 A·B 가 하는 일은 버려집니다. 그래서 받은 데드라인의 **남은 시간**을 다음 호출로 넘깁니다(데드라인 전파). gRPC 는 서버 쪽에서 남은 시간을 알려 주고, '
         '받은 컨텍스트를 그대로 넘겨 부르면 데드라인이 함께 전달됩니다. 데드라인이 없거나 길면 느린 B 때문에 스레드·연결이 쌓여 장애가 번집니다.')
b.choice('다시 시도해도 되는 상태 코드',
         'gRPC 호출이 실패했습니다. 클라이언트가 **같은 요청을 잠시 뒤 다시 보내는 것이 알맞은** 상태 코드는?',
         '요청 자체가 잘못된 경우와, 서버 쪽이 잠깐 못 받은 경우를 나눠 보세요.',
         ['UNAVAILABLE', 'INVALID_ARGUMENT', 'NOT_FOUND', 'UNAUTHENTICATED'], 0,
         'UNAVAILABLE 은 서버가 잠깐 못 받는 상태(재시작·과부하·연결 끊김)라 백오프를 두고 다시 시도하는 대표 코드입니다. '
         'INVALID_ARGUMENT·NOT_FOUND·UNAUTHENTICATED 는 요청이나 인증이 문제라 같은 요청을 다시 보내도 같은 결과입니다. '
         'DEADLINE_EXCEEDED 는 다시 시도할 수 있지만, 쓰기 요청이면 서버가 이미 처리했을 수 있어 멱등한 경우에만 다시 보냅니다(단원 184).')
b.fill('메타데이터를 붙여 단항 호출',
       '요청 ID 를 메타데이터로 붙여 상품 하나를 조회하는 grpcurl 명령입니다. 빈칸을 채우세요.',
       '하나는 머리글(메타데이터)을 붙이는 옵션, 하나는 "서비스/메서드" 꼴의 호출 대상입니다.',
       "grpcurl -plaintext {0} 'x-request-id: req-42' -d '{\"id\": \"A-100\"}' localhost:50051 {1}",
       ['-H', 'lab.Inventory/GetItem', '-d', 'lab:Inventory:GetItem', '--header-only', 'lab/Inventory/GetItem'], [0, 1],
       '`-H \'이름: 값\'` 은 요청 메타데이터(HTTP/2 머리글)를 붙입니다. 호출 대상은 `패키지.서비스/메서드` 꼴이라 `lab.Inventory/GetItem` 입니다(grpcurl 은 `lab.Inventory.GetItem` 처럼 점으로 써도 받습니다). '
       '요청 ID 를 메타데이터로 넘기면 여러 서비스의 기록을 한 요청 단위로 묶어 볼 수 있습니다.')

# ---- 실습 1: 리플렉션으로 찾고 서버 스트리밍으로 모으기
S1 = setup('grpc', body=ITEMS + r'''C=$(shuf -n1 -e desk parts net); echo $C > /srv/lab/category.txt
python3 -c "import json; it=[i for i in json.load(open('/srv/lab/items.json')) if i['category']=='$C']; print(max(it, key=lambda i: (i['stock'], i['id']))['id'])" > /var/tmp/.lab_top
''')
b.nt('분류에서 재고가 가장 많은 상품 찾기',
     NOTE + '\n\n`/srv/lab/category.txt` 에 적힌 분류의 상품 가운데 **재고(stock)가 가장 많은 상품의 id** 를 `/srv/lab/top.txt` 에 적으세요. '
     '상품 데이터 파일은 보지 말고 서버를 불러 찾으세요. 분류의 상품을 하나씩 흘려보내 주는 메서드가 있습니다.',
     '`list` 로 서비스를, `describe lab.Inventory` 로 메서드를 보세요. 응답이 `stream` 인 메서드는 메시지를 여러 개 돌려줍니다. 받은 JSON 여러 개는 `jq -s` 로 배열 하나로 모을 수 있습니다.',
     'grpcurl -plaintext localhost:50051 list\ngrpcurl -plaintext localhost:50051 describe lab.Inventory\ngrpcurl -plaintext localhost:50051 describe lab.ListRequest\n'
     'C=$(cat /srv/lab/category.txt)\n'
     'grpcurl -plaintext -d "{\\"category\\": \\"$C\\"}" localhost:50051 lab.Inventory/ListItems | jq -s -r \'max_by(.stock).id\' > /srv/lab/top.txt\ncat /srv/lab/top.txt\n\n'
     '# 리플렉션이 켜진 서버는 .proto 파일 없이도 메서드와 메시지 모양을 알려 준다. ListItems 는 서버 스트리밍이라 상품마다 메시지가 하나씩 온다',
     S1,
     [chk('서버의 ListItems 를 불렀다', f'grep -q " ListItems OK" {LOGD}/grpc.log'),
      chk('top.txt 가 그 분류에서 재고가 가장 많은 상품이다', f'[ -s /var/tmp/.lab_top ] && [ "$(tr -d "[:space:]" < {L}/top.txt)" = "$(cat /var/tmp/.lab_top)" ]')])

# ---- 실습 2: 데드라인
S2 = setup('grpc', body=ITEMS + r'''python3 -c "import json; print(json.load(open('/srv/lab/items.json'))[0]['id'])" > /srv/lab/id.txt
''')
b.nt('데드라인을 주고 느린 호출 끊기',
     NOTE + '\n\n`GetItem` 은 요청의 `slow_ms` 만큼 늦게 답합니다(장애를 흉내 내는 값). `/srv/lab/id.txt` 의 상품을 `slow_ms: 3000` 으로 조회하되, '
     '**0.5초 데드라인**을 주어 기다리지 않고 끊으세요. 그 호출이 받은 **상태 코드 이름**(grpcurl 이 `Code:` 뒤에 찍는 글)을 `/srv/lab/code.txt` 에 적으세요.',
     'grpcurl 의 `-max-time` 은 초 단위 데드라인을 요청에 실어 보냅니다(서버도 남은 시간을 압니다).',
     'ID=$(cat /srv/lab/id.txt)\n'
     'grpcurl -plaintext -max-time 0.5 -d "{\\"id\\": \\"$ID\\", \\"slow_ms\\": 3000}" localhost:50051 lab.Inventory/GetItem\n'
     '# ERROR: Code: DeadlineExceeded\n'
     'echo DeadlineExceeded > /srv/lab/code.txt\ntail -1 /var/log/commlab/grpc.log   # 서버는 deadline=0.50 쯤을 받았고, 클라이언트가 떠나 CANCELLED 로 끝냈다\n\n'
     '# 데드라인이 없으면 클라이언트는 3초를 다 기다린다. 데드라인은 서버에도 전달돼 서버가 일을 일찍 멈출 수 있다',
     S2,
     [chk('code.txt 가 데드라인 초과 상태 코드다', f'grep -qixE "(code: *)?(DeadlineExceeded|DEADLINE_EXCEEDED)" {L}/code.txt'),
      chk('서버가 0.5초 안팎의 데드라인을 받은 느린 GetItem 을 중간에 끝냈다',
          f"awk '$2 == \"GetItem\" && $3 == \"CANCELLED\" {{split($4, d, \"=\"); if (d[2] + 0 > 0.3 && d[2] + 0 <= 0.55) ok = 1}} END {{exit !ok}}' {LOGD}/grpc.log")])

# ---- 실습 3: 클라이언트 스트리밍으로 재고 변경을 한 번에
S3 = setup('grpc', body=ITEMS + r'''python3 - <<'PY'
import json, random
items = json.load(open('/srv/lab/items.json'))
pick = random.sample(items, 5)
n = random.randint(7, 11)
lines, stock = [], {i['id']: i['stock'] for i in items}
for _ in range(n):
    it = random.choice(pick); d = random.choice([-3, -2, -1, 1, 2, 4, 5, 10])
    lines.append('%s %d' % (it['id'], d)); stock[it['id']] += d
open('/srv/lab/deltas.txt', 'w').write('\n'.join(lines) + '\n')
open('/var/tmp/.lab_n', 'w').write(str(n))
open('/var/tmp/.lab_final', 'w').write('\n'.join('%s %d' % (k, stock[k]) for k in sorted({p['id'] for p in pick})) + '\n')
PY
''')
FINAL = (f"for id in $(cut -d' ' -f1 /var/tmp/.lab_final); do grpcurl -plaintext -max-time 3 -d \"{{\\\"id\\\": \\\"$id\\\"}}\" localhost:50051 lab.Inventory/GetItem "
         f"| jq -r '\"\\(.id) \\(.stock // 0)\"'; done | sort")
b.nt('재고 변경을 스트림 한 번으로 보내기',
     NOTE + '\n\n입고·출고 기록 `/srv/lab/deltas.txt` 의 각 줄(`상품id 변화량`)을 서버 재고에 반영하세요. 조건: `AddStock` 을 **한 번만 호출**해서 모든 줄을 그 호출의 스트림 메시지로 보냅니다(줄마다 따로 부르지 않기).\n\n'
     '`describe lab.StockDelta` 로 메시지 모양을 보세요.',
     'grpcurl 은 `-d @` 를 주면 표준 입력에서 JSON 메시지를 여러 개 읽어 차례로 보냅니다. 줄을 JSON 으로 바꾸는 데 awk 나 jq -R 을 쓸 수 있습니다.',
     'awk \'{printf "{\\"id\\": \\"%s\\", \\"delta\\": %s}\\n", $1, $2}\' /srv/lab/deltas.txt \\\n  | grpcurl -plaintext -d @ localhost:50051 lab.Inventory/AddStock\n\n'
     '# 응답의 messages 가 줄 수와 같으면 모두 한 호출에 실려 갔다. 클라이언트 스트리밍은 여러 메시지를 보내고 답을 한 번 받는다',
     S3,
     [chk('AddStock 을 한 번 불러 모든 줄을 보냈다', f'[ -s /var/tmp/.lab_n ] && grep -q " AddStock OK n=$(cat /var/tmp/.lab_n) " {LOGD}/grpc.log'),
      chk('바뀐 상품들의 재고가 기록대로다', f'[ "$({FINAL})" = "$(cat /var/tmp/.lab_final)" ]')])

# ---- 실습 4: 요청 ID 메타데이터와 NOT_FOUND
S4 = setup('grpc', body=ITEMS + r'''python3 - <<'PY'
import json, random
items = json.load(open('/srv/lab/items.json'))
have = [i['id'] for i in random.sample(items, 4)]
miss = ['%s-%d' % (random.choice('ABC'), n) for n in random.sample([x for x in range(100, 999) if x not in {int(i['id'][2:]) for i in items}], random.randint(2, 3))]
ids = have + miss; random.shuffle(ids)
open('/srv/lab/ids.txt', 'w').write('\n'.join(ids) + '\n')
open('/var/tmp/.lab_miss', 'w').write('\n'.join(sorted(miss)) + '\n')
PY
echo "chk-$(( 10000 + RANDOM % 89999 ))" > /srv/lab/rid.txt
''')
b.nt('요청 ID 를 붙여 없는 상품 찾기',
     NOTE + '\n\n주문 시스템이 `/srv/lab/ids.txt` 의 상품을 조회하다 몇 개에서 실패했습니다. 각 id 를 `GetItem` 으로 조회해 서버에 **없는 상품**을 찾아 `/srv/lab/missing.txt` 에 한 줄에 하나씩(이름순) 적으세요.\n\n'
     '이번 점검의 호출은 서버 기록에서 골라 볼 수 있게 **모든 호출에 메타데이터 `x-request-id`** 를 `/srv/lab/rid.txt` 의 값으로 붙이세요.',
     '없는 상품은 grpcurl 이 오류 코드와 함께 0 이 아닌 종료 코드로 끝납니다. 메타데이터는 `-H \'이름: 값\'` 입니다.',
     'R=$(cat /srv/lab/rid.txt)\n: > /tmp/miss\n'
     'for id in $(cat /srv/lab/ids.txt); do\n  grpcurl -plaintext -H "x-request-id: $R" -d "{\\"id\\": \\"$id\\"}" localhost:50051 lab.Inventory/GetItem >/dev/null 2>&1 || echo $id >> /tmp/miss\ndone\n'
     'sort /tmp/miss > /srv/lab/missing.txt\ncat /srv/lab/missing.txt\n'
     'grep "rid=$R" /var/log/commlab/grpc.log   # 서버 기록에서 이번 호출만 골라 볼 수 있다\n\n'
     '# 없는 대상은 NOT_FOUND 상태 코드로 온다(HTTP 의 404 와 비슷). 요청 ID 를 메타데이터로 넘기면 여러 서비스의 기록을 한 요청으로 묶어 찾는다',
     S4,
     [chk('missing.txt 가 없는 상품과 정확히 같다', f'[ -s /var/tmp/.lab_miss ] && [ "$(grep -oE "[A-C]-[0-9]+" {L}/missing.txt | sort)" = "$(cat /var/tmp/.lab_miss)" ]'),
      chk('없는 상품마다 요청 ID 를 붙여 조회한 기록이 있다',
          f'R=$(tr -d "[:space:]" < {L}/rid.txt); [ -n "$R" ] && [ "$(grep -c " GetItem NOT_FOUND .* rid=$R$" {LOGD}/grpc.log)" -ge "$(grep -c . /var/tmp/.lab_miss)" ]'),
      chk('있는 상품도 요청 ID 를 붙여 조회했다', f'R=$(tr -d "[:space:]" < {L}/rid.txt); grep -q " GetItem OK .* rid=$R$" {LOGD}/grpc.log')])

if __name__ == '__main__':
    preview(b)
