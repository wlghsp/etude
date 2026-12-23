import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1017: 스토리지 단원 71 쉬운 실습 — 퀴즈 454~458(mkfs.xfs·xfs_repair·xfs_growfs·fdisk) 뒤, 실습 579 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 스토리지 분야 실습 비율이 가장 낮다(18%). 단원 71 은 퀴즈 다섯 개가 이어진다. 번호 1000~1059 는 실습 비중 보강 세트용.
# 샌드박스 linux: 만들 때는 fdisk·sfdisk·xfs 도구가 없었다(지금 이미지에는 있다). fdisk -l·sfdisk -d·xfs_info 출력을 읽고 계산하고, sfdisk 스크립트를 고치는 방식이다.
#   값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 1005·1006(ext·스왑을 이미지 파일로), 579(슈퍼블록 복구). fdisk·xfs 출력을 읽는 실습은 없었다.
# 새 각도(454~458 의 내용): 섹터 수로 파티션 크기 계산, 정렬이 안 된 파티션, sfdisk 스크립트에 남은 공간 파티션 더하기,
#   xfs_info 로 파일시스템 크기와 로그 위치 읽기.

D = "/srv/disk"
PREP = f"rm -rf {D} /tmp/*.txt /tmp/*.dump /var/tmp/.lab_answer /var/tmp/.orig; mkdir -p {D}"

def first_line(f, n=1):
    return f'[ -s /var/tmp/.lab_answer ] && [ "$(grep . {f} | sed -n {n}p | tr -d " \\t")" = "$(sed -n {n}p /var/tmp/.lab_answer)" ]'

# 1·2: fdisk -l. 1 은 vdb2 크기(MiB), 2 는 정렬 안 된 파티션
FDISK = r'''
BEGIN{ srand(); tot=209715200; bad=int(rand()*3)+1; off=(rand()<0.5)? 63 : 34;
  z1=2048*(256+int(rand()*768)); z2=2048*(10240+int(rand()*20480)); z3=2048*(5120+int(rand()*10240));
  s1=2048; if(bad==1) s1=off;
  s2=(int((s1+z1-1)/2048)+1)*2048; if(bad==2) s2=s2+off;
  s3=(int((s2+z2-1)/2048)+1)*2048; if(bad==3) s3=s3+off;
  f="/srv/disk/fdisk-l.txt";
  printf "Disk /dev/vdb: 100 GiB, 107374182400 bytes, %d sectors\nUnits: sectors of 1 * 512 = 512 bytes\nSector size (logical/physical): 512 bytes / 512 bytes\nI/O size (minimum/optimal): 512 bytes / 512 bytes\nDisklabel type: gpt\nDisk identifier: 6E1A2C5B-1F0B-4C77-9D52-0A3B8E1C4F21\n\n", tot > f;
  printf "%-11s %10s %10s %10s %6s %s\n", "Device", "Start", "End", "Sectors", "Size", "Type" > f;
  printf "%-11s %10d %10d %10d %5dM %s\n", "/dev/vdb1", s1, s1+z1-1, z1, z1/2048, "EFI System" > f;
  printf "%-11s %10d %10d %10d %5.1fG %s\n", "/dev/vdb2", s2, s2+z2-1, z2, z2/2048/1024, "Linux filesystem" > f;
  printf "%-11s %10d %10d %10d %5.1fG %s\n", "/dev/vdb3", s3, s3+z3-1, z3, z3/2048/1024, "Linux swap" > f;
  print z2/2048 > "/var/tmp/.size"; print "/dev/vdb" bad > "/var/tmp/.bad" }'''
S1 = PREP + "; awk '" + FDISK + "'; cp /var/tmp/.size /var/tmp/.lab_answer"
S2 = PREP + "; awk '" + FDISK + "'; cp /var/tmp/.bad /var/tmp/.lab_answer"

# 3: sfdisk -d 덤프. 남은 공간 전부로 vdb3 을 더한다
DUMP = PREP + "; awk '" + r'''
BEGIN{ srand(); last=209715166; s1=2048; z1=1048576; s2=s1+z1; z2=2048*(20480+int(rand()*40960))+int(rand()*2047)+1;
  f="/srv/disk/vdb.dump";
  printf "label: gpt\nlabel-id: 6E1A2C5B-1F0B-4C77-9D52-0A3B8E1C4F21\ndevice: /dev/vdb\nunit: sectors\nfirst-lba: 2048\nlast-lba: %d\nsector-size: 512\n\n", last > f;
  printf "/dev/vdb1 : start=%12d, size=%12d, type=C12A7328-F81F-11D2-BA4B-00A0C93EC93B, uuid=0D5E2B11-7A43-4D2B-9B0C-5F1E7E2A9C01\n", s1, z1 > f;
  printf "/dev/vdb2 : start=%12d, size=%12d, type=0FC63DAF-8483-4772-8E79-3D69D8477DE4, uuid=8B3F1C20-2D6E-4E8A-A1F4-77C9D0B3E512\n", s2, z2 > f;
  close(f); while((getline l < f) > 0) if(l ~ /^(\/dev\/vdb|last-lba)/) print l > "/var/tmp/.orig";
  e=s2+z2; s3=(e%2048==0)? e : (int(e/2048)+1)*2048; z3=last-s3+1;
  print s3 "\n" z3 "\n" (int(z3/2048)*2048) > "/var/tmp/.lab_answer" }' '''

# 4: xfs_info
XFS = PREP + "; awk '" + r'''
BEGIN{ srand(); g=50+int(rand()*400); bs=(rand()<0.5)? 1024 : 4096; blocks=g*1073741824/bs; ag=4+int(rand()*4)*4; ext=(rand()<0.5);
  f="/srv/disk/xfs_info.txt";
  printf "meta-data=/dev/mapper/vgdata-lv_data isize=512    agcount=%d, agsize=%d blks\n         =                       sectsz=512   attr=2, projid32bit=1\n         =                       crc=1        finobt=1, sparse=1, rmapbt=0\n         =                       reflink=1    bigtime=1 inobtcount=1\n", ag, blocks/ag > f;
  printf "data     =                       bsize=%d   blocks=%d, imaxpct=25\n         =                       sunit=0      swidth=0 blks\nnaming   =version 2              bsize=4096   ascii-ci=0, ftype=1\n", bs, blocks > f;
  if(ext) printf "log      =/dev/vdc1              bsize=4096   blocks=262144, version=2\n" > f;
  else printf "log      =internal log           bsize=4096   blocks=25600, version=2\n" > f;
  printf "         =                       sectsz=512   sunit=0 blks, lazy-count=1\nrealtime =none                   extsz=4096   blocks=0, rtextents=0\n" > f;
  print g "\n" (ext? "/dev/vdc1" : "internal") > "/var/tmp/.lab_answer" }' '''

b = SetBuilder(1017, 'fdisk·sfdisk·xfs_info 출력 다루기: 섹터로 크기 계산, 정렬 안 된 파티션, 남은 공간에 파티션 더하기, XFS 크기와 로그 위치',
               '앞 퀴즈에서 본 fdisk·mkfs.xfs·xfs_growfs 를 실제 출력으로 다뤄 봅니다. 실제 디스크를 건드리지 않고, 같은 꼴의 출력을 읽고 계산하고 sfdisk 스크립트를 고칩니다.',
               'linux', '스토리지', 71, 0, '🧮',
               [{"title": "sfdisk(8)", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"}, {"title": "xfs_info(8)", "url": "https://man7.org/linux/man-pages/man8/xfs_info.8.html"}], 1017)
b.use_case = '디스크를 나누거나 늘리기 전에 크기를 확인할 때, 성능이 이상한 디스크의 정렬을 볼 때, 같은 파티션 표를 여러 서버에 넣을 때, XFS 를 늘리기 전에 구조를 볼 때 써요.'

# 1
b.nt('섹터 수로 파티션 크기 계산하기',
     f'`fdisk -l /dev/vdb` 출력이 `{D}/fdisk-l.txt` 에 있습니다. Size 칸은 반올림된 값이라, 정확한 크기는 섹터 수로 계산합니다. `/dev/vdb2` 의 크기를 MiB 단위 정수로 `/tmp/size.txt` 에 쓰세요.',
     'Units 줄에 섹터 하나의 크기가 있습니다. 1 MiB 는 1048576 바이트입니다.',
     f"cat {D}/fdisk-l.txt\nawk '$1==\"/dev/vdb2\" {{print $4*512/1048576}}' {D}/fdisk-l.txt > /tmp/size.txt\ncat /tmp/size.txt\n\n# Sectors 칸은 End-Start+1 과 같다. 섹터 크기가 4096 인 디스크도 있으니 Units 줄을 꼭 본다",
     S1,
     [chk('/tmp/size.txt 를 썼다', '[ -s /tmp/size.txt ]'),
      chk('크기가 맞다', first_line('/tmp/size.txt') + ' && [ "$(grep -c . /tmp/size.txt)" = 1 ]')])

# 2
b.nt('정렬이 안 된 파티션 찾기',
     f'`{D}/fdisk-l.txt` 의 파티션 중 하나가 1MiB(2048 섹터) 경계에서 시작하지 않아, SSD·RAID 에서 쓰기 한 번이 두 블록에 걸쳐 느려질 수 있습니다. 그 파티션의 장치 경로(`/dev/vdbN` 꼴)를 `/tmp/misaligned.txt` 에 쓰세요.',
     'Start 칸의 섹터 번호를 2048 로 나눈 나머지를 보세요.',
     f"awk '$1 ~ /^\\/dev\\/vdb[0-9]/ && $2 % 2048 != 0 {{print $1}}' {D}/fdisk-l.txt > /tmp/misaligned.txt\ncat /tmp/misaligned.txt\n\n# 옛 도구는 63 섹터(실린더 경계)나 34 섹터(GPT 바로 뒤)에서 시작하곤 했다. 요즘 fdisk·parted 는 기본으로 2048 섹터에 맞춘다. 정렬은 파티션을 다시 만들어야 고쳐진다",
     S2,
     [chk('/tmp/misaligned.txt 를 썼다', '[ -s /tmp/misaligned.txt ]'),
      chk('정렬이 안 된 파티션이다', first_line('/tmp/misaligned.txt') + ' && [ "$(grep -c . /tmp/misaligned.txt)" = 1 ]')])

# 3
b.nt('sfdisk 스크립트에 파티션 더하기',
     f'`sfdisk -d /dev/vdb` 로 뜬 파티션 표가 `{D}/vdb.dump` 에 있습니다. 이 파일에 `/dev/vdb3` 줄을 더해, vdb2 뒤의 남은 공간을 모두 쓰는 Linux 파티션(type=0FC63DAF-8483-4772-8E79-3D69D8477DE4)을 만드세요. 시작은 2048 섹터 경계에 맞추고, start 와 size 를 섹터 수로 적습니다(uuid 는 적지 않아도 됩니다). 나중에 `sfdisk /dev/vdb < vdb.dump` 로 넣을 파일입니다.',
     'vdb2 가 끝난 다음 섹터는 start+size 입니다. 그 값 이상인 2048 의 배수에서 시작하고, last-lba 까지 씁니다. 크기는 끝-시작+1 입니다.',
     f"grep -E 'last-lba|vdb2' {D}/vdb.dump\ne=$(awk -F'[=,]' '/^\\/dev\\/vdb2/ {{print $2+$4}}' {D}/vdb.dump)\nlast=$(awk '/^last-lba/ {{print $2}}' {D}/vdb.dump)\ns=$(( (e + 2047) / 2048 * 2048 ))\necho \"/dev/vdb3 : start=$s, size=$((last - s + 1)), type=0FC63DAF-8483-4772-8E79-3D69D8477DE4\" >> {D}/vdb.dump\ncat {D}/vdb.dump\n\n# 실제로는 echo ', +' | sfdisk --append /dev/vdb 처럼 하면 남은 공간을 알아서 잡는다. 덤프 파일은 같은 디스크 배치를 여러 서버에 넣거나 백업해 둘 때 쓴다",
     DUMP,
     [chk('기존 파티션 줄과 last-lba 는 그대로다', f'[ -s /var/tmp/.orig ] && [ "$(grep -E "^(/dev/vdb[12][[:space:]]|last-lba)" {D}/vdb.dump)" = "$(cat /var/tmp/.orig)" ]'),
      chk('새 파티션 줄이 하나 있고 형식이 맞다', f'[ "$(grep -c "^/dev/vdb3[[:space:]]*:" {D}/vdb.dump)" = 1 ] && grep "^/dev/vdb3" {D}/vdb.dump | grep -Eiq "type=[[:space:]]*0FC63DAF-8483-4772-8E79-3D69D8477DE4"'),
      chk('시작이 vdb2 뒤 첫 2048 경계다', f'[ -s /var/tmp/.lab_answer ] && [ "$(grep "^/dev/vdb3" {D}/vdb.dump | sed -n "s/.*start=[[:space:]]*\\([0-9]*\\).*/\\1/p")" = "$(sed -n 1p /var/tmp/.lab_answer)" ]'),
      chk('남은 공간을 모두 쓴다', f'z=$(grep "^/dev/vdb3" {D}/vdb.dump | sed -n "s/.*size=[[:space:]]*\\([0-9]*\\).*/\\1/p"); [ -s /var/tmp/.lab_answer ] && {{ [ "$z" = "$(sed -n 2p /var/tmp/.lab_answer)" ] || [ "$z" = "$(sed -n 3p /var/tmp/.lab_answer)" ]; }}')])

# 4
b.nt('xfs_info 로 크기와 로그 위치 읽기',
     f'XFS 를 늘리기 전에 `xfs_info /data` 출력을 `{D}/xfs_info.txt` 에 받아 두었습니다. `/tmp/xfs.txt` 첫 줄에 데이터 영역의 크기를 GiB 단위 정수로, 둘째 줄에 로그가 있는 곳을 쓰세요(같은 장치 안이면 `internal`, 따로 있으면 그 장치 경로).',
     'data 줄의 bsize(블록 크기)와 blocks(블록 수)를 곱하면 바이트입니다. 1 GiB 는 1073741824 바이트입니다. log 줄의 = 뒤를 보세요.',
     f"cat {D}/xfs_info.txt\nawk '/^data/ {{for(i=1;i<=NF;i++){{if($i ~ /^bsize=/) {{split($i,a,\"=\"); b=a[2]}} if($i ~ /^blocks=/) {{split($i,c,\"[=,]\"); n=c[2]}}}} print n*b/1073741824}} /^log/ {{sub(/^log[[:space:]]*=/, \"\"); print ($1==\"internal\")? \"internal\" : $1}}' {D}/xfs_info.txt > /tmp/xfs.txt\ncat /tmp/xfs.txt\n\n# 외부 로그를 쓰는 XFS 는 마운트할 때 -o logdev=/dev/vdc1 을 줘야 하고, xfs_repair 에도 -l 로 알려야 한다. 로그 장치를 잃으면 마운트하지 못한다",
     XFS,
     [chk('/tmp/xfs.txt 가 두 줄이다', '[ "$(grep -c . /tmp/xfs.txt)" = 2 ]'),
      chk('데이터 영역 크기가 맞다', first_line('/tmp/xfs.txt', 1)),
      chk('로그 위치가 맞다', first_line('/tmp/xfs.txt', 2))])

b.choice('디스크를 키운 뒤의 GPT 경고',
         'VM 디스크를 50GiB 에서 100GiB 로 키운 뒤 `fdisk -l` 이 "GPT PMBR size mismatch" 와 "backup GPT table is not on the end of the device" 를 보여 줍니다. 무엇을 뜻할까요?',
         'GPT 는 디스크 앞과 맨 끝에 표를 두 벌 둡니다.',
         ['예비 GPT 표가 옛 디스크 끝에 남아 있어 새 끝으로 옮겨야 한다', '파티션 표가 깨져 데이터를 잃었다', '디스크 크기를 늘리는 데 실패했다', 'MBR 로 바꿔야 100GiB 를 쓸 수 있다'], 0,
         'GPT 는 디스크 맨 끝에 예비 헤더를 둡니다. 디스크를 키우면 예비 헤더가 옛 끝에 남아 경고가 납니다. fdisk 에서 w 로 쓰거나 sgdisk -e, parted 의 Fix 로 예비 헤더를 새 끝으로 옮긴 뒤 파티션을 늘립니다. 데이터는 그대로입니다.')

b.fill('파티션 표를 스크립트로 뜨기',
       '같은 파티션 배치를 다른 서버에 넣으려고 지금 디스크의 파티션 표를 sfdisk 가 다시 읽을 수 있는 형식으로 저장하려 합니다. 빈칸을 고르세요.',
       '덤프(dump)의 첫 글자입니다.',
       'sfdisk {0} /dev/vdb > vdb.dump',
       ['-d', '-l', '-V', '-n'], [0],
       '`sfdisk -d` 는 파티션 표를 스크립트 형식으로 내보내고, `sfdisk /dev/vdb < vdb.dump` 로 그대로 넣을 수 있습니다. `-l` 은 사람이 읽는 목록, `-V` 는 검사, `-n` 은 실제로 쓰지 않고 해 보기입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''# Start 칸을 본다
cat /srv/disk/fdisk-l.txt

# 2048 로 나눈 나머지가 0 이 아니면 경계에 맞지 않는 것이다
echo $((60676130 % 2048))

echo /dev/vdb2 > /tmp/misaligned.txt

# 옛 도구는 63 섹터(실린더 경계)나 34 섹터(GPT 바로 뒤)에서 시작하곤 했다. 요즘 fdisk·parted 는 기본으로 2048 섹터에 맞춘다. 정렬은 파티션을 다시 만들어야 고쳐진다''',
    3: EX + '''# last-lba 와 vdb2 의 start, size 를 본다
cat /srv/disk/vdb.dump

# vdb2 가 끝난 다음 섹터를 구하고, 2048 의 배수로 올린다
echo $((1050624 + 56246129))
echo $(((57296753 + 2047) / 2048 * 2048))

# 크기는 last-lba 까지다
echo $((209715166 - 57296896 + 1))

echo '/dev/vdb3 : start=57296896, size=152418271, type=0FC63DAF-8483-4772-8E79-3D69D8477DE4' >> /srv/disk/vdb.dump

# 실제로는 echo ', +' | sfdisk --append /dev/vdb 처럼 하면 남은 공간을 알아서 잡는다. 덤프 파일은 같은 디스크 배치를 여러 서버에 넣거나 백업해 둘 때 쓴다''',
    4: EX + '''cat /srv/disk/xfs_info.txt

# data 줄의 bsize 와 blocks 를 곱해 GiB 로 바꾼다
echo $((1024 * 364904448 / 1073741824))

# log 줄의 = 뒤에 internal 이 아니라 장치 경로가 있으면 그 경로를 쓴다
printf '%s\\n' 348 internal > /tmp/xfs.txt

# 외부 로그를 쓰는 XFS 는 마운트할 때 -o logdev=/dev/vdc1 을 줘야 하고, xfs_repair 에도 -l 로 알려야 한다. 로그 장치를 잃으면 마운트하지 못한다''',
})

if __name__ == '__main__':
    preview(b)
