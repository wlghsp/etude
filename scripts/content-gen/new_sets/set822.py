import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 822: 리눅스 도구 다루기 입문 실습 (단원 2, 라운드 26 초보 라운드). 과제 하나에 도구 하나.
# 비교한 것: 리눅스 분야 터미널 과제 전체 제목(1~15·44·47~50·7·10·341·344·347·480·648·659·661·669·676·719 등)과 단원 2 퀴즈(7·9·15·17·30·44·47·48·49·50).
# 새 각도:
#  1 grep -L: 48 은 -l(든 파일)·-v·-c 까지였고, 글자가 "없는" 파일 찾기는 없음
#  2 uniq -d: 49 는 uniq -c 와 sort|uniq, 659 는 주문 분류 문제. 여기서는 신청 명단에서 두 번 이상 나온 이름만 뽑는 입문용
#  3 wc -w: 49·341 은 wc -l 만. 단어 수는 새 옵션
#  4 dirname: basename/dirname 은 퀴즈(204)에만 있었고 터미널 과제는 없음 (tar --exclude 는 338 과 겹쳐 뺐다)
#  5 cut -c: 47·49·344 는 cut -d -f (칸). 글자 위치로 자르기는 새 옵션
#  6 find -iname: 44 는 -name, 669 는 보고서. 대소문자 섞인 확장자는 새 각도
# 학습자는 root (etude-linux). 정답 값은 setup 에 쓰지 않고 체크가 살아 있는 파일에서 다시 계산한다.

CLEAN = "rm -rf /srv/lab /tmp/*.txt /tmp/*.tar.gz; mkdir -p /srv/lab"

CONF = CLEAN + ("; mkdir -p /srv/lab/conf && cd /srv/lab/conf"
                " && printf 'port=80\\ntimeout=30\\n' > web.conf"
                " && printf 'port=3306\\ntimeout=60\\n' > db.conf"
                " && printf 'port=6379\\nmaxmemory=64mb\\n' > cache.conf"
                " && printf 'port=5672\\ntimeout=15\\n' > queue.conf"
                " && printf 'port=25\\nrelay=none\\n' > mail.conf")

SIGNUP = CLEAN + "; printf 'kim\\nlee\\npark\\nchoi\\nlee\\njung\\nkang\\nkim\\nyoon\\nhan\\nchoi\\nlim\\nkim\\n' > /srv/lab/signup.txt"

NOTE = CLEAN + ("; i=1; : > /srv/lab/note.txt; n=$(( $(date +%s) % 12 + 8 ))"
                "; while [ $i -le $n ]; do case $((i % 3)) in 0) echo \"line $i of the daily note\";; 1) echo \"memo $i\";; *) echo \"check the backup job $i\";; esac; i=$((i+1)); done > /srv/lab/note.txt")

PATHS = CLEAN + "; printf '/srv/lab/reports/2026/q3/summary.csv\\n/srv/lab/other/readme.txt\\n' > /srv/lab/paths.txt"

STAMPS = CLEAN + ("; printf '2026-11-25 14:03:11 nginx restarted\\n2026-11-25 14:05:40 disk usage 91 percent\\n2026-11-26 02:10:09 backup finished\\n"
                  "2026-11-26 09:00:01 deploy started\\n2026-11-27 18:44:27 login failed for admin\\n' > /srv/lab/stamps.log")

PHOTOS = CLEAN + ("; mkdir -p /srv/lab/photos/trip && cd /srv/lab/photos"
                  " && touch beach.jpg Sunset.JPG city.png notes.txt trip/Hotel.Jpg trip/map.pdf trip/lake.jpeg")

b = SetBuilder(822, '도구 다루기 입문: 명령 하나씩 손으로 해 보기',
               '리눅스 도구를 하나씩 직접 써 봅니다. 글자가 없는 파일 찾기, 두 번 나온 이름 뽑기, 단어 수 세기, 경로에서 폴더 부분만 뽑기, 줄의 앞 글자만 자르기, 대소문자 섞인 이름 찾기를 해 봅니다.',
               'linux', '리눅스', 2, 90, '🧰',
               [{"title": "grep(1)", "url": "https://man7.org/linux/man-pages/man1/grep.1.html"},
                {"title": "tar(1)", "url": "https://man7.org/linux/man-pages/man1/tar.1.html"},
                {"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"}], 822)

# 1
b.nt('글자가 없는 파일 찾기',
     '/srv/lab/conf 폴더의 설정 파일 중 timeout 이라는 글자가 없는 파일의 이름을 한 줄에 하나씩 /tmp/answer1.txt 에 적으세요. 경로가 같이 적혀도 됩니다.',
     'grep 에는 글자가 있는 파일 대신, 글자가 없는 파일의 이름만 보여 주는 대문자 옵션이 있습니다. --help 에서 찾아보세요.',
     "grep -L timeout /srv/lab/conf/* > /tmp/answer1.txt\ncat /tmp/answer1.txt\n\n# -L 은 글자가 없는 파일 이름, 소문자 -l 은 글자가 있는 파일 이름이다",
     CONF, [chk('결과 파일이 있다', '[ -s /tmp/answer1.txt ]'),
            chk('timeout 이 없는 파일만 정확히 적혀 있다', 'cd /srv/lab/conf && [ "$(sed "s#.*/##" /tmp/answer1.txt | grep -v "^$" | sort | tr "\\n" " ")" = "$(grep -L timeout * | sort | tr "\\n" " ")" ]')])
# 2
b.nt('두 번 이상 나온 이름 뽑기',
     '/srv/lab/signup.txt 는 신청자 이름이 한 줄에 하나씩 적힌 명단입니다. 두 번 이상 신청한 이름만 한 번씩 /tmp/answer2.txt 에 적으세요.',
     'uniq 는 이웃한 같은 줄끼리만 비교합니다. 먼저 정렬하고, 중복된 줄만 보여 주는 uniq 옵션을 찾아보세요.',
     "sort /srv/lab/signup.txt | uniq -d > /tmp/answer2.txt\ncat /tmp/answer2.txt\n\n# uniq -d 는 이웃한 같은 줄이 둘 이상일 때 한 번만 보여 준다. 그래서 먼저 sort 한다",
     SIGNUP, [chk('결과 파일이 있다', '[ -s /tmp/answer2.txt ]'),
              chk('두 번 이상 나온 이름이 한 번씩만 적혀 있다', '[ "$(sort /tmp/answer2.txt | tr "\\n" " ")" = "$(sort /srv/lab/signup.txt | uniq -d | tr "\\n" " ")" ]')])
# 3
b.nt('메모의 단어 수 세기',
     '/srv/lab/note.txt 에 들어 있는 단어가 모두 몇 개인지 숫자만 /tmp/answer3.txt 에 적으세요.',
     'wc 는 줄 수 말고도 단어 수, 글자 수를 셀 수 있습니다. wc --help 에서 단어를 세는 옵션을 찾아보세요.',
     "wc -w < /srv/lab/note.txt > /tmp/answer3.txt\ncat /tmp/answer3.txt\n\n# wc -l 은 줄, wc -w 는 단어, wc -c 는 바이트 수다. 파일 이름 없이 숫자만 나오게 < 로 입력을 넘겼다",
     NOTE, [chk('결과 파일이 있다', '[ -s /tmp/answer3.txt ]'),
            chk('단어 수가 맞다', '[ "$(tr -dc 0-9 < /tmp/answer3.txt)" = "$(wc -w < /srv/lab/note.txt | tr -dc 0-9)" ]')])
# 4
b.nt('경로에서 폴더 부분만 뽑기',
     '/srv/lab/paths.txt 의 첫 줄에 적힌 파일 경로에서 파일 이름은 빼고 폴더 경로만 /tmp/answer4.txt 에 적으세요.',
     '경로를 나눠 주는 명령이 둘 있어요. dirname 은 폴더 부분을, basename 은 파일 이름 부분을 돌려줍니다(예: dirname /a/b/c.txt → /a/b). 첫 줄은 head -n 1 로 꺼낼 수 있습니다.',
     "dirname \"$(head -n 1 /srv/lab/paths.txt)\" > /tmp/answer4.txt\ncat /tmp/answer4.txt\n\n# dirname 은 폴더 부분, basename 은 파일 이름 부분만 돌려준다",
     PATHS, [chk('결과 파일이 있다', '[ -s /tmp/answer4.txt ]'),
             chk('폴더 경로만 정확히 적혀 있다', '[ "$(cat /tmp/answer4.txt)" = "$(dirname "$(head -n 1 /srv/lab/paths.txt)")" ]')])
# 5
b.nt('줄의 앞 글자만 자르기',
     '/srv/lab/stamps.log 는 줄마다 2026-11-25 처럼 날짜로 시작합니다. 줄마다 맨 앞 날짜 10글자만 잘라 /tmp/answer5.txt 에 적으세요.',
     'cut 은 칸(-f) 말고 몇 번째 글자부터 몇 번째 글자까지(-c)로도 자를 수 있습니다.',
     "cut -c1-10 /srv/lab/stamps.log > /tmp/answer5.txt\ncat /tmp/answer5.txt\n\n# -c1-10 은 1번째부터 10번째 글자까지다. 날짜 모양이 항상 10글자라 잘 맞는다",
     STAMPS, [chk('결과 파일이 있다', '[ -s /tmp/answer5.txt ]'),
              chk('줄마다 날짜 10글자만 남았다', 'cut -c1-10 /srv/lab/stamps.log > /tmp/.s822exp; cmp -s /tmp/.s822exp /tmp/answer5.txt; r=$?; rm -f /tmp/.s822exp; [ $r -eq 0 ]')])
# 6
b.nt('대소문자 섞인 이름으로 찾기',
     '/srv/lab/photos 아래에서 이름이 .jpg 로 끝나는 파일을 모두 찾아 경로를 /tmp/answer6.txt 에 적으세요. 확장자를 대문자로 쓴 파일도 포함입니다. (.jpeg 는 제외)',
     'find 의 이름 조건 -name 은 대소문자를 구분합니다. find --help 에서 i 로 시작하는 이름 옵션을 찾아보세요.',
     "find /srv/lab/photos -type f -iname '*.jpg' > /tmp/answer6.txt\ncat /tmp/answer6.txt\n\n# -iname 은 -name 과 같지만 대소문자를 구분하지 않는다. 따옴표로 묶어야 *.jpg 를 find 가 직접 받는다",
     PHOTOS, [chk('결과 파일이 있다', '[ -s /tmp/answer6.txt ]'),
              chk('.jpg 파일만 정확히 적혀 있다', 'cd /srv/lab/photos && [ "$(sed "s#.*/##" /tmp/answer6.txt | grep -v "^$" | sort | tr "\\n" " ")" = "$(find . -type f -iname "*.jpg" | sed "s#.*/##" | sort | tr "\\n" " ")" ]')])
# 7
b.choice('글자가 없는 파일', '폴더 안의 파일 중 특정 글자가 들어 있지 않은 파일의 이름을 보고 싶습니다. 알맞은 grep 옵션은?', '소문자와 대문자의 뜻이 반대입니다.',
         ['-L : 글자가 없는 파일의 이름을 보여 준다', '-l : 글자가 없는 파일의 이름을 보여 준다', '-c : 글자가 없는 파일의 이름을 보여 준다', '-n : 글자가 없는 파일의 이름을 보여 준다'], 0,
         '-L(대문자)은 글자가 없는 파일 이름, -l(소문자)은 글자가 있는 파일 이름을 보여 줍니다. -c 는 맞은 줄 수, -n 은 줄 번호를 붙입니다.')
# 8
b.fill('중복된 줄만 보기', '정렬한 명단에서 두 번 이상 나온 줄만 한 번씩 보려고 합니다. 빈칸을 채우세요.', '중복된 줄만 보여 주는 옵션입니다.',
       'sort names.txt | uniq -{0}', ['d', 'u', 'q', 'x'], [0],
       'uniq -d 는 중복된 줄만 한 번씩 보여 주고, -u 는 한 번만 나온 줄만 보여 줍니다. uniq 는 이웃한 줄만 비교하므로 먼저 sort 합니다.')
# 9
b.order('폴더 백업 확인하기', '폴더를 tar.gz 로 묶고, 묶은 파일이 쓸 만한지 확인합니다. 먼저 묶고, 안의 파일 목록을 본 뒤, 복원을 시험할 빈 폴더를 만들어 그 안에 풉니다.', '묶은 것이 있어야 볼 수 있고, 풀 곳이 있어야 풉니다.',
        ['tar tzf 로 안의 파일 목록을 확인한다', 'mkdir 로 시험용 빈 폴더를 만든다', 'tar xzf 로 시험용 폴더에 푼다', 'tar czf 로 폴더를 묶는다'], [3, 0, 1, 2],
        '먼저 tar czf 로 묶고, tar tzf 로 안을 확인합니다. 그다음 시험용 빈 폴더를 만들고 tar xzf 로 풀어 제대로 복원되는지 봅니다.')

if __name__ == '__main__':
    preview(b)
