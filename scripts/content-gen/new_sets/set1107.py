import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1107: 스토리지 단원 71(스왑·XFS·파티션 도구) 실습 — 1017 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터, 분야별 35% 쪽으로). 단원 71 은 실습 12%(실습 1006·1017·579).
# 진짜 도구로 한다: etude-linux 에 xfsprogs·fdisk(sfdisk)가 들어갔다(4c4de0d, 다음 배포부터 운영 이미지에 반영).
#   1017 은 도구가 없던 때라 출력을 읽기만 했다. 여기서는 이미지 파일에 직접 xfs_admin·mkfs.xfs·xfs_db·sfdisk 를 쓴다.
# 비교한 세트: 1006(스왑 다시 만들기·wipefs 시그니처), 1017(fdisk -l 계산·정렬·sfdisk 덤프 고치기·xfs_info 읽기), 579(ext 슈퍼블록 복구), 1005·1020~1024(ext 도구).
#   겹치지 않게: xfs_admin -U 로 fstab UUID 맞추기, 요구대로 mkfs.xfs(AG 수·reflink)와 xfs_db 로 확인, sfdisk 로 새 파티션 표 만들기,
#   디스크를 늘린 뒤 마지막 파티션 늘리기, 파티션 종류·이름만 바꾸기, sfdisk 백업으로 파티션 표 되살리기만 다룬다.
# 샌드박스 linux(root, 마운트·루프 장치 없음): 모두 이미지 파일에 한다. 정답은 /var/tmp/.lab_* 에 남긴다(위협 모델 안).
#   wipefs 는 일반 파일의 GPT 를 -f 없이 지우지 않는다(2026-12-07 확인). xfs 는 300MB 이상이어야 해서 sparse 파일을 쓴다.

D = "/srv/disk"
PREP = f"rm -rf {D} /tmp/*.txt /root/*.sfdisk /var/tmp/.lab_*; mkdir -p {D}; cd {D}\n"
SWAP = '0657FD6D-A4AB-43C4-84E5-0933C84B4F4F'
LINUX = '0FC63DAF-8483-4772-8E79-3D69D8477DE4'
EFI = 'C12A7328-F81F-11D2-BA4B-00A0C93EC93B'

def dump(img):
    """sfdisk -d 에서 device 줄과 장치 이름을 뺀, 비교용 파티션 표"""
    return f"sfdisk -d {img} 2>/dev/null | grep -v '^device:' | sed 's#^[^ ]*\\([0-9]\\) :#p\\1 :#'"

# 1: 다시 포맷한 data.img 의 UUID 가 fstab 과 다르다
S1 = PREP + r'''u=$(cat /proc/sys/kernel/random/uuid)
printf '# /etc/fstab (vdc 교체 전)\nUUID=%s  /data  xfs  defaults,noatime  0 2\n' "$u" > fstab
echo "$u" > /var/tmp/.lab_uuid
truncate -s 512M data.img && mkfs.xfs -q -L data01 -d agcount=6 data.img
'''
# 2: 새 로그 디스크
S2 = PREP + "truncate -s 640M logs.img\n"
# 3: 빈 디스크
S3 = PREP + "truncate -s 1G new.img\n"
# 4: 디스크를 키웠는데 파티션은 그대로다
S4 = PREP + r'''truncate -s 1G vdb.img
printf 'label: gpt\n,256MiB,L\n,,L,\n' | sfdisk -q vdb.img >/dev/null
sfdisk -d vdb.img | grep '^vdb.img2' | sed 's/size=[^,]*, //' > /var/tmp/.lab_p2
sfdisk -d vdb.img | grep '^vdb.img1' > /var/tmp/.lab_p1
g=$(( 2 + $(od -An -tu1 -N1 /dev/urandom) % 3 )); truncate -s ${g}G vdb.img; echo $g > /var/tmp/.lab_g
'''
# 5: 스왑으로 쓸 파티션을 Linux filesystem 종류로 만들었다
S5 = PREP + r'''truncate -s 2G vdc.img
printf 'label: gpt\nname=boot, size=256MiB, type=U\nname=data, size=1GiB, type=L\nname=misc, type=L\n' | sfdisk -q vdc.img >/dev/null
n=$(( 2 + $(od -An -tu1 -N1 /dev/urandom) % 2 ))
printf '작업 계획(vdc)\n- vdc1: EFI, 이름 boot (그대로)\n- vdc%s: 스왑으로 쓴다. 종류를 Linux swap 으로, 이름을 swap0 으로 바꾼다\n- 나머지 파티션: 그대로\n' $n > plan.txt
echo $n > /var/tmp/.lab_n
''' + dump('vdc.img') + ''' > /var/tmp/.lab_before
'''
# 6: 파티션 표가 지워졌다. 어제 받아 둔 sfdisk 백업이 있다
S6 = PREP + r'''truncate -s 1G vdd.img
printf 'label: gpt\nname=meta, size=64MiB, type=L\nname=pg, size=600MiB, type=L\nname=wal, type=L\n' | sfdisk -q vdd.img >/dev/null
sfdisk -d vdd.img > /root/vdd-2026-12-06.sfdisk
t=$(head -c 8 /dev/urandom | od -An -tx1 | tr -d ' \n')
s=$(sfdisk -d vdd.img | sed -n 's/^vdd.img2 : start= *\([0-9]*\).*/\1/p')
printf 'PGDATA-MARK %s' "$t" | dd of=vdd.img bs=512 seek=$s conv=notrunc status=none
echo "$t" > /var/tmp/.lab_mark; echo "$s" > /var/tmp/.lab_start
''' + dump('vdd.img') + ''' > /var/tmp/.lab_before
wipefs -a -f -q vdd.img
'''

b = SetBuilder(1107, 'XFS·sfdisk 손연습: UUID 되돌리기, 요구대로 mkfs.xfs, 새 파티션 표, 마지막 파티션 늘리기, 종류·이름 바꾸기, 백업으로 되살리기',
               '디스크 이미지 파일에 진짜 xfs 도구와 sfdisk 를 써 봅니다. 다시 포맷한 XFS 의 UUID 를 fstab 에 맞추고, 요구대로 mkfs.xfs 를 하고 xfs_db 로 확인하고, '
               'sfdisk 로 파티션 표를 만들고, 디스크를 키운 뒤 마지막 파티션을 늘리고, 파티션 종류·이름만 바꾸고, 지워진 파티션 표를 백업으로 되살립니다.',
               'linux', '스토리지', 71, 0, '🧰',
               [{"title": "sfdisk(8)", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"},
                {"title": "xfs_admin(8)", "url": "https://man7.org/linux/man-pages/man8/xfs_admin.8.html"},
                {"title": "mkfs.xfs(8)", "url": "https://man7.org/linux/man-pages/man8/mkfs.xfs.8.html"},
                {"title": "xfs_db(8)", "url": "https://man7.org/linux/man-pages/man8/xfs_db.8.html"}], 1107)
b.use_case = '디스크를 바꾸거나 늘리고, 파티션 표를 다시 만들거나 되살릴 때 sfdisk·xfs 도구로 안전하게 처리할 수 있어요.'

b.nt('다시 포맷한 XFS 의 UUID 를 fstab 에 맞추기',
     f'디스크를 교체하고 `{D}/data.img` 를 XFS 로 새로 만들었더니 UUID 가 바뀌어, `{D}/fstab` 의 `UUID=` 줄로는 더 이상 찾을 수 없습니다. 다시 포맷하지 말고 data.img 의 UUID 를 fstab 에 적힌 값으로 바꾸세요. 레이블(`data01`)과 구조는 그대로여야 합니다.',
     '`xfs_admin -U 새UUID 장치` 로 마운트하지 않은 XFS 의 UUID 를 바꿉니다. 바꾼 뒤 `blkid 파일` 로 확인하세요.',
     f"cd {D}\ncat fstab\nblkid data.img\nu=$(sed -n 's/^UUID=\\([^ ]*\\).*/\\1/p' fstab)\nxfs_admin -U $u data.img\nblkid data.img\n\n"
     "# 같은 UUID 의 디스크 둘을 한 서버에 붙이면 XFS 는 두 번째를 마운트하지 않는다(nouuid 옵션이 필요). 복제한 디스크는 xfs_admin -U generate 로 새 UUID 를 준다\n"
     "# 실무에서는 fstab 을 새 UUID 로 고치는 쪽도 있다(이 실습은 디스크 쪽을 맞춘다). 여러 서버 설정이 옛 UUID 를 가리킬 때는 디스크 쪽이 빠르다",
     S1,
     [chk('data.img 의 UUID 가 fstab 의 값이다', f'[ -s /var/tmp/.lab_uuid ] && [ "$(blkid -s UUID -o value {D}/data.img)" = "$(cat /var/tmp/.lab_uuid)" ]'),
      chk('같은 XFS 그대로다(레이블 data01, AG 6개)',
          f'[ "$(blkid -s TYPE -o value {D}/data.img) $(blkid -s LABEL -o value {D}/data.img)" = "xfs data01" ] && [ "$(xfs_db -r -c "sb 0" -c "p agcount" {D}/data.img 2>/dev/null)" = "agcount = 6" ]')])

b.nt('요구대로 XFS 만들고 xfs_db 로 확인하기',
     f'로그용 디스크 `{D}/logs.img`(640MiB)에 XFS 를 만드세요. 요구 사항은 다음과 같습니다. 만든 뒤 `xfs_db` 로 값을 직접 확인해 보세요.\n\n'
     '- 레이블 `logs`\n- 할당 그룹(AG) 8개\n- 블록 크기 4096\n- reflink 끔(오래된 백업 도구와 맞추기 위해)',
     '`mkfs.xfs -L 레이블 -d agcount=8 -b size=4096 -m reflink=0 파일`. 확인은 `xfs_db -r -c "sb 0" -c "p agcount" -c "p blocksize" 파일` 이나 `xfs_info 파일`.',
     f"cd {D}\nmkfs.xfs -L logs -d agcount=8 -b size=4096 -m reflink=0 logs.img\n"
     "xfs_db -r -c 'sb 0' -c 'p agcount' -c 'p blocksize' -c 'p fname' logs.img\nxfs_info logs.img | grep -o 'reflink=[01]'\n\n"
     "# AG 는 XFS 가 동시에 할당을 나눠 처리하는 단위다. 기본값은 디스크 크기·종류로 정해지니 특별한 이유가 없으면 그대로 둔다\n"
     "# XFS 는 줄일 수 없다(xfs_growfs 로 늘리기만 된다). 처음 크기를 넉넉히 잡거나 LVM 위에 만든다",
     S2,
     [chk('XFS, 레이블 logs', f'[ "$(blkid -s TYPE -o value {D}/logs.img) $(blkid -s LABEL -o value {D}/logs.img)" = "xfs logs" ]'),
      chk('AG 8개, 블록 4096, reflink 꺼짐',
          f'[ "$(xfs_db -r -c "sb 0" -c "p agcount" -c "p blocksize" {D}/logs.img 2>/dev/null | tr "\\n" " ")" = "agcount = 8 blocksize = 4096 " ] && xfs_info {D}/logs.img 2>/dev/null | grep -q "reflink=0"')])

b.nt('sfdisk 로 새 디스크에 파티션 표 만들기',
     f'빈 디스크 `{D}/new.img`(1GiB)에 GPT 파티션 표를 만드세요. 파티션은 아래 순서로 셋이고, 모두 1MiB 경계에서 시작해야 합니다.\n\n'
     '1. 256MiB, EFI System\n2. 512MiB, Linux swap\n3. 남은 공간 전부, Linux filesystem',
     '`sfdisk 파일` 에 스크립트를 넣습니다. 한 줄이 파티션 하나이고 `시작,크기,종류` 꼴입니다(시작을 비우면 알아서 정렬해 붙입니다). 종류 약어는 `U`(EFI), `S`(swap), `L`(Linux). 결과는 `sfdisk -d 파일` 로 봅니다.',
     f"cd {D}\nprintf 'label: gpt\\n,256MiB,U\\n,512MiB,S\\n,,L\\n' | sfdisk new.img\nsfdisk -d new.img\n\n"
     "# sfdisk -d 출력은 그대로 다른 디스크에 넣을 수 있어 같은 구성을 여러 서버에 복제할 때 쓴다\n"
     "# 실제 장치(/dev/vdb)에 쓰면 커널에 다시 읽히라고 알린다. 파일은 그 과정이 없다",
     S3,
     [chk('GPT 이고 파티션이 셋이다', f'sfdisk -d {D}/new.img 2>/dev/null | grep -q "^label: gpt" && [ "$(sfdisk -d {D}/new.img 2>/dev/null | grep -c "^/srv/disk/new.img[0-9]")" = 3 ]'),
      chk('크기·종류·정렬이 요구대로다',
          f'L=$(sfdisk -d {D}/new.img 2>/dev/null | sed -n "s/^last-lba: //p"); sfdisk -d {D}/new.img 2>/dev/null | grep "^/srv/disk/new.img[0-9]" | '
          f'sed "s/^[^ ]* : start= *\\([0-9]*\\), size= *\\([0-9]*\\), type=\\([^,]*\\).*/\\1 \\2 \\3/" > /tmp/.p3 && '
          f'awk -v L="$L" \'NR==1{{ok=($2==524288 && $3=="{EFI}")}} NR==2{{ok=ok && ($2==1048576 && $3=="{SWAP}")}} NR==3{{ok=ok && ($3=="{LINUX}") && ($1+$2-1>=L-2047)}} $1%2048{{ok=0}} END{{exit !(ok && NR==3)}}\' /tmp/.p3')])

b.nt('디스크를 키운 뒤 마지막 파티션 늘리기',
     f'가상 디스크 `{D}/vdb.img` 를 1GiB 에서 더 크게 늘렸습니다. 그런데 파티션 표는 그대로라 두 번째(마지막) 파티션이 옛 크기에 머물러 있습니다. 두 번째 파티션을 **시작 위치와 UUID 는 그대로 두고** 디스크 끝까지 늘리세요. 첫 번째 파티션은 건드리지 마세요.',
     '`sfdisk -d 파일` 을 보면 `last-lba` 가 아직 옛 디스크 끝일 수 있습니다(GPT 백업 헤더가 옛 위치에 있음). `echo ", +" | sfdisk -N 2 파일` 은 2번 파티션의 시작은 그대로 두고 크기를 가능한 만큼(+) 늘리며, GPT 헤더도 새 디스크 끝으로 옮깁니다.',
     f"cd {D}\nls -lh vdb.img\nsfdisk -d vdb.img\necho ', +' | sfdisk -N 2 vdb.img\nsfdisk -d vdb.img\n\n"
     "# 실제 서버에서는 growpart /dev/vdb 2 가 같은 일을 한다. 그 다음 파일시스템을 늘린다(ext4: resize2fs, XFS: 마운트한 채 xfs_growfs)\n"
     "# 시작 위치가 바뀌면 그 안의 파일시스템을 잃는다. 늘릴 때는 끝만 옮긴다",
     S4,
     [chk('2번 파티션의 시작과 UUID, 1번 파티션은 그대로다',
          f'[ "$(sfdisk -d {D}/vdb.img 2>/dev/null | grep "^vdb.img2\\|^/srv/disk/vdb.img2" | sed "s#^/srv/disk/##; s/size=[^,]*, //")" = "$(cat /var/tmp/.lab_p2)" ] && '
          f'[ "$(sfdisk -d {D}/vdb.img 2>/dev/null | grep "^vdb.img1\\|^/srv/disk/vdb.img1" | sed "s#^/srv/disk/##")" = "$(cat /var/tmp/.lab_p1)" ]'),
      chk('2번 파티션이 늘어난 디스크 끝까지 간다',
          f'g=$(cat /var/tmp/.lab_g); [ "$(stat -c %s {D}/vdb.img)" = "$((g*1073741824))" ] && L=$(sfdisk -d {D}/vdb.img 2>/dev/null | sed -n "s/^last-lba: //p") && [ "$L" -gt $((g*2097152-100)) ] && '
          f'sfdisk -d {D}/vdb.img 2>/dev/null | grep "vdb.img2 :" | sed "s/.*start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2/" | awk -v L="$L" \'{{exit !($1+$2-1 >= L-2047)}}\'')])

b.nt('파티션 종류와 이름만 바꾸기',
     f'`{D}/vdc.img` 를 계획(`{D}/plan.txt`)대로 나눴는데, 스왑으로 쓸 파티션을 Linux filesystem 종류로 만들었습니다. 계획에 적힌 파티션 하나만 종류를 **Linux swap** 으로, 이름을 **swap0** 으로 바꾸세요. 파티션 표를 다시 만들지 말고, 다른 파티션과 모든 파티션의 위치·크기·UUID 는 그대로 두세요.',
     '`sfdisk --part-type 파일 번호 종류`(종류는 GUID 나 `swap` 같은 별칭), `sfdisk --part-label 파일 번호 이름` 으로 한 칸씩 바꿉니다.',
     f"cd {D}\ncat plan.txt\nn=$(sed -n 's/^- vdc\\([0-9]\\): 스왑.*/\\1/p' plan.txt)\nsfdisk --part-type vdc.img $n swap\nsfdisk --part-label vdc.img $n swap0\nsfdisk -d vdc.img\n\n"
     "# 파티션 종류는 표에 적힌 표시일 뿐 안의 데이터를 바꾸지 않는다. 스왑으로 쓰려면 mkswap 을 따로 한다\n"
     "# systemd 는 GPT 종류로 스왑·루트 등을 알아서 찾기도 해서(GPT 자동 마운트), 종류를 맞게 두는 것이 좋다",
     S5,
     [chk('계획한 파티션이 Linux swap, 이름 swap0 이다',
          f'n=$(cat /var/tmp/.lab_n); ' + dump(f'{D}/vdc.img') + f' | grep "^p$n :" | grep -q "type={SWAP}" && ' + dump(f'{D}/vdc.img') + ' | grep "^p$n :" | grep -q "name=\\"swap0\\""'),
      chk('다른 것은 그대로다(위치·크기·UUID·다른 파티션)',
          f'n=$(cat /var/tmp/.lab_n); [ "$(' + dump(f'{D}/vdc.img') + ' | sed "/^p$n :/s/, type=[^,]*//; /^p$n :/s/, name=.*//")" = "$(sed "/^p$n :/s/, type=[^,]*//; /^p$n :/s/, name=.*//" /var/tmp/.lab_before)" ]')])

b.nt('지워진 파티션 표를 백업으로 되살리기',
     f'누군가 `{D}/vdd.img` 의 파티션 표를 지웠습니다(`sfdisk -d` 가 아무것도 보여 주지 않습니다). 다행히 어제 받아 둔 백업 `/root/vdd-2026-12-06.sfdisk` 가 있습니다. 파티션 표를 백업대로 되살리세요. 디스크 내용(파티션 안의 데이터)은 지우거나 새로 만들면 안 됩니다.',
     '`sfdisk -d` 출력은 그대로 `sfdisk 파일 < 백업` 으로 다시 넣을 수 있습니다. 백업의 `device:` 줄이 지금 경로와 달라도 됩니다. label-id 와 파티션 UUID 까지 백업과 같아집니다.',
     f"cd {D}\nsfdisk -d vdd.img; wipefs vdd.img    # 아무것도 없다\ncat /root/vdd-2026-12-06.sfdisk\nsfdisk vdd.img < /root/vdd-2026-12-06.sfdisk\nsfdisk -d vdd.img\n\n"
     "# 파티션 표는 디스크 앞(과 GPT 는 끝)의 작은 영역일 뿐이라, 같은 값으로 다시 쓰면 안의 데이터는 그대로 다시 보인다\n"
     "# 디스크 작업 전에 sfdisk -d /dev/vdX > 파일 로 백업해 두는 습관이 가장 싼 보험이다",
     S6,
     [chk('파티션 표가 백업과 같다(label-id·UUID·이름 포함)', '[ -s /var/tmp/.lab_before ] && [ "$(' + dump(f'{D}/vdd.img') + ')" = "$(cat /var/tmp/.lab_before)" ]'),
      chk('pg 파티션 안의 데이터가 그대로다',
          f's=$(cat /var/tmp/.lab_start); [ "$(dd if={D}/vdd.img bs=512 skip=$s count=1 status=none | tr -d "\\0")" = "PGDATA-MARK $(cat /var/tmp/.lab_mark)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/disk
cat fstab
blkid data.img

# fstab 에 적힌 UUID 를 디스크에 준다
xfs_admin -U 77ad63df-5137-4c3a-99f8-b39d7225c184 data.img
blkid data.img

# 같은 UUID 의 디스크 둘을 한 서버에 붙이면 XFS 는 두 번째를 마운트하지 않는다(nouuid 옵션이 필요). 복제한 디스크는 xfs_admin -U generate 로 새 UUID 를 준다
# 실무에서는 fstab 을 새 UUID 로 고치는 쪽도 있다(이 실습은 디스크 쪽을 맞춘다). 여러 서버 설정이 옛 UUID 를 가리킬 때는 디스크 쪽이 빠르다''',
    5: EX + '''cd /srv/disk

# 계획에서 스왑으로 쓸 파티션의 번호를 본다
cat plan.txt

sfdisk --part-type vdc.img 2 swap
sfdisk --part-label vdc.img 2 swap0
sfdisk -d vdc.img

# 파티션 종류는 표에 적힌 표시일 뿐 안의 데이터를 바꾸지 않는다. 스왑으로 쓰려면 mkswap 을 따로 한다
# systemd 는 GPT 종류로 스왑·루트 등을 알아서 찾기도 해서(GPT 자동 마운트), 종류를 맞게 두는 것이 좋다''',
})

if __name__ == '__main__':
    preview(b)
