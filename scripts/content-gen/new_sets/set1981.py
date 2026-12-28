import sys, os, random; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from design_kit import *
from skel_sol import skel
# 세트 1981: 시스템 설계 단원 255(서비스 나누기) 실습. 기록에서 경계를 찾고, 표의 주인을 가리고, 길을 조금씩 옮긴다. docs/specs/spec_system_design_category.md "단원 추가 3".
# 겹침: HAProxy 의 가중치 카나리(로드밸런서 분야). 여기서는 경로와 사용자로 옛 앱과 새 서비스를 가르는 자리만.
rnd = random.Random(1981)
PAIR = {('order', 'coupon'): 46, ('order', 'stock'): 12, ('order', 'member'): 4, ('search', 'stock'): 3, ('notice', 'member'): 2, ('review', 'member'): 5}
def commits():
    out, n = [], 0
    for (a, b_), k in PAIR.items():
        for _ in range(k): out.append({a, b_})
    for m, k in dict(order=20, coupon=6, stock=30, member=25, search=60, notice=18, review=33).items():
        out += [{m}] * k
    rnd.shuffle(out)
    return ''.join(f'c{i:03d} ' + ' '.join(sorted(x)) + '\n' for i, x in enumerate(out, 1))
QS = [('order', 'INSERT INTO orders (id, member_id) VALUES (?, ?)', 900), ('order', 'UPDATE orders SET status = ? WHERE id = ?', 1500), ('order', 'UPDATE stock SET qty = qty - 1 WHERE item = ?', 880),
      ('stock', 'UPDATE stock SET qty = ? WHERE item = ?', 300), ('stock', 'SELECT qty FROM stock WHERE item = ?', 5000), ('settle', 'SELECT id, amount FROM orders WHERE paid_at > ?', 24),
      ('settle', 'UPDATE orders SET settled = 1 WHERE id = ?', 870), ('member', 'UPDATE member SET grade = ? WHERE id = ?', 40), ('order', 'SELECT grade FROM member WHERE id = ?', 900), ('notice', 'INSERT INTO notice (member_id, body) VALUES (?, ?)', 700)]
def queries():
    L = [f'{s} {n} {q}\n' for s, q, n in QS]; rnd.shuffle(L); return ''.join(L)
CFG = '''
# 손님은 8080 으로 온다. 옛 앱은 9001, 새 알림 서비스는 9002 (둘 다 이 파일 아래에서 흉내 낸다)
global
    maxconn 100
defaults
    mode http
    timeout connect 1s
    timeout client 5s
    timeout server 5s

frontend shop
    bind :8080
    acl is_notice path_beg /notice
    acl is_staff req.hdr(x-user) -m beg staff-
    #[ 알림 경로이면서(is_notice) 직원인(is_staff) 요청만 new_notice 로 보낸다
    #> 조건 두 개를 나란히 적으면 "그리고" 다. 직원에게만 먼저 새 서비스를 보여 준다
    use_backend new_notice if is_notice is_staff
    #]
    default_backend old_app

backend old_app
    option httpchk GET /health
    server old 127.0.0.1:9001 check inter 500

backend new_notice
    option httpchk GET /health
    server new 127.0.0.1:9002 check inter 500
    #[ 새 서비스가 멈췄을 때 옛 앱이 받도록 server 줄을 하나 더 적는다. 평소에는 쓰이지 않는 예비여야 한다
    #> backup 은 앞의 서버가 모두 멈췄을 때만 쓰인다. 새 서비스가 넘어져도 손님은 옛 답을 받는다
    server old 127.0.0.1:9001 check inter 500 backup
    #]
'''
FAKE = '''
import http.server, sys, threading
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = f'{self.server.label} {self.path}\\n'.encode()
        self.send_response(200); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
s = http.server.ThreadingHTTPServer(('127.0.0.1', int(sys.argv[2])), H); s.label = sys.argv[1]; s.serve_forever()
'''
RUNSH = '''#!/bin/sh
# 옛 앱과 새 서비스를 띄우고 HAProxy 를 (다시) 시작한다
cd /srv/lab
for x in "old 9001" "new 9002"; do
  set -- $x
  curl -s -o /dev/null -m 1 127.0.0.1:$2/health || setsid python3 fake.py $1 $2 >/dev/null 2>&1 < /dev/null &
done
sleep 1
haproxy -c -q -f shop.cfg || exit 1
[ -f ha.pid ] && kill $(cat ha.pid) 2>/dev/null && sleep 0.5
haproxy -D -p ha.pid -f shop.cfg
sleep 1.2
echo "다시 시작했습니다"
'''
b = SetBuilder(1981, '경계를 기록에서 찾기: 함께 바뀌는 것, 표의 진짜 주인, 직원에게만 먼저 열기',
               '서비스를 나누는 회의에서는 의견이 많지만, 답은 이미 **기록** 안에 있습니다. 커밋에서 함께 바뀌는 짝을 찾고, 쿼리에서 표를 쓰는 서비스를 찾고, 진짜 HAProxy 로 새 서비스를 조금만 열어 봅니다.',
               'linux', '시스템 설계', 255, 0, '🪚',
               [{"title": "HAProxy Configuration Manual: use_backend", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-use_backend"},
                {"title": "Martin Fowler: StranglerFigApplication", "url": "https://martinfowler.com/bliki/StranglerFigApplication.html"}], 1981)
b.use_case = '서비스를 나누자는 논의에서 커밋과 쿼리 기록을 근거로 어디를 자르고 무엇을 먼저 떼어 낼지 제안할 수 있어요.'
b.nt('함께 바뀌는 짝 찾기',
     '`/srv/lab/commits.txt` 는 한 해의 커밋입니다. 줄마다 `커밋 모듈 [모듈]` 이고, 모듈이 둘이면 **한 커밋에서 함께 고친** 것입니다.\n\n```\nc001 search\nc002 member review\n```\n\n'
     '가장 자주 함께 바뀐 짝을 찾아 `/tmp/pair.txt` 에 `모듈 모듈` 모양으로 한 줄 적으세요(순서는 상관없음). 그 둘은 나누면 안 되는 곳입니다.',
     '모듈이 둘인 줄만 골라 짝마다 셉니다. `awk \'NF == 3\'` 은 칸이 셋인 줄만 고릅니다.',
     "awk 'NF == 3 {print $2, $3}' /srv/lab/commits.txt | sort | uniq -c | sort -rn\n\n# 맨 위의 짝을 적는다\necho 'coupon order' > /tmp/pair.txt\n\n"
     '# 쿠폰과 주문이 46번 함께 바뀌었다. 둘을 나누면 한 해에 46번을 두 서비스의 배포로 맞춰야 한다.\n# 검색은 63번 바뀌었지만 60번은 혼자 바뀌었다. 떼어 내기 좋은 것은 이런 모듈이다',
     setup(('/srv/lab/commits.txt', commits()), out=['/tmp/pair.txt']),
     [chk('가장 자주 함께 바뀐 짝을 적었다', '[ "$(tr -s " \\t," "\\n" < /tmp/pair.txt 2>/dev/null | grep -v "^$" | sort | paste -sd,)" = "coupon,order" ]')])
b.nt('주인이 둘인 표',
     '`/srv/lab/queries.txt` 는 하루 동안 서비스들이 DB 에 보낸 쿼리의 모양입니다. 줄마다 `서비스 횟수 쿼리` 입니다.\n\n'
     '표를 떼어 놓으려면 먼저 **쓰는 서비스가 둘 이상인 표**를 알아야 합니다(읽기만 하는 것은 빼고, `INSERT` 와 `UPDATE` 만 봅니다). 그런 표의 이름을 `/tmp/shared.txt` 에 한 줄에 하나씩 적으세요.',
     '`INSERT INTO 표`, `UPDATE 표` 에서 표의 이름은 몇 번째 칸인가요? 눈으로 찾아도 되는 양입니다.',
     "grep -E 'INSERT|UPDATE' /srv/lab/queries.txt | sort -k3\n\n# 표마다 쓰는 서비스를 모아, 둘 이상인 표를 고른다\n"
     "awk '$3 == \"INSERT\" {print $5, $1} $3 == \"UPDATE\" {print $4, $1}' /srv/lab/queries.txt | sort -u | cut -d' ' -f1 | uniq -d > /tmp/shared.txt\ncat /tmp/shared.txt\n\n"
     '# orders 는 주문과 정산이, stock 은 재고와 주문이 함께 쓴다.\n# 정산이 고치는 것은 settled 열 하나뿐이다. "정산됨" 을 정산 서비스의 표로 옮기면 orders 의 주인은 주문 하나가 된다.\n# 재고 줄이기는 주문이 직접 쓰지 말고 재고 서비스에 부탁하게 바꾼다. 읽기만 하는 곳은 그다음에 다룬다',
     setup(('/srv/lab/queries.txt', queries()), out=['/tmp/shared.txt']),
     [chk('쓰는 서비스가 둘 이상인 표를 모두, 그것만 적었다', '[ "$(tr -d " \\t" < /tmp/shared.txt 2>/dev/null | grep -v "^$" | sort -u | paste -sd,)" = "orders,stock" ]')])
WANT = '''q() { curl -s -m 3 -H "x-user: $1" 127.0.0.1:8080$2; }
'''
CHECK = lambda body: 'cd /srv/lab; sh run.sh >/dev/null 2>&1 || exit 1\n' + WANT + body
b.nt('직원에게만 먼저, 넘어지면 옛것으로',
     '알림 기능을 새 서비스로 떼어 냈습니다. 손님에게 보이기 전에 **직원에게만** 열려고 합니다. `sh /srv/lab/run.sh` 는 옛 앱(9001)과 새 서비스(9002)를 띄우고 HAProxy 를 다시 시작합니다.\n\n'
     '`/srv/lab/shop.cfg` 를 고쳐 이렇게 되게 하세요.\n\n- `/notice` 로 시작하고 `x-user: staff-…` 인 요청만 새 서비스로\n- 나머지는 모두 옛 앱으로\n- 새 서비스가 멈추면 직원의 요청도 옛 앱이 받는다\n\n'
     '아래처럼 확인합니다. 새 서비스를 멈춰 보기도 하세요.\n\n```\ncurl -H "x-user: staff-1" 127.0.0.1:8080/notice\npkill -f "fake.py new"; sleep 2; curl -H "x-user: staff-1" 127.0.0.1:8080/notice\n```',
     '`use_backend 이름 if 조건` 에서 조건을 나란히 적으면 모두 맞을 때입니다. `server` 줄 끝에 `backup` 을 붙이면 앞의 서버가 모두 멈췄을 때만 쓰입니다. 옛 앱의 주소는 `old_app` 에 있습니다.',
     '\n\n# 직원의 /notice 만 new 가 답하고, 새 서비스를 멈춘 뒤에는 old 가 답한다.\n# 다음에는 직원 조건을 "손님의 1%" 로 바꾸고, 10%, 100% 로 넓힌다. 앱을 다시 배포하지 않고 이 파일만 바꾸면 되고, 되돌리는 것도 한 줄이다\n',
     setup(('/srv/lab/fake.py', FAKE.strip() + '\n'), ('/srv/lab/run.sh', RUNSH)),
     [chk('직원의 알림 요청만 새 서비스가 받는다', CHECK('''[ "$(for i in 1 2 3 4; do q staff-7 /notice/3; done | sort | uniq -c | tr -s " ")" = " 4 new /notice/3" ] && [ "$(q kim /notice/3)" = "old /notice/3" ] && [ "$(q staff-7 /order/3)" = "old /order/3" ] && [ "$(q kim /)" = "old /" ]''')),
      chk('새 서비스가 멈추면 옛 앱이 받는다', CHECK('''pkill -f "fake.p[y] new"; sleep 2.5; r="$(q staff-7 /notice/4)"; sh run.sh >/dev/null 2>&1; [ "$r" = "old /notice/4" ]'''))])
b.choice('견주기에서 0.5% 가 다르다',
         '손님에게 열기 전에, 같은 요청을 새 서비스에도 보내 옛 답과 견줬습니다. 0.5% 가 다릅니다. 살펴보니 **옛 앱의 버그**를 새 서비스가 고친 것이었습니다(보낸 시각이 9시간 어긋나 보이던 것). 어떻게 할까요?',
         '서비스를 옮기는 일과 동작을 바꾸는 일을 한꺼번에 하면, 문제가 생겼을 때 무엇 때문인지 알 수 있을까요?',
         ['새 서비스가 맞으니 그대로 연다. 더 좋아지는 것이니 손님에게 따로 알릴 필요도 없고, 옮기는 김에 다른 버그도 함께 고친다', '옛 앱의 버그까지 똑같이 만들어 영원히 유지한다', '옮기는 동안은 옛 동작에 맞추고, 다 옮긴 뒤에 버그 고치기를 따로 내보낸다', '견주기를 끄고 연다. 0.5% 는 작은 차이다'], 2,
         '한 번에 **하나만** 바꿉니다. 옮기는 동안 답이 같아야 "다르면 문제" 라는 신호를 믿을 수 있습니다. 버그 고치기는 옮긴 뒤에 따로 하면, 그 시각을 이미 9시간 빼서 쓰고 있던 앱이 있는지도 차분히 확인할 수 있습니다.\n\n'
         '- 함께 바꾸면 신고가 들어왔을 때 옮긴 탓인지 고친 탓인지 가려야 합니다.\n- 영원히 유지할 까닭은 없습니다.')
b.fill('떼어 낼 순서 정하기',
       '한 덩어리 앱에서 처음으로 하나를 떼어 냅니다. 첫 번째로 고르기 좋은 것의 조건을 채우세요.',
       '처음은 배우는 자리입니다. 실패해도 괜찮고, 묶인 것이 적은 것이 좋습니다.',
       '다른 모듈과 함께 바뀌는 일이 {0}, 멈춰도 {1}, 떼어 냈을 때 {2} 것을 먼저 고른다.', ['드물고', '잦고', '손님이 주문은 할 수 있고', '아무것도 할 수 없고', '따로 늘리거나 따로 배포하는 이득이 분명한', '코드가 가장 많이 줄어드는'], [0, 2, 4],
       '첫 서비스를 떼면서 배포, 감시, 호출 실패 다루기 같은 **바탕**을 처음 만들게 됩니다. 그래서 주문이나 결제처럼 중요한 것보다 알림이나 사진 변환이 좋습니다. 코드가 많이 줄어드는 것은 듣기 좋지만, 큰 것일수록 묶인 것도 많습니다.')
skel(b, {3: dict(file='/srv/lab/shop.cfg', code=CFG, runs=['sh /srv/lab/run.sh', 'curl -s -H "x-user: staff-1" 127.0.0.1:8080/notice', 'curl -s -H "x-user: kim" 127.0.0.1:8080/notice'])})
if __name__ == '__main__':
    preview(b)
