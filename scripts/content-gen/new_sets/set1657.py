import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup
# 세트 1657: 서비스 간 통신 단원 181(gRPC) 두 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# 1651 은 리플렉션·서버 스트리밍·데드라인·메타데이터였다. 여기서는 protobuf 바이너리 읽기(--decode, --decode_raw), 모르는 필드가 섞인 새 메시지,
#   필드 번호를 지키는 proto 바꾸기(reserved), 양방향 스트리밍(Chat)을 다룬다.
# 샌드박스 linux-comm: protoc 는 pip 의 grpcio-tools(python3 -m grpc_tools.protoc, libprotoc 28.1)로 쓴다. proto 원본은 /opt/commlab/proto/inventory.proto.
#   setup 이 파이썬 protobuf 로 바이너리 메시지를 만들고, 새 버전 필드(6·7)는 와이어 형식을 손으로 붙인다(태그 = 번호<<3 | 형식).
# 실제로 확인한 것: protoc --decode=lab.Item 은 proto 에 없는 필드를 "6: 1500" 처럼 번호로 보여 준다. grpcurl -d @ 에 JSON 여러 개를 주면 Chat 이 메시지마다 답하고 grpc.log 에 "Chat OK n=개수".

DOCS = [{"title": "Protocol Buffers: Encoding", "url": "https://protobuf.dev/programming-guides/encoding/"},
        {"title": "Protocol Buffers: Updating A Message Type", "url": "https://protobuf.dev/programming-guides/proto3/#updating"},
        {"title": "gRPC 문서: Core concepts (스트리밍 종류)", "url": "https://grpc.io/docs/what-is-grpc/core-concepts/"}]
PROTOC = 'python3 -m grpc_tools.protoc'
NOTE = ('이 터미널에서 protobuf 컴파일러는 `python3 -m grpc_tools.protoc` 로 씁니다(별칭으로 `protoc` 를 만들어 써도 됩니다). '
        '서비스 정의는 `/opt/commlab/proto/inventory.proto`(패키지 `lab`, 메시지 `Item{id=1, name=2, category=3, stock=4, price=5}` 등)입니다.')

MK_ITEM = r'''python3 - <<'PY'
import random, sys
sys.path.insert(0, '/opt/commlab/gen')
import inventory_pb2 as pb
names = ['keyboard', 'monitor', 'router', 'dock', 'lamp', 'switch']
it = pb.Item(id='X-%d' % random.randint(100, 999), name=random.choice(names), category=random.choice(['desk', 'net']),
             stock=random.randint(1, 90), price=random.randint(50, 900) * 100)
raw = it.SerializeToString()
disc = random.randint(1, 30) * 100
note = random.choice(['clearance', 'bundle', 'member'])
# 새 버전 앱이 보낸 필드: 6 = int32 discount(varint), 7 = string promo(길이 구분)
def varint(n):
    out = b''
    while True:
        b = n & 0x7f; n >>= 7
        if n: out += bytes([b | 0x80])
        else: return out + bytes([b])
newer = raw + varint(6 << 3 | 0) + varint(disc) + varint(7 << 3 | 2) + varint(len(note)) + note.encode()
open('/srv/lab/item.bin', 'wb').write(raw)
open('/srv/lab/item_v2.bin', 'wb').write(newer)
open('/var/tmp/.lab_ans1', 'w').write('%s %d\n' % (it.name, it.price))
open('/var/tmp/.lab_ans2', 'w').write('%d %d %s\n' % (it.price, disc, note))
PY
'''

b = SetBuilder(1657, 'gRPC 2: protobuf 바이너리 읽기, 모르는 필드, 필드 번호 지키기, 양방향 스트림',
               'gRPC 가 주고받는 protobuf 메시지를 바이너리 그대로 읽어 봅니다. proto 로 디코드하고, 새 버전 앱이 보낸 모르는 필드를 번호로 찾아내고, '
               '이미 배포된 클라이언트를 깨지 않게 메시지 정의를 바꾸고(필드 번호·reserved), 양방향 스트리밍으로 메시지를 주고받습니다.',
               'linux-comm', '서비스 간 통신', 181, 25, '🧬', DOCS, 1657)
b.use_case = 'gRPC·protobuf 메시지 정의를 바꿀 때 기존 클라이언트를 깨지 않는 규칙을 지키고, 문제가 생기면 바이너리 메시지를 직접 디코드해 확인할 수 있어요.'

b.choice('필드 이름 대신 번호가 오가는 이유',
         'protobuf 바이너리에는 필드 이름(`price`)이 없고 번호(5)와 값만 들어 있습니다. 그래서 생기는 규칙으로 맞는 것은?',
         '받는 쪽은 번호를 보고 어느 필드인지 압니다.',
         ['배포된 필드의 번호는 바꾸거나 다시 쓰면 안 된다', '필드 이름을 바꾸면 기존 클라이언트가 모두 깨진다', '필드는 번호 순서대로 보내지 않으면 무시된다', '번호가 큰 필드일수록 메시지가 작아진다'], 0,
         '와이어에는 (번호, 형식) 태그와 값만 있으므로 이름은 바꿔도 호환됩니다(JSON 변환은 예외). 번호를 바꾸거나 지운 번호를 다른 뜻으로 다시 쓰면 옛 클라이언트가 엉뚱한 값을 읽습니다. '
         '그래서 지운 필드는 `reserved` 로 번호·이름을 막아 둡니다. 1~15 번은 태그가 1바이트라 자주 쓰는 필드에 줍니다.')
b.choice('모르는 필드를 받았을 때',
         '옛 버전 서버가 새 버전 앱에서 필드 6(`discount`)이 붙은 Item 을 받았습니다. proto3 의 동작으로 맞는 것은?',
         'protobuf 가 앞뒤 호환을 어떻게 지키는지 생각해 보세요.',
         ['모르는 필드는 건너뛰고(보존하고) 아는 필드만 읽는다', '모르는 필드가 있으면 디코드 오류로 요청을 거절한다', '모르는 필드 값을 가장 가까운 번호 필드에 넣는다', '메시지 전체를 기본값으로 비워서 읽는다'], 0,
         '태그에 형식(varint·길이 구분 등)이 있어 모르는 필드도 길이를 알고 건너뜁니다. 3.5 부터는 모르는 필드를 보존해 다시 직렬화할 때 그대로 넘깁니다. '
         '그래서 필드를 **추가**하는 것은 앞뒤로 호환됩니다. 다만 옛 쪽은 그 값을 모르니 업무 의미는 따로 맞춰야 합니다.')
b.choice('스트리밍 종류 고르기',
         '센서 게이트웨이가 측정값 수천 개를 보내고, 서버는 다 받은 뒤 "몇 개 저장했는지" 한 번만 답하면 됩니다. 알맞은 gRPC 메서드 모양은?',
         '누가 여러 번 보내고 누가 한 번 답하는지 보세요.',
         ['rpc Upload(stream Reading) returns (Summary)', 'rpc Upload(Reading) returns (stream Summary)', 'rpc Upload(Reading) returns (Summary)', 'rpc Upload(stream Reading) returns (stream Summary)'], 0,
         '클라이언트가 여러 번 보내고 서버가 한 번 답하면 클라이언트 스트리밍(`stream` 이 요청 쪽)입니다. 서버 스트리밍은 반대, 양방향은 둘 다 stream 입니다. '
         '단건 RPC 를 수천 번 부르는 것보다 연결·머리글 비용이 적고, 양방향은 채팅처럼 주고받는 순서가 섞일 때 씁니다.')
b.fill('지운 필드 막아 두기',
       '`Item` 에서 `stock`(4번)을 없애고 `location` 을 새로 넣습니다. 옛 클라이언트가 깨지지 않게 빈칸을 채우세요.',
       '지운 번호·이름을 다시 쓰지 못하게 막는 키워드와, location 에 줄 새 번호입니다(지금 가장 큰 번호는 5).',
       'message Item {\n  {0} 4;\n  {0} "stock";\n  string id = 1;\n  string name = 2;\n  string category = 3;\n  int64 price = 5;\n  string location = {1};\n}',
       ['reserved', '6', 'deprecated', '4', 'optional', '0'], [0, 1],
       '`reserved 4; reserved "stock";` 로 막으면 나중에 누가 4번을 다른 뜻으로 쓰려 할 때 protoc 가 오류를 냅니다. 새 필드는 한 번도 쓰지 않은 번호(6)를 줍니다. '
       '0 은 쓸 수 없는 번호이고, `deprecated` 는 필드를 남긴 채 쓰지 말라고 표시하는 옵션입니다.')

# ---- 실습 1: 바이너리 Item 디코드
b.nt('protobuf 바이너리 메시지 읽기',
     NOTE + '\n\n`/srv/lab/item.bin` 은 서비스 사이에서 잡아 낸 `lab.Item` 메시지 바이너리입니다(`xxd /srv/lab/item.bin` 으로 보면 읽기 어렵습니다). '
     'proto 정의로 디코드해 상품 `name` 과 `price` 를 `/srv/lab/item.txt` 에 `name price` 한 줄로 적으세요.',
     '`protoc --decode=패키지.메시지 -I proto폴더 proto파일 < 바이너리` 는 사람이 읽는 텍스트 형식으로 찍어 줍니다.',
     f'{PROTOC} --decode=lab.Item -I /opt/commlab/proto inventory.proto < /srv/lab/item.bin\n'
     f"{PROTOC} --decode=lab.Item -I /opt/commlab/proto inventory.proto < /srv/lab/item.bin | awk -F': ' '/^name/{{gsub(/\"/, \"\", $2); n=$2}} /^price/{{p=$2}} END{{print n, p}}' > /srv/lab/item.txt\n"
     'cat /srv/lab/item.txt\n\n# 바이너리에는 이름이 없고 번호만 있다. proto 가 있어야 번호를 이름으로 바꿀 수 있다(없으면 --decode_raw)',
     setup('', after=MK_ITEM),
     [chk('name 과 price 가 맞다', '[ "$(awk \'NF{print $1, $2}\' /srv/lab/item.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_ans1)" ]')])

# ---- 실습 2: 모르는 필드
b.nt('새 버전 앱이 보낸 모르는 필드 찾기',
     NOTE + '\n\n`/srv/lab/item_v2.bin` 은 **새 버전** 앱이 보낸 `lab.Item` 입니다. 새 버전 proto 는 아직 받지 못했는데, 기획 문서에는 이렇게만 적혀 있습니다:\n'
     '- 필드 6: 할인 금액(정수)\n- 필드 7: 프로모션 이름(문자열)\n\n'
     '지금 proto 로 디코드해 보고, `/srv/lab/v2.txt` 에 `price 할인금액 프로모션이름` 한 줄로 적으세요.',
     '`--decode` 는 proto 에 없는 필드를 번호로 보여 줍니다. proto 없이 번호만으로 보는 `--decode_raw` 도 비교해 보세요.',
     f'{PROTOC} --decode=lab.Item -I /opt/commlab/proto inventory.proto < /srv/lab/item_v2.bin     # 6: ..., 7: "..."\n'
     f'{PROTOC} --decode_raw < /srv/lab/item_v2.bin\n'
     f"{PROTOC} --decode=lab.Item -I /opt/commlab/proto inventory.proto < /srv/lab/item_v2.bin | awk -F': ' '/^price/{{p=$2}} /^6:/{{d=$2}} /^7:/{{gsub(/\"/, \"\", $2); m=$2}} END{{print p, d, m}}' > /srv/lab/v2.txt\n"
     'cat /srv/lab/v2.txt\n\n# 옛 proto 로도 디코드가 실패하지 않는다. 필드를 추가하는 변경은 앞뒤로 호환된다',
     setup('', after=MK_ITEM),
     [chk('price·할인·프로모션이 맞다', '[ "$(awk \'NF{print $1, $2, $3}\' /srv/lab/v2.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_ans2)" ]')])

# ---- 실습 3: 호환되게 proto 고치기
V2 = '''syntax = "proto3";
package lab;

// 동료가 고친 새 버전. 창고 위치를 넣으면서 재고를 뺐다.
message Item {
  string id = 1;
  string name = 2;
  string category = 3;
  string location = 4;
  string price = 5;
}
'''
import base64
CHK3_PY = r'''from google.protobuf import descriptor_pb2
fs = descriptor_pb2.FileDescriptorSet(); fs.ParseFromString(open('/tmp/.d.pb', 'rb').read())
m = [x for x in fs.file[0].message_type if x.name == 'Item'][0]
f = {x.name: (x.number, x.type) for x in m.field}
T = descriptor_pb2.FieldDescriptorProto
ok = (f.get('id') == (1, T.TYPE_STRING) and f.get('name') == (2, T.TYPE_STRING) and f.get('category') == (3, T.TYPE_STRING)
      and f.get('price') == (5, T.TYPE_INT64) and 'location' in f and f['location'][1] == T.TYPE_STRING and f['location'][0] > 5
      and any(r.start <= 4 < r.end for r in m.reserved_range) and 'stock' in m.reserved_name and 'stock' not in f)
raise SystemExit(0 if ok and fs.file[0].package == 'lab' else 1)
'''
CHK3 = ('cd /srv/lab && python3 -m grpc_tools.protoc -I /srv/lab --descriptor_set_out=/tmp/.d.pb item_v2.proto 2>/dev/null && '
        'python3 -c "$(echo ' + base64.b64encode(CHK3_PY.encode()).decode() + ' | base64 -d)"')
b.nt('기존 클라이언트를 깨는 proto 바로잡기',
     NOTE + '\n\n동료가 `/srv/lab/item_v2.proto` 를 고쳤습니다. 창고 위치(`location`)를 넣으며 재고(`stock`)를 뺐고, 가격을 문자열로 바꿨습니다. '
     '그런데 이미 배포된 클라이언트는 원래 정의(`stock = 4` int32, `price = 5` int64)를 씁니다.\n\n'
     '옛 클라이언트와 바이너리가 섞여도 값이 엉뚱하게 읽히지 않게 `item_v2.proto` 를 고치세요.\n'
     '- `stock` 은 빼되, 번호 4 와 이름 `stock` 을 다시 쓰지 못하게 막는다.\n- `location` 은 남기되 지금까지 쓰지 않은 번호로 옮긴다.\n'
     '- `price` 는 원래 형식과 번호로 되돌린다. `id·name·category` 는 그대로.\n\n'
     '`python3 -m grpc_tools.protoc -I /srv/lab --descriptor_set_out=/tmp/x.pb item_v2.proto` 로 컴파일되는지 확인하세요.',
     '같은 번호의 형식을 바꾸면(string 4 ← int32 4, string 5 ← int64 5) 옛 쪽이 길이 구분 값을 varint 자리에서 읽게 됩니다. 빈칸 문제의 `reserved` 를 쓰세요.',
     "cat > /srv/lab/item_v2.proto <<'EOF'\nsyntax = \"proto3\";\npackage lab;\n\nmessage Item {\n  reserved 4;\n  reserved \"stock\";\n"
     "  string id = 1;\n  string name = 2;\n  string category = 3;\n  int64 price = 5;\n  string location = 6;\n}\nEOF\n"
     f'cd /srv/lab && {PROTOC} -I /srv/lab --descriptor_set_out=/tmp/x.pb item_v2.proto && echo compiled\n\n'
     '# 형식을 바꿔야 하면 새 번호로 새 필드를 만들고(예: price_text = 7) 옛 필드는 한동안 함께 채운 뒤 reserved 로 막는다',
     setup('', files={f'{L}/item_v2.proto': V2}),
     [chk('번호·형식이 호환되고 4번과 stock 이 막혔다', CHK3)])

# ---- 실습 4: 양방향 스트리밍
MK_CHAT = r'''python3 - <<'PY'
import json, random
users = ['ann', 'bob', 'cho', 'dan']
words = ['hello', 'ping', 'restock', 'ship', 'cancel', 'status', 'ok', 'later']
n = random.randint(4, 7)
msgs = [{'user': random.choice(users), 'text': ' '.join(random.sample(words, 2)) + ' #%d' % (k + 1)} for k in range(n)]
open('/srv/lab/chat.jsonl', 'w').write(''.join(json.dumps(m) + '\n' for m in msgs))
open('/var/tmp/.lab_ans', 'w').write(''.join('%s said: %s\n' % (m['user'], m['text']) for m in msgs))
open('/var/tmp/.lab_n', 'w').write(str(n))
PY
'''
CHK4 = ('N=$(cat /var/tmp/.lab_n); grep -q " Chat OK n=$N " /var/log/commlab/grpc.log && '
        '[ "$(grep -c " Chat OK " /var/log/commlab/grpc.log)" -ge 1 ] && [ "$(sed "/^$/d" /srv/lab/replies.txt)" = "$(sed "/^$/d" /var/tmp/.lab_ans)" ]')
b.nt('양방향 스트림 하나로 메시지 주고받기',
     NOTE + '\n\n`localhost:50051` 의 `lab.Inventory/Chat` 은 양방향 스트리밍입니다. 보낸 메시지마다 `{"user": "server", "text": "<user> said: <text>"}` 로 답합니다.\n\n'
     '`/srv/lab/chat.jsonl` 의 메시지(한 줄에 하나, `{"user", "text"}`)를 **스트림 하나로 모두** 보내고, 서버가 돌려준 `text` 들을 받은 순서대로 `/srv/lab/replies.txt` 에 한 줄씩 적으세요. '
     '(메시지마다 따로 호출하지 말 것. 서버 기록 `/var/log/commlab/grpc.log` 에 스트림 하나의 메시지 수가 남습니다)',
     'grpcurl 의 `-d @` 는 표준 입력의 JSON 여러 개를 스트림 메시지로 보냅니다. 응답은 메시지마다 JSON 으로 찍히니 `jq -r .text` 로 꺼내세요.',
     'grpcurl -plaintext -d @ localhost:50051 lab.Inventory/Chat < /srv/lab/chat.jsonl | jq -r .text > /srv/lab/replies.txt\n'
     'cat /srv/lab/replies.txt\ntail -1 /var/log/commlab/grpc.log     # Chat OK n=메시지 수\n\n'
     '# 양방향 스트림은 연결(HTTP/2 스트림) 하나에서 양쪽이 아무 때나 보낸다. 이 서버는 받을 때마다 답하지만, 답의 순서·시점은 서비스마다 정할 수 있다',
     setup('grpc', after=MK_CHAT),
     [chk('스트림 하나로 모두 보냈고 답을 순서대로 적었다', CHK4)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''# proto 정의로 바이너리를 풀면 name 과 price 가 보인다
python3 -m grpc_tools.protoc --decode=lab.Item -I /opt/commlab/proto inventory.proto < /srv/lab/item.bin

echo "lamp 17800" > /srv/lab/item.txt

# 바이너리에는 이름이 없고 번호만 있다. proto 가 있어야 번호를 이름으로 바꿀 수 있다(없으면 --decode_raw)''',
    6: EX + '''# proto 에 없는 필드는 이름 대신 번호로 나온다. 6 이 할인 금액, 7 이 프로모션 이름이다
python3 -m grpc_tools.protoc --decode=lab.Item -I /opt/commlab/proto inventory.proto < /srv/lab/item_v2.bin

# price, 6번, 7번 값을 차례로 적는다
echo "71500 1900 clearance" > /srv/lab/v2.txt

# 옛 proto 로도 디코드가 실패하지 않는다. 필드를 추가하는 변경은 앞뒤로 호환된다''',
    7: '''# 뺀 필드의 번호와 이름을 reserved 로 막는다
```edit /srv/lab/item_v2.proto
 message Item {
+  reserved 4;
+  reserved "stock";
   string id = 1;
```

# location 은 쓴 적 없는 6번으로 옮기고, price 는 원래 형식으로 되돌린다
```edit /srv/lab/item_v2.proto
   string category = 3;
-  string location = 4;
-  string price = 5;
+  int64 price = 5;
+  string location = 6;
 }
```

python3 -m grpc_tools.protoc -I /srv/lab --descriptor_set_out=/tmp/x.pb item_v2.proto && echo compiled

# 형식을 바꿔야 하면 새 번호로 새 필드를 만들고(예: price_text = 7) 옛 필드는 한동안 함께 채운 뒤 reserved 로 막는다''',
})

if __name__ == '__main__':
    preview(b)
