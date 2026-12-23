import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1372: 스토리지 단원 21(스토리지 기초) 쉬운 실습 — 퀴즈 593(매체와 성능 용어: IOPS·처리량·지연, RAID 쓰기 비용) 바로 뒤, 582 앞에 둔다.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 스토리지 실습 비율(35.6%)이 다른 비공개 분야보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조": 593 에서 배운 IOPS 와 처리량의 관계, 평균 지연과 꼬리 지연, RAID5·6·10 의 쓰기 비용,
#   큐 깊이, SSD 마모를 숫자로 직접 계산해 본다. 단원 21 의 실습 582(iostat·fio 값 읽기)·1029(/proc/diskstats 로 iostat 계산)는 값을 읽거나 공식대로 구할 뿐,
#   "어느 한도에 먼저 걸리나", "p99 로 판정", "쓰기 비용으로 디스크 수", "큐 깊이를 어디까지 늘리나", "보증 쓰기량 대비 사용률" 은 없다.
# 겹침 점검(분야 전체 실습 제목 + new_sets·migrations 를 IOPS, 처리량, p99, 꼬리 지연, 쓰기 패널티, write penalty, iodepth, 큐 깊이, TBW, DWPD, Data Units Written 으로 grep):
#   582:5(fio 결과에서 IOPS 한 값 읽기)·582:6(순차·무작위 처리량 비교), 1029(diskstats 로 r/s·await·%util), 597:5·1035:5(NVMe Percentage Used 로 남은 수명),
#   1030:3(Ceph 사용량 증가로 nearfull 까지 남은 날 — 선형 예측이라 여기서는 예측 대신 보증 쓰기량 대비 비율만 본다),
#   593(퀴즈: RAID5 쓰기 패널티 빈칸 — RAID 쓰기 비용은 3번에서 쓰고, 여기 빈칸은 큐 깊이·IOPS·지연 관계). p99 는 다른 분야(시스템 설계·모니터링)에 많지만 디스크 지연 SLO 판정은 스토리지에 없다.
# 샌드박스 linux(etude-linux: perl, mawk, coreutils). fio·smartctl 은 없어서 현장에서 모은 출력 사본을 읽고 계산한다. 값은 매번 바뀌고 기대값은 /var/tmp/.lab_*
#   (학습자가 root 라 읽을 수 있지만 위협 모델 안이다). setup 은 python3 없이 perl 로 만든다.

D = '/srv/perf'
PREP = 'set -e\numask 022\nrm -rf /srv/perf /var/tmp/.lab_*; mkdir -p /srv/perf\ncd /srv/perf\n'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def setup(body):
    return put('/var/tmp/.s.sh', PREP + body) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def lines_eq(f, ans):
    """빈 줄을 빼고, 줄마다 공백을 하나로 줄인 목록이 기대값과 같다(순서 무관)"""
    return (f'[ -s /var/tmp/{ans} ] && [ -f {f} ] && [ "$(grep -v "^[[:space:]]*$" {f} | tr -s " \\t" "  " | sed "s/^ //; s/ $//" | sort -u)" = "$(sort -u /var/tmp/{ans})" ] '
            f'&& [ "$(grep -cv "^[[:space:]]*$" {f})" = "$(sort -u /var/tmp/{ans} | wc -l)" ]')


b = SetBuilder(1372, '스토리지 성능 숫자 손으로 다루기: IOPS 와 처리량 중 먼저 닿는 한도, 평균과 p99 지연, RAID 쓰기 비용으로 디스크 수, 큐 깊이, SSD 보증 쓰기량',
               '앞 퀴즈에서 배운 IOPS·처리량·지연, RAID 쓰기 비용, 큐 깊이, SSD 마모를 실제 숫자로 계산해 봅니다. '
               '이 실습 환경에는 fio·smartctl 이 없어서, 현장에서 모은 디스크 사양·지연 기록·fio 결과·smartctl 출력을 읽고 awk 로 계산해 파일에 적습니다.',
               'linux', '스토리지', 21, 621, '📈',
               [{"title": "fio 문서: 출력 읽기(IOPS, BW, lat)", "url": "https://fio.readthedocs.io/en/latest/fio_doc.html#interpreting-the-output"},
                {"title": "smartctl(8)", "url": "https://man7.org/linux/man-pages/man8/smartctl.8.html"},
                {"title": "NVM Express Base Specification: SMART / Health Information (Data Units Written)", "url": "https://nvmexpress.org/specifications/"}], 1372)
b.use_case = '디스크 사양과 측정값으로 어느 한도에 걸렸는지 가리고, p99 로 지연을 판정하고, RAID 쓰기 비용으로 디스크 수를 잡고, SSD 가 보증 쓰기량을 얼마나 썼는지 셀 수 있어요.'

# 1 IOPS 한도 대 처리량 한도
S1 = setup(r'''perl -e '
srand();
my $iops = (20 + int(rand(70))) * 1000; my @m = (500, 700, 1000, 1600, 2000, 3000); my $mb = $m[int(rand(@m))];
my @bs = (4, 8, 16, 32, 64, 128, 256, 512, 1024);
my @names = ("db-log", "db-data", "backup", "vm-boot", "search-index", "video-ingest", "mail-queue", "metrics");
my %seen; my @pick; while (@pick < 6) { my $n = $names[int(rand(@names))]; next if $seen{$n}++; push @pick, $n }
my ($ni, $nm, @out, @ans);
for my $n (@pick) {
  my $b; do { $b = $bs[int(rand(@bs))] } while ($iops * $b == $mb * 1024);
  my $lim = ($iops * $b > $mb * 1024) ? "mbps" : "iops";
  my $v = $lim eq "iops" ? $iops : int($mb * 1024 / $b);
  $lim eq "iops" ? $ni++ : $nm++;
  push @out, sprintf("%-14s %5d\n", $n, $b); push @ans, "$n $lim $v\n";
}
exit 3 unless $ni >= 2 && $nm >= 2;
open F, ">spec.txt"; printf F "# 새 NVMe 디스크 사양 (제조사 자료)\nmax_iops      %d       # 블록 크기와 상관없이 초당 이 횟수를 넘지 못한다\nmax_mibps     %d       # MiB/s\n", $iops, $mb; close F;
open F, ">jobs.txt"; print F "# 작업이름     블록크기(KiB)\n", @out; close F;
open F, ">/var/tmp/.lab_q1"; print F @ans; close F;
' || exit 3
''').replace('bash /var/tmp/.s.sh;', 'for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do bash /var/tmp/.s.sh && break; done;', 1)

b.nt('IOPS 와 처리량 중 어느 한도에 먼저 닿나',
     f'새 디스크의 사양 `{D}/spec.txt` 에는 한도가 둘 있습니다. 초당 요청 수 한도 `max_iops` 와 초당 전송량 한도 `max_mibps`(MiB/s) 입니다. '
     f'`{D}/jobs.txt` 에는 이 디스크에 올릴 작업과 각 작업의 블록 크기(KiB)가 있습니다.\n\n'
     '처리량은 **IOPS × 블록 크기** 이므로, 블록이 작으면 IOPS 한도에 먼저 닿고 블록이 크면 처리량 한도에 먼저 닿습니다. 작업마다\n'
     '- 먼저 닿는 한도: `iops` 또는 `mbps`\n'
     '- 그때 낼 수 있는 IOPS(정수, 소수점 아래 버림)\n\n'
     f'를 계산해 `{D}/limits.txt` 에 한 줄에 하나씩 `작업이름 한도 IOPS` 로 적으세요(예: `backup mbps 1600`). 1MiB = 1024KiB 로 계산합니다.',
     '처리량 한도를 IOPS 로 바꾸면 `max_mibps × 1024 ÷ 블록크기` 입니다. 이 값과 `max_iops` 중 **작은 쪽**이 실제로 낼 수 있는 IOPS 이고, 그 작은 쪽이 먼저 닿는 한도입니다. '
     'awk 에서 버림은 `int()` 입니다.',
     f"cd {D}; cat spec.txt jobs.txt\n"
     "I=$(awk '$1==\"max_iops\" {print $2}' spec.txt); M=$(awk '$1==\"max_mibps\" {print $2}' spec.txt)\n"
     "awk -v I=$I -v M=$M '!/^#/ && NF >= 2 { t = int(M * 1024 / $2); if (t < I) print $1, \"mbps\", t; else print $1, \"iops\", I }' jobs.txt > limits.txt\n"
     "cat limits.txt\n\n"
     "# 4KiB 무작위 I/O 에서 MiB/s 가 사양보다 한참 낮은 것은 고장이 아니라 IOPS 한도에 닿았기 때문이다. 반대로 1MiB 순차 I/O 에서 IOPS 가 낮은 것도 정상이다\n"
     "# 성능 문제를 볼 때는 측정한 IOPS·처리량을 각각의 한도와 나눠 보고, 어느 쪽이 100% 에 가까운지부터 확인한다",
     S1,
     [chk('작업마다 한도와 IOPS 가 맞다', lines_eq(f'{D}/limits.txt', '.lab_q1'))])

# 2 평균 대 p99
S2 = setup(r'''perl -e '
srand();
my $slo = (8 + int(rand(8)));             # ms
my @vols = ("vol-a", "vol-b", "vol-c", "vol-d");
my @kind = ("spiky", "good", "slow", (rand() < 0.5 ? "good" : "spiky"));
for my $i (reverse 1..$#kind) { my $j = int(rand($i + 1)); @kind[$i, $j] = @kind[$j, $i] }
my (%avg, @ok);
mkdir "lat";
for my $i (0..3) {
  my $v = $vols[$i]; my $k = $kind[$i]; my @x;
  if ($k eq "spiky") {        # 평균은 가장 낮지만 2~4% 가 크게 튄다
    my $sp = 20 + int(rand(21));
    push @x, 0.3 + rand(0.9) for 1 .. (1000 - $sp);
    push @x, $slo * (2 + rand(6)) for 1 .. $sp;
  } elsif ($k eq "good") {    # 평균은 중간, 꼬리가 짧다. 튀는 값은 0.8% 이하
    my $sp = int(rand(9));
    push @x, 2.0 + rand($slo - 4.5) for 1 .. (1000 - $sp);
    push @x, $slo * (1.5 + rand(3)) for 1 .. $sp;
  } else {                    # 늘 느리다
    push @x, $slo + 1 + rand(4) for 1 .. 1000;
  }
  for my $j (reverse 1..$#x) { my $r = int(rand($j + 1)); @x[$j, $r] = @x[$r, $j] }
  open F, ">lat/$v.log"; printf F "%.1f\n", $_ for @x; close F;
  my @s = sort { $a <=> $b } map { sprintf("%.1f", $_) + 0 } @x;
  my $t = 0; $t += $_ for @s; $avg{$v} = $t / 1000;
  die "edge" if ($s[988] <= $slo) != ($s[991] <= $slo);
  push @ok, "$v\n" if $s[989] <= $slo;
}
my @byavg = sort { $avg{$a} <=> $avg{$b} } keys %avg;
my %okh = map { chomp(my $c = $_); $c => 1 } @ok;
exit 3 if $okh{$byavg[0]} || !@ok || @ok == 4;
open F, ">slo.txt"; print F "# 지연 목표: 요청의 99% 가 이 시간 안에 끝나야 한다 (ms)\np99_ms $slo\n"; close F;
open F, ">/var/tmp/.lab_q2"; print F @ok; close F;
' || exit 3
''').replace('bash /var/tmp/.s.sh;', 'for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do bash /var/tmp/.s.sh && break; done;', 1)

b.nt('평균은 좋은데 p99 가 나쁜 볼륨 가려내기',
     f'DB 를 옮길 후보 볼륨 넷(`vol-a`~`vol-d`)에서 요청 1000개의 지연(ms)을 한 줄에 하나씩 `{D}/lat/볼륨.log` 에 모았습니다. '
     f'지연 목표는 `{D}/slo.txt` 의 `p99_ms` 입니다: 요청의 99% 가 이 시간 안에 끝나야 합니다.\n\n'
     '**p99** 는 값을 작은 것부터 늘어놓았을 때 99% 지점의 값입니다. 여기서는 1000개 중 **990번째로 작은 값**으로 계산합니다.\n\n'
     f'p99 가 목표 **이하**인 볼륨 이름을 `{D}/slo-ok.txt` 에 한 줄에 하나씩 적으세요. 평균이 가장 낮은 볼륨이 목표를 지킨다는 보장은 없습니다.',
     '`sort -n 파일 | sed -n 990p` 로 990번째 값을 꺼낼 수 있습니다. 비교 기준을 눈으로 확인하려면 평균(`awk \'{s+=$1} END {print s/NR}\'`)도 같이 찍어 보세요.',
     f"cd {D}; cat slo.txt\n"
     "S=$(awk '$1==\"p99_ms\" {print $2}' slo.txt)\n"
     "for f in lat/*.log; do\n"
     "  v=$(basename $f .log)\n"
     "  avg=$(awk '{s+=$1} END {printf \"%.2f\", s/NR}' $f)\n"
     "  p99=$(sort -n $f | sed -n 990p)\n"
     "  echo \"$v avg=$avg p99=$p99\"\n"
     "  awk -v p=$p99 -v s=$S 'BEGIN {exit !(p <= s)}' && echo $v >> slo-ok.txt\n"
     "done\n"
     "cat slo-ok.txt\n\n"
     "# 평균은 드물게 크게 튀는 요청을 묻어 버린다. 사용자는 느린 요청 하나로 화면 전체가 늦어지므로 지연 목표는 p99 같은 꼬리 값으로 잡는다\n"
     "# 다시 풀 때는 slo-ok.txt 를 먼저 지운다(>> 로 덧붙이므로)",
     S2,
     [chk('목표를 지키는 볼륨 목록이 맞다', lines_eq(f'{D}/slo-ok.txt', '.lab_q2'))])

# 3 RAID 쓰기 비용으로 디스크 수
S3 = setup(r'''F=$(( (5 + RANDOM % 21) * 100 )); R=$(shuf -n1 -e 50 60 70 80 90); DI=$(shuf -n1 -e 150 180 200 250)
cat > need.txt <<EOF
# 새 DB 볼륨 요구 사항 (서버가 보내는 I/O 기준)
front_iops   $F
read_pct     $R      # 읽기 비율(%), 나머지는 작은 무작위 쓰기
disk_iops    $DI     # 디스크(HDD) 한 장이 내는 무작위 IOPS
EOF
awk -v F=$F -v R=$R -v D=$DI 'BEGIN {
  split("raid10 2 4 raid5 4 3 raid6 6 4", a, " ")
  for (i = 1; i <= 9; i += 3) {
    back = F * R / 100 + F * (100 - R) / 100 * a[i+1]
    n = int(back / D); if (n * D < back) n++
    if (n < a[i+2]) n = a[i+2]
    if (a[i] == "raid10" && n % 2) n++
    print a[i], n
  } }' > /var/tmp/.lab_q3
''')

b.nt('RAID 쓰기 비용으로 필요한 디스크 수 구하기',
     f'`{D}/need.txt` 는 새 DB 볼륨의 요구 사항입니다. 서버가 초당 `front_iops` 번 요청하고 그중 `read_pct`% 가 읽기, 나머지는 작은 무작위 쓰기입니다. '
     'HDD 한 장은 무작위 I/O 를 `disk_iops` 번 냅니다.\n\n'
     '작은 쓰기 한 번이 디스크에서 몇 번의 I/O 가 되는지(쓰기 비용)는 RAID 수준마다 다릅니다: **RAID10 은 2, RAID5 는 4, RAID6 은 6**(앞 퀴즈에서 배운 값). 읽기는 1 입니다.\n\n'
     f'세 수준마다 요구를 채우는 **가장 적은 디스크 수**를 구해 `{D}/disks.txt` 에 `raid10 N`, `raid5 N`, `raid6 N` 세 줄로 적으세요.\n'
     '- 디스크가 받아야 할 IOPS = 읽기 IOPS + 쓰기 IOPS × 쓰기 비용, 이것을 `disk_iops` 로 나눠 **올림**합니다.\n'
     '- 최소 장수도 지킵니다: RAID10 은 4장 이상이고 짝수, RAID5 는 3장 이상, RAID6 은 4장 이상.\n'
     '- 패리티 디스크도 I/O 를 나눠 받는다고 보고, 디스크를 더 얹지 않습니다.',
     'awk 에서 올림은 `n = int(x); if (n < x) n++` 처럼 씁니다. 세 수준을 한 번에 돌리려면 `split("raid10 2 raid5 4 raid6 6", a)` 처럼 표를 만들어도 됩니다.',
     f"cd {D}; cat need.txt\n"
     "F=$(awk '$1==\"front_iops\" {print $2}' need.txt); R=$(awk '$1==\"read_pct\" {print $2}' need.txt); D=$(awk '$1==\"disk_iops\" {print $2}' need.txt)\n"
     "awk -v F=$F -v R=$R -v D=$D 'BEGIN {\n"
     "  split(\"raid10 2 4 raid5 4 3 raid6 6 4\", a, \" \")\n"
     "  for (i = 1; i <= 9; i += 3) {\n"
     "    back = F * R / 100 + F * (100 - R) / 100 * a[i+1]\n"
     "    n = int(back / D); if (n * D < back) n++\n"
     "    if (n < a[i+2]) n = a[i+2]\n"
     "    if (a[i] == \"raid10\" && n % 2) n++\n"
     "    print a[i], n, \"(디스크가 받는 IOPS \" back \")\"\n"
     "  } }' | cut -d' ' -f1,2 > disks.txt\n"
     "cat disks.txt\n\n"
     "# 같은 요구라도 쓰기가 많을수록 RAID5·6 은 디스크가 훨씬 많이 든다. 용량만 보고 RAID6 을 고르면 IOPS 가 모자라기 쉽다\n"
     "# 실제로는 컨트롤러 캐시·SSD 로 쓰기 비용이 가려지기도 하니, 계산은 캐시가 없을 때의 바닥으로 본다",
     S3,
     [chk('세 수준의 디스크 수가 맞다', lines_eq(f'{D}/disks.txt', '.lab_q3'))])

# 4 큐 깊이를 늘려도 IOPS 가 더 늘지 않는 지점
S4 = setup(r'''perl -e '
srand();
my $max = (40 + int(rand(160))) * 1000; my $lat1 = 60 + int(rand(60));   # usec, 큐 깊이 1 의 지연
my @qd = (1, 2, 4, 8, 16, 32, 64, 128);
my ($ans, $prev);
mkdir "fio";
for my $q (@qd) {
  my $ideal = $q * 1e6 / $lat1;
  my $iops = $ideal < $max ? $ideal * (0.97 + rand(0.02)) : $max * (0.985 + rand(0.015));
  my $lat = $q * 1e6 / $iops;
  my $s = $iops >= 10000 ? ($iops >= 100000 ? sprintf("%dk", $iops / 1000) : sprintf("%.1fk", $iops / 1000)) : sprintf("%d", $iops);
  my $shown = $s =~ /k$/ ? substr($s, 0, -1) * 1000 : $s;
  push @{$main::r}, [$q, $shown, $lat];
  open F, ">fio/qd$q.txt";
  printf F "randread: (groupid=0, jobs=1): err= 0: pid=%d: Mon Dec 21 02:%02d:%02d 2026\n", 2000 + int(rand(9000)), int(rand(60)), int(rand(60));
  printf F "  read: IOPS=%s, BW=%dMiB/s (%dMB/s)(%dMiB/60001msec)\n", $s, $iops * 4 / 1024, $iops * 4096 / 1e6, $iops * 4 * 60 / 1024;
  printf F "    slat (nsec): min=%d, max=%d, avg=%.2f, stdev=%.2f\n", 900 + int(rand(300)), 40000 + int(rand(9000)), 1500 + rand(500), 300 + rand(100);
  printf F "    clat (usec): min=%d, max=%d, avg=%.2f, stdev=%.2f\n", $lat * 0.3, $lat * 9, $lat - 1.5, $lat * 0.4;
  printf F "     lat (usec): min=%d, max=%d, avg=%.2f, stdev=%.2f\n", $lat * 0.3 + 1, $lat * 9 + 2, $lat, $lat * 0.4;
  printf F "  cpu          : usr=%.2f%%, sys=%.2f%%, ctx=%d, majf=0, minf=%d\n", 5 + rand(10), 20 + rand(20), int($iops * 55), 8 + $q;
  printf F "  IO depths    : 1=%s%%, 2=%s%%, 4=%s%%, 8=%s%%, 16=%s%%, 32=%s%%, >=64=%s%%\n", map { $_ == $q || ($_ == 64 && $q >= 64) ? "100.0" : "0.0" } (1, 2, 4, 8, 16, 32, 64);
  close F;
}
my @r = @{$main::r}; my $m = 0; $m < $_->[1] and $m = $_->[1] for @r;
for my $x (@r) { if (!defined $ans && $x->[1] >= 0.9 * $m) { $ans = $x->[0]; last } $prev = $x }
exit 3 if !defined $prev || $prev->[1] > 0.85 * $m;
my ($a) = grep { $_->[0] == $ans } @r; exit 3 if $a->[1] < 0.93 * $m;
open F, ">/var/tmp/.lab_q4"; print F "$ans\n"; close F;
' || exit 3
''').replace('bash /var/tmp/.s.sh;', 'for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do bash /var/tmp/.s.sh && break; done;', 1)

b.nt('큐 깊이를 어디까지 늘릴지 정하기',
     f'같은 디스크에 4KiB 무작위 읽기를 큐 깊이(iodepth)만 1, 2, 4, … 128 로 바꿔 가며 fio 로 잰 결과가 `{D}/fio/qd숫자.txt` 에 있습니다. '
     '큐 깊이를 늘리면 처음에는 IOPS 가 따라 늘지만, 디스크가 한계에 닿으면 IOPS 는 그대로이고 요청이 줄만 서서 지연(`lat` 의 avg)만 커집니다.\n\n'
     f'여덟 결과 중 가장 큰 IOPS 의 **90% 이상**을 처음으로 낸 **가장 작은 큐 깊이**를 숫자만 `{D}/qd.txt` 에 적으세요. '
     'fio 는 IOPS 가 1만을 넘으면 `45.2k` 처럼 k 를 붙여 보여 줍니다.',
     '`grep -H "IOPS=" fio/*.txt` 로 한꺼번에 볼 수 있습니다. 파일 이름의 숫자 순서로 보려면 `sort -V` 를 쓰거나(`fio/qd8.txt` 를 `d` 로 나누면 숫자는 두 번째 칸이라 `sort -t d -k2 -n` 도 됩니다), for 문을 1 2 4 … 순서로 돕니다. '
     'k 는 `sub(/k$/, "", v); v *= 1000` 처럼 바꿉니다.',
     f"cd {D}\n"
     "for q in 1 2 4 8 16 32 64 128; do\n"
     "  i=$(grep -o 'IOPS=[0-9.]*k*' fio/qd$q.txt | cut -d= -f2)\n"
     "  l=$(sed -n 's/^ *lat (usec):.*avg=\\([0-9.]*\\).*/\\1/p' fio/qd$q.txt)\n"
     "  echo \"$q $i $l\"\n"
     "done | tee /tmp/qd-table.txt\n"
     "awk '{v = $2; if (v ~ /k$/) { sub(/k$/, \"\", v); v *= 1000 } q[NR] = $1; io[NR] = v; if (v > m) m = v}\n"
     "     END {for (i = 1; i <= NR; i++) if (io[i] >= 0.9 * m) {print q[i]; exit}}' /tmp/qd-table.txt > qd.txt\n"
     "cat qd.txt\n\n"
     "# 그보다 큐를 더 깊게 하면 IOPS 는 거의 그대로인데 지연은 큐 깊이에 비례해 늘어난다(지연 ≈ 큐 깊이 ÷ IOPS)\n"
     "# 지연이 중요한 서비스는 이 지점 근처에서 멈추고, 처리량만 중요한 배치는 더 깊게 써도 된다",
     S4,
     [chk('저장한 큐 깊이가 맞다', f'[ -f {D}/qd.txt ] && [ "$(tr -d " \\t\\r" < {D}/qd.txt | grep .)" = "$(cat /var/tmp/.lab_q4)" ]')])

# 5 SSD 보증 쓰기량 대비 사용률
S5 = setup(r'''perl -e '
srand();
my %spec = ("DC-NV7 1.92TB" => [1.92, 1, 5], "DC-NV7 3.84TB" => [3.84, 1, 5], "DC-NV9 1.6TB" => [1.6, 3, 5], "DC-NV9 3.2TB" => [3.2, 3, 5], "EDGE-S1 1.92TB" => [1.92, 0.3, 3]);
my @models = sort keys %spec; my @ans; my ($hi, $lo) = (0, 0);
my $nhi = 2 + int(rand(2));       # 80% 이상은 2~3장, 어느 장치인지는 섞는다
my @kind = ((("hi") x $nhi), "near", (("lo") x (5 - $nhi)));
for my $k (reverse 1..$#kind) { my $j = int(rand($k + 1)); @kind[$k, $j] = @kind[$j, $k] }
sub fmt { my $x = shift; my @u = ("B", "KB", "MB", "GB", "TB", "PB"); my $i = 0; while ($x >= 1000 && $i < 5) { $x /= 1000; $i++ } sprintf("%.*f %s", ($x >= 100 ? 0 : $x >= 10 ? 1 : 2), $x, $u[$i]) }
open S, ">models.txt"; print S "# 구매 사양표: 모델  용량(TB)  DWPD(하루에 전체 용량을 몇 번 쓸 수 있나)  보증기간(년)\n";
printf S "%-16s %5.2f  %4s  %d\n", $_, @{$spec{$_}} for @models; close S;
mkdir "smart";
for my $i (0..5) {
  my $m = $models[int(rand(@models))]; my ($cap, $dwpd, $y) = @{$spec{$m}};
  my $tbw = $cap * $dwpd * 365 * $y;
  my ($units, $real);
  do {
    my $pct = $kind[$i] eq "hi" ? 82 + rand(35) : $kind[$i] eq "near" ? 72 + rand(5) : 20 + rand(55);
    $units = int($tbw * $pct / 100 * 1e12 / 512000);
    $real = $units * 512000 / 1e12 / $tbw * 100;
  } while (abs($real - 80) < 1.5);
  $real >= 80 ? $hi++ : $lo++;
  push @ans, "nvme$i\n" if $real >= 80;
  my $u = reverse join(",", unpack("(A3)*", reverse $units));
  my $h = int($units * 512000 / 1e12 / ($cap * $dwpd * (0.7 + rand(0.9))) * 24) + int(rand(24)); my $hs = reverse join(",", unpack("(A3)*", reverse $h));
  open F, ">smart/nvme$i.txt";
  print F "smartctl 7.2 2020-12-30 r5155 [x86_64-linux-5.15.0-91-generic] (local build)\n\n=== START OF INFORMATION SECTION ===\n";
  printf F "Model Number:                       %s\nSerial Number:                      S6%06dX\nFirmware Version:                   4.1.%d\n", $m, int(rand(999999)), int(rand(9));
  printf F "Total NVM Capacity:                 %s [%s]\n\n", scalar reverse(join(",", unpack("(A3)*", reverse sprintf("%.0f", $cap * 1e12)))), fmt($cap * 1e12);
  print F "=== START OF SMART DATA SECTION ===\nSMART overall-health self-assessment test result: PASSED\n\n";
  printf F "Critical Warning:                   0x00\nTemperature:                        %d Celsius\nAvailable Spare:                    100%%\nAvailable Spare Threshold:          10%%\n", 33 + int(rand(12));
  my $rd = int($units * (0.5 + rand(2)));
  printf F "Data Units Read:                    %s [%s]\n", scalar reverse(join(",", unpack("(A3)*", reverse $rd))), fmt($rd * 512000);
  printf F "Data Units Written:                 %s [%s]\n", $u, fmt($units * 512000);
  printf F "Power On Hours:                     %s\nUnsafe Shutdowns:                   %d\nMedia and Data Integrity Errors:    0\n", $hs, int(rand(20));
  close F;
}
exit 3 unless $hi == $nhi && $lo == 6 - $nhi;
open F, ">/var/tmp/.lab_q5"; print F sort @ans; close F;
' || exit 3
''').replace('bash /var/tmp/.s.sh;', 'for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do bash /var/tmp/.s.sh && break; done;', 1)

b.nt('보증 쓰기량의 80% 를 넘긴 SSD 고르기',
     f'서버의 NVMe SSD 여섯 장에 `smartctl -a` 를 한 결과가 `{D}/smart/nvme번호.txt` 에, 모델별 구매 사양이 `{D}/models.txt` 에 있습니다. '
     '사양은 쓰기 수명을 **DWPD**(보증기간 동안 매일 전체 용량을 몇 번 쓸 수 있나)로 적었습니다. 보증 쓰기량(TBW)은 **용량(TB) × DWPD × 365 × 보증 연수** 입니다.\n\n'
     '`Data Units Written` 은 지금까지 쓴 양인데, 단위 하나가 **512,000 바이트**(512 바이트 × 1000)입니다. 1TB = 10¹² 바이트로 계산합니다.\n\n'
     f'지금까지 쓴 양이 보증 쓰기량의 **80% 이상**인 SSD 이름(`nvme0` 꼴)을 `{D}/worn.txt` 에 한 줄에 하나씩 적으세요.',
     '`Model Number:` 줄의 모델로 사양표 줄을 찾습니다. 모델 이름에 공백이 있으니 `:` 뒤를 통째로 꺼내세요. '
     '`Data Units Written` 의 숫자에서 쉼표를 지우고(`tr -d ,`) 512000 을 곱한 뒤 10¹² 로 나누면 TB 입니다. 대괄호 안의 값은 세 자리로 반올림되고 단위(TB·PB)도 바뀌어서 경계 근처에서는 쓰지 않는 편이 안전합니다.',
     f"cd {D}; cat models.txt; rm -f worn.txt\n"
     "for f in smart/nvme*.txt; do\n"
     "  n=$(basename $f .txt)\n"
     "  m=$(sed -n 's/^Model Number: *//p' $f)\n"
     "  u=$(awk -F: '/^Data Units Written/ {print $2}' $f | awk '{print $1}' | tr -d ,)\n"
     "  grep \"^$m \" models.txt | awk -v n=$n -v u=$u '{tbw = $(NF-2) * $(NF-1) * 365 * $NF; w = u * 512000 / 1e12; printf \"%s %.1fTB / %.0fTB = %.1f%%\\n\", n, w, tbw, w / tbw * 100; if (w / tbw >= 0.8) print n >> \"worn.txt\"}'\n"
     "done\n"
     "cat worn.txt\n\n"
     "# 같은 용량이라도 DWPD 가 낮은 모델(읽기 위주용)은 보증 쓰기량이 몇 배 작아 먼저 닳는다. 로그·DB 처럼 쓰기가 많은 곳은 DWPD 로 모델을 고른다\n"
     "# Percentage Used(NVMe)·Wear Leveling Count(SATA) 같은 제조사 추정치도 함께 보고, 80% 를 넘긴 디스크는 교체 계획을 잡는다",
     S5,
     [chk('보증 쓰기량 80% 이상인 SSD 목록이 맞다', lines_eq(f'{D}/worn.txt', '.lab_q5'))])

b.choice('4KiB 무작위 읽기의 처리량이 사양보다 훨씬 낮다',
         '사양이 "최대 3,000MiB/s, 최대 500,000 IOPS" 인 NVMe 에 4KiB 무작위 읽기를 걸었더니 IOPS 는 490,000 근처인데 처리량은 약 1,900MiB/s 였습니다. 어떻게 보는 것이 맞을까요?',
         '처리량은 IOPS 와 블록 크기의 곱입니다.',
         ['IOPS 한도에 닿은 정상 결과이고 이 블록으론 처리량 한도에 못 간다',
          '처리량이 사양의 3분의 2 뿐이니 디스크나 PCIe 연결에 문제가 있다',
          '큐 깊이가 모자라서이니 큐 깊이를 올리면 3,000MiB/s 까지 오른다',
          '읽기 캐시가 꺼져 있어서이니 캐시를 켜면 두 한도에 함께 닿는다'], 0,
         '490,000 × 4KiB ≈ 1,914MiB/s 이므로, 이미 IOPS 한도(500,000)에 거의 닿았습니다. 4KiB 로는 IOPS 한도 안에서 처리량 3,000MiB/s 를 낼 수 없으므로 고장이 아닙니다. '
         '큐 깊이를 올려도 IOPS 한도를 넘지 못하고, 처리량 한도를 확인하려면 128KiB~1MiB 같은 큰 블록의 순차 I/O 로 잽니다.')

b.fill('큐 깊이·IOPS·지연의 관계',
       '어떤 디스크가 큐 깊이 8 로 4KiB 무작위 읽기를 계속 받으면서 초당 20,000 번(20,000 IOPS)을 처리하고 있습니다. 요청 하나가 들어와서 끝날 때까지의 평균 지연은 대략 얼마일까요?',
       '늘 8개가 줄에 있고 1초에 20,000개가 빠져나간다면, 한 요청이 줄에 머무는 시간을 생각해 보세요.',
       '평균 지연 = 약 {0}µs',
       ['400', '2500', '160', '50'], [0],
       '8 ÷ 20,000 = 0.0004초 = 400µs 입니다(리틀의 법칙: 줄에 있는 수 = 처리율 × 머무는 시간). '
       '디스크가 IOPS 한계에 닿은 뒤 큐 깊이를 16 으로 늘리면 IOPS 는 그대로 20,000 이고 지연만 약 800µs 로 두 배가 됩니다. 4번에서 큐 깊이를 끝까지 늘리지 않은 이유입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/perf
cat spec.txt jobs.txt

# 전송량 한도를 작업의 블록 크기로 나누면 "전송량으로 낼 수 있는 IOPS" 다. max_mibps × 1024 ÷ 블록크기
echo $((3000 * 1024 / 4)) $((3000 * 1024 / 16)) $((3000 * 1024 / 64)) $((3000 * 1024 / 256)) $((3000 * 1024 / 512))

# 이 값이 max_iops(38000)보다 작으면 mbps 와 그 값, 아니면 iops 와 38000 을 적는다
cat > limits.txt <<'EOF'
mail-queue iops 38000
db-data iops 38000
metrics iops 38000
vm-boot iops 38000
video-ingest mbps 6000
backup mbps 12000
EOF

# 4KiB 무작위 I/O 에서 MiB/s 가 사양보다 한참 낮은 것은 고장이 아니라 IOPS 한도에 닿았기 때문이다. 반대로 1MiB 순차 I/O 에서 IOPS 가 낮은 것도 정상이다
# 성능 문제를 볼 때는 측정한 IOPS·처리량을 각각의 한도와 나눠 보고, 어느 쪽이 100% 에 가까운지부터 확인한다''',
    2: EX + '''cd /srv/perf
cat slo.txt

# 볼륨마다 작은 것부터 990번째 값(p99)을 본다
for f in lat/*.log; do echo "$f $(sort -n $f | sed -n 990p)"; done

# 목표(p99_ms) 이하인 볼륨만 적는다
printf '%s\\n' vol-a > slo-ok.txt
cat slo-ok.txt

# 평균은 드물게 크게 튀는 요청을 묻어 버린다. 평균도 찍어 보면(awk '{s+=$1} END {print s/NR}' 파일) 평균이 가장 낮은 볼륨의 p99 가 더 나쁠 수 있다. 사용자는 느린 요청 하나로 화면 전체가 늦어지므로 지연 목표는 p99 같은 꼬리 값으로 잡는다''',
    3: EX + '''cd /srv/perf
cat need.txt

# 읽기 = 1100 × 70% = 770, 쓰기 = 330. 디스크가 받을 IOPS 는 읽기 + 쓰기 × 비용(2, 4, 6)이다
echo $((770 + 330 * 2)) $((770 + 330 * 4)) $((770 + 330 * 6))

# 디스크 한 장이 내는 250 으로 나눠 올린다. 1430 → 5.7 → 6장, 2090 → 8.4 → 9장, 2750 → 11장
# RAID10 은 4장 이상 짝수, RAID5 는 3장 이상, RAID6 은 4장 이상이어야 한다
cat > disks.txt <<'EOF'
raid10 6
raid5 9
raid6 11
EOF

# 같은 요구라도 쓰기가 많을수록 RAID5·6 은 디스크가 훨씬 많이 든다. 용량만 보고 RAID6 을 고르면 IOPS 가 모자라기 쉽다
# 실제로는 컨트롤러 캐시·SSD 로 쓰기 비용이 가려지기도 하니, 계산은 캐시가 없을 때의 바닥으로 본다''',
    4: EX + '''cd /srv/perf

# 큐 깊이 순서로 IOPS 를 본다. 112k 는 112000 이다
grep -o 'IOPS=[0-9.k]*' fio/qd*.txt | sort -V

# 가장 큰 IOPS 가 113k 면 90% 는 101.7k 다. 그 이상이 처음 나온 큐 깊이를 적는다
echo 16 > qd.txt

# 같은 표에 지연을 놓고 보면 그 뒤로는 IOPS 는 그대로인데 지연만 두 배씩 는다
grep ' lat (usec)' fio/qd*.txt | sort -V

# 그보다 큐를 더 깊게 하면 IOPS 는 거의 그대로인데 지연은 큐 깊이에 비례해 늘어난다(지연 ≈ 큐 깊이 ÷ IOPS)
# 지연이 중요한 서비스는 이 지점 근처에서 멈추고, 처리량만 중요한 배치는 더 깊게 써도 된다''',
    5: EX + '''cd /srv/perf
cat models.txt

# 디스크마다 모델과 지금까지 쓴 양을 본다
grep -E '^Model Number|^Data Units Written' smart/nvme*.txt

# 디스크마다 두 값을 견준다
#   쓴 양(TB)      = Data Units Written(쉼표를 뺀 수) × 512000 ÷ 10¹²
#   보증 쓰기량(TB) = 용량 × DWPD × 365 × 보증 연수
awk 'BEGIN {print 1246875000 * 512000 / 1e12, 1.92 * 0.3 * 365 * 3}'

# 638.4 ÷ 630.7 이면 101% 다. 나머지도 숫자만 바꿔 계산해 80% 이상인 것만 적는다
printf '%s\\n' nvme1 nvme2 nvme5 > worn.txt

# 같은 용량이라도 DWPD 가 낮은 모델(읽기 위주용)은 보증 쓰기량이 몇 배 작아 먼저 닳는다. 로그·DB 처럼 쓰기가 많은 곳은 DWPD 로 모델을 고른다
# Percentage Used(NVMe)·Wear Leveling Count(SATA) 같은 제조사 추정치도 함께 보고, 80% 를 넘긴 디스크는 교체 계획을 잡는다''',
})

if __name__ == '__main__':
    preview(b)
