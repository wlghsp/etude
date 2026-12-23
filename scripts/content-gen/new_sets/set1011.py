import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1011: 스토리지 단원 21 쉬운 실습 — 퀴즈 398(NFS 서버 내보내기)·399(NFS 클라이언트 마운트) 뒤, 실습 595 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 스토리지 분야는 실습 비율이 가장 낮다(16%). 398·399 뒤 실습 595 는 NFS 를 두 문항(허용 대상, Stale)만 다룬다.
#   번호 1000~1019 는 실습 비중 보강 세트용.
# 샌드박스 linux: NFS 서버·클라이언트 도구가 없다. /etc/exports 형식 파일, fstab 줄, nfsstat -m 출력을 읽고 고치는 방식이다.
# 비교한 세트: 595(iSCSI·multipath·NFS export 허용 대상·Stale file handle), 536(fstab), 1005(UUID fstab 줄).
# 새 각도(398·399 의 옵션): 읽기 전용·sync·root_squash 로 내보내기, 호스트와 괄호 사이 공백 함정(누구에게나 rw),
#   no_root_squash 찾기, hard·vers·_netdev 클라이언트 줄, soft 로 붙은 마운트 찾기.

E = "/srv/nfs/exports"

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

PREP = "rm -rf /srv/nfs /tmp/*.txt; mkdir -p /srv/nfs"

EX1 = """# /etc/exports (파일 서버 fs01)
/srv/home    10.0.5.0/24(rw,sync,root_squash)
"""
S1 = PREP + "; " + put(E, EX1)

EX2 = """# /etc/exports (파일 서버 fs02)
/srv/home     10.0.5.0/24(rw,sync,root_squash)
/srv/build    10.0.7.0/24 (rw,sync)
/srv/archive  10.0.5.0/24(ro,sync)
"""
S2 = PREP + "; " + put(E, EX2)

EX3 = """# /etc/exports (파일 서버 fs03)
/srv/home      10.0.5.0/24(rw,sync,root_squash)
/srv/backup    10.0.9.20(rw,sync,no_root_squash)
/srv/media     10.0.5.0/24(ro,sync,all_squash)
/srv/images    10.0.8.0/24(rw,sync,no_root_squash,no_subtree_check)
/srv/docs      10.0.5.0/24(ro,sync)
"""
S3 = PREP + "; " + put(E, EX3)

S4 = PREP

NFSSTAT = """/mnt/home from fs01:/srv/home
 Flags:	rw,relatime,vers=4.1,rsize=1048576,wsize=1048576,namlen=255,hard,proto=tcp,timeo=600,retrans=2,sec=sys,clientaddr=10.0.5.31,local_lock=none,addr=10.0.5.10

/mnt/build from fs02:/srv/build
 Flags:	rw,relatime,vers=3,rsize=65536,wsize=65536,namlen=255,soft,proto=tcp,timeo=30,retrans=2,sec=sys,mountaddr=10.0.7.10,mountvers=3,mountport=20048,mountproto=udp,local_lock=none,addr=10.0.7.10

/mnt/archive from fs02:/srv/archive
 Flags:	ro,relatime,vers=4.2,rsize=1048576,wsize=1048576,namlen=255,hard,proto=tcp,timeo=600,retrans=2,sec=sys,clientaddr=10.0.5.31,local_lock=none,addr=10.0.7.10

/mnt/docs from fs03:/srv/docs
 Flags:	ro,relatime,vers=4.1,rsize=1048576,wsize=1048576,namlen=255,soft,proto=tcp,timeo=100,retrans=3,sec=sys,clientaddr=10.0.5.31,local_lock=none,addr=10.0.9.10

/mnt/db-dump from fs03:/srv/backup
 Flags:	rw,relatime,vers=4.1,rsize=1048576,wsize=1048576,namlen=255,soft,proto=tcp,timeo=100,retrans=3,sec=sys,clientaddr=10.0.5.31,local_lock=none,addr=10.0.9.10
"""
S5 = PREP + "; " + put("/srv/nfs/nfsstat-m.txt", NFSSTAT)

def line_of(path):
    return f'grep -E "^[[:space:]]*{path}[[:space:]]" {E}'

b = SetBuilder(1011, 'NFS 내보내기와 마운트 설정 다루기: 읽기 전용 내보내기, 괄호 앞 공백 함정, no_root_squash, 클라이언트 fstab 줄, soft 마운트 찾기',
               '앞 퀴즈에서 본 NFS 서버의 exports 옵션과 클라이언트 마운트 옵션을 설정 파일로 직접 다뤄 봅니다. 실제 서버에서는 /etc/exports 를 고친 뒤 exportfs -ra 로, 클라이언트는 mount -a 로 반영합니다.',
               'linux', '스토리지', 21, 0, '📂',
               [{"title": "exports(5)", "url": "https://man7.org/linux/man-pages/man5/exports.5.html"}, {"title": "nfs(5)", "url": "https://man7.org/linux/man-pages/man5/nfs.5.html"}], 1011)
b.use_case = '파일 서버의 공유 폴더를 열거나 보안 점검을 하거나, 클라이언트가 NFS 를 붙일 때 옵션을 정하고, 데이터가 깨질 위험이 있는 마운트를 찾을 때 써요.'

# 1
b.nt('읽기 전용으로 내보내기',
     f'`{E}` 는 파일 서버의 `/etc/exports` 입니다. `/srv/manual` 폴더를 `10.0.5.0/24` 대역에 읽기 전용으로 내보내는 줄을 더하세요. 쓰기는 디스크에 반영된 뒤 응답하게(동기) 하고, 클라이언트의 root 는 익명 사용자로 바꾸게 합니다. 기존 줄은 그대로 둡니다.',
     '한 줄은 `경로 대상(옵션,옵션)` 꼴입니다. 대상과 괄호 사이에 공백이 있으면 안 됩니다. 옵션 이름은 퀴즈 398 에서 본 것입니다.',
     f"cat {E}\necho '/srv/manual  10.0.5.0/24(ro,sync,root_squash)' >> {E}\ncat {E}\n\n# 실제 서버에서는 exportfs -ra 로 반영하고 exportfs -v 로 확인한다. root_squash 는 기본값이지만 적어 두면 읽는 사람이 헷갈리지 않는다",
     S1,
     [chk('기존 줄은 그대로다', f'grep -q "^/srv/home    10.0.5.0/24(rw,sync,root_squash)$" {E}'),
      chk('/srv/manual 을 그 대역에 붙여 내보낸다', line_of('/srv/manual') + ' | grep -Eq "[[:space:]]10\\.0\\.5\\.0/24\\("'),
      chk('요구한 내보내기 옵션이 모두 맞다', 'o=$(' + line_of('/srv/manual') + ' | sed "s/.*(//; s/).*//" | tr "," "\\n"); echo "$o" | grep -qx ro && echo "$o" | grep -qx sync && ! echo "$o" | grep -qx rw && ! echo "$o" | grep -qx no_root_squash')])

# 2
b.nt('누구에게나 열린 내보내기',
     f'보안 점검에서 `{E}` 의 한 줄이 "모든 호스트에 읽기·쓰기로 열려 있다"는 지적을 받았습니다. 작성자는 한 대역에만 열었다고 생각했습니다. 그 줄을 작성자가 뜻한 대로 고치세요. 다른 줄은 그대로 둡니다.',
     '대상과 괄호 사이의 공백 하나가 뜻을 바꿉니다. 공백이 있으면 괄호 안 옵션은 어떤 대상에 붙을까요?',
     f"cat -A {E}\nsed -i 's#10.0.7.0/24 (rw,sync)#10.0.7.0/24(rw,sync)#' {E}\ncat {E}\n\n# '대상 (옵션)' 은 '대상(기본 옵션: 읽기 전용)' 과 '*(옵션)' 두 항목으로 읽혀 모든 호스트에 rw 로 열린다. exportfs -v 로 실제 적용 결과를 보면 바로 드러난다",
     S2,
     [chk('/srv/build 줄에 괄호 앞 공백이 없다', line_of('/srv/build') + ' | grep -Eq "10\\.0\\.7\\.0/24\\(rw,sync\\)" && ! ' + line_of('/srv/build') + ' | grep -Eq "[[:space:]]\\("'),
      chk('다른 줄은 그대로다', f'grep -q "^/srv/home     10.0.5.0/24(rw,sync,root_squash)$" {E} && grep -q "^/srv/archive  10.0.5.0/24(ro,sync)$" {E}')])

# 3
b.nt('root 권한을 그대로 넘기는 내보내기 찾기',
     f'`{E}` 에서 클라이언트의 root 를 서버에서도 root 로 대접하는(root 를 익명으로 바꾸지 않는) 내보내기 경로를 한 줄에 하나씩 `/tmp/norootsquash.txt` 에 쓰세요.',
     '퀴즈 398 에서 본 squash 옵션 중, root 를 바꾸지 않게 하는 것을 찾으세요.',
     f"grep -v '^#' {E} | grep no_root_squash\ngrep -v '^#' {E} | grep no_root_squash | awk '{{print $1}}' > /tmp/norootsquash.txt\ncat /tmp/norootsquash.txt\n\n# no_root_squash 면 클라이언트의 root 가 서버 파일을 root 로 바꿀 수 있다. 백업 서버처럼 꼭 필요한 곳만, 대상도 한 호스트로 좁힌다",
     S3,
     [chk('/tmp/norootsquash.txt 를 썼다', '[ -s /tmp/norootsquash.txt ]'),
      chk('해당 경로를 모두, 그것만 골랐다', '[ "$(grep . /tmp/norootsquash.txt | tr -d " \\t" | sort | tr "\\n" " ")" = "/srv/backup /srv/images " ]')])

# 4
b.nt('클라이언트 fstab 줄 쓰기',
     '앱 서버가 부팅할 때 `fs01:/srv/home` 을 `/mnt/home` 에 NFS 4.1 로 붙이려 합니다. 서버가 잠깐 멈춰도 쓰기가 오류로 끊기지 않고 기다렸다 이어 가게 하고, 네트워크가 올라온 뒤에 붙게 하세요. 이 줄을 `/tmp/fstab.nfs` 에 쓰세요(dump 0, passno 0).',
     '형식 칸은 nfs 입니다. 옵션은 버전, 서버가 응답할 때까지 기다리는 방식, 네트워크가 필요한 파일시스템이라는 표시 셋입니다. 퀴즈 399 를 떠올려 보세요.',
     "echo 'fs01:/srv/home /mnt/home nfs vers=4.1,hard,_netdev 0 0' > /tmp/fstab.nfs\ncat /tmp/fstab.nfs\n\n# soft 는 시간이 지나면 오류를 돌려줘 쓰던 파일이 깨질 수 있다. 쓰기가 있는 마운트는 hard 가 기본이다. systemd 는 nfs 형식을 보고 네트워크를 기다리지만 _netdev 를 적어 두면 분명하다",
     S4,
     [chk('한 줄에 여섯 칸이다', '[ "$(grep -c . /tmp/fstab.nfs)" = 1 ] && [ "$(awk "{print NF}" /tmp/fstab.nfs)" = 6 ]'),
      chk('장치·붙일 곳·형식이 맞다', 'awk \'$1=="fs01:/srv/home" && $2=="/mnt/home" && ($3=="nfs" || $3=="nfs4") && $5=="0" && $6=="0" {ok=1} END {exit !ok}\' /tmp/fstab.nfs'),
      chk('요구한 버전·기다리는 방식·부팅 순서 옵션이다', 'o=$(awk \'{print $4}\' /tmp/fstab.nfs | tr "," "\\n"); echo "$o" | grep -Eqx "(vers|nfsvers)=4\\.1" && echo "$o" | grep -qx hard && echo "$o" | grep -qx _netdev && ! echo "$o" | grep -qx soft')])

# 5
b.nt('데이터가 깨질 수 있는 마운트 찾기',
     '앱 서버의 `nfsstat -m` 출력이 `/srv/nfs/nfsstat-m.txt` 에 있습니다. 쓰기가 가능한데(rw) soft 로 붙어 있어, 서버가 느려지면 쓰기가 오류로 끊겨 파일이 깨질 수 있는 마운트 지점을 한 줄에 하나씩 `/tmp/soft.txt` 에 쓰세요.',
     '각 마운트는 "지점 from 서버" 줄과 그 아래 Flags 줄로 되어 있습니다. 두 줄을 짝지어 보세요. 읽기 전용 마운트는 쓰기가 없어 덜 위험합니다.',
     "cat /srv/nfs/nfsstat-m.txt\nawk '/ from /{m=$1} /Flags:/ && /(^|[\\t,])rw,/ && /,soft,/ {print m}' /srv/nfs/nfsstat-m.txt > /tmp/soft.txt\ncat /tmp/soft.txt\n\n# soft 는 timeo·retrans 만큼 기다린 뒤 EIO 를 돌려준다. 쓰기 마운트는 hard 로 바꾸고, 응답 없는 서버 때문에 프로세스가 멈추는 것은 감시로 잡는다",
     S5,
     [chk('/tmp/soft.txt 를 썼다', '[ -s /tmp/soft.txt ]'),
      chk('rw 이면서 soft 인 마운트만 골랐다', '[ "$(grep . /tmp/soft.txt | tr -d " \\t" | sort | tr "\\n" " ")" = "/mnt/build /mnt/db-dump " ]')])

b.choice('대상과 괄호 사이의 공백',
         '/etc/exports 에 `/srv/data 10.0.1.0/24 (rw)` 라고 썼습니다. 어떻게 내보내질까요?',
         '공백이 항목을 나눕니다.',
         ['10.0.1.0/24 에는 기본 옵션(읽기 전용)으로, 모든 호스트에는 rw 로', '10.0.1.0/24 에만 rw 로', '문법 오류로 내보내지 않는다', '모든 호스트에 읽기 전용으로'], 0,
         '공백이 있으면 `10.0.1.0/24` 와 `(rw)` 가 따로 읽히고, 대상 없는 `(rw)` 는 모든 호스트(*)에 붙습니다. 그래서 의도와 달리 누구나 쓸 수 있게 열립니다.')

b.fill('바뀐 exports 반영하기',
       '/etc/exports 를 고친 뒤 NFS 서버를 재시작하지 않고 모든 내보내기를 다시 읽게 하려 합니다. 빈칸을 고르세요.',
       '모두(all) 다시(re) 내보내는 옵션입니다.',
       'exportfs {0}',
       ['-ra', '-v', '-u', '-f'], [0],
       '`exportfs -ra` 는 /etc/exports 를 다시 읽어 모든 내보내기를 맞춥니다. `-v` 는 지금 상태 보기, `-u` 는 내보내기 해제, `-f` 는 커널 내보내기 표 비우기입니다.')

b.order('NFS 공유를 새로 여는 순서',
        '파일 서버에 새 NFS 공유를 열고 클라이언트에 붙이려 합니다. 알맞은 순서로 카드를 놓으세요.',
        '서버에서 반영하고 확인한 뒤 클라이언트로 넘어갑니다.',
        ['클라이언트 fstab 에 줄을 넣고 mount -a 로 붙인 뒤 확인한다', '/etc/exports 에 줄을 더한다', 'exportfs -ra 로 반영하고 exportfs -v 로 확인한다', '클라이언트에서 붙이기 전에 그 서버로 접속(2049 포트)이 되는지 본다'], [1, 2, 3, 0],
        '서버에서 exports 를 고치고 exportfs -ra 로 반영한 뒤 -v 로 실제 옵션을 확인합니다. 클라이언트에서 서버로 접속이 되는지 먼저 보고, fstab 에 넣어 mount -a 로 붙인 뒤 확인합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    5: '''# 지점 줄과 Flags 줄이 짝이다. Flags 가 rw 로 시작하면서 soft 가 있는 것을 찾는다
cat /srv/nfs/nfsstat-m.txt
grep -B 1 'rw,.*,soft,' /srv/nfs/nfsstat-m.txt

printf '%s\\n' /mnt/build /mnt/db-dump > /tmp/soft.txt

# soft 는 timeo·retrans 만큼 기다린 뒤 EIO 를 돌려준다. 쓰기 마운트는 hard 로 바꾸고, 응답 없는 서버 때문에 프로세스가 멈추는 것은 감시로 잡는다''',
})

if __name__ == '__main__':
    preview(b)
