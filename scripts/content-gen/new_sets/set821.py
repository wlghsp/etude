import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 821: 리눅스 기초 첫날 손연습(라운드 26, 입문). 한 과제에 개념 하나.
# 비교한 기존 세트: 1(pwd·cd·ls·mkdir·touch·cp·mv 이름 바꾸기·상대경로), 2(rm·cat·grep·chmod+x·ln -s·mkdir -p·find·du), 15(tail), 47·49(head·wc·sort),
#   65·10(chmod 600), 338(cp -a, ls -t | tail 로 오래된 백업 삭제), 347(find -exec mv), 127(fill: cp -r), 226(ls -S류).
# 새 점: 1) cp -r 로 폴더 통째 복사(터미널 과제로는 처음) 2) mv 로 파일을 다른 폴더로 옮기기(이름 바꾸기 아님)
#   3) cat 으로 여러 파일 이어 붙이기 4) ls -R 로 하위 폴더까지 한 번에 보기 5) ls -t 로 가장 최근에 바뀐 파일 이름 읽기(삭제 용도 아님) 6) ~ 와 $HOME 으로 홈 디렉터리에 파일 만들기
# 학습자는 root (etude-linux). 학습자 터미널은 / 에서 시작하므로 모든 경로는 절대 경로로 적는다.

CLEAN = "rm -rf /srv/lab /root/todo.txt /tmp/*.txt; mkdir -p /srv/lab"

COPY = CLEAN + "; mkdir -p /srv/lab/site/css /srv/lab/site/img && echo '<h1>hello</h1>' > /srv/lab/site/index.html && echo 'body{margin:0}' > /srv/lab/site/css/main.css && echo logo > /srv/lab/site/img/logo.txt"

MOVE = CLEAN + "; mkdir -p /srv/lab/inbox /srv/lab/archive && echo 'q3 sales 4210' > /srv/lab/inbox/report.txt && echo 'keep me here' > /srv/lab/inbox/todo-later.txt"

PARTS = CLEAN + "; mkdir -p /srv/lab/parts && echo 'Dear team,' > /srv/lab/parts/part1.txt && echo 'the deploy finished at noon.' > /srv/lab/parts/part2.txt && echo 'Thanks, Mina' > /srv/lab/parts/part3.txt"

TREE = CLEAN + "; mkdir -p /srv/lab/project/src /srv/lab/project/docs /srv/lab/project/src/utils && touch /srv/lab/project/README.md /srv/lab/project/src/main.txt /srv/lab/project/src/utils/helper.txt /srv/lab/project/docs/guide.txt"

NOTES = CLEAN + ("; mkdir -p /srv/lab/notes && cd /srv/lab/notes && for f in mon tue wed thu fri; do echo \"$f\" > $f.txt; done"
                 " && echo 'a much longer line so this file is the biggest one in the folder' >> mon.txt"
                 " && touch -d '2026-01-05 09:00' mon.txt && touch -d '2026-01-07 09:00' tue.txt && touch -d '2026-01-09 18:30' wed.txt"
                 " && touch -d '2026-01-06 12:00' thu.txt && touch -d '2026-01-08 09:00' fri.txt")

b = SetBuilder(821, '첫날의 터미널: 복사하고 옮기고 이어 붙이기',
               '리눅스를 처음 쓰는 날 가장 자주 하는 일을 손에 익힙니다. 폴더 통째로 복사하기, 파일을 다른 폴더로 옮기기, 파일 여러 개를 하나로 이어 붙이기, 하위 폴더까지 한 번에 보기, 가장 최근에 바뀐 파일 찾기, 홈 디렉터리에 파일 만들기를 한 과제에 하나씩 해 봅니다.',
               'linux', '리눅스', 1, 90, '🌱',
               [{"title": "cp(1)", "url": "https://man7.org/linux/man-pages/man1/cp.1.html"},
                {"title": "mv(1)", "url": "https://man7.org/linux/man-pages/man1/mv.1.html"},
                {"title": "cat(1)", "url": "https://man7.org/linux/man-pages/man1/cat.1.html"},
                {"title": "ls(1)", "url": "https://man7.org/linux/man-pages/man1/ls.1.html"}], 821)

# 1
b.nt('폴더 통째로 복사하기',
     '`/srv/lab/site` 폴더를 안에 든 파일까지 통째로 복사해서 `/srv/lab/site-backup` 폴더를 만드세요. 원본은 그대로 두어야 합니다.',
     '파일을 복사하는 `cp` 에 폴더 안까지 따라 들어가게 하는 옵션을 붙입니다. `cp --help` 에서 recursive(재귀) 를 찾아보세요.',
     "cp -r /srv/lab/site /srv/lab/site-backup\nls -R /srv/lab/site-backup\n\n# -r 이 없으면 cp 는 폴더를 복사하지 않고 omitting directory 라고 알려 준다",
     COPY, [chk('복사본 폴더가 만들어졌다', '[ -d /srv/lab/site-backup ] && [ -f /srv/lab/site-backup/index.html ]'),
            chk('안쪽 폴더의 파일까지 복사됐다', 'diff -r /srv/lab/site /srv/lab/site-backup >/dev/null 2>&1 && [ -f /srv/lab/site-backup/css/main.css ] && [ -f /srv/lab/site-backup/img/logo.txt ]'),
            chk('원본도 그대로다', '[ "$(cat /srv/lab/site/index.html)" = "<h1>hello</h1>" ] && [ -f /srv/lab/site/css/main.css ]')])
# 2
b.nt('파일을 다른 폴더로 옮기기',
     '`/srv/lab/inbox/report.txt` 를 `/srv/lab/archive` 폴더로 **옮기세요**. 옮긴 뒤 inbox 에는 report.txt 가 없어야 하고, 같은 폴더의 다른 파일은 그대로 있어야 합니다.',
     '복사(`cp`)는 원본이 남고, 옮기는 명령은 원본이 사라집니다. `mv`(이름 바꿀 때 쓰던 명령)로 도착 폴더를 적어 보세요.',
     "mv /srv/lab/inbox/report.txt /srv/lab/archive/\nls /srv/lab/inbox /srv/lab/archive\n\n# 같은 파일시스템 안에서 mv 는 내용을 복사하지 않고 이름(위치)만 바꾼다",
     MOVE, [chk('archive 에 report.txt 가 있다', '[ "$(cat /srv/lab/archive/report.txt 2>/dev/null)" = "q3 sales 4210" ]'),
            chk('inbox 에서는 사라졌다', '[ ! -e /srv/lab/inbox/report.txt ]'),
            chk('다른 파일은 inbox 에 그대로 있다', '[ "$(cat /srv/lab/inbox/todo-later.txt 2>/dev/null)" = "keep me here" ]')])
# 3
b.nt('파일 여러 개를 하나로 이어 붙이기',
     '`/srv/lab/parts` 안의 `part1.txt`, `part2.txt`, `part3.txt` 를 **번호 순서대로** 이어 붙여 `/srv/lab/full.txt` 하나로 만드세요. 원래 파일 세 개는 그대로 둡니다.',
     '`cat` 은 파일 내용을 화면에 보여 주는 명령인데, 파일 이름을 여러 개 주면 차례로 이어서 출력합니다. `>` 로 그 출력을 파일에 저장하면 됩니다. (예: `명령 > 파일`)',
     "cat /srv/lab/parts/part1.txt /srv/lab/parts/part2.txt /srv/lab/parts/part3.txt > /srv/lab/full.txt\ncat /srv/lab/full.txt\n\n# cat 은 \"이어 붙이다(concatenate)\" 에서 온 이름이다",
     PARTS, [chk('full.txt 가 만들어졌다', '[ -s /srv/lab/full.txt ]'),
             chk('세 파일 내용이 순서대로 들어 있다', '[ "$(cat /srv/lab/full.txt)" = "$(printf "Dear team,\\nthe deploy finished at noon.\\nThanks, Mina")" ]'),
             chk('원래 파일 세 개도 남아 있다', '[ "$(cat /srv/lab/parts/part2.txt 2>/dev/null)" = "the deploy finished at noon." ] && [ -s /srv/lab/parts/part1.txt ] && [ -s /srv/lab/parts/part3.txt ]')])
# 4
b.nt('하위 폴더까지 한 번에 보기',
     '`/srv/lab/project` 안의 파일과 하위 폴더 안의 파일까지 **한 번에** 나열한 결과를 `/tmp/tree.txt` 에 저장하세요.',
     '`ls -R`(recursive)은 하위 폴더 안까지 차례로 보여 줍니다. `>` 로 결과를 파일에 저장하세요.',
     "ls -R /srv/lab/project > /tmp/tree.txt\ncat /tmp/tree.txt\n\n# -R 은 Recursive. 폴더마다 \"경로:\" 제목줄이 붙고 그 아래에 안의 이름이 나온다",
     TREE, [chk('결과 파일이 있다', '[ -s /tmp/tree.txt ]'),
            chk('하위 폴더의 파일까지 들어 있다', 'grep -qx "helper.txt" /tmp/tree.txt && grep -qx "guide.txt" /tmp/tree.txt && grep -qx "main.txt" /tmp/tree.txt && grep -qx "README.md" /tmp/tree.txt'),
            chk('나열한 결과와 같다', '[ "$(grep -v ":$" /tmp/tree.txt | grep -v "^$" | sort)" = "$(ls -R /srv/lab/project | grep -v ":$" | grep -v "^$" | sort)" ]')])
# 5
b.nt('가장 최근에 바뀐 파일 찾기',
     '`/srv/lab/notes` 폴더에서 **가장 최근에 수정된 파일**의 이름을 `/tmp/latest.txt` 에 적으세요. (이름 한 개만)',
     '`ls -t` 는 수정 시각순(최근 것이 먼저)으로 보여 줍니다. 맨 앞 이름 하나만 저장하세요.',
     "ls -t /srv/lab/notes\nls -t /srv/lab/notes | head -n 1 > /tmp/latest.txt\ncat /tmp/latest.txt\n\n# -t 는 수정 시각이 최근인 것부터 보여 준다. 이름순이나 크기순과 결과가 다를 수 있다",
     NOTES, [chk('이름을 적은 파일이 있다', '[ -s /tmp/latest.txt ]'),
             chk('가장 최근에 수정된 파일이다', '[ "$(tr -d "[:space:]" < /tmp/latest.txt | sed "s#.*/##")" = "$(ls -t /srv/lab/notes | head -n 1)" ]')])
# 6
b.nt('홈 디렉터리에 메모 만들기',
     '**홈 디렉터리**에 `todo.txt` 파일을 만들고 안에 `first day` 라고 적으세요. 홈 디렉터리의 실제 경로는 몰라도 됩니다. 그 경로를 대신하는 짧은 기호가 있습니다.',
     '`~` 는 현재 사용자의 홈 디렉터리를 뜻합니다(`$HOME` 도 같은 곳). `echo "글자" > 파일` 로 글자를 파일에 적을 수 있습니다.',
     "echo 'first day' > ~/todo.txt\ncat ~/todo.txt\n\n# ~ 는 쉘이 홈 디렉터리 경로(여기서는 $HOME)로 바꿔 준다",
     CLEAN, [chk('홈 디렉터리에 todo.txt 가 있다', '[ -f "$HOME/todo.txt" ]'),
             chk('내용이 first day 다', '[ "$(cat "$HOME/todo.txt" 2>/dev/null)" = "first day" ]')])
# 7
b.choice('옮기기와 복사하기의 차이', '`mv a.txt /tmp/` 를 실행했습니다. 맞는 설명은?', '앞의 2번 실습에서 inbox 에 무엇이 남았는지 떠올려 보세요.',
         ['a.txt 가 /tmp 로 옮겨져서 원래 자리에는 없다', 'a.txt 가 /tmp 로 복사되어 원래 자리에도 남는다', 'a.txt 의 내용만 /tmp 로 가고 빈 파일이 남는다', 'a.txt 가 휴지통으로 가서 /tmp 에는 없다'], 0,
         'mv 는 파일을 새 위치로 옮기므로 원래 자리에서는 사라집니다. 원본을 남기려면 cp 를 씁니다. 리눅스 터미널에는 기본 휴지통이 없어서 rm 으로 지운 파일은 되돌리기 어렵습니다.')
# 8
b.fill('덮어쓰기 기호', '`full.txt` 가 이미 있는데, 옛 내용은 지우고 `cat` 결과로 새로 채우려고 합니다. 빈칸을 채우세요.', '파일을 비우고 새로 쓰는 기호입니다.',
       'cat part1.txt part2.txt {0} full.txt', ['>', '>>', '<', '|'], [0],
       '`>` 는 파일을 비우고 새로 씁니다. `>>` 는 기존 내용 뒤에 이어 쓰고, `<` 는 파일을 입력으로 읽고, `|` 는 다른 명령으로 넘깁니다.')
# 9
b.order('새 폴더에서 파일 만들기 순서', '새 폴더를 만들고, 그 폴더 안으로 들어가 빈 파일을 만든 뒤, 만든 파일이 보이는지 확인하려고 합니다. 순서대로 놓으세요.', '앞의 일이 끝나야 다음 일을 할 수 있는지 하나씩 따져 보세요.',
        ['touch note.txt 로 빈 파일을 만든다', 'ls 로 파일이 보이는지 확인한다', 'mkdir work 로 폴더를 만든다', 'cd work 로 폴더 안으로 들어간다'], [2, 3, 0, 1],
        '폴더가 있어야 들어갈 수 있고(mkdir, cd), 들어간 위치에서 touch 하면 그 폴더에 파일이 생기며, 마지막에 ls 로 확인합니다.')

if __name__ == '__main__':
    preview(b)
