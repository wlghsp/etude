import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1375: 스토리지 단원 21(스토리지 기초) 쉬운 실습 — 퀴즈 393(Ceph 운영: OSD up/down·in/out, PG 상태, 풀 size·min_size) 바로 뒤, 1016 앞에 둔다.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 스토리지 실습 비율(35.6%)이 다른 비공개 분야보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조": 393 의 noout 플래그, down 에서 out 으로(mon_osd_down_out_interval), down 이면서 in,
#   min_size, 풀 삭제 조건(mon_allow_pool_delete·이름 두 번·확인 옵션)을 현장 출력으로 손으로 따져 보고 명령을 적는다.
# 겹침 점검(분야 전체 실습 제목 + new_sets·migrations 를 ceph osd set, unset, noout, add-noout, set-group, down_out_interval, pool delete, mon_allow_pool_delete,
#   ok-to-stop, pgs_brief, acting, min_size 로 grep):
#   1016(통째로 내려간 호스트, size·min_size 가 약한 풀, nearfull OSD, osd 단위 장애 도메인, 지금 inactive 인 PG — 풀이 주석에 noout 언급만),
#   594(ceph -s·df·osd dump 읽기), 1030(PG 수·용량 계산), 623(EC 용량·프로파일 명령), 393(퀴즈: 삭제 조건·down→out·noout 개념).
#   겹치지 않게: 1 정비 뒤 남은 플래그 중 정비용만 풀기, 2 down 이면서 in 인 OSD 가 자동으로 out 될 시각 계산, 3 빈 시험 풀 하나만 삭제하는 명령 순서,
#   4 "이 OSD 를 더 멈추면" 멈출 PG(1016:5 는 지금 멈춘 PG 를 STATE 로 찾기만 한다), 5 호스트 하나에만 noout 걸기.
# 샌드박스 linux: Ceph 클러스터가 없어 ceph osd tree·osd dump·health detail·df·pg dump 출력 사본을 읽고, 실행할 ceph 명령은 파일에 적는다.
#   값·이름·OSD 배치는 매번 바뀌고 기대값은 /var/tmp/.lab_*(위협 모델 안). setup 은 python3 없이 perl. 명령 적기는 sudo·줄 끝 역슬래시(joined)를 받는다.
#   down→out 은 mon_osd_down_out_interval 만 쓰고(기본 600초), 호스트·랙 전체가 내려간 경우(mon_osd_down_out_subtree_limit)는 만들지 않는다.

D = '/srv/ceph'
PREP = 'set -e\numask 022\nrm -rf /srv/ceph /var/tmp/.lab_*; mkdir -p /srv/ceph\ncd /srv/ceph\n'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def setup(body, retry=False):
    run = 'for i in $(seq 1 30); do bash /var/tmp/.s.sh && break; done' if retry else 'bash /var/tmp/.s.sh'
    return put('/var/tmp/.s.sh', PREP + body) + f' && {run}; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def lines_eq(f, ans):
    """빈 줄을 빼고, 줄마다 공백을 하나로 줄인 목록이 기대값과 같다(순서 무관)"""
    return (f'[ -s /var/tmp/{ans} ] && [ -f {f} ] && [ "$(grep -v "^[[:space:]]*$" {f} | tr -s " \\t" "  " | sed "s/^ //; s/ $//" | sort -u)" = "$(sort -u /var/tmp/{ans})" ] '
            f'&& [ "$(grep -cv "^[[:space:]]*$" {f})" = "$(sort -u /var/tmp/{ans} | wc -l)" ]')


# ceph osd tree 를 만드는 perl 조각. 호스트 4~5대, 호스트마다 OSD 3~4개.
TREE = r'''
sub tree { my ($hosts, $st) = @_; my $out = "ID   CLASS  WEIGHT    TYPE NAME        STATUS  REWEIGHT  PRI-AFF\n"; my $tot = 0; my @lines; my $hid = -3;
  for my $h (@$hosts) { my ($name, @osd) = @$h; my $w = 0; my @ol;
    for my $o (@osd) { $w += 3.63869; my ($s, $rw) = @{$st->{$o} // ["up", "1.00000"]};
      push @ol, sprintf("%3d    hdd   3.63869          osd.%-3d     %5s   %s  1.00000\n", $o, $o, $s, $rw) }
    push @lines, sprintf("%3d         %8.5f      host %s\n", $hid, $w, $name), @ol; $hid -= 2; $tot += $w }
  return $out . sprintf(" -1         %8.5f  root default\n", $tot) . join("", @lines) }
'''

b = SetBuilder(1375, 'Ceph 정비와 운영 명령 따져 보기: 정비 뒤 남은 플래그 풀기, down 인 OSD 가 out 될 시각, 빈 시험 풀만 지우기, 더 멈추면 멈출 PG, 호스트 하나에만 noout',
               '앞 퀴즈에서 배운 noout 플래그, down 과 out, min_size, 풀 삭제 조건을 정비 상황에 맞춰 손으로 따져 봅니다. '
               '이 실습 환경에는 Ceph 클러스터가 없어서, 현장에서 모은 ceph osd tree·osd dump·health detail·df·pg dump 출력을 읽고 실행할 명령을 파일에 적습니다.',
               'linux', '스토리지', 21, 644, '🐙',
               [{"title": "Ceph 문서: OSD 정비(noout, set-group)", "url": "https://docs.ceph.com/en/latest/rados/operations/health-checks/#osdmap-flags"},
                {"title": "Ceph 문서: OSD 와 PG 모니터링(down·out, mon_osd_down_out_interval)", "url": "https://docs.ceph.com/en/latest/rados/operations/monitoring-osd-pg/"},
                {"title": "Ceph 문서: 풀 삭제", "url": "https://docs.ceph.com/en/latest/rados/operations/pools/#deleting-a-pool"},
                {"title": "Ceph 문서: 배치 그룹 상태(acting set, min_size)", "url": "https://docs.ceph.com/en/latest/rados/operations/pg-states/"}], 1375)
b.use_case = '정비 전후 Ceph 플래그를 바르게 세우고 풀고, down 인 OSD 가 언제 out 될지 계산하고, OSD 를 더 멈춰도 되는지 PG 로 따지고, 풀을 안전하게 지울 수 있어요.'

# 1 정비 뒤 남은 플래그 풀기
S1 = setup(r'''perl -e '
srand();
my @maint = grep { rand() < 0.6 } ("noout", "norebalance", "nobackfill", "norecover", "nodown"); @maint = ("noout") unless @maint;
push @maint, "norebalance" if @maint == 1 && $maint[0] ne "norebalance";
my @keep = grep { rand() < 0.7 } ("noscrub", "nodeep-scrub"); @keep = ("nodeep-scrub") unless @keep;
my @all = (@maint, @keep); my %ord = map { $_ => $_ } @all;
my @order = grep { $ord{$_} } ("noout", "nodown", "nobackfill", "norebalance", "norecover", "noscrub", "nodeep-scrub");
open F, ">osd-dump-flags.txt"; printf F "flags %s,sortbitwise,recovery_deletes,purged_snapdirs,pglog_hardlimit\n", join(",", @order); close F;
open F, ">health-detail.txt"; printf F "HEALTH_WARN %s flag(s) set\n[WRN] OSDMAP_FLAGS: %s flag(s) set\n", join(",", @order), join(",", @order); close F;
open F, ">maint-log.txt";
print F "[정비 기록] stor03 디스크 교체\n";
printf F "02:00 %s\n", join("  ", map { "ceph osd set $_" } grep { my $x = $_; grep { $_ eq $x } @maint } @order);
print F "02:05 stor03 끄고 디스크 교체, 02:40 다시 켬\n02:45 OSD 모두 up/in 확인. (플래그 정리는 다음 사람이)\n"; close F;
open F, ">scrub-policy.txt"; print F "# 스크럽 정책: 업무 시간 부하를 줄이려고 스크럽 막기 플래그(noscrub·nodeep-scrub)는 야간 작업 스크립트가 따로 세우고 푼다. 사람이 손대지 않는다.\n"; close F;
open F, ">/var/tmp/.lab_q1"; print F map { "$_\n" } sort @maint; close F;
'
''')

b.nt('정비 뒤 남은 플래그 중 정비용만 풀기',
     f'어젯밤 디스크 교체 정비가 끝났는데 클러스터가 아직 `HEALTH_WARN` 입니다. `ceph health detail` 이 `{D}/health-detail.txt`, `ceph osd dump | grep flags` 가 `{D}/osd-dump-flags.txt`, '
     f'정비 기록이 `{D}/maint-log.txt`, 스크럽 정책이 `{D}/scrub-policy.txt` 에 있습니다.\n\n'
     f'**정비 때문에 세운 플래그만** 푸는 `ceph osd unset 플래그` 명령을 `{D}/unset.sh` 에 한 줄에 하나씩 적으세요(실행하지 않습니다). '
     '스크럽 정책이 관리하는 플래그와 `sortbitwise` 처럼 클러스터가 늘 켜 두는 기능 표시는 건드리지 않습니다.',
     '정비 기록의 `ceph osd set` 줄에 무엇을 세웠는지 있습니다. 지금 세워진 플래그(`OSDMAP_FLAGS`)와 견주어, 정비 때 세운 것만 고릅니다. `unset` 은 한 번에 플래그 하나를 받습니다.',
     f"cd {D}; cat health-detail.txt osd-dump-flags.txt maint-log.txt scrub-policy.txt\n"
     "grep -o 'ceph osd set [a-z-]*' maint-log.txt | awk '{print \"ceph osd unset \" $4}' > unset.sh\n"
     "cat unset.sh\n\n"
     "# noout 을 잊고 두면 진짜로 고장 난 OSD 도 out 되지 않아 복구가 시작되지 않는다. norebalance·nobackfill·norecover 가 남으면 데이터가 제자리로 가지 못한다\n"
     "# 풀고 나서 ceph -s 로 OSDMAP_FLAGS 경고가 사라지고 PG 가 active+clean 으로 돌아오는지 본다",
     S1,
     joined(f'{D}/unset.sh', [
         chk('ceph osd unset 명령만 적었다', f'[ -f {D}/unset.sh ] && grep -vE "^[[:space:]]*(#|$)" {D}/unset.sh | grep -q . && ! grep -vE "^[[:space:]]*(#|$)" {D}/unset.sh | grep -vqE "^[[:space:]]*(sudo[[:space:]]+)?ceph[[:space:]]+osd[[:space:]]+unset[[:space:]]+[a-z-]+[[:space:]]*(#.*)?$"'),
         chk('푼 플래그가 정비 때 세운 것과 같다', f'[ "$(sed "s/#.*//" {D}/unset.sh | awk \'$NF ~ /^[a-z-]+$/ && /unset/ {{print $NF}}\' | sort)" = "$(cat /var/tmp/.lab_q1)" ]')]))

# 2 down 이면서 in 인 OSD 가 out 될 시각
S2 = setup(r'''perl -e '
''' + TREE + r'''
srand();
my $iv = (600, 900, 1200, 1800)[int(rand(4))];
my @hosts; my $o = 0; for my $h (1..5) { push @hosts, [sprintf("stor%02d", $h), map { $o++ } 1 .. (3 + int(rand(2)))] }
my @osds = map { @$_[1..$#$_] } @hosts; for my $i (reverse 1..$#osds) { my $j = int(rand($i + 1)); @osds[$i, $j] = @osds[$j, $i] }
my $now = 3 * 3600 + 30 * 60 + int(rand(1800));
my (%st, @ev, @ans);
my @in = splice(@osds, 0, 2 + int(rand(2))); my @out = splice(@osds, 0, 1 + int(rand(2)));
for my $x (@in) { my $t = $now - 30 - int(rand($iv - 90)); $st{$x} = ["down", "1.00000"]; push @ev, [$t, $x];
  my $at = $t + $iv; push @ans, sprintf("osd.%d %02d:%02d:%02d\n", $x, int($at / 3600), int($at / 60) % 60, $at % 60) }
for my $x (@out) { my $t = $now - $iv - 120 - int(rand(5000)); $st{$x} = ["down", "      0"]; push @ev, [$t, $x] }
for my $x (@osds[0..1]) { my $t = $now - int(rand(7000)) - 600; push @ev, [$t, $x, "boot"] }
sub hms { my $t = shift; sprintf("%02d:%02d:%02d", int($t / 3600), int($t / 60) % 60, $t % 60) }
open F, ">osd-tree.txt"; print F tree(\@hosts, \%st); close F;
open F, ">config.txt"; print F "\$ ceph config get mon mon_osd_down_out_interval\n$iv\n"; close F;
open F, ">events.txt"; print F "# 모니터 로그에서 뽑은 OSD 사건 (2026-12-22, 시:분:초)\n";
for my $e (sort { $a->[0] <=> $b->[0] } @ev) { printf F "%s osd.%d %s\n", hms($e->[0]), $e->[1], ($e->[2] // "") eq "boot" ? "boot (up)" : "marked down" } close F;
open F, ">now.txt"; print F "지금 시각: 2026-12-22 ", hms($now), "\n"; close F;
open F, ">/var/tmp/.lab_q2"; print F sort @ans; close F;
'
''')

b.nt('down 이면서 in 인 OSD 가 out 될 시각 계산하기',
     f'`ceph osd tree` 출력이 `{D}/osd-tree.txt`, OSD 가 down 으로 표시된 시각이 `{D}/events.txt`, 모니터 설정 `mon_osd_down_out_interval`(초)이 `{D}/config.txt`, 지금 시각이 `{D}/now.txt` 에 있습니다.\n\n'
     'OSD 가 down 이 되면 모니터는 이 시간만큼 기다렸다가 그래도 돌아오지 않으면 **out** 으로 표시하고, 그때부터 그 OSD 의 데이터를 다른 OSD 로 다시 만들기 시작합니다. '
     'tree 의 `REWEIGHT` 가 `0` 이면 이미 out, `1.00000` 이면 아직 in 입니다.\n\n'
     f'지금 **down 이면서 아직 in** 인 OSD 마다 자동으로 out 될 시각을 `{D}/out-at.txt` 에 `osd.번호 시:분:초` 로 한 줄에 하나씩 적으세요(예: `osd.7 03:41:09`). '
     '이미 out 인 OSD 와 up 인 OSD 는 적지 않습니다. 그사이 아무도 손대지 않는다고 봅니다.',
     'tree 에서 STATUS 가 down 이고 REWEIGHT 가 0 이 아닌 OSD 를 고르고, events 에서 그 OSD 가 down 된 시각을 찾아 초로 바꾼 뒤 interval 을 더합니다. '
     '`echo 03:12:44 | awk -F: \'{print $1*3600 + $2*60 + $3}\'` 처럼 초로 바꾸고, 더한 뒤 `printf "%02d:%02d:%02d"` 로 되돌립니다.',
     f"cd {D}; cat osd-tree.txt config.txt events.txt now.txt\n"
     "iv=$(tail -1 config.txt)\n"
     "awk '$(NF-1) == \"1.00000\" && $(NF-2) == \"down\" {print $4}' osd-tree.txt > /tmp/down-in\n"
     "cat /tmp/down-in\n"
     "awk -v iv=$iv 'NR == FNR {want[$1] = 1; next} /marked down/ && ($2 in want) {split($1, t, \":\"); s = t[1] * 3600 + t[2] * 60 + t[3] + iv\n"
     "  printf \"%s %02d:%02d:%02d\\n\", $2, int(s / 3600), int(s / 60) % 60, s % 60}' /tmp/down-in events.txt > out-at.txt\n"
     "cat out-at.txt\n\n"
     "# 금방 돌아올 정비라면 그 시각 전에 noout 을 세워 두어야 쓸데없는 재복제가 일어나지 않는다\n"
     "# 반대로 디스크가 정말 죽었으면 기다리지 않고 ceph osd out osd.N 으로 바로 out 해서 복구를 앞당길 수 있다",
     S2,
     [chk('out 될 OSD 와 시각이 맞다', lines_eq(f'{D}/out-at.txt', '.lab_q2'))])

# 3 빈 시험 풀만 지우기
S3 = setup(r'''perl -e '
srand();
my @pools = ([".mgr", 1, 1], ["rbd", 2, 32], ["cephfs.data", 3, 64], ["cephfs.meta", 4, 16]);
my @tests = map { sprintf("test-%s", $_) } ("bench", "loadgen", "migr", "perf", "qa");
for my $i (reverse 1..$#tests) { my $j = int(rand($i + 1)); @tests[$i, $j] = @tests[$j, $i] }
my @t = @tests[0..2]; my $id = 5; my $empty = $t[int(rand(3))];
open F, ">ceph-df.txt"; print F "--- RAW STORAGE ---\nCLASS     SIZE    AVAIL     USED  RAW USED  %RAW USED\nhdd    65 TiB   41 TiB   24 TiB    24 TiB      36.92\nTOTAL  65 TiB   41 TiB   24 TiB    24 TiB      36.92\n\n--- POOLS ---\n";
printf F "%-12s %3s %4s %8s %8s %8s %6s %9s\n", "POOL", "ID", "PGS", "STORED", "OBJECTS", "USED", "%USED", "MAX AVAIL";
my @rows = map { $_->[0] eq ".mgr" ? [".mgr", 1, 1, sprintf("%d KiB", 300 + int(rand(600))), 2] : $_->[0] eq "cephfs.meta" ? ["cephfs.meta", 4, 16, sprintf("%d GiB", 2 + int(rand(30))), int(20000 + rand(90000))] : [$_->[0], $_->[1], $_->[2], sprintf("%.1f TiB", 1 + rand(6)), int(100000 + rand(900000))] } @pools;
for my $n (@t) { push @rows, $n eq $empty ? [$n, $id++, 32, "0 B", 0] : [$n, $id++, 32, sprintf("%d GiB", 20 + int(rand(400))), int(5000 + rand(90000))] }
for my $r (@rows) { my ($n, $i, $pg, $stored, $obj) = @$r; my ($v, $u) = split " ", $stored;
  printf F "%-12s %3d %4d %8s %8s %8s %6s %9s\n", $n, $i, $pg, $stored, $obj < 1000 ? $obj : sprintf("%.0fk", $obj / 1000), $obj == 0 ? "0 B" : sprintf("%s %s", $u eq "TiB" ? sprintf("%.1f", $v * 3) : $v * 3, $u), $obj == 0 ? "0" : sprintf("%.2f", 0.1 + rand(20)), "13 TiB" }
close F;
open F, ">ticket.txt"; print F "[요청] 성능 시험이 끝나 test- 로 시작하는 시험 풀 가운데 데이터가 하나도 없는(객체 0개) 풀을 지워 주세요. 데이터가 남은 시험 풀은 다른 팀이 아직 씁니다.\n"; close F;
open F, ">config.txt"; print F "\$ ceph config get mon mon_allow_pool_delete\nfalse\n"; close F;
open F, ">/var/tmp/.lab_q3"; print F "$empty\n"; close F;
'
''')

DEL_OK = r'''perl -e '
open A, "/var/tmp/.lab_q3"; chomp(my $p = <A>); open F, shift; my @l = grep { /\S/ } map { s/#.*//r } <F>; my ($allow, $del, $back, $i) = (-1, -1, -1, 0);
for (@l) { my @t = split " "; shift @t if $t[0] eq "sudo"; exit 1 unless $t[0] eq "ceph"; shift @t; my $s = join(" ", @t);
  if ($s =~ /^config set (mon|global) mon_allow_pool_delete (true|1)$/) { $allow = $i if $allow < 0 }
  elsif ($s =~ /^config set (mon|global) mon_allow_pool_delete (false|0)$/) { $back = $i if $allow >= 0 }
  elsif ($s =~ /^osd pool (delete|rm) (\S+) (\S+) --yes-i-really-really-mean-it$/) { exit 1 unless $2 eq $p && $3 eq $p && $del < 0; $del = $i }
  else { exit 1 }
  $i++ }
exit !($allow >= 0 && $del > $allow && ($back < 0 || $back > $del))' '''

b.nt('빈 시험 풀 하나만 지우는 명령 쓰기',
     f'요청은 `{D}/ticket.txt`, 풀 목록은 `ceph df` 출력 `{D}/ceph-df.txt`, 지금 설정은 `{D}/config.txt` 에 있습니다. '
     '풀 삭제는 실수를 막으려고 두 겹으로 잠겨 있습니다: 모니터 설정 `mon_allow_pool_delete` 가 `true` 여야 하고, 삭제 명령에는 **풀 이름을 두 번** 적고 `--yes-i-really-really-mean-it` 를 붙여야 합니다.\n\n'
     f'요청한 풀 하나만 지우는 명령을 실행할 순서대로 `{D}/delete.sh` 에 한 줄에 하나씩 적으세요(실행하지 않습니다).\n'
     '1. 삭제를 허용하는 `ceph config set mon mon_allow_pool_delete true`\n'
     '2. 그 풀을 지우는 `ceph osd pool delete ...`\n'
     '3. (권장) 다시 `false` 로 되돌리기',
     '`ceph df` 의 POOLS 표에서 이름이 `test-` 로 시작하고 OBJECTS 가 0 인 줄을 찾습니다. 삭제 명령의 모양은 `ceph osd pool delete 이름 이름 --yes-i-really-really-mean-it` 입니다.',
     f"cd {D}; cat ticket.txt ceph-df.txt config.txt\n"
     "p=$(awk '/^--- POOLS/ {f = 1; next} f && $1 ~ /^test-/ && $6 == \"0\" {print $1}' ceph-df.txt)\n"
     "echo \"지울 풀: $p\"\n"
     "cat > delete.sh <<EOF\n"
     "ceph config set mon mon_allow_pool_delete true\n"
     "ceph osd pool delete $p $p --yes-i-really-really-mean-it\n"
     "ceph config set mon mon_allow_pool_delete false\n"
     "EOF\n"
     "cat delete.sh\n\n"
     "# 풀을 지우면 그 안의 데이터는 되돌릴 수 없다. 지우기 직전에 rados -p 이름 ls | head 나 ceph df 로 정말 비었는지 한 번 더 본다\n"
     "# 허용 설정을 켜 둔 채 두면 다음 실수를 막지 못하니 끝나면 바로 false 로 돌린다",
     S3,
     joined(f'{D}/delete.sh', [
         chk('허용 → 그 풀 하나만 삭제 순서로 적었다', f'[ -f {D}/delete.sh ] && ' + DEL_OK + f'{D}/delete.sh')]))

# 4 OSD 하나를 더 멈추면 멈출 PG
S4 = setup(r'''perl -e '
srand();
my $n = 15; my $down = int(rand($n)); my $x; do { $x = int(rand($n)) } while ($x == $down);
my %pool = (2 => ["rbd", 3, 2], 3 => ["cephfs.data", 3, 2], 5 => ["vm-fast", 2, 2], 6 => ["logs", 2, 1]);
open F, ">pool-ls-detail.txt";
for my $id (sort keys %pool) { my ($nm, $s, $m) = @{$pool{$id}};
  printf F "pool %d %s replicated size %d min_size %d crush_rule 0 object_hash rjenkins pg_num 16 pgp_num 16 autoscale_mode on last_change %d flags hashpspool stripe_width 0 application %s\n",
    $id, "\x27$nm\x27", $s, $m, 100 + int(rand(900)), $nm =~ /rbd|vm/ ? "rbd" : $nm =~ /cephfs/ ? "cephfs" : "rgw" }
close F;
my (@rows, @ans, $naive);
for my $id (sort keys %pool) { my ($nm, $s, $m) = @{$pool{$id}};
  for my $k (0..15) { my %u; my @set; while (@set < $s) { my $o = int(rand($n)); next if $u{$o}++; push @set, $o }
    if ($k < 3 && !grep { $_ == $x } @set) { $set[int(rand(@set))] = $x unless grep { $_ == $x } @set }
    if ($k >= 3 && $k < 6 && !grep { $_ == $down } @set) { my $r = int(rand(@set)); $set[$r] = $down unless $set[$r] == $x || grep { $_ == $down } @set }
    my %seen; @set = grep { !$seen{$_}++ } @set;
    my @acting = grep { $_ != $down } @set; my $state = @acting < $s ? (@acting >= $m ? "active+undersized+degraded" : "undersized+degraded+peered") : "active+clean";
    my $pg = sprintf("%d.%x", $id, $k);
    push @rows, sprintf("%-7s %-28s %-12s %10d %-12s %14d\n", $pg, $state, "[" . join(",", @acting) . "]", $acting[0], "[" . join(",", @acting) . "]", $acting[0]);
    my @left = grep { $_ != $x } @acting;
    if (@acting >= $m && grep { $_ == $x } @acting) { $naive++; push @ans, "$pg\n" if @left < $m } } }
exit 3 unless @ans >= 2 && $naive > @ans;
open F, ">pgs-brief.txt"; printf F "%-7s %-28s %-12s %10s %-12s %14s\n", "PG_STAT", "STATE", "UP", "UP_PRIMARY", "ACTING", "ACTING_PRIMARY"; print F @rows; close F;
open F, ">plan.txt"; print F "[정비 계획] osd.$down 은 디스크 고장으로 이미 down 입니다(교체 대기). 오늘 osd.$x 의 펌웨어도 올리려고 osd.$x 를 잠시 멈추려 합니다.\n"; close F;
open F, ">/var/tmp/.lab_q4"; print F sort @ans; close F;
' || exit 3
''', retry=True)

b.nt('OSD 하나를 더 멈추면 I/O 가 멈출 PG 찾기',
     f'정비 계획이 `{D}/plan.txt` 에 있습니다. 이미 OSD 하나가 down 인 상태에서 OSD 하나를 더 멈추려 합니다. '
     f'`ceph pg dump pgs_brief` 출력이 `{D}/pgs-brief.txt`, 풀마다 size·min_size 가 `ceph osd pool ls detail` 출력 `{D}/pool-ls-detail.txt` 에 있습니다.\n\n'
     'PG 는 ACTING(지금 그 PG 를 맡은 OSD 목록)에 살아 있는 OSD 가 그 풀의 **min_size 보다 적으면 I/O 를 받지 않습니다**. PG 이름의 점 앞 숫자가 풀 번호입니다.\n\n'
     f'계획한 OSD 를 멈추면 **지금은 I/O 를 받지만 그때 I/O 가 멈추는** PG 를 `{D}/would-block.txt` 에 한 줄에 하나씩 적으세요(예: `2.1f`). '
     '그 OSD 가 ACTING 에 있어도 남는 OSD 가 min_size 이상이면 괜찮고, 이미 I/O 를 못 받는 PG 는 적지 않습니다.',
     '먼저 풀 번호마다 min_size 를 뽑아 두고, pgs-brief 의 ACTING 칸(`[3,7,11]`)에서 괄호를 떼고 쉼표로 나눠 셉니다. 지금 개수 ≥ min_size 이고, 멈출 OSD 를 뺀 개수 < min_size 인 PG 만 고릅니다.',
     f"cd {D}; cat plan.txt pool-ls-detail.txt; head -5 pgs-brief.txt\n"
     "x=$(grep -o 'osd\\.[0-9]* 를 잠시' plan.txt | cut -d. -f2 | cut -d' ' -f1)\n"
     "echo \"멈출 OSD: $x\"\n"
     "awk '{for (i = 1; i <= NF; i++) if ($i == \"min_size\") print $2, $(i + 1)}' pool-ls-detail.txt > /tmp/minsize\n"
     "awk -v x=$x 'NR == FNR {m[$1] = $2; next}\n"
     "  $1 ~ /^[0-9]+\\./ { split($1, p, \".\"); a = $5; gsub(/[][]/, \"\", a); n = split(a, o, \",\"); has = 0\n"
     "    for (i = 1; i <= n; i++) if (o[i] == x) has = 1\n"
     "    if (n >= m[p[1]] && has && n - 1 < m[p[1]]) print $1 }' /tmp/minsize pgs-brief.txt > would-block.txt\n"
     "cat would-block.txt\n\n"
     "# 실제 클러스터에서는 ceph osd ok-to-stop osd.N 이 같은 계산을 해서 멈춰도 되는지 알려 준다. 안 된다고 하면 고장 난 OSD 의 복구가 끝난 뒤 멈춘다\n"
     "# size 2·min_size 2 풀은 OSD 하나만 잃어도 그 PG 가 멈춘다. 그래서 복제 풀은 보통 size 3·min_size 2 를 쓴다",
     S4,
     [chk('I/O 가 멈출 PG 목록이 맞다', lines_eq(f'{D}/would-block.txt', '.lab_q4'))])

# 5 호스트 하나에만 noout
S5 = setup(r'''perl -e '
''' + TREE + r'''
srand();
my @hosts; my $o = 0; for my $h (1..5) { push @hosts, [sprintf("stor%02d", $h), map { $o++ } 1 .. (3 + int(rand(2)))] }
my $t = $hosts[int(rand(@hosts))];
open F, ">osd-tree.txt"; print F tree(\@hosts, {}); close F;
open F, ">plan.txt"; printf F "[정비 계획] %s 의 메모리를 늘리려고 서버를 30분 끕니다. 그동안 그 서버의 OSD 가 out 되어 재복제가 일어나지 않게 해 주세요.\n다른 서버에서 그사이 OSD 가 정말 고장 나면 평소대로 out 되어 복구가 시작돼야 합니다.\n", $t->[0]; close F;
open F, ">/var/tmp/.lab_q5"; print F "$t->[0] ", join(",", sort { $a <=> $b } @$t[1..$#$t]), "\n"; close F;
'
''')

NOOUT_OK = r'''perl -e '
open A, "/var/tmp/.lab_q5"; my ($h, $ids) = split " ", <A>; my $want = join(",", sort { $a <=> $b } split /,/, $ids);
open F, shift; my @l = grep { /\S/ } map { s/#.*//r } <F>; exit 1 unless @l == 1;
my @t = split " ", $l[0]; shift @t if $t[0] eq "sudo"; exit 1 unless $t[0] eq "ceph" && $t[1] eq "osd"; my $sub = $t[2]; my @a = @t[3..$#t];
sub ids { my %s; for (@_) { my $x = $_; $x =~ s/^osd\.//; return "" unless $x =~ /^\d+$/; $s{$x} = 1 } join(",", sort { $a <=> $b } keys %s) }
if ($sub eq "add-noout") { exit !(ids(@a) eq $want) }
if ($sub eq "set-group") { my $fl = shift @a; exit 1 unless defined $fl && grep { $_ eq "noout" } split /,/, $fl; exit 1 if grep { !/^(noout|noin)$/ } split /,/, $fl;
  exit 0 if "@a" eq $h; exit !(ids(@a) eq $want) }
exit 1' '''

b.nt('정비할 호스트 하나에만 noout 걸기',
     f'정비 계획이 `{D}/plan.txt`, `ceph osd tree` 가 `{D}/osd-tree.txt` 에 있습니다. `ceph osd set noout` 은 클러스터 **전체**에 걸려서, 정비하는 동안 다른 서버의 OSD 가 정말 고장 나도 out 되지 않습니다.\n\n'
     'Ceph 에는 일부에만 noout 을 거는 명령이 둘 있습니다.\n'
     '- `ceph osd add-noout osd.N ...`: 적은 OSD 들에만\n'
     '- `ceph osd set-group noout 대상...`: 대상에 OSD 들이나 CRUSH 의 호스트 이름을 적는다\n\n'
     f'계획한 서버의 OSD 에만 noout 을 거는 명령 **한 줄**을 `{D}/noout.sh` 에 적으세요(실행하지 않습니다). 둘 중 어느 명령을 써도 됩니다.',
     'tree 에서 `host 이름` 줄 아래에 이어지는 osd 줄이 그 호스트의 OSD 입니다. 다음 host 줄이 나오면 끝납니다.',
     f"cd {D}; cat plan.txt osd-tree.txt\n"
     "h=$(grep -o 'stor[0-9]*' plan.txt | head -1)\n"
     "awk -v h=$h '$(NF-1) == \"host\" || $(NF-2) == \"host\" {cur = ($NF == h)} cur && $4 ~ /^osd\\./ {print $4}' osd-tree.txt | tr '\\n' ' ' > /tmp/osds\n"
     "echo \"$h: $(cat /tmp/osds)\"\n"
     "echo \"ceph osd add-noout $(cat /tmp/osds)\" > noout.sh\n"
     "cat noout.sh\n\n"
     "# 같은 일을 ceph osd set-group noout stor03 처럼 호스트 이름으로도 할 수 있다. 정비가 끝나면 ceph osd rm-noout … 또는 ceph osd unset-group noout … 로 푼다\n"
     "# ceph health detail 에는 OSD_FLAGS 경고로 어느 OSD 에 noout 이 걸렸는지 나온다",
     S5,
     joined(f'{D}/noout.sh', [
         chk('주석이 아닌 명령이 한 줄이다', f'[ -f {D}/noout.sh ] && [ "$(grep -cvE "^[[:space:]]*(#|$)" {D}/noout.sh)" = 1 ]'),
         chk('그 서버의 OSD 에만 noout 을 건다', NOOUT_OK + f'{D}/noout.sh')]))

b.choice('noout 을 세운 채 잊었을 때',
         '지난주 정비 때 세운 `noout` 을 아무도 풀지 않았습니다. 오늘 새벽 다른 서버의 디스크 하나가 정말 고장 나 그 OSD 가 down 이 되었습니다. 어떤 일이 벌어질까요?',
         'noout 이 막는 것은 상태 변화 하나입니다.',
         ['그 OSD 가 out 되지 않아 다른 OSD 로 데이터를 다시 만들지 않는다',
          '그 OSD 가 바로 out 되지만 재복제는 noout 을 풀 때까지 미뤄진다',
          'noout 때문에 그 OSD 가 down 으로도 표시되지 않고 up 으로 남는다',
          '그 OSD 를 쓰던 PG 가 모두 I/O 를 멈추고 noout 을 풀 때까지 기다린다'], 0,
         'noout 은 down 인 OSD 가 시간이 지나도 out 으로 바뀌지 않게 막습니다. 그래서 고장 난 디스크의 데이터가 다른 OSD 에 다시 만들어지지 않고, 복제가 모자란(degraded) 상태가 계속됩니다. '
         'down 표시 자체를 막는 것은 nodown 이고, PG 는 min_size 이상 남아 있으면 degraded 인 채로 I/O 를 계속 받습니다.')

b.fill('세운 플래그 풀기',
       '정비가 끝나 클러스터 전체에 세웠던 noout 을 풀려고 합니다. 빈칸을 고르세요.',
       '세울 때 쓴 하위 명령의 반대입니다.',
       'ceph osd {0} noout',
       ['unset', 'rm-noout', 'out', 'reset'], [0],
       '`ceph osd set 플래그` 로 세운 클러스터 플래그는 `ceph osd unset 플래그` 로 풉니다. `rm-noout` 은 `add-noout` 으로 OSD 마다 건 noout 을 푸는 명령이고, '
       '`ceph osd out` 은 OSD 를 out 으로 표시하는 명령이며 `reset` 이라는 하위 명령은 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''cd /srv/ceph

# down 이면서 REWEIGHT 가 0 이 아닌 OSD 를 찾는다
grep down osd-tree.txt
cat config.txt now.txt

# 그 OSD 들이 마지막으로 down 된 시각을 본다. boot 줄은 지금 up 인 다른 OSD 의 기록이니 보지 않는다
cat events.txt

# 03:34:30 에 1800초(30분)를 더하면 04:04:30 이다
cat > out-at.txt <<'EOF'
osd.12 04:04:30
osd.11 04:15:09
EOF

# 금방 돌아올 정비라면 그 시각 전에 noout 을 세워 두어야 쓸데없는 재복제가 일어나지 않는다
# 반대로 디스크가 정말 죽었으면 기다리지 않고 ceph osd out osd.N 으로 바로 out 해서 복구를 앞당길 수 있다''',
    3: EX + '''cd /srv/ceph

# POOLS 표에서 이름이 test- 로 시작하고 OBJECTS 가 0 인 풀을 찾는다
cat ticket.txt ceph-df.txt config.txt

cat > delete.sh <<'EOF'
ceph config set mon mon_allow_pool_delete true
ceph osd pool delete test-bench test-bench --yes-i-really-really-mean-it
ceph config set mon mon_allow_pool_delete false
EOF

# 풀을 지우면 그 안의 데이터는 되돌릴 수 없다. 지우기 직전에 rados -p 이름 ls | head 나 ceph df 로 정말 비었는지 한 번 더 본다
# 허용 설정을 켜 둔 채 두면 다음 실수를 막지 못하니 끝나면 바로 false 로 돌린다''',
    4: EX + '''cd /srv/ceph
cat plan.txt

# 풀 번호마다 min_size 를 본다
grep -o "pool [0-9]* .*min_size [0-9]" pool-ls-detail.txt

# 멈출 OSD 가 12 라면, ACTING 에 12 가 든 PG 만 본다
grep -w 12 pgs-brief.txt

# ACTING 에서 12 를 뺀 개수가 그 풀의 min_size 보다 작아지는 PG 를 적는다. 지금도 이미 모자란 PG 는 뺀다
printf '%s\\n' 2.0 5.0 5.1 5.2 5.8 6.4 > would-block.txt

# 실제 클러스터에서는 ceph osd ok-to-stop osd.N 이 같은 계산을 해서 멈춰도 되는지 알려 준다. 안 된다고 하면 고장 난 OSD 의 복구가 끝난 뒤 멈춘다
# size 2·min_size 2 풀은 OSD 하나만 잃어도 그 PG 가 멈춘다. 그래서 복제 풀은 보통 size 3·min_size 2 를 쓴다''',
    5: EX + '''cd /srv/ceph

# 정비할 서버의 host 줄 아래에 이어지는 osd 를 본다
cat plan.txt osd-tree.txt

cat > noout.sh <<'EOF'
ceph osd add-noout osd.7 osd.8 osd.9 osd.10
EOF

# 같은 일을 ceph osd set-group noout stor03 처럼 호스트 이름으로도 할 수 있다. 정비가 끝나면 ceph osd rm-noout … 또는 ceph osd unset-group noout … 로 푼다
# ceph health detail 에는 OSD_FLAGS 경고로 어느 OSD 에 noout 이 걸렸는지 나온다''',
})

if __name__ == '__main__':
    preview(b)
