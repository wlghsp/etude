import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1260: 가상화 단원 72(qemu-img·장치 설정·virsh 객체 명령) 실습 — 1039·1036 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘".
# 주제: 진짜 qemu-img 로 운영 중에 생기는, 아직 실습에 없는 일 넷.
#   1) 내부 스냅샷 하나를 VM 을 되돌리지 않고 독립 이미지로 꺼내기(qemu-img convert -l snapshot.name=)
#   2) 유출된 LUKS 비밀번호 바꾸기: 같은 파일에서 키슬롯 추가·옛 키슬롯 끄기(qemu-img amend encrypt.state·new-secret·old-secret)
#   3) 오버레이를 새 골든 이미지로 옮기되 게스트가 보는 내용은 그대로(-u 없는 안전한 rebase)
#   4) DB 디스크를 공간을 미리 잡은 qcow2 로 바꾸기(convert -o preallocation=falloc|full, metadata 로는 공간이 안 잡힘)
# 비교한 세트: 단원 72 의 459·460(qemu-img 퀴즈: rebase·snapshot·convert 개념), 1039(씬 합계·raw→qcow2·measure·resize·check), 1036(체인 읽기·오버레이·
#   snapshot -a 되돌리기·rebase -u·체인 펴기·commit), 1032(머리말·rebase -u 가 하는 일), 1047(형식 보기·vmdk·vdi·amend compat·OVA), 1033·1034·1046·1009·1010·
#   1043·583·584·601·604·605·609·611·612·613·624, 단원 48 의 1108(compare·map·qemu-io COW·bitmap·LUKS 만들기·--shrink)·1132(driver type·외부 스냅샷 손으로)·
#   1138·1144·1251, 스토리지 621(cryptsetup 개념). 겹치지 않게: LUKS 는 만들기(1108) 대신 키 바꾸기만, rebase 는 -u(1032·1036) 대신 내용을 옮기는 안전한
#   rebase 만, 스냅샷은 되돌리기(1036) 대신 꺼내기만 다룬다. 겹침 grep(new_sets·migrations·02 스냅숏, 2026-12-15): 'l snapshot'·snapshot.name·new-secret·
#   old-secret·encrypt.state·keyslot(LUKS)·preallocation(실습) 없음. preallocation 은 퀴즈 459 의 보기에만, keyslot 은 Redis 1 건뿐이다.
# 샌드박스 linux(etude-linux, lt-d 에서 확인): qemu-img·qemu-io 6.2, python3 있음. KVM·libvirt·cryptsetup 없음. 확인한 동작:
#   convert -l snapshot.name=X 결과에는 스냅샷이 없고 백킹도 없다. amend 로 새 키슬롯을 더하면(기본 iter-time) 한 번 여는 데 2~3초 걸려
#   setup 은 encrypt.iter-time=100 으로 만든다. 남은 키슬롯을 모두 지우려 하면 amend 가 거절한다('refusing operation'). old-secret 을 지금 연 키로
#   주면 그 키슬롯이 지워진다(순서 실수). 6.2 의 rebase 는 -F 가 없으면 'backing format must be specified' 로 거절, rebase -u 는 내용이 달라져
#   compare 가 실패. preallocation=metadata 는 actual-size 가 작고 falloc·full 은 가상 크기 이상.
# 기대값은 /var/tmp/.lab_* (위협 모델 안).

V = "/srv/vm"
PREP = f"umask 022; rm -rf {V} /tmp/*.txt /var/tmp/.lab_*; mkdir -p {V}; cd {V}\n"
RND = "$(od -An -tu2 -N2 /dev/urandom | tr -d ' ')"
JSZ = "sed -n 's/.*\"%s\": \\([0-9]*\\).*/\\1/p'"

# 1: 자동 스냅샷 넷(날짜 이름, 무늬가 다름)과 현재 상태. 패치한 날 직전 스냅샷을 꺼낸다
S1 = PREP + r'''qemu-img create -q -f qcow2 web03.qcow2 64M
set -- $(python3 -c "import random; d=sorted(random.sample(range(1,15),5)); p=d.pop(random.randint(1,3)); print(*d, p)")
k=0; for d in $1 $2 $3 $4; do k=$((k+1)); n=auto-2026-12-$(printf %02d $d)
  qemu-io -c "write -P 0x$((k+3))$k 0 4M" -c "write -P 0x$((k+5))a $((k*6))M 2M" web03.qcow2 >/dev/null
  qemu-img snapshot -c $n web03.qcow2; done
pd=$5; qemu-io -c "write -P 0xee 0 4M" -c "write -P 0xef 40M 1M" web03.qcow2 >/dev/null
for d in $1 $2 $3 $4; do [ $d -lt $pd ] && ans=auto-2026-12-$(printf %02d $d); done
printf '변경 기록 CHG-%s\n- 2026-12-%02d 에 web03 에 보안 패치를 했다(오전 작업)\n- 자동 스냅샷은 정해진 날 새벽에 찍힌다(이름이 그 날짜). 패치 날에는 스냅샷이 없다\n- 조사팀이 "패치 직전 마지막 스냅샷" 의 디스크를 따로 받아 보고 싶어 한다\n' ''' + RND + r''' $pd > note.txt
echo $ans > /var/tmp/.lab_snap
qemu-img convert -l snapshot.name=$ans -O qcow2 web03.qcow2 /var/tmp/.lab_ref.qcow2
qemu-img convert -O qcow2 web03.qcow2 /var/tmp/.lab_cur.qcow2
qemu-img snapshot -l web03.qcow2 | awk 'NR>2{print $2}' > /var/tmp/.lab_list
'''
# 2: old.key 로 만든 LUKS qcow2. new.key 로 바꾼다
S2 = PREP + r'''od -An -N16 -tx1 /dev/urandom | tr -d ' \n' > old.key
od -An -N16 -tx1 /dev/urandom | tr -d ' \n' > new.key
chmod 600 old.key new.key
qemu-img create -q -f qcow2 --object secret,id=s0,file=old.key -o encrypt.format=luks,encrypt.key-secret=s0,encrypt.iter-time=100 hr01.qcow2 64M
p=$(( ''' + RND + r''' % 80 + 16 )); o=$(( ''' + RND + r''' % 40 + 8 ))
qemu-io --object secret,id=s0,file=old.key --image-opts driver=qcow2,file.filename=hr01.qcow2,encrypt.key-secret=s0 -c "write -P $p ${o}M 2M" >/dev/null
echo "$p $o" > /var/tmp/.lab_pat
qemu-img info --output=json hr01.qcow2 | sed -n 's/.*"uuid": "\([^"]*\)".*/\1/p' > /var/tmp/.lab_uuid
cp old.key /var/tmp/.lab_old; cp new.key /var/tmp/.lab_new
'''
# 3: 옛 골든 위의 오버레이, 패치된 새 골든
S3 = PREP + r'''qemu-img create -q -f qcow2 golden-2026-06.qcow2 64M
qemu-io -c "write -P 0x10 0 24M" golden-2026-06.qcow2 >/dev/null
cp golden-2026-06.qcow2 golden-2026-12.qcow2
a=$(( ''' + RND + r''' % 6 )); c=$(( ''' + RND + r''' % 8 + 8 ))
qemu-io -c "write -P 0x20 ${a}M 1M" -c "write -P 0x21 ${c}M 2M" -c "write -P 0x22 30M 1M" golden-2026-12.qcow2 >/dev/null
qemu-img create -q -f qcow2 -b golden-2026-06.qcow2 -F qcow2 app03.qcow2
w=$(( ''' + RND + r''' % 4 + 18 ))
qemu-io -c "write -P 0x30 ${w}M 1M" -c "write -P 0x31 40M 2M" app03.qcow2 >/dev/null
qemu-img convert -O qcow2 app03.qcow2 /var/tmp/.lab_ref.qcow2
md5sum golden-2026-06.qcow2 golden-2026-12.qcow2 > /var/tmp/.lab_md5
'''
# 4: 씬 qcow2 DB 디스크
S4 = PREP + r'''sz=$(( ''' + RND + r''' % 5 * 16 + 96 ))
qemu-img create -q -f qcow2 db02.qcow2 ${sz}M
o=$(( ''' + RND + r''' % 40 + 20 ))
qemu-io -c "write -P 0x51 0 8M" -c "write -P 0x52 ${o}M 3M" db02.qcow2 >/dev/null
md5sum db02.qcow2 > /var/tmp/.lab_md5
'''

b = SetBuilder(1260, 'qemu-img 로 운영 중 디스크 다루기: 스냅샷 하나만 꺼내기, LUKS 비밀번호 바꾸기, 새 골든 이미지로 옮기기, 공간을 미리 잡은 디스크',
               '진짜 qemu-img 로 운영 중에 자주 생기는 일을 처리합니다. VM 을 되돌리지 않고 내부 스냅샷 하나를 독립 이미지로 꺼내고, 같은 파일에서 LUKS 비밀번호를 바꾸고, '
               '오버레이를 내용은 그대로 둔 채 새 골든 이미지 위로 옮기고, DB 디스크를 공간을 미리 잡은 qcow2 로 바꿉니다.',
               'linux', '가상화', 72, 0, '🧰',
               [{"title": "qemu-img 문서", "url": "https://www.qemu.org/docs/master/tools/qemu-img.html"},
                {"title": "QEMU 블록 드라이버(qcow2 preallocation·encrypt)", "url": "https://www.qemu.org/docs/master/system/qemu-block-drivers.html"}], 1260)
b.use_case = '조사용으로 옛 스냅샷만 넘기거나, 유출된 디스크 암호를 바꾸거나, 골든 이미지를 교체하거나, DB 디스크 공간을 미리 확보할 때 qemu-img 로 처리할 수 있어요.'

INTRO = f'`{V}` 의 VM 은 모두 꺼져 있습니다(켜진 VM 의 이미지를 qemu-img 로 고치면 깨집니다).\n\n'

b.nt('VM 은 그대로 두고 스냅샷 하나만 꺼내기',
     INTRO + f'`{V}/web03.qcow2` 에는 날짜 이름의 내부 스냅샷이 여럿 있습니다. 메모 `{V}/note.txt` 를 읽고 **패치 직전 마지막 스냅샷**의 디스크를 '
     f'독립된 qcow2 파일 `{V}/export/web03-before-patch.qcow2` 로 꺼내세요(백킹 파일 없이 혼자 열려야 합니다). '
     'web03 은 지금 상태로 계속 써야 하니 **web03.qcow2 의 현재 내용과 스냅샷 목록은 그대로** 두세요.',
     '`qemu-img snapshot -l` 로 이름을 보고, `qemu-img convert -l snapshot.name=이름 -O qcow2 원본 결과` 로 스냅샷 시점의 디스크만 새 파일로 씁니다. '
     '`snapshot -a` 는 원본 자체를 그 시점으로 되돌리니 여기서는 쓰지 않습니다.',
     f"cd {V}\ncat note.txt\nqemu-img snapshot -l web03.qcow2\n"
     "# 패치 날짜보다 앞선 것 중 가장 늦은 스냅샷을 고른다\n"
     "pd=$(sed -n 's/.*2026-12-\\([0-9]*\\) 에.*/\\1/p' note.txt)\n"
     "snap=$(qemu-img snapshot -l web03.qcow2 | awk -v pd=$pd 'NR>2 {split($2, a, \"-\"); if (a[4]+0 < pd+0) s=$2} END {print s}')\necho $snap\n"
     "mkdir -p export\nqemu-img convert -l snapshot.name=$snap -O qcow2 web03.qcow2 export/web03-before-patch.qcow2\n"
     "qemu-img info export/web03-before-patch.qcow2\nqemu-img snapshot -l web03.qcow2   # 원본 목록은 그대로\n\n"
     "# convert -l 은 원본을 바꾸지 않고 그 시점의 내용만 읽어 새 파일을 만든다. 결과 파일에는 스냅샷이 없다\n"
     "# 복사해서 snapshot -a 로 되돌린 뒤 convert 해도 같지만, 원본에 snapshot -a 를 하면 지금 데이터가 사라진다",
     S1,
     [chk('꺼낸 파일이 패치 직전 스냅샷과 내용이 같다',
          f'f={V}/export/web03-before-patch.qcow2; qemu-img info {V}/export/web03-before-patch.qcow2 2>/dev/null | grep -q "^file format: qcow2" && qemu-img compare -q $f /var/tmp/.lab_ref.qcow2'),
      chk('꺼낸 파일은 백킹 없이 혼자 열린다', f'qemu-img info --output=json {V}/export/web03-before-patch.qcow2 2>/dev/null | grep -q "virtual-size" && ! qemu-img info --output=json {V}/export/web03-before-patch.qcow2 2>/dev/null | grep -q "backing-filename"'),
      chk('web03.qcow2 의 현재 내용과 스냅샷 목록이 그대로다',
          f'qemu-img compare -q {V}/web03.qcow2 /var/tmp/.lab_cur.qcow2 && [ "$(qemu-img snapshot -l {V}/web03.qcow2 2>/dev/null | awk \'NR>2{{print $2}}\')" = "$(cat /var/tmp/.lab_list)" ]')])

b.nt('유출된 LUKS 비밀번호 바꾸기',
     INTRO + f'`{V}/hr01.qcow2` 는 `old.key` 의 내용을 비밀번호로 쓰는 LUKS 암호화 qcow2 입니다. 이 비밀번호를 알던 사람이 퇴사해 바꾸려 합니다. '
     f'**`new.key` 로는 열리고 `old.key` 로는 열리지 않게** 하세요. VM 정의와 백업 기록이 이 디스크의 LUKS UUID 를 가리키므로 **파일을 새로 만들지 말고 같은 파일에서** 바꾸고, 데이터는 그대로 두세요.',
     'LUKS 는 키슬롯 여러 개에 같은 마스터 키를 각기 다른 비밀번호로 싸 둡니다. `qemu-img amend` 로 새 비밀번호의 키슬롯을 켜고(`encrypt.state=active,encrypt.new-secret=…`), '
     '옛 비밀번호의 키슬롯을 끕니다(`encrypt.state=inactive,encrypt.old-secret=…`). 이미지는 `--object secret,id=…,file=…` 와 `--image-opts driver=qcow2,file.filename=…,encrypt.key-secret=…` 로 엽니다. '
     '`qemu-img info` 의 slots 에서 active 를 확인하세요. 새 키슬롯은 기본 설정이면 여는 데 몇 초 걸리니, 이 실습에서는 `encrypt.iter-time=200` (밀리초)을 함께 주면 채점이 빠릅니다.',
     f"cd {V}\nqemu-img info hr01.qcow2 | sed -n '/slots/,/payload/p'\n"
     "O='--object secret,id=old,file=old.key --object secret,id=new,file=new.key'\n"
     "# 1) 옛 키로 열고 새 키의 키슬롯을 더한다\n"
     "qemu-img amend $O --image-opts driver=qcow2,file.filename=hr01.qcow2,encrypt.key-secret=old -o encrypt.state=active,encrypt.new-secret=new,encrypt.iter-time=200\n"
     "# 2) 새 키로 열고 옛 키에 해당하는 키슬롯을 끈다\n"
     "qemu-img amend $O --image-opts driver=qcow2,file.filename=hr01.qcow2,encrypt.key-secret=new -o encrypt.state=inactive,encrypt.old-secret=old\n"
     "qemu-img info hr01.qcow2 | sed -n '/slots/,/payload/p'\n\n"
     "# encrypt.iter-time(ms)은 새 키슬롯의 키 유도에 쓸 시간이다. 빼면 기본값(2초)이라 새 키로 열 때마다 그만큼 걸린다(이 샌드박스에서 채점 전체가 약 0.8초 → 4.5초). 실습에서는 짧게 줬고, 운영에서는 기본값 이상을 쓴다\n"
     "# 순서가 중요하다. 새 키슬롯을 먼저 켜야 한다. 마지막 남은 키슬롯을 끄려 하면 qemu-img 가 거절한다(데이터를 영영 못 연다)\n"
     "# old-secret 에 새 키를 잘못 주면 방금 만든 키슬롯이 꺼진다\n"
     "# 비밀번호만 바뀌고 마스터 키는 같다. 옛 헤더 사본이나 마스터 키가 새어 나갔다면 새 이미지로 옮기는 것까지 생각한다",
     S2,
     [chk('new.key 로 열리고 데이터가 그대로다',
          f'set -- $(cat /var/tmp/.lab_pat); r=$(qemu-io --object secret,id=k,file=/var/tmp/.lab_new --image-opts driver=qcow2,file.filename={V}/hr01.qcow2,encrypt.key-secret=k -c "read -P $1 ${{2}}M 2M" 2>&1); echo "$r" | grep -q "^read 2097152/2097152" && ! echo "$r" | grep -q "verification failed"'),
      chk('old.key 로는 열리지 않는다',
          f'qemu-img info {V}/hr01.qcow2 2>/dev/null | grep -q "^encrypted: yes" && ! qemu-io --object secret,id=k,file=/var/tmp/.lab_old --image-opts driver=qcow2,file.filename={V}/hr01.qcow2,encrypt.key-secret=k -c "read 0 4k" >/dev/null 2>&1'),
      chk('같은 파일에서 바꿨다(LUKS UUID 가 그대로다)',
          f'[ -s /var/tmp/.lab_uuid ] && [ "$(qemu-img info --output=json {V}/hr01.qcow2 2>/dev/null | sed -n \'s/.*"uuid": "\\([^"]*\\)".*/\\1/p\')" = "$(cat /var/tmp/.lab_uuid)" ]')])

b.nt('오버레이를 새 골든 이미지 위로 옮기기',
     INTRO + f'`{V}/app03.qcow2` 는 `golden-2026-06.qcow2` 위의 오버레이입니다. 다른 VM 들은 모두 패치된 `golden-2026-12.qcow2` 로 옮겼고, 옛 골든 이미지는 정리하려 합니다. '
     'app03 의 **백킹을 golden-2026-12.qcow2 로 바꾸되 app03 게스트가 보는 디스크 내용은 지금과 한 바이트도 달라지면 안 됩니다**(app03 은 아직 옛 버전으로 검증된 상태입니다). '
     'app03 은 오버레이로 남아야 하고, **골든 이미지 두 파일은 그대로** 두세요(옛 골든은 아직 지우지 않습니다).',
     '두 골든 이미지는 패치된 몇 곳이 다릅니다. 머리말의 이름만 바꾸는 `rebase -u` 를 쓰면 그 자리에서 새 골든의 내용이 보이게 됩니다. '
     '`-u` 없는 `qemu-img rebase -b 새백킹 -F qcow2 오버레이` 는 옛 백킹과 새 백킹이 다른 곳을 오버레이에 옮겨 적어 내용을 지킵니다. 결과는 `qemu-img compare` 와 `qemu-img map` 으로 확인하세요.',
     f"cd {V}\nqemu-img info --backing-chain app03.qcow2 | grep -E '^image|backing file'\n"
     "qemu-img compare golden-2026-06.qcow2 golden-2026-12.qcow2   # 다른 곳이 있다\n"
     "qemu-img convert -O qcow2 app03.qcow2 /tmp/app03-before.qcow2   # 비교용 사본\n"
     "qemu-img rebase -b golden-2026-12.qcow2 -F qcow2 app03.qcow2\n"
     "qemu-img compare app03.qcow2 /tmp/app03-before.qcow2\nqemu-img map app03.qcow2\nrm /tmp/app03-before.qcow2\n\n"
     "# 안전한 rebase 는 옛 백킹과 새 백킹을 둘 다 열어 비교하므로 옛 골든 이미지가 있어야 한다. 끝난 뒤에야 옛 골든을 지울 수 있다\n"
     "# 두 골든이 다른 곳만큼 오버레이가 커진다. 머리말 이름만 바꾸는 rebase -u 는 내용이 같은 파일로 옮겼을 때만 쓴다",
     S3,
     [chk('app03 의 백킹이 golden-2026-12.qcow2(qcow2)다',
          f'j=$(qemu-img info --output=json {V}/app03.qcow2 2>/dev/null); echo "$j" | grep -q "\\"backing-filename\\": \\"\\(.*/\\)\\?golden-2026-12.qcow2\\"" && echo "$j" | grep -q "\\"backing-filename-format\\": \\"qcow2\\""'),
      chk('게스트가 보는 내용이 옮기기 전과 같다', f'qemu-img compare -q {V}/app03.qcow2 /var/tmp/.lab_ref.qcow2'),
      chk('골든 이미지 두 파일은 그대로다', f'cd {V} && md5sum -c --quiet /var/tmp/.lab_md5 >/dev/null 2>&1')])

b.nt('DB 디스크를 공간을 미리 잡은 qcow2 로 바꾸기',
     INTRO + f'`{V}/db02.qcow2` 는 쓸 때마다 공간을 받아 오는 씬(thin) qcow2 입니다. 호스트 디스크가 차면 DB 쓰기 도중 VM 이 멈출 수 있어, DB 디스크는 '
     f'**가상 크기만큼 호스트 공간을 미리 잡아 둔** qcow2 로 쓰기로 했습니다. 같은 내용의 `{V}/db02-thick.qcow2` 를 만드세요. '
     '`qemu-img info` 의 disk size 가 virtual size 이상이어야 합니다. 원본 **db02.qcow2 는 그대로** 두세요(전환이 끝나면 따로 지웁니다).',
     'qcow2 를 만들거나 변환할 때 `-o preallocation=…` 을 줄 수 있습니다. off(기본)·metadata 는 데이터 공간을 잡지 않고, falloc 은 파일시스템에 공간만 예약하고, full 은 0 을 실제로 씁니다. '
     '`qemu-img convert -O qcow2 -o preallocation=… 원본 결과` 로 바꾸고 `qemu-img info` 로 크기를 확인하세요.',
     f"cd {V}\nqemu-img info db02.qcow2 | grep size\n"
     "qemu-img convert -O qcow2 -o preallocation=falloc db02.qcow2 db02-thick.qcow2\n"
     "qemu-img info db02-thick.qcow2 | grep size\nqemu-img compare db02.qcow2 db02-thick.qcow2\n\n"
     "# metadata 는 L2 표 같은 메타데이터만 미리 만들어 쓰기 속도는 조금 낫지만 공간은 잡지 않는다\n"
     "# falloc 은 빠르고 full 은 0 을 다 쓰느라 느리다. 다만 이미지가 놓인 저장소 자체가 씬(씬 LVM·중복 제거 스토리지 등)이면 그 아래 공간까지 보장되지는 않는다\n"
     "# 미리 잡은 디스크도 내부 스냅샷을 찍으면 그 뒤 쓰기에 공간을 더 쓴다",
     S4,
     [chk('db02-thick.qcow2 가 qcow2 이고 내용이 원본과 같다',
          f'qemu-img info {V}/db02-thick.qcow2 2>/dev/null | grep -q "^file format: qcow2" && qemu-img compare -q {V}/db02.qcow2 {V}/db02-thick.qcow2 && ! qemu-img info --output=json {V}/db02-thick.qcow2 | grep -q backing-filename'),
      chk('가상 크기만큼 공간을 미리 잡았다',
          f'j=$(qemu-img info --output=json {V}/db02-thick.qcow2 2>/dev/null); v=$(echo "$j" | {JSZ % "virtual-size"}); a=$(echo "$j" | {JSZ % "actual-size"}); '
          f'[ -n "$v" ] && [ -n "$a" ] && [ "$v" = "$(qemu-img info --output=json {V}/db02.qcow2 | {JSZ % "virtual-size"})" ] && [ "$a" -ge "$v" ]'),
      chk('원본 db02.qcow2 는 그대로다', f'cd {V} && md5sum -c --quiet /var/tmp/.lab_md5 >/dev/null 2>&1')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/vm
cat note.txt
qemu-img snapshot -l web03.qcow2

# 패치한 날(2026-12-10)보다 앞선 것 가운데 마지막을 꺼낸다
mkdir -p export
qemu-img convert -l snapshot.name=auto-2026-12-09 -O qcow2 web03.qcow2 export/web03-before-patch.qcow2
qemu-img info export/web03-before-patch.qcow2

# convert -l 은 원본을 바꾸지 않고 그 시점의 내용만 읽어 새 파일을 만든다. 결과 파일에는 스냅샷이 없다
# 복사해서 snapshot -a 로 되돌린 뒤 convert 해도 같지만, 원본에 snapshot -a 를 하면 지금 데이터가 사라진다''',
})

if __name__ == '__main__':
    preview(b)
