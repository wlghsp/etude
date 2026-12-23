import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1031: 스토리지 단원 21 실습 — 디스크 이미지 백업 1026 바로 뒤, 장애 상황집 598 앞에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 공개 기준(실습 문항 29%)까지 스토리지 실습이 모자란다. 진짜 명령 실습.
# 백업 파일 40일치(날마다 하나, 이름에 날짜, mtime 도 그 시각)를 만들고 find·stat·date·gzip·tar 로 운영 점검을 한다.
# 비교한 세트: 581(tar 전체·증분·체크섬·부분 복원), 1026(이미지 백업·gzip -t·체크섬으로 불량 가리기).
# 새 각도: 백업을 "만드는" 것이 아니라 쌓인 백업을 "운영" 한다. 마지막 백업이 RPO 안인가, 오래된 백업 고르기(find -mtime),
#   크기가 갑자기 줄어든 백업 찾기, 가장 최근의 온전한 백업에서 꺼내기, 보관 정책(최근 14일 + 그 이전은 일요일만)대로 정리.

B = "/backup"
O = "/restore"
# 가장 최근 백업은 h0 시간 전: 6~16(RPO 안) 또는 30~40(RPO 위반). 24시간 경계와 날짜 경계(나머지 h0 mod 24)에서 6시간 넘게 떨어뜨려,
#   풀고 나서 몇 시간 뒤에 채점해도 답이 바뀌지 않게 한다(리뷰 차단 반영). 14일 경계의 파일이 일요일이면 5번에서 -mtime +14 실수를 못 잡는다(1/7, 수용).
# 하나는 끝이 잘려 있고(가장 최근), 하나는 크기가 갑자기 작다(데이터 디렉터리가 빈 채로 백업됨)
SETUP = (f"rm -rf {B} {O} /tmp/bk /tmp/*.txt /var/tmp/.lab_*; mkdir -p {B} {O} /tmp/bk/etc /tmp/bk/data; "
         "now=$(date +%s); h0=$(( 6 + $(od -An -N1 -tu1 /dev/urandom) % 11 )); [ $(( $(od -An -N1 -tu1 /dev/urandom) % 2 )) = 0 ] && h0=$(( h0 + 24 )); tiny=$(( 3 + $(od -An -N1 -tu1 /dev/urandom) % 8 )); "
         "for d in $(seq 0 39); do t=$(( now - h0*3600 - d*86400 )); day=$(date -d @$t +%Y%m%d); "
         "echo \"version=$day\" > /tmp/bk/etc/app.conf; rm -f /tmp/bk/data/*; "
         "if [ $d != $tiny ]; then head -c $(( 200000 + $(od -An -N2 -tu2 /dev/urandom) )) /dev/urandom > /tmp/bk/data/db.bin; fi; "
         f"tar -C /tmp/bk -czf {B}/db-$day.tar.gz etc data; "
         f"[ $d = 1 ] && tar -xzOf {B}/db-$day.tar.gz etc/app.conf | sha256sum | cut -d' ' -f1 > /var/tmp/.lab_good; "
         f"[ $d = $tiny ] && echo db-$day.tar.gz >> /var/tmp/.lab_bad; "
         f"if [ $d = 0 ]; then s=$(stat -c %s {B}/db-$day.tar.gz); truncate -s $(( s / 2 )) {B}/db-$day.tar.gz; echo db-$day.tar.gz >> /var/tmp/.lab_bad; fi; "
         f"touch -d @$t {B}/db-$day.tar.gz; echo \"db-$day.tar.gz $t\" >> /var/tmp/.lab_list; done; "
         "sort -o /var/tmp/.lab_bad /var/tmp/.lab_bad; rm -rf /tmp/bk")

b = SetBuilder(1031, '쌓인 백업 운영하기: 마지막 백업이 RPO 안인가, 오래된 백업 고르기, 크기가 갑자기 준 백업 찾기, 가장 최근의 온전한 백업에서 꺼내기, 보관 정책대로 정리',
               '날마다 쌓이는 DB 백업 40일치를 find·stat·date·gzip·tar 로 점검하고 정리합니다. 백업이 제때 돌았는지, 쓸 수 있는지, 보관 정책대로 남아 있는지를 직접 확인합니다.',
               'linux', '스토리지', 21, 0, '🗄️',
               [{"title": "find(1) -mtime", "url": "https://man7.org/linux/man-pages/man1/find.1.html"}, {"title": "stat(1)", "url": "https://man7.org/linux/man-pages/man1/stat.1.html"}, {"title": "date(1)", "url": "https://man7.org/linux/man-pages/man1/date.1.html"}, {"title": "gzip(1) -t", "url": "https://man7.org/linux/man-pages/man1/gzip.1.html"}], 1031)
b.use_case = '백업이 매일 쌓이는 서버를 맡았을 때, 제때 돌았는지·쓸 수 있는지·보관 정책대로 남았는지 확인하고 정리할 수 있어요.'

INTRO = f'`{B}` 에 DB 백업이 하루 하나씩 `db-YYYYMMDD.tar.gz` 이름으로 쌓여 있습니다. 파일의 수정 시각(mtime)이 그 백업을 만든 시각입니다.\n\n'

# 1
b.nt('마지막 백업이 RPO 안인가',
     INTRO + '이 DB 의 RPO(잃어도 되는 최대 시간)는 24시간입니다. **가장 최근 백업이 지금부터 몇 시간 전**에 만들어졌는지 시간 단위 정수(소수점 아래 버림)를 첫 줄에, 24시간 이내면 `ok`, 넘었으면 `violated` 를 둘째 줄에 `/tmp/rpo.txt` 로 쓰세요.',
     '`ls -t` 로 가장 최근 파일을 고르고 `stat -c %Y` 로 mtime 을 초로 읽습니다. 지금 시각은 `date +%s` 입니다.',
     f"latest=$(ls -t {B}/db-*.tar.gz | head -1)\nls -l --time-style=+'%F %T' $latest\nh=$(( ($(date +%s) - $(stat -c %Y $latest)) / 3600 ))\necho $h > /tmp/rpo.txt\n[ $h -le 24 ] && echo ok >> /tmp/rpo.txt || echo violated >> /tmp/rpo.txt\ncat /tmp/rpo.txt\n\n# 백업 작업이 조용히 멈춰도 알림이 없으면 며칠 뒤에야 안다. 가장 최근 백업의 나이를 감시 항목으로 두는 것이 기본이다",
     SETUP,
     [chk('시간이 맞다', f'v=$(sed -n 1p /tmp/rpo.txt 2>/dev/null | tr -d " "); a=$(( ($(date +%s) - $(stat -c %Y "$(ls -t {B}/db-*.tar.gz | head -1)")) / 3600 )); [ -n "$v" ] && [ "$v" -eq "$v" ] 2>/dev/null && [ $((v-a)) -le 1 ] && [ $((a-v)) -le 1 ]'),
      chk('판단이 맞다', f'a=$(( ($(date +%s) - $(stat -c %Y "$(ls -t {B}/db-*.tar.gz | head -1)")) / 3600 )); [ $a -le 24 ] && e=ok || e=violated; [ "$(sed -n 2p /tmp/rpo.txt 2>/dev/null | tr -d " ")" = $e ]')])

# 2
b.nt('14일 넘은 백업 고르기',
     INTRO + '만든 지 **14일(14×24시간) 이상** 지난 백업의 파일 이름(경로 없이)을 이름순으로 한 줄에 하나씩 `/tmp/old.txt` 에 쓰세요. 아직 지우지는 않습니다.',
     'find 의 -mtime 은 지난 시간을 24시간 단위로 버림한 값과 비교합니다. -mtime +13 이 "14일 이상" 입니다(+14 는 15일 이상). 이름만 뽑으려면 -printf \'%f\\n\' 을 씁니다.',
     f"find {B} -name 'db-*.tar.gz' -mtime +13 -printf '%f\\n' | sort > /tmp/old.txt\ncat /tmp/old.txt\nwc -l /tmp/old.txt\n\n# -mtime +14 로 쓰면 하루가 밀린다. 지우기 전에는 이렇게 목록부터 뽑아 본다",
     SETUP,
     [chk('14일 넘은 백업을 모두, 그것만 적었다', f'[ -s /tmp/old.txt ] && [ "$(grep -v "^$" /tmp/old.txt | xargs -n1 basename)" = "$(find {B} -name "db-*.tar.gz" -mtime +13 -printf "%f\\n" | sort)" ]'),
      chk('백업은 지우지 않았다', f'[ $(ls {B}/db-*.tar.gz | wc -l) = 40 ]')])

# 3
b.nt('쓸 수 없는 백업 찾기',
     INTRO + '쓸 수 없는 백업이 섞여 있다는 보고가 왔습니다. 압축이 깨진 백업(끝이 잘림)과, 압축은 멀쩡하지만 **크기가 다른 날 백업의 중앙값의 절반도 안 되는** 백업(데이터가 빈 채로 백업됨)의 파일 이름을 이름순으로 한 줄에 하나씩 `/tmp/bad.txt` 에 쓰세요.',
     '`gzip -t` 는 풀지 않고 압축이 온전한지 검사합니다. 크기는 `stat -c \'%s %n\'` 으로 뽑아 정렬한 뒤 가운데 값을 중앙값으로 쓰면 됩니다.',
     f"cd {B}\nfor f in db-*.tar.gz; do gzip -t $f 2>/dev/null || echo $f; done > /tmp/broken.txt\nstat -c '%s %n' db-*.tar.gz | sort -n > /tmp/sizes.txt\nmed=$(awk '{{a[NR]=$1}} END{{print a[int((NR+1)/2)]}}' /tmp/sizes.txt)\nawk -v m=$med '$1 < m/2 {{print $2}}' /tmp/sizes.txt > /tmp/small.txt\nsort -u /tmp/broken.txt /tmp/small.txt > /tmp/bad.txt\ncat /tmp/bad.txt\n\n# 백업 작업이 \"성공\" 으로 끝났어도 내용이 비었을 수 있다. 크기 변화도 감시 항목으로 둔다",
     SETUP,
     [chk('쓸 수 없는 백업을 모두, 그것만 적었다', '[ -s /tmp/bad.txt ] && [ "$(grep -v "^$" /tmp/bad.txt | xargs -n1 basename | sort -u)" = "$(cat /var/tmp/.lab_bad)" ]')])

# 4
b.nt('가장 최근의 온전한 백업에서 설정 꺼내기',
     INTRO + f'설정 파일이 잘못 바뀌어 백업에서 되살려야 합니다. 압축이 온전한 백업 가운데 **가장 최근 것**에서 `etc/app.conf` 하나만 꺼내 `{O}/app.conf` 로 두세요. 백업 파일은 고치지 마세요.',
     '최근 것부터 차례로 `gzip -t` 로 검사해 처음 통과하는 백업을 고릅니다. tar 는 -O 로 파일 하나를 표준출력으로 꺼낼 수 있습니다.',
     f"for f in $(ls -t {B}/db-*.tar.gz); do gzip -t $f 2>/dev/null && break; done\necho \"쓸 백업: $f\"\ntar -xzOf $f etc/app.conf > {O}/app.conf\ncat {O}/app.conf\n\n# 가장 최근 파일이 곧 쓸 수 있는 백업이라는 보장은 없다. 복원 절차에 검사 단계를 넣어 둔다",
     SETUP,
     [chk('가장 최근의 온전한 백업에 든 설정과 같다', f'[ "$(sha256sum {O}/app.conf 2>/dev/null | cut -d" " -f1)" = "$(cat /var/tmp/.lab_good)" ]'),
      chk('백업 파일은 그대로다', f'[ $(ls {B}/db-*.tar.gz | wc -l) = 40 ]')])

# 5
b.nt('보관 정책대로 정리하기',
     INTRO + '보관 정책은 이렇습니다. 만든 지 **14일이 안 된** 백업은 모두 남기고, **14일 이상** 지난 백업은 **일요일 백업**(파일 이름의 날짜가 일요일)만 남깁니다. 정책에 맞지 않는 백업을 지우세요. 남겨야 할 백업은 지우면 안 됩니다.',
     'find -mtime +13 으로 14일 이상인 것을 고르고, 이름에서 날짜를 꺼내 `date -d YYYYMMDD +%u` 로 요일을 봅니다(7 이 일요일).',
     f"for f in $(find {B} -name 'db-*.tar.gz' -mtime +13); do\n  d=$(basename $f .tar.gz); d=${{d#db-}}\n  [ $(date -d $d +%u) = 7 ] || rm -v $f\ndone\nls {B}\n\n# 지우는 스크립트는 먼저 rm 대신 echo 로 돌려 목록을 확인한 뒤 실행한다. 일요일 것만 남기면 주 단위 복원 지점이 생긴다(GFS 보관의 \"아버지\" 세대)",
     SETUP,
     [chk('정책에 맞는 백업이 모두 남아 있다', f'now=$(date +%s); while read n t; do age=$(( (now - t) / 86400 )); d=${{n#db-}}; d=${{d%.tar.gz}}; if [ $age -lt 14 ] || [ $(date -d $d +%u) = 7 ]; then [ -f {B}/$n ] || exit 1; fi; done < /var/tmp/.lab_list'),
      chk('정책에 맞지 않는 백업이 지워졌다', f'now=$(date +%s); while read n t; do age=$(( (now - t) / 86400 )); d=${{n#db-}}; d=${{d%.tar.gz}}; if [ $age -ge 14 ] && [ $(date -d $d +%u) != 7 ]; then [ -f {B}/$n ] && exit 1; fi; done < /var/tmp/.lab_list; true')])

b.choice('find -mtime 의 숫자',
         '오늘 지운다면 정확히 "만든 지 7일(7×24시간) 이상 지난" 파일만 골라야 합니다. 어느 것이 맞을까요?',
         'find 는 지난 시간을 24시간 단위로 버림한 값과 비교합니다.',
         ['-mtime +6', '-mtime +7', '-mtime 7', '-mtime -7'], 0,
         '-mtime n 은 (지난 시간 ÷ 24시간)을 버림한 값이 n 과 같은지 봅니다. +6 은 그 값이 6 보다 큰 것, 곧 7×24시간 이상입니다. +7 이면 8일 이상이라 하루가 밀립니다. -7 은 7일이 안 된 것입니다.')

b.fill('지난 시각을 시간으로',
       '파일 f 가 몇 시간 전에 수정됐는지 구합니다. 빈칸을 고르세요.',
       '지금 시각과 파일 수정 시각을 둘 다 1970년부터 센 초로 읽습니다.',
       'echo $(( ($(date {0}) - $(stat -c {1} f)) / 3600 ))',
       ['+%s', '%Y', '%s', '%y'], [0, 1],
       '`date +%s` 는 지금을, `stat -c %Y` 는 수정 시각을 초로 줍니다. 그 차를 3600 으로 나누면 시간입니다. `stat -c %s` 는 크기, `%y` 는 사람이 읽는 시각 문자열입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 가장 최근 백업과 만든 시각을 본다
ls -lt /backup | head -3
date

# 정확한 시간 수는 초로 바꿔 뺀 뒤 3600 으로 나눈다
echo $((($(date +%s) - $(stat -c %Y /backup/db-20261221.tar.gz)) / 3600))

# 24 이하면 ok, 넘으면 violated 다
printf '%s\\n' 37 violated > /tmp/rpo.txt

# 백업 작업이 조용히 멈춰도 알림이 없으면 며칠 뒤에야 안다. 가장 최근 백업의 나이를 감시 항목으로 두는 것이 기본이다''',
    3: EX + '''cd /backup

# 압축이 깨진 백업을 찾는다. 멀쩡한 파일은 아무것도 나오지 않는다
for f in db-*.tar.gz; do gzip -t $f; done

# 크기순으로 늘어놓는다. 가운데쯤 있는 값의 절반보다 작은 것이 빈 백업이다
ls -lSr

printf '%s\\n' db-20261213.tar.gz db-20261221.tar.gz > /tmp/bad.txt

# 백업 작업이 "성공" 으로 끝났어도 내용이 비었을 수 있다. 크기 변화도 감시 항목으로 둔다''',
})

if __name__ == '__main__':
    preview(b)
