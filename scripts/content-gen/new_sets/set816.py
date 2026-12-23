import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 816: 단원 56(찾기·읽기·서식 모음)의 여덟 번째 짝 실습. "운영 질문에 find·stat·printf 류의 출력으로 답하고, 그 결론이 맞아야 하는" 일곱 가지 상황.
# 채점은 모두 채점 시점의 실제 상태(파일의 uid·mode·mtime·내용, 새로 만든 무작위 데이터를 학습자 스크립트에 돌려 본 출력)에서 다시 계산한다. 학습자가 쓸 수 있는 기준 파일에 답을 두지 않는다.
# 한계: 7번(계정 변경 기록)은 채점이 /srv/lab/audit 의 기록 파일을 읽는다(학습자도 root 라 고칠 수는 있으나 고치면 답이 바뀌는 이유를 스스로 만들어야 해서 하드 방어는 아님).
# 비교한 기존 세트 (리눅스 terminal·퀴즈 전체를 DB 에서 제목·설명·풀이 문자열로 조회 + 같은 단원 643·658·669·693·700·724·753 전체 + 형제 파일 set641~set815):
#  643:1 / 648 / 688 (-newer 로 배포 뒤 바뀐 파일, tar --newer, ctime>mtime 인 권한만 바뀐 파일) — 여기서는 다시 하지 않음. 퀴즈로 "풀어 배포한 파일은 옛 mtime 이 복원돼 -newer 가 놓친다" 만 다룸(169·216 은 -newer 기본 개념).
#  669:3(-nouser → root) 는 주인 없는 파일만 다룸. 7번은 계정이 지워진 뒤 uid 가 다른 사람에게 재사용돼 -nouser 에 안 잡히는 파일까지 가린다(기록 파일의 날짜와 파일 mtime 을 맞춰야 함).
#  658:3·661·711 (world-writable 파일에서 o+w 끄기, 권한 문자열 읽기, 쓸 수 있는 사람 감사) / 543·729 (폴더 하나에 sticky 주기, sticky 때문에 root 도 거부) — 5번은 find 로 "o+w 인데 sticky 없는 폴더" 만 가려 sticky 만 더하는 점검(파일·이미 sticky·링크 너머 폴더는 건드리지 않음).
#  782(fill du -x, 스냅샷 하드링크 용량)·693:6(합계에서 폴더 빼기)·689(파일을 가장 많이 품은 폴더) — 1번은 루트 파일시스템 안의 큰 파일만(-xdev) 가리는 것.
#  708(이름이 달라도 내용이 같은 사본 목록)·691·782(하드링크 스냅샷) — 4번은 중복을 실제로 하드링크로 합치되, 권한·소유자가 다른 사본은 따로 두는 작업(바꿔치기 후 inode 로 채점).
#  734(줄바꿈 든 이름 세기)·738(- 로 시작하는 파일을 rm *)·677(까다로운 이름 지우는 스크립트 생성)·807(최근 N개만 남기는 정리가 까다로운 이름에서 엉뚱한 것을 지움) — 6번은 대시·줄바꿈·공백 이름이 섞인 폴더에서 .part 만 빼고 tar 로 묶기.
#  643:8·658:8·668·693:4 (printf 표·오른쪽 정렬·고정 길이 레코드 읽기) — 3번은 "한글 이름이 든 입력에 bash printf 폭이 바이트 기준이라 칸이 어긋나는" 문제를 고쳐 글자 기준 고정폭 레코드를 만드는 것.
#  700:3(-newermt 날짜 범위)·804(시계 틀어진 서버를 로그로 찾기) — 2번은 시계가 앞선 서버에서 온 파일의 "미래" mtime 을 찾아 바로잡는 것(어디에도 없는 각도).
# 샌드박스: etude-linux(Ubuntu 22.04), root, bash 5.1·GNU find 4.8·tar 1.34·mawk(gawk 없음)·perl 있음, column·rsync·fdupes 없음. /dev/shm 은 tmpfs(64MB), / 는 overlay. 이미지에 tzdata 가 없어 날짜는 UTC.

LAB = "mkdir -p /srv/lab"
def PL(name, code): return "cat > /tmp/.l816_%s.pl <<'PL_EOF'\n%s\nPL_EOF\n" % (name, code)

# ---------------------------------------------------------------- 1
T1_SETUP = r'''use strict; srand(time ^ ($$ << 8));
sub mk { my ($p, $bytes) = @_; (my $d = $p) =~ s{/[^/]*$}{}; system("mkdir", "-p", $d) == 0 or die;
  open my $f, '>', $p or die "$p: $!"; my $n = $bytes - 7; print $f "BIG816\n"; my $c = 'x' x 65536;
  while ($n > 65536) { print $f $c; $n -= 65536 } print $f 'x' x $n; close $f; }
my @dirs = ('app/cache', 'db/wal', 'media/tmp', 'export/2026', 'logs/old', 'backup/stage');
for (my $i = $#dirs; $i > 0; $i--) { my $j = int(rand($i + 1)); @dirs[$i, $j] = @dirs[$j, $i]; }
my @mib = (9.3, 11.6, 14.1);
for my $k (0 .. 2) { mk(sprintf("/srv/lab/vol/%s/blob-%04x.bin", $dirs[$k], int(rand(65536))), int($mib[$k] * 1048576)); }
mk(sprintf("/srv/lab/vol/%s/blob-%04x.bin", $dirs[3], int(rand(65536))), int(7.4 * 1048576));
mk("/dev/shm/session-cache.bin", int(18.2 * 1048576));'''
T1_CHECK = r'''use strict;
my @exp = sort grep { length } split /\n/, scalar `find / -xdev -type f -size +8M 2>/dev/null`;
my $big = 0;
for my $p (@exp) { open my $f, '<', $p or next; my $h = ''; read $f, $h, 7; close $f; $big++ if $h eq "BIG816\n"; }
exit 1 unless $big == 3;
open my $g, '<', '/tmp/big.txt' or exit 1;
my @got = sort grep { length } map { s/\s+$//r } <$g>;
exit 1 unless @got == @exp;
for my $i (0 .. $#exp) { exit 1 unless $got[$i] eq $exp[$i]; }
exit 0;'''
T1_SOL = r'''df /srv/lab /dev/shm
find / -xdev -type f -size +8M | sort > /tmp/big.txt
cat /tmp/big.txt

# df 로 보면 /dev/shm 은 메모리(tmpfs)이고 / 는 별개의 파일시스템이다. -xdev 는 시작 지점과 같은 파일시스템 안에서만 내려가므로 /dev/shm·/proc·/sys 가 빠진다. 같은 결과를 find /srv/lab -type f -size +8M 로도 얻을 수 있지만, 루트의 다른 곳에 큰 파일이 있으면 놓친다'''
b = SetBuilder(816, '찾기·읽기·서식 손연습 8: 루트 안의 큰 파일, 미래의 수정 시각, 한글 고정폭 레코드, 권한이 같은 중복만 하드링크로, sticky 없는 공개 폴더, 이상한 이름 묶기, 재사용된 uid',
               '운영에서 자주 받는 질문 — "루트가 찼는데 뭐가 큰가", "백업이 왜 같은 파일을 매번 담나", "하류 시스템이 칸이 어긋났다고 한다", "지워도 공간이 안 돌아온다", "이 파일의 옛 주인이 누구인가" — 에 find·stat·printf 류의 출력과 속성으로 답하는 실습입니다. 정답은 학습자의 스크립트·파일을 새 데이터와 실제 상태로 다시 계산해 채점합니다.',
               'linux', '리눅스', 56, 90, '🧭',
               [{"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"},
                {"title": "tar(1) (GNU tar manual)", "url": "https://www.gnu.org/software/tar/manual/tar.html"},
                {"title": "stat(1)", "url": "https://man7.org/linux/man-pages/man1/stat.1.html"},
                {"title": "inode(7)", "url": "https://man7.org/linux/man-pages/man7/inode.7.html"},
                {"title": "Bash Reference Manual: Shell Builtin Commands (printf)", "url": "https://www.gnu.org/software/bash/manual/html_node/Shell-Builtin-Commands.html"}], 816)

b.nt('루트(/) 사용률 알림: 루트 안에서 8MiB 를 넘는 파일이 어디 있나',
     '`/` 의 사용률 알림이 와서 큰 파일을 찾으려 합니다. **루트 파일시스템 안에 있는 8MiB 를 넘는 일반 파일**의 절대 경로를 한 줄에 하나씩 `/tmp/big.txt` 에 저장하세요. 다른 파일시스템에 있는 것은 이 알림과 상관이 없으므로 들어가면 안 됩니다.',
     '`df` 에 경로를 주면 그 경로가 어느 파일시스템에 있는지 알 수 있습니다. `find` 에는 시작 지점과 다른 파일시스템으로 내려가지 않게 하는 옵션이 있고, 크기는 `-size +8M` 처럼 줄 수 있습니다.',
     T1_SOL,
     LAB + "\nrm -rf /srv/lab/vol /dev/shm/session-cache.bin /tmp/big.txt\n" + PL('s1', T1_SETUP) + "perl /tmp/.l816_s1.pl; rm -f /tmp/.l816_s1.pl",
     [chk('저장한 목록이 루트 파일시스템의 8MiB 넘는 파일과 정확히 같다', PL('c1', T1_CHECK) + "perl /tmp/.l816_c1.pl; r=$?; rm -f /tmp/.l816_c1.pl; exit $r")])

# ---------------------------------------------------------------- 2
T2_SETUP = r'''use strict; srand(time ^ ($$ << 8));
my $now = time; my @sub = qw(north south east west); my %used; my $i = 0;
system("mkdir", "-p", map { "/srv/lab/export/$_" } @sub);
while ($i < 36) {
  my $d = $sub[int(rand(4))]; my $p = sprintf("/srv/lab/export/%s/rec-%05d.dat", $d, 10000 + int(rand(80000))); next if $used{$p}++; $i++;
  my $mt;
  if ($i <= 6) { $mt = $now + (2 + int(rand(400))) * 86400 + int(rand(80000)); }
  elsif ($i == 7) { $mt = $now + 3 * 3600 + int(rand(3 * 3600)); }
  elsif ($i <= 10) { $mt = $now - int(rand(3000)); }
  else { $mt = $now - (1 + int(rand(300))) * 86400 - int(rand(80000)); }
  open my $f, '>', $p or die; printf $f "data %d %012x\nmt=%d\nend\n", $i, int(rand(2**40)), $mt; close $f; utime $mt, $mt, $p;
}
open my $s, '>', '/srv/lab/.s816_2' or die; close $s;'''
T2_CHECK = r'''use strict; use File::Find;
my $mode = shift; my $now = time; my @all;
find({ no_chdir => 1, wanted => sub { push @all, $File::Find::name if -f $_ && !-l $_ } }, '/srv/lab/export');
exit 1 unless @all == 36;
my $sent = (stat '/srv/lab/.s816_2')[10] or exit 1;
my (%F, $okfix, $okrest); $okfix = $okrest = 1;
for my $p (@all) {
  open my $f, '<', $p or exit 1; my @l = <$f>; close $f;
  my $mt; if (@l == 3 && $l[0] =~ /^data \d+ [0-9a-f]{12}\n$/ && $l[1] =~ /^mt=(\d+)\n$/ && $l[2] eq "end\n") { $mt = $1 } else { $okfix = $okrest = 0; next }
  my $m = (stat $p)[9];
  if ($mt > $sent + 60) { $F{$p} = 1; $okfix = 0 if $m > $now + 1 || $m < 946684800; }
  else { $okrest = 0 unless $m == $mt; }
}
exit 1 unless keys %F == 7;
if ($mode eq 'list') {
  open my $g, '<', '/tmp/future.txt' or exit 1; my @got = sort grep { length } map { s/\s+$//r } <$g>;
  my @exp = sort keys %F; exit 1 unless @got == @exp; for my $i (0 .. $#exp) { exit 1 unless $got[$i] eq $exp[$i] } exit 0;
}
exit($mode eq 'fix' ? ($okfix ? 0 : 1) : ($okrest ? 0 : 1));'''
T2_SOL = r'''date
find /srv/lab/export -type f -newermt now | sort > /tmp/future.txt
cat /tmp/future.txt
xargs -a /tmp/future.txt touch
find /srv/lab/export -type f -newermt now | wc -l

# -newermt 는 "이 시각보다 mtime 이 새로운" 파일을 고른다. now 는 지금이므로 mtime 이 미래인 파일만 남는다. 목록을 파일에 먼저 저장한 뒤 그 파일들에만 touch 로 지금 시각을 준다(내용은 그대로). touch -d 로 도착 시각쯤의 과거 날짜를 줘도 된다'''
b.nt('백업이 같은 파일을 매번 다시 담는다: 수정 시각이 미래인 파일',
     '`/srv/lab/export` 는 시계가 앞서 있던 서버가 복사해 온 파일들입니다. `find -newer 기준파일` 로 증분 백업을 하는데, 몇몇 파일은 **수정 시각이 지금보다 미래**라서 매번 "새 파일" 로 다시 담깁니다. 두 가지를 하세요.\n\n1. 수정 시각이 지금보다 미래인 일반 파일의 경로를 한 줄에 하나씩 `/tmp/future.txt` 에 저장\n2. 그 파일들의 수정 시각을 **지금 이전**으로 바로잡기 (내용은 그대로, 다른 파일의 수정 시각은 건드리지 않음)',
     '`find` 의 `-newermt` 는 날짜 문자열을 기준으로 삼는데, 날짜 문자열 자리에 지금을 뜻하는 낱말도 쓸 수 있습니다. 시각을 바꾸는 명령은 `touch` 입니다. 목록을 먼저 저장해 두고 고치세요(고친 뒤에는 미래 파일이 사라져 찾을 수 없습니다).',
     T2_SOL,
     LAB + "\nrm -rf /srv/lab/export /srv/lab/.s816_2 /tmp/future.txt\n" + PL('s2', T2_SETUP) + "perl /tmp/.l816_s2.pl; rm -f /tmp/.l816_s2.pl",
     [chk('미래로 찍혀 있던 파일의 목록을 정확히 저장했다', PL('c2', T2_CHECK) + "perl /tmp/.l816_c2.pl list; r=$?; rm -f /tmp/.l816_c2.pl; exit $r"),
      chk('그 파일들의 수정 시각이 이제 지금 이전이고 내용이 그대로이다', PL('c2', T2_CHECK) + "perl /tmp/.l816_c2.pl fix; r=$?; rm -f /tmp/.l816_c2.pl; exit $r"),
      chk('다른 파일의 수정 시각과 내용은 건드리지 않았다', PL('c2', T2_CHECK) + "perl /tmp/.l816_c2.pl rest; r=$?; rm -f /tmp/.l816_c2.pl; exit $r")])

# ---------------------------------------------------------------- 3
T3_GEN = r'''use strict; use utf8; binmode(STDOUT, ':utf8');
# usage: perl gen.pl SEED IN OUT  -> IN: 탭 구분 입력, OUT: 기대하는 고정폭 출력
my ($seed, $in, $out) = @ARGV; srand($seed);
my @hang = split //, "가나다라마바사아자차카타파하고노도로모보소오조초코토포호구누두루무부수우주추쿠투푸후그느드르므브스으즈츠크트프흐기니디리미비시이지치키티피히재배매내";
my @asc = ('A' .. 'Z', 'a' .. 'z', '0' .. '9', '-');
my @st = qw(OK WARN FAIL HOLD DOWN);
my @rows; my %len;
for my $i (1 .. 30) {
  my $n = $i <= 4 ? 11 + int(rand(4)) : $i <= 7 ? 10 : $i <= 9 ? 1 + int(rand(2)) : 3 + int(rand(8));
  my $name = join '', map { rand() < 0.7 ? $hang[int(rand(@hang))] : $asc[int(rand(@asc))] } 1 .. $n;
  $name = join '', map { $hang[int(rand(@hang))] } 1 .. $n if $i <= 7;
  push @rows, [$name, ($i == 5 ? 0 : int(rand(99999)) + 1), $st[int(rand(@st))]];
}
for (my $i = $#rows; $i > 0; $i--) { my $j = int(rand($i + 1)); @rows[$i, $j] = @rows[$j, $i]; }
open my $a, '>:utf8', $in or die; open my $b, '>:utf8', $out or die;
for my $r (@rows) { my ($n, $q, $s) = @$r; print $a "$n\t$q\t$s\n"; my $m = substr($n, 0, 10); $m .= ' ' x (10 - length($m)); print $b sprintf("%s %5d %-6s\n", $m, $q, $s); }
close $a; close $b;'''
T3_LOAD = r'''use strict; use utf8; binmode(STDIN, ':encoding(UTF-8)'); binmode(STDOUT, ':encoding(UTF-8)');
my ($n, $bad) = (0, 0);
while (my $l = <STDIN>) {
  chomp $l; $n++;
  if (length($l) != 23 || substr($l, 10, 1) ne ' ' || substr($l, 16, 1) ne ' ') { $bad++; print "줄 $n: 칸이 어긋남 (글자 수 " . length($l) . ")\n"; next; }
  my ($name, $qty, $st) = (substr($l, 0, 10), substr($l, 11, 5), substr($l, 17, 6));
  $name =~ s/ +$//; $qty =~ s/^ +//; $st =~ s/ +$//;
  print "품목=[$name] 수량=$qty 상태=$st\n";
}
print "읽은 줄 $n, 어긋난 줄 $bad\n";'''
T3_SOL = r'''cat > /srv/lab/ingest/fmt.sh <<'EOF'
#!/bin/bash
perl -CSD -F'\t' -lane 'printf "%-10.10s %5d %-6s\n", @F[0..2]' "$1"
EOF
bash /srv/lab/ingest/fmt.sh /srv/lab/ingest/stock.tsv | perl /srv/lab/ingest/load.pl | tail -n 3

# perl 에 -CSD 를 주면 입력과 출력을 UTF-8 글자로 다루므로 printf 의 폭(%-10.10s)이 글자 기준이 된다. %-10.10s 는 "10칸으로 채우고 10글자를 넘으면 자른다" 이다. bash 의 printf 는 폭을 바이트로 세서 한글 이름에서 칸이 모자란다. 대안으로 bash 만 쓰려면 LC_ALL=C.UTF-8 을 지정하고 name=${name:0:10} 으로 자른 뒤 printf '%s%*s' "$name" $((10 - ${#name})) '' 로 모자라는 칸을 직접 채운다. -CS 만 주면 파일 입력이 글자로 읽히지 않으므로 -CSD 를 쓴다'''
b.nt('하류 시스템이 "칸이 어긋났다" 고 거절한다: 한글 품목명이 든 고정폭 레코드',
     '탭으로 나뉜 재고 파일을 고정폭으로 바꾸는 스크립트 `/srv/lab/ingest/fmt.sh` 를 만드세요. `bash /srv/lab/ingest/fmt.sh 입력파일` 이 `/srv/lab/ingest/stock.tsv`(`품목명 수량 상태` 탭 구분) 같은 파일을 읽어 아래 모양으로 출력해야 하고, 하류 시스템(`perl /srv/lab/ingest/load.pl`)이 글자 위치로 잘라 읽습니다.\n\n- 품목명: **10글자**(모자라면 오른쪽에 공백, 넘으면 앞 10글자만)\n- 공백 1칸\n- 수량: 5칸 **오른쪽 정렬**\n- 공백 1칸\n- 상태: 6칸 **왼쪽 정렬**(남는 칸은 공백)\n\n한 줄은 항상 23글자가 됩니다. 채점은 처음 보는 입력으로 `LANG=C.UTF-8` 터미널 환경에서 돌려 봅니다. 만든 뒤 `bash /srv/lab/ingest/fmt.sh /srv/lab/ingest/stock.tsv | perl /srv/lab/ingest/load.pl` 로 하류가 읽는지 확인해 보세요.',
     'bash 의 `printf` 는 한글 이름에서 폭을 바이트로 세어 칸이 어긋납니다(`printf "[%-6s]\\n" 한글` 로 시험해 보세요). perl 의 printf 는 `-CSD` 를 주면 글자 단위로 폭을 셉니다(`perl -CSD -F"\\t" -lane ...`). 10글자로 채우고 자르는 것은 `%-10.10s` 로 한 번에 됩니다. bash 만 쓰려면 `LC_ALL=C.UTF-8` 과 `${변수:0:10}`, `${#변수}` 를 쓰세요.',
     T3_SOL,
     LAB + "\nrm -rf /srv/lab/ingest /tmp/.l816_*\nmkdir -p /srv/lab/ingest\n" + PL('g3', T3_GEN) + PL('l3', T3_LOAD) +
     "LC_ALL=C.UTF-8 perl /tmp/.l816_g3.pl $(date +%s) /srv/lab/ingest/stock.tsv /tmp/.l816_exp3\ncp /tmp/.l816_l3.pl /srv/lab/ingest/load.pl; rm -f /tmp/.l816_g3.pl /tmp/.l816_l3.pl /tmp/.l816_exp3",
     [chk('만든 스크립트가 샘플 입력을 하류가 읽을 수 있는 칸 모양으로 바꾼다', r'''[ -f /srv/lab/ingest/fmt.sh ] && cd /tmp && LANG=C.UTF-8 timeout 10 bash /srv/lab/ingest/fmt.sh /srv/lab/ingest/stock.tsv > /tmp/.l816_o3 2>/dev/null; LANG=C.UTF-8 perl /srv/lab/ingest/load.pl < /tmp/.l816_o3 > /tmp/.l816_r3 2>&1; grep -Eq '읽은 줄 [1-9][0-9]*, 어긋난 줄 0$' /tmp/.l816_r3; r=$?; rm -f /tmp/.l816_o3 /tmp/.l816_r3; exit $r'''),
      chk('처음 보는 입력 두 벌(한글·영문 섞인 긴 이름 포함)에서 기대한 고정폭 출력과 한 글자도 다르지 않다', PL('g3', T3_GEN) + r'''d=$(mktemp -d); r=0; s=$(date +%s)
for i in 0 17; do LC_ALL=C.UTF-8 perl /tmp/.l816_g3.pl $((s + i)) $d/in $d/exp || r=1; (cd /tmp && LANG=C.UTF-8 timeout 10 bash /srv/lab/ingest/fmt.sh $d/in > $d/out 2>/dev/null); cmp -s $d/out $d/exp || r=1; done
rm -rf $d /tmp/.l816_g3.pl; exit $r''')])

# ---------------------------------------------------------------- 4
T4_SETUP = r'''use strict; srand(time ^ ($$ << 8));
system("id hrbot >/dev/null 2>&1 || useradd -M -s /usr/sbin/nologin hrbot") == 0 or die;
my $hr = (getpwnam('hrbot'))[2];
sub body { my ($hdr, $len) = @_; return "$hdr\n" . pack('C*', map { int(rand(256)) } 1 .. $len); }
sub put { my ($p, $c, $mode, $uid) = @_; (my $d = $p) =~ s{/[^/]*$}{}; system("mkdir", "-p", $d); open my $f, '>', $p or die "$p: $!"; binmode $f; print $f $c; close $f; chmod $mode, $p; chown(($uid // 0), ($uid // 0), $p); }
my $SZ = 120000 + int(rand(20000));
my %c = (A => body("CLASS-A", $SZ), B => body("CLASS-B", 90000), C => body("#!/bin/sh\nCLASS-C", 60000), D => body("CLASS-D", 70000), E1 => body("CLASS-E1", $SZ), E2 => body("CLASS-E2", $SZ));
my $A = '/srv/lab/assets';
put("$A/img/logo.png", $c{A}, 0644); put("$A/docs/brand/logo-final.png", $c{A}, 0644); put("$A/old/2025/mark.png", $c{A}, 0644); put("$A/tmpl/header-img.png", $c{A}, 0644);
put("$A/docs/terms-v3.pdf", $c{B}, 0644); put("$A/old/2025/terms.pdf", $c{B}, 0644); put("$A/tmpl/legal.pdf", $c{B}, 0644);
unlink "$A/tmpl/legal.pdf"; link "$A/docs/terms-v3.pdf", "$A/tmpl/legal.pdf" or die;
put("$A/scripts/deploy.sh", $c{C}, 0755); put("$A/old/deploy-2025.sh", $c{C}, 0755); put("$A/tmpl/deploy.sh.sample", $c{C}, 0644);
put("$A/tmpl/offer-letter.pdf", $c{D}, 0644); put("$A/hr/offer-letter.pdf", $c{D}, 0640, $hr); put("$A/hr/archive/offer-2025.pdf", $c{D}, 0640, $hr);
put("$A/img/banner.png", $c{E1}, 0644); put("$A/img/banner-v2.png", $c{E2}, 0644);
for my $i (1 .. 5) { put("$A/misc/note-$i.txt", body("NOTE-$i-" . int(rand(1e9)), 2000), 0644); }'''
T4_CHECK = r'''use strict; use File::Find; use Digest::SHA;
my $mode = shift; my @files; my $nonreg = 0;
find({ no_chdir => 1, wanted => sub { return if -d $_; if (-f $_ && !-l $_) { push @files, $File::Find::name } else { $nonreg++ } } }, '/srv/lab/assets');
my $hr = (getpwnam('hrbot'))[2]; exit 1 unless defined $hr;
my (%sha, %grp, %byhdr);
for my $p (@files) {
  my @s = stat $p; open my $f, '<', $p or exit 1; binmode $f; my $d = Digest::SHA->new(256); $d->addfile($f); seek $f, 0, 0; my $h = <$f>; $h = '' unless defined $h; chomp $h; close $f;
  my $sha = $d->hexdigest; push @{ $grp{$sha} }, { p => $p, ino => $s[1], mode => $s[2] & 07777, uid => $s[4], gid => $s[5], hdr => $h };
}
if ($mode eq 'link') {
  exit 1 unless @files == 20 && !$nonreg;
  for my $sha (keys %grp) { my %by; for my $e (@{ $grp{$sha} }) { push @{ $by{"$e->{mode}:$e->{uid}:$e->{gid}"} }, $e->{ino} }
    for my $k (keys %by) { my %u = map { $_ => 1 } @{ $by{$k} }; exit 1 if keys %u > 1; } }
  exit 0;
}
if ($mode eq 'safe') { exit(@files == 20 && !$nonreg && keys %grp == 11 ? 0 : 1); }
if ($mode eq 'attrs') {
  exit 1 unless @files == 20 && !$nonreg && keys %grp == 11;
  my $nhr = 0; my %cm; my %cu; for my $sha (keys %grp) { for my $e (@{ $grp{$sha} }) {
    $nhr++ if $e->{uid} == $hr; if ($e->{uid} == $hr) { exit 1 unless $e->{mode} == 0640 && $e->{hdr} eq 'CLASS-D'; }
    $cm{$e->{mode}}++ if $e->{hdr} eq '#!/bin/sh'; $cu{$e->{uid}}++ if $e->{hdr} eq 'CLASS-D'; } }
  exit 1 unless $nhr == 2 && $cm{0755} && $cm{0644} && $cu{0};
  exit 0;
}
exit 1;'''
T4_SOL = r'''find /srv/lab/assets -type f -exec sha256sum {} + | sort
find /srv/lab/assets -type f -printf '%m %u %p\n' | sort -k3
ln -f /srv/lab/assets/img/logo.png /srv/lab/assets/docs/brand/logo-final.png
ln -f /srv/lab/assets/img/logo.png /srv/lab/assets/old/2025/mark.png
ln -f /srv/lab/assets/img/logo.png /srv/lab/assets/tmpl/header-img.png
ln -f /srv/lab/assets/docs/terms-v3.pdf /srv/lab/assets/old/2025/terms.pdf
ln -f /srv/lab/assets/scripts/deploy.sh /srv/lab/assets/old/deploy-2025.sh
ln -f /srv/lab/assets/hr/offer-letter.pdf /srv/lab/assets/hr/archive/offer-2025.pdf
du -sk /srv/lab/assets
find /srv/lab/assets -type f -printf '%n %i %m %u %p\n' | sort -k2,2n

# sha256sum 을 정렬해 해시가 같은 줄을 모으고, find -printf 로 권한·소유자를 함께 본다. 같은 해시라도 권한이 다른 tmpl/deploy.sh.sample(644)과 tmpl/offer-letter.pdf(root 소유)는 합치지 않는다. ln -f 기준 대상 새이름 은 새이름을 기준 대상의 하드 링크로 바꾼다. 일반화하려면 해시+권한+소유자를 키로 삼아 같은 키의 둘째부터 ln -f 하는 bash 스크립트(declare -A 로 첫 파일을 기억)를 만들면 된다. du 는 같은 inode 를 한 번만 세어 줄어든 값이 보인다'''
b.nt('같은 파일이 여러 폴더에 있다: 공간을 돌려받되 권한이 다른 사본은 그대로 둔다',
     '`/srv/lab/assets` 에는 내용이 같은 파일이 이름과 폴더만 달리 여러 벌 있어 공간을 차지합니다. 이 아래의 **내용이 같고 권한·소유자(그룹 포함)도 같은 파일끼리만 하나의 파일(같은 inode)로 합쳐** 공간을 돌려받으세요.\n\n- 파일을 지우거나 심볼릭 링크로 바꾸지 않습니다(파일 개수와 경로는 그대로)\n- 내용이 같아도 권한이나 소유자가 다른 사본은 합치지 않습니다(한쪽 권한이 바뀌게 되므로)\n- 크기만 같고 내용이 다른 파일은 합치지 않습니다',
     '먼저 `find ... -exec sha256sum {} + | sort` 로 해시가 같은 파일을 모아 보세요. 권한과 소유자는 `find -printf "%m %u %p\\n"` 로 같이 봅니다. 합칠 때는 `ln -f 기준파일 바꿀이름` 으로 바꿀 이름을 기준 파일의 하드 링크로 만듭니다. 합친 뒤 `du -sk` 가 줄었는지 보세요.',
     T4_SOL,
     LAB + "\nrm -rf /srv/lab/assets /tmp/.l816_*\n" + PL('s4', T4_SETUP) + "perl /tmp/.l816_s4.pl; rm -f /tmp/.l816_s4.pl",
     [chk('내용·권한·소유자가 같은 파일들이 모두 한 inode 를 공유한다', PL('c4', T4_CHECK) + "perl /tmp/.l816_c4.pl link; r=$?; rm -f /tmp/.l816_c4.pl; exit $r"),
      chk('파일은 하나도 사라지거나 다른 내용으로 바뀌지 않았다', PL('c4', T4_CHECK) + r'''perl /tmp/.l816_c4.pl safe; r=$?; rm -f /tmp/.l816_c4.pl; exit $r'''),
      chk('권한이나 소유자가 다른 사본은 원래 권한과 소유자 그대로이다', PL('c4', T4_CHECK) + r'''perl /tmp/.l816_c4.pl attrs; r=$?; rm -f /tmp/.l816_c4.pl; exit $r''')])

# ---------------------------------------------------------------- 5
T5_SETUP = r'''rm -rf /srv/lab/shared /srv/lab/outside /srv/lab/.s816_5
mkdir -p /srv/lab/shared/drop /srv/lab/shared/reports /srv/lab/shared/spool /srv/lab/shared/uploads /srv/lab/shared/archive /srv/lab/shared/staging /srv/lab/shared/cache/tmp /srv/lab/shared/old/2025 /srv/lab/shared/ops /srv/lab/outside
echo hello > /srv/lab/shared/drop/note.txt; echo x > /srv/lab/shared/reports/q3.csv; echo y > /srv/lab/shared/uploads/in.dat
chmod 666 /srv/lab/shared/drop/note.txt
ln -s /srv/lab/outside /srv/lab/shared/mirror
chmod 777 /srv/lab/shared/cache/tmp /srv/lab/shared/old/2025 /srv/lab/outside
chmod 777 /srv/lab/shared/drop; chmod 772 /srv/lab/shared/reports; chmod 776 /srv/lab/shared/spool
chmod 1777 /srv/lab/shared/uploads; chmod 775 /srv/lab/shared/archive; chmod 770 /srv/lab/shared/staging; chmod 755 /srv/lab/shared/cache /srv/lab/shared/old /srv/lab/shared; chmod 1750 /srv/lab/shared/ops
: > /srv/lab/.s816_5'''
T5_CHECK = r'''use strict;
my %want = ('drop' => '1777', 'reports' => '1772', 'spool' => '1776', 'cache/tmp' => '1777', 'old/2025' => '1777',
  'uploads' => '1777', 'archive' => '775', 'staging' => '770', 'cache' => '755', 'old' => '755', 'ops' => '1750', '.' => '755');
for my $k (keys %want) { my $m = `stat -c %a /srv/lab/shared/$k 2>/dev/null`; chomp $m; exit 1 unless $m eq $want{$k}; }
my $o = `stat -c %a /srv/lab/outside`; chomp $o; exit 1 unless $o eq '777';
my $f = `stat -c %a /srv/lab/shared/drop/note.txt`; chomp $f; exit 1 unless $f eq '666';
exit 1 unless -l '/srv/lab/shared/mirror';
my @t = split /\n/, scalar `find /srv/lab/shared /srv/lab/outside -cnewer /srv/lab/.s816_5 2>/dev/null`;
my %ok = map { ("/srv/lab/shared/$_" => 1) } qw(drop reports spool cache/tmp old/2025);
for my $p (@t) { exit 1 unless $ok{$p}; }
exit 0;'''
T5_SOL = r'''find /srv/lab/shared -type d -perm -0002 ! -perm -1000
find /srv/lab/shared -type d -perm -0002 ! -perm -1000 -exec chmod +t {} +
find /srv/lab/shared -type d -perm -0002 -printf '%m %p\n'

# -perm -0002 는 "others 쓰기 비트가 켜져 있다", ! -perm -1000 은 "sticky 비트가 꺼져 있다" 이다. -type d 로 폴더만 고르고 chmod +t 로 sticky 만 더하면 나머지 권한 비트는 그대로이다. find 는 기본으로 심볼릭 링크를 따라가지 않아 mirror 가 가리키는 폴더는 건드리지 않는다'''
b.nt('아무나 쓸 수 있는 공용 폴더에서 남의 파일까지 지워진다: sticky 가 빠진 폴더만 고치기',
     '`/srv/lab/shared` 아래에는 **다른 사용자(others)에게 쓰기가 열려 있는** 폴더가 여럿 있고, 그중 일부는 sticky 비트가 없어 남이 올린 파일을 아무나 지울 수 있습니다. **others 쓰기가 켜져 있는데 sticky 가 없는 폴더에만** sticky 비트를 켜세요.\n\n- 권한의 나머지 비트는 바꾸지 않습니다(쓰기를 끄거나 다른 권한을 넓히지 않음)\n- 이미 sticky 인 폴더, others 쓰기가 없는 폴더, 파일은 건드리지 않습니다\n- 링크가 가리키는 `/srv/lab/outside` 는 이 점검 범위 밖입니다',
     '`find` 의 `-perm -0002` 는 그 비트가 켜진 것을, 앞에 `!` 를 붙이면 반대를 고릅니다. 폴더만 고르는 조건과 sticky 비트(8진수 1000)를 함께 쓰고, 찾은 폴더에 `chmod +t` 를 적용하세요. 고치기 전에 목록부터 확인하세요.',
     T5_SOL,
     LAB + "\n" + T5_SETUP,
     [chk('others 쓰기가 열려 있던 폴더가 모두 sticky 이고 기존 권한 비트는 그대로이다', PL('c5', T5_CHECK) + "perl /tmp/.l816_c5.pl; r=$?; rm -f /tmp/.l816_c5.pl; exit $r")])

# ---------------------------------------------------------------- 6
T6_SETUP = r'''use strict; srand(time ^ ($$ << 8));
system("rm -rf /srv/lab/upload /tmp/upload.tar.gz"); system("mkdir -p '/srv/lab/upload/sub dir'");
chdir '/srv/lab/upload' or die;
for my $n ("report 1.txt", "-draft.txt", "--help", "normal.csv", ".env.example", "line\nbreak.txt", "sub dir/-old.log", "skip.part", "keep\nme.part", "sub dir/x.part") {
  open my $f, '>', $n or die "open: $!"; print $f "T816-" . int(rand(1e12)) . "\nbody " . int(rand(1e12)) . "\n"; close $f; }'''
T6_CHECK = r'''use strict; use File::Find;
my $src = '/srv/lab/upload'; my %exp;
find({ no_chdir => 1, wanted => sub { return unless -f $_ && !-l $_; my $r = substr($File::Find::name, length($src) + 1); return if $r =~ /\.part$/; $exp{$r} = 1; } }, $src);
exit 1 unless keys %exp == 7;
exit 1 unless -s '/tmp/upload.tar.gz';
my $d = `mktemp -d`; chomp $d; my $rc = system("tar xf /tmp/upload.tar.gz -C '$d' >/dev/null 2>&1");
my %got;
find({ no_chdir => 1, wanted => sub { return unless -f $_ && !-l $_; $got{ substr($File::Find::name, length($d) + 1) } = 1 } }, $d);
my $res = 1;
if ($rc == 0 && keys %got == 7) {
  my ($first) = sort keys %exp; my ($pre) = grep { $_ eq $first || substr($_, -length($first) - 1) eq "/$first" } keys %got;
  if (defined $pre) { my $prefix = substr($pre, 0, length($pre) - length($first)); $res = 0;
    for my $r (keys %exp) { my $g = "$d/$prefix$r"; if (!-f $g) { $res = 1; last }
      local $/; open my $a, '<', "$src/$r" or do { $res = 1; last }; open my $c, '<', $g or do { $res = 1; last }; my ($x, $y) = (<$a>, <$c>); if ($x ne $y) { $res = 1; last } } }
}
system("rm -rf '$d'"); exit $res;'''
T6_SOL = r'''tar czf /tmp/upload.tar.gz --exclude='*.part' -C /srv/lab/upload .
tar tzf /tmp/upload.tar.gz

# -C 로 폴더를 옮겨 묶고 마지막의 . 로 숨김 파일과 하위 폴더까지 담는다. --exclude 는 이름 패턴에 맞는 파일을 뺀다. 경로가 ./ 로 시작하므로 -draft.txt 나 --help 가 옵션으로 읽히지 않고, 줄바꿈이 든 이름도 목록을 거치지 않아 안전하다. 파일 목록을 find 로 만들어야 할 때는 find . -type f ! -name '*.part' -print0 | tar czf /tmp/upload.tar.gz --null -T - 처럼 NUL 로 구분한다(줄 단위 목록은 줄바꿈 이름을 쪼갠다)'''
b.nt('업로드 폴더를 묶는데 어떤 파일은 빠지고 어떤 파일은 오류가 난다',
     '`/srv/lab/upload` (하위 폴더 포함)의 **이름이 `.part` 로 끝나는 파일을 뺀 모든 일반 파일**을 `/tmp/upload.tar.gz` 하나로 묶으세요. 숨김 파일과 폴더 안 파일도 들어가야 합니다. 폴더 안에는 이름에 공백이 있는 파일, `-` 로 시작하는 파일, 줄바꿈이 든 이름이 섞여 있습니다. 묶인 파일의 내용은 원본과 같아야 합니다.',
     '`tar` 의 `--exclude="*.part"` 로 패턴에 맞는 파일을 뺄 수 있고, `-C 폴더 .` 로 그 폴더 안을 숨김 파일까지 묶을 수 있습니다. 파일 이름을 줄 단위 목록으로 `tar` 에 넘기는 방법은 줄바꿈이 든 이름에서 깨집니다(꼭 목록이 필요하면 `find -print0` 와 `tar --null -T -`).',
     T6_SOL,
     LAB + "\n" + PL('s6', T6_SETUP) + "perl /tmp/.l816_s6.pl; rm -f /tmp/.l816_s6.pl",
     [chk('.part 가 아닌 모든 파일이(숨김·하위 폴더 포함) 같은 내용으로 묶여 있고 .part 파일은 없다', PL('c6', T6_CHECK) + "perl /tmp/.l816_c6.pl; r=$?; rm -f /tmp/.l816_c6.pl; exit $r")])

# ---------------------------------------------------------------- 7
T7_SETUP = r'''use strict; srand(time ^ ($$ << 8)); use POSIX qw(mktime);
sub utc { my ($y, $m, $d) = @_; return POSIX::floor(Time::Local::timegm(0, 0, 0, $d, $m - 1, $y)); }
use Time::Local;
for my $u (qw(dana gwen ivan)) { system("id $u >/dev/null 2>&1 && userdel $u >/dev/null 2>&1"); }
system("useradd -M -u 3101 -s /usr/sbin/nologin dana; useradd -M -u 3103 -s /usr/sbin/nologin gwen; useradd -M -u 3104 -s /usr/sbin/nologin ivan");
system("mkdir -p /srv/lab/audit /srv/lab/data");
open my $l, '>', '/srv/lab/audit/account-changes.log' or die;
print $l "2026-08-14 removed ethan uid=3102\n2026-09-02 removed fiona uid=3103\n2026-09-20 removed harry uid=3104\n2026-09-21 created ivan uid=3104\n2026-10-09 created gwen uid=3103\n"; close $l;
my @dirs = qw(site/css site/img reports/q2 reports/q3 tmp/cache backup/2026 shared/team shared/docs);
my %used;
sub mkf { my ($uid, $lo, $hi) = @_; my ($p, $t); do { $p = sprintf("/srv/lab/data/%s/%s-%04d.dat", $dirs[int(rand(@dirs))], (qw(doc img rec log cfg))[int(rand(5))], int(rand(9000)) + 1000) } while $used{$p}++;
  (my $d = $p) =~ s{/[^/]*$}{}; system("mkdir", "-p", $d); open my $f, '>', $p or die; print $f "x" x (50 + int(rand(500))); close $f;
  $t = $lo + int(rand($hi - $lo)); utime $t, $t, $p; chown $uid, 0, $p; }
my $Y = 86400;
my ($t0, $d0814, $d0902, $d0920, $d0921, $d1009, $now) = (utc(2025,1,10), utc(2026,8,14), utc(2026,9,2), utc(2026,9,20), utc(2026,9,21), utc(2026,10,9), time);
mkf(3101, $t0, $now - 3600) for 1 .. 6;
mkf(3102, $t0, $d0814 - 2 * $Y) for 1 .. 4;
mkf(3103, $t0, $d0902 - 2 * $Y) for 1 .. 5;
mkf(3103, $d1009 + 2 * $Y, $now - 3600) for 1 .. 4;
mkf(3104, $t0, $d0920 - 2 * $Y) for 1 .. 3;
mkf(3104, $d0921 + 2 * $Y, $now - 3600) for 1 .. 3;'''
T7_CHECK = r'''use strict; use Time::Local; use File::Find;
my %rm; my %cr;
open my $l, '<', '/srv/lab/audit/account-changes.log' or exit 1;
while (<$l>) { if (/^(\d+)-(\d+)-(\d+) removed \S+ uid=(\d+)/) { $rm{$4} = timegm(0, 0, 0, $3, $2 - 1, $1) } elsif (/^(\d+)-(\d+)-(\d+) created \S+ uid=(\d+)/) { $cr{$4} = timegm(0, 0, 0, $3, $2 - 1, $1) } }
my %exp; my %cnt;
find({ no_chdir => 1, wanted => sub { return unless -f $_ && !-l $_; my @s = stat $_; $cnt{$s[4]}++;
  my $u = $s[4]; return unless exists $rm{$u}; return if exists $cr{$u} && $s[9] >= $cr{$u}; $exp{$File::Find::name} = 1; } }, '/srv/lab/data');
exit 1 unless $cnt{3101} == 6 && $cnt{3102} == 4 && $cnt{3103} == 9 && $cnt{3104} == 6 && keys %exp == 12;
my $mode = shift;
exit 0 if $mode eq 'keep';
open my $g, '<', '/tmp/ex-owner.txt' or exit 1; my @got = sort grep { length } map { s/\s+$//r } <$g>;
my @e = sort keys %exp; exit 1 unless @got == @e; for my $i (0 .. $#e) { exit 1 unless $got[$i] eq $e[$i] } exit 0;'''
T7_SOL = r'''cat /srv/lab/audit/account-changes.log
getent passwd 3102 3103 3104
find /srv/lab/data -type f -uid 3102 > /tmp/ex-owner.txt
find /srv/lab/data -type f -uid 3103 ! -newermt 2026-10-09 >> /tmp/ex-owner.txt
find /srv/lab/data -type f -uid 3104 ! -newermt 2026-09-21 >> /tmp/ex-owner.txt
sort -o /tmp/ex-owner.txt /tmp/ex-owner.txt
wc -l /tmp/ex-owner.txt

# 계정이 지워진 뒤 uid 가 다시 쓰이면 ls -l 은 새 사람의 이름을 보여 주지만, 그 파일이 새 사람의 것이라는 뜻은 아니다. 재사용되지 않은 uid(3102)는 전부 옛 주인의 것이고, 재사용된 uid(3103, 3104)는 새 계정을 만든 날 이전에 수정된 파일만 옛 주인의 것이다. 첫 find 만 > 이고 나머지는 >> 로 이어 붙인다. -nouser 는 3102 만 찾는다. 한 번에 하려면 find ... \( -uid 3102 -o \( -uid 3103 ! -newermt 2026-10-09 \) -o \( -uid 3104 ! -newermt 2026-09-21 \) \) 로 묶는다'''
b.nt('퇴사한 사람의 파일을 정리하려는데 -nouser 가 일부만 찾는다: 옛 주인의 파일 가려내기',
     '기록 `/srv/lab/audit/account-changes.log` 를 읽고, uid 가 다른 사람에게 다시 배정되기 전에 옛 주인이 가졌던 파일을 가려내세요. 이 기록에는 지워진 계정과 새로 만든 계정이 날짜와 함께 남아 있습니다. `/srv/lab/data` 아래에서 **지금은 없는 계정(기록에서 삭제된 계정)이 소유했던 일반 파일**을 모두 찾아 경로를 한 줄에 하나씩 `/tmp/ex-owner.txt` 에 저장하세요. 어떤 uid 는 지워진 뒤 다른 사람에게 다시 배정되어 `ls -l` 에는 새 사람의 이름으로 보이는데, 새 사람이 계정을 만든 날 **이전에 수정된** 파일은 옛 주인의 것입니다. 소유자나 수정 시각을 바꾸지 마세요.',
     '`getent passwd 번호` 로 uid 가 지금 누구에게 배정돼 있는지, `find` 의 `-uid` 로 그 번호의 파일을 찾을 수 있습니다. 같은 uid 라도 수정 시각이 계정 생성일보다 앞인지 뒤인지로 옛 주인과 새 주인을 가릅니다(`-newermt 날짜` 와 그 반대). 파일 시각은 `stat` 이나 `find -printf` 로 볼 수 있습니다.',
     T7_SOL,
     LAB + "\nrm -rf /srv/lab/data /srv/lab/audit /tmp/ex-owner.txt\n" + PL('s7', T7_SETUP) + "perl /tmp/.l816_s7.pl; rm -f /tmp/.l816_s7.pl",
     [chk('옛 주인(삭제된 계정)의 파일 목록이 정확히 맞다', PL('c7', T7_CHECK) + "perl /tmp/.l816_c7.pl list; r=$?; rm -f /tmp/.l816_c7.pl; exit $r"),
      chk('파일의 소유자와 개수는 그대로이다', PL('c7', T7_CHECK) + "perl /tmp/.l816_c7.pl keep; r=$?; rm -f /tmp/.l816_c7.pl; exit $r")])

# ---------------------------------------------------------------- 퀴즈
b.choice('풀어서 배포한 파일이 배포 표시 파일보다 새롭게 보이지 않는다',
         '배포 스크립트가 표시 파일 `/srv/app/.deployed` 를 `touch` 로 만든 직후 `tar xzf release.tgz -C /srv/app` 으로 새 버전을 풀었습니다. 그런데 `find /srv/app -type f -newer /srv/app/.deployed` 는 방금 풀린 파일을 거의 찾지 못했습니다. 이유와 풀린 파일을 찾는 방법으로 맞는 것은?',
         '`-newer` 가 비교하는 시각이 무엇인지, 파일을 풀거나 복사할 때 그 시각이 어떻게 되는지 생각해 보세요.',
         ['풀 때 옛 수정 시각이 복원돼 -newer 가 놓치므로, 상태 변경 시각을 보는 -cnewer 로 찾는다', '풀린 파일은 읽기 전용으로 표시돼 find 가 건너뛰므로, -L 을 붙여 링크까지 모두 따라가며 찾는다', 'tar 는 파일을 압축한 채로 두기 때문에 find 가 못 읽으므로, 먼저 gunzip 으로 모두 푼 뒤 찾는다', 'tar 는 풀 때 수정 시각을 0 으로 지우므로, -newer 대신 -mmin 으로 분 단위 조건을 줘서 찾는다'], 0,
         'tar 로 풀면 묶음에 기록된 수정 시각(mtime)이 파일에 복원되어 mtime 은 옛날 그대로입니다. 그래서 mtime 을 비교하는 -newer 는 방금 풀린 파일을 "표시 파일보다 오래됐다" 고 봅니다. 반면 상태 변경 시각(ctime)은 파일이 디스크에 새로 만들어진 시각으로 항상 지금이 되고 사용자가 임의로 되돌릴 수 없어, -cnewer 로 비교하면 풀린 파일이 잡힙니다. cp -p 로 복사한 파일도 같습니다. 풀린 파일은 읽기 전용이 아니고, tar 가 mtime 을 0 으로 지우지도 않으며, find 는 파일 내용을 읽지 않고 이름과 속성만 봅니다.')
b.fill('소유자를 이름이 아니라 uid 번호로 찍기', '계정이 지워졌다가 같은 번호를 다른 사람이 다시 받은 서버에서, 파일의 소유자를 이름이 아니라 **숫자 uid** 로 찍어 보려 합니다. `find` 의 출력 서식 글자를 채우세요.', '소유자 이름과 번호를 찍는 글자가 따로 있습니다. 대문자와 소문자가 다릅니다.',
       "find /srv/lab/data -type f -printf '%{0} %p\\n'", ['U', 'u', 'G', 'g', 'i'], [0],
       '`%U` 는 파일 소유자의 숫자 uid, `%u` 는 소유자 이름(계정이 없으면 숫자)입니다. 이름은 계정이 지워졌다 다시 쓰이면 새 사람의 이름으로 바뀌어 보이지만 번호는 파일에 저장된 값 그대로라 옛 주인을 따질 때 믿을 수 있습니다. `%G`/`%g` 는 그룹의 번호/이름, `%i` 는 inode 번호입니다.')
b.order('중복 파일을 하드 링크로 합치는 순서', '`/srv/assets` 아래의 중복 파일을 하드 링크로 합치려 합니다. 원칙은 값싼 검사부터 하고, 되돌리기 어려운 변경은 모든 검사가 끝난 뒤에 하며, 효과 확인은 변경 뒤에 하는 것입니다. 순서에 맞게 놓으세요.', '값싼 검사로 후보를 줄이고, 되돌리기 어려운 변경은 확인 뒤로 미룬다는 원칙으로 놓아 보세요.',
        ['해시가 같은 후보끼리 cmp 로 바이트까지 같은지 확인한다', '목록의 정보만으로 크기·권한·소유자가 모두 같은 파일끼리 묶는다', '묶음마다 대표 파일 하나를 두고 나머지를 그 파일의 하드 링크로 바꾼다', '묶음 안에서 sha256 해시가 같은 파일끼리 다시 묶는다', 'du 와 링크 수로 줄어든 공간과 내용이 그대로인지 확인한다'], [1, 3, 0, 2, 4],
        '목록 정보(크기·권한·소유자)는 파일을 읽지 않아 가장 싸므로 먼저 후보를 줄입니다. 남은 묶음에서 해시를 계산해 내용이 같은 후보로 좁히고, 해시가 같아도 우연히 충돌할 수 있으니 마지막 확인으로 cmp 를 합니다. 모든 확인이 끝난 뒤에야 나머지를 대표 파일의 하드 링크로 바꾸고(되돌리기 어려운 변경), 끝으로 du 와 링크 수로 공간이 줄었는지 확인합니다.')

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/srv/lab/ingest/fmt.sh', runs=['bash /srv/lab/ingest/fmt.sh /srv/lab/ingest/stock.tsv | perl /srv/lab/ingest/load.pl'], end='셸의 printf 와 이 환경의 awk 는 폭을 바이트로 센다. 한글은 한 글자가 3바이트라 칸이 어긋난다', hint='bash 의 `printf` 는 한글 이름에서 폭을 바이트로 세어 칸이 어긋납니다(`printf "[%-6s]\\n" 한글` 로 시험해 보세요). 파이썬은 글자 단위로 셉니다. 자르기는 `s[:10]`, 오른쪽을 공백으로 채우기는 `s.ljust(10)` 입니다.', code=r'''
#!/bin/bash
python3 -X utf8 - "$1" <<'PY'
import sys
for line in open(sys.argv[1], encoding="utf-8"):
    name, qty, state = line.rstrip("\n").split("\t")
    #[ 품목명은 10글자, 수량은 5칸 오른쪽, 상태는 6칸 왼쪽 정렬로 한 줄을 출력한다. f"{name[:10]:<10}" 처럼 쓴다
    #> 파이썬은 글자 수로 폭을 맞춘다. < 는 왼쪽, > 는 오른쪽 정렬이고 [:10] 은 앞 10글자만 남긴다
    print(f"{name[:10]:<10} {qty:>5} {state:<6}")
    #]
PY
'''),
})

if __name__ == '__main__':
    preview(b)
