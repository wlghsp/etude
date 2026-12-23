import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 835: 데이터 확장과 일관성 첫 실습 (시스템 설계 단원 79, 2026-12-02 사용자 요청 "시스템 설계 보강" 3회차: 단원마다 3세트 이상).
# 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄.
# 소재(게시판 댓글)는 사용자가 정하지 않아 추정으로 골랐다. 실제 DB 복제 대신 파일 복사로 복제를 흉내 낸다(sync.sh 가 3초마다 주 DB 파일을 복제본으로 복사).
# 비교한 세트:
#  - 786:2(프로필을 고치고 새로고침했더니 예전 프로필: 내가 쓴 것 읽기)·831:1(새로고침마다 댓글이 보였다 사라짐: 단조 읽기): 판단 퀴즈. 여기서는 같은 두 문제를 읽기 경로 스크립트 한 줄로 직접 고친다.
#  - 834(단원 78 심화: 주 저장소가 멈추면 복제본으로 로그인 지키기): 장애 때 복제본으로 넘기는 방향. 여기서는 반대로 복제본이 뒤처질 때 주 DB 로 읽기를 돌린다.
#  - DB 분야의 복제 세트(MariaDB 복제 구성·Seconds_Behind_Master 읽기): 복제를 만들고 지연 값을 읽는 운영. 여기서는 앱이 그 지연을 어떻게 다룰지(읽기 경로 고르기)를 다룬다.
# 새 각도: 1 방금 쓴 사람만 잠깐 주 DB 에서 읽기 2 복제가 너무 밀리면 모두 주 DB 에서 읽기 3 같은 사람은 늘 같은 복제본으로 보내기
# 학습자는 root (etude-linux). 경로는 모두 절대 경로. 채점은 복제를 멈춘(.pause) 상태에서 주 DB 와 복제본에 서로 다른 표시 줄을 넣고, list.sh 가 어느 쪽을 읽는지로 판단한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def up(t, files, extra=''):
    """작업 폴더를 새로 만들고(이전 복제 루프는 끈다) 주 DB·복제본 파일과 스크립트를 놓는다"""
    D = f'/srv/lab/{t}'
    return (f"pkill -f '^/bin/sh /srv/lab/{t}/[s]ync.sh' 2>/dev/null; rm -rf {D}; mkdir -p {D}/primary {D}/replica {D}/replica1 {D}/replica2; "
            f"printf 'mina: 첫 댓글이에요\\njun: 저도 왔어요\\n' > {D}/primary/comments.txt; "
            f"for r in replica replica1 replica2; do cp {D}/primary/comments.txt {D}/$r/comments.txt; done; "
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files) + (('; ' + extra) if extra else ''))

def post(t):
    return ("#!/bin/sh\n# 댓글 쓰기: 쓰기는 언제나 주 DB(primary)에 한다. 사용: post.sh 사용자 내용\n"
            f"D=/srv/lab/{t}\n"
            "echo \"$1: $2\" >> $D/primary/comments.txt\n"
            "date +%s > $D/last_write_$1          # 이 사용자가 마지막으로 쓴 시각(초)\n"
            "echo \"댓글을 올렸습니다\"\n")

SYNC = lambda t: ("#!/bin/sh\n# 복제: 3초마다 주 DB 의 댓글을 복제본으로 복사한다(.pause 가 있으면 쉰다)\n"
                  f"D=/srv/lab/{t}\n"
                  "while :; do\n  sleep 3\n  [ -f $D/.pause ] && continue\n"
                  "  cp $D/primary/comments.txt $D/replica/comments.txt.new && mv $D/replica/comments.txt.new $D/replica/comments.txt\n"
                  "  date +%s > $D/replica/synced_at\ndone\n")

def bg(t):
    return f"date +%s > /srv/lab/{t}/replica/synced_at; nohup /srv/lab/{t}/sync.sh >/dev/null 2>&1 &"

def paused(t, body):
    """복제를 멈추고(복사 중이던 한 번이 끝나길 기다림) body 를 실행한 뒤 복제를 다시 켠다. body 의 결과를 돌려준다"""
    D = f'/srv/lab/{t}'
    return f"touch {D}/.pause; sleep 0.3; ( {body} ); r=$?; rm -f {D}/.pause; [ $r = 0 ]"

b = SetBuilder(835, '복제본 읽기 첫 실습: 방금 쓴 댓글 보여 주기, 밀린 복제본 피하기, 같은 사람은 같은 복제본으로',
               '게시판의 댓글 쓰기는 주 DB 에, 읽기는 몇 초 늦게 따라오는 복제본에서 합니다. 방금 쓴 댓글이 안 보이거나, 복제가 멈춘 줄 모르고 옛날 목록을 보여 주거나, '
               '새로고침할 때마다 댓글이 보였다 사라지는 문제를 읽기 경로 스크립트 한 줄로 고치며, 복제 지연을 앱이 어떻게 다루는지 확인합니다.',
               'linux', '시스템 설계', 79, 817, '🪞',
               [{"title": "MariaDB: Read/Write Splitting (MaxScale readwritesplit)", "url": "https://mariadb.com/kb/en/mariadb-maxscale-2501-maxscale-2501-readwritesplit/"},
                {"title": "cksum(1)", "url": "https://man7.org/linux/man-pages/man1/cksum.1.html"}], 835)
b.use_case = '읽기를 복제본으로 돌린 뒤 방금 쓴 글이 안 보이거나 새로고침마다 내용이 바뀔 때, 읽기 경로를 골라 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 방금 쓴 사람은 주 DB 에서 읽기
LIST1 = ("#!/bin/sh\n# 댓글 목록: 읽기는 복제본(replica)에서 한다. 사용: list.sh 사용자\n"
         "D=/srv/lab/r1\n"
         "SRC=$D/replica\n"
         "cat $SRC/comments.txt\n")
S1 = up('r1', [('post.sh', post('r1')), ('list.sh', LIST1), ('sync.sh', SYNC('r1'))], bg('r1'))
U = 'u=g$(date +%N)'
POST1 = put('/srv/lab/r1/post.sh', post('r1')) + '; chmod +x /srv/lab/r1/post.sh; '   # 채점은 쓰기 스크립트를 다시 놓는다(학습자가 고친 post.sh 를 믿지 않음)
b.nt('방금 쓴 댓글이 내 화면에 안 보인다',
     '`/srv/lab/r1/list.sh` 를 고쳐서 **최근 10초 안에 댓글을 쓴 사용자는 주 DB(`$D/primary`)에서 읽게** 하세요. 나머지 사용자는 지금처럼 복제본에서 읽어야 합니다.\n\n'
     '- 쓰기는 `post.sh 사용자 내용` 이 주 DB 에 하고, 그 사용자가 마지막으로 쓴 시각(초)을 `/srv/lab/r1/last_write_사용자` 에 남깁니다.\n'
     '- 복제본은 3초마다 주 DB 를 따라옵니다. 지금 상태 확인: `/srv/lab/r1/post.sh mina 안녕; /srv/lab/r1/list.sh mina` 에 방금 쓴 댓글이 없습니다.\n'
     '- 채점은 복제를 잠시 멈추고, 쓴 사람과 쓰지 않은 사람이 각각 어디서 읽는지 봅니다.',
     '`SRC=$D/replica` 다음 줄에 "지금 시각 - 마지막으로 쓴 시각 이 10 보다 작으면 `SRC=$D/primary`" 를 넣으세요. '
     '지금 시각은 `$(date +%s)`, 마지막으로 쓴 시각은 `$(cat $D/last_write_$1 2>/dev/null || echo 0)` 이고, 비교는 `[ $(( 식 )) -lt 10 ] && SRC=$D/primary` 처럼 씁니다.',
     "sed -i '/^SRC=/a [ $(( $(date +%s) - $(cat $D/last_write_$1 2>/dev/null || echo 0) )) -lt 10 ] \\&\\& SRC=$D/primary' /srv/lab/r1/list.sh\n"
     "/srv/lab/r1/post.sh mina 안녕; /srv/lab/r1/list.sh mina\n\n"
     "# 방금 쓴 사람만 잠깐 주 DB 에서 읽으니, 주 DB 에 더해지는 읽기는 '최근에 쓴 사람' 만큼이다. 10초는 복제 지연보다 넉넉하게 잡은 값이다",
     S1, [chk('방금 쓴 사람은 자기 댓글을 바로 본다', paused('r1', f'{POST1}{U}; /srv/lab/r1/post.sh $u "hello $u" >/dev/null; /srv/lab/r1/list.sh $u | grep -qx "$u: hello $u" '
                                                         f'&& ! grep -q "hello $u" /srv/lab/r1/replica/comments.txt')),
          chk('10초보다 전에 쓴 사람은 다시 복제본에서 읽는다', paused('r1', f'{U}; echo $(( $(date +%s) - 20 )) > /srv/lab/r1/last_write_$u; m=only-replica-$(date +%N); '
                                                              f'echo "$m" >> /srv/lab/r1/replica/comments.txt; /srv/lab/r1/list.sh $u | grep -qx "$m"')),
          chk('쓰지 않은 사람은 그대로 복제본에서 읽는다', paused('r1', f'm=only-replica-$(date +%N); echo "$m" >> /srv/lab/r1/replica/comments.txt; '
                                                            f'/srv/lab/r1/list.sh reader$(date +%N) | grep -qx "$m"'))])

# ---------------------------------------------------------------- 2 복제가 밀리면 주 DB 에서 읽기
LIST2 = LIST1.replace('/srv/lab/r1', '/srv/lab/r2')
# 복제 루프를 띄우지 않는다: 복제가 10분 전에 멈춘 상태
S2 = up('r2', [('post.sh', post('r2')), ('list.sh', LIST2), ('sync.sh', SYNC('r2'))],
        "echo $(( $(date +%s) - 600 )) > /srv/lab/r2/replica/synced_at; /srv/lab/r2/post.sh suji '오늘 공지 봤어요' >/dev/null; rm -f /srv/lab/r2/last_write_suji")
b.nt('복제가 10분째 멈춰 있는데 모두 옛날 목록을 본다',
     '`/srv/lab/r2/list.sh` 를 고쳐서 **복제본이 마지막으로 따라온 지 30초가 넘었으면 주 DB(`$D/primary`)에서 읽게** 하세요. 복제가 제때 따라오고 있으면 지금처럼 복제본에서 읽어야 합니다.\n\n'
     '- 복제본이 마지막으로 주 DB 를 따라온 시각(초)은 `/srv/lab/r2/replica/synced_at` 에 있습니다.\n'
     '- 지금 상태 확인: `cat /srv/lab/r2/replica/synced_at; date +%s` 로 두 시각을 비교하고, `/srv/lab/r2/list.sh jun` 에 suji 의 새 댓글이 없는 것을 보세요.\n'
     '- 채점은 `synced_at` 을 10분 전과 방금으로 바꿔 가며, 어느 쪽에서 읽는지 봅니다.',
     '`SRC=$D/replica` 다음 줄에 "지금 시각 - synced_at 이 30 보다 크면 `SRC=$D/primary`" 를 넣으세요. 예: `[ $(( $(date +%s) - $(cat $D/replica/synced_at) )) -gt 30 ] && SRC=$D/primary`',
     "sed -i '/^SRC=/a [ $(( $(date +%s) - $(cat $D/replica/synced_at) )) -gt 30 ] \\&\\& SRC=$D/primary' /srv/lab/r2/list.sh\n"
     "/srv/lab/r2/list.sh jun\n\n"
     "# 복제가 밀린 동안은 읽기가 모두 주 DB 로 가므로 주 DB 가 그 부하를 버틸 수 있는지도 봐야 한다. 실제 DB 에서는 복제 지연 값(Seconds_Behind_Master 등)을 이 시각 대신 쓴다",
     S2, [chk('복제가 밀렸으면 주 DB 의 새 댓글이 보인다', f'echo $(( $(date +%s) - 600 )) > /srv/lab/r2/replica/synced_at; m=only-primary-$(date +%N); echo "$m" >> /srv/lab/r2/primary/comments.txt; '
                                                       f'/srv/lab/r2/list.sh reader$(date +%N) | grep -qx "$m"'),
          chk('복제가 제때 따라오면 복제본에서 읽는다', f'date +%s > /srv/lab/r2/replica/synced_at; m=only-replica-$(date +%N); echo "$m" >> /srv/lab/r2/replica/comments.txt; '
                                                    f'/srv/lab/r2/list.sh reader$(date +%N) | grep -qx "$m"')])

# ---------------------------------------------------------------- 3 같은 사람은 같은 복제본으로
LIST3 = ("#!/bin/sh\n# 댓글 목록: 복제본 두 개 가운데 하나를 골라 읽는다. 사용: list.sh 사용자\n"
         "D=/srv/lab/r3\n"
         "n=$(( $(od -An -N1 -tu1 /dev/urandom) % 2 + 1 ))     # 1 또는 2 를 무작위로 고른다\n"
         "SRC=$D/replica$n\n"
         "cat $SRC/comments.txt\n")
# replica2 가 뒤처져 있다: 마지막 댓글이 replica1 에만 있다
S3 = up('r3', [('list.sh', LIST3)], "echo 'suji: 방금 올린 댓글' | tee -a /srv/lab/r3/primary/comments.txt >> /srv/lab/r3/replica1/comments.txt")
USERS = ' '.join(f'user{i}' for i in range(1, 13))
SEEN = (f"m=only-r1-$(date +%N); echo \"$m\" >> /srv/lab/r3/replica1/comments.txt; "
        f"for u in {USERS}; do c=0; for k in 1 2 3 4 5 6 7 8; do /srv/lab/r3/list.sh $u | grep -qx \"$m\" && c=$((c+1)); done; echo $c; done")
b.nt('새로고침할 때마다 댓글이 보였다 사라졌다 한다',
     '`/srv/lab/r3/list.sh` 를 고쳐서 **같은 사용자는 언제나 같은 복제본에서 읽게** 하세요. 지금은 요청마다 복제본 두 개 가운데 하나를 무작위로 골라, 앞선 복제본과 뒤처진 복제본을 번갈아 봅니다.\n\n'
     '- 복제본은 `/srv/lab/r3/replica1`, `/srv/lab/r3/replica2` 이고, 지금 replica2 가 뒤처져 있습니다.\n'
     '- 지금 상태 확인: `for i in 1 2 3 4 5; do /srv/lab/r3/list.sh mina | tail -n 1; done` 의 마지막 줄이 바뀝니다.\n'
     '- 사용자들은 두 복제본에 고루 나뉘어야 합니다(모두 한 복제본으로 보내면 다른 하나가 놉니다).',
     '무작위 대신 사용자 이름으로 번호를 정하면 같은 사람은 늘 같은 번호가 나옵니다. `printf %s "$1" | cksum` 은 이름을 숫자로 바꿔 주고(첫 칸), 그 숫자를 `% 2 + 1` 하면 1 또는 2 가 됩니다. '
     '`n=$(( ... ))` 줄을 `n=$(( $(printf %s "$1" | cksum | cut -d" " -f1) % 2 + 1 ))` 로 바꿔 보세요.',
     "sed -i 's#^n=.*#n=$(( $(printf %s \"$1\" | cksum | cut -d\" \" -f1) % 2 + 1 ))#' /srv/lab/r3/list.sh\n"
     "for i in 1 2 3 4 5; do /srv/lab/r3/list.sh mina | tail -n 1; done\n\n"
     "# 같은 사람은 같은 복제본을 보니 한 번 본 댓글이 사라지지 않는다. 그 복제본이 빠지면 다른 복제본으로 옮겨 가며 잠깐 뒤로 갈 수 있다",
     S3, [chk('같은 사용자는 여러 번 읽어도 같은 목록을 본다', f'{SEEN} | grep -vqxE "0|8" && exit 1; exit 0'),
          chk('사용자들이 두 복제본에 나뉜다', f'out=$({SEEN}); echo "$out" | grep -qx 8 && echo "$out" | grep -qx 0')])

# 4
b.choice('방금 쓴 사람만 주 DB 에서 읽게 한 대가',
         '1번 실습처럼 "최근 10초 안에 쓴 사람은 주 DB 에서 읽기" 를 넣었습니다. 이 방식이 주 DB 에 주는 영향으로 맞는 것은?',
         '주 DB 로 가는 읽기가 누구의 것인지 보세요.',
         ['최근에 쓴 사람의 읽기만큼 주 DB 읽기가 늘고, 쓰기가 몰릴 땐 더 는다',
          '읽기는 모두 복제본에서 하므로 주 DB 부하는 하나도 늘지 않는다',
          '쓴 사람이든 아니든 모든 읽기가 주 DB 로 가므로 복제본을 둔 효과가 사라진다',
          '쓰기가 복제본으로 옮겨 가 주 DB 의 쓰기 부하가 줄어든다'], 0,
         '주 DB 로 가는 읽기는 "최근 10초 안에 쓴 사람" 의 것뿐입니다. 읽기가 쓰기보다 훨씬 많은 서비스라면 대부분은 여전히 복제본에서 읽지만, 이벤트처럼 쓰기가 몰리는 시간에는 주 DB 읽기도 함께 늘어납니다. '
         '모든 읽기가 주 DB 로 가는 것은 복제가 밀렸을 때(2번 실습)이고, 쓰기는 처음부터 주 DB 에서만 합니다.')
# 5
b.choice('같은 복제본으로 보내도 생기는 되돌아감',
         '3번 실습처럼 사용자 이름으로 복제본을 정했습니다. 그런데 replica1 이 장애로 빠져, 그 복제본을 쓰던 사용자들이 replica2 로 옮겨 갔습니다. replica2 는 replica1 보다 몇 초 뒤처져 있습니다. 이 사용자들이 겪을 수 있는 일은?',
         '옮겨 간 복제본이 어디까지 따라와 있었는지 보세요.',
         ['방금 보던 댓글 몇 개가 잠깐 안 보였다가 replica2 가 따라오면 다시 보인다',
          '이름으로 정한 번호가 그대로라 계속 빠진 replica1 에서 읽어 아무것도 안 보인다',
          '이름으로 정했으니 어느 복제본으로 옮겨도 늘 앞선 내용만 본다',
          '두 복제본의 내용이 섞여 같은 댓글이 두 번씩 보인다'], 0,
         '같은 복제본으로 보내는 방식은 그 복제본이 살아 있는 동안만 "한 번 본 것이 사라지지 않음" 을 지킵니다. 더 뒤처진 복제본으로 옮겨 가면 잠깐 뒤로 갈 수 있고, 복제본이 따라오면 다시 보입니다. '
         '빠진 복제본을 계속 고르는 것은 목록에서 빼지 않았을 때의 문제이고, 앞선 내용만 보게 해 주지는 않으며, 한 복제본만 읽으니 두 번씩 보이지도 않습니다.')
# 6
b.fill('이름을 숫자로 바꿔 복제본 고르기', '사용자 이름으로 1 또는 2 번 복제본을 고르려 합니다. 빈칸을 채우세요.', '파일이나 문자열의 체크섬(숫자)을 계산하는 명령입니다.',
       'n=$(( $(printf %s "$1" | {0} | cut -d" " -f1) % 2 + 1 ))', ['cksum', 'shuf', 'wc -c', 'sort'], [0],
       '`cksum` 은 입력을 숫자 하나(체크섬)로 바꿔, 같은 이름이면 언제나 같은 숫자를 냅니다. `shuf` 는 무작위로 섞어 매번 달라지고, `wc -c` 는 글자 수라 길이가 같은 이름이 모두 한쪽으로 몰립니다. `sort` 는 숫자를 만들지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 이 사용자가 마지막으로 쓴 지 10초가 안 됐으면 주 저장소에서 읽는다
```edit /srv/lab/r1/list.sh
 SRC=$D/replica
+[ $(( $(date +%s) - $(cat $D/last_write_$1 2>/dev/null || echo 0) )) -lt 10 ] && SRC=$D/primary
 cat $SRC/comments.txt
```

/srv/lab/r1/post.sh mina 안녕; /srv/lab/r1/list.sh mina

# 방금 쓴 사람만 잠깐 주 DB 에서 읽으니, 주 DB 에 더해지는 읽기는 '최근에 쓴 사람' 만큼이다. 10초는 복제 지연보다 넉넉하게 잡은 값이다''',
    2: '''# 복제본이 마지막으로 맞춘 시각(synced_at)이 30초보다 오래됐으면 주 저장소에서 읽는다
```edit /srv/lab/r2/list.sh
 SRC=$D/replica
+[ $(( $(date +%s) - $(cat $D/replica/synced_at) )) -gt 30 ] && SRC=$D/primary
 cat $SRC/comments.txt
```

/srv/lab/r2/list.sh jun

# 복제가 밀린 동안은 읽기가 모두 주 DB 로 가므로 주 DB 가 그 부하를 버틸 수 있는지도 봐야 한다. 실제 DB 에서는 복제 지연 값(Seconds_Behind_Master 등)을 이 시각 대신 쓴다''',
    3: '''# 무작위로 고르지 말고 사용자 이름의 체크섬으로 고른다. 같은 사용자는 늘 같은 복제본을 본다
```edit /srv/lab/r3/list.sh
 D=/srv/lab/r3
-n=$(( $(od -An -N1 -tu1 /dev/urandom) % 2 + 1 ))     # 1 또는 2 를 무작위로 고른다
+n=$(( $(printf %s "$1" | cksum | cut -d" " -f1) % 2 + 1 ))
 SRC=$D/replica$n
```

for i in 1 2 3 4 5; do /srv/lab/r3/list.sh mina | tail -n 1; done

# 같은 사람은 같은 복제본을 보니 한 번 본 댓글이 사라지지 않는다. 그 복제본이 빠지면 다른 복제본으로 옮겨 가며 잠깐 뒤로 갈 수 있다'''
})

if __name__ == '__main__':
    preview(b)
