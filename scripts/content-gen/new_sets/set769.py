import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 769: 단원 58(운영 실습과 systemd)의 짝 실습. 이 분야에서 rpm·dnf 는 입문 조회(24·538: -qf, -qc, dnf history 로 지운 사람 찾기, 한 파일의 rpm -V)뿐이고,
#   "서버 상태에서 이상한 점을 가려내는" 실습이 없다. 이미지는 etude-linux-systemd(Rocky 9, 실제 systemd). 저장소 네트워크는 쓰지 않고 rpm 데이터베이스와 로컬 파일만 쓴다
#   (dnf provides·dnf upgrade 같은 저장소 조회는 오프라인에서 되지 않아 일부러 뺐다).
# 비교한 기존 세트 (리눅스 terminal 전체 + quiz 제목, 형제 세트 641~768):
#   24(패키지 개수·버전·rpm -qf 한 개·-ql·-qi 라이선스·/etc/profile 한 파일의 rpm -V), 538(dnf info installed·rpm -qf·rpm -qc·dnf remove --assumeno·dnf history info 로 누가 지웠나),
#   539(Ubuntu dpkg 와 rpm 대응 읽기), 644(rpm -qf 한 개·버전), 518(Ubuntu apt 설치 실패), 515(서비스가 안 뜰 때 203/EXEC 등), 382(drop-in 새로 만들기·EnvironmentFile),
#   516·577·708(삭제됐는데 열린 파일·실행 중 파일 교체), 543·544·652·711·761(권한·setuid·capability 읽기와 부여), 648(두 서버 패키지 목록 comm).
# 새 각도 (같은 도구·같은 상황이 없음을 DB 검색으로 확인: rpmnew, rpmsave, gpgcheck, changelog, not owned, setperms, rpm -Va, whatprovides 는 0건):
#   1) rpm -Va 전체 목록에서 "설정 파일이 아니면서 내용(5)이 달라진 파일"만 가리기 (24 는 /etc/profile 한 파일이 달라졌는지만 봄. 여기는 설정 변경·모드만 변경·시각만 변경·capability(P) 잡음 속에서 가림),
#   2) 모드·소유자가 어긋난 파일을 패키지 기본값으로 되돌리되, 변경 기록에 승인된 것은 남기기 (setugids 가 setuid 비트를 지우므로 순서까지 생각),
#   3) 패키지에 속하지 않은 실행 파일 가려내기 (rpm -qf 를 한 파일씩이 아니라 폴더 전체에. 내용이 바뀐 파일은 소속이 있다는 함정),
#   4) rpm -q --changelog 로 백포트된 CVE 인지 가리기 (버전 번호로는 알 수 없음, 패키지를 잘못 짝지은 항목 포함),
#   5) 업그레이드 뒤 남은 .rpmnew 를 현재 설정과 나란히 읽고 합치기 (이미지에 diff 가 없다) (로컬 값 유지·이름이 바뀐 키 옮기기·제거된 키 지우기),
#   6) /etc/yum.repos.d 에서 gpgcheck=0 인데 실제로 켜진 저장소 가리기 (enabled 기본값, [main] 상속, 꺼진 저장소 함정),
#   7) 패키지가 설치한 유닛 파일을 손으로 고친 것을 rpm -Va 로 찾아 원본으로 되돌리고 drop-in 으로 옮기기 (382 는 drop-in 만들기, 여기는 발견·원복).
# 샌드박스 한계: dnf provides/upgrade/download 는 저장소가 필요해 쓰지 않음, rpmbuild 가 없어 .rpmnew 는 실제 업그레이드 없이 실제 형식의 파일을 setup 이 만든다
#   (.rpmnew/.rpmsave 의 동작은 별도 컨테이너에서 rpmbuild 로 패키지를 만들어 직접 확인함). rpm --setperms 는 nodocs 이미지라 없는 문서 파일에 chmod 오류를 많이 내고 종료 코드 1 이다(동작은 정상).

# rpm -Va 한 줄: 앞 9칸 = S M 5 D L U G T P 검사 결과, 공백 두 칸, 속성 문자(c 설정, d 문서 ...) 또는 공백, 공백, 경로 (경로는 14번째 칸부터)
AWK5 = r"""awk 'substr($0,3,1)=="5" && substr($0,12,1)==" " {print substr($0,14)}'"""

b = SetBuilder(769, 'RPM 패키지 점검 상황집: 달라진 파일·권한·소속 없는 파일·CVE·저장소 서명',
               'dnf 로 설치·제거하는 법이 아니라, 서버의 rpm 데이터베이스와 파일을 대조해 이상한 점을 가려냅니다. rpm -Va 로 내용이 바뀐 실행 파일 찾기, 어긋난 권한 되돌리기, 패키지 소속이 없는 파일, changelog 로 패치 여부 확인, .rpmnew 병합, 서명 검사가 꺼진 저장소, 직접 고친 유닛 파일 정리까지 다룹니다.',
               'linux-systemd', '리눅스', 58, 90, '📦',
               [{"title": "rpm 매뉴얼 (verify, query, setperms)", "url": "https://man7.org/linux/man-pages/man8/rpm.8.html"}, {"title": "systemd.unit: drop-in 파일", "url": "https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html"}], 769)

# 1 ---------------------------------------------------------------
EXP1 = "export LC_ALL=C; rpm -Va >/tmp/.q1.all 2>/dev/null; " + AWK5 + " /tmp/.q1.all | sort > /tmp/.q1.exp; sort -u /tmp/q1.txt > /tmp/.q1.got 2>/dev/null; "
b.nt('원본과 내용이 달라진 파일 중 설정 파일이 아닌 것',
     '보안 점검 중입니다. 설치된 패키지의 파일 가운데 **원본과 내용이 달라졌는데 설정 파일이 아닌 것**은 누군가 프로그램 자체를 바꿨을 수 있어 가장 먼저 봐야 합니다. (설정 파일은 관리자가 고쳐 쓰는 것이 정상입니다.)\n\n그런 파일의 경로를 `rpm` 이 보여 주는 경로 그대로 **`/tmp/q1.txt`** 에 한 줄에 하나씩 적으세요. 권한이나 수정 시각만 달라진 파일은 포함하지 않습니다.',
     '설치된 모든 패키지의 파일을 원본과 대조하는 rpm 옵션이 있습니다(`rpm --help` 의 Verify 부분). 결과 줄의 앞 9칸은 "무엇이 달라졌는지", 그 뒤 한 글자는 파일 종류(설정 파일 등)를 뜻합니다.',
     "rpm -Va 2>/dev/null\nrpm -Va 2>/dev/null | awk 'substr($0,3,1)==\"5\" && substr($0,12,1)==\" \" {print substr($0,14)}' > /tmp/q1.txt\ncat /tmp/q1.txt\n\n# 앞 9칸의 세 번째 자리가 5 면 파일 내용(해시)이 다르다. 그 뒤 한 글자가 c 면 설정 파일이라 정상 변경일 수 있고, 비어 있으면 실행 파일 같은 일반 파일이다.\n# M(모드)·T(시각)만 다른 줄과 P(capability) 줄은 내용이 바뀐 것이 아니므로 뺀다",
     "rm -f /tmp/q1.txt /tmp/.q1.*; printf '\\0' >> /usr/bin/nl; printf '\\0' >> /usr/bin/column; touch -d 2020-01-01 /usr/bin/tac; chmod 700 /usr/bin/cut; echo '# tweak' >> /etc/profile; echo '# tweak' >> /etc/logrotate.conf; true",
     [chk('경로가 한 줄에 하나씩 적혀 있다', '[ -s /tmp/q1.txt ] && ! grep -qv "^/" /tmp/q1.txt'),
      chk('설정 파일이나 권한·시각만 다른 파일이 섞이지 않았다', EXP1 + 'comm -13 /tmp/.q1.exp /tmp/.q1.got > /tmp/.q1.extra; [ -s /tmp/.q1.exp ] && [ ! -s /tmp/.q1.extra ]; r=$?; rm -f /tmp/.q1.*; exit $r'),
      chk('내용이 달라진 일반 파일을 빠짐없이 적었다', EXP1 + 'comm -23 /tmp/.q1.exp /tmp/.q1.got > /tmp/.q1.miss; [ -s /tmp/.q1.exp ] && [ ! -s /tmp/.q1.miss ]; r=$?; rm -f /tmp/.q1.*; exit $r')])

# 2 ---------------------------------------------------------------
b.nt('chmod 사고 뒤 일반 계정이 su·mount 를 못 쓴다 (승인된 변경은 남기기)',
     '어제 누군가 권한을 만지다 사고를 냈습니다. 일반 계정이 `su`, `mount`, `chage` 를 쓰지 못한다는 신고가 들어왔습니다. 파일 내용은 그대로이고 **모드나 소유자만** 패키지가 정한 값에서 벗어났습니다.\n\n패키지 기본값과 다른 파일을 찾아 되돌리세요. 단, **`/root/change-log.txt` 에 승인된 변경으로 적힌 것은 그대로 둡니다.** (이 서버에서는 패키지를 다시 내려받을 수 없으므로 재설치는 쓸 수 없습니다. 파일 내용은 건드리지 마세요.)',
     '`rpm -V 패키지` 의 앞 9칸 중 M 은 모드, U 는 소유자, G 는 그룹이 다르다는 뜻입니다. rpm 에는 패키지 기본 모드와 소유자를 파일에 다시 적용하는 옵션이 따로 있고, 한 패키지만 골라 쓸 수도 있습니다. 소유자를 바꾸면 setuid 비트가 지워질 수 있으니 순서를 확인하세요. 이 서버에는 문서 파일이 없어 "No such file or directory" 오류가 수백 줄 나오고 종료 코드가 1 이어도 정상 동작이니, 결과는 `rpm -V` 로 확인하세요.',
     "cat /root/change-log.txt\nrpm -V util-linux util-linux-core shadow-utils rsyslog 2>/dev/null\n\n# 어긋난 패키지 파일의 소유자와 모드를 패키지 기본값으로 되돌린다 (소유자 먼저, 모드 나중)\nrpm --setugids util-linux util-linux-core shadow-utils >/dev/null 2>&1\nrpm --setperms util-linux util-linux-core shadow-utils >/dev/null 2>&1\n\n# --setperms 는 승인된 변경(newgrp)까지 되돌렸으므로 다시 적용한다. rsyslog.conf 는 건드리지 않았으니 그대로다\nchmod 4750 /usr/bin/newgrp\nrpm -V util-linux util-linux-core shadow-utils 2>/dev/null",
     "chmod 755 /usr/bin/mount; chown nobody:nobody /usr/bin/su; chmod 777 /usr/bin/su; chmod 755 /usr/bin/chage; chmod 4750 /usr/bin/newgrp; chmod 600 /etc/rsyslog.conf\n"
     "cat > /root/change-log.txt <<'EOF'\n# 보안 점검 조치 기록 (승인된 변경만 적는다)\n2026-11-18  /etc/rsyslog.conf  권한 600 으로 축소 (로그 설정 노출 방지)\n2026-11-19  /usr/bin/newgrp  권한 4750 으로 축소 (일반 계정 사용 금지, 보안팀 승인)\nEOF\n",
     [chk('su·mount·chage 의 모드와 소유자가 원래대로다', 'for f in su mount chage; do [ "$(stat -c "%a %U %G" /usr/bin/$f)" = "4755 root root" ] || exit 1; done'),
      chk('승인된 변경은 그대로 남아 있다', '[ "$(stat -c "%a %U %G" /usr/bin/newgrp)" = "4750 root root" ] && [ "$(stat -c "%a %U %G" /etc/rsyslog.conf)" = "600 root root" ]'),
      chk('파일 내용은 건드리지 않았다', 'rpm -V util-linux util-linux-core shadow-utils rsyslog 2>/dev/null > /tmp/.q2.v; ! grep -E "/usr/bin/(su|mount|chage|newgrp)$|/etc/rsyslog.conf$" /tmp/.q2.v | awk \'substr($0,1,1)=="S" || substr($0,3,1)=="5"\' | grep -q .; r=$?; rm -f /tmp/.q2.v; exit $r'),
      chk('그 밖의 파일에는 어긋남이 새로 생기지 않았다', 'rpm -V util-linux util-linux-core shadow-utils rsyslog 2>/dev/null > /tmp/.q2.v; ! grep -vE "/usr/bin/newgrp$|/etc/rsyslog.conf$" /tmp/.q2.v | awk \'substr($0,2,1)=="M" || substr($0,6,1)=="U" || substr($0,7,1)=="G"\' | grep -q .; r=$?; rm -f /tmp/.q2.v; exit $r')])

# 3 ---------------------------------------------------------------
EXP3 = "export LC_ALL=C; ls -d /usr/bin/* /usr/sbin/* 2>/dev/null | xargs rpm -qf > /tmp/.q3.o 2>&1; sed -n 's/^file \\(.*\\) is not owned by any package$/\\1/p' /tmp/.q3.o | sort > /tmp/.q3.exp; sort -u /tmp/q3.txt > /tmp/.q3.got 2>/dev/null; "
b.nt('패키지가 준 적 없는 실행 파일 찾기',
     '서버를 인수받았는데 `/usr/bin` 과 `/usr/sbin` 에 누가 직접 놓은 파일이 섞여 있다는 인수인계 메모가 있습니다. 목록은 없습니다. 이 두 폴더에서 **어느 패키지에도 속하지 않은 파일**(심볼릭 링크 포함)의 경로를 **`/tmp/q3.txt`** 에 한 줄에 하나씩 적으세요.\n\n(패키지 파일을 손으로 고친 흔적이 있어도, 패키지가 준 파일이면 목록에 넣지 않습니다.)',
     '파일 하나가 어느 패키지 것인지는 `rpm -q` 의 파일 옵션으로 묻습니다. 여러 파일을 한 번에 물어도 되고, 소속이 없는 파일에는 정해진 문장으로 답합니다.',
     "ls -d /usr/bin/* /usr/sbin/* | xargs rpm -qf 2>&1 | grep 'is not owned'\nls -d /usr/bin/* /usr/sbin/* | xargs rpm -qf 2>&1 | awk '/is not owned by any package/ {print $2}' > /tmp/q3.txt\ncat /tmp/q3.txt\n\n# 소속이 있는 파일은 패키지 이름이 나오고, 없는 파일은 'file 경로 is not owned by any package' 가 나온다. 내용이 바뀐 파일도 소속은 있으므로 여기 나오지 않는다",
     "rm -f /tmp/q3.txt /tmp/.q3.*; printf '#!/bin/sh\\necho sync\\n' > /usr/bin/syncdb; chmod 755 /usr/bin/syncdb; cp /usr/bin/cut /usr/sbin/rotate-snap; ln -sf /usr/bin/ls /usr/bin/lg; printf '#!/bin/sh\\ndf -h\\n' > /usr/sbin/chkdisk; chmod 755 /usr/sbin/chkdisk; printf '\\0' >> /usr/bin/tsort; true",
     [chk('경로가 한 줄에 하나씩 적혀 있다', '[ -s /tmp/q3.txt ] && ! grep -qv "^/" /tmp/q3.txt'),
      chk('패키지가 준 파일이 섞이지 않았다', EXP3 + 'comm -13 /tmp/.q3.exp /tmp/.q3.got > /tmp/.q3.extra; [ -s /tmp/.q3.exp ] && [ ! -s /tmp/.q3.extra ]; r=$?; rm -f /tmp/.q3.*; exit $r'),
      chk('소속 없는 파일을 빠짐없이 적었다', EXP3 + 'comm -23 /tmp/.q3.exp /tmp/.q3.got > /tmp/.q3.miss; [ -s /tmp/.q3.exp ] && [ ! -s /tmp/.q3.miss ]; r=$?; rm -f /tmp/.q3.*; exit $r')])

# 4 ---------------------------------------------------------------
LIST4 = """openssl-libs CVE-2024-12797
openssl-libs CVE-2025-4802
curl-minimal CVE-2025-9086
curl-minimal CVE-2024-6197
bash CVE-2022-3715
bash CVE-2024-12797
glibc CVE-2025-4802
systemd CVE-2024-2398
"""
EXP4 = ("export LC_ALL=C; cat > /tmp/.q4.list <<'EOF'\n" + LIST4 + "EOF\n: > /tmp/.q4.exp; "
        "while read p c; do rpm -q --changelog \"$p\" > /tmp/.q4.cl 2>/dev/null; grep -qw -- \"$c\" /tmp/.q4.cl || echo \"$p $c\" >> /tmp/.q4.exp; done < /tmp/.q4.list; sort -o /tmp/.q4.exp /tmp/.q4.exp; "
        "sed -e 's/[[:space:]][[:space:]]*/ /g' -e 's/^ //' -e 's/ $//' /tmp/q4.txt 2>/dev/null | sort -u > /tmp/.q4.got; ")
b.nt('버전 번호만 보고 신고된 취약점, 변경 이력으로 가리기',
     '취약점 스캐너가 이 서버의 패키지 버전 번호만 보고 8건을 "취약" 으로 보고했습니다(`/srv/lab/scan-report.txt`, 한 줄이 `패키지 CVE번호`). RHEL 계열은 보안 수정을 버전 번호를 올리지 않고 옛 버전에 패치로 넣는 경우가 많아, 버전만으로는 알 수 없습니다.\n\n그래서 먼저 변경 이력에 CVE 번호가 나오는지로 보고서를 나눕니다. **그 패키지의 변경 이력에서 CVE 번호를 찾을 수 없어 더 알아봐야 하는 항목**만 보고서의 줄 그대로 **`/tmp/q4.txt`** 에 한 줄에 하나씩 적으세요. (번호가 없다고 모두 취약한 것은 아닙니다. 스캐너가 패키지를 잘못 짝지은 항목도 있을 수 있습니다.)',
     '설치된 패키지의 변경 이력은 rpm 의 질의 옵션으로 볼 수 있고, 저장소에 접속할 필요가 없습니다. 이력이 길면 CVE 번호로 거르세요. 항목마다 "그 줄의 패키지" 의 이력을 봐야 합니다.',
     "cat /srv/lab/scan-report.txt\nrpm -q --changelog openssl-libs | grep CVE\nwhile read p c; do\n  rpm -q --changelog \"$p\" | grep -qw \"$c\" || echo \"$p $c\"\ndone < /srv/lab/scan-report.txt > /tmp/q4.txt\ncat /tmp/q4.txt\n\n# changelog 에 CVE 번호가 있으면 그 수정이 이미 들어온 것이다. 번호가 없으면 아직 반영되지 않았거나, 그 패키지의 문제가 아닌 것이다",
     "rm -rf /srv/lab /tmp/q4.txt /tmp/.q4.*; mkdir -p /srv/lab; cat > /srv/lab/scan-report.txt <<'EOF'\n" + LIST4 + "EOF\n",
     [chk('한 줄에 하나씩 보고서 형식으로 적혀 있다', '[ -s /tmp/q4.txt ] && ! grep -qvE "^[a-z0-9._+-]+[[:space:]]+CVE-[0-9]+-[0-9]+[[:space:]]*$" /tmp/q4.txt'),
      chk('이력에 번호가 있는 항목이 섞이지 않았다', EXP4 + 'comm -13 /tmp/.q4.exp /tmp/.q4.got > /tmp/.q4.extra; [ -s /tmp/.q4.exp ] && [ ! -s /tmp/.q4.extra ]; r=$?; rm -f /tmp/.q4.*; exit $r'),
      chk('이력에서 찾을 수 없는 항목을 빠짐없이 적었다', EXP4 + 'comm -23 /tmp/.q4.exp /tmp/.q4.got > /tmp/.q4.miss; [ -s /tmp/.q4.exp ] && [ ! -s /tmp/.q4.miss ]; r=$?; rm -f /tmp/.q4.*; exit $r')])

# 5 ---------------------------------------------------------------
CONF5 = """# agentd 설정 (운영)
node_id = node-$T
listen = 192.0.2.10:8443
workers = 16
log_level = warn
data_dir = /data/agentd
legacy_mode = on
proxy = http://198.51.100.7:3128
"""
NEW5 = """# agentd 2.0 기본 설정
# 2.0 변경 사항
#  - listen 은 bind 로 이름이 바뀌었다 (값 형식은 같다)
#  - legacy_mode 는 제거되었다
#  - tls_min_version, metrics_port 가 새로 생겼다
node_id = changeme
bind = 0.0.0.0:8443
workers = 4
log_level = info
data_dir = /var/lib/agentd
tls_min_version = 1.2
metrics_port = 9100
"""
NORM5 = "norm() { sed -e 's/#.*//' -e 's/[[:space:]]*=[[:space:]]*/=/' -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' /etc/agentd/agentd.conf | grep -v '^$' | LC_ALL=C sort; }; T=$(cat /var/lib/.lab/t5); norm > /tmp/.q5.got; "
b.nt('업그레이드 뒤 남은 .rpmnew 와 내 설정 합치기',
     '`agentd` 패키지를 업그레이드했더니 설정 파일 `/etc/agentd/agentd.conf` 는 그대로인데 옆에 **`agentd.conf.rpmnew`**(새 버전의 기본 설정)가 생겼습니다. (실습 환경에는 서비스가 없고 파일만 있습니다.)\n\n새 버전이 요구하는 설정을 반영하면서 **우리가 바꿔 쓰던 값은 그대로** 두도록 `/etc/agentd/agentd.conf` 를 합치세요. 새 파일의 맨 위 변경 사항 주석을 따르고, 변경 사항에 언급되지 않은 우리 쪽 설정은 유지합니다. 합친 뒤에는 `.rpmnew` 파일을 남기지 마세요. (설정은 `키 = 값` 한 줄씩이며 공백은 상관없습니다.)',
     '두 파일을 나란히 읽어(`cat` 으로 둘 다 출력하세요. 이 서버에는 `diff` 가 없습니다) 무엇이 다른지 먼저 파악하세요. 새 파일을 통째로 복사하면 우리 값이 사라집니다. 이름이 바뀐 설정은 값을 새 이름으로 옮겨야 합니다.',
     "cat /etc/agentd/agentd.conf /etc/agentd/agentd.conf.rpmnew\n\n# 이름이 바뀐 listen 은 bind 로 옮기고, 제거된 legacy_mode 는 지우고, 새로 생긴 설정만 가져온다\nsed -i -e 's/^listen = /bind = /' -e '/^legacy_mode/d' /etc/agentd/agentd.conf\nprintf 'tls_min_version = 1.2\\nmetrics_port = 9100\\n' >> /etc/agentd/agentd.conf\nrm /etc/agentd/agentd.conf.rpmnew\ncat /etc/agentd/agentd.conf\n\n# 우리 값(node_id, workers, log_level, data_dir, proxy)은 그대로 두고 새 기본값으로 덮지 않는다\n# legacy_mode 는 지우거나 주석 처리해도 인정한다(채점은 주석을 무시한다)",
     "rm -rf /etc/agentd /var/lib/.lab; mkdir -p /etc/agentd /var/lib/.lab; T=$(date +%s%N); echo $T > /var/lib/.lab/t5\n"
     "cat > /etc/agentd/agentd.conf <<EOF\n" + CONF5 + "EOF\ncat > /etc/agentd/agentd.conf.rpmnew <<'EOF'\n" + NEW5 + "EOF\n",
     [chk('우리가 바꿔 쓰던 값이 유지됐다', NORM5 + 'for kv in "node_id=node-$T" workers=16 log_level=warn data_dir=/data/agentd proxy=http://198.51.100.7:3128; do grep -qx -- "$kv" /tmp/.q5.got || { rm -f /tmp/.q5.got; exit 1; }; done; rm -f /tmp/.q5.got'),
      chk('새 버전이 추가한 설정이 들어 있다', NORM5 + 'grep -qx tls_min_version=1.2 /tmp/.q5.got && grep -qx metrics_port=9100 /tmp/.q5.got; r=$?; rm -f /tmp/.q5.got; exit $r'),
      chk('이름이 바뀌거나 없어진 옛 설정이 정리됐다', NORM5 + 'grep -qx bind=192.0.2.10:8443 /tmp/.q5.got && ! grep -qE "^(listen|legacy_mode)=" /tmp/.q5.got; r=$?; rm -f /tmp/.q5.got; exit $r'),
      chk('설정에 중복·불필요한 항목이 없다', NORM5 + 'printf "bind=192.0.2.10:8443\\ndata_dir=/data/agentd\\nlog_level=warn\\nmetrics_port=9100\\nnode_id=node-%s\\nproxy=http://198.51.100.7:3128\\ntls_min_version=1.2\\nworkers=16\\n" "$T" | LC_ALL=C sort > /tmp/.q5.exp; [ "$(cat /tmp/.q5.got)" = "$(cat /tmp/.q5.exp)" ]; r=$?; rm -f /tmp/.q5.got /tmp/.q5.exp; exit $r'),
      chk('남은 .rpmnew 가 없다', '[ -z "$(ls /etc/agentd/*.rpmnew 2>/dev/null)" ]')])

# 6 ---------------------------------------------------------------
REPOS6 = r"""rm -f /etc/yum.repos.d/corp-tools.repo /etc/yum.repos.d/vendor-agent.repo /etc/yum.repos.d/snapshot.repo /etc/yum.repos.d/mirror-cache.repo /etc/yum.repos.d/internal-ci.repo /etc/yum.repos.d/metadata-mirror.repo /tmp/q6.txt /tmp/.q6.*
cat > /etc/yum.repos.d/corp-tools.repo <<'EOF'
[corp-tools]
name=Corp Tools
baseurl=http://repo.example.com/corp/tools/
enabled=1
gpgcheck=0
EOF
cat > /etc/yum.repos.d/vendor-agent.repo <<'EOF'
[vendor-agent]
name=Vendor Agent
baseurl=http://repo.example.com/vendor/agent/
enabled=1
gpgcheck=1
gpgkey=http://repo.example.com/vendor/RPM-GPG-KEY

[vendor-agent-beta]
name=Vendor Agent Beta
baseurl=http://repo.example.com/vendor/agent-beta/
enabled = 1
gpgcheck = 0
EOF
cat > /etc/yum.repos.d/snapshot.repo <<'EOF'
[snapshot-2025q4]
name=Snapshot 2025Q4
baseurl=http://repo.example.com/snapshot/2025q4/
enabled=0
gpgcheck=0
EOF
cat > /etc/yum.repos.d/mirror-cache.repo <<'EOF'
[mirror-cache]
name=Mirror Cache
baseurl=http://repo.example.com/mirror/
enabled=1
#gpgcheck=0
EOF
cat > /etc/yum.repos.d/internal-ci.repo <<'EOF'
[internal-ci]
name=Internal CI
baseurl=http://repo.example.com/ci/
gpgcheck=0
EOF
cat > /etc/yum.repos.d/metadata-mirror.repo <<'EOF'
[metadata-mirror]
name=Metadata Mirror
baseurl=http://repo.example.com/meta/
enabled=1
gpgcheck=1
repo_gpgcheck=0
EOF
"""
EXP6 = "export LC_ALL=C; printf 'corp-tools\\nvendor-agent-beta\\ninternal-ci\\n' | sort > /tmp/.q6.exp; sed -e 's/[[:space:]]*$//' -e 's/^[[:space:]]*//' /tmp/q6.txt 2>/dev/null | grep -v '^$' | sort -u > /tmp/.q6.got; "
b.nt('패키지 서명 검사를 하지 않고 쓰이는 저장소 찾기',
     '보안 감사에서 "서버의 패키지 저장소 중 **설치할 패키지의 서명(`gpgcheck`)을 검사하지 않으면서 실제로 켜져 있는** 곳" 을 모두 보고하라고 합니다. 저장소 설정은 `/etc/yum.repos.d/` 아래 여러 파일에 흩어져 있고, 한 파일에 저장소가 여럿 들어 있기도 합니다. 지금은 이 서버에서 네트워크로 저장소에 접속할 수 없습니다.\n\n그런 저장소의 **id**(대괄호 안의 이름)를 **`/tmp/q6.txt`** 에 한 줄에 하나씩 적으세요. 이번 작업은 보고만 하고 설정 파일은 고치지 않습니다.',
     '설정 파일의 키는 저장소 구역(`[id]`)마다 따로 적용됩니다. 구역에 키가 없으면 dnf 의 기본값이나 `/etc/dnf/dnf.conf` 의 `[main]` 값을 따르고, 주석 줄은 아무 효과가 없습니다. 켜진 저장소 id 목록은 저장소에 접속하지 않고도 `dnf` 로 볼 수 있습니다.',
     "dnf repolist          # 켜진 저장소 id (접속하지 않고도 나온다)\ngrep -H -E '^\\[|^enabled|^gpgcheck' /etc/yum.repos.d/*.repo | grep -v '^/etc/yum.repos.d/rocky'\ncat /etc/dnf/dnf.conf   # 이 이미지의 [main] 에는 gpgcheck=1 이 있다\n\n# 켜진 저장소 중 gpgcheck 가 0 인 것: enabled 줄이 없으면 켜진 것이고, gpgcheck 줄이 없으면 [main] 값(1)을 따른다\nprintf 'corp-tools\\nvendor-agent-beta\\ninternal-ci\\n' > /tmp/q6.txt",
     REPOS6 + "mkdir -p /var/lib/.lab; md5sum /etc/yum.repos.d/*.repo > /var/lib/.lab/repo.md5; true",
     [chk('저장소 id 가 한 줄에 하나씩 적혀 있다', '[ -s /tmp/q6.txt ] && ! grep -qE "[][=/]" /tmp/q6.txt'),
      chk('서명 검사를 하지 않는 저장소를 빠짐없이 적었다', EXP6 + 'comm -23 /tmp/.q6.exp /tmp/.q6.got > /tmp/.q6.miss; [ ! -s /tmp/.q6.miss ]; r=$?; rm -f /tmp/.q6.*; exit $r'),
      chk('저장소 설정 파일은 고치지 않았다', 'md5sum -c --quiet /var/lib/.lab/repo.md5 >/dev/null 2>&1'),
      chk('꺼져 있거나 서명을 검사하는 저장소가 섞이지 않았다', EXP6 + 'comm -13 /tmp/.q6.exp /tmp/.q6.got > /tmp/.q6.extra; [ ! -s /tmp/.q6.extra ]; r=$?; rm -f /tmp/.q6.*; exit $r')])

# 7 ---------------------------------------------------------------
UNITF = "/usr/lib/systemd/system/rsyslog.service"
b.nt('패키지 업데이트에 덮어써질 수 있는 유닛 파일 손수정',
     '패키지 업데이트를 하면 `/usr/lib/systemd/system/` 아래의 유닛 파일은 패키지 원본으로 덮어써집니다. 그런데 누군가 이 폴더의 서비스 유닛 파일 **하나를 직접 고쳐 둔** 것 같습니다. 어느 유닛인지, 무엇을 넣었는지 기록이 없습니다.\n\n1. 패키지 원본과 달라진 유닛 파일을 찾아, 손으로 넣은 줄을 지워 **패키지 원본 내용으로 되돌리세요.**\n2. 같은 설정이 계속 적용되도록 `/etc/systemd/system/` 아래 **drop-in** 으로 옮기고 systemd 가 읽게 하세요.',
     '설치된 패키지 파일 중 `/usr/lib/systemd/system` 에서 달라진 것을 `rpm` 의 검증으로 찾습니다. 손으로 넣은 줄은 주석과 함께 눈에 띕니다. drop-in 은 `유닛이름.service.d/` 폴더 안의 `.conf` 파일이고, 파일을 만든 뒤 systemd 에 알려 줘야 합니다.',
     "rpm -Va 2>/dev/null | grep systemd/system\nsed -n '/Restart=/,/Restrict/p' /usr/lib/systemd/system/rsyslog.service\n\n# 손으로 넣은 두 줄(주석과 TimeoutStopSec)을 지워 원본으로 되돌린다\nsed -i -e '/(ops)/d' -e '/^TimeoutStopSec=20$/d' /usr/lib/systemd/system/rsyslog.service\nmkdir -p /etc/systemd/system/rsyslog.service.d\nprintf '[Service]\\nTimeoutStopSec=20\\n' > /etc/systemd/system/rsyslog.service.d/override.conf\nsystemctl daemon-reload\nsystemctl show -p TimeoutStopUSec rsyslog\nrpm -V rsyslog",
     "f=" + UNITF + "; rm -rf /etc/systemd/system/rsyslog.service.d; sed -i -e '/(ops)/d' -e '/^TimeoutStopSec=20$/d' $f; sed -i '/^Restart=on-failure$/a\\\n# 종료가 길어져 대기 시간을 줄임 (ops)\\\nTimeoutStopSec=20' $f; systemctl daemon-reload; true",
     [chk('패키지 원본 유닛 파일이 원래 내용이다', 'out=$(rpm -V rsyslog 2>/dev/null | grep "system/rsyslog.service$"); [ -z "$out" ] || { [ "$(echo "$out" | cut -c1)" = . ] && [ "$(echo "$out" | cut -c3)" = . ]; }'),
      chk('같은 종료 대기 시간이 systemd 에 읽혀 적용되고 있다', '[ "$(systemctl show -p NeedDaemonReload --value rsyslog)" = no ] && [ "$(systemctl show -p TimeoutStopUSec --value rsyslog)" = 20s ]'),
      chk('설정이 /etc 의 drop-in 으로 옮겨졌다', 'systemctl show -p DropInPaths --value rsyslog | grep -q "/etc/systemd/system/rsyslog.service.d/.*[.]conf" && [ "$(systemctl show -p FragmentPath --value rsyslog)" = ' + UNITF + ' ]')])

# 8 ---------------------------------------------------------------
b.choice('업그레이드 뒤 설정이 기본값으로 돌아가고 .rpmsave 가 생겼다',
         '`/etc/agentd/agentd.conf` 를 손봐서 쓰던 서버에서 패키지를 업그레이드했습니다. 서비스가 갑자기 기본 동작을 하고, 열어 보니 `agentd.conf` 가 패키지 기본 내용으로 바뀌어 있습니다. 옆에는 `agentd.conf.rpmsave` 파일이 생겼습니다. 무슨 일일까요?',
         '`.rpmnew` 와 `.rpmsave` 중 어느 쪽이 "새 파일" 이고 어느 쪽이 "옛 파일" 인지 생각해 보세요.',
         ['교체되도록 표시된 설정 파일이라서, 수정본은 .rpmsave 로 옮겨지고 새 기본 파일이 설치됐다', '새 패키지의 기본 설정이 .rpmsave 로 따로 저장됐고, 서버는 수정한 옛 설정을 계속 쓰고 있다', '업그레이드가 중간에 실패해 되돌려졌고, .rpmsave 는 되돌리기 전 상태를 담은 임시 사본이다', 'dnf 가 업그레이드 전에 설정을 자동 백업해 둔 것이라 패키지의 설정 처리 방식과는 관계가 없다'], 0,
         '패키지가 설정 파일을 `%config(noreplace)` 로 표시하면 수정한 파일을 그대로 두고 새 기본 파일을 `.rpmnew` 로 옆에 둡니다. 단순 `%config` 로 표시했다면 수정한 옛 파일을 `.rpmsave` 로 옮기고 새 파일을 제자리에 설치하므로, 이 문제처럼 설정이 기본값으로 돌아간 것처럼 보입니다. 이때는 `.rpmsave` 에서 우리 값을 새 파일로 옮겨야 합니다. (패키지를 `rpm -e` 로 지울 때 수정된 설정이 .rpmsave 로 남기도 합니다. 직접 만든 패키지로 세 경우를 모두 확인했습니다.)')

# 9 ---------------------------------------------------------------
b.fill('설치 시각 순서와 트랜잭션 상세 보기', '장애가 시작된 시각 전후로 어떤 패키지가 바뀌었는지 찾습니다. 빈칸을 채우세요.\n- 설치된 패키지를 **설치 시각이 최근인 순서**로 3개만 보기\n- 3번 트랜잭션에서 **패키지별로 무엇이 설치·업그레이드됐는지** 자세히 보기',
       '첫째는 `rpm -qa` 에 붙이는 정렬 옵션, 둘째는 dnf 이력의 하위 명령입니다. 이력의 요약 줄만 보여 주는 명령과 자세히 보여 주는 명령이 따로 있습니다.',
       'rpm -qa --{0} | head -n 3\ndnf history {1} 3', ['last', 'whatprovides', 'info', 'list', 'undo', 'scripts'], [0, 2],
       '`rpm -qa --last` 는 설치된 패키지를 설치 시각이 최근인 순으로 보여 줍니다. `dnf history info 3` 은 3번 트랜잭션의 명령, 시각, 설치·업그레이드·제거된 패키지를 하나씩 보여 주고, `list` 는 요약 한 줄만 보여 줍니다. `undo` 는 그 트랜잭션을 되돌리는 명령이라 조사 단계에서 쓰면 안 됩니다. `--whatprovides` 는 기능을 제공하는 패키지를 묻는 옵션, `--scripts` 는 설치·제거 때 도는 스크립트를 보는 옵션입니다.')

# 10 --------------------------------------------------------------
b.order('패치 작업 중 설정 파일을 챙기는 순서', '패치 작업 시간에 서버 한 대의 패키지를 업그레이드하고 설정 변화를 처리하는 흐름입니다. 패치가 설정 파일에 남기는 변화는 패치 **전** 상태와 비교해야 알 수 있고, 서비스는 병합이 끝난 설정을 읽어야 합니다. 정상 동작 확인은 재시작한 서비스를 대상으로 합니다. 카드를 알맞은 순서로 놓으세요.',
        '무엇이 바뀌었는지는 바뀌기 전 상태가 있어야 비교됩니다. 서비스가 설정을 읽는 시점도 생각해 보세요.',
        ['현재 설정과 `.rpmnew` 를 나란히 읽고 필요한 변경을 합친다', '`dnf upgrade` 로 패치를 적용한다', '재시작한 서비스의 상태와 로그로 정상 동작을 확인한다', '`find /etc -name "*.rpmnew" -o -name "*.rpmsave"` 로 패치가 남긴 파일을 찾는다', '영향받는 서비스를 재시작해 합친 설정을 읽게 한다', '`rpm -Va` 결과를 파일로 저장해 패치 전 기준선을 남긴다'], [5, 1, 3, 0, 4, 2],
        '패치로 생기는 변화는 패치 전 상태와 비교해야 하므로 먼저 `rpm -Va` 로 기준선을 남깁니다. 그다음 `dnf upgrade` 로 적용하고, 패치가 남긴 `.rpmnew`·`.rpmsave` 를 `find` 로 찾습니다. 찾은 파일을 현재 설정과 나란히 읽고 필요한 변경을 합친 뒤, 서비스를 재시작해 합친 설정을 읽게 하고, 마지막에 재시작한 서비스의 상태와 로그로 정상 동작을 확인합니다.')

from plain_sol import plain
plain(b, {
    1: '''# rpm -Va 만 치면 2천 줄이 넘게 나온다(이 이미지에는 번역·문서 파일이 빠져 있어 missing 이 많다)
# 앞 9칸의 세 번째 자리가 5 면 내용(해시)이 다르다. 그런 줄만 본다
rpm -Va | grep '^..5'

# 경로 앞에 c 가 있는 줄은 설정 파일이라 정상 변경일 수 있다. 그 자리가 빈 줄(일반 파일)의 경로만 적는다
echo /usr/bin/nl > /tmp/q1.txt
echo /usr/bin/column >> /tmp/q1.txt

# M(모드)·T(시각)만 다른 줄과 P(capability) 줄은 내용이 바뀐 것이 아니므로 뺀다''',
    4: '''cat /srv/lab/scan-report.txt

# 보고서에 나온 패키지의 변경 이력에서 CVE 가 적힌 줄만 본다
rpm -q --changelog openssl-libs | grep CVE
rpm -q --changelog curl-minimal | grep CVE
rpm -q --changelog bash | grep CVE
rpm -q --changelog glibc | grep CVE
rpm -q --changelog systemd | grep CVE

# 보고서의 줄마다 그 패키지의 이력에 같은 번호가 있는지 견준다. 없는 줄만 적는다
echo 'openssl-libs CVE-2025-4802' > /tmp/q4.txt
echo 'curl-minimal CVE-2024-6197' >> /tmp/q4.txt
echo 'bash CVE-2024-12797' >> /tmp/q4.txt
echo 'systemd CVE-2024-2398' >> /tmp/q4.txt

# 이력에 번호가 있으면 대개 그 수정이 들어온 것이다. 번호 옆의 설명을 읽어 고쳤다는 내용인지 확인한다
# 번호가 없는 까닭은 여러 가지라, 남은 항목은 배포판의 보안 공지로 확인한다
# - 짝이 틀렸다: CVE-2025-4802 는 glibc, CVE-2024-12797 은 openssl, CVE-2024-2398 은 curl 의 취약점이다
# - 이 버전은 영향이 없다: CVE-2024-6197 은 더 새로운 curl 에만 있는 문제라 RHEL 9 의 curl 7.76 은 고칠 것이 없다
# - 패키지를 새 버전으로 통째로 올려(rebase) 고쳐졌지만 번호가 안 적혔거나, 정말 아직 고쳐지지 않았다''',
})

if __name__ == '__main__':
    preview(b)
