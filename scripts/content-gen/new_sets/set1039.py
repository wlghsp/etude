import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1039: 가상화 단원 72 실습 — qemu-img 기본 퀴즈 459(오프라인 원칙, info 의 virtual·disk size, check, resize) 바로 뒤에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 가상화 실습 비율 26%(기준 29%). Jiho 가 2026-12-04 etude-linux 이미지에
#   qemu-utils 를 더하는 것을 승인해(진행) 진짜 qemu-img 로 이미지 운영을 실습한다.
# 비교한 세트: 459(qemu-img 퀴즈), 1036(백킹 체인), 1033(희소 이미지 du), 604(스냅샷 명령 적기).
# 새 각도: 씬 프로비저닝 합계(가상 크기 합 대 실제 사용량), raw → qcow2 변환과 compare, measure 로 필요한 공간 미리 보기,
#   가상 크기 늘리기, 비정상 종료한 이미지 check 종료 코드 읽기, check -r 로 고치고 데이터 확인.
# crash.qcow2 는 lazy_refcounts 로 만들고 qemu-io 의 abort 로 쓰기 도중 죽게 해 참조 횟수(refcount)가 어긋난 이미지다.

I = "/var/lib/libvirt/images"
QI = "qemu-io -f qcow2"
SETUP = (f"rm -rf {I} /tmp/*.txt /var/tmp/.lab_*; mkdir -p {I} && cd {I} && "
         # 가상 크기·쓴 양을 무작위로 정한 이미지 넷(qcow2 셋, raw 하나)
         "set -- $(od -An -N4 -tu1 /dev/urandom); "
         "qemu-img create -q -f qcow2 web.qcow2 $(( $1 % 4 * 10 + 20 ))G && "
         f"{QI} -c \"write 0 $(( $2 % 8 + 2 ))M\" web.qcow2 >/dev/null && "
         "qemu-img create -q -f qcow2 db.qcow2 $(( $3 % 5 * 20 + 50 ))G && "
         f"{QI} -c \"write 0 $(( $4 % 8 + 6 ))M\" db.qcow2 >/dev/null && "
         "qemu-img create -q -f qcow2 cache.qcow2 8G && "
         "truncate -s 4G old.raw && dd if=/dev/urandom of=old.raw bs=1M count=3 seek=100 conv=notrunc status=none && "
         # 크기 계산용 원본(raw): 앞 몇 MiB 만 데이터
         "truncate -s 16G big.raw && dd if=/dev/urandom of=big.raw bs=1M count=$(( $1 % 16 + 8 )) conv=notrunc status=none && "
         # 비정상 종료한 이미지
         "qemu-img create -q -f qcow2 -o lazy_refcounts=on crash.qcow2 2G && "
         f"{QI} -c 'write -P 0x5a 0 4M' -c abort crash.qcow2 >/dev/null 2>&1; "
         f"qemu-img info --output=json {I}/web.qcow2 | sed -n 's/.*\"virtual-size\": \\([0-9]*\\).*/\\1/p' > /var/tmp/.lab_websize; "
         "{ stat -c %s old.raw; dd if=old.raw bs=1M skip=100 count=3 status=none | sha256sum; } > /var/tmp/.lab_oldraw; cd /")

def vsize(f):
    return f"$(qemu-img info --output=json {I}/{f} 2>/dev/null | sed -n 's/.*\"virtual-size\": \\([0-9]*\\).*/\\1/p')"

b = SetBuilder(1039, 'qemu-img 로 VM 이미지 운영하기: 씬 프로비저닝 합계, raw 를 qcow2 로, 필요한 공간 미리 보기, 크기 늘리기, 비정상 종료 이미지 점검과 복구',
               '진짜 qemu-img 로 VM 디스크 이미지를 운영합니다. 이미지들의 가상 크기 합과 실제 사용량을 비교하고, raw 를 qcow2 로 바꿔 compare 로 확인하고, measure 로 필요한 공간을 미리 보고, 가상 크기를 늘리고, 비정상 종료한 이미지를 check 로 점검해 고칩니다.',
               'linux', '가상화', 72, 0, '🧰',
               [{"title": "qemu-img 문서", "url": "https://www.qemu.org/docs/master/tools/qemu-img.html"}, {"title": "QEMU qcow2 형식(lazy_refcounts)", "url": "https://www.qemu.org/docs/master/system/qemu-block-drivers.html#cmdoption-qcow2-arg-lazy_005frefcounts"}], 1039)
b.use_case = 'VM 이미지가 늘어 호스트 디스크가 걱정되거나 이미지를 옮기고 키우거나 갑자기 꺼진 VM 의 디스크를 점검할 때, qemu-img 로 할 수 있어요.'

INTRO = (f'`{I}` 에 VM 디스크 이미지들이 있습니다. VM 은 모두 꺼져 있습니다(켜진 VM 의 이미지를 qemu-img 로 고치면 깨집니다). '
         '`qemu-img info 파일` 의 virtual size 는 VM 에게 보이는 디스크 크기, disk size 는 호스트에서 실제로 차지한 크기입니다. `--output=json` 을 붙이면 같은 내용을 JSON 으로 줍니다.\n\n')

# 1
b.nt('씬 프로비저닝 합계',
     INTRO + f'이 디렉터리 이미지 **모두**의 **가상 크기 합(바이트)** 을 `/tmp/virtual.txt` 에 숫자만 쓰세요. VM 들이 디스크를 끝까지 채우면 호스트에 필요한 공간입니다.',
     'qemu-img info --output=json 의 "virtual-size" 값을 파일마다 꺼내 더하세요. raw 파일도 qemu-img info 로 볼 수 있습니다.',
     f"for f in {I}/*; do qemu-img info --output=json $f | sed -n 's/.*\"virtual-size\": \\([0-9]*\\).*/\\1/p'; done | awk '{{s += $1}} END {{print s}}' > /tmp/virtual.txt\ncat /tmp/virtual.txt\ndu -sb {I}   # 실제로 쓰는 양은 훨씬 작다\n\n# 가상 크기 합이 호스트 공간보다 큰 것을 오버커밋(씬 프로비저닝)이라 한다. 공간이 실제로 바닥나면 쓰기가 실패해 VM 이 멈추니(libvirt 의 error_policy 기본값 stop), 실제 사용량을 꾸준히 지켜본다",
     SETUP,
     [chk('가상 크기 합을 바르게 적었다', f'[ "$(tr -d " \\n" < /tmp/virtual.txt 2>/dev/null)" = "$(for f in {I}/*; do qemu-img info --output=json $f 2>/dev/null | sed -n \'s/.*"virtual-size": \\([0-9]*\\).*/\\1/p\'; done | awk \'{{s += $1}} END {{print s}}\')" ]')])

# 2
b.nt('raw 를 qcow2 로 바꾸기',
     INTRO + f'`old.raw` 를 같은 내용의 **qcow2** 이미지 `{I}/old.qcow2` 로 바꾸세요. 원본 old.raw 는 지우거나 바꾸지 말고, 만든 뒤 두 이미지가 VM 에게 똑같이 보이는지 확인해 보세요.',
     '`qemu-img convert` 에 -f 로 입력 형식, -O 로 출력 형식을 줍니다. 같은지는 `qemu-img compare` 로 봅니다.',
     f"qemu-img convert -f raw -O qcow2 {I}/old.raw {I}/old.qcow2\nqemu-img info {I}/old.qcow2\nqemu-img compare -f raw -F qcow2 {I}/old.raw {I}/old.qcow2 && echo 같다\n\n# convert 는 0 으로 된 영역을 건너뛰어 쓰지 않으므로 결과 qcow2 가 작다. 바꾼 뒤에는 VM 정의의 <driver type=...> 도 qcow2 로 고쳐야 한다",
     SETUP,
     [chk('old.qcow2 는 qcow2 다', f'qemu-img info --output=json {I}/old.qcow2 2>/dev/null | grep -q \'"format": "qcow2"\''),
      chk('old.raw 와 내용이 같다', f'qemu-img compare -q -f raw -F qcow2 {I}/old.raw {I}/old.qcow2'),
      chk('old.raw 는 그대로다', f'cd {I} && [ "$({{ stat -c %s old.raw; dd if=old.raw bs=1M skip=100 count=3 status=none | sha256sum; }} 2>/dev/null)" = "$(cat /var/tmp/.lab_oldraw)" ]')])

# 3
b.nt('변환에 필요한 공간 미리 보기',
     INTRO + f'`big.raw`(16G raw)를 qcow2 로 바꾸기 전에 **변환 결과가 실제로 차지할 크기(바이트)** 를 미리 알아보려 합니다. qemu-img 가 알려 주는 필요한 크기(required size)를 `/tmp/required.txt` 에 숫자만 쓰세요. 실제로 변환하지는 마세요.',
     '`qemu-img measure` 는 변환하지 않고 결과 크기를 계산합니다. -O 로 바꿀 형식을 줍니다. required size 는 지금 데이터 기준, fully allocated size 는 끝까지 채웠을 때입니다.',
     f"qemu-img measure -f raw -O qcow2 {I}/big.raw\nqemu-img measure -f raw -O qcow2 {I}/big.raw | awk '/^required size/ {{print $3}}' > /tmp/required.txt\ncat /tmp/required.txt\n\n# 다른 호스트나 스토리지로 옮기기 전에 measure 로 공간을 확인한다. LVM 이나 Ceph 처럼 미리 볼륨을 만들어야 하는 곳에서는 fully allocated size 로 잡기도 한다",
     SETUP,
     [chk('필요한 크기를 바르게 적었다', f'[ "$(tr -d " \\n" < /tmp/required.txt 2>/dev/null)" = "$(qemu-img measure -f raw -O qcow2 {I}/big.raw 2>/dev/null | awk \'/^required size/ {{print $3}}\')" ]'),
      chk('변환하지 않았다', f'[ $(ls {I} | grep -c "^big\\.") = 1 ]')])

# 4
b.nt('가상 디스크 크기 늘리기',
     INTRO + f'`web.qcow2` 의 VM 이 디스크가 모자랍니다. **가상 크기를 지금보다 10GiB 늘리세요**.',
     '`qemu-img resize` 에 +크기 를 주면 지금 크기에 더합니다. 줄이기는 --shrink 를 따로 주어야 하는 위험한 작업입니다.',
     f"qemu-img info {I}/web.qcow2 | grep 'virtual size'\nqemu-img resize {I}/web.qcow2 +10G\nqemu-img info {I}/web.qcow2 | grep 'virtual size'\n\n# 이미지를 늘려도 게스트 안의 파티션과 파일시스템은 그대로다. 게스트에서 growpart 로 파티션을, resize2fs·xfs_growfs 로 파일시스템을 늘려야 한다. 켜진 VM 은 virsh blockresize 로 늘린다",
     SETUP,
     [chk('가상 크기가 정확히 10GiB 늘었다', f'[ "{vsize("web.qcow2")}" = "$(( $(cat /var/tmp/.lab_websize) + 10737418240 ))" ]')])

# 5
b.nt('갑자기 꺼진 VM 의 디스크 점검하기',
     INTRO + '`crash.qcow2` 를 쓰던 VM 이 쓰기 도중 호스트 장애로 꺼졌습니다. 고치기 전에 **점검만** 하고, 점검 명령의 **종료 코드**를 `/tmp/check_rc.txt` 에 쓰세요. 이미지는 바꾸지 마세요.',
     '`qemu-img check` 는 -r 를 주지 않으면 고치지 않습니다. 종료 코드는 명령 바로 뒤 `$?` 로 읽습니다. 0 은 문제 없음, 2 는 손상, 3 은 새는 클러스터(leak)만 있음을 뜻합니다.',
     f"qemu-img check {I}/crash.qcow2 | tail -5\nqemu-img check {I}/crash.qcow2 >/dev/null; echo $? > /tmp/check_rc.txt\ncat /tmp/check_rc.txt\n\n# lazy_refcounts 를 켠 이미지는 참조 횟수 갱신을 미뤄 빠른 대신, 비정상 종료하면 참조 횟수가 어긋난다. qemu 는 다음에 열 때 스스로 고치지만, 옮기거나 백업하기 전에는 check 로 확인한다",
     SETUP,
     [chk('종료 코드를 바르게 적었다', '[ "$(tr -d " \\n" < /tmp/check_rc.txt 2>/dev/null)" = 2 ]'),
      chk('이미지는 아직 고치지 않았다', f'qemu-img check {I}/crash.qcow2 >/dev/null 2>&1; [ $? = 2 ]')])

# 6
b.nt('점검한 이미지 고치기',
     INTRO + '`crash.qcow2` 의 참조 횟수가 어긋났습니다. **qemu-img 로 고쳐** 다시 점검했을 때 문제가 없게 만드세요. 이 이미지의 앞 4MiB 는 바이트 0x5a 로 채워져 있어야 합니다(고친 뒤에도).',
     '`qemu-img check -r` 에 leaks(새는 것만) 나 all(손상까지)을 줍니다. 고친 뒤 qemu-io -r 로 데이터를 읽어 보세요.',
     f"qemu-img check -r all {I}/crash.qcow2\nqemu-img check {I}/crash.qcow2\n{QI} -r -c 'read -P 0x5a 0 4M' {I}/crash.qcow2\n\n# -r all 은 손상을 고치려고 데이터 구조를 다시 쓴다. 중요한 이미지라면 먼저 cp 로 사본을 떠 두고 고친다",
     SETUP,
     [chk('다시 점검하면 문제가 없다', f'qemu-img check -q {I}/crash.qcow2 >/dev/null 2>&1'),
      chk('앞 4MiB 데이터가 남아 있다', f"{QI} -r -c 'read -P 0x5a 0 4M' {I}/crash.qcow2 2>&1 | grep -q '^read 4194304/' && ! {QI} -r -c 'read -P 0x5a 0 4M' {I}/crash.qcow2 2>&1 | grep -qi failed")])

b.choice('qemu-img resize 뒤 게스트의 df',
         'qemu-img resize 로 VM 디스크를 20G 에서 40G 로 늘리고 VM 을 켰는데 게스트의 df 는 여전히 20G 입니다. 왜일까요?',
         '디스크 위에 무엇이 겹겹이 있는지 떠올려 보세요.',
         ['파티션과 파일시스템은 그대로라 게스트에서 늘려야 한다', 'resize 가 실패했다', 'qcow2 는 늘린 크기를 다음 부팅에야 반영한다', 'df 는 호스트 디스크를 보여 준다'], 0,
         'qemu-img resize 는 VM 에게 보이는 디스크만 키웁니다. 게스트 안에서 lsblk 로 보면 디스크는 40G 지만 파티션과 파일시스템은 20G 그대로입니다. growpart 로 파티션을, resize2fs·xfs_growfs 로 파일시스템을 늘려야 df 가 바뀝니다.')

b.fill('check 로 새는 클러스터만 고치기',
       'qemu-img check 가 "Leaked clusters" 만 보고했습니다. 새는 클러스터만 고치려 합니다. 빈칸을 고르세요.',
       '-r 에 줄 수 있는 값 가운데 더 조심스러운 쪽입니다.',
       "qemu-img check -r {0} disk.qcow2",
       ['leaks', 'all', 'none', 'refcount'], [0],
       '`-r leaks` 는 아무도 쓰지 않는데 참조 횟수가 남은 클러스터만 돌려받습니다. 데이터에 영향이 없습니다. `-r all` 은 손상(corruption)까지 고치며 데이터 구조를 다시 씁니다.')

if __name__ == '__main__':
    preview(b)
