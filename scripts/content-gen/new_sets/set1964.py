import sys, os, random; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from design_kit import *
from skel_sol import skel
# 세트 1964: 시스템 설계 단원 256(처음부터 끝까지 설계하기) 실습. 설계안의 숫자를 다시 셈하고, 하나씩 빼 보고, 제한 시간이 겹치는 곳을 찾는다. docs/specs/spec_system_design_category.md "단원 추가 3".
assert 432000 / 86400 == 5 and 432000 * .2 / 3600 == 24 and 432000 * 2 / 1e6 == .864 and round(.864 * 365 * 3) == 946 and round(24 * .4, 1) == 9.6 and round(.999 ** 3 * 100, 1) == 99.7
DOC = '''
 1. 주문은 하루 432,000건이다. 하루 평균은 1초에 5건이다.
 2. 점심 한 시간에 하루 주문의 20% 가 몰린다. 이때는 1초에 24건이다.
 3. 주문 한 건에 DB 조회를 12번 한다. 점심에는 1초에 조회 288번이다.
 4. 주문 한 건은 2KB 다. 하루에 864MB 가 쌓인다.
 5. 주문은 3년 동안 보관한다. 디스크는 약 95GB 가 필요하다.
 6. 결제 한 건에 0.4초가 걸린다. 점심에는 결제가 동시에 약 10건 진행된다.
 7. 결제 서버 한 대는 동시에 4건까지 처리한다. 서버 2대면 점심에도 충분하다.
 8. 주문은 웹 서버, 결제 서버, DB 를 모두 지난다. 저마다 99.9% 의 시간 동안 멀쩡하므로 주문도 99.9% 의 시간 동안 된다.
 9. 99.9% 는 한 달(30일)에 약 43분 멈춘다는 뜻이다.
10. 상품 사진은 하루 20,000장, 한 장에 3MB 다. 하루에 60GB 가 쌓인다.
'''
ARCH = '''
user dns1
user dns2
dns1 lb
dns2 lb
lb web1
lb web2
web1 sw1
web2 sw1
sw1 db1
sw1 db2
db1 done
db2 done
'''
SPOF = '''
# 부품을 하나씩 빼 보고, 빠지면 주문이 끝나지 못하는 부품을 찾는다. 줄마다 "앞 뒤": 앞에서 뒤로 갈 수 있다
import sys

links = [line.split() for line in open(sys.argv[1]) if line.strip()]
parts = sorted({p for link in links for p in link} - {'user', 'done'})

def reach(broken):
    # broken 을 뺀 채로 user 에서 done 까지 갈 수 있으면 True
    seen, todo = {'user'}, ['user']
    while todo:
        now = todo.pop()
        for a, b in links:
            #[ now 에서 갈 수 있고, 고장 나지 않았고, 처음 가는 곳이면 seen 과 todo 에 넣는다
            #| pass
            #> 고장 난 부품은 지나갈 수 없는 것으로 친다. 이미 간 곳을 다시 넣으면 끝나지 않는다
            if a == now and b != broken and b not in seen:
                seen.add(b)
                todo.append(b)
            #]
    return 'done' in seen

for p in parts:
    #[ p 를 뺐을 때 끝까지 갈 수 없으면 p 를 출력한다
    #| pass
    #> 하나만 빠져도 길이 끊기는 부품이 단일 장애점이다
    if not reach(p):
        print(p)
    #]
'''
SPOF_GEN = '''
rows = []; prev = ['user']; one = r.randint(1, 4)
for i in range(6):
    k = 1 if i == one else r.choice([1, 2, 3]); now = [f'p{i}_{j}' for j in range(k)]
    for a in prev:
        for b in now: rows.append(f'{a} {b}\\n')
    if r.random() < .5: rows.append(f'{r.choice(now)} dead{i}\\n')
    prev = now
rows += [f'{a} only\\n' for a in prev] + ['only done\\n']
rows.append('done report\\n')
if r.random() < .5: rows += ['user side\\n', 'side p0_0\\n']
r.shuffle(rows)
'''
TIME = '''
app gateway 10 1
gateway order 8 1
order pay 5 2
pay bank 2 2
bank ledger 3 1
ledger db 1 2
'''
b = SetBuilder(1964, '설계안 검산하기: 틀린 숫자 셋, 하나만 빠져도 멈추는 부품, 거꾸로 된 제한 시간',
               '남의 설계안을 믿지도 의심하지도 말고 **다시 셈해** 봅니다. 숫자 열 줄 가운데 틀린 것을 찾고, 부품을 하나씩 빼 보고, 제한 시간의 앞뒤를 견줍니다.',
               'linux', '시스템 설계', 256, 0, '🧾',
               [{"title": "Google SRE Book: Addressing Cascading Failures", "url": "https://sre.google/sre-book/addressing-cascading-failures/"}], 1964)
b.use_case = '설계 문서를 받으면 숫자를 직접 다시 셈하고, 두 대로 그려 놓았지만 사실은 한 곳에 묶인 부품을 찾아낼 수 있어요.'
b.nt('틀린 숫자 셋',
     '`/srv/lab/design.md` 는 주문 서비스의 설계안입니다. 열 줄 가운데 **세 줄의 결론이 틀렸습니다**. 틀린 줄의 번호를 `/tmp/wrong.txt` 에 적으세요(한 줄에 하나씩, 또는 빈칸으로 띄워).\n\n'
     '앞줄의 숫자를 뒷줄이 가져다 씁니다. 1KB 는 1,000바이트, 하루는 86,400초, 1년은 365일로 셈합니다.',
     '셈은 `python3 -c "print(432000 / 86400)"` 처럼 합니다. 동시에 진행되는 건수는 1초에 들어오는 건수 × 한 건에 걸리는 초입니다. 모두 멀쩡해야 되는 일은 비율을 곱합니다.',
     "cat /srv/lab/design.md\n\npython3 <<'EOF'\nprint('1', 432000 / 86400)               # 하루는 86,400초\nprint('2', 432000 * 0.2 / 3600)          # 한 시간은 3,600초\nprint('3', 24 * 12)\nprint('4', 432000 * 2 / 1000, 'MB')      # KB 를 1,000 으로 나누면 MB\nprint('5', 864 * 365 * 3 / 1000, 'GB')   # 하루치 x 날수\nprint('6', 24 * 0.4)                     # 1초에 들어오는 수 x 걸리는 초\nprint('7', 24 * 0.4 / 4)                 # 동시에 진행되는 수 / 한 대가 맡는 수\nprint('8', 0.999 ** 3 * 100)             # 셋이 모두 멀쩡해야 한다\nprint('9', 30 * 24 * 60 * 0.001, '분')\nprint('10', 20000 * 3 / 1000, 'GB')\nEOF\n\n"
     "echo '5 7 8' > /tmp/wrong.txt\n\n# 5: 946GB 다. 열 배 틀렸다. 자릿수가 틀리면 디스크를 잘못 산다\n# 7: 2.4대가 필요하니 2대로는 모자라고 3대다. 나눈 값은 올린다\n# 8: 99.7% 다. 9번 줄의 셈은 맞지만, 이 주문은 한 달에 약 130분 멈춘다",
     setup(('/srv/lab/design.md', '# 주문 서비스 설계안\n' + DOC), out=['/tmp/wrong.txt']),
     [chk('결론이 틀린 줄을 모두, 그것만 적었다', '[ "$(tr -cs 0-9 "\\n" < /tmp/wrong.txt 2>/dev/null | grep -v "^$" | sort -nu | paste -sd,)" = "5,7,8" ]')])
b.fill('결제 서버는 몇 대',
       '점심에는 결제가 1초에 24건 들어오고 한 건에 0.4초가 걸립니다. 서버 한 대는 동시에 4건까지 맡습니다. 한 대가 고장 나도 점심을 버텨야 합니다.',
       '동시에 진행되는 수를 먼저 구하고, 한 대가 맡는 수로 나눠 올립니다. 고장 날 한 대는 마지막에 더합니다.',
       '동시에 진행되는 결제는 {0}건이다. 이것만 맡으려면 {1}, 한 대가 고장 나도 버티려면 {2} 가 필요하다.', ['9.6', '60', '2대', '3대', '4대', '6대'], [0, 3, 4],
       '24 × 0.4 = **9.6건**, 9.6 ÷ 4 = 2.4 이니 올려서 **3대**, 한 대가 빠져도 3대가 남아야 하니 **4대**입니다. 24 ÷ 0.4 = 60 은 나눈 것이라 틀립니다. 오래 걸릴수록 동시에 쌓이는 것이 많아지니 곱하는 것이 맞습니다.')
b.nt('하나만 빠져도 멈추는 부품',
     '`/srv/lab/arch.txt` 는 설계안의 그림을 글로 옮긴 것입니다. 줄마다 `앞 뒤` 이고, 요청은 `user` 에서 시작해 `done` 에 닿으면 주문이 끝난 것입니다. 웹 서버도 DB 도 두 대씩이라 "모두 이중화했다" 고 적혀 있습니다.\n\n'
     '`/srv/lab/spof.py` 의 빈칸을 채워 **하나만 빠져도 `done` 에 닿지 못하는 부품**을 이름순으로 한 줄에 하나씩 출력하세요.\n\n```\npython3 /srv/lab/spof.py /srv/lab/arch.txt\n```',
     '부품을 하나 뺐다고 치고 user 에서 갈 수 있는 곳을 모두 따라가 봅니다. done 에 닿지 못하면 그 부품이 답입니다.',
     '\n\n# lb 와 sw1 이 나온다. lb 는 그림에서 바로 보이지만 sw1(스위치)은 놓치기 쉽다.\n# 웹 서버가 두 대여도 같은 스위치에 꽂혀 있으면 함께 끊긴다. 전원, 랙, 같은 계정, 같은 배포도 마찬가지다\n',
     setup(('/srv/lab/arch.txt', ARCH.lstrip())),
     [same('/srv/lab/spof.py', SPOF, SPOF_GEN, '다른 그림을 넣어도 바르게 찾는다')])
b.choice('어느 것부터 두 대로 만들까',
         '하나만 빠져도 멈추는 부품이 둘입니다. 올해는 하나만 고칠 돈이 있습니다. 로드밸런서는 **1년에 두 번** 멈추고 **10분**이면 돌아옵니다. 스위치는 **4년에 한 번** 고장 나고 새것을 받아 바꾸는 데 **8시간**이 걸립니다. 고치는 값은 같습니다. 멈추는 시간을 가장 많이 줄이려면 무엇을 고칠까요?',
         '한 해에 멈추는 시간으로 바꿔 견줍니다. 횟수 × 한 번에 걸리는 시간입니다.',
         ['로드밸런서. 1년에 두 번이면 4년에 여덟 번이라 스위치보다 훨씬 자주 멈춘다', '스위치. 한 해로 치면 로드밸런서보다 여섯 배 오래 멈춘다', '둘은 한 해에 멈추는 시간이 같으니 고치기 쉬운 것부터 한다', '둘 다 드문 일이니 웹 서버를 네 대로 늘리는 것이 더 낫다'], 1,
         '로드밸런서는 한 해에 2 × 10 = **20분**, 스위치는 480분 ÷ 4 = **120분**입니다. 자주 멈추는 것보다 **오래 멈추는 것**이 더 클 때가 많습니다.\n\n'
         '- 10분짜리 멈춤이 두 번이면 손님이 떠나는 서비스라면 횟수를 줄이는 쪽이 맞을 수 있습니다. 무엇을 줄이려는지가 먼저입니다.\n- 스위치 대신 "새 스위치를 창고에 하나 사 두기" 로 8시간을 1시간으로 줄이는 길도 있습니다.')
b.nt('거꾸로 된 제한 시간',
     '`/srv/lab/timeout.txt` 는 요청이 지나는 길입니다. 줄마다 `부르는쪽 받는쪽 한번에_기다리는_초 부르는_횟수` 입니다.\n\n```\norder pay 5 2     order 는 pay 의 답을 5초 기다리고, 모두 두 번까지 부른다\n```\n\n'
     '받는 쪽이 뒤에서 쓰는 시간은 가장 길 때 **초 × 횟수**입니다. 부르는 쪽이 **한 번에 기다리는 초**가 이것보다 짧으면, 부르는 쪽은 포기했는데 뒤에서는 일이 계속됩니다. 그렇게 **먼저 포기하는 부르는 쪽**의 이름을 모두 `/tmp/early.txt` 에 한 줄에 하나씩 적으세요.',
     '줄마다 초 × 횟수를 옆에 적고, 바로 **윗줄의 기다리는 초**와 견줍니다. 여섯 줄이라 종이로 해도 됩니다.',
     "# 윗줄의 초(앞에서 기다리는 시간)와 이 줄의 초 x 횟수를 견준다\nawk 'NR > 1 {print who, \"는\", wait \"초 기다림, 뒤에서는 가장 길 때\", $3 * $4 \"초\", (wait < $3 * $4 ? \"<- 먼저 포기\" : \"\")} {who = $1; wait = $3}' /srv/lab/timeout.txt\n\nprintf 'gateway\\npay\\n' > /tmp/early.txt\n\n"
     '# gateway 는 8초에 포기하지만 order 는 10초까지 매달린다. pay 는 2초에 포기하는데 bank 는 3초를 기다린다.\n# 앞에서 포기한 일을 뒤에서 계속하면, 손님이 다시 누를 때마다 같은 일이 쌓인다.\n# order 가 pay 를 한 번만 부르고 bank 가 1.5초, ledger 가 db 를 한 번만 부르면 앞이 늘 뒤보다 길다. 똑같으면 빠듯해서 여유를 둔다. 하나를 고치면 그 앞뒤의 줄을 다시 견준다',
     setup(('/srv/lab/timeout.txt', TIME.lstrip()), out=['/tmp/early.txt']),
     [chk('먼저 포기하는 쪽을 모두, 그것만 적었다', '[ "$(tr -cs a-z "\\n" < /tmp/early.txt 2>/dev/null | grep -v "^$" | sort -u | paste -sd,)" = "gateway,pay" ]')])
skel(b, {3: dict(file='/srv/lab/spof.py', code=SPOF, runs=['python3 /srv/lab/spof.py /srv/lab/arch.txt'])})
if __name__ == '__main__':
    preview(b)
