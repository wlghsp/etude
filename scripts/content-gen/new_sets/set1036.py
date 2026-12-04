import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1036: 가상화 단원 72 실습 — qemu-img 백킹 체인 퀴즈 460 바로 뒤, 실습 1032(qcow2 머리말 손으로 읽기) 앞에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 가상화 실습 비율 24%(기준 29%). Jiho 가 2026-12-04 etude-linux 이미지에
#   qemu-utils·fdisk·xfsprogs 를 더하는 것을 승인해(진행) 진짜 qemu-img 로 실습한다. qemu-io 로 이미지 안에 정해진 무늬(바이트)를 쓰고 읽어
#   체인 어디에 어떤 데이터가 있는지 확인한다. KVM 이 없어도 qemu-img·qemu-io 는 파일만 다룬다.
# 비교한 세트: 459·460(qemu-img 퀴즈), 604(스냅샷 명령을 파일에 적기), 1032(qemu-img 없이 머리말 읽기).
# 새 각도: 진짜 qemu-img 로 체인 읽기, 오버레이 만들기(-F), 내부 스냅샷으로 되돌리기, 옮겨진 백킹 파일에 rebase -u, 체인 펴기(convert)와
#   compare 로 확인, 임시 오버레이 commit.
# 체인: base.qcow2(무늬 0x11 @0) ← updates.qcow2(무늬 U @2M) ← web.qcow2(무늬 W @1M, 스냅샷 before-upgrade 뒤에 0xee 로 덮임) ← test.qcow2(무늬 T @3M)
#   golden/golden-2023.qcow2(0x44 @0) ← legacy.qcow2(0x55 @1M) — 백킹 파일이 golden/ 아래로 옮겨져 체인이 끊겼다.
#   U·W·T 는 setup 이 무작위로 정하고 /var/tmp/.lab_pat 에 적는다.

I = "/var/lib/libvirt/images"
QI = "qemu-io -f qcow2"
SETUP = (f"rm -rf {I} /tmp/*.txt /var/tmp/.lab_*; mkdir -p {I}/golden && cd {I} && "
         "set -- $(od -An -N3 -tu1 /dev/urandom); U=$(( $1 % 64 + 48 )); W=$(( $2 % 64 + 112 )); T=$(( $3 % 32 + 176 )); "
         "echo \"$U $W $T\" > /var/tmp/.lab_pat; "
         "qemu-img create -q -f qcow2 base.qcow2 2G && "
         f"{QI} -c 'write -P 0x11 0 1M' base.qcow2 >/dev/null && "
         f"qemu-img create -q -f qcow2 -b {I}/base.qcow2 -F qcow2 updates.qcow2 && "
         f"{QI} -c \"write -P $U 2M 1M\" updates.qcow2 >/dev/null && "
         f"qemu-img create -q -f qcow2 -b {I}/updates.qcow2 -F qcow2 web.qcow2 && "
         f"{QI} -c \"write -P $W 1M 1M\" web.qcow2 >/dev/null && "
         "qemu-img snapshot -c before-upgrade web.qcow2 && "
         f"{QI} -c 'write -P 0xee 1M 1M' web.qcow2 >/dev/null && "
         f"qemu-img create -q -f qcow2 -b {I}/web.qcow2 -F qcow2 test.qcow2 && "
         f"{QI} -c \"write -P $T 3M 1M\" test.qcow2 >/dev/null && "
         "qemu-img create -q -f qcow2 golden-2023.qcow2 2G && "
         f"{QI} -c 'write -P 0x44 0 1M' golden-2023.qcow2 >/dev/null && "
         f"qemu-img create -q -f qcow2 -b {I}/golden-2023.qcow2 -F qcow2 legacy.qcow2 && "
         f"{QI} -c 'write -P 0x55 1M 1M' legacy.qcow2 >/dev/null && "
         "mv golden-2023.qcow2 golden/ && "
         "sha256sum base.qcow2 updates.qcow2 golden/golden-2023.qcow2 > /var/tmp/.lab_sums && cd /")

def has(f, pat, off):
    """이미지 f 의 off 부터 1M 이 무늬 pat 인가. -r 로 읽기만 한다."""
    return f"{QI} -r -c \"read -P {pat} {off} 1M\" {I}/{f} 2>&1 | grep -q '^read 1048576/' && ! {QI} -r -c \"read -P {pat} {off} 1M\" {I}/{f} 2>&1 | grep -qi 'failed'"
PAT = lambda n: f"$(awk '{{print ${n}}}' /var/tmp/.lab_pat)"
U, W, T = PAT(1), PAT(2), PAT(3)
def info(f, key):
    """qemu-img info --output=json 의 한 값(문자열·숫자)."""
    return f"$(qemu-img info --output=json {I}/{f} 2>/dev/null | sed -n 's/^ *\"{key}\": \"*\\([^\",]*\\)\"*,*$/\\1/p' | head -1)"
BASES_SAME = chk('base·updates·golden 이미지는 그대로다', f'cd {I} && sha256sum -c --quiet /var/tmp/.lab_sums >/dev/null 2>&1')

b = SetBuilder(1036, 'qemu-img 로 백킹 체인 다루기: 체인 읽기, 오버레이 만들기, 스냅샷으로 되돌리기, 옮겨진 백킹 파일 다시 잇기, 체인 펴기, 임시 오버레이 합치기',
               '진짜 qemu-img 와 qemu-io 로 qcow2 백킹 체인을 다룹니다. 체인을 읽고, 골든 이미지 위에 오버레이를 만들고, 내부 스냅샷으로 디스크를 되돌리고, 옮겨진 백킹 파일에 rebase 로 다시 잇고, 체인을 한 파일로 펴서 compare 로 확인하고, 임시 오버레이를 commit 으로 합칩니다.',
               'linux', '가상화', 72, 0, '⛓️',
               [{"title": "qemu-img 문서", "url": "https://www.qemu.org/docs/master/tools/qemu-img.html"}, {"title": "QEMU 디스크 이미지: 백킹 파일과 스냅샷", "url": "https://www.qemu.org/docs/master/system/images.html"}, {"title": "qemu-io(1)", "url": "https://manpages.ubuntu.com/manpages/jammy/man1/qemu-io.1.html"}], 1036)
b.use_case = 'VM 디스크가 골든 이미지 위 오버레이로 이어져 있을 때, 체인을 읽고 되돌리고 다시 잇고 한 파일로 펴서 옮길 수 있어요.'

INTRO = (f'`{I}` 에 qcow2 이미지들이 있습니다. VM 은 모두 꺼져 있습니다(켜진 VM 의 이미지를 qemu-img 로 고치면 깨집니다). '
         '데이터 확인에는 `qemu-io` 를 씁니다. `qemu-io -r -c "read -P 0x11 0 1M" 파일` 은 0 부터 1MiB 가 모두 0x11 인지 읽어 확인하고(-r 은 읽기만), 다르면 `Pattern verification failed` 를 냅니다.\n\n')

# 1
b.nt('백킹 체인 읽기',
     INTRO + '`web.qcow2` 는 오버레이입니다. 이 디스크의 **백킹 체인**을 맨 위(web.qcow2)부터 맨 아래까지 이미지의 전체 경로로 한 줄에 하나씩 `/tmp/chain.txt` 에 쓰세요.',
     'qemu-img info 에 체인 전체를 따라가며 보여 주는 옵션이 있습니다. 이미지마다 `image:` 줄로 시작합니다.',
     f"qemu-img info --backing-chain {I}/web.qcow2\nqemu-img info --backing-chain {I}/web.qcow2 | sed -n 's/^image: //p' > /tmp/chain.txt\ncat /tmp/chain.txt\n\n# 맨 아래 base.qcow2 는 여러 VM 이 함께 쓰는 골든 이미지라 직접 고치면 그 위 오버레이가 모두 깨진다. --backing-chain 없이 info 만 보면 바로 아래 한 칸(backing file:)만 보인다",
     SETUP,
     [chk('체인을 위에서 아래로 정확히 적었다', f'[ "$(grep -v "^$" /tmp/chain.txt 2>/dev/null | sed "s:^\\([^/]\\):{I}/\\1:" | paste -sd" ")" = "{I}/web.qcow2 {I}/updates.qcow2 {I}/base.qcow2" ]')])

# 2
b.nt('골든 이미지 위에 오버레이 만들기',
     INTRO + f'새 VM 용 디스크 `{I}/db.qcow2` 를 `base.qcow2` 를 백킹으로 하는 **qcow2 오버레이**로 만드세요. 가상 크기는 **20G**, 백킹 파일의 형식(qcow2)을 명시하고, 백킹 경로는 전체 경로로 적습니다. base.qcow2 는 건드리지 마세요.',
     '`qemu-img create` 에 -b 로 백킹 파일, -F 로 백킹 형식을 줍니다. 오버레이는 백킹보다 크게 만들 수 있습니다.',
     f"qemu-img create -f qcow2 -b {I}/base.qcow2 -F qcow2 {I}/db.qcow2 20G\nqemu-img info {I}/db.qcow2\n{QI} -r -c 'read -P 0x11 0 1M' {I}/db.qcow2   # 백킹의 데이터가 보인다\n\n# -F 를 빼면 qemu 가 백킹 파일의 내용을 보고 형식을 짐작한다. 손님 VM 이 raw 디스크에 qcow2 머리말을 써 넣으면 호스트 파일을 읽게 만들 수 있어 위험하고, 최신 qemu-img 는 -F 없는 -b 를 거부한다",
     SETUP,
     [chk('db.qcow2 가 qcow2 이고 가상 크기가 20G 다', f'[ "{info("db.qcow2", "format")}" = qcow2 ] && [ "{info("db.qcow2", "virtual-size")}" = 21474836480 ]'),
      chk('백킹이 base.qcow2 의 전체 경로이고 형식이 qcow2 로 적혀 있다', f'[ "{info("db.qcow2", "backing-filename")}" = {I}/base.qcow2 ] && [ "{info("db.qcow2", "backing-filename-format")}" = qcow2 ]'),
      chk('db.qcow2 로 백킹의 데이터가 보인다', has('db.qcow2', '0x11', 0)),
      BASES_SAME])

# 3
b.nt('스냅샷으로 되돌리기',
     INTRO + '`web.qcow2` 를 업그레이드하다 1MiB 지점부터 데이터가 0xee 로 망가졌습니다. 업그레이드 전에 만든 **내부 스냅샷**이 있습니다. 스냅샷 이름을 찾아 web.qcow2 를 그 시점으로 되돌리세요. 스냅샷은 지우지 마세요.',
     '`qemu-img snapshot` 의 -l 로 목록을 보고, -a 로 적용(되돌리기)합니다. -d 는 지우기입니다.',
     f"qemu-img snapshot -l {I}/web.qcow2\nqemu-img snapshot -a before-upgrade {I}/web.qcow2\n{QI} -r -c 'read -P 0xee 1M 1M' {I}/web.qcow2   # 이제 실패해야 한다\n\n# 내부 스냅샷은 같은 파일 안에 남는 것이라 그 파일이 깨지면 함께 잃는다. 스냅샷은 백업이 아니다. 켜진 VM 은 virsh snapshot-revert 로 되돌린다",
     SETUP,
     [chk('1MiB 지점이 업그레이드 전 데이터로 돌아왔다', has('web.qcow2', W, '1M')),
      chk('스냅샷은 남아 있다', f'qemu-img snapshot -l {I}/web.qcow2 | grep -qw before-upgrade'),
      BASES_SAME])

# 4
b.nt('옮겨진 백킹 파일 다시 잇기',
     INTRO + f'누군가 정리한다며 `golden-2023.qcow2` 를 `{I}/golden/` 아래로 옮겼고, 이 파일을 백킹으로 쓰던 `legacy.qcow2` 가 열리지 않습니다. 백킹 파일을 원래 자리로 되돌리거나 복사·링크하지 말고, **legacy.qcow2 가 새 위치를 가리키게** 고치세요(형식 qcow2 명시). 백킹 파일의 내용은 바뀌지 않았습니다.',
     '`qemu-img rebase` 는 기본으로 옛 백킹과 새 백킹을 비교하며 데이터를 옮기는데, 옛 백킹을 열 수 없으면 실패합니다. 내용이 같은 파일이 옮겨지기만 했으면 머리말의 경로만 바꾸는 안전하지 않은(unsafe) 모드를 씁니다.',
     f"qemu-img info --backing-chain {I}/legacy.qcow2   # 백킹을 못 연다\nqemu-img rebase -u -b {I}/golden/golden-2023.qcow2 -F qcow2 {I}/legacy.qcow2\nqemu-img info --backing-chain {I}/legacy.qcow2\n\n# -u 는 내용을 비교하지 않고 경로만 바꾼다. 새 백킹이 옛 백킹과 내용이 다르면 디스크가 조용히 망가진다. 백킹 경로는 상대 경로로도 쓸 수 있는데, 상대 경로는 오버레이 파일이 있는 디렉터리를 기준으로 푼다",
     SETUP,
     [chk('legacy.qcow2 로 백킹과 자기 데이터가 모두 보인다', f'{has("legacy.qcow2", "0x44", 0)} && {has("legacy.qcow2", "0x55", "1M")}'),
      chk('백킹을 옮기거나 복사·링크하지 않았다', f'[ ! -e {I}/golden-2023.qcow2 ] && [ ! -L {I}/golden/golden-2023.qcow2 ]'),
      chk('백킹 형식이 qcow2 로 적혀 있다', f'[ "{info("legacy.qcow2", "backing-filename-format")}" = qcow2 ]'),
      BASES_SAME])

# 5
b.nt('체인을 한 파일로 펴기',
     INTRO + f'`web.qcow2` 를 다른 호스트로 옮기려 합니다. 체인(web ← updates ← base)의 데이터를 모두 담고 **백킹이 없는** qcow2 파일 `{I}/web-flat.qcow2` 를 만드세요. 원래 이미지들은 건드리지 마세요. 만든 뒤에는 두 디스크가 VM 에게 똑같이 보이는지 qemu-img 로 확인해 보세요.',
     '`qemu-img convert` 는 체인 전체를 읽어 새 파일 하나로 씁니다. -O 로 출력 형식을 정하고, -c 를 붙이면 압축합니다. 두 이미지가 같은지는 `qemu-img compare` 로 봅니다.',
     f"qemu-img convert -O qcow2 -c {I}/web.qcow2 {I}/web-flat.qcow2\nqemu-img info {I}/web-flat.qcow2   # backing file 줄이 없다\nqemu-img compare {I}/web.qcow2 {I}/web-flat.qcow2 && echo 같다\n\n# compare 는 VM 이 보는 내용(가상 디스크)을 비교한다. 파일 크기나 내부 배치가 달라도 같다고 나온다. 압축한 클러스터는 VM 이 다시 쓰면 압축이 풀린 채 저장된다",
     SETUP,
     [chk('web-flat.qcow2 는 백킹이 없는 qcow2 다', f'[ "{info("web-flat.qcow2", "format")}" = qcow2 ] && [ -z "{info("web-flat.qcow2", "backing-filename")}" ]'),
      chk('web.qcow2 와 VM 이 보는 내용이 같다', f'qemu-img compare -q {I}/web.qcow2 {I}/web-flat.qcow2'),
      chk('web.qcow2 는 여전히 updates.qcow2 위에 있다', f'[ "{info("web.qcow2", "backing-filename")}" = {I}/updates.qcow2 ]'),
      BASES_SAME])

# 6
b.nt('임시 오버레이 합치기',
     INTRO + '`test.qcow2` 는 web.qcow2 위에 잠깐 만든 시험용 오버레이입니다. 시험 결과(3MiB 지점의 변경)를 남기기로 했습니다. **test.qcow2 의 변경을 web.qcow2 에 합치세요**. 그 아래 updates.qcow2 와 base.qcow2 는 다른 VM 도 쓰니 바뀌면 안 됩니다.',
     '`qemu-img commit` 은 오버레이의 변경을 바로 아래 백킹 파일에 써 넣습니다. 합친 뒤 web.qcow2 를 qemu-io 로 읽어 3MiB 지점이 바뀌었는지 보세요.',
     f"qemu-img commit {I}/test.qcow2\n{QI} -r -c \"read -v 3M 16\" {I}/web.qcow2   # 무늬 바이트가 보인다\nrm {I}/test.qcow2   # 합친 뒤 오버레이는 필요 없다\n\n# commit 은 바로 아래 한 칸에만 쓴다(-b 로 더 아래를 고를 수 있지만 그 사이 이미지가 쓸모없어진다). 이 체인에서 base 까지 합치면 base 를 쓰는 다른 VM 이 모두 깨진다",
     SETUP,
     [chk('web.qcow2 에 시험 결과가 들어갔다', has('web.qcow2', T, '3M')),
      chk('web.qcow2 의 다른 데이터는 그대로다', f'{has("web.qcow2", "0xee", "1M")} && {has("web.qcow2", U, "2M")}'),
      BASES_SAME])

b.choice('-F 없이 만든 오버레이',
         '`qemu-img create -f qcow2 -b base.img top.qcow2` 처럼 백킹 형식(-F)을 빼면 무엇이 문제일까요?',
         '형식을 알려 주지 않으면 qemu 가 어떻게 형식을 정하는지 떠올려 보세요.',
         ['형식을 짐작하게 돼 위험하고, 최신 버전은 거부한다', '백킹 파일이 자동으로 qcow2 로 바뀐다', '오버레이가 백킹보다 커질 수 없다', '아무 문제 없다. 형식은 늘 raw 로 정해진다'], 0,
         '형식을 적지 않으면 qemu 가 백킹 파일 내용으로 형식을 짐작(probe)합니다. raw 디스크 안에 손님 VM 이 qcow2 머리말을 써 두면 qemu 가 그것을 qcow2 로 읽어 호스트의 다른 파일을 백킹으로 열 수 있습니다. 그래서 늘 -F 를 쓰고, qemu 6.1 부터는 -F 없는 -b 를 거부합니다.')

b.fill('경로만 바꾸는 rebase',
       '백킹 파일을 내용 그대로 다른 디렉터리로 옮겼습니다. 오버레이가 새 경로를 가리키게 하려 합니다. 빈칸을 고르세요.',
       '옛 백킹을 열지 않고 머리말의 경로만 바꾸는 옵션입니다.',
       "qemu-img rebase {0} -b /images/golden/base.qcow2 -F qcow2 top.qcow2",
       ['-u', '-c', '-p', '-f'], [0],
       '`-u`(unsafe)는 데이터를 비교·복사하지 않고 머리말의 백킹 경로만 바꿉니다. 옛 백킹을 열 수 없을 때 씁니다. 새 백킹의 내용이 옛것과 다르면 디스크가 망가지니 같은 파일을 옮긴 경우에만 씁니다.')

if __name__ == '__main__':
    preview(b)
