import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1048: 스토리지 단원 70 실습 — XFS 실습 1038 바로 뒤에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 스토리지 실습 비율 27.9%(기준 29%). 진짜 명령 실습 우선.
# 마운트 없이 xfsprogs 5.13 으로 XFS 안을 다룬다(2026-12-04 컨테이너에서 확인): mkfs.xfs -p 프로토 파일로 내용 넣기,
#   xfs_db path·bmap 으로 파일이 놓인 블록 찾아 dd 로 꺼내기, xfs_metadump -o 로 지원 요청용 메타데이터 덤프, xfs_copy 로 새 UUID 복제,
#   커널 로그의 섹터 번호와 inode 번호로 어느 파일인지 찾기(blockget -n 뒤 daddr·blockuse -n, ncheck -i).
# 비교한 세트: 1038(만들기·ftype·UUID·repair·슈퍼블록 계산), 1045(mke2fs -d), 1022·1042(debugfs), 579(fsck 출력에서 inode).
# 새 각도: XFS 의 startblock 은 AG 번호를 비트로 붙인 값이라 바이트 위치를 (AG×agblocks + AG 안 블록)×블록크기 로 구한다.
# data.img: /data/f1~f6.bin(크기 무작위), /etc/app.conf. 5번 섹터와 6번 inode 의 대상 파일은 setup 이 무작위로 고르고 정답을 숨겨 둔다.

X = "/root/xfs"
SRC = "/var/tmp/.lab_src"
SETUP = (f"rm -rf {X} /srv/conf /tmp/*.txt /tmp/*.bin /tmp/*.md /tmp/proto /var/tmp/.lab_*; mkdir -p {X} {SRC} /srv/conf/nginx /srv/conf/app && "
         "printf 'worker_processes 4;\\n' > /srv/conf/nginx/nginx.conf && printf 'server { listen 80; }\\n' > /srv/conf/nginx/site.conf && "
         "printf 'DB_HOST=db1\\nPOOL=20\\n' > /srv/conf/app/app.env && "
         f"cd {SRC} && for i in 1 2 3 4 5 6; do head -c $(( $(od -An -N2 -tu2 /dev/urandom) * 4 + 50000 )) /dev/urandom > f$i.bin; done && printf 'mode=prod\\n' > app.conf && "
         "printf '/dev/null\\n0 0\\nd--755 0 0\\netc d--755 0 0\\napp.conf ---644 0 0 %s/app.conf\\n$\\ndata d--755 0 0\\n' $PWD > p && "
         "for i in 1 2 3 4 5 6; do echo \"f$i.bin ---600 0 0 $PWD/f$i.bin\" >> p; done && printf '$\\n$\\n' >> p && "
         f"truncate -s 320M {X}/data.img && mkfs.xfs -q -L data -p p {X}/data.img && rm p && "
         f"set -- $(od -An -N2 -tu1 /dev/urandom); a=$(( $1 % 6 + 1 )); c=$(( ($1 + $2 % 5 + 1) % 6 + 1 )); "
         f"fb=$(xfs_db -r -c \"path /data/f$a.bin\" -c bmap {X}/data.img | sed -n 's/.*startblock \\([0-9]*\\) .*/\\1/p'); "
         f"d=$(xfs_db -r -c \"convert fsblock $((fb + 2)) daddr\" {X}/data.img | sed 's/.*(\\(.*\\))/\\1/'); "
         f"ino=$(xfs_db -r -c \"path /data/f$c.bin\" -c 'stack' {X}/data.img | sed -n 's/.*inode \\([0-9]*\\),.*/\\1/p'); "
         "echo data/f$a.bin > /var/tmp/.lab_sect && echo data/f$c.bin > /var/tmp/.lab_ino && "
         "printf '[81233.418202] blk_update_request: I/O error, dev vdb, sector %s op 0x0:(READ) flags 0x0 phys_seg 1 prio class 0\\n"
         "[81233.418755] Buffer I/O error on dev vdb, logical block %s, async page read\\n' $((d + 3)) $(( (d + 3) / 8 )) > /var/tmp/.lab_k1 && "
         "printf '[90211.002113] XFS (vdb): Metadata corruption detected at xfs_dinode_verify+0x1a2/0x5e0 [xfs], inode 0x%x dinode\\n"
         "[90211.002541] XFS (vdb): Unmount and run xfs_repair\\n' $ino > /var/tmp/.lab_k2 && "
         "mkdir -p /var/log && cat /var/tmp/.lab_k1 /var/tmp/.lab_k2 > /var/log/kern.log && "
         f"xfs_admin -u {X}/data.img | sed 's/^UUID = //' > /var/tmp/.lab_uuid && cd /")

def dbp(img, path):
    return f"xfs_db -r -c 'path {path}' -c 'p core.size' {img} 2>/dev/null | sed 's/^core.size = //'"
def uuid(img):
    return f"$(xfs_admin -u {img} 2>/dev/null | sed 's/^UUID = //')"
def path_ok(f, hidden):
    return f'[ "$(sed "s:^/::; s/[[:space:]]*$//" {f} 2>/dev/null | head -1)" = "$(cat {hidden})" ] && [ $(grep -c . {f}) = 1 ]'

b = SetBuilder(1048, 'xfs_db 로 마운트 없이 XFS 들여다보기: 프로토 파일로 내용 넣기, 블록을 찾아 파일 꺼내기, 지원 요청용 메타데이터 덤프, 새 UUID 로 복제, 오류 섹터와 inode 로 파일 찾기',
               '마운트할 수 없는 XFS 디스크 이미지를 xfsprogs 로 다룹니다. mkfs.xfs -p 로 내용을 넣어 만들고, xfs_db 로 파일이 놓인 블록을 찾아 dd 로 꺼내고, 지원 요청에 보낼 메타데이터 덤프를 뜨고, xfs_copy 로 복제하고, 커널 로그의 섹터 번호와 inode 번호가 어느 파일인지 찾습니다.',
               'linux', '스토리지', 70, 0, '🔬',
               [{"title": "xfs_db(8)", "url": "https://man7.org/linux/man-pages/man8/xfs_db.8.html"}, {"title": "xfs_metadump(8)", "url": "https://man7.org/linux/man-pages/man8/xfs_metadump.8.html"}, {"title": "mkfs.xfs(8): -p protofile", "url": "https://man7.org/linux/man-pages/man8/mkfs.xfs.8.html"}], 1048)
b.use_case = '마운트할 수 없는 XFS 디스크에서 파일을 꺼내거나, 커널 로그의 오류 위치가 어느 파일인지 찾거나, 지원 요청용 덤프를 떠야 할 때 써요.'

INTRO = (f'`{X}/data.img` 는 서버에서 떼어 온 데이터 디스크(XFS, 파티션 없이 통째로)입니다. 마운트는 할 수 없으니 `xfs_db -r -c "명령" 이미지` 로 읽기만 하며 다룹니다. '
         '`path /경로` 로 파일 inode 를 고르고, 이어서 `bmap`(놓인 블록), `p core.size`(크기) 같은 명령을 `-c` 로 덧붙입니다.\n\n')

# 1
b.nt('프로토 파일로 내용 넣어 만들기',
     INTRO + f'`/srv/conf` 디렉터리의 내용(하위 디렉터리 `nginx`, `app` 과 그 안의 파일)을 그대로 담은 XFS 이미지 `{X}/conf.img`(320MiB)를 마운트 없이 만드세요. 레이블은 `conf` 입니다.',
     'mkfs.xfs -p 프로토파일 은 파일에 적은 목록대로 내용을 넣습니다. 첫 두 줄은 /dev/null 과 0 0, 다음은 루트 d--755 0 0 이고, 디렉터리는 이름 d--755 0 0 로 열고 $ 로 닫으며, 파일은 이름 ---644 0 0 원본경로 입니다.',
     f"cat > /tmp/proto <<'P'\n/dev/null\n0 0\nd--755 0 0\nnginx d--755 0 0\nnginx.conf ---644 0 0 /srv/conf/nginx/nginx.conf\nsite.conf ---644 0 0 /srv/conf/nginx/site.conf\n$\napp d--755 0 0\napp.env ---600 0 0 /srv/conf/app/app.env\n$\n$\nP\ntruncate -s 320M {X}/conf.img\nmkfs.xfs -L conf -p /tmp/proto {X}/conf.img\nxfs_db -r -c 'ls /nginx' {X}/conf.img\n\n# XFS 는 최소 크기가 있다(이 환경의 xfsprogs 5.13 은 16MiB, 최신 버전은 약 300MiB). 모드 자리는 종류(- 파일, d 디렉터리) 한 글자, setuid·setgid 자리 두 글자, 8진수 권한 세 자리다",
     SETUP,
     [chk('레이블이 conf 인 XFS 다', f"xfs_admin -l {X}/conf.img 2>/dev/null | grep -q '\"conf\"'"),
      chk('파일 3개가 같은 크기로 들어 있다', f'[ "$({dbp(f"{X}/conf.img", "/nginx/nginx.conf")})" = "$(stat -c %s /srv/conf/nginx/nginx.conf)" ] && [ "$({dbp(f"{X}/conf.img", "/nginx/site.conf")})" = "$(stat -c %s /srv/conf/nginx/site.conf)" ] && [ "$({dbp(f"{X}/conf.img", "/app/app.env")})" = "$(stat -c %s /srv/conf/app/app.env)" ]')])

# 2
b.nt('놓인 블록을 찾아 파일 꺼내기',
     INTRO + 'data.img 안의 `/data/f1.bin` 을 마운트 없이 꺼내 `/tmp/f1.bin` 에 원래 크기 그대로 저장하세요.',
     'bmap 이 startblock 12345 (2/1392) count 20 처럼 알려 줍니다. 괄호 안이 (AG 번호/AG 안 블록) 이고, 바이트 위치는 (AG×agblocks + AG 안 블록)×blocksize 입니다. agblocks·blocksize 는 sb 0 에서 읽고, dd 로 count 만큼 꺼낸 뒤 truncate 로 core.size 에 맞춥니다.',
     f"xfs_db -r -c 'path /data/f1.bin' -c 'bmap' -c 'p core.size' {X}/data.img\nxfs_db -r -c 'sb 0' -c 'p agblocks blocksize' {X}/data.img\n"
     f"# 예: startblock 67002 (2/1466) count 22, agblocks 20480, blocksize 4096 이면 skip=$((2 * 20480 + 1466)) count=22\n"
     f"set -- $(xfs_db -r -c 'path /data/f1.bin' -c bmap {X}/data.img | sed -n 's/.*(\\([0-9]*\\)\\/\\([0-9]*\\)) count \\([0-9]*\\).*/\\1 \\2 \\3/p')\n"
     f"ab=$(xfs_db -r -c 'sb 0' -c 'p agblocks' {X}/data.img | sed 's/.* = //')\n"
     f"size=$(xfs_db -r -c 'path /data/f1.bin' -c 'p core.size' {X}/data.img | sed 's/.* = //')\n"
     f"dd if={X}/data.img of=/tmp/f1.bin bs=4096 skip=$(($1 * ab + $2)) count=$3\ntruncate -s $size /tmp/f1.bin\n\n"
     "# startblock 67002 는 AG 번호를 위쪽 비트(agblklog 만큼 민 자리)에 붙인 값이라 그대로 곱하면 틀린 곳을 읽는다. convert fsblock N daddr 는 512 바이트 섹터 번호로 바꿔 준다. 조각(extent)이 여러 개면 줄마다 꺼내 offset 자리에 이어 붙인다",
     SETUP,
     [chk('원래 파일과 바이트까지 같다', f'cmp -s /tmp/f1.bin {SRC}/f1.bin')])

# 3
b.nt('지원 요청용 메타데이터 덤프 뜨기',
     INTRO + 'XFS 버그로 보여 업체에 이미지를 보내려 합니다. 파일 **내용은 빼고 메타데이터만** 담은 덤프를 `/tmp/support.md` 로 뜨세요. 분석에 필요하니 **파일 이름은 가리지 말고** 그대로 두세요.',
     'xfs_metadump 이미지 덤프파일 은 메타데이터만 담고, 기본으로 파일 이름을 뒤섞습니다(obfuscate). 이름을 그대로 두는 옵션을 man 에서 찾으세요. 확인은 xfs_mdrestore 로 이미지로 되돌려 봅니다.',
     f"xfs_metadump -o {X}/data.img /tmp/support.md\nls -l {X}/data.img /tmp/support.md\nxfs_mdrestore /tmp/support.md /tmp/restored.img\nxfs_db -r -c 'ls /data' /tmp/restored.img\n\n# 되돌린 이미지는 디렉터리 구조와 UUID 는 같지만 파일 내용 블록은 비어 있다. 이름에 고객 정보가 들어 있다면 -o 없이 떠서 이름을 가린다",
     SETUP,
     [chk('메타데이터 덤프다', 'rm -f /var/tmp/.lab_r.img; xfs_mdrestore /tmp/support.md /var/tmp/.lab_r.img 2>/dev/null && [ "$(xfs_admin -u /var/tmp/.lab_r.img 2>/dev/null | sed "s/^UUID = //")" = "$(cat /var/tmp/.lab_uuid)" ]'),
      chk('파일 이름이 그대로다', "rm -f /var/tmp/.lab_r2.img; xfs_mdrestore /tmp/support.md /var/tmp/.lab_r2.img 2>/dev/null && xfs_db -r -c 'ls /data' /var/tmp/.lab_r2.img 2>/dev/null | grep -q ' f1.bin '"),
      chk('파일 내용은 담지 않았다', """R=/var/tmp/.lab_r3.img; rm -f $R; xfs_mdrestore /tmp/support.md $R 2>/dev/null || exit 1; set -- $(xfs_db -r -c 'path /data/f1.bin' -c bmap $R 2>/dev/null | sed -n 's/.*(\\([0-9]*\\)\\/\\([0-9]*\\)) count.*/\\1 \\2/p'); ab=$(xfs_db -r -c 'sb 0' -c 'p agblocks' $R | sed 's/.* = //'); [ -n "$2" ] && [ -z "$(dd if=$R bs=4096 skip=$(($1 * ab + $2)) count=4 status=none | tr -d '\\000' | head -c 1)" ]""")])

# 4
b.nt('새 UUID 로 두 벌 복제하기',
     INTRO + f'data.img 를 두 서버에 붙일 디스크 `{X}/vm1.img`, `{X}/vm2.img` 로 복제하세요. 같은 UUID 의 XFS 두 개는 한 서버에 함께 마운트할 수 없으니 **세 디스크의 UUID 가 모두 달라야** 합니다. data.img 는 바꾸지 마세요.',
     'xfs_copy 원본 대상1 대상2 는 XFS 를 여러 대상에 한 번에 복사하며, 기본으로 대상마다 새 UUID 를 붙입니다(-d 를 주면 그대로 복제).',
     f"xfs_copy {X}/data.img {X}/vm1.img {X}/vm2.img\nfor f in data vm1 vm2; do xfs_admin -u {X}/$f.img; done\n\n# xfs_copy 는 쓰인 블록만 복사해 cp 보다 빠르다. cp 로 복제했다면 xfs_admin -U generate 로 UUID 를 하나씩 바꾼다",
     SETUP,
     [chk('세 디스크의 UUID 가 모두 다르다', f'u0=$(cat /var/tmp/.lab_uuid); u1={uuid(f"{X}/vm1.img")}; u2={uuid(f"{X}/vm2.img")}; [ -n "$u1" ] && [ -n "$u2" ] && [ "$u1" != "$u0" ] && [ "$u2" != "$u0" ] && [ "$u1" != "$u2" ]'),
      chk('복제본에 파일이 들어 있다', f'[ "$({dbp(f"{X}/vm1.img", "/data/f6.bin")})" = "$(stat -c %s {SRC}/f6.bin)" ] && [ "$({dbp(f"{X}/vm2.img", "/data/f6.bin")})" = "$(stat -c %s {SRC}/f6.bin)" ]'),
      chk('data.img 는 그대로다', f'[ {uuid(f"{X}/data.img")} = "$(cat /var/tmp/.lab_uuid)" ]')])

# 5
b.nt('오류 난 섹터는 어느 파일인가',
     INTRO + '`/var/log/kern.log` 에 이 디스크(vdb)의 읽기 오류가 찍혔습니다. 오류가 난 **섹터**가 어느 파일의 것인지 찾아 그 경로(예: `data/f9.bin`)를 `/tmp/damaged.txt` 에 쓰세요.',
     'sector 는 512 바이트 단위 번호로, xfs_db 의 daddr 와 같습니다. 블록이 어느 파일 것인지는 blockget -n 으로 전체를 훑은 뒤 daddr 번호 로 옮겨 blockuse -n 을 하면 나옵니다. -c 를 차례로 여러 개 줍니다.',
     f"grep 'I/O error' /var/log/kern.log\ns=$(sed -n 's/.*sector \\([0-9]*\\).*/\\1/p' /var/log/kern.log)\nxfs_db -r -c 'blockget -n' -c \"daddr $s\" -c 'blockuse -n' {X}/data.img\n"
     f"xfs_db -r -c 'blockget -n' -c \"daddr $s\" -c 'blockuse -n' {X}/data.img | sed -n 's/.*inode [0-9]* //p' > /tmp/damaged.txt\ncat /tmp/damaged.txt\n\n"
     "# 'logical block' 은 블록 장치의 블록(보통 4KiB) 단위라 섹터와 다르다. 파티션이 있는 디스크라면 섹터에서 파티션 시작 섹터를 빼야 파일시스템 안 위치가 된다",
     SETUP,
     [chk('오류 난 파일의 경로를 적었다', path_ok('/tmp/damaged.txt', '/var/tmp/.lab_sect'))])

# 6
b.nt('로그의 inode 번호로 파일 찾기',
     INTRO + '`/var/log/kern.log` 에 XFS 메타데이터 손상이 찍혔습니다. 로그에 나온 **inode** 가 어느 파일인지 찾아 그 경로(예: `data/f9.bin`)를 `/tmp/inode.txt` 에 쓰세요.',
     '로그의 inode 번호는 16진수(0x...)입니다. 셸에서 $((0x...)) 로 10진수로 바꾼 뒤 xfs_db 의 blockget -n 다음 ncheck -i 번호 로 경로를 찾습니다.',
     f"grep 'corruption' /var/log/kern.log\nh=$(sed -n 's/.*inode \\(0x[0-9a-f]*\\).*/\\1/p' /var/log/kern.log)\nxfs_db -r -c 'blockget -n' -c \"ncheck -i $((h))\" {X}/data.img\n"
     f"xfs_db -r -c 'blockget -n' -c \"ncheck -i $((h))\" {X}/data.img | awk '{{print $2}}' > /tmp/inode.txt\n\n"
     "# 실제로는 마운트를 풀고 xfs_repair -n 으로 먼저 점검한다. ext4 라면 debugfs 의 ncheck 가 같은 일을 한다",
     SETUP,
     [chk('손상된 inode 의 경로를 적었다', path_ok('/tmp/inode.txt', '/var/tmp/.lab_ino'))])

b.choice('startblock 을 바이트 위치로',
         'xfs_db 의 bmap 이 `startblock 67002 (2/1466)` 이라고 합니다. agblocks 는 20480, blocksize 는 4096 입니다. 이 블록의 이미지 안 바이트 위치는?',
         '괄호 안 두 숫자가 무엇인지 떠올려 보세요.',
         ['(2×20480 + 1466)×4096', '67002×4096', '1466×4096', '(67002 − 1466)×4096'], 0,
         'XFS 의 파일시스템 블록 번호는 AG 번호를 위쪽 비트에 붙인 값이라(2<<15 + 1466 = 67002) 그대로 곱하면 안 됩니다. AG 번호×AG 블록 수 + AG 안 블록 번호로 선형 번호를 구한 뒤 블록 크기를 곱합니다.')

b.fill('이름을 가리지 않는 덤프',
       '지원 요청용 메타데이터 덤프를 뜨되 파일 이름은 그대로 두려 합니다. 빈칸을 고르세요.',
       'xfs_metadump 는 기본으로 이름을 뒤섞습니다.',
       "xfs_metadump {0} data.img support.md",
       ['-o', '-a', '-g', '-w'], [0],
       '`-o` 는 이름 뒤섞기(obfuscation)를 끕니다. `-a` 는 메타데이터 블록을 통째로(블록 안의 쓰이지 않는 부분까지) 담고, `-g` 는 진행 상황을, `-w` 는 경고를 보여 줍니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''cd /root/xfs

# 놓인 블록, 파일 크기, AG 크기를 본다. startblock 66928 (2/1392) count 19 처럼 나온다
xfs_db -r -c 'path /data/f1.bin' -c 'bmap' -c 'p core.size' data.img
xfs_db -r -c 'sb 0' -c 'p agblocks blocksize' data.img

# 건너뛸 블록은 AG 번호 x agblocks + AG 안 블록이다. 꺼낸 뒤 core.size 에 맞춰 자른다
dd if=data.img of=/tmp/f1.bin bs=4096 skip=$((2 * 20480 + 1392)) count=19
truncate -s 75376 /tmp/f1.bin

# startblock 66928 은 AG 번호를 위쪽 비트에 붙인 값이라 그대로 곱하면 틀린 곳을 읽는다. 조각(extent)이 여러 개면 줄마다 꺼내 offset 자리에 이어 붙인다''',
    5: EX + '''# 오류가 난 섹터 번호를 본다
grep 'I/O error' /var/log/kern.log

# 블록의 주인을 모두 읽어 둔 뒤(blockget) 그 섹터로 가서(daddr) 어느 파일인지 묻는다(blockuse)
xfs_db -r -c 'blockget -n' -c 'daddr 339595' -c 'blockuse -n' /root/xfs/data.img

echo data/f6.bin > /tmp/damaged.txt

# 'logical block' 은 블록 장치의 블록(보통 4KiB) 단위라 섹터와 다르다. 파티션이 있는 디스크라면 섹터에서 파티션 시작 섹터를 빼야 파일시스템 안 위치가 된다''',
    6: EX + '''# 로그의 inode 번호는 16진수다
grep corruption /var/log/kern.log

# $((0x...)) 가 10진수로 바꿔 준다
xfs_db -r -c 'blockget -n' -c "ncheck -i $((0x82b41))" /root/xfs/data.img

echo data/f6.bin > /tmp/inode.txt

# 실제로는 마운트를 풀고 xfs_repair -n 으로 먼저 점검한다. ext4 라면 debugfs 의 ncheck 가 같은 일을 한다''',
})

if __name__ == '__main__':
    preview(b)
