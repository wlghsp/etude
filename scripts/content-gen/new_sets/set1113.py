import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1113: 스토리지 단원 71(스왑·XFS·파티션 도구) 실습 2 — 1107 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터, 분야별 35% 쪽으로). 단원 71 은 실습 16%(1006·1017·579·1107).
#   번호 1100~1149 (코디네이터 배정).
# 비교한 세트: 1006(스왑 UUID 로 다시 만들기·wipefs), 1017(fdisk·sfdisk·xfs_info 출력 읽기), 1107(xfs_admin -U·mkfs.xfs 옵션·sfdisk 표 만들기·늘리기·종류·백업),
#   536(스왑 파일 fallocate·600·mkswap·fstab), 1021(희소 파일), 1038(XFS 옵션·UUID 바꾸기·손상 XFS 고치기), 1044(파티션 종류·PARTUUID),
#   1048(프로토 파일·메타데이터 덤프·xfs_copy·xfs_db 로 inode 찾기), 455·454(퀴즈), 579(ext 슈퍼블록 복구).
#   겹치지 않게: 구멍 난 스왑 파일 고치기, 스왑 파일 키우기(헤더 쪽 수까지), 주 슈퍼블록이 깨진 XFS 를 사본 남기고 고치기(1038 은 루트 inode 손상),
#   복제된 스왑 UUID 를 swaplabel 로 바꾸기, 옛 63 섹터 파티션을 sfdisk --move-data 로 옮기기를 다룬다.
#   1049(MBR 을 GPT 로), 1037(정렬 안 된 파티션 찾기), 534·1026 도 비교했다. 2차 리뷰에서 MBR→GPT 문항이 1049 와 겹쳐 뺐다(5문항).
#   1차 리뷰(2026-12-07)에서 메타데이터 덤프·프로토 파일·xfs_db 찾기가 1048 과 겹친다는 지적을 받아 스왑·파티션 문항으로 바꿨다.
# 샌드박스 linux(root, 마운트·루프 장치·swapon 없음): 모두 이미지 파일에 한다. 정답 비교용 값은 /var/tmp/.lab_* 에 남긴다(위협 모델 안).
#   2026-12-07 확인: xfs_db -x 의 write 는 검증기에 막혀 주 슈퍼블록을 못 깨므로 setup 은 dd 로 첫 4바이트를 지운다.
#   XFS 이미지는 넉넉히 400MB sparse 파일로 만든다.

D = "/srv/disk"
PREP = f"rm -rf {D} /root/*.sfdisk /tmp/*.txt /var/tmp/.lab_*; mkdir -p {D}; cd {D}\n"

# 프로토 파일로 파일이 든 XFS 이미지를 만든다(마운트 없이 내용 채우기)
PROTO = r'''mkdir -p /var/tmp/.lab_src; printf 'db_pass=s3cr3t\n' > /var/tmp/.lab_src/secret.conf
head -c $(( 1000 + $(od -An -tu2 -N2 /dev/urandom) )) /dev/urandom > /var/tmp/.lab_src/app.yml
cat > /var/tmp/.lab_proto <<'EOF'
/dev/null
0 0
d--755 0 0
etc d--755 0 0
secret.conf ---600 0 0 /var/tmp/.lab_src/secret.conf
$
app d--755 0 0
conf d--750 0 0
app.yml ---644 0 0 /var/tmp/.lab_src/app.yml
$
$
$
EOF
truncate -s 400M data.img && mkfs.xfs -q -L data01 -p /var/tmp/.lab_proto data.img
'''

def blk(f, tag):
    return f'blkid -o value -s {tag} {f}'

b = SetBuilder(1113, '스왑 파일과 깨진 XFS 다루기: 구멍 없는 스왑 파일, 스왑 파일 키우기, 깨진 XFS 고치기, 복제된 스왑 UUID, 파티션 데이터째 옮기기',
               '이미지 파일에 진짜 도구를 씁니다. 구멍 없는 스왑 파일을 만들고, 스왑 파일을 키운 뒤 헤더까지 맞추고, 주 슈퍼블록이 깨진 XFS 를 사본을 남기고 고치고, '
               '복제로 UUID 가 같아진 스왑에 새 UUID 를 주고, 옛 63 섹터 파티션을 데이터째 1MiB 경계로 옮깁니다.',
               'linux', '스토리지', 71, 0, '💽',
               [{"title": "mkswap(8)", "url": "https://man7.org/linux/man-pages/man8/mkswap.8.html"},
                {"title": "swaplabel(8)", "url": "https://man7.org/linux/man-pages/man8/swaplabel.8.html"},
                {"title": "xfs_repair(8)", "url": "https://man7.org/linux/man-pages/man8/xfs_repair.8.html"},
                {"title": "sfdisk(8)", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"}], 1113)
b.use_case = '스왑 파일이 켜지지 않거나, XFS 가 마운트되지 않거나, 복제한 디스크의 UUID 가 겹치거나, 옛 디스크의 파티션을 정리해야 할 때 바로 손을 쓸 수 있어요.'

# 1 구멍 없는 스왑 파일
S1 = PREP + "truncate -s 64M swapfile && chmod 644 swapfile && mkswap -L swap0 swapfile >/dev/null\n"
F1 = f"{D}/swapfile"
b.nt('swapon 이 거부하는 스왑 파일 다시 만들기',
     f'동료가 `{F1}` 를 `truncate -s 64M` 으로 만들고 mkswap 했습니다. 그런데 서버에서 `swapon` 하면 구멍(holes)이 있다며 건너뛰고, 권한(0644)이 안전하지 않다는 경고도 냅니다. 점검 스크립트는 이름표 `swap0` 으로 이 영역을 확인합니다.\n\n'
     f'`{F1}` 를 다시 만드세요. 크기는 **정확히 64MiB**, **빈 구멍 없이 실제 블록이 모두 잡혀** 있고, 권한은 **600**, 이름표는 **swap0** 인 스왑 영역이어야 합니다.\n\n'
     f'확인: `ls -ls {F1}`(맨 앞 숫자가 실제로 잡힌 KiB), `blkid {F1}`',
     '`truncate` 는 크기만 정하고 블록을 잡지 않아 구멍투성이 파일(sparse)이 됩니다. 커널은 구멍 있는 파일을 스왑으로 쓰지 않습니다. '
     '`dd if=/dev/zero of=파일 bs=1M count=64` 로 0 을 실제로 써서 만들고, `chmod 600` 뒤 `mkswap -L swap0 파일` 을 합니다.',
     f"cd {D}\nrm -f swapfile\ndd if=/dev/zero of=swapfile bs=1M count=64 status=none\nchmod 600 swapfile\nmkswap -L swap0 swapfile\n"
     "ls -ls swapfile; blkid swapfile\n\n"
     "# 스왑 파일은 다른 사용자가 읽으면 메모리 내용이 새니 600 으로 둔다\n"
     "# ext4·XFS 에서는 fallocate 로 잡은 파일도 쓸 수 있지만, 구멍이 생기는 truncate·cp --sparse 는 안 된다\n# 실제 fstab 에는 스왑 파일을 경로로 적는다(/swapfile none swap sw 0 0). LABEL=·UUID= 는 블록 장치용이다",
     S1,
     [chk('크기가 정확히 64MiB 이고 구멍이 없다', f'[ "$(stat -c %s {F1})" = 67108864 ] && [ $(( $(stat -c %b {F1}) * $(stat -c %B {F1}) )) -ge 67108864 ]'),
      chk('권한이 600 이다', f'[ "$(stat -c %a {F1})" = 600 ]'),
      chk('이름표가 swap0 인 스왑 영역이다', f'[ "$({blk(F1, "TYPE")})" = swap ] && [ "$({blk(F1, "LABEL")})" = swap0 ]')])

# 2 스왑 파일 키우기
S2 = PREP + r'''dd if=/dev/zero of=swap2 bs=1M count=32 status=none && chmod 600 swap2
u=$(cat /proc/sys/kernel/random/uuid); mkswap -L swap2 -U "$u" swap2 >/dev/null
echo "$u" > /var/tmp/.lab_uuid
'''
F2 = f"{D}/swap2"
LASTPAGE = f'od -An -tu4 -j 1028 -N 4 {F2} | tr -d " "'
b.nt('스왑 파일을 128MiB 로 키우기',
     f'`{F2}` 는 32MiB 스왑 파일이고, 모니터링 스크립트가 이 스왑 영역을 **UUID** 와 이름표로 알아봅니다. 메모리가 모자라 스왑을 **128MiB** 로 키우려 합니다(지금은 swapoff 된 상태).\n\n'
     f'`{F2}` 를 128MiB(134217728바이트)로 키우고 커널이 **128MiB 전부를 스왑으로 쓰게** 하세요. 스크립트는 고치지 않으므로 **UUID 와 이름표(swap2)는 그대로**여야 하고, 구멍이 없어야 하며 권한은 600 입니다.',
     '파일 끝에 0 을 덧붙이려면 `dd if=/dev/zero bs=1M count=96 >> 파일` 처럼 씁니다. 파일만 키우면 스왑 헤더는 여전히 예전 크기(쪽 수)를 적고 있어 늘어난 부분을 쓰지 않습니다. '
     '헤더를 다시 쓰는 `mkswap` 에 `-U 지금UUID -L swap2` 를 주면 UUID·이름표를 지킨 채로 새 크기가 적힙니다. 지금 값은 `blkid 파일` 로 봅니다.',
     f"cd {D}\nu=$(blkid -o value -s UUID swap2); echo $u\ndd if=/dev/zero bs=1M count=96 status=none >> swap2\nmkswap -U $u -L swap2 swap2\n"
     "ls -ls swap2; blkid swap2\n"
     "od -An -tu4 -j 1028 -N 4 swap2    # 헤더의 마지막 쪽 번호(쪽 수 - 1). 4KiB 쪽이면 32767\n\n"
     "# 스왑 헤더(첫 4KiB)의 last_page 가 쓸 수 있는 크기를 정한다. 파일만 키우면 swapon 은 예전 크기만 쓴다\n"
     "# 켜져 있는 스왑은 먼저 swapoff 한다. 크기를 바꾸기 어렵다면 두 번째 스왑 파일을 더하고 pri 로 순서를 정해도 된다",
     S2,
     [chk('크기가 128MiB 이고 구멍이 없으며 권한이 600 이다', f'[ "$(stat -c %s {F2})" = 134217728 ] && [ $(( $(stat -c %b {F2}) * $(stat -c %B {F2}) )) -ge 134217728 ] && [ "$(stat -c %a {F2})" = 600 ]'),
      chk('스왑 헤더가 128MiB 전부를 쓴다', f'[ "$({blk(F2, "TYPE")})" = swap ] && [ "$({LASTPAGE})" = $(( 134217728 / $(getconf PAGESIZE) - 1 )) ]'),
      chk('UUID 와 이름표(swap2)가 그대로다', f'[ "$({blk(F2, "UUID")})" = "$(cat /var/tmp/.lab_uuid)" ] && [ "$({blk(F2, "LABEL")})" = swap2 ]')])

# 3 주 슈퍼블록이 깨진 XFS 고치기
S3 = PREP + PROTO + r'''printf '\0\0\0\0' | dd of=data.img conv=notrunc status=none
cp --sparse=always data.img /var/tmp/.lab_broken
'''
F3 = f"{D}/data.img"
b.nt('주 슈퍼블록이 깨진 XFS 를 사본 남기고 고치기',
     f'`{F3}` 는 XFS 디스크 이미지인데 마운트가 "bad superblock" 으로 실패합니다. 주 슈퍼블록(맨 앞)이 망가졌습니다.\n\n'
     f'1. 고치기 전에 지금 상태 그대로의 사본을 **`{F3}.bak`** 으로 남기세요(고치다 일이 커질 때 되돌릴 곳).\n'
     f'2. `{F3}` 를 고쳐 `xfs_repair -n` 이 아무 문제도 찾지 않게 하세요. 안의 파일 `/etc/secret.conf` 는 그대로 남아 있어야 합니다.',
     '`xfs_repair -n 이미지` 는 고치지 않고 무엇이 문제인지만 봅니다(문제가 있으면 끝 상태 1). `-n` 없이 돌리면 보조 슈퍼블록(각 할당 그룹 맨 앞)을 찾아 주 슈퍼블록을 다시 씁니다. '
     '사본은 `cp --sparse=always 원본 사본` 이면 빈 영역을 디스크에 잡지 않습니다. 안의 파일은 `xfs_db -r -c "ls /etc" 이미지` 로 봅니다.',
     f"cd {D}\ncp --sparse=always data.img data.img.bak\nxfs_repair -n data.img; echo \"rc=$?\"\nxfs_repair data.img\nxfs_repair -n data.img && echo clean\n"
     "xfs_db -r -c 'sb 0' -c 'p magicnum' -c 'ls /etc' data.img\n\n"
     "# XFS 는 할당 그룹마다 슈퍼블록 사본이 있어 주 슈퍼블록이 깨져도 되살린다\n"
     "# 로그가 더러워 거부되면(-L) 로그의 최근 변경을 버리게 되니, 먼저 마운트로 로그를 재생해 보고 사본을 떠 둔 뒤에 쓴다",
     S3,
     [chk('고치기 전 상태의 사본(.bak)이 있다', f'cmp -s {F3}.bak /var/tmp/.lab_broken'),
      chk('xfs_repair -n 이 문제를 찾지 않는다', f'xfs_repair -n {F3} >/dev/null 2>&1'),
      chk('안의 /etc/secret.conf 가 남아 있다', f'xfs_db -r -c "ls /etc" {F3} 2>/dev/null | grep -q " secret.conf "')])

# 4 복제된 스왑 파일의 UUID 충돌
S4 = PREP + r'''dd if=/dev/zero of=swap-a bs=1M count=16 status=none && chmod 600 swap-a && mkswap -L swap-a swap-a >/dev/null
cp -p swap-a swap-b; blkid -o value -s UUID swap-a > /var/tmp/.lab_uuid_a; od -An -tu4 -j 1028 -N 4 swap-a | tr -d ' ' > /var/tmp/.lab_last
'''
A, B = f"{D}/swap-a", f"{D}/swap-b"
def last(f):
    return f'od -An -tu4 -j 1028 -N 4 {f} | tr -d " "'
b.nt('복제해 UUID 가 같아진 스왑 파일 고치기',
     f'VM 디스크를 복제하면서 스왑 파일 `{B}` 가 `{A}` 를 그대로 베낀 것이 되었습니다. 둘의 UUID 와 이름표가 같아서, UUID 로 스왑을 찾는 점검 스크립트가 엉뚱한 파일을 고릅니다.\n\n'
     f'`{B}` 에 **새 UUID**(swap-a 와 다른 값)와 이름표 **swap-b** 를 주세요. 스왑 영역을 새로 만들지 않아도 되며, 크기(헤더의 쪽 수)는 그대로여야 합니다. `{A}` 는 건드리지 않습니다.',
     '`swaplabel` 은 스왑 헤더의 UUID 와 이름표만 바꿉니다: `swaplabel -U 새UUID -L 이름 파일`. 새 UUID 는 `cat /proc/sys/kernel/random/uuid` 나 `uuidgen` 으로 만듭니다. '
     '`mkswap -U` 로 헤더를 다시 써도 되지만, 이름표·크기 옵션을 빠뜨리면 값이 바뀝니다.',
     f"cd {D}\nblkid swap-a swap-b\nswaplabel -U $(cat /proc/sys/kernel/random/uuid) -L swap-b swap-b\nblkid swap-a swap-b\n\n"
     "# 디스크·VM 을 복제하면 파일시스템·스왑의 UUID 도 함께 복제된다. 같은 서버에 두 벌이 붙으면 UUID 로 찾는 쪽이 아무거나 고른다\n"
     "# 실제 fstab 에서는 스왑 파일을 경로로 적는다. UUID=·LABEL= 은 블록 장치(파티션·LV)를 찾을 때 쓴다",
     S4,
     [chk('swap-b 의 UUID 가 swap-a 와 다르고 이름표가 swap-b 다',
          f'ub=$({blk(B, "UUID")}); [ -n "$ub" ] && [ "$ub" != "$(cat /var/tmp/.lab_uuid_a)" ] && [ "$({blk(B, "LABEL")})" = swap-b ] && [ "$({blk(B, "TYPE")})" = swap ]'),
      chk('swap-b 의 크기(쪽 수)가 그대로다', f'[ "$(stat -c %s {B})" = 16777216 ] && [ "$({last(B)})" = "$(cat /var/tmp/.lab_last)" ]'),
      chk('swap-a 는 그대로다', f'[ "$({blk(A, "UUID")})" = "$(cat /var/tmp/.lab_uuid_a)" ] && [ "$({blk(A, "LABEL")})" = swap-a ] && [ "$({last(A)})" = "$(cat /var/tmp/.lab_last)" ]')])

def part(img, n):
    """sfdisk -d 의 n 번째 파티션을 '시작 크기 종류' 로"""
    return f'sfdisk -d {img} 2>/dev/null | sed -n "s/^[^ ]*{n} : start= *\\([0-9]*\\), size= *\\([0-9]*\\), type=\\([^,]*\\).*/\\1 \\2 \\3/p"'

# 5 정렬 안 된 파티션을 데이터째 옮기기
S5 = PREP + r'''truncate -s 200M old.img && printf 'label: dos\n63,100000,L\n' | sfdisk -q old.img >/dev/null 2>&1
t=$(od -An -tx4 -N8 /dev/urandom | tr -d ' '); echo "$t" > /var/tmp/.lab_tok
printf "HEAD$t" | dd of=old.img bs=512 seek=63 conv=notrunc status=none
printf "TAIL$t" | dd of=old.img bs=512 seek=100062 conv=notrunc status=none
'''
I5 = f"{D}/old.img"
def sector(img, s, n):
    return f'dd if={img} bs=512 skip={s} count=1 status=none | head -c {n}'
b.nt('정렬 안 된 옛 파티션을 데이터째 1MiB 경계로 옮기기',
     f'오래된 디스크 이미지 `{I5}` 의 첫 파티션이 섹터 **63** 에서 시작합니다(옛 도구의 기본값). 4KiB 섹터 디스크와 RAID 에서 쓰기가 느려져 **섹터 2048(1MiB)** 에서 시작하게 옮기려 합니다.\n\n'
     '파티션 1 을 **안의 데이터와 함께** 섹터 2048 로 옮기세요. 크기(100000 섹터)와 종류(Linux, 83)는 그대로여야 하고, 파티션 맨 앞과 맨 끝 섹터의 내용이 새 위치의 맨 앞과 맨 끝에 있어야 합니다.',
     '`sfdisk -N 1 이미지` 에 새 `시작,크기` 를 주면 파티션 표만 바뀌고 데이터는 제자리에 남습니다. `--move-data` 를 함께 주면 sfdisk 가 데이터도 새 위치로 옮깁니다: '
     '`echo 2048,100000 | sfdisk --move-data -N 1 이미지`. 옮기기 전에 `sfdisk -d 이미지 > 백업` 으로 표를 남겨 두면 좋습니다.',
     f"cd {D}\nsfdisk -d old.img > /root/old.sfdisk\necho 2048,100000 | sfdisk --move-data -N 1 old.img\nsfdisk -d old.img | tail -1\n"
     "dd if=old.img bs=512 skip=2048 count=1 status=none | head -c 20; echo\n\n"
     "# 표만 고치면 파일시스템은 옛 자리(63)에 있는데 표는 2048 을 가리켜 아무것도 읽히지 않는다\n"
     "# --move-data 는 중간에 끊기면 데이터가 반쯤 옮겨진다. 실제 디스크라면 먼저 백업하고, 마운트하지 않은 채로 한다",
     S5,
     [chk('파티션 1 이 섹터 2048 에서 크기 100000, 종류 83 이다', f'[ "$({part(I5, 1)})" = "2048 100000 83" ]'),
      chk('파티션의 맨 앞·맨 끝 데이터가 새 위치에 있다',
          f't=$(cat /var/tmp/.lab_tok); [ "$({sector(I5, 2048, 20)})" = "HEAD$t" ] && [ "$({sector(I5, 2048 + 100000 - 1, 20)})" = "TAIL$t" ]')])

if __name__ == '__main__':
    preview(b)
