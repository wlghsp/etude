import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1049: 스토리지 단원 21 실습 — GPT 실습 1037 바로 뒤에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 스토리지 실습 비율 28.5%(기준 29%). 진짜 명령 실습 우선.
# 오래된 서버의 MBR(dos) 디스크를 sfdisk 로 다룬다(util-linux 2.37, 2026-12-04 컨테이너에서 확인): 확장·논리 파티션 읽기, 부팅 표시 옮기기,
#   지워진 55AA 서명 되살리기, 파티션 위치를 그대로 둔 채 GPT 로 바꾸기, 커널 로그의 섹터가 어느 파티션 몇 번째 섹터인지, 2TiB 넘는 디스크.
# 비교한 세트: 1037(GPT 스크립트·정렬·덤프로 되살리기·늘리기·식별자·종류), 1017(섹터 계산), 1044(blkid -O), 1048(XFS 안 섹터 → 파일).
# 새 각도: MBR 의 한계(주 파티션 4개, 32비트 섹터 번호)와 GPT 로 옮기는 법.
# legacy.img(200MiB): 1 ext4 oldboot(부팅 표시), 2 ext4 boot, 3 확장, 5 swap, 6 ext4 data, (무작위로) 7 ext4 logs.

D = "/root/disks"
L = f"{D}/legacy.img"
SETUP = (f"rm -rf {D} /tmp/*.txt /tmp/*.dump /var/tmp/.lab_*; mkdir -p {D} /var/log && cd {D} && truncate -s 200M legacy.img && "
         "n7=$(( $(od -An -N1 -tu1 /dev/urandom) % 2 )); s5=$(( $(od -An -N1 -tu1 /dev/urandom) % 8 * 2048 + 16384 )); "
         "{ printf 'label: dos\\nlabel-id: 0x%08x\\n' $(od -An -N4 -tu4 /dev/urandom); "
         "printf 'start=2048, size=40960, type=83, bootable\\nstart=43008, size=61440, type=83\\nstart=104448, size=300000, type=5\\n'; "
         "printf 'start=106496, size=%s, type=82\\nstart=%s, size=65536, type=83\\n' $s5 $((106496 + s5 + 2048)); "
         "[ $n7 = 1 ] && printf 'start=%s, size=40960, type=83\\n' $((106496 + s5 + 2048 + 65536 + 2048)); } | sfdisk -q legacy.img && "
         "st() { sfdisk -d legacy.img | sed -n \"s/^legacy.img$1 : start= *\\([0-9]*\\),.*/\\1/p\"; }; "
         "mke2fs -q -t ext4 -L oldboot -E offset=$(( $(st 1) * 512 )) legacy.img 20M && mke2fs -q -t ext4 -L boot -E offset=$(( $(st 2) * 512 )) legacy.img 30M && "
         "mke2fs -q -t ext4 -L data -E offset=$(( $(st 6) * 512 )) legacy.img 32M && "
         "{ [ $n7 = 0 ] || mke2fs -q -t ext4 -L logs -E offset=$(( $(st 7) * 512 )) legacy.img 20M; } && "
         f"sfdisk -d {L} > /var/tmp/.lab_dump && seq 5 $((5 + n7 + 1)) > /var/tmp/.lab_logical && "
         "for n in 1 2 6; do echo \"$n $(blkid -p -O $(( $(st $n) * 512 )) -s UUID -o value legacy.img)\"; done > /var/tmp/.lab_fsuuid && "
         # 서명이 지워진 디스크
         "truncate -s 100M old.img && printf 'label: dos\\nstart=2048, size=102400, type=83\\nstart=104448, type=8e\\n' | sfdisk -q old.img && "
         f"sfdisk -d {D}/old.img > /var/tmp/.lab_odump && dd if=/dev/zero of=old.img bs=1 seek=510 count=2 conv=notrunc status=none && "
         # 3TiB 새 디스크(희소)
         "truncate -s 3T big.img && "
         # 커널 로그: legacy.img 가 sdb. 6번 또는 (있으면) 7번 안의 섹터
         "p=6; [ $n7 = 1 ] && [ $(( $(od -An -N1 -tu1 /dev/urandom) % 2 )) = 1 ] && p=7; o=$(( $(od -An -N2 -tu2 /dev/urandom) % 30000 + 100 )); "
         "echo \"$p $o\" > /var/tmp/.lab_where && "
         "printf '[52311.120044] sd 2:0:0:1: [sdb] tag#3 FAILED Result: hostbyte=DID_OK driverbyte=DRIVER_OK\\n[52311.120102] blk_update_request: critical medium error, dev sdb, sector %s op 0x0:(READ)\\n' $(( $(st $p) + o )) > /var/log/kern.log && cd /")

def pstart(img, n):
    return f"$(sfdisk -d {img} 2>/dev/null | sed -n 's/^.*{os.path.basename(img)}{n} : start= *\\([0-9]*\\),.*/\\1/p')"
def line(img, n):
    return f"$(sfdisk -d {img} 2>/dev/null | grep '^{img}{n} :')"

b = SetBuilder(1049, 'sfdisk 로 MBR 디스크 다루기: 확장·논리 파티션 읽기, 부팅 표시 옮기기, 지워진 서명 되살리기, 위치 그대로 GPT 로 바꾸기, 오류 섹터의 파티션 찾기, 2TiB 넘는 디스크',
               '오래된 서버의 MBR(dos) 파티션 테이블을 sfdisk 로 다룹니다. 확장 파티션 안의 논리 파티션을 읽고, 부팅 표시를 옮기고, 지워진 55AA 서명을 되살리고, 파티션 위치를 그대로 둔 채 GPT 로 바꾸고, 커널 로그의 섹터가 어느 파티션의 몇 번째 섹터인지 찾고, 2TiB 넘는 디스크를 나눕니다.',
               'linux', '스토리지', 21, 0, '💽',
               [{"title": "sfdisk(8)", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"}, {"title": "Master boot record (Wikipedia)", "url": "https://en.wikipedia.org/wiki/Master_boot_record"}, {"title": "GUID Partition Table (Wikipedia)", "url": "https://en.wikipedia.org/wiki/GUID_Partition_Table"}], 1049)
b.use_case = '오래된 서버의 MBR 디스크를 손보거나 GPT 로 옮기고, 커널 로그의 오류 섹터가 어느 파티션인지 찾을 때 써요.'

INTRO = (f'`{D}` 의 `.img` 는 오래된 서버에서 떼어 온 디스크 이미지입니다. `sfdisk -d 이미지` 는 파티션 테이블을 스크립트 꼴로 보여 주고, '
         '같은 꼴을 `sfdisk 이미지 < 파일` 로 다시 쓸 수 있습니다. 섹터는 512 바이트입니다.\n\n')

# 1
b.nt('확장 파티션 안의 논리 파티션',
     INTRO + '`legacy.img` 는 MBR 디스크입니다. **확장(extended) 파티션** 번호와 그 안의 **논리 파티션** 번호들을 찾아, 확장 파티션 번호를 첫 줄에, 논리 파티션 번호를 다음 줄부터 하나씩 `/tmp/logical.txt` 에 쓰세요.',
     'sfdisk -d 나 sfdisk -l 에서 type=5(Extended)가 확장 파티션입니다. MBR 의 논리 파티션 번호는 5 부터 매깁니다.',
     f"sfdisk -l {L}\nsfdisk -d {L} | sed -n 's/^.*legacy.img\\([0-9]*\\) :.*type=5$/\\1/p' > /tmp/logical.txt\nsfdisk -d {L} | sed -n 's/^.*legacy.img\\([0-9]*\\) :.*/\\1/p' | awk '$1 >= 5' >> /tmp/logical.txt\ncat /tmp/logical.txt\n\n"
     "# MBR 에는 파티션 칸이 4개뿐이라 더 나누려면 한 칸을 확장 파티션으로 잡고 그 안에 논리 파티션을 사슬(EBR)로 잇는다. 확장 파티션 자체에는 파일시스템이 없다",
     SETUP,
     [chk('확장 파티션과 논리 파티션 번호를 적었다', '[ "$(grep . /tmp/logical.txt 2>/dev/null | tr -d " \\t")" = "$( (echo 3; cat /var/tmp/.lab_logical) )" ]')])

# 2
b.nt('부팅 표시 옮기기',
     INTRO + f'`legacy.img` 의 부팅 파티션을 1번(oldboot)에서 2번(boot)으로 바꾸려 합니다. MBR 의 **부팅 표시(bootable)** 가 2번에만 있게 하세요. 파티션 위치와 다른 내용은 바꾸지 마세요.',
     'sfdisk --activate 이미지 번호 는 그 파티션에만 부팅 표시를 남깁니다. 결과는 sfdisk -l 의 Boot 칸(*)에서 봅니다.',
     f"sfdisk --activate {L} 2\nsfdisk -l {L}\n\n# 부팅 표시는 BIOS 의 MBR 부트 코드가 어느 파티션을 부팅할지 고르는 표시다. GRUB 처럼 자기 부트 코드를 쓰면 보지 않기도 한다. UEFI·GPT 에서는 쓰지 않는다",
     SETUP,
     [chk('2번에만 부팅 표시가 있다', f"[ \"$(sfdisk -d {L} 2>/dev/null | grep -c bootable)\" = 1 ] && sfdisk -d {L} | grep '^{L}2 :' | grep -q bootable"),
      chk('파티션 위치는 그대로다', f"[ \"$(sfdisk -d {L} 2>/dev/null | grep '^{L}' | sed 's/, bootable//')\" = \"$(grep '^{L}' /var/tmp/.lab_dump | sed 's/, bootable//')\" ]")])

# 3
b.nt('지워진 서명 되살리기',
     INTRO + f'`old.img` 를 붙였더니 파티션이 하나도 보이지 않습니다. MBR 의 끝 두 바이트(**부트 서명**)가 지워졌기 때문입니다. 파티션 테이블은 그대로 둔 채 서명만 되살려 파티션 2개가 다시 보이게 하세요.',
     'MBR 은 첫 섹터 512 바이트이고 510·511 바이트에 55 AA 가 있어야 합니다. od -A n -t x1 -j 510 -N 2 로 보고, printf 의 8진수(\\125\\252)를 dd seek=510 conv=notrunc 로 씁니다.',
     f"od -A n -t x1 -j 510 -N 2 {D}/old.img\nprintf '\\125\\252' | dd of={D}/old.img bs=1 seek=510 conv=notrunc\nsfdisk -d {D}/old.img\n\n"
     "# conv=notrunc 를 빼면 dd 가 파일을 512 바이트에서 잘라 버린다. 서명만 지워졌다면 446~509 바이트의 파티션 항목은 그대로라 되살아난다",
     SETUP,
     [chk('파티션 테이블이 원래대로 보인다', f'[ "$(sfdisk -d {D}/old.img 2>/dev/null)" = "$(cat /var/tmp/.lab_odump)" ]'),
      chk('디스크 크기는 그대로다', f'[ $(stat -c %s {D}/old.img) = 104857600 ]')])

# 4
b.nt('위치 그대로 GPT 로 바꾸기',
     INTRO + f'`legacy.img` 를 GPT 로 바꾸려 합니다. 데이터를 옮기지 않도록 **확장 파티션을 뺀 모든 파티션의 번호·시작·크기를 그대로** 두고, 종류는 리눅스 파일시스템(L)과 스왑(S)으로 맞추세요(부팅 표시는 GPT 에 없습니다). 다 하면 파일시스템이 그대로 보여야 합니다.',
     'sfdisk -d 로 뜬 덤프에서 label: dos 를 gpt 로 바꾸고, label-id 줄과 type=5 줄과 bootable 을 지우고, type=83 은 L, 82 는 S 로 바꿔 sfdisk 로 다시 씁니다.',
     f"sfdisk -d {L} > /tmp/mbr.dump\nsed -e 's/label: dos/label: gpt/' -e '/^label-id/d' -e '/type=5$/d' -e 's/, bootable//' -e 's/type=83/type=L/' -e 's/type=82/type=S/' /tmp/mbr.dump > /tmp/gpt.dump\nsfdisk {L} < /tmp/gpt.dump\nsfdisk -d {L}\n\n"
     "# GPT 는 디스크 앞(1~33 섹터)과 끝 33 섹터를 쓴다. 첫 파티션이 2048 에서 시작하고 끝에 빈 곳이 있어야 바로 바꿀 수 있다. 실제로는 /tmp/mbr.dump 를 보관해 두고, BIOS 로 부팅하는 디스크라면 GRUB 용 BIOS boot 파티션도 필요하다",
     SETUP,
     [chk('GPT 이고 확장 파티션이 없다', f"sfdisk -d {L} 2>/dev/null | grep -q '^label: gpt' && ! sfdisk -d {L} | grep -q '^{L}3 :'"),
      chk('파티션 번호·시작·크기가 그대로다', f"[ \"$(sfdisk -d {L} 2>/dev/null | grep '^{L}' | sed 's/, type=.*//')\" = \"$(grep '^{L}' /var/tmp/.lab_dump | grep -v 'type=5$' | sed 's/, type=.*//')\" ]"),
      chk('종류가 맞다', f"[ \"$(sfdisk -d {L} 2>/dev/null | grep -c 'type=0657FD6D-A4AB-43C4-84E5-0933C84B4F4F')\" = 1 ] && sfdisk -d {L} | grep '^{L}5 :' | grep -q 0657FD6D && [ \"$(sfdisk -d {L} | grep -c 'type=0FC63DAF-8483-4772-8E79-3D69D8477DE4')\" = \"$(grep -c 'type=83' /var/tmp/.lab_dump)\" ]"),
      chk('파일시스템이 그대로 보인다', ' && '.join(f"[ \"$(blkid -p -O $(( {pstart(L, n)} * 512 )) -s UUID -o value {L} 2>/dev/null)\" = \"$(awk '$1 == {n} {{print $2}}' /var/tmp/.lab_fsuuid)\" ]" for n in (1, 2, 6)))])

# 5
b.nt('오류 섹터는 어느 파티션인가',
     INTRO + '`/var/log/kern.log` 에 이 디스크(sdb = legacy.img)의 읽기 오류가 찍혔습니다. 오류 섹터가 **몇 번 파티션**의, 그 파티션 안에서 **몇 번째 섹터**(파티션 시작이 0)인지 `번호 섹터` 꼴로 `/tmp/where.txt` 에 쓰세요.',
     '로그의 sector 는 디스크 전체 기준입니다. sfdisk -d 의 각 파티션 start ≤ 섹터 < start+size 인 파티션을 찾고(확장 파티션은 논리 파티션을 감싸니 빼고), 섹터 − start 를 구합니다.',
     f"s=$(sed -n 's/.*sector \\([0-9]*\\).*/\\1/p' /var/log/kern.log)\nsfdisk -d {L} | grep -v 'type=5$' | sed -n 's/^.*legacy.img\\([0-9]*\\) : start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2 \\3/p' |\n  awk -v s=$s '$2 <= s && s < $2 + $3 {{print $1, s - $2}}' > /tmp/where.txt\ncat /tmp/where.txt\n\n"
     "# 파티션 안 섹터를 알면 그 파일시스템에서 어느 파일인지 찾을 수 있다(ext4 는 debugfs icheck·ncheck, XFS 는 xfs_db blockuse). 확장 파티션도 범위에 걸리니 꼭 뺀다",
     SETUP,
     [chk('파티션 번호와 파티션 안 섹터를 적었다', '[ "$(tr -s " \\t" " " < /tmp/where.txt 2>/dev/null | sed "s/^ //; s/ $//" | head -1)" = "$(cat /var/tmp/.lab_where)" ] && [ $(grep -c . /tmp/where.txt) = 1 ]')])

# 6
b.nt('2TiB 넘는 디스크 나누기',
     INTRO + f'새로 붙인 `big.img`(3TiB, 비어 있음)를 **디스크 전체를 쓰는 파티션 하나**(리눅스 파일시스템)로 나누세요. 끝에 버려지는 공간이 없어야 합니다.',
     '먼저 MBR(label: dos)로 해 보고 sfdisk 가 무엇이라 하는지, 파티션 크기가 얼마로 잡히는지 보세요. 크기를 주지 않으면 남은 공간을 다 씁니다.',
     f"printf 'label: gpt\\ntype=L\\n' | sfdisk {D}/big.img\nsfdisk -d {D}/big.img\n\n"
     "# MBR 은 시작 섹터와 섹터 수를 32비트로 적어 512 바이트 섹터에서 2TiB(2^32 섹터)까지만 쓴다. dos 로 나누면 경고와 함께 2TiB 에서 잘린다",
     SETUP,
     [chk('GPT 로 파티션 하나를 만들었다', f"sfdisk -d {D}/big.img 2>/dev/null | grep -q '^label: gpt' && [ $(sfdisk -d {D}/big.img | grep -c '^{D}/big.img[0-9]* :') = 1 ] && sfdisk -d {D}/big.img | grep -q 'type=0FC63DAF-8483-4772-8E79-3D69D8477DE4'"),
      chk('디스크 끝까지 쓴다', f"l=$(sfdisk -d {D}/big.img 2>/dev/null | sed -n 's/^last-lba: //p'); set -- $(sfdisk -d {D}/big.img 2>/dev/null | sed -n 's/^.*big.img1 : start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2/p'); [ -n \"$2\" ] && [ $(( $1 + $2 - 1 )) -ge $(( l - 2048 )) ] && [ $(( $1 + $2 )) -gt 4294967296 ]")])

b.choice('MBR 의 2TiB 한계',
         '512 바이트 섹터 디스크에서 MBR 파티션 테이블로는 2TiB 넘는 공간을 쓸 수 없습니다. 왜일까요?',
         '파티션 항목에 시작과 크기를 무엇으로 적는지 떠올려 보세요.',
         ['섹터 위치와 개수를 32비트로 적어서', '파티션을 4개까지만 만들 수 있어서', 'BIOS 가 2TiB 까지만 읽어서', '확장 파티션 안에서만 커질 수 있어서'], 0,
         'MBR 파티션 항목은 시작 LBA 와 섹터 수를 각각 32비트로 적습니다. 2^32 × 512 바이트 = 2TiB 가 한계입니다. GPT 는 64비트로 적어 이 한계가 없습니다. 주 파티션 4개는 칸 수의 한계라 별개입니다.')

b.fill('부팅 표시 고치기',
       'MBR 디스크에서 2번 파티션에만 부팅 표시를 남기려 합니다. 빈칸을 고르세요.',
       '부팅 표시를 영어로 무엇이라 하는지 떠올려 보세요.',
       "sfdisk {0} legacy.img 2",
       ['--activate', '--disk-id', '--part-type', '--delete'], [0],
       '`--activate`(-A) 는 적은 파티션에만 부팅 표시를 남깁니다. `--disk-id` 는 디스크 식별자, `--part-type` 은 파티션 종류를 바꾸고, `--delete` 는 파티션을 지웁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# Type 이 Extended 인 것이 확장 파티션이고, 번호가 5 이상인 것이 논리 파티션이다
sfdisk -l /root/disks/legacy.img

printf '%s\\n' 3 5 6 > /tmp/logical.txt

# MBR 에는 파티션 칸이 4개뿐이라 더 나누려면 한 칸을 확장 파티션으로 잡고 그 안에 논리 파티션을 사슬(EBR)로 잇는다. 확장 파티션 자체에는 파일시스템이 없다''',
    5: EX + '''# 오류 섹터와 파티션의 start, size 를 본다
grep sector /var/log/kern.log
sfdisk -d /root/disks/legacy.img

# 시작이 126976 인 6번 안이라면 파티션 안 위치는 이렇게 구한다. type=5 인 확장 파티션은 빼고 본다
echo $((132487 - 126976))

echo 6 5511 > /tmp/where.txt

# 파티션 안 섹터를 알면 그 파일시스템에서 어느 파일인지 찾을 수 있다(ext4 는 debugfs icheck·ncheck, XFS 는 xfs_db blockuse). 확장 파티션도 범위에 걸리니 꼭 뺀다''',
})

if __name__ == '__main__':
    preview(b)
