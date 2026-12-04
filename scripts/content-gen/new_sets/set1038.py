import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1038: 스토리지 단원 70 실습 — xfs_repair 퀴즈 455 바로 뒤에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 스토리지 실습 비율 24%(기준 29%). Jiho 가 2026-12-04 etude-linux 이미지에
#   xfsprogs(5.13)를 더하는 것을 승인해(진행) 진짜 mkfs.xfs·xfs_db·xfs_admin·xfs_repair 로 이미지 파일의 XFS 를 다룬다.
#   마운트 권한이 없어 xfs_growfs 처럼 마운트가 필요한 일은 다루지 않는다. 이미지는 truncate 로 만든 희소 파일이다.
# 비교한 세트: 454·455·456(XFS 퀴즈), 1017(xfs_info 출력 읽기), 1005·1022·1024(ext 파일시스템 실습).
# 새 각도: 옵션을 정해 만들기, ftype=0(오버레이 파일시스템이 못 쓰는 옛 형식) 찾기, 복제 이미지 UUID 바꾸기, 고치지 않고 점검해 종료 코드 읽기,
#   실제로 고치기, 슈퍼블록에서 크기 계산.
# 손상: broken.img 의 루트 디렉터리 inode(128) 모드를 xfs_db -x 로 0 으로 바꾼다. xfs_repair -n 은 1 로 끝나고, xfs_repair 가 고친다.

X = "/root/xfs"
SETUP = (f"rm -rf {X} /tmp/*.txt /var/tmp/.lab_*; mkdir -p {X} && cd {X} && "
         "truncate -s 1G new.img && "
         # ftype 확인용 a~d: 무작위 1~2 개는 옛 v4 형식(ftype=0)
         "m=$(( $(od -An -N1 -tu1 /dev/urandom) % 6 )); : > /var/tmp/.lab_ft0; i=0; "
         "for f in a b c d; do truncate -s 320M $f.img; "
         "  case $m$i in 00|01|11|12|22|23|33|30|42|50|53) mkfs.xfs -q -m crc=0 -n ftype=0 $f.img; echo $f.img >> /var/tmp/.lab_ft0 ;; *) mkfs.xfs -q $f.img ;; esac; i=$((i+1)); done; "
         # 복제 이미지
         "truncate -s 320M data.img && mkfs.xfs -q -L data data.img && cp --sparse=always data.img clone.img && "
         "xfs_admin -u data.img | sed 's/^UUID = //' > /var/tmp/.lab_uuid && "
         # 손상 이미지
         "truncate -s 320M broken.img && mkfs.xfs -q -L keepme broken.img && xfs_admin -u broken.img | sed 's/^UUID = //' > /var/tmp/.lab_buuid && xfs_db -x -c 'inode 128' -c 'write core.mode 0' broken.img >/dev/null && "
         # 크기 계산용: 크기를 무작위로
         "truncate -s 1G size.img && mkfs.xfs -q -b size=4096 -d size=$(( $(od -An -N1 -tu1 /dev/urandom) % 64 * 8 + 400 ))m size.img && cd /")

def sb(img, field):
    return f"$(xfs_db -r -c 'sb 0' -c 'p {field}' {X}/{img} 2>/dev/null | sed 's/^{field} = //')"

b = SetBuilder(1038, 'xfsprogs 로 XFS 이미지 다루기: 옵션 정해 만들기, ftype=0 찾기, 복제 이미지 UUID 바꾸기, 고치지 않고 점검하기, 고치기, 슈퍼블록으로 크기 계산',
               '진짜 mkfs.xfs·xfs_db·xfs_admin·xfs_repair 로 디스크 이미지 파일의 XFS 를 다룹니다. 할당 그룹 수와 레이블을 정해 만들고, 오버레이 파일시스템이 쓰지 못하는 ftype=0 을 찾고, 복제한 이미지의 UUID 를 바꾸고, 고치지 않고 점검한 뒤 고치고, 슈퍼블록에서 크기를 계산합니다. 마운트 권한이 없어 마운트가 필요한 일은 빼었습니다.',
               'linux', '스토리지', 70, 0, '🗂️',
               [{"title": "mkfs.xfs(8)", "url": "https://man7.org/linux/man-pages/man8/mkfs.xfs.8.html"}, {"title": "xfs_repair(8)", "url": "https://man7.org/linux/man-pages/man8/xfs_repair.8.html"}, {"title": "xfs_admin(8)", "url": "https://man7.org/linux/man-pages/man8/xfs_admin.8.html"}, {"title": "xfs_db(8)", "url": "https://man7.org/linux/man-pages/man8/xfs_db.8.html"}, {"title": "Docker: OverlayFS 와 XFS 의 d_type", "url": "https://docs.docker.com/engine/storage/drivers/overlayfs-driver/"}], 1038)
b.use_case = 'XFS 디스크를 새로 만들거나 복제했거나 점검·복구해야 할 때, 마운트하지 않고 xfsprogs 로 확인하고 고칠 수 있어요.'

INTRO = (f'`{X}` 의 `.img` 파일은 XFS 디스크 이미지입니다(마운트하지 않은 상태). '
         '`xfs_info 파일` 은 형식 정보를, `xfs_db -r -c "sb 0" -c "p 항목" 파일` 은 슈퍼블록 값을 읽기만 해서 보여 줍니다.\n\n')

# 1
b.nt('옵션을 정해 XFS 만들기',
     INTRO + f'`new.img`(1GiB, 비어 있음)에 XFS 를 만드세요. 레이블은 `logs`, **할당 그룹(AG) 은 8 개**, 블록 크기는 **2048 바이트**(기본값 4096 이 아님)입니다.',
     'mkfs.xfs 의 -L 은 레이블, -d agcount=N 은 할당 그룹 수, -b size= 는 블록 크기입니다. 만든 뒤 xfs_info 로 확인하세요.',
     f"mkfs.xfs -L logs -d agcount=8 -b size=2048 {X}/new.img\nxfs_info {X}/new.img\n\n# AG 는 서로 따로 잠기는 구역이라 여러 스레드가 동시에 쓰기 좋다. 너무 적으면 동시 쓰기가 막히고 너무 많으면 디스크가 꽉 찰 때 느려진다. mkfs.xfs 는 기본으로 장치 크기와 RAID 정보를 보고 정한다",
     SETUP,
     [chk('XFS 이고 레이블이 logs 다', f'xfs_admin -l {X}/new.img 2>/dev/null | grep -qx \'label = "logs"\''),
      chk('AG 가 8 개, 블록 크기가 2048 이다', f'[ "{sb("new.img", "agcount")}" = 8 ] && [ "{sb("new.img", "blocksize")}" = 2048 ]')])

# 2
b.nt('ftype=0 인 XFS 찾기',
     INTRO + f'`a.img` ~ `d.img` 가운데 **디렉터리 항목에 파일 종류(ftype)를 적지 않는** 옛 형식(ftype=0)의 XFS 를 찾아, 파일 이름(`a.img` 처럼)을 이름순으로 한 줄에 하나씩 `/tmp/ftype0.txt` 에 쓰세요. '
     'Docker 의 overlay2 는 이런 XFS 위에서 동작하지 않습니다.',
     'xfs_info 의 naming 줄에 ftype= 값이 나옵니다.',
     f"for f in {X}/[a-d].img; do echo \"$(basename $f) $(xfs_info $f | grep -o 'ftype=[01]')\"; done\nfor f in {X}/[a-d].img; do xfs_info $f | grep -q 'ftype=0' && basename $f; done > /tmp/ftype0.txt\ncat /tmp/ftype0.txt\n\n# 옛 v4 형식(crc=0)에서만 ftype=0 이 가능하다. 지금 mkfs.xfs 의 기본(v5, crc=1)은 늘 ftype=1 이다. ftype 은 만든 뒤 바꿀 수 없어 새로 만들고 데이터를 옮겨야 한다",
     SETUP,
     [chk('ftype=0 인 이미지를 모두, 그것만 적었다', '[ -s /tmp/ftype0.txt ] && [ "$(sed \'s:.*/::\' /tmp/ftype0.txt | grep -v "^$" | sort)" = "$(sort /var/tmp/.lab_ft0)" ]')])

# 3
b.nt('복제한 이미지의 UUID 바꾸기',
     INTRO + '`clone.img` 는 `data.img` 를 그대로 복사해 **파일시스템 UUID 가 같습니다**. XFS 는 이미 마운트된 것과 UUID 가 같은 파일시스템을 마운트하지 않습니다. clone.img 에 **새 무작위 UUID** 를 주세요. 레이블은 그대로 두고, data.img 는 건드리지 마세요.',
     '`xfs_admin -u` 는 UUID 를 보여 주고, `-U` 는 바꿉니다. -U 에 값을 직접 줄 수도 있고 무작위로 만들라는 낱말을 줄 수도 있습니다.',
     f"xfs_admin -u {X}/data.img {X}/clone.img\nxfs_admin -U generate {X}/clone.img\nxfs_admin -u -l {X}/clone.img\n\n# 급할 때는 mount -o nouuid 로 한 번 붙일 수 있지만 영구 해결은 UUID 를 바꾸는 것이다. ext4 는 tune2fs -U random 이 같은 일을 한다. fstab 이 UUID= 로 이 디스크를 찾는다면 fstab 도 고친다",
     SETUP,
     [chk('clone.img 의 UUID 가 data.img 와 다르다', f'u=$(xfs_admin -u {X}/clone.img 2>/dev/null | sed "s/^UUID = //"); [ -n "$u" ] && [ "$u" != "$(cat /var/tmp/.lab_uuid)" ] && [ "$u" != 00000000-0000-0000-0000-000000000000 ] && echo "$u" | grep -qx "[0-9a-f-]\\{{36\\}}"'),
      chk('clone.img 의 레이블은 그대로 data 다', f'xfs_admin -l {X}/clone.img 2>/dev/null | grep -qx \'label = "data"\''),
      chk('data.img 의 UUID 는 그대로다', f'[ "$(xfs_admin -u {X}/data.img 2>/dev/null | sed "s/^UUID = //")" = "$(cat /var/tmp/.lab_uuid)" ]')])

# 4
b.nt('고치지 않고 점검하기',
     INTRO + '`broken.img` 가 의심스럽습니다. 고치기 전에 **아무것도 바꾸지 않고** 점검만 해 보고, 점검 명령의 **종료 코드**를 `/tmp/rc.txt` 에 쓰세요. 이미지는 바꾸면 안 됩니다.',
     '`xfs_repair -n` 은 고치지 않고 무엇을 고칠지만 보여 줍니다(no modify). 종료 코드는 명령 바로 뒤에 `$?` 로 읽습니다.',
     f"xfs_repair -n {X}/broken.img\necho $? > /tmp/rc.txt\ncat /tmp/rc.txt\n\n# -n 의 종료 코드 1 은 \"손상이 있다\", 0 은 \"깨끗하다\" 이다. 운영 중에는 먼저 -n 으로 범위를 보고, 이미지나 스냅샷을 떠 둔 뒤 고친다. 로그가 더러우면 xfs_repair 가 거부하는데, 마운트했다 내려 로그를 먼저 비우고 -L(로그 지우기)은 마지막 수단으로 쓴다",
     SETUP,
     [chk('종료 코드를 바르게 적었다', '[ "$(tr -d " \\n" < /tmp/rc.txt 2>/dev/null)" = 1 ]'),
      chk('broken.img 는 바뀌지 않았다', f'[ "$(xfs_db -r -c \'inode 128\' -c \'p core.mode\' {X}/broken.img 2>/dev/null)" = "core.mode = 0" ]')])

# 5
b.nt('손상된 XFS 고치기',
     INTRO + '`broken.img` 의 루트 디렉터리 inode 가 깨졌습니다. **xfs_repair 로 고쳐** 다시 점검했을 때 깨끗하게 만드세요. 새로 만들면(mkfs) 데이터를 모두 잃으니 안 됩니다.',
     '-n 없이 xfs_repair 를 돌리면 실제로 고칩니다. 고친 뒤 -n 으로 다시 점검해 종료 코드가 0 인지 보세요.',
     f"xfs_repair -n {X}/broken.img; echo $?\nxfs_repair {X}/broken.img\nxfs_repair -n {X}/broken.img; echo $?\n\n# xfs_repair 는 마운트한 파일시스템에는 돌리지 않는다. 루트 inode 를 다시 만들면 거기 있던 항목은 lost+found 로 간다",
     SETUP,
     [chk('다시 점검하면 깨끗하다', f'xfs_repair -n {X}/broken.img >/dev/null 2>&1'),
      chk('다시 만들지 않고 고쳤다(UUID·레이블이 그대로다)', f'[ "$(xfs_admin -u {X}/broken.img 2>/dev/null | sed "s/^UUID = //")" = "$(cat /var/tmp/.lab_buuid)" ] && xfs_admin -l {X}/broken.img 2>/dev/null | grep -qx \'label = "keepme"\''),
      chk('루트 디렉터리 inode 가 디렉터리로 돌아왔다', f'xfs_db -r -c \'inode 128\' -c \'p core.mode\' {X}/broken.img 2>/dev/null | grep -q "^core.mode = 04"')])

# 6
b.nt('슈퍼블록으로 크기 계산하기',
     INTRO + '`size.img` 의 XFS 가 담을 수 있는 **데이터 영역 크기(바이트)** 를 슈퍼블록에서 계산해 `/tmp/size.txt` 에 숫자만 쓰세요. 데이터 영역 크기는 **데이터 블록 수 × 블록 크기** 입니다. 이 이미지는 파일 뒤쪽을 비워 두고 앞부분에만 XFS 를 만들어, 파일 크기와 다릅니다.',
     '슈퍼블록의 dblocks 가 데이터 블록 수, blocksize 가 블록 크기입니다. xfs_db -r 의 -c 를 여러 번 주면 차례로 실행합니다.',
     f"xfs_db -r -c 'sb 0' -c 'p dblocks blocksize' {X}/size.img\nset -- $(xfs_db -r -c 'sb 0' -c 'p dblocks blocksize' {X}/size.img | awk '{{print $3}}')\necho $(( $1 * $2 )) > /tmp/size.txt\ncat /tmp/size.txt\n\n# xfs_info 의 data 줄(bsize·blocks)도 같은 값이다. 여기서 로그와 메타데이터가 쓰는 만큼을 빼면 df 가 보여 주는 크기가 된다. fdblocks 는 남은 블록 수다",
     SETUP,
     [chk('크기를 바르게 계산했다', f'[ "$(tr -d " \\n" < /tmp/size.txt 2>/dev/null)" = "$(( {sb("size.img", "dblocks")} * {sb("size.img", "blocksize")} ))" ]')])

b.choice('XFS 를 줄이려면',
         '500G XFS 를 300G 로 줄여 남는 공간을 다른 LV 에 주려 합니다. 어떻게 해야 할까요?',
         'XFS 의 크기 조정 도구가 어느 방향만 지원하는지 떠올려 보세요.',
         ['줄일 수 없다. 새로 만들어 데이터를 옮긴다', 'xfs_growfs -D 로 블록 수를 줄인다', 'lvreduce 만 하면 파일시스템이 따라 준다', '마운트를 내리고 xfs_repair 로 줄인다'], 0,
         'XFS 는 늘리기(xfs_growfs)만 지원하고 줄이기는 지원하지 않습니다. 작은 볼륨을 새로 만들고 xfsdump/xfsrestore 나 복사로 옮겨야 합니다. 파일시스템을 줄이지 않고 lvreduce 를 하면 끝부분 데이터가 사라집니다. ext4 는 마운트를 내린 뒤 resize2fs 로 줄일 수 있습니다.')

b.fill('무작위 UUID 주기',
       '복제한 XFS 이미지의 UUID 를 새 무작위 값으로 바꾸려 합니다. 빈칸을 고르세요.',
       'xfs_admin 의 -U 에 줄 수 있는 낱말 가운데 새로 만들라는 뜻입니다.',
       "xfs_admin -U {0} clone.img",
       ['generate', 'random', 'new', 'nil'], [0],
       '`generate` 는 새 무작위 UUID 를 만들고, `nil` 은 UUID 를 비우고, `restore` 는 메타데이터 UUID 로 되돌립니다. tune2fs 는 `random` 을 쓰지만 xfs_admin 은 `generate` 입니다.')

if __name__ == '__main__':
    preview(b)
