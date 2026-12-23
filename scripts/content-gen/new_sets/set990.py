import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 990: 장치 파일과 sysfs 실습. 리눅스 단원 59(권한·진단·커널 설정 읽기) 끝 (2026-12-03, 책 보강 후보 9,
#   docs/research/linux_net_books_2026-12-03.md. 참고: How Linux Works 3장 장치 — 내용은 새로 씀).
# 샌드박스 linux(학습자 root, CAP_MKNOD 있음. 장치 cgroup 이 null·zero·full·random·urandom·tty 정도만 열어 준다).
# 비교한 세트: 796(chroot 에 null·urandom 장치 파일 만들기), 587(/sys/class/net/lo/mtu 읽기), 613(sriov_numvfs 명령 적기), 556(host 네트워크의 /sys/class/net),
#   579·700·768(dd seek·notrunc). 장치 번호로 같은 장치 알아보기, /sys 만으로 인터페이스 보고, /dev/full 로 쓰기 실패 시험, udev 규칙 읽기는 없었다.
# udev 는 컨테이너에 없어 규칙 파일과 장치 정보 표본을 읽는다(표본은 새로 씀).

CLEAN = "rm -rf /srv/lab; mkdir -p /srv/lab; rm -f /tmp/*.txt; true"

# 1: 이름이 엉뚱한 장치 파일 다섯 개. 하나만 묻는 장치와 같다
DEVS = (CLEAN + "; mkdir -p /srv/lab/devs; set -- $(printf 'noise\\nsink\\nfiller\\nblank\\nseed\\n' | shuf); "
        "mknod /srv/lab/devs/$1 c 1 9; mknod /srv/lab/devs/$2 c 1 3; mknod /srv/lab/devs/$3 c 1 7; mknod /srv/lab/devs/$4 c 1 5; mknod /srv/lab/devs/$5 c 1 8; "
        "touch /srv/lab/devs/null; chmod 666 /srv/lab/devs/*; "
        "echo $(printf 'zero\\nfull\\nurandom\\nnull\\n' | shuf -n1) > /srv/lab/want.txt")
SAME = "w=$(cat /srv/lab/want.txt); for f in /srv/lab/devs/*; do [ -c \"$f\" ] && [ \"$(stat -c '%t:%T' \"$f\")\" = \"$(stat -c '%t:%T' /dev/$w)\" ] && echo ${f##*/}; done"
b = SetBuilder(990, '장치 파일과 sysfs: 이름이 달라도 같은 장치, /sys 만으로 인터페이스 보고, /dev/full 로 쓰기 실패 시험, udev 규칙 읽기',
               '리눅스는 장치를 파일로 보여 줍니다. 장치 파일의 정체는 이름이 아니라 종류와 장치 번호(major·minor)라는 것을 확인하고, ip 명령이 없는 최소 환경에서 /sys 만 읽어 인터페이스를 보고하고, 늘 가득 찬 장치(/dev/full)로 스크립트가 쓰기 실패를 알아채는지 시험하고, udev 규칙이 어떤 장치 이름을 만드는지 읽습니다.',
               'linux', '리눅스', 59, 0, '🔌',
               [{"title": "mknod(1)", "url": "https://man7.org/linux/man-pages/man1/mknod.1.html"}, {"title": "sysfs(5)", "url": "https://man7.org/linux/man-pages/man5/sysfs.5.html"}, {"title": "udev(7)", "url": "https://man7.org/linux/man-pages/man7/udev.7.html"}], 990)
b.use_case = '도구가 거의 없는 컨테이너·복구 환경에서 장치와 링크 상태를 확인하고, 디스크가 찼을 때 스크립트가 조용히 성공한 척하지 않는지 미리 시험하고, 꽂을 때마다 이름이 바뀌는 디스크에 고정 이름을 주는 udev 규칙을 읽는 데 써요.'

b.nt('이름이 달라도 같은 장치',
     '`/srv/lab/devs/` 에 이름이 엉뚱한 파일 여섯 개가 있습니다. 이 중 **`/srv/lab/want.txt` 에 적힌 `/dev/` 아래 장치와 같은 장치**인 파일 이름을 `/tmp/same.txt` 에 적으세요. 이름은 믿지 마세요.',
     '`ls -l` 에서 장치 파일은 맨 앞 글자가 `c`(문자) 또는 `b`(블록)이고, 크기 자리에 `major, minor` 두 숫자가 나옵니다. 종류와 두 숫자가 같으면 같은 장치입니다.',
     "cat /srv/lab/want.txt\nls -l /dev/$(cat /srv/lab/want.txt)\nls -l /srv/lab/devs/\n"
     "w=$(cat /srv/lab/want.txt); for f in /srv/lab/devs/*; do [ -c \"$f\" ] && [ \"$(stat -c '%t:%T' \"$f\")\" = \"$(stat -c '%t:%T' /dev/$w)\" ] && echo ${f##*/}; done > /tmp/same.txt\n\n"
     "# 커널은 장치 파일을 이름이 아니라 종류와 major(드라이버)·minor(그 드라이버 안의 번호)로 찾는다. major 1 은 메모리 장치 드라이버(/proc/devices 의 mem)라 null·zero·full·random·urandom 이 모두 1 번이다. 이름이 null 인 일반 파일은 장치가 아니다",
     DEVS,
     [chk('이름을 저장했다', '[ -s /tmp/same.txt ]'),
      chk('같은 장치가 맞다', 'e=$(' + SAME + '); [ -n "$e" ] && [ "$(tr -d "[:space:]" < /tmp/same.txt)" = "$e" ]')])

# 2: ip 없이 /sys 만으로
EXPECT = "for d in /sys/class/net/*; do n=${d##*/}; echo \"$n $(cat $d/operstate) $(cat $d/mtu) $(cat $d/address)\"; done | sort"
b.nt('/sys 만으로 인터페이스 보고',
     '`ip`·`ifconfig` 가 없는 최소 이미지에서도 쓸 수 있게, 인터페이스마다 한 줄씩 `이름 상태 MTU MAC주소` 를 출력하는 스크립트 `/srv/lab/ifreport.sh` 를 만드세요. 예: `eth0 up 1500 02:42:ac:11:00:02`. 값은 **`/sys` 에서만** 읽어야 합니다(`ip`·`ifconfig`·`/proc/net` 금지). `sh /srv/lab/ifreport.sh` 로 실행합니다.',
     '인터페이스 목록은 `/sys/class/net/` 의 항목입니다. 각 폴더 안의 작은 파일들(`operstate`, `mtu`, `address` 등)이 값 하나씩을 담고 있습니다.',
     "ls /sys/class/net/\nls /sys/class/net/lo/\ncat > /srv/lab/ifreport.sh <<'EOF'\nfor d in /sys/class/net/*; do\n  n=${d##*/}\n  echo \"$n $(cat $d/operstate) $(cat $d/mtu) $(cat $d/address)\"\ndone\nEOF\nsh /srv/lab/ifreport.sh\n\n"
     "# /sys 는 디스크의 파일이 아니라 커널이 지금 상태를 파일 모양으로 보여 주는 창이다. lo 의 operstate 는 unknown 으로 나온다. statistics/ 폴더에는 rx_bytes·tx_errors 같은 카운터가 있다",
     CLEAN,
     [chk('스크립트가 있고 금지한 도구를 쓰지 않는다', '[ -s /srv/lab/ifreport.sh ] && ! grep -v "^[[:space:]]*#" /srv/lab/ifreport.sh | grep -Eq "(^|[^a-zA-Z_./-])(ip|ifconfig|nmcli)([[:space:]]|$)|/proc/net"'),
      chk('모든 인터페이스의 값이 맞다', 'o=$(sh /srv/lab/ifreport.sh 2>/dev/null | sort); e=$(' + EXPECT + '); [ -n "$o" ] && [ "$o" = "$e" ]')])

# 3: 쓰기 실패를 모르는 스크립트
REP = (CLEAN + "; cat > /srv/lab/report.sh <<'EOF'\n#!/bin/sh\n# 보고서를 OUT(기본 /var/tmp/report.txt)에 쓴다\nOUT=${OUT:-/var/tmp/report.txt}\n"
       "{ echo \"report $(date +%F)\"; seq 1 200; } > \"$OUT\"\necho \"saved to $OUT\"\nEOF\nchmod +x /srv/lab/report.sh; rm -f /var/tmp/report.txt")
b.nt('/dev/full 로 쓰기 실패 시험하고 고치기',
     '`/srv/lab/report.sh` 는 보고서를 `$OUT` 파일에 씁니다. 디스크가 가득 차도 이 스크립트가 알아채는지, 늘 "공간 없음" 으로 실패하는 장치 `/dev/full` 을 `OUT` 으로 주고 시험해 보세요. 그다음 스크립트를 고쳐서 **쓰기에 실패하면 `saved` 를 출력하지 않고 0 이 아닌 코드로 끝나게** 하세요. 정상 경로로는 지금처럼 동작해야 합니다.',
     '`OUT=/dev/full sh /srv/lab/report.sh; echo $?` 로 시험합니다. 묶음(`{ ...; } > 파일`)의 종료 코드를 확인하고, 실패하면 오류를 알리고 빠져나가게 하세요.',
     "OUT=/dev/full sh /srv/lab/report.sh; echo \"exit=$?\"\n"
     "sed -i 's|^{ echo \"report $(date +%F)\"; seq 1 200; } > \"$OUT\"$|{ echo \"report $(date +%F)\"; seq 1 200; } > \"$OUT\" \\|\\| { echo \"write failed: $OUT\" >\\&2; exit 1; }|' /srv/lab/report.sh\n"
     "cat /srv/lab/report.sh\nOUT=/dev/full sh /srv/lab/report.sh; echo \"exit=$?\"\nsh /srv/lab/report.sh; echo \"exit=$?\"\n\n"
     "# /dev/full 은 읽으면 0 바이트를 주고, 쓰면 늘 ENOSPC(No space left on device)로 실패한다. 디스크를 실제로 채우지 않고도 \"꽉 찼을 때\" 를 시험할 수 있다. /dev/null 은 반대로 쓰기를 늘 성공시킨다",
     REP,
     [chk('가득 찬 곳에 쓰면 실패로 끝난다', 'o=$(OUT=/dev/full sh /srv/lab/report.sh 2>/dev/null); rc=$?; [ $rc -ne 0 ] && ! echo "$o" | grep -q saved'),
      chk('정상 경로로는 그대로 동작한다', 'rm -f /var/tmp/r990.txt; o=$(OUT=/var/tmp/r990.txt sh /srv/lab/report.sh) && echo "$o" | grep -q "saved to /var/tmp/r990.txt" && [ "$(wc -l < /var/tmp/r990.txt)" = 201 ] && rm -f /var/tmp/report.txt && sh /srv/lab/report.sh >/dev/null && [ -s /var/tmp/report.txt ]')])

# 4: udev 규칙 표본
UDEV = (CLEAN + "; mkdir -p /srv/lab/udev/rules.d; "
        "cat > /srv/lab/udev/rules.d/10-usb.rules <<'EOF'\n# 이 회사 USB 디스크(벤더 0781)는 어디에 꽂아도 같은 이름을 하나 더 준다\nSUBSYSTEM==\"block\", ATTRS{idVendor}==\"0781\", SYMLINK+=\"usb_vendor\"\nEOF\n"
        "cat > /srv/lab/udev/rules.d/60-backup.rules <<'EOF'\n# 백업용 디스크(일련번호로 고정). 디스크 전체와 파티션에 각각 이름을 준다\n"
        "SUBSYSTEM==\"block\", ATTRS{serial}==\"BK2024A0017\", ENV{DEVTYPE}==\"disk\", SYMLINK+=\"backup_disk\"\n"
        "SUBSYSTEM==\"block\", ATTRS{serial}==\"BK2024A0017\", ENV{DEVTYPE}==\"partition\", SYMLINK+=\"backup_part%n\"\n"
        "SUBSYSTEM==\"block\", ATTRS{serial}==\"BK2024A0099\", SYMLINK+=\"archive_disk\"\nEOF\n"
        "cat > /srv/lab/udev/rules.d/90-net.rules <<'EOF'\nSUBSYSTEM==\"net\", ATTR{address}==\"52:54:00:12:34:56\", NAME=\"lan0\"\nEOF\n"
        "cat > /srv/lab/udev/device.txt <<'EOF'\n# 방금 꽂은 장치의 정보(udevadm info 를 정리한 표본)\n[속성]\nDEVNAME=/dev/sdc2\nSUBSYSTEM=block\nDEVTYPE=partition\n\n"
        "[자기 자신과 부모 장치의 sysfs 값, 아래로 갈수록 부모]\nsdc2   : ATTR{partition}==\"2\"\nsdc    : ATTRS{size}==\"62521344\"\n"
        "usb 장치: ATTRS{idVendor}==\"0781\"  ATTRS{idProduct}==\"5583\"  ATTRS{serial}==\"BK2024A0017\"\nEOF\n")
b.nt('udev 규칙이 만드는 이름 읽기',
     '`/srv/lab/udev/device.txt` 는 방금 꽂은 장치의 정보이고, `/srv/lab/udev/rules.d/` 에 규칙 파일이 있습니다. 이 장치에 udev 가 만들어 줄 **심볼릭 링크 이름**(`/dev/` 뒤의 이름)을 모두 찾아 **한 줄에 하나씩, 이름 순으로** `/tmp/links.txt` 에 적으세요.',
     '규칙 한 줄은 `==` 조건이 **모두** 맞아야 적용됩니다. `ATTR{}` 는 장치 자신만, `ATTRS{}` 는 부모 장치까지 거슬러 올라가며 찾습니다. `ENV{DEVTYPE}` 는 [속성] 의 값과 비교하고, `%n` 은 커널이 붙인 장치 번호(sdc2 면 2)로 바뀝니다.',
     "cat /srv/lab/udev/device.txt\ncat /srv/lab/udev/rules.d/*.rules\nprintf 'backup_part2\\nusb_vendor\\n' > /tmp/links.txt\ncat /tmp/links.txt\n\n"
     "# 10-usb: 부모의 idVendor 가 0781 이라 맞음 → usb_vendor. 60-backup 첫 줄은 DEVTYPE 이 disk 라 아니고, 둘째 줄이 partition 이라 맞음 → backup_part2. 셋째 줄은 serial 이 달라 아님. 90-net 은 net 장치용. SYMLINK+= 는 쌓이고 NAME= 은 덮어쓴다(블록 장치는 NAME 을 바꿀 수 없다)",
     UDEV,
     [chk('이름을 저장했다', '[ -s /tmp/links.txt ]'),
      chk('만들어질 링크 이름이 모두 맞다', '[ "$(grep -v "^[[:space:]]*$" /tmp/links.txt | sed "s|^/dev/||; s/[[:space:]]*$//")" = "$(printf "backup_part2\\nusb_vendor")" ]')])

b.choice('문자 장치와 블록 장치',
         '`ls -l /dev` 에서 첫 글자가 `c` 인 것과 `b` 인 것이 있습니다. 둘의 차이로 알맞은 것은?',
         '디스크처럼 원하는 위치로 바로 가서 정해진 크기 단위로 읽고 쓰는 장치와, 들어오는 대로 흘려보내는 장치를 떠올려 보세요.',
         ['b 는 블록 단위로 아무 위치나 읽고 c 는 흐름으로 다룬다', 'b 는 커널 밖 장치이고 c 는 커널 안 장치다', 'c 는 root 만 쓸 수 있고 b 는 누구나 쓸 수 있다', 'c 는 가상 장치이고 b 는 실제 하드웨어뿐이다'], 0,
         '블록 장치(디스크·파티션·loop)는 정해진 크기의 블록으로 아무 위치나 읽고 쓰며, 커널의 페이지 캐시를 거칩니다. 문자 장치(터미널·null·urandom·직렬 포트)는 바이트 흐름으로 다룹니다. 접근 권한은 일반 파일처럼 소유자·권한 비트가 정하고, 둘 다 가상 장치일 수 있습니다(loop 는 가상 블록 장치).')

b.choice('/sys 에 값을 쓰면',
         '`/sys/block/sda/queue/scheduler` 에 `mq-deadline` 을 echo 로 써 넣었습니다. 무슨 일이 일어날까요?',
         '/sys 의 파일이 디스크에 저장된 파일인지, 커널을 들여다보는 창인지 생각해 보세요.',
         ['커널 설정이 바로 바뀌고, 재부팅하면 돌아간다', '파일에 저장되어 다음 부팅부터 적용된다', '설정 파일이 바뀌었을 뿐 udev 를 재시작해야 적용된다', '/sys 는 읽기 전용이라 언제나 거부된다'], 0,
         '/sys(sysfs)는 커널 객체를 파일 모양으로 보여 주는 가상 파일 시스템이라, 쓸 수 있는 항목에 쓰면 그 즉시 커널 설정이 바뀝니다. 디스크에 남지 않으므로 재부팅하면 기본값으로 돌아가고, 영구로 하려면 udev 규칙이나 tuned·systemd 설정으로 부팅 때 다시 써 줘야 합니다. 컨테이너 안에서는 보통 읽기 전용으로 마운트됩니다.')

b.fill('링크 상태를 /sys 에서',
       '`eth0` 의 링크 상태(up·down 등)를 /sys 에서 바로 읽는 명령입니다. 빈칸을 채우세요.',
       '2번 실습에서 상태 칸을 채울 때 읽은 파일입니다.',
       'cat /sys/class/net/eth0/{0}', ['operstate', 'linkstate', 'link_status', 'ifstate'], [0],
       '`operstate` 는 up·down·unknown 같은 동작 상태입니다. 나머지 보기는 없는 파일입니다. 같은 폴더의 `carrier` 는 케이블 연결(1·0), `flags` 는 IFF 플래그를 16진수 숫자로 담고, `mtu`·`address`·`speed` 도 같은 폴더에 있습니다. `statistics/` 아래에는 바이트·오류·버림 카운터가 있습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''# 꽉 찬 디스크처럼 행동하는 /dev/full 에 쓰게 해 본다. 실패했는데도 saved 라고 하고 0 으로 끝난다
OUT=/dev/full sh /srv/lab/report.sh; echo "exit=$?"

# 쓰기가 실패하면(||) 이유를 표준 오류로 알리고 1 로 끝낸다
```edit /srv/lab/report.sh
-{ echo "report $(date +%F)"; seq 1 200; } > "$OUT"
+{ echo "report $(date +%F)"; seq 1 200; } > "$OUT" || { echo "write failed: $OUT" >&2; exit 1; }
 echo "saved to $OUT"
```

OUT=/dev/full sh /srv/lab/report.sh; echo "exit=$?"
sh /srv/lab/report.sh; echo "exit=$?"

# /dev/full 에 쓰면 늘 No space left on device 로 실패한다. 디스크를 실제로 채우지 않고 꽉 찼을 때를 시험할 수 있다''',
})

if __name__ == '__main__':
    preview(b)
