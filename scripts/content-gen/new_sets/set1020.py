import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1020: 스토리지 단원 70 쉬운 실습 — 퀴즈 447(/etc/fstab 읽기)·448(findmnt) 뒤, 퀴즈 444 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 스토리지 분야 실습 비율이 가장 낮다(19%). 단원 70 은 퀴즈 열 개 사이에 실습이 둘뿐이다. 번호 1000~1059 는 실습 비중 보강 세트용.
# 샌드박스 linux: 마운트는 못 하지만 findmnt --verify --tab-file 은 진짜로 돈다. 이미지 파일에 mke2fs·mkswap 으로 파일시스템을 만들고,
#   setup 이 blkid 로 캐시(/run/blkid/blkid.tab)에 올려 두면 LABEL=·UUID= 가 그 이미지로 풀린다(2026-12-04 컨테이너에서 확인).
#   이미지 파일이라 "non-bind mount source ... regular file" 경고([W])는 늘 나온다. 채점은 오류([E])만 본다.
# 비교한 세트: 1005(UUID fstab 줄 쓰기), 578(이미지 파일 손연습), 536(fstab). findmnt --verify 를 실제로 돌리는 실습은 없었다.
# 새 각도: --verify 로 오류 찾기, 형식 불일치 고치기, 철자 틀린 LABEL 고치기, 오류 0 으로 만들기, LABEL 을 UUID 로 바꾸기.

F = "/srv/fs/fstab"
FSTAB = """# /etc/fstab (app01)
LABEL=DATA         /mnt/data    ext4  defaults,loop  0 2
/srv/img/logs.img  /mnt/logs    xfs   defaults,loop  0 2
LABEL=BAKUP        /mnt/backup  ext2  defaults,loop  0 2
LABEL=SWAP         none         swap  sw             0 0
"""

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

SETUP = ("rm -rf /srv/img /srv/fs /mnt/data /mnt/logs /mnt/backup /tmp/*.txt /run/blkid; mkdir -p /srv/img /srv/fs /mnt/data /mnt/logs; "
         "truncate -s 8M /srv/img/data.img /srv/img/logs.img /srv/img/backup.img /srv/img/swap.img; chmod 600 /srv/img/swap.img; "
         "mke2fs -q -t ext4 -L DATA /srv/img/data.img; mke2fs -q -t ext4 -L LOGS /srv/img/logs.img; mke2fs -q -t ext2 -L BACKUP /srv/img/backup.img; "
         "mkswap -L SWAP /srv/img/swap.img >/dev/null 2>&1; blkid /srv/img/*.img >/dev/null; " + put(F, FSTAB))

VERIFY = f"LC_ALL=C findmnt --verify --verbose --tab-file {F} 2>&1"

def target_errors(t):
    # 그 대상(target) 구역에 [E] 줄이 있으면 0 을 돌려준다
    return VERIFY + " | awk -v t=" + t + " '/^[^ ]/ {cur=$1} cur==t && /\\[E\\]/ {e=1} END {exit !e}'"

def line_of(t):
    return f"awk '$2==\"{t}\"' {F}"

KEEP = (f'[ "$(grep -v "^[[:space:]]*#" {F} | grep -c .)" = 4 ] && '
        f'[ "$(grep -v "^[[:space:]]*#" {F} | awk \'NF\' | awk \'{{print $2}}\' | sort | tr "\\n" " ")" = "/mnt/backup /mnt/data /mnt/logs none " ]')

b = SetBuilder(1020, 'findmnt --verify 로 fstab 점검하기: 오류 찾기, 형식 불일치, 철자 틀린 LABEL, 오류 없게 만들기, LABEL 을 UUID 로',
               '앞 퀴즈에서 본 fstab 과 findmnt 를 진짜 도구로 다뤄 봅니다. 이 실습 환경은 마운트를 할 수 없어서, 디스크 대신 이미지 파일에 파일시스템을 만들어 두었습니다. findmnt --verify 는 fstab 을 마운트하지 않고 점검하므로 그대로 쓸 수 있습니다.',
               'linux', '스토리지', 70, 0, '🩺',
               [{"title": "findmnt(8)", "url": "https://man7.org/linux/man-pages/man8/findmnt.8.html"}, {"title": "fstab(5)", "url": "https://man7.org/linux/man-pages/man5/fstab.5.html"}], 1020)
b.use_case = 'fstab 을 고친 뒤 재부팅하기 전에, 잘못된 줄 때문에 서버가 응급 모드로 떨어지지 않게 미리 점검할 때 써요.'

# 1
b.nt('fstab 의 오류 찾기',
     f'`{F}` 는 이 서버의 fstab 입니다(이미지 파일 `/srv/img/*.img` 가 디스크 역할을 합니다). 재부팅 전에 `findmnt --verify` 로 점검해, 오류([E])가 있는 마운트 대상(두 번째 칸)을 한 줄에 하나씩 `/tmp/errors.txt` 에 쓰세요. 경고([W])만 있는 대상은 빼세요.',
     '다른 fstab 파일을 점검하려면 --tab-file 로 경로를 줍니다. --verbose 를 붙이면 대상마다 무엇을 봤는지 나옵니다.',
     f"findmnt --verify --verbose --tab-file {F}\nfindmnt --verify --verbose --tab-file {F} | awk '/^[^ ]/ {{t=$1}} /\\[E\\]/ {{print t}}' | sort -u > /tmp/errors.txt\ncat /tmp/errors.txt\n\n# 이미지 파일이라 'non-bind mount source ... regular file' 경고는 늘 나온다. 실제 서버에서는 fstab 을 고친 뒤 findmnt --verify 와 mount -a 로 확인하고 재부팅한다",
     SETUP,
     [chk('/tmp/errors.txt 를 썼다', '[ -s /tmp/errors.txt ]'),
      chk('오류가 있는 대상을 모두, 그것만 골랐다', '[ "$(tr -s " \\t" "\\n" < /tmp/errors.txt | grep . | sort -u | tr "\\n" " ")" = "/mnt/backup /mnt/logs " ]')])

# 2
b.nt('형식이 맞지 않는 줄 고치기',
     f'`{F}` 에서 `/mnt/logs` 줄은 fstab 에 적힌 파일시스템 형식과 실제 이미지의 형식이 다릅니다. 실제 형식을 확인해 그 줄을 고치세요. 다른 칸과 다른 줄은 그대로 둡니다.',
     'blkid 로 이미지 파일을 보면 TYPE 이 나옵니다. findmnt --verify 의 오류 문장에도 실제 형식이 나옵니다.',
     f"blkid /srv/img/logs.img\nsed -i 's#^\\(/srv/img/logs.img[[:space:]]*/mnt/logs[[:space:]]*\\)xfs#\\1ext4#' {F}\nfindmnt --verify --tab-file {F}\n\n# 형식이 틀리면 부팅 때 그 마운트가 실패한다. nofail 이 없으면 서버가 응급 모드로 떨어진다",
     SETUP,
     [chk('fstab 줄 구성이 그대로다', KEEP),
      chk('/mnt/logs 의 형식 오류가 없다', '! ' + VERIFY + ' | grep -q "does not match" && ' + line_of('/mnt/logs') + ' | awk \'$1=="/srv/img/logs.img" && $3=="ext4" && $4=="defaults,loop" && $5=="0" && $6=="2" {ok=1} END {exit !ok}\'')])

# 3
b.nt('찾을 수 없는 LABEL 고치기',
     f'`{F}` 의 `/mnt/backup` 줄은 장치를 찾지 못한다는 오류가 납니다. 이미지 파일 `/srv/img/backup.img` 를 가리키도록 첫 칸을 고치세요(LABEL= 이나 UUID= 중 무엇을 써도 됩니다). 마운트 대상 디렉터리가 없다는 오류는 이 문제에서 다루지 않습니다.',
     'blkid 로 backup.img 의 LABEL 과 UUID 를 보세요. fstab 의 LABEL 과 글자 하나가 다를 수 있습니다.',
     f"blkid /srv/img/backup.img\nsed -i 's/^LABEL=BAKUP /LABEL=BACKUP/' {F}\nfindmnt --verify --verbose --tab-file {F} | grep -A4 '^/mnt/backup'\n\n# LABEL 은 사람이 붙인 이름이라 오타나 겹침이 생기기 쉽다. 디스크를 바꾸면 UUID 도 바뀌니 fstab 을 함께 고친다",
     SETUP,
     [chk('fstab 줄 구성이 그대로다', KEEP),
      chk('/mnt/backup 이 그 이미지를 가리킨다', f's=$({line_of("/mnt/backup")} | awk \'{{print $1}}\' | tr -d \'"\'); u=$(blkid -s UUID -o value /srv/img/backup.img); [ "$s" = LABEL=BACKUP ] || [ "$s" = "UUID=$u" ] || [ "$s" = /srv/img/backup.img ]'),
      chk('장치를 찾지 못한다는 오류가 없다', '! ' + VERIFY + ' | grep -q "required source"')])

# 4
b.nt('오류가 하나도 없게 만들기',
     f'`{F}` 를 재부팅해도 안전하게 만들려 합니다. `findmnt --verify --tab-file {F}` 가 오류 0 개를 보이게 고치세요. 경고는 남아도 됩니다. 줄을 지우거나 주석으로 막지 말고, 네 마운트를 모두 살립니다.',
     '--verbose 출력을 대상별로 보면 오류마다 원인이 적혀 있습니다. 원인이 fstab 이 아니라 서버 쪽에 있는 오류도 있습니다.',
     f"findmnt --verify --verbose --tab-file {F}\nsed -i 's#^\\(/srv/img/logs.img[[:space:]]*/mnt/logs[[:space:]]*\\)xfs#\\1ext4#; s/^LABEL=BAKUP /LABEL=BACKUP/' {F}\nmkdir -p /mnt/backup\nfindmnt --verify --tab-file {F}\n\n# 오류가 0 이어도 옵션 철자(defualts 같은 것)는 잡지 못한다. 마지막으로 mount -a 를 해 보고 재부팅한다",
     SETUP,
     [chk('fstab 줄 구성이 그대로다', KEEP),
      chk('findmnt --verify 의 오류가 0 개다', f'LC_ALL=C findmnt --verify --tab-file {F} 2>&1 | grep -Eq "^(0 parse errors, 0 errors|Success, no errors)"'),
      chk('마운트 대상과 옵션은 바꾸지 않았다', f'[ "$(grep -v "^[[:space:]]*#" {F} | awk \'NF {{print $2, $4}}\' | sort | tr "\\n" " ")" = "/mnt/backup defaults,loop /mnt/data defaults,loop /mnt/logs defaults,loop none sw " ]')])

# 5
b.nt('LABEL 대신 UUID 로 가리키기',
     f'다른 디스크에도 DATA 라는 레이블이 붙을 수 있어서, `{F}` 의 `/mnt/data` 줄을 그 이미지의 UUID 로 가리키게 바꾸려 합니다. 첫 칸을 `UUID=...` 꼴로 바꾸세요. 다른 칸과 다른 줄은 그대로 둡니다.',
     'blkid 로 그 이미지의 UUID 를 보세요. -s 로 볼 항목만 고를 수 있습니다.',
     f"u=$(blkid -s UUID -o value /srv/img/data.img)\nsed -i \"s/^LABEL=DATA /UUID=$u /\" {F}\ngrep /mnt/data {F}\nfindmnt --verify --verbose --tab-file {F} | grep -A3 '^/mnt/data'\n\n# 같은 레이블이 둘이면 어느 장치가 붙을지 알 수 없다. UUID 는 mkfs 할 때 정해져 거의 겹치지 않는다(디스크를 통째로 복제하면 겹칠 수 있다)",
     SETUP,
     [chk('fstab 줄 구성이 그대로다', KEEP),
      chk('/mnt/data 가 그 이미지의 UUID 를 가리킨다', f'u=$(blkid -s UUID -o value /srv/img/data.img); ' + line_of('/mnt/data') + ' | tr -d \'"\' | awk -v u="UUID=$u" \'$1==u && $3=="ext4" && $4=="defaults,loop" && $5=="0" && $6=="2" {ok=1} END {exit !ok}\''),
      chk('/mnt/data 에 오류가 없다', '! { ' + target_errors('/mnt/data') + '; }')])

b.choice('findmnt --verify 가 놓치는 것',
         'fstab 을 고친 뒤 `findmnt --verify` 가 "0 parse errors, 0 errors" 를 보였습니다. 그래도 남아 있을 수 있는 문제는 무엇일까요?',
         '--verbose 로 보면 옵션은 읽기만 하고 판정하지 않는 것이 보입니다.',
         ['마운트 옵션의 철자 오류(defualts 같은 것)', '없는 마운트 디렉터리', 'fstab 과 실제 디스크의 형식이 다름', '찾을 수 없는 UUID'], 0,
         'findmnt --verify 는 대상 디렉터리, 장치(LABEL·UUID) 찾기, 형식 일치를 점검하지만 파일시스템별 옵션이 맞는지는 판정하지 않습니다. 그래서 고친 뒤에는 mount -a 로 실제로 붙여 보고 재부팅합니다.')

b.fill('UUID 값만 뽑기',
       'fstab 에 넣으려고 장치의 UUID 값만 한 줄로 뽑으려 합니다. 빈칸을 고르세요.',
       '출력 형식(-o) 중 값만 보여 주는 것입니다.',
       'blkid -s UUID -o {0} /dev/vdb1',
       ['value', 'export', 'full', 'device'], [0],
       '`-o value` 는 태그 이름 없이 값만 보여 줍니다. `-o export` 는 UUID=... 처럼 셸 변수 꼴, `-o full` 은 기본 출력, `-o device` 는 장치 이름만 보여 줍니다.')

if __name__ == '__main__':
    preview(b)
