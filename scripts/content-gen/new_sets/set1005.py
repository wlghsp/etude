import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1005: 스토리지 단원 70(파일시스템과 마운트 도구) 쉬운 실습 — 퀴즈 444(fsck)·445(tune2fs) 뒤, 449(umount) 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 스토리지 분야는 실습 비율 15%로 가장 낮고, 단원 70 은 578 뒤로 퀴즈 447·448·444·445·449 가 이어진다.
#   번호 1000~1019 는 실습 비중 보강 세트용.
# 샌드박스 linux: 마운트는 못 하지만 이미지 파일에 mke2fs·tune2fs·dumpe2fs·e2fsck·blkid·debugfs 를 쓸 수 있다(fdisk·xfs 도구는 없다).
# 비교한 세트: 534·535(이미지 만들기·ext4·레이블·UUID·dumpe2fs·e2fsck), 578(UUID·레이블·블록 크기·확장·축소),
#   577(inode·예약 블록), 579(백업 슈퍼블록 복구·손상 inode).
# 새 각도(퀴즈 443·444·445·447 의 옵션): 작은 파일이 많을 캐시에 inode 수를 정해 만들기(-N), 오류 때 동작(-e remount-ro),
#   점검 주기(-c·-i), e2fsck -n 은 깨끗 표시만 보고 넘어가니 -f 로 강제해 종료 코드로 손상 이미지 찾기, UUID 로 fstab 줄 쓰기(nofail·passno).

D = "/srv/disk"
def img(name, extra=""):
    return f"truncate -s 32M {D}/{name}.img && mke2fs -q -t ext4 {extra} {D}/{name}.img"
def prep():
    return f"rm -rf {D} /tmp/broken.txt /tmp/fstab.add /var/tmp/.disk_uuid; mkdir -p {D}"
def field(name, key):
    return f"dumpe2fs -h {D}/{name}.img 2>/dev/null | sed -n 's/^{key}:[[:space:]]*//p'"
def uuid(name):
    return f"blkid -s UUID -o value {D}/{name}.img"
SAVE_UUID = lambda name: f"{uuid(name)} > /var/tmp/.disk_uuid"
SAME_UUID = lambda name: f'[ -s /var/tmp/.disk_uuid ] && [ "$({uuid(name)})" = "$(cat /var/tmp/.disk_uuid)" ]'

# 1: 64M 캐시 디스크. 기본값으로 만들면 inode 가 16384 개뿐이다
S1 = prep() + f"; truncate -s 64M {D}/cache.img && mke2fs -q -t ext4 {D}/cache.img"
# 2·3: 이미 쓰고 있는 앱 디스크 (다시 만들면 안 된다)
S2 = prep() + "; " + img('app') + "; " + SAVE_UUID('app')
# 4: 셋 중 무작위 하나의 lost+found inode 를 지워 손상시킨다. 깨끗 표시는 그대로라 e2fsck -n 만으로는 지나친다
S4 = (prep() + "; " + img('disk1') + " && " + img('disk2') + " && " + img('disk3')
      + f"; i=$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 3 + 1 )); debugfs -w -R 'clri <11>' {D}/disk$i.img >/dev/null 2>&1; echo disk$i > /var/tmp/.disk_uuid")
# 5: 로그 디스크
S5 = prep() + "; " + img('logs', '-L logs')

b = SetBuilder(1005, 'ext 파일시스템 만들고 조정하기: inode 수 정하기, 오류 때 읽기 전용, 점검 주기, 강제 점검으로 손상 찾기, UUID 로 fstab 줄 쓰기',
               '앞 퀴즈에서 본 mke2fs·tune2fs·e2fsck·fstab 옵션을 디스크 이미지 파일에 직접 써 봅니다. 쓰임에 맞게 inode 수를 정해 만들고, 이미 쓰는 디스크는 다시 만들지 않고 설정만 바꾸고, 손상된 이미지를 찾고, UUID 로 fstab 줄을 씁니다.',
               'linux', '스토리지', 70, 0, '💽',
               [{"title": "mke2fs(8)", "url": "https://man7.org/linux/man-pages/man8/mke2fs.8.html"}, {"title": "tune2fs(8)", "url": "https://man7.org/linux/man-pages/man8/tune2fs.8.html"}, {"title": "e2fsck(8)", "url": "https://man7.org/linux/man-pages/man8/e2fsck.8.html"}, {"title": "fstab(5)", "url": "https://man7.org/linux/man-pages/man5/fstab.5.html"}], 1005)
b.use_case = '새 디스크를 쓰임에 맞게 포맷하거나, 운영 중인 디스크의 오류 동작·점검 주기를 바꾸거나, 부팅 때 붙일 디스크를 fstab 에 넣을 때 써요.'

# 1
b.nt('작은 파일이 많을 캐시 디스크 만들기',
     f'`{D}/cache.img`(64M)에 작은 캐시 파일을 수만 개 담으려는데, 기본값으로 만든 지금 파일시스템은 inode 가 모자랍니다. 이 이미지를 ext4 로 다시 만들되 inode 를 40000 개 이상 두고, 레이블을 `cache` 로 붙이세요. 지금 inode 수는 `dumpe2fs -h` 로 볼 수 있습니다.',
     'inode 수는 만들 때 정하고, 같은 크기에서는 나중에 늘릴 수 없습니다. mke2fs 에는 inode 개수를 직접 주는 옵션과, 몇 바이트마다 inode 하나를 둘지 주는 옵션이 있습니다.',
     f"dumpe2fs -h {D}/cache.img 2>/dev/null | grep -i 'inode count'\nmke2fs -F -t ext4 -N 40000 -L cache {D}/cache.img\ndumpe2fs -h {D}/cache.img 2>/dev/null | grep -iE 'inode count|volume name'\n\n# -N 은 개수를 직접, -i 는 '바이트 수당 inode 하나'(작을수록 많아진다)로 정한다. inode 가 바닥나면 공간이 남아도 'No space left on device' 가 난다",
     S1,
     [chk('ext4 파일시스템이다', f'[ "$(blkid -s TYPE -o value {D}/cache.img)" = ext4 ]'),
      chk('inode 가 40000 개 이상이다', f'n=$({field("cache", "Inode count")}); [ -n "$n" ] && [ "$n" -ge 40000 ]'),
      chk('레이블이 cache 다', f'[ "$(blkid -s LABEL -o value {D}/cache.img)" = cache ]')])

# 2
b.nt('오류가 나면 읽기 전용으로',
     f'`{D}/app.img` 는 이미 데이터가 든 앱 디스크입니다. 파일시스템 오류를 만나도 지금은 그냥 계속 쓰게(Continue) 되어 있어 손상이 커질 수 있습니다. 다시 만들지 말고, 오류를 만나면 읽기 전용으로 다시 붙도록(remount-ro) 설정만 바꾸세요.',
     '이미 만든 ext 파일시스템의 설정은 tune2fs 로 바꿉니다. 오류 때 동작(errors behavior)을 정하는 옵션을 찾으세요. mke2fs 로 다시 만들면 데이터가 사라집니다.',
     f"dumpe2fs -h {D}/app.img 2>/dev/null | grep -i 'errors behavior'\ntune2fs -e remount-ro {D}/app.img\ndumpe2fs -h {D}/app.img 2>/dev/null | grep -i 'errors behavior'\n\n# continue 는 계속 쓰고, remount-ro 는 읽기 전용으로 바꾸고, panic 은 시스템을 멈춘다. 마운트 옵션 errors= 가 있으면 그것이 먼저다",
     S2,
     [chk('다시 만들지 않았다(UUID 그대로)', SAME_UUID('app')),
      chk('오류 때 읽기 전용으로 다시 붙는다', f'[ "$({field("app", "Errors behavior")})" = "Remount read-only" ]')])

# 3
b.nt('정기 점검 주기 정하기',
     f'`{D}/app.img` 가 정기 점검을 전혀 하지 않게 되어 있습니다. 30번 붙일(mount) 때마다, 또는 마지막 점검 뒤 2주가 지나면 부팅 때 점검하도록 설정을 바꾸세요. 다시 만들면 안 됩니다.',
     'tune2fs 에는 붙인 횟수로 정하는 옵션과 기간으로 정하는 옵션이 따로 있습니다. 기간은 d·w·m 단위를 붙일 수 있습니다.',
     f"dumpe2fs -h {D}/app.img 2>/dev/null | grep -iE 'maximum mount count|check interval'\ntune2fs -c 30 -i 2w {D}/app.img\ndumpe2fs -h {D}/app.img 2>/dev/null | grep -iE 'maximum mount count|check interval'\n\n# -1 이나 0 은 점검하지 않음이다. 큰 디스크는 부팅 때 점검이 오래 걸리니, 끄고 정기 점검을 따로 잡는 곳도 많다",
     S2,
     [chk('다시 만들지 않았다(UUID 그대로)', SAME_UUID('app')),
      chk('30번 붙일 때마다 점검한다', f'[ "$({field("app", "Maximum mount count")})" = 30 ]'),
      chk('2주마다 점검한다', f'{field("app", "Check interval")} | grep -q "^1209600 "')])

# 4
b.nt('손상된 디스크 이미지 찾기',
     f'`{D}` 의 디스크 이미지 셋(`disk1.img`·`disk2.img`·`disk3.img`) 중 하나가 손상되었습니다. 이미지를 고치지 말고(읽기만 하는 점검) 손상된 이미지의 이름을 확장자 없이 `/tmp/broken.txt` 에 쓰세요(예: `disk2`). `e2fsck -n` 만 해 보면 셋 다 깨끗하다고 나옵니다.',
     'e2fsck 는 파일시스템에 깨끗(clean) 표시가 있으면 검사를 건너뜁니다. 표시와 상관없이 검사하게 하는 옵션이 있습니다. 종료 코드 0 은 오류 없음, 4 는 고치지 않은 오류가 남았다는 뜻입니다.',
     f"for n in 1 2 3; do e2fsck -n {D}/disk$n.img >/dev/null 2>&1; echo disk$n $?; done\nfor n in 1 2 3; do e2fsck -fn {D}/disk$n.img >/dev/null 2>&1; echo disk$n $?; done\nfor n in 1 2 3; do e2fsck -fn {D}/disk$n.img >/dev/null 2>&1 || echo disk$n; done > /tmp/broken.txt\ncat /tmp/broken.txt\n\n# -n 은 모든 질문에 no 로 답해 아무것도 고치지 않는다. 마운트된 디스크를 점검할 때도 -n 만 써야 한다",
     S4,
     [chk('이미지를 고치지 않았다', f'n=$(cat /var/tmp/.disk_uuid 2>/dev/null); [ -n "$n" ] && {{ e2fsck -fn {D}/$n.img >/dev/null 2>&1; [ $? = 4 ]; }}'),
      chk('손상된 이미지를 찾았다', '[ -s /var/tmp/.disk_uuid ] && [ "$(tr -d "[:space:]" < /tmp/broken.txt)" = "$(cat /var/tmp/.disk_uuid)" ]')])

# 5
b.nt('UUID 로 fstab 줄 쓰기',
     f'`{D}/logs.img` 를 부팅 때 `/var/log/app` 에 붙이려 합니다. 장치 이름(/dev/sdX)은 디스크를 꽂는 순서에 따라 바뀔 수 있으니 UUID 로 가리키는 fstab 한 줄을 `/tmp/fstab.add` 에 쓰세요. 형식은 ext4 이고, 기본 옵션에 더해 디스크가 없어도 부팅은 계속되게 하세요. dump 백업은 하지 않고, 부팅 때 점검은 루트 다음 순서로 합니다.',
     'fstab 의 여섯 칸은 장치·붙일 곳·형식·옵션·dump·passno 순입니다. 옵션과 마지막 두 칸의 값은 fstab(5) 를 보세요. UUID 값만 뽑으려면 blkid 의 출력 옵션을 쓰세요.',
     f"blkid {D}/logs.img\nu=$(blkid -s UUID -o value {D}/logs.img)\necho \"UUID=$u /var/log/app ext4 defaults,nofail 0 2\" > /tmp/fstab.add\ncat /tmp/fstab.add\n\n# 실제 서버라면 /etc/fstab 에 넣은 뒤 mount -a 나 findmnt --verify 로 재부팅 전에 확인한다. 루트는 passno 1, 나머지는 2, 점검 안 할 것은 0",
     S5,
     [chk('한 줄에 여섯 칸이다', '[ "$(grep -c . /tmp/fstab.add)" = 1 ] && [ "$(awk "{print NF}" /tmp/fstab.add)" = 6 ]'),
      chk('UUID 로 이 디스크를 가리킨다', f'[ "$(awk "{{print \\$1}}" /tmp/fstab.add)" = "UUID=$({uuid("logs")})" ]'),
      chk('붙일 곳·형식·점검 순서가 맞다', 'awk \'$2=="/var/log/app" && $3=="ext4" && $5=="0" && $6=="2" {ok=1} END {exit !ok}\' /tmp/fstab.add'),
      chk('디스크가 없어도 부팅이 계속된다', 'awk \'{print $4}\' /tmp/fstab.add | tr "," "\\n" | grep -qx nofail')])

b.choice('inode 가 바닥났을 때',
         '`df -h` 로는 공간이 40% 남았는데 새 파일을 만들면 `No space left on device` 가 납니다. 가장 먼저 볼 것은?',
         '파일 하나마다 쓰는 것이 공간만은 아닙니다.',
         ['df -i 로 inode 사용률', 'free -h 로 메모리', 'ulimit -n 으로 열 수 있는 파일 수', 'dmesg 로 디스크 고장'], 0,
         '작은 파일이 아주 많으면 공간보다 inode 가 먼저 바닥납니다. `df -i` 로 확인하고, ext4 는 inode 수를 만들 때 정하므로 쓰임에 맞게 `-N`·`-i` 로 다시 만들어야 합니다.')

b.fill('깨끗 표시와 상관없이 점검',
       '파일시스템에 깨끗 표시가 있어도 끝까지 검사하고, 아무것도 고치지 않으려 합니다. 빈칸을 고르세요.',
       '하나는 강제, 하나는 모든 질문에 no 입니다.',
       'e2fsck {0} /dev/sdb1',
       ['-fn', '-p', '-y', '-c'], [0],
       '`-f` 는 깨끗 표시를 무시하고 강제로 검사하고, `-n` 은 모든 질문에 no 로 답해 고치지 않습니다. `-p` 와 `-y` 는 고치는 쪽이고, `-c` 는 배드 블록 검사입니다.')

b.order('새 데이터 디스크를 부팅 때 붙이는 순서',
        '서버에 새 데이터 디스크를 달았습니다. 다음 부팅부터 자동으로 붙게 하려 합니다. 알맞은 순서로 카드를 놓으세요.',
        '재부팅 전에 확인해야 부팅이 멈추지 않습니다.',
        ['fstab 에 UUID 로 줄을 넣는다', 'mke2fs 로 파일시스템을 만든다', 'mount -a 와 findmnt --verify 로 확인한다', 'blkid 로 UUID 를 읽는다'], [1, 3, 0, 2],
        '파일시스템을 만들고, 생긴 UUID 를 읽어 fstab 에 넣고, 재부팅 전에 `mount -a` 와 `findmnt --verify` 로 틀린 줄이 없는지 봅니다. 틀린 줄이 있으면 부팅이 응급 모드에서 멈출 수 있습니다.')

if __name__ == '__main__':
    preview(b)
