import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 797: 단원 54(텍스트·파일 도구 심화)의 짝 실습. 실무자가 받는 "내보낸 파일"(HR 명단·티켓 CSV·맥/윈도우 내보내기·공급사 버전 목록·스토리지 보고서)을
# 도구가 틀린 답을 내기 쉬운 모양 그대로 다루고, 결과 값으로 채점한다.
# 비교한 기존 세트 (리눅스 terminal 전체 + 형제 세트 641~795 파일의 과제·퀴즈 제목):
#  - 목록 대조: 648(패키지 comm)·691(회원 목록에 없는 주문 join -v)·718(comm 순서 퀴즈)·734(정렬 없이 새 줄)·661(메일 목록 합치기, 대소문자 소문자화)·719(join 0 채우기).
#  - 따옴표 쉼표 CSV: 734(금액 합계 스크립트, 이스케이프된 따옴표·줄바꿈은 "나오지 않음"), 754(key=value 따옴표 로그). 699(머리글 붙여 나누기), 770(안내 문구가 섞인 CSV).
#  - 패치: 370·648·659·664(.rej 수습)·655(3-way)·691·697·715·731·736 → 패치 과제는 이번에 일부러 빼고 한 개도 넣지 않았다.
#  - 인코딩: 699(EUC-KR → UTF-8, order 퀴즈), 669(UTF-8 BOM·CRLF), 719(한글 첫 글자 가리기), 676(고정폭·paste·cut).
#  - 버전: 659(sort -V 로 release-N.M 이름 정렬), 539·644(패키지 버전 조회), 769(패치된 취약점).
#  - 분할·체크섬: 643(split -l/cat/md5), 724(split -C), 719(받은 파일만 sha256sum -c), 661(curl 후 검증), 480(sha256sum -c), 181/274(퀴즈).
#  - 합계: 341·734·662 등 awk 합계(모두 작은 수), 753(서비스별 가장 최근 백업 1개, 파일 이름 기준).
#  1) HR 명단 ↔ passwd 대조: 위 목록 대조와 달리 한쪽이 passwd 형식(UID·쉘로 "로그인 가능"을 먼저 가려야 함), 다른 쪽이 CRLF·대소문자·앞뒤 공백·상태 칸이 섞인 CSV 다. 두 방향의 답(회수·생성)을 모두 낸다.
#  2) 줄바꿈·이중 따옴표가 든 칸이 있는 CSV: 734 는 쉼표만, 줄 수와 레코드 수가 달라지는 것(wc -l ≠ 티켓 수)과 "" 이스케이프, 메모 안의 ,closed, 가짜 값이 새 함정이다. 채점은 매번 새로 만든 파일.
#  3) 맥(NFD)에서 받은 한글 명단: 699·669·719 의 인코딩 이야기와 달리 바이트가 UTF-8 로 멀쩡해도 자모가 풀어져 있어 눈으로 같은 이름이 하나도 안 맞는 경우(유니코드 정규화).
#  4) UTF-16 내보내기: 699 의 EUC-KR 과 달리 BOM 이 있는 UTF-16LE + CRLF 라 grep 이 "binary file" 이라 하고 변환 뒤에도 \r 이 남아 칸 비교가 틀어진다.
#  5) 에포크가 붙은 패키지 버전: 659 의 sort -V 는 release-1.10 같은 점 숫자만, 여기는 epoch(1:)·~rc·+deb·build 접미사에서 sort -V 가 틀리고 dpkg --compare-versions 가 맞다.
#  6) 숫자 이름 조각(part1…part12) 재조립 + 깨진 조각 교체: 643 은 split 이 만든 aa·ab 이름이라 cat part_* 가 맞고, 719 는 이름만 뽑는다. 여기는 part* 글로브가 1,10,11,12,2 순이라 틀린 파일이 되고, 조각별 체크섬으로 깨진 것을 찾아 보낸 쪽 것으로 바꾼다.
#  7) 큰 수 합계가 지수 표기로 찍힘: 이 이미지의 awk(mawk)는 2^31 이 넘으면 print 가 1.8e+13 꼴이 되고 printf %d 는 2147483647 로 잘린다. 같은 볼륨이 여러 번 기록된 보고서에서 마지막 값만 더하기와 함께.
#  8) 어제·오늘 자산 목록: 734 는 새로 생긴 줄만. 여기는 호스트 키로 늘어남·사라짐·값만 바뀜 세 갈래이고, 줄 단위 comm 은 바뀐 호스트를 사라짐+늘어남으로 오판한다.
#  퀴즈: comm 에는 대소문자 무시 옵션이 없다(189 의 comm 세 열과 다름), cut --complement(189·276 의 cut 필드·글자 위치와 다름), 조각 전송 검증 순서(699·718 순서 퀴즈와 다름).
# 학습자는 root (etude-linux, Ubuntu 22.04, mawk 1.3.4, perl 5.34, coreutils 8.32). 이 이미지에는 file·bc·gawk 가 없다.
# 입력 파일은 고정 데이터이고 체크는 md5 로 입력이 그대로인지 확인한 뒤 결과를 다시 계산해 비교한다. 스크립트 과제(2)만 채점 때 새 데이터를 만든다.
# 로케일: 정렬은 LC_ALL=C 를 명시하고, 한글을 다루는 perl 은 -CSD 로 입출력 인코딩을 지정해 verify(C 로케일)와 학습자(C.UTF-8) 모두 같게 동작함을 확인했다.

CLEAN = "rm -rf /srv/lab /tmp/*.txt /tmp/.[a-z]*; mkdir -p /srv/lab"

def same(path, h):
    return '[ "$(md5sum < %s)" = "%s  -" ]' % (path, h)

# ---------- 1: HR ↔ passwd ----------
SETUP1 = CLEAN + r"""
cat > /srv/lab/hr_export.csv <<'EOF'
emp_id,account,name,status
1001,jkim,"Kim, Jiho",Active
1002,SPark ,"Park, Seoyeon",active
1003,mlee,Lee Minho,ACTIVE
1004,hchoi,"Choi, Hana",terminated
1005,dyoon ,Yoon Doyun,Active
1006,Kjung,"Jung, Kyle",leave
1007,swang,Wang Sue,active
1008,ntran,"Tran, Nam",Active
1009,ohan,Han Ohm,terminated
1010,EBAEK,Baek Eun,active
1011,lseo,"Seo, Lia",active
EOF
sed -i 's/$/\r/' /srv/lab/hr_export.csv
cat > /srv/lab/passwd.snapshot <<'EOF'
root:x:0:0:root:/root:/bin/bash
daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin
jkim:x:1001:1001::/home/jkim:/bin/bash
spark:x:1002:1002::/home/spark:/bin/bash
mlee:x:1003:1003::/home/mlee:/bin/bash
hchoi:x:1004:1004::/home/hchoi:/bin/bash
dyoon:x:1005:1005::/home/dyoon:/bin/sh
kjung:x:1006:1006::/home/kjung:/bin/bash
ohan:x:1009:1009::/home/ohan:/usr/sbin/nologin
ebaek:x:1010:1010::/home/ebaek:/bin/bash
tmpvendor:x:1100:1100::/home/tmpvendor:/bin/bash
oldlee:x:1101:1101::/home/oldlee:/bin/zsh
backup-svc:x:1500:1500::/var/backups:/usr/sbin/nologin
ci-runner:x:1501:1501::/home/ci:/bin/false
nobody:x:65534:65534:nobody:/nonexistent:/usr/sbin/nologin
EOF"""

GRADER1 = r'''cat > /tmp/.g1.pl <<'EOF'
my %hr; open H, "</srv/lab/hr_export.csv"; while (<H>) { next if $. == 1; s/[\r\n]+$//; my @f = split /,/; (my $a = lc $f[1]) =~ s/\s//g; (my $s = lc $f[-1]) =~ s/\s//g; $hr{$a} = $s; }
my (%srv, %login); open P, "</srv/lab/passwd.snapshot"; while (<P>) { chomp; my @f = split /:/; $srv{$f[0]} = 1; $login{$f[0]} = 1 if $f[2] >= 1000 && $f[6] !~ m{/(nologin|false)$}; }
my $which = shift;
my @out = $which eq "revoke" ? grep { ($hr{$_} // "") ne "active" } keys %login : grep { $hr{$_} eq "active" && !$srv{$_} } keys %hr;
print "$_\n" for sort @out;
EOF
'''

# ---------- 2: 줄바꿈이 든 CSV ----------
SETUP2 = CLEAN + r"""
cat > /srv/lab/tickets.csv <<'EOF'
id,title,status,minutes,note
1,Disk full on web01,closed,45,"freed 20G, rotated logs"
2,"Login slow, intermittent",open,0,
3,"Cert expiry
renewed by hand",closed,30,"said ""done"" twice"
4,DNS flap,pending,15,"retest ,closed, tomorrow"
5,Backup job,closed-wontfix,10,
6,"Mail queue
stuck",closed,120,"ops, mail"
EOF"""

GRADER2 = r'''gen2() { perl - "$1" "$2" <<'EOF'
my ($f, $seed) = @ARGV; srand($seed);
my @w = qw(disk login cert backup queue dns mail vpn cache proxy);
my $q = sub { my $s = shift; if ($s =~ /[",\n]/) { $s =~ s/"/""/g; $s = "\"$s\"" } $s };
my ($n, $m) = (0, 0); my $out = "id,title,status,minutes,note\n";
my $cnt = 10 + int(rand(20));
for my $i (1 .. $cnt) {
  my $title = join(" ", map { $w[rand @w] } 1 .. (1 + int rand 3));
  my $r = rand;
  $title .= ", extra" if $r < 0.3;
  $title .= "\nsecond line" if $r > 0.6 && $r < 0.8;
  $title .= ' "q"' if $r > 0.85;
  my $st = $i == 1 ? "closed" : (qw(open closed closed pending closed-wontfix))[rand 5];
  my $min = 5 + int rand 900;
  my $note = ("", "plain", "a,b", "x\ny", ",closed,99,", 'say "hi"', "closed")[rand 7];
  $out .= join(",", $i, $q->($title), $st, $min, $q->($note)) . "\n";
  if ($st eq "closed") { $n++; $m += $min }
}
open O, ">$f"; print O $out; close O;
print "$n $m\n";
EOF
}
'''

# ---------- 3: 맥 한글 명단 ----------
SETUP3 = CLEAN + r"""
cat > /srv/lab/hr_names.txt <<'EOF'
김하늘
이도윤
박서연
최민재
정유진
한지우
오세훈
강다은
윤서준
임채원
송지민
권태오
배수아
조현우
EOF
cat > /tmp/.r <<'EOF'
조현우
문지호
한지우
이도윤
권태오
김하늘
임채원
오세훈
박서연
윤서준
최민재
EOF
perl -CSD -MUnicode::Normalize -pe '$_ = NFD($_)' /tmp/.r > /srv/lab/roster_mac.txt
rm -f /tmp/.r"""

GRADER3 = r'''gen3() { perl -CSD - "$@" <<'EOF'
use utf8; use Unicode::Normalize;
my ($mode, $hr, $ro) = @ARGV; my @o;
if ($mode eq "gen") {
  srand(time ^ $$);
  my @sn = split //, "김이박최정강조윤장임"; my @gv = split //, "하늘도윤서연민재유진지우세훈다은준채원수아현태오";
  my %seen; my @n; while (@n < 14) { my $x = $sn[rand @sn] . $gv[rand @gv] . $gv[rand @gv]; push @n, $x unless $seen{$x}++ }
  my %out; my @in = (@n)[0 .. 8]; my $extra; do { $extra = $sn[rand @sn] . $gv[rand @gv] . $gv[rand @gv] } while ($seen{$extra});
  my @pick = sort { rand() <=> 0.5 } (@in, $extra);
  open H, ">:utf8", $hr; print H "$_\n" for @n; close H;
  open R, ">:utf8", $ro; print R NFD($_), "\n" for @pick; close R;
}
my %r; open R, "<:utf8", $ro; while (<R>) { chomp; $r{NFC($_)} = 1 }
open H, "<:utf8", $hr; while (<H>) { chomp; push @o, $_ unless $r{NFC($_)} }
print "$_\n" for sort @o;
EOF
}
'''

# ---------- 4: UTF-16 내보내기 ----------
SETUP4 = CLEAN + r"""
printf '번호\t이름\t부서\r\n101\t김하늘\t운영\r\n102\t이도윤\t개발\r\n103\t박서연\t운영지원\r\n104\t최민재\t운영\r\n105\t정유진\t보안\r\n106\t한지우\t운영\r\n107\t오세훈\t개발\r\n' > /tmp/.u8
(printf '\377\376'; iconv -f UTF-8 -t UTF-16LE /tmp/.u8) > /srv/lab/members_utf16.txt
rm -f /tmp/.u8"""

EXPECT4 = r"""printf '번호\t이름\t부서\n101\t김하늘\t운영\n104\t최민재\t운영\n106\t한지우\t운영\n' > /tmp/.e4"""

# ---------- 5: 패키지 버전 ----------
SETUP5 = CLEAN + r"""
cat > /srv/lab/candidates.txt <<'EOF'
1:1.2.0~rc1-1
2.0.1-1
1:1.2.0-1ubuntu1
1.12.4-3
1:1.10.0-1
0.9-1
1:1.2.0-1+deb11u1
1:1.1.0-2
1:1.9.4-1
1:1.2.0-1build1
1:1.2.0-1
EOF
echo '1:1.2.0-1' > /srv/lab/installed.txt"""

GRADER5 = r'''inst=$(cat /srv/lab/installed.txt); best=; : > /tmp/.e5u
for v in $(cat /srv/lab/candidates.txt); do
  if [ -z "$best" ] || dpkg --compare-versions "$v" gt "$best"; then best=$v; fi
  if dpkg --compare-versions "$v" gt "$inst"; then echo "$v" >> /tmp/.e5u; fi
done
echo "$best" > /tmp/.e5n
'''

# ---------- 6: 숫자 이름 조각 ----------
SETUP6 = CLEAN + r"""
mkdir -p /srv/lab/sender /srv/lab/incoming
perl -e 'my $x = 797; for my $p (1..12) { open F, ">/srv/lab/sender/report.part$p"; for my $i (1..30) { $x = ($x * 1103515245 + 12345) % 2147483648; printf F "p%02d-%03d %08x\n", $p, $i, $x; } close F }'
cp /srv/lab/sender/report.part* /srv/lab/incoming/
cd /srv/lab/incoming
for p in $(seq 1 12); do sha256sum report.part$p; done > parts.sha256
cd /srv/lab
for p in $(seq 1 12); do cat sender/report.part$p; done | sha256sum | awk '{print $1"  report.dat"}' > report.sha256
sed -i '5s/.*/p03-005 deadbeef/' incoming/report.part3
head -n 20 incoming/report.part10 > /tmp/.p10; mv /tmp/.p10 incoming/report.part10"""

# ---------- 7: 큰 수 합계 ----------
SETUP7 = CLEAN + r"""
perl -e 'my $x = 797; sub nx { $x = ($x * 1103515245 + 12345) % 2147483648; return $x }
open F, ">/srv/lab/volumes.txt"; print F "volume bytes_used\n";
my @v = map { sprintf "vol-%02d", $_ } 1..12;
for my $run (1..3) {
  for my $v (@v) { next if $run == 3 && $v eq "vol-05"; my $b = 200000000000 + (nx() % 800) * 1000000000 + nx() % 1000000000 + $run * 7000000000; print F "$v $b\n"; }
  print F "vol-13 " . (300000000000 + (nx() % 500) * 1000000000) . "\n" if $run >= 2;
}
close F'"""

GRADER7 = r'''perl -ne 'next if $. == 1; my ($k, $b) = split; $v{$k} = $b; END { my $s = 0; $s += $_ for values %v; print "$s\n" }' /srv/lab/volumes.txt > /tmp/.e7
'''

# ---------- 8: 어제·오늘 자산 ----------
SETUP8 = CLEAN + r"""
cat > /srv/lab/yesterday.csv <<'EOF'
host,ip,owner,env
web01,192.0.2.11,kim,prod
web02,192.0.2.12,kim,prod
web03,192.0.2.13,lee,prod
db01,192.0.2.21,park,prod
db02,192.0.2.22,park,prod
cache01,192.0.2.31,choi,prod
batch01,192.0.2.41,jung,stage
test01,192.0.2.51,yoon,dev
test02,192.0.2.52,yoon,dev
EOF
cat > /srv/lab/today.csv <<'EOF'
host,ip,owner,env
db02,192.0.2.22,park,prod
web01,192.0.2.11,kim,prod
test01,192.0.2.51,han,dev
web03,192.0.2.14,lee,prod
cache01,192.0.2.31,choi,prod
web04,192.0.2.15,kim,prod
db01,192.0.2.21,park,prod
batch01,192.0.2.41,jung,prod
api01,192.0.2.61,seo,prod
EOF"""

GRADER8 = r'''cat > /tmp/.g8.pl <<'EOF'
my (%y, %t); open Y, "</srv/lab/yesterday.csv"; while (<Y>) { next if $. == 1; chomp; my ($h) = split /,/; $y{$h} = $_ }
open T, "</srv/lab/today.csv"; while (<T>) { next if $. == 1; chomp; my ($h) = split /,/; $t{$h} = $_ }
my $w = shift; my @o;
if ($w eq "added") { @o = grep { !exists $y{$_} } keys %t }
elsif ($w eq "removed") { @o = grep { !exists $t{$_} } keys %y }
else { @o = grep { exists $y{$_} && $y{$_} ne $t{$_} } keys %t }
print "$_\n" for sort @o;
EOF
'''

b = SetBuilder(797, '내보낸 파일 다루기: 명단 대조, 줄바꿈이 든 CSV, 맥·UTF-16 내보내기, 패키지 버전, 조각 재조립, 큰 수 합계, 목록 차이',
               '실무에서 받는 "내보낸 파일"은 도구가 틀린 답을 내기 쉬운 모양으로 옵니다. 대소문자·공백·윈도우 줄바꿈이 섞인 HR 명단과 서버 계정을 맞춰 보고, 칸 안에 줄바꿈이 든 CSV 의 건수를 세고, 맥에서 받은 한글 명단과 UTF-16 파일을 제대로 읽고, 에포크가 붙은 패키지 버전의 순서를 가리고, 숫자 이름이 붙은 조각을 순서대로 합쳐 깨진 조각을 바꾸고, 지수로 찍히는 큰 합계를 정확히 구하고, 어제와 오늘의 자산 목록에서 늘어난·사라진·바뀐 호스트를 가려냅니다.',
               'linux', '리눅스', 54, 90, '🧾',
               [{"title": "GNU coreutils: cut", "url": "https://www.gnu.org/software/coreutils/manual/html_node/cut-invocation.html"},
                {"title": "GNU coreutils: comm", "url": "https://www.gnu.org/software/coreutils/manual/html_node/comm-invocation.html"},
                {"title": "iconv(1)", "url": "https://man7.org/linux/man-pages/man1/iconv.1.html"},
                {"title": "deb-version(7)", "url": "https://manpages.debian.org/stable/dpkg-dev/deb-version.7.en.html"},
                {"title": "Unicode::Normalize (perldoc)", "url": "https://perldoc.perl.org/Unicode::Normalize"}], 797)

# 1
b.nt('HR 명단과 서버 계정이 안 맞는다: 회수할 계정과 만들 계정',
     '`/srv/lab/hr_export.csv` 는 인사팀이 엑셀에서 내보낸 명단(첫 줄은 머리글, 칸은 `사번,계정,이름,상태`)이고, `/srv/lab/passwd.snapshot` 은 서버 `/etc/passwd` 의 사본입니다. 이름 칸에는 쉼표가 든 것이 있고, 손으로 입력한 탓에 **계정과 상태의 대소문자·앞뒤 공백**이 들쭉날쭉합니다. 상태가 재직(`active`, 대소문자 무시)이 아니면 서버에 들어올 수 없어야 합니다.\n\n- `/tmp/revoke.txt`: **서버에서 로그인할 수 있는 계정**(UID 1000 이상이고 로그인 쉘이 `nologin`·`false` 가 아닌 것) 중 HR 에서 **재직이 아닌** 계정 (HR 명단에 아예 없는 계정도 포함)\n- `/tmp/create.txt`: HR 에서 **재직**인데 서버 passwd 에 **아예 없는** 계정\n\n두 파일 모두 계정 이름을 **소문자**로, 알파벳 순으로 한 줄에 하나씩 쓰세요. 원본 두 파일은 고치지 마세요.',
     '두 목록을 맞대기 전에 모양부터 같게 만들어야 합니다. 줄 끝, 대소문자, 앞뒤 공백을 어떻게 눈으로 확인할지 생각해 보세요. 서버 쪽은 칸을 `:` 로 나눠 UID 와 쉘 칸을 조건으로 쓰면 됩니다.',
     "tr -d '\\r' < /srv/lab/hr_export.csv | tail -n +2 | awk -F, '{a=tolower($2); gsub(/ /,\"\",a); s=tolower($NF); gsub(/ /,\"\",s); if (s==\"active\") print a}' | LC_ALL=C sort -u > /tmp/hr_active.txt\nawk -F: '$3>=1000 && $7!~/(nologin|false)$/ {print $1}' /srv/lab/passwd.snapshot | LC_ALL=C sort > /tmp/login.txt\nawk -F: '{print $1}' /srv/lab/passwd.snapshot | LC_ALL=C sort > /tmp/all.txt\nLC_ALL=C comm -23 /tmp/login.txt /tmp/hr_active.txt > /tmp/revoke.txt\nLC_ALL=C comm -13 /tmp/all.txt /tmp/hr_active.txt > /tmp/create.txt\ncat /tmp/revoke.txt /tmp/create.txt\n\n# 이름 칸에 쉼표가 있어도 계정은 2번째 칸, 상태는 마지막 칸($NF)이라 안전하다. 줄 끝의 \\r 을 지우지 않으면 상태가 'active\\r' 가 되어 하나도 안 맞는다. comm 은 같은 로케일로 정렬된 입력이 필요해 LC_ALL=C 를 양쪽에 쓴다",
     SETUP1, [chk('원본 두 파일은 그대로다', same('/srv/lab/hr_export.csv', '9c8626c8244af0506d6fef48aec8bf74') + ' && ' + same('/srv/lab/passwd.snapshot', '2a8d5b10f576dfb5aaa35a09ea277a25')),
              chk('회수할 계정 목록이 맞다', GRADER1 + 'perl /tmp/.g1.pl revoke > /tmp/.e1a; [ -s /tmp/.e1a ] && [ "$(cat /tmp/revoke.txt 2>/dev/null)" = "$(cat /tmp/.e1a)" ]; r=$?; rm -f /tmp/.g1.pl /tmp/.e1a; exit $r'),
              chk('만들 계정 목록이 맞다', GRADER1 + 'perl /tmp/.g1.pl create > /tmp/.e1b; [ -s /tmp/.e1b ] && [ "$(cat /tmp/create.txt 2>/dev/null)" = "$(cat /tmp/.e1b)" ]; r=$?; rm -f /tmp/.g1.pl /tmp/.e1b; exit $r')])
# 2
b.nt('줄 수와 티켓 수가 다르다: 닫힌 티켓 건수와 처리 시간 합계',
     '`/srv/lab/tickets.csv` 는 헬프데스크가 내보낸 티켓 CSV 입니다. 칸은 `id,title,status,minutes,note` 이고, `title` 과 `note` 는 쉼표·큰따옴표(`""` 로 표기)·**줄바꿈**이 들어 있으면 큰따옴표로 감쌉니다. `status`·`minutes` 칸에는 그런 문자가 없습니다. `wc -l` 의 줄 수와 티켓 수가 다르고, 메모 안에 `,closed,` 같은 글자가 들어 있기도 합니다.\n\n파일을 인자로 받아(`bash /srv/lab/closed.sh 파일`) **status 가 정확히 `closed` 인 티켓**의 **건수와 minutes 합계**를 `건수 합계` 모양(공백 하나)의 한 줄로 출력하는 스크립트 `/srv/lab/closed.sh` 를 만드세요. 채점은 다른 CSV 로도 돌려 봅니다.',
     '`cut -d,` 나 줄 단위 awk 는 칸 안의 쉼표·줄바꿈에서 칸이 어긋납니다. 파일 전체를 한 번에 읽고 따옴표 안과 밖을 구분하며 칸을 나눠야 합니다. perl 의 정규식 반복 매칭이나 awk 의 레코드 이어 붙이기 모두 가능합니다.',
     "cat > /srv/lab/closed.sh <<'EOF'\n#!/bin/bash\nperl -0777 -ne '\nmy ($n, $m, $i, @r) = (0, 0, 0);\nwhile (/\\G(?:\"((?:[^\"]|\"\")*)\"|([^,\"\\n]*))([,\\n]|\\z)/gc) {\n  push @r, defined $1 ? $1 : $2;\n  if ($3 ne \",\") { if ($i++ > 0 && @r >= 4 && $r[2] eq \"closed\") { $n++; $m += $r[3] } @r = (); }\n  last if pos == length;\n}\nprint \"$n $m\\n\"' \"$1\"\nEOF\nbash /srv/lab/closed.sh /srv/lab/tickets.csv\n\n# 칸 하나는 \"...\"(안에는 \"\" 와 줄바꿈 가능) 아니면 쉼표·줄바꿈 전까지의 글자다. 칸 뒤가 쉼표면 같은 레코드, 줄바꿈이면 레코드 끝. wc -l 은 따옴표 안의 줄바꿈도 세므로 레코드 수와 다르다",
     SETUP2, [chk('다른 CSV 두 개에서도 건수와 합계가 맞다', GRADER2 + r'''ok=1; for s in $(date +%s) $(( $(date +%s) + 7 )); do e=$(gen2 /tmp/.t$s.csv $s); timeout 10 bash /srv/lab/closed.sh /tmp/.t$s.csv > /tmp/.o$s 2>/dev/null; [ "$(cat /tmp/.o$s)" = "$e" ] || ok=0; done; rm -f /tmp/.t[0-9]*.csv /tmp/.o[0-9]*; [ $ok = 1 ]'''),
              chk('스크립트가 있고 입력 파일을 고치지 않는다', r'''[ -s /srv/lab/closed.sh ] && cp /srv/lab/tickets.csv /tmp/.tk; timeout 10 bash /srv/lab/closed.sh /srv/lab/tickets.csv >/dev/null 2>&1; cmp -s /srv/lab/tickets.csv /tmp/.tk; r=$?; rm -f /tmp/.tk; exit $r''')])
# 3
b.nt('눈으로는 같은 이름인데 두 명단이 하나도 안 맞는다',
     '`/srv/lab/hr_names.txt` 는 인사팀의 이름 명단이고, `/srv/lab/roster_mac.txt` 는 맥 사용자가 보내 준 출석 명단입니다. 두 파일을 `cat` 으로 보면 이름이 똑같아 보이는데, `grep -xFf` 나 `comm` 으로 맞대 보면 **하나도 일치하지 않습니다.** 출석 명단에는 인사 명단에 없는 사람이 끼어 있기도 합니다.\n\n`bash /srv/lab/missing.sh 인사명단 출석명단` 으로 **인사 명단에는 있는데 출석 명단에는 없는** 사람의 이름을, 인사 명단에 적힌 그대로 **글자 순서로 정렬해** 한 줄에 하나씩 표준출력에 내는 스크립트 `/srv/lab/missing.sh` 를 만드세요. 입력 파일은 고치지 마세요. 채점은 다른 명단으로도 돌려 봅니다.',
     '`od -c` 나 `xxd` 로 같은 이름의 바이트를 양쪽에서 나란히 비교해 보세요. 바이트 수가 다르다면 글자가 어떻게 저장되어 있는지 생각해 보세요. perl 에는 유니코드 정규화를 하는 모듈이 기본으로 들어 있습니다(입출력 인코딩은 `-C` 로 지정).',
     "cat > /srv/lab/missing.sh <<'EOF'\n#!/bin/bash\nperl -CSD -MUnicode::Normalize -pe '$_ = NFC($_)' \"$2\" | LC_ALL=C sort > /tmp/.roster_nfc\nLC_ALL=C sort \"$1\" > /tmp/.hr_sorted\nLC_ALL=C comm -23 /tmp/.hr_sorted /tmp/.roster_nfc\nrm -f /tmp/.roster_nfc /tmp/.hr_sorted\nEOF\nbash /srv/lab/missing.sh /srv/lab/hr_names.txt /srv/lab/roster_mac.txt\n\n# 맥은 한글을 자모로 풀어 저장(NFD)하고 리눅스·윈도우는 완성형(NFC)을 쓴다. 같은 이름도 바이트가 달라 문자열 비교가 모두 틀린다. 한쪽을 NFC 로 맞춘 뒤 비교하고, 결과는 인사 명단의 형태(NFC)로 낸다",
     SETUP3, [chk('원본 두 파일은 그대로다', same('/srv/lab/hr_names.txt', '89764782922a84a8a830ec43ca69f43d') + ' && ' + same('/srv/lab/roster_mac.txt', '1f8f98523b6859d1f7cbce28a71071ea')),
              chk('다른 명단 두 쌍에서도 빠진 사람이 인사 명단의 글자 그대로 정렬되어 나온다', GRADER3 + r'''ok=1; for k in 1 2; do gen3 gen /tmp/.h$k /tmp/.r$k > /tmp/.e$k; sleep 1; timeout 10 bash /srv/lab/missing.sh /tmp/.h$k /tmp/.r$k > /tmp/.o$k 2>/dev/null; [ -s /tmp/.e$k ] && [ "$(cat /tmp/.o$k)" = "$(cat /tmp/.e$k)" ] || ok=0; done; rm -f /tmp/.h[0-9] /tmp/.r[0-9] /tmp/.e[0-9] /tmp/.o[0-9]; [ $ok = 1 ]'''),
              chk('처음 받은 두 파일로 돌려도 맞다', GRADER3 + r'''gen3 exp /srv/lab/hr_names.txt /srv/lab/roster_mac.txt > /tmp/.e3; timeout 10 bash /srv/lab/missing.sh /srv/lab/hr_names.txt /srv/lab/roster_mac.txt > /tmp/.o3 2>/dev/null; [ -s /tmp/.e3 ] && [ "$(cat /tmp/.o3)" = "$(cat /tmp/.e3)" ]; r=$?; rm -f /tmp/.e3 /tmp/.o3; exit $r''')])
# 4
b.nt('내보낸 명단을 grep 하면 binary file 이라고만 나온다',
     '`/srv/lab/members_utf16.txt` 는 윈도우에서 "유니코드 텍스트"로 내보낸 탭 구분 명단입니다(칸은 `번호 이름 부서`, 첫 줄은 머리글). `grep` 을 하면 `binary file matches` 라고만 나오고 `awk` 로 칸을 맞춰 보면 부서 칸이 어긋납니다.\n\n머리글과 **부서가 정확히 `운영` 인 행**(`운영지원` 같은 비슷한 이름은 제외)만 담은 **UTF-8·LF 줄바꿈의 탭 구분 파일**을 `/srv/lab/ops_members.tsv` 에 만드세요. 눈에 보이지 않는 표식(BOM)이나 `\\r` 이 남아 있으면 안 됩니다. 원본은 고치지 마세요.',
     '첫 바이트를 보고 인코딩을 가늠한 뒤, 변환하고 나서도 남는 것이 없는지 확인해 보세요.',
     "iconv -f UTF-16 -t UTF-8 /srv/lab/members_utf16.txt | tr -d '\\r' | awk -F'\\t' 'NR==1 || $3==\"운영\"' > /srv/lab/ops_members.tsv\ncat /srv/lab/ops_members.tsv\n\n# 맨 앞 FF FE 는 UTF-16 리틀엔디안 표식(BOM)이다. -f UTF-16 은 BOM 을 읽어 방향을 정하고 출력에 BOM 을 남기지 않는다. -f UTF-16LE 로 지정하면 BOM 이 글자(U+FEFF)로 남아 첫 칸 앞에 3바이트가 붙는다. 윈도우식 \\r\\n 의 \\r 은 변환으로는 안 사라지므로 tr 로 지운다",
     SETUP4, [chk('원본은 그대로다', same('/srv/lab/members_utf16.txt', 'bcf44a169d2947ca11223c73f7cef4bf')),
              chk('운영 행만 UTF-8·LF 로 바르게 담겼다', EXPECT4 + r'''; cmp -s /srv/lab/ops_members.tsv /tmp/.e4; r=$?; rm -f /tmp/.e4; exit $r''')])
# 5
b.nt('최신 버전이 맞는데 sort 로 뽑으면 엉뚱한 버전이 나온다',
     '공급사가 알려 준 후보 패키지 버전이 `/srv/lab/candidates.txt` 에 한 줄에 하나씩(정렬되지 않은 채) 있고, 지금 설치된 버전은 `/srv/lab/installed.txt` 에 있습니다. 둘 다 데비안 계열 버전 문자열이라 `1:`(에포크), `~rc`, `+deb`, `build` 같은 조각이 섞여 있습니다. `sort -V | tail -1` 로 뽑으면 최신이라고 나오는 버전이 패키지 관리자가 보는 최신과 다릅니다.\n\n- `/tmp/newest.txt`: 후보 중 **가장 높은 버전** 하나\n- `/tmp/upgrades.txt`: 설치된 버전보다 **높은** 후보 전부 (같은 버전은 제외, 줄 순서는 상관없음)\n\n패키지 관리자가 쓰는 버전 순서 규칙대로 가려야 합니다. 원본 파일은 고치지 마세요.',
     '버전 문자열을 글자나 숫자로 직접 쪼개지 말고, 패키지 관리자가 버전 두 개를 비교해 주는 명령(`dpkg --help` 에서 비교 관련 항목을 찾아 보세요)을 반복문에서 쓰면 됩니다.',
     "best=; : > /tmp/upgrades.txt\ninst=$(cat /srv/lab/installed.txt)\nfor v in $(cat /srv/lab/candidates.txt); do\n  if [ -z \"$best\" ] || dpkg --compare-versions \"$v\" gt \"$best\"; then best=$v; fi\n  if dpkg --compare-versions \"$v\" gt \"$inst\"; then echo \"$v\" >> /tmp/upgrades.txt; fi\ndone\necho \"$best\" > /tmp/newest.txt\ncat /tmp/newest.txt /tmp/upgrades.txt\n\n# 에포크(1:)가 붙으면 점 앞 숫자보다 에포크가 먼저 비교되어 1:1.0 이 2.0 보다 높다. sort -V 는 이 규칙을 모른다. 그 밖에 ~ 는 끝보다도 낮고(1.0~rc1 < 1.0), +deb11u1·build1 같은 접미사는 없는 것보다 높다",
     SETUP5, [chk('원본 두 파일은 그대로다', same('/srv/lab/candidates.txt', 'c3cc2bd05310ee29526ea423e3f6cb88') + ' && ' + same('/srv/lab/installed.txt', '4e1451ca1f24cb1f8a12130e0e27cd9a')),
              chk('가장 높은 버전이 맞다', GRADER5 + r'''[ "$(cat /tmp/newest.txt 2>/dev/null)" = "$(cat /tmp/.e5n)" ] && [ -n "$(cat /tmp/.e5n)" ]; r=$?; rm -f /tmp/.e5n /tmp/.e5u; exit $r'''),
              chk('설치본보다 높은 후보 목록이 맞다', GRADER5 + r'''[ -s /tmp/.e5u ] && [ "$(LC_ALL=C sort /tmp/upgrades.txt 2>/dev/null)" = "$(LC_ALL=C sort /tmp/.e5u)" ]; r=$?; rm -f /tmp/.e5n /tmp/.e5u; exit $r''')])
# 6
b.nt('받은 조각을 합쳤는데 체크섬이 안 맞는다',
     '다른 서버에서 큰 파일을 열두 조각(`/srv/lab/incoming/report.part1` … `report.part12`)으로 받았습니다. 조각별 체크섬은 `/srv/lab/incoming/parts.sha256`, 합친 결과(`report.dat`)의 체크섬은 `/srv/lab/report.sha256` 입니다. 전송 중 **깨진 조각이 있을 수 있고**, 보낸 쪽의 원본 조각이 `/srv/lab/sender` 에 있습니다.\n\n`/srv/lab/report.dat` 를 만들어 `report.sha256` 과 맞게 하세요. 받은 폴더에서 **깨진 조각은 보낸 쪽 것으로 바꿔 두세요.** 보낸 쪽 폴더(`sender`)와 체크섬 목록은 고치지 마세요.',
     '조각 체크섬을 `-c` 로 확인하되, 파일이 있는 폴더에서 실행해야 이름이 맞습니다. 합칠 때는 조각 이름이 어떤 순서로 펼쳐지는지(`echo part*` 로 확인해 보세요) 먼저 보세요.',
     "cd /srv/lab/incoming\nsha256sum -c parts.sha256 | grep -v ': OK$'\nfor p in $(sha256sum -c parts.sha256 2>/dev/null | grep FAILED | cut -d: -f1); do cp /srv/lab/sender/$p $p; done\nsha256sum -c parts.sha256 | grep -vc ': OK$'\nfor p in $(seq 1 12); do cat report.part$p; done > /srv/lab/report.dat\ncd /srv/lab && sha256sum -c report.sha256\n\n# report.part* 글로브는 part1 part10 part11 part12 part2 … 순서라 그대로 cat 하면 조각 순서가 뒤바뀐다. 번호 순서(seq, sort -V, ls -v)로 합쳐야 한다. 깨진 조각은 -c 의 FAILED 로 찾고, 합친 결과는 목록의 체크섬과 다시 대조한다",
     SETUP6, [chk('합친 파일이 체크섬 목록과 일치한다', r'''[ "$(sha256sum < /srv/lab/report.dat 2>/dev/null | cut -d' ' -f1)" = "fc5b5aa859c0bb6495ecd026e98df76398d906cc7a2f1ac85d9679010c168af2" ]'''),
              chk('받은 폴더의 조각이 모두 정상이다', r'''[ "$(for p in $(seq 1 12); do cat /srv/lab/incoming/report.part$p 2>/dev/null; done | sha256sum | cut -d' ' -f1)" = "fc5b5aa859c0bb6495ecd026e98df76398d906cc7a2f1ac85d9679010c168af2" ]'''),
              chk('보낸 쪽 조각은 그대로다', r'''[ "$(for p in $(seq 1 12); do cat /srv/lab/sender/report.part$p 2>/dev/null; done | sha256sum | cut -d' ' -f1)" = "fc5b5aa859c0bb6495ecd026e98df76398d906cc7a2f1ac85d9679010c168af2" ] && [ "$(sha256sum < /srv/lab/report.sha256 | cut -d' ' -f1)" = "810f8803ed0bddef6a34e68eb1b094c2adf70e3fe96838899b74ac93bf84df42" ]''')])
# 7
b.nt('용량 합계가 지수로 찍힌다: 같은 볼륨이 여러 번 적힌 보고서',
     '`/srv/lab/volumes.txt` 는 스토리지 보고서를 하루 세 번 이어 붙인 파일입니다(첫 줄은 머리글, 이후 `볼륨이름 사용바이트`). **같은 볼륨이 여러 번** 나오며 가장 **나중에 적힌 줄**이 현재 값입니다. 중간에 보고서에서 사라진 볼륨도 마지막으로 적힌 값으로 합계에 들어가고, 나중에 생긴 볼륨도 있습니다.\n\n볼륨마다 **마지막 값만** 더한 전체 사용 바이트 합계를 **정수 그대로**(지수 표기나 소수점 없이) `/tmp/total_bytes.txt` 에 한 줄로 저장하세요. 원본은 고치지 마세요.',
     '합계가 `1.8e+13` 같은 모양으로 나오거나 2147483647 로 고정되어 보이면 그 도구가 큰 수를 어떻게 출력하는지가 문제입니다. 출력 서식을 직접 정하는 방법을 찾아보거나 다른 도구를 쓰세요. 볼륨별 마지막 값은 연관 배열에 덮어쓰면 남습니다.',
     "awk 'NR>1 {v[$1]=$2} END {for (k in v) s+=v[k]; printf \"%.0f\\n\", s}' /srv/lab/volumes.txt > /tmp/total_bytes.txt\ncat /tmp/total_bytes.txt\n\n# 이 이미지의 awk(mawk)는 2^31 보다 큰 수를 print 하면 1.8e+13 꼴로, printf \"%d\" 는 2147483647 로 자른다. printf \"%.0f\" 는 정확한 정수를 낸다(2^53 이하). perl 이나 셸 산술(expr, $(( )))로 더해도 된다. v[$1]=$2 는 같은 볼륨이면 뒤 줄이 앞 줄을 덮어쓴다",
     SETUP7, [chk('원본은 그대로다', same('/srv/lab/volumes.txt', 'c2e617f61970330b4dfbf8554a6dcf5a')),
              chk('볼륨별 마지막 값의 합계가 정수로 맞다', GRADER7 + r'''[ "$(cat /tmp/total_bytes.txt 2>/dev/null)" = "$(cat /tmp/.e7)" ] && [ -n "$(cat /tmp/.e7)" ]; r=$?; rm -f /tmp/.e7; exit $r''')])
# 8
b.nt('어제와 오늘 자산 목록: 늘어난 호스트, 사라진 호스트, 값이 바뀐 호스트',
     '`/srv/lab/yesterday.csv` 와 `/srv/lab/today.csv` 는 서버 자산 목록 두 시점입니다(칸은 `host,ip,owner,env`, 첫 줄은 머리글, 줄 순서는 서로 다릅니다). 호스트 이름이 키입니다. 세 목록을 호스트 이름만 한 줄에 하나씩, 알파벳 순으로 저장하세요.\n\n- `/tmp/added.txt`: 오늘에만 있는 호스트\n- `/tmp/removed.txt`: 어제에만 있는 호스트\n- `/tmp/changed.txt`: 양쪽에 다 있지만 **다른 칸의 값이 하나라도 바뀐** 호스트\n\n원본 두 파일은 고치지 마세요.',
     '줄 전체를 비교하면 값이 바뀐 호스트가 "사라짐과 늘어남"으로 둘 다 잡힙니다. 호스트(키)를 먼저 기준으로 맞춰 본 다음, 같은 키의 나머지 칸이 같은지 보세요. awk 의 연관 배열이나 `join` 모두 쓸 수 있습니다.',
     "awk -F, 'NR==FNR { if (FNR>1) y[$1]=$0; next } FNR>1 { t[$1]=1; if (!($1 in y)) print $1 > \"/tmp/added.txt\"; else if (y[$1] != $0) print $1 > \"/tmp/changed.txt\" } END { for (h in y) if (!(h in t)) print h > \"/tmp/removed.txt\" }' /srv/lab/yesterday.csv /srv/lab/today.csv\nfor f in added removed changed; do LC_ALL=C sort -o /tmp/$f.txt /tmp/$f.txt; done\ncat /tmp/added.txt /tmp/removed.txt /tmp/changed.txt\n\n# 첫 파일(NR==FNR)에서 호스트별 전체 줄을 배열에 담고, 둘째 파일을 읽으며 키가 없으면 늘어남, 있는데 줄이 다르면 바뀜. 둘째 파일에 없던 키는 END 에서 사라짐. comm 으로 줄 전체를 비교하면 바뀐 호스트가 양쪽에 다 나온다",
     SETUP8, [chk('원본 두 파일은 그대로다', same('/srv/lab/yesterday.csv', '91da7114637d4ea9f7274bb15216a15e') + ' && ' + same('/srv/lab/today.csv', 'ba46f5627850aaaab175b2d6f2b40653')),
              chk('늘어난 호스트 목록이 맞다', GRADER8 + r'''perl /tmp/.g8.pl added > /tmp/.e8; [ -s /tmp/.e8 ] && [ "$(cat /tmp/added.txt 2>/dev/null)" = "$(cat /tmp/.e8)" ]; r=$?; rm -f /tmp/.g8.pl /tmp/.e8; exit $r'''),
              chk('사라진 호스트 목록이 맞다', GRADER8 + r'''perl /tmp/.g8.pl removed > /tmp/.e8; [ -s /tmp/.e8 ] && [ "$(cat /tmp/removed.txt 2>/dev/null)" = "$(cat /tmp/.e8)" ]; r=$?; rm -f /tmp/.g8.pl /tmp/.e8; exit $r'''),
              chk('값이 바뀐 호스트 목록이 맞다', GRADER8 + r'''perl /tmp/.g8.pl changed > /tmp/.e8; [ -s /tmp/.e8 ] && [ "$(cat /tmp/changed.txt 2>/dev/null)" = "$(cat /tmp/.e8)" ]; r=$?; rm -f /tmp/.g8.pl /tmp/.e8; exit $r''')])
# 9
b.choice('대소문자만 다른 계정을 comm 으로 비교하려면', 'HR 명단 `hr.txt` 에는 `Kim`, 서버 목록 `srv.txt` 에는 `kim` 으로 적혀 있습니다. 두 파일 모두 정렬되어 있는데 `comm -3 hr.txt srv.txt` 를 실행하면 두 줄이 서로 다른 줄로 나옵니다. 대소문자 차이를 무시하고 같은 계정으로 보게 하려면 어떻게 해야 할까요?', '`comm --help` 의 옵션 목록에 비교 방식을 바꾸는 옵션이 있는지 확인해 보세요.',
         ['`comm` 에는 그런 옵션이 없어 양쪽을 같은 대소문자로 바꾼 뒤 비교한다', '`comm -i` 를 붙이면 대소문자를 구분하지 않고 비교하게 된다', '`sort -f` 로 두 파일을 정렬해 두기만 하면 `comm` 이 같은 줄로 본다', '`LC_ALL=ko_KR.UTF-8` 로 실행하면 `comm` 이 대소문자를 무시한다'], 0,
         'comm 은 두 줄이 바이트로 같은지만 봅니다. 대소문자를 무시하는 옵션이 없어서 comm -i 는 "invalid option" 으로 끝납니다. sort -f 는 정렬할 때만 대소문자를 무시할 뿐 줄 내용은 그대로라 comm 에서는 여전히 다른 줄입니다. 로케일도 정렬 순서에만 영향을 줍니다. 그래서 tr A-Z a-z 같은 것으로 양쪽을 소문자로 통일한 뒤 정렬해서 비교합니다. (join 은 -i 옵션이 있습니다.)')
# 10
b.fill('한 칸만 빼고 나머지 출력', '`staff.csv`(`사번,이름,급여,부서`)에서 **둘째 칸(이름)만 빼고** 나머지 칸을 그대로 출력하려고 합니다. 빈칸을 채우세요.', '`cut` 에 칸 번호를 반대로 해석하게 하는 긴 옵션이 있습니다. `cut --help` 를 확인해 보세요.',
       'cut -d, --{0} -f2 staff.csv', ['complement', 'invert', 'exclude', 'except', 'negate'], [0],
       'cut --complement 는 -f 나 -c 로 고른 칸의 보수(나머지)를 출력합니다. 다른 이름은 GNU cut 에 없는 옵션입니다. 칸 번호를 여러 개 적어 3,4 를 직접 고르거나 -f1,3- 처럼 범위를 쓸 수도 있지만, 칸 수가 바뀌는 파일에서는 --complement 가 편합니다.')
# 11
b.order('윈도우에서 받은 UTF-16 탭 파일에서 마지막 칸이 일치하는 행만 뽑는 순서', '윈도우에서 내보낸 탭 구분 파일에서 **마지막 칸이 정확히 같은 행**만 골라 UTF-8 파일로 만들려 합니다. 인코딩이 무엇인지 알아내기 전에는 변환 옵션을 정할 수 없고, 변환하기 전의 바이트에는 줄 끝 정리나 칸 비교가 의미가 없습니다. 칸 비교는 줄 끝에 윈도우식 문자가 남아 있지 않을 때만 맞습니다.', '앞 단계에서 얻은 결과가 다음 단계의 입력으로 쓸 수 있는 모양인지 따져 보세요.',
        ['tr -d "\\r" 로 줄 끝의 캐리지 리턴을 지운다', 'awk -F"\\t" 로 마지막 칸이 같은 행만 고른다', 'xxd 로 파일 첫 바이트를 보고 인코딩을 확인한다', 'iconv 로 UTF-8 로 바꿔 새 파일로 저장한다'], [2, 3, 0, 1],
        '먼저 xxd 로 첫 바이트(FF FE 이면 BOM 이 있는 UTF-16)를 보고 인코딩을 확인합니다. 그다음 iconv 로 UTF-8 로 바꿔야 tr 과 awk 가 글자를 제대로 읽습니다. UTF-16 원본에 tr 을 쓰면 바이트가 깨집니다. 변환 뒤 tr 로 \\r 을 지운 다음에야 awk 의 마지막 칸 비교(==)가 맞습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    8: '''# 머리글을 떼고 이름 순으로 정렬한다
cd /tmp
tail -n +2 /srv/lab/yesterday.csv | sort > y.csv
tail -n +2 /srv/lab/today.csv | sort > t.csv

# 호스트 이름만 뽑아 견준다. comm -13 은 둘째 파일에만, -23 은 첫 파일에만 있는 줄이다
cut -d, -f1 y.csv | sort > y.host
cut -d, -f1 t.csv | sort > t.host
comm -13 y.host t.host > added.txt
comm -23 y.host t.host > removed.txt

# 줄 전체로 견주면 새 줄과 바뀐 줄이 나온다. 거기서 새 호스트를 빼면 값이 바뀐 호스트만 남는다
comm -13 y.csv t.csv | cut -d, -f1 | sort > new_or_changed
comm -23 new_or_changed added.txt > changed.txt
cat changed.txt

# comm 은 두 파일이 모두 정렬돼 있어야 한다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/lab/closed.sh', runs=['bash /srv/lab/closed.sh /srv/lab/tickets.csv'], end='따옴표 안에 줄바꿈이 든 CSV 는 grep, awk, wc 처럼 줄 단위로 읽는 도구로는 정확히 셀 수 없다. CSV 를 읽을 줄 아는 도구에 맡긴다', hint='`cut -d,` 나 줄 단위 awk 는 칸 안의 쉼표·줄바꿈에서 칸이 어긋납니다. 뼈대가 쓰는 파이썬 `csv` 모듈은 따옴표 안의 쉼표와 줄바꿈을 알아서 처리합니다.', code=r'''
#!/bin/bash
python3 - "$1" <<'PY'
import csv, sys
count = total = 0
with open(sys.argv[1], newline="", encoding="utf-8") as f:
    # csv.DictReader 는 따옴표 안의 쉼표와 줄바꿈을 알아서 한 칸으로 읽는다
    for row in csv.DictReader(f):
        #[ row["status"] 가 closed 면 count 를 1, total 을 int(row["minutes"]) 만큼 늘린다
        #> 칸 이름으로 꺼내므로 메모 안에 ,closed, 가 적혀 있어도 속지 않는다
        #| pass
        if row["status"] == "closed":
            count += 1
            total += int(row["minutes"])
        #]
print(count, total)
PY
'''),
    3: dict(file='/srv/lab/missing.sh', runs=['bash /srv/lab/missing.sh /srv/lab/hr_names.txt /srv/lab/roster_mac.txt'], end='맥에서 온 파일 이름이 리눅스에서 찾아지지 않는 것도 같은 까닭이다. xxd 로 바이트를 보면 차이가 드러난다', hint='`od -c` 나 `xxd` 로 같은 이름의 바이트를 양쪽에서 나란히 비교해 보세요. 눈에는 같아도 저장된 바이트가 다릅니다. 파이썬에서는 `unicodedata.normalize` 로 한 가지 모양으로 맞춥니다.', code=r'''
#!/bin/bash
# 맥은 한글을 자모로 풀어 저장하고(NFD), 리눅스는 완성형으로 저장한다(NFC). 보기에는 같아도 바이트가 다르다
python3 -X utf8 - "$1" "$2" <<'PY'
import sys, unicodedata
hr = open(sys.argv[1], encoding="utf-8").read().splitlines()
roster = open(sys.argv[2], encoding="utf-8").read().splitlines()
#[ roster 의 이름을 모두 완성형으로 바꾼다. 함수는 unicodedata.normalize("NFC", 이름)
#> 두 명단의 모양을 먼저 맞춰야 견줄 수 있다
roster = [unicodedata.normalize("NFC", n) for n in roster]
#]
#[ hr 에는 있고 roster 에는 없는 이름을 정렬해 한 줄에 하나씩 출력한다
#> 인사 명단에 적힌 그대로 내보내야 하므로 hr 쪽 이름을 쓴다
for n in sorted(hr):
    if n not in roster: print(n)
#]
PY
'''),
})

if __name__ == '__main__':
    preview(b)
