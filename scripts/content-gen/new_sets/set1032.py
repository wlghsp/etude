import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1032: 가상화 단원 72 실습 — qemu-img 백킹 체인 퀴즈 460 바로 뒤, libvirt 이벤트 퀴즈 461 앞에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 가상화 실습 비율 23%(기준 29%)이고 진짜 명령 실습이 하나도 없다.
# 만들 때 샌드박스 linux 에는 qemu-img 가 없었다(지금 이미지에는 있다). 대신 진짜 qcow2 파일(클라우드 컨테이너에서 qemu-img 8.2 로 만든 것, tar.gz 를 base64 로 담음)의
#   머리말을 od·dd 로 직접 읽는다. qcow2 머리말: 0 magic 'QFI\xfb', 4 version(4바이트), 8 backing_file_offset(8), 16 backing_file_size(4),
#   20 cluster_bits(4), 24 size(8). 모두 big-endian. 2026-12-04 확인: od 8.32 는 --endian=big 을 지원하고, 백킹 이름은 0x210(528)에 있다.
# 비교한 세트: 459·460(qemu-img 퀴즈), 584·604(qemu-img info 샘플 출력 읽기).
# 새 각도: 이름이 아니라 내용(magic)으로 형식 가리기, big-endian 숫자 읽기, 체인 따라가기, 끊긴 체인 찾기, 백킹 이름을 같은 길이로
#   고쳐 쓰기(qemu-img rebase -u 가 하는 일).

IMGS = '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'
V = "/var/lib/libvirt/images"
# base 크기는 10·20·40·80GiB 중 하나. old-disk.qcow2 는 이름만 qcow2 인 raw(ext4) 이미지
SETUP = (f"rm -rf {V} /tmp/*.txt /var/tmp/.lab_*; mkdir -p {V}; cd {V} && echo {IMGS} | base64 -d | tar xzf - && "
         "set -- 10 20 40 80; shift $(( $(od -An -N1 -tu1 /dev/urandom) % 4 )); mv base$1.qcow2 web-base.qcow2; rm -f base*.qcow2; "
         "truncate -s 64M old-disk.qcow2; mke2fs -q -t ext4 old-disk.qcow2; truncate -s 2G db.raw; "
         f"cp db-old.qcow2 /var/tmp/.lab_orig")

b = SetBuilder(1032, 'qemu-img 없이 qcow2 머리말 읽기: 내용으로 형식 가리기, 가상 크기, 백킹 체인 따라가기, 끊긴 체인 찾기, 백킹 이름 고쳐 쓰기',
               'VM 디스크 이미지가 qcow2 인지, 크기가 얼마인지, 어느 파일 위에 쌓였는지는 모두 파일 맨 앞 머리말에 들어 있습니다. 진짜 qcow2 파일의 머리말을 od·dd 로 직접 읽고 고칩니다. qemu-img info 와 rebase -u 가 속에서 하는 일을 손으로 해 봅니다.',
               'linux', '가상화', 72, 0, '💿',
               [{"title": "QEMU: qcow2 이미지 형식(머리말 구조)", "url": "https://www.qemu.org/docs/master/interop/qcow2.html"}, {"title": "od(1)", "url": "https://man7.org/linux/man-pages/man1/od.1.html"}, {"title": "qemu-img", "url": "https://www.qemu.org/docs/master/tools/qemu-img.html"}], 1032)
b.use_case = 'VM 이 디스크를 못 읽거나 스냅샷 체인이 끊겼을 때, 이미지 머리말로 형식·크기·백킹 파일을 확인하고 끊긴 체인을 이을 수 있어요.'

INTRO = (f'`{V}` 에 VM 디스크 이미지가 모여 있습니다. 파일 이름만 보고 짐작하지 말고 머리말을 읽어 확인하세요. qcow2 파일의 머리말은 이렇게 생겼습니다(위치는 바이트, 숫자는 모두 **big-endian**).\n\n'
         '| 위치 | 길이 | 내용 |\n|---|---|---|\n| 0 | 4 | magic: `Q` `F` `I` 그리고 0xfb |\n| 4 | 4 | 버전 |\n| 8 | 8 | 백킹 파일 이름이 있는 위치(없으면 0) |\n| 16 | 4 | 백킹 파일 이름 길이 |\n| 24 | 8 | 가상 크기(바이트) |\n\n')

# 1
b.nt('이름이 아니라 내용으로 qcow2 가리기',
     INTRO + f'파일 이름의 확장자는 믿을 수 없습니다. `{V}` 의 파일 가운데 **내용이 qcow2 인** 파일의 이름(경로 없이)을 이름순으로 한 줄에 하나씩 `/tmp/qcow2.txt` 에 쓰세요.',
     '파일 앞 4바이트를 od -c 나 head -c 4 로 보세요. magic 이 QFI 와 0xfb 인 것만 qcow2 입니다.',
     f"cd {V}\nfor f in *; do printf '%s ' $f; head -c 4 $f | od -An -tx1; done\nfor f in *; do [ \"$(head -c 4 $f | od -An -tx1 | tr -d ' ')\" = 514649fb ] && echo $f; done > /tmp/qcow2.txt\ncat /tmp/qcow2.txt\n\n# old-disk.qcow2 는 이름만 qcow2 인 raw 이미지다. libvirt 에 형식을 잘못 알려 주면 VM 이 디스크를 못 읽거나, 반대로 raw 를 qcow2 로 착각하면 데이터가 깨질 수 있다. qemu-img info 도 내용을 보고 판단한다",
     SETUP,
     [chk('qcow2 파일을 모두, 그것만 적었다', f'[ "$(grep -v "^$" /tmp/qcow2.txt 2>/dev/null | xargs -n1 basename)" = "$(cd {V} && for f in *; do [ "$(head -c 4 $f | od -An -tx1 | tr -d " ")" = 514649fb ] && echo $f; done)" ]')])

# 2
b.nt('가상 크기 읽기',
     INTRO + f'`{V}/web-base.qcow2` 의 **가상 크기**(게스트가 보는 디스크 크기)를 GiB 단위 정수로 `/tmp/size.txt` 에 쓰세요. 파일 크기(ls -l)는 실제로 쓴 만큼만이라 가상 크기와 다릅니다.',
     '위치 24 에서 8바이트를 부호 없는 정수로 읽습니다. od 는 기본으로 이 컴퓨터의 바이트 순서(little-endian)로 읽으니 --endian=big 이 필요합니다. 1GiB 는 1073741824 바이트입니다.',
     f"ls -l {V}/web-base.qcow2\nod -An -tu8 -j 24 -N 8 {V}/web-base.qcow2               # 엉뚱한 수(바이트 순서가 뒤집힘)\nb=$(od -An -tu8 --endian=big -j 24 -N 8 {V}/web-base.qcow2 | tr -d ' ')\necho $(( b / 1073741824 )) > /tmp/size.txt\ncat /tmp/size.txt\n\n# qemu-img info 의 virtual size 가 이 값이다. 디스크 파일 크기(disk size)는 실제로 쓴 클러스터만큼만 늘어난다",
     SETUP,
     [chk('가상 크기가 맞다', f'[ "$(tr -d " \\n" < /tmp/size.txt 2>/dev/null)" = "$(( $(od -An -tu8 --endian=big -j 24 -N 8 {V}/web-base.qcow2 | tr -d " ") / 1073741824 ))" ]')])

# 3
b.nt('백킹 체인 따라가기',
     INTRO + f'`{V}/web-snap2.qcow2` 는 스냅샷 위에 또 스냅샷을 쌓은 이미지입니다. 이 파일부터 시작해 백킹 파일을 따라 내려가며, 만나는 파일 이름을 위에서 아래 순서로(`web-snap2.qcow2` 가 첫 줄, 백킹 파일이 없는 맨 아래가 마지막 줄) `/tmp/chain.txt` 에 쓰세요.',
     '위치 8 에서 8바이트(이름 위치), 위치 16 에서 4바이트(이름 길이)를 big-endian 으로 읽고, dd 의 skip·count 를 1바이트 단위(bs=1)로 써서 이름을 꺼냅니다. 이름 위치가 0 이면 맨 아래입니다.',
     f"cd {V}\nf=web-snap2.qcow2\nwhile [ -n \"$f\" ]; do\n  echo $f\n  off=$(od -An -tu8 --endian=big -j 8 -N 8 $f | tr -d ' ')\n  len=$(od -An -tu4 --endian=big -j 16 -N 4 $f | tr -d ' ')\n  if [ \"$off\" = 0 ]; then f=; else f=$(dd if=$f bs=1 skip=$off count=$len status=none); fi\ndone > /tmp/chain.txt\ncat /tmp/chain.txt\n\n# qemu-img info --backing-chain 이 이 순서로 보여 준다. 체인 가운데 파일 하나만 지워도 그 위의 모든 이미지를 못 쓴다",
     SETUP,
     [chk('체인을 순서대로 적었다', '[ "$(grep -v "^$" /tmp/chain.txt 2>/dev/null | xargs -n1 basename)" = "$(printf "web-snap2.qcow2\\nweb-snap1.qcow2\\nweb-base.qcow2")" ]')])

# 4
b.nt('끊긴 체인 찾기',
     INTRO + f'어떤 VM 이 `Could not open backing file` 로 켜지지 않습니다. `{V}` 의 qcow2 가운데 **백킹 파일이 있어야 하는데 그 파일이 이 디렉터리에 없는** 이미지를 찾아 `이미지이름 찾는백킹파일이름` 형식으로 `/tmp/broken.txt` 에 쓰세요.',
     '앞 문제처럼 qcow2 마다 백킹 이름을 꺼내고, 그 이름의 파일이 있는지 [ -e ] 로 확인하세요. 백킹 이름은 상대 경로라 이 디렉터리 기준입니다.',
     f"cd {V}\nfor f in *; do\n  [ \"$(head -c 4 $f | od -An -tx1 | tr -d ' ')\" = 514649fb ] || continue\n  off=$(od -An -tu8 --endian=big -j 8 -N 8 $f | tr -d ' ')\n  [ \"$off\" = 0 ] && continue\n  len=$(od -An -tu4 --endian=big -j 16 -N 4 $f | tr -d ' ')\n  bf=$(dd if=$f bs=1 skip=$off count=$len status=none)\n  [ -e \"$bf\" ] || echo \"$f $bf\"\ndone > /tmp/broken.txt\ncat /tmp/broken.txt\n\n# 백킹 파일을 옮기거나 이름을 바꾸면 이렇게 된다. 백킹 파일은 이름(경로)으로만 이어져 있다",
     SETUP,
     [chk('끊긴 이미지와 찾는 이름을 적었다', '[ "$(grep -v "^$" /tmp/broken.txt 2>/dev/null | tr -s " ")" = "db-old.qcow2 db-base.qcow2" ]')])

# 5
b.nt('백킹 이름 고쳐 쓰기',
     INTRO + f'`db-old.qcow2` 의 백킹 파일 `db-base.qcow2` 는 누군가 `db-gold.qcow2` 로 이름을 바꿔 둔 것이었습니다(내용은 같습니다). 백킹 파일 이름을 바꾸지 말고, **`db-old.qcow2` 머리말의 백킹 이름만** `db-gold.qcow2` 로 고쳐 체인을 이으세요. 두 이름은 길이가 같아서 이름 부분만 덮어쓰면 됩니다. 그 밖의 바이트는 하나도 바꾸면 안 됩니다.',
     '이름이 있는 위치를 앞 문제처럼 읽은 뒤, printf 로 새 이름을 만들어 dd 의 seek(출력 쪽 건너뛰기)으로 그 위치에 씁니다. 파일이 잘리지 않게 conv=notrunc 를 꼭 붙이세요.',
     f"cd {V}\noff=$(od -An -tu8 --endian=big -j 8 -N 8 db-old.qcow2 | tr -d ' ')\nlen=$(od -An -tu4 --endian=big -j 16 -N 4 db-old.qcow2 | tr -d ' ')\necho $off $len\nprintf 'db-gold.qcow2' | dd of=db-old.qcow2 bs=1 seek=$off conv=notrunc status=none\ndd if=db-old.qcow2 bs=1 skip=$off count=$len status=none; echo\nls -l db-old.qcow2\n\n# qemu-img rebase -u -b db-gold.qcow2 -F qcow2 db-old.qcow2 가 하는 일이다(-u 는 데이터는 건드리지 않고 머리말만 고친다). 이름 길이가 다르면 길이 칸도 함께 고쳐야 해서 손으로는 하지 않는다",
     SETUP,
     [chk('백킹 이름이 db-gold.qcow2 다', f'[ "$(dd if={V}/db-old.qcow2 bs=1 skip=528 count=13 status=none 2>/dev/null)" = db-gold.qcow2 ]'),
      chk('이름 말고는 한 바이트도 바뀌지 않았다', f'[ $(stat -c %s {V}/db-old.qcow2) = $(stat -c %s /var/tmp/.lab_orig) ] && ! cmp -l /var/tmp/.lab_orig {V}/db-old.qcow2 | awk \'$1 < 529 || $1 > 541 {{bad=1}} END{{exit !bad}}\''),
      chk('백킹 파일 이름은 그대로다', f'[ -e {V}/db-gold.qcow2 ] && [ ! -e {V}/db-base.qcow2 ]')])

b.choice('od 로 읽은 가상 크기가 엉뚱할 때',
         '`od -An -tu8 -j 24 -N 8 disk.qcow2` 가 20GiB 디스크인데 83886080(80MiB) 이라는 엉뚱한 값을 냅니다. 무엇이 문제일까요?',
         'qcow2 는 숫자를 어떤 바이트 순서로 저장하는지 떠올려 보세요.',
         ['od 가 big-endian 숫자를 little-endian 으로 읽었다', '가상 크기는 위치 24 가 아니라 0 에서 시작한다', '파일이 손상되어 머리말의 크기 칸이 깨졌다', '-tu8 대신 -tu4 로 4바이트만 읽어야 한다'], 0,
         'qcow2 머리말의 숫자는 모두 big-endian 입니다. x86 의 od 는 기본으로 little-endian 으로 해석해 바이트 순서가 뒤집힌 값을 냅니다. --endian=big 을 주면 올바른 값이 나옵니다.')

b.fill('머리말만 고치는 rebase',
       '백킹 파일을 옮긴 뒤, 데이터는 건드리지 않고 overlay.qcow2 의 백킹 이름만 바꾸려 합니다. 빈칸을 고르세요.',
       '데이터를 비교·복사하지 않는 "안전하지 않은" 모드 옵션입니다.',
       'qemu-img rebase {0} -b new-base.qcow2 -F qcow2 overlay.qcow2',
       ['-u', '-f', '-c', '-p'], [0],
       '-u(unsafe)는 머리말의 백킹 이름만 바꿉니다. 새 백킹 파일이 옛 것과 내용이 같을 때(이름만 바꾸거나 옮긴 경우) 씁니다. -u 없이 rebase 하면 두 백킹 파일의 차이를 계산해 overlay 에 써 넣습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''cd /var/lib/libvirt/images

# 이름이 있는 위치와 이름 길이를 읽고, 그 자리에서 이름을 꺼낸다
od -An -tu8 --endian=big -j 8 -N 8 web-snap2.qcow2
od -An -tu4 --endian=big -j 16 -N 4 web-snap2.qcow2
dd if=web-snap2.qcow2 bs=1 skip=528 count=15 status=none; echo

# 나온 파일로 똑같이 한다
od -An -tu8 --endian=big -j 8 -N 8 web-snap1.qcow2
od -An -tu4 --endian=big -j 16 -N 4 web-snap1.qcow2
dd if=web-snap1.qcow2 bs=1 skip=528 count=14 status=none; echo

# 여기서는 위치가 0 이다. 맨 아래까지 왔다
od -An -tu8 --endian=big -j 8 -N 8 web-base.qcow2

cat > /tmp/chain.txt <<'EOF'
web-snap2.qcow2
web-snap1.qcow2
web-base.qcow2
EOF

# qemu-img info --backing-chain 이 이 순서로 보여 준다. 체인 가운데 파일 하나만 지워도 그 위의 모든 이미지를 못 쓴다''',
    4: '''cd /var/lib/libvirt/images
ls

# 앞 24바이트를 본다. 51 46 49 fb 로 시작하면 진짜 qcow2 다
for f in *; do echo $f; od -An -tx1 -N 24 $f; done

# 9~16번째 바이트(이름의 위치)가 0 이 아닌 파일만 백킹이 있다. 모두 02 10, 곧 528 이다
# 둘째 줄의 앞 네 바이트가 이름 길이다. 0d 는 13, 0e 는 14, 0f 는 15 다
dd if=db-old.qcow2 bs=1 skip=528 count=13 status=none; echo
dd if=web-snap1.qcow2 bs=1 skip=528 count=14 status=none; echo
dd if=web-snap2.qcow2 bs=1 skip=528 count=15 status=none; echo

# 나온 이름 가운데 ls 에 없는 것을 적는다
echo 'db-old.qcow2 db-base.qcow2' > /tmp/broken.txt

# 백킹 파일을 옮기거나 이름을 바꾸면 이렇게 된다. 백킹 파일은 이름(경로)으로만 이어져 있다''',
    5: '''cd /var/lib/libvirt/images

# 이름이 있는 위치와 길이를 읽는다. 528 과 13 이 나온다
od -An -tu8 --endian=big -j 8 -N 8 db-old.qcow2
od -An -tu4 --endian=big -j 16 -N 4 db-old.qcow2

# 그 자리에만 새 이름을 덮어쓴다. conv=notrunc 가 없으면 파일의 나머지가 잘린다
printf db-gold.qcow2 | dd of=db-old.qcow2 bs=1 seek=528 conv=notrunc status=none

# 다시 읽어 확인한다
dd if=db-old.qcow2 bs=1 skip=528 count=13 status=none; echo
ls -l db-old.qcow2

# qemu-img rebase -u -b db-gold.qcow2 -F qcow2 db-old.qcow2 가 하는 일이다(-u 는 데이터는 건드리지 않고 머리말만 고친다). 이름 길이가 다르면 길이 칸도 함께 고쳐야 해서 손으로는 하지 않는다''',
})

if __name__ == '__main__':
    preview(b)
