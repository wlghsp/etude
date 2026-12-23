import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1356: OpenStack 단원 41(오브젝트와 자동화) 쉬운 실습 — Swift 깊게(391) 퀴즈 바로 뒤에 둔다. 실습 5개 + 퀴즈 2개(생성기가 형식 3종을 요구).
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니",
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 391 에서 배운 링·파티션, 무게, 대용량 객체(SLO), 만료 헤더, 이레이저 코딩을 손으로 해 본다.
# 비교한 세트(분야 OpenStack 실습 제목 전체 + new_sets·migrations·02 스냅숏을 영어 명령·한국어 표현으로 grep, 2026-12-16):
#   Swift 를 다루는 것은 363·391(퀴즈)과 619(컨테이너 ACL·공개 읽기·tempurl, 샘플 읽기) 뿐이다. swift_hash_path, ring-builder, set_replicas,
#   size_bytes(SLO), X-Delete-At 값 계산, ec_num_data_fragments, "Bytes in policy" 는 실습 어디에도 없다(multipart-manifest·X-Delete-After·
#   핸드오프·파티션 파워는 391 퀴즈 글에만). 619 와 겹치지 않게 ACL·tempurl 은 넣지 않았다(619:3 의 date -u -d @ 는 반대 방향, 여기 4번은
#   한국 시각 → 유닉스 시각과 X-Delete-After 의 기준 시각).
#   스토리지 623 은 Ceph 의 원시 용량 → 사용 가능 용량(3복제·EC 4+2)을 묻는다. 그래서 5번은 같은 나눗셈을 반복하지 않고 Swift 고유의 것,
#   swift stat 의 정책별 바이트를 정책 이름 → 번호 → 링 파일(object-N)로 이어 원시 사용량을 구하고, EC 링의 레플리카 수가 k+m 이어야 하는 점
#   (그래서 링의 replicas 를 곱하면 틀린다)과 새 EC 정책의 링 만들기 명령을 다룬다.
#   391 의 핸드오프는 손으로 재현할 수단이 없어 넣지 않았다.
# 샌드박스 linux(etude-linux: ubuntu 22.04, sh=dash). Swift 가 없어 swift.conf·링 빌더 출력·swift stat·응답 헤더는 setup 이 만든 사본이다.
#   md5sum·split·stat·date(GNU)·awk(mawk)·perl(Digest::MD5·JSON::PP) 있음, tzdata 없음(TZ=Asia/Seoul 은 조용히 UTC 로 계산되므로 +09:00 을 쓰게 한다).
#   풀이·채점은 python3 를 쓰지 않는다. 채점은 perl 로 따로 계산해 비교한다.
# Swift 소스와 대조한 것(github openstack/swift master, 2026-12-16):
#   - swift/common/utils hash_path: md5(HASH_PATH_PREFIX + b'/' + b'/'.join([account, container, object]) + HASH_PATH_SUFFIX).
#     접두어·접미어는 swift.conf [swift-hash] 의 swift_hash_path_prefix·swift_hash_path_suffix(ConfigParser 로 읽음, 앞뒤 공백 제거).
#   - swift/common/ring/ring.py get_part: struct.unpack_from('>I', digest)[0] >> _part_shift, _part_shift = 32 - part_power.
#     즉 다이제스트 앞 4바이트(16진수 앞 8자리)를 빅엔디언 정수로 읽어 위 P 비트를 쓴다. 채점은 perl Digest::MD5 로 같은 계산을 한다.
#   - builder.py weight_of_one_part = parts * replicas / 무게 합, _build_balance_per_dev = 100 * parts / (weight * weight_of_one_part) - 100,
#     add_dev 의 새 id 는 빈 자리(None) 가 없으면 len(devs). 출력 형식은 cli/ringbuilder.py default()·_make_display_device_table().
#   - slo.py: 세그먼트 항목 키는 path·etag·size_bytes·range, path 는 "컨테이너/객체" (앞 / 는 있어도 됨). python-swiftclient 의 세그먼트
#     컨테이너 기본 이름은 <컨테이너>_segments. 세그먼트 최소 크기: 지금 slo.py 는 "each segment must be at least 1 byte" 만 검사하고
#     min_segment_size 는 더 이상 설정이 아니며 swift info 에 1 로 알린다(filter_factory 주석 "this used to be configurable"). 예전 버전의
#     기본 1MiB 최소 크기(마지막이 아닌 세그먼트)는 지금 소스에 없어 3번 채점은 1바이트 이상·1MiB 이하를 받는다(리뷰 지적 1356(a) 에 대한 판단, 2026-12-16).
#   - builder.py 의 실제 배치는 무게 비율(weighted)과 존·서버 분산(wanted)을 overload 로 섞는다(get_required_overload). 2번은 무게 비율만 계산한다고 글에 밝힌다.
#   - constraints.py check_delete_headers: X-Delete-After 는 요청 시각(X-Timestamp) + 초를 normalize_delete_at_timestamp(정수로 자름) 해서
#     X-Delete-At 으로 바꾼다. 그래서 4번은 "응답의 Date 를 요청 시각으로 본다" 고 글에 정해 둔다.
#   - storage_policy.py: 정책 N 의 링은 object-N(0 은 object), EC 정책의 링 레플리카는 (k+m) × ec_duplication_factor 와 정확히 같아야
#     한다(validate_ring_data). swiftclient stat 은 'Bytes in policy "이름"' 줄을 찍는다. set_replicas·create 사용법은 ringbuilder.py 문서 문자열.
# 기대값은 /var/tmp/.lab_* (위협 모델 안). 값·이름은 setup 마다 바뀐다.


def gz64(text):
    """채점·생성 perl 을 gzip 으로 줄여 base64 로 싣는다 (체크마다 같은 읽개가 들어가 길어지므로)."""
    import gzip
    return base64.b64encode(gzip.compress(text.encode(), mtime=0)).decode()


LIB = r'''use strict; use warnings; use Digest::MD5 qw(md5_hex);
sub rnd { my $n = shift; open my $f, '<', '/dev/urandom' or die; read $f, my $b, 4; close $f; unpack('N', $b) % $n }
sub pick { $_[rnd(scalar @_)] }
sub hex_ { my $n = shift; join '', map { sprintf '%x', rnd(16) } 1 .. $n }
sub wfile { my ($p, $t) = @_; open my $f, '>', $p or die "$p: $!"; print $f $t; close $f }
sub rfile { my $p = shift; open my $f, '<', $p or return undef; local $/; my $t = <$f>; close $f; $t }
sub part_of { my ($pre, $suf, $P, @path) = @_; my $h = md5_hex($pre . '/' . join('/', @path) . $suf); (hex(substr($h, 0, 8)) >> (32 - $P), $h) }
# swift-ring-builder <빌더> 기본 출력 (cli/ringbuilder.py default()·_make_display_device_table() 형식)
sub ring_out {
  my (%a) = @_; my @d = @{$a{devs} || []}; my $parts = $a{parts}; my $rep = $a{replicas};
  my $tw = 0; $tw += $_->{weight} for @d; $tw ||= 1;
  my $wop = $parts * $rep / $tw;
  my $tot = int($parts * $rep + 0.5); my $s = 0;
  for (@d) { my $x = $_->{weight} * $wop; $_->{parts} = int($x); $_->{fr} = $x - int($x); $s += $_->{parts} }
  for (sort { $b->{fr} <=> $a->{fr} } @d) { last if $s >= $tot; $_->{parts}++; $s++ }
  my (%z, %r); for (@d) { $z{"$_->{region}/$_->{zone}"} = 1; $r{$_->{region}} = 1 }
  my $bal = 0; for (@d) { $_->{bal} = 100.0 * $_->{parts} / ($_->{weight} * $wop) - 100.0; $bal = abs($_->{bal}) if abs($_->{bal}) > $bal }
  my ($ipw, $pw, $ripw, $rpw, $ww) = (10, 4, 14, 4, 6);
  for (@d) { $ipw = length $_->{ip} if length $_->{ip} > $ipw; my $l = length(sprintf '%6.02f', $_->{weight}); $ww = $l if $l > $ww }
  my $o = sprintf "%s, build version %d, id %s\n", $a{file}, 3 + rnd(30), hex_(32);
  $o .= sprintf "%d partitions, %.6f replicas, %d regions, %d zones, %d devices, 2-byte IDs, %.02f balance, 0.00 dispersion\n",
    $parts, $rep, scalar(keys %r) || 1, scalar(keys %z) || $a{zones}, scalar(@d) || $a{ndev}, $bal;
  $o .= "The minimum number of hours before a partition can be reassigned is 1 (0:00:00 remaining)\n";
  $o .= "The overload factor is 0.00% (0.000000)\n";
  (my $rg = $a{file}) =~ s/\.builder$/.ring.gz/;
  $o .= "Ring file $rg is up-to-date\n";
  return $o unless @d;
  $o .= sprintf("Devices:%5s %6s %4s %${ipw}s:%-${pw}s %${ripw}s:%-${rpw}s %5s %${ww}s %10s %7s %5s %s\n",
    'id', 'region', 'zone', 'ip address', 'port', 'replication ip', 'port', 'name', 'weight', 'partitions', 'balance', 'flags', 'meta');
  for (sort { $a->{region} <=> $b->{region} || $a->{zone} <=> $b->{zone} || $a->{ip} cmp $b->{ip} || $a->{name} cmp $b->{name} } @d) {
    $o .= sprintf("%13d %6d %4d %${ipw}s:%-${pw}d %${ripw}s:%-${rpw}d %5s %${ww}.02f %10s %7.02f %5s %s\n",
      $_->{id}, $_->{region}, $_->{zone}, $_->{ip}, 6200, $_->{ip}, 6200, $_->{name}, $_->{weight}, $_->{parts}, $_->{bal}, '', '') }
  $o }
sub conf { my ($pre, $suf, $extra) = @_;
  "[swift-hash]\n# 클러스터를 처음 만들 때 정하고 절대 바꾸지 않는 값입니다 (바꾸면 모든 객체의 위치 계산이 달라집니다)\n"
  . "swift_hash_path_suffix = $suf\nswift_hash_path_prefix = $pre\n\n[storage-policy:0]\nname = gold\ndefault = yes\n" . ($extra || '') }
sub objname { pick('photos', 'backup', 'logs', 'media', 'reports') . '/' . join('/', map { pick('2026', 'q' . (1 + rnd(4)), 'team-' . hex_(3), 'v' . rnd(9)) } 1 .. rnd(2))
  . pick('cat', 'scan', 'db', 'app', 'note') . '-' . rnd(1000) . pick('.jpg', '.tar.gz', '.log', '.pdf', '_x') }
'''


def gen(code, *args):
    """setup: perl 생성기를 돌린다(LIB + code). 학습자 쪽에 생성기를 남기지 않는다."""
    return (f"umask 022; rm -f /var/tmp/.lab_*; echo {gz64(LIB + code)} | base64 -d | gunzip > /tmp/.lab_gen.pl && perl /tmp/.lab_gen.pl {' '.join(args)}; "
            "r=$?; rm -f /tmp/.lab_gen.pl; [ $r = 0 ]")


def pl(code, *args):
    """채점: perl 로 따로 계산해 비교한다. 종료 코드 0 이면 통과."""
    return f"echo {gz64(LIB + code)} | base64 -d | gunzip > /tmp/.lab_chk.pl && perl /tmp/.lab_chk.pl {' '.join(args)}"


b = SetBuilder(1356, 'Swift 손으로 따라가기: 객체의 파티션 구하기, 무게로 나누는 파티션 수, SLO 매니페스트 만들기, 지울 시각 헤더, 정책별 원시 사용량',
               'Swift 깊게 퀴즈에서 배운 것을 손으로 계산해 봅니다. swift.conf 의 해시 접두어·접미어로 객체가 갈 파티션을 MD5 로 구하고, 링 빌더 출력의 '
               '무게로 장치마다 원하는 파티션 수를 내고, 큰 파일을 세그먼트로 나눠 SLO 매니페스트를 쓰고, 만료 헤더 값을 날짜에서 계산하고, '
               '복제·이레이저 코딩 정책의 원시 사용량을 구합니다. 샌드박스에는 Swift 가 없어 설정 파일과 출력 사본을 씁니다.',
               'linux', 'OpenStack', 41, 0, '🪣',
               [{"title": "Swift: The Rings (파티션·무게·빌더)", "url": "https://docs.openstack.org/swift/latest/overview_ring.html"},
                {"title": "Swift: Large Object Support (SLO 매니페스트)", "url": "https://docs.openstack.org/swift/latest/overview_large_objects.html"},
                {"title": "Swift: Expiring Object Support", "url": "https://docs.openstack.org/swift/latest/overview_expiring_objects.html"},
                {"title": "Swift: Erasure Code Support", "url": "https://docs.openstack.org/swift/latest/overview_erasure_code.html"},
                {"title": "Swift 소스: hash_path·get_part", "url": "https://opendev.org/openstack/swift/src/branch/master/swift/common/ring/ring.py"}], 1356)
b.use_case = '객체가 어느 파티션에 놓이는지, 장치 무게를 바꾸면 파티션이 얼마나 옮겨 갈지, 큰 파일의 SLO 매니페스트, 지울 시각 헤더, 정책별 디스크 사용량을 직접 계산할 수 있어요.'

# ---------------------------------------------------------------- 1 객체의 파티션
R = '/srv/lab/ring'
G1 = r'''
system('mkdir', '-p', '/etc/swift', '/srv/lab/ring') == 0 or die;
my $P = 10 + rnd(7); my ($pre, $suf) = (hex_(16), hex_(16));
wfile('/etc/swift/swift.conf', conf($pre, $suf));
my $n = 6; my @w = map { pick(4000, 6000, 8000) } 1 .. 3; my @d;
for my $k (0 .. $n - 1) { my $z = 1 + int($k / 2); push @d, { id => $k, region => 1, zone => $z, ip => '192.0.2.' . (10 * $z + 1), name => $k % 2 ? 'sdc' : 'sdb', weight => $w[$z - 1] } }
wfile('/srv/lab/ring/object.txt', ring_out(file => '/etc/swift/object.builder', parts => 2 ** $P, replicas => 3, devs => \@d));
my ($a, $c, $o) = ('AUTH_' . hex_(32), pick('photos', 'backup', 'media'), '2026/' . pick('cat', 'scan', 'note') . '-' . rnd(1000) . '.jpg');
my ($part, $h) = part_of($pre, $suf, $P, $a, $c, $o);
wfile('/srv/lab/ring/known.txt', "# 운영자가 swift-get-nodes 로 확인해 둔 객체 하나 (스크립트를 맞게 짰는지 대 보는 용도)\naccount=$a\ncontainer=$c\nobject=$o\nhash=$h\npartition=$part\n");
'''
C1 = r'''
my $S = '/srv/lab/ring/part.sh'; -s $S or exit 1;
my ($cf, $rf) = ('/etc/swift/swift.conf', '/srv/lab/ring/object.txt'); my ($oc, $or) = (rfile($cf), rfile($rf));
sub run { my @a = @_; my $out = `bash $S '$a[0]' '$a[1]' '$a[2]' 2>/dev/null`; $out =~ s/\s+\z//; $out }
my $ok = 1; my $mode = shift @ARGV;
if ($mode eq 'known') {
  my %k = map { /^(\w+)=(.*)$/ ? ($1, $2) : () } split /\n/, rfile('/srv/lab/ring/known.txt');
  my ($pre) = $oc =~ /^swift_hash_path_prefix = (\S+)$/m; my ($suf) = $oc =~ /^swift_hash_path_suffix = (\S+)$/m;
  my ($parts) = $or =~ /^(\d+) partitions/m; my $P = 0; $P++ while (1 << $P) < $parts;
  my ($exp) = part_of($pre, $suf, $P, $k{account}, $k{container}, $k{object});
  $ok = run($k{account}, $k{container}, $k{object}) eq "$exp";
} else {
  for my $t (1 .. 3) {
    my $P = 8 + rnd(11); my ($pre, $suf) = (hex_(12 + rnd(8)), hex_(12 + rnd(8)));
    wfile($cf, conf($pre, $suf)); my $r = $or; $r =~ s/^\d+ partitions/(2 ** $P) . ' partitions'/me; wfile($rf, $r);
    for (1 .. 2) { my @p = ('AUTH_' . hex_(32), pick('photos', 'logs', 'web-assets', 'db_dump'), objname());
      my ($exp) = part_of($pre, $suf, $P, @p); if (run(@p) ne "$exp") { $ok = 0; last } }
    last unless $ok }
  wfile($cf, $oc); wfile($rf, $or);
}
exit($ok ? 0 : 1);
'''
SOL1 = f'''cat {R}/known.txt; sed -n 2p {R}/object.txt; grep swift_hash_path /etc/swift/swift.conf
cat > {R}/part.sh <<'EOF'
#!/bin/sh
# 사용: part.sh 계정 컨테이너 객체  -> 파티션 번호
C=/etc/swift/swift.conf
pre=$(sed -n 's/^swift_hash_path_prefix *= *//p' $C)
suf=$(sed -n 's/^swift_hash_path_suffix *= *//p' $C)
parts=$(sed -n '2s/ partitions.*//p' {R}/object.txt)
P=0; n=$parts; while [ $n -gt 1 ]; do n=$((n / 2)); P=$((P + 1)); done
h=$(printf '%s/%s/%s/%s%s' "$pre" "$1" "$2" "$3" "$suf" | md5sum | cut -c1-8)
echo $(( 0x$h >> (32 - P) ))
EOF
( . {R}/known.txt; echo "확인해 둔 값 $partition / 계산한 값 $(bash {R}/part.sh "$account" "$container" "$object")" )

# 해시하는 문자열은 "접두어/계정/컨테이너/객체접미어" 이다. /v1 은 들어가지 않고, 객체 이름 속 / 도 그대로 들어간다
# MD5 앞 4바이트를 큰 수부터 읽은 32비트 정수의 위 P 비트가 파티션이다. 파티션 파워가 1 늘면 비트를 하나 더 써서 파티션이 둘로 쪼개진다
# 접두어·접미어를 바꾸면 모든 객체의 파티션이 달라져 데이터를 찾지 못한다. 그래서 swift.conf 의 이 값은 처음 정한 뒤 바꾸지 않는다
# 실제 클러스터에서는 swift-get-nodes /etc/swift/object.ring.gz 계정 컨테이너 객체 가 파티션과 해시, 그 파티션을 맡은 장치를 보여 준다'''
b.nt('객체가 들어갈 파티션 손으로 구하기',
     'Swift 프록시는 객체 경로를 MD5 로 해시해 **파티션 번호** 를 구하고, 링에서 그 파티션을 맡은 장치를 찾습니다. '
     'Swift 소스(`hash_path` 와 링의 `get_part`)가 하는 계산은 이렇습니다.\n\n'
     '1. 문자열 `<접두어>/<계정>/<컨테이너>/<객체><접미어>` 를 만듭니다. 접두어·접미어는 `/etc/swift/swift.conf` 의 `[swift-hash]` 에 있는 '
     '`swift_hash_path_prefix`·`swift_hash_path_suffix` 값입니다. 예를 들어 접두어 `pp`, 접미어 `ss`, 경로 `AUTH_a/photos/cat.jpg` 이면 `pp/AUTH_a/photos/cat.jpgss` 입니다(끝에 줄바꿈 없음).\n'
     '2. 그 MD5 값의 **앞 4바이트(16진수 앞 8자리)** 를 부호 없는 32비트 정수로 읽습니다.\n'
     '3. 그 수를 오른쪽으로 **32 - P** 비트 밀면 파티션 번호입니다. 파티션 파워 P 는 파티션 수가 2^P 라는 뜻이고, '
     f'파티션 수는 링 빌더 출력 `{R}/object.txt` 의 둘째 줄에 있습니다.\n\n'
     f'`{R}/part.sh 계정 컨테이너 객체` 로 부르면 파티션 번호 한 줄만 출력하는 스크립트를 만드세요.\n\n'
     '- 접두어·접미어·파티션 수는 실행할 때마다 두 파일에서 읽어야 합니다. 채점은 두 파일의 값을 바꿔 가며 '
     f'`bash {R}/part.sh 계정 컨테이너 객체` 로 부르고, 끝나면 파일을 되돌려 둡니다. 파일의 형식(`이름 = 값`, 둘째 줄의 `N partitions`)은 바뀌지 않습니다.\n'
     '- 이름에는 영문·숫자·`.`·`-`·`_` 가 들어오고, 객체 이름에는 `/` 도 들어갈 수 있습니다.\n'
     f'- `{R}/known.txt` 에 운영자가 `swift-get-nodes` 로 확인해 둔 객체 하나의 해시와 파티션이 있으니 먼저 맞춰 보세요.',
     '`printf \'%s\' "문자열" | md5sum` 은 줄바꿈 없이 해시합니다(`echo` 는 줄바꿈을 붙입니다). 앞 8자리는 `cut -c1-8` 로 자르고, '
     '셸 산술은 `$(( 0x16진수 >> 칸수 ))` 처럼 16진수를 바로 읽습니다. P 는 파티션 수를 2로 몇 번 나눠야 1이 되는지 세면 됩니다.',
     SOL1, gen(G1),
     [chk('확인해 둔 객체의 파티션을 맞게 낸다', pl(C1, 'known')),
      chk('접두어·접미어·파티션 수가 바뀌어도 맞게 낸다', pl(C1, 'vary'))])

# ---------------------------------------------------------------- 2 무게로 나누는 파티션 수
G2 = r'''
system('mkdir', '-p', '/srv/lab/ring') == 0 or die;
my $P = 10 + rnd(5); my $rep = 3; my @d;
for my $k (0 .. 5) { my $z = 1 + int($k / 2); push @d, { id => $k, region => 1, zone => $z, ip => '192.0.2.' . (10 * $z + 1), name => $k % 2 ? 'sdc' : 'sdb', weight => pick(4000, 6000, 8000) } }
wfile('/srv/lab/ring/object.txt', ring_out(file => '/etc/swift/object.builder', parts => 2 ** $P, replicas => $rep, devs => \@d));
my $k = rnd(6); my $nw; do { $nw = pick(2000, 4000, 6000, 8000, 10000) } while ($nw == $d[$k]{weight}); my $aw = pick(6000, 8000, 10000);
wfile('/srv/lab/ring/plan.txt', "# 내일 작업: 오래된 디스크 무게 조정, 새 서버(192.0.2.41) 디스크 하나 추가\n"
  . "# 새 장치는 id 6 을 받는다 (빈 id 가 없으면 지금 장치 수가 다음 id)\n"
  . "swift-ring-builder /etc/swift/object.builder set_weight d$k $nw\n"
  . "swift-ring-builder /etc/swift/object.builder add r1z4-192.0.2.41:6200/sdb $aw\n"
  . "swift-ring-builder /etc/swift/object.builder rebalance\n");
$d[$k]{weight} = $nw; push @d, { id => 6, weight => $aw };
my $tw = 0; $tw += $_->{weight} for @d;
wfile('/var/tmp/.lab_want', join('', map { sprintf "%d %.6f\n", $_->{id}, (2 ** $P) * $rep * $_->{weight} / $tw } @d));
'''
C2 = r'''
my $exp = rfile('/var/tmp/.lab_want'); my %e = map { split ' ' } split /\n/, $exp;
my $got = rfile('/srv/lab/ring/want.txt') // exit 1; my %g;
for (split /\n/, $got) { next if /^\s*(#|$)/; /^\s*(\d+)\s+(-?[0-9]+(?:\.[0-9]+)?)\s*$/ or exit 1; exit 1 if exists $g{$1}; $g{$1} = $2 }
exit 1 unless keys(%g) == keys(%e);
for (keys %e) { exit 1 unless exists $g{$_} && abs($g{$_} - $e{$_}) <= 0.011 }
exit 0;
'''
SOL2 = f'''cd {R}; cat plan.txt; head -2 object.txt
parts=$(sed -n '2s/ partitions.*//p' object.txt)
rep=$(sed -n '2s/.* \\([0-9.]*\\) replicas.*/\\1/p' object.txt)
# 장치 표에서 id 와 weight(7번째 열)를 뽑고, plan 의 set_weight 를 반영한 뒤 새 장치를 더한다
k=$(awk '/set_weight/ {{sub(/^d/, "", $4); print $4}}' plan.txt); nw=$(awk '/set_weight/ {{print $5}}' plan.txt)
aw=$(awk '$3 == "add" {{print $5}}' plan.txt)
awk '$1 ~ /^[0-9]+$/ && $4 ~ /:/ {{print $1, $7}}' object.txt | awk -v k=$k -v nw=$nw '$1 == k {{$2 = nw}} {{print}}' > weights.txt
echo "6 $aw" >> weights.txt
awk -v p=$parts -v r=$rep 'NR == FNR {{t += $2; next}} {{printf "%s %.2f\\n", $1, p * r * $2 / t}}' weights.txt weights.txt > want.txt
cat want.txt

# 링 빌더는 "파티션 수 × 레플리카 수" 개의 자리를 무게 비율대로 나눈 값을 장치가 원하는 수로 본다. 표의 balance 는 지금 가진 수가 그 값에서 몇 % 벗어났는지다
# 장치 하나의 무게만 바꿔도 합계가 바뀌어 모든 장치의 몫이 달라진다. rebalance 는 이 목표에 가깝게 옮기되 min_part_hours 때문에 한 번에 다 옮기지 않는다
# 새 장치에 한꺼번에 많은 파티션이 몰리면 복제 트래픽이 커지므로, 현장에서는 무게를 몇 번에 나눠 올리기도 한다'''
b.nt('무게대로라면 장치마다 파티션이 몇 개여야 하나',
     f'`{R}/object.txt` 는 `swift-ring-builder /etc/swift/object.builder` 출력이고, `{R}/plan.txt` 는 내일 할 링 작업 명령입니다.\n\n'
     '링 빌더는 장치마다 **원하는 파티션 수** 를 무게로 정합니다(Swift `builder.py` 의 `weight_of_one_part`).\n\n'
     '`원하는 수 = 파티션 수 × 레플리카 수 × 그 장치의 무게 ÷ 모든 장치 무게의 합`\n\n'
     '출력 표의 `balance` 열은 지금 가진 파티션 수가 이 값에서 몇 % 벗어났는지입니다. '
     '실제 링 빌더는 레플리카를 존·서버에 고르게 퍼뜨리는 조건(dispersion, `overload`)도 함께 따지므로, 무게가 한 존에 몰려 있으면 실제로 받는 수는 이 값과 다를 수 있습니다. '
     '여기서는 무게 비율만 계산합니다. '
     f'`plan.txt` 대로 무게를 바꾸고 장치를 더한 뒤의 **모든 장치(새 장치 포함)** 에 대해 원하는 파티션 수를 계산해 `{R}/want.txt` 에 '
     '`id 원하는수` 를 한 줄씩 적으세요. 수는 소수 둘째 자리까지 적습니다(예: `3 1365.33`). 줄 순서는 상관없습니다.',
     '표에서 id 는 1번째, weight 는 7번째 열입니다(헤더 줄과 둘째 줄의 `N partitions` 는 빼야 합니다). 바뀐 무게 목록을 `id 무게` 꼴의 파일로 만들어 두세요. '
     '`awk \'{t += $2} END {print t}\' 파일` 로 합계를 먼저 구하고, 그 합계를 식에 넣어 줄마다 계산하면 됩니다. 소수 둘째 자리는 `printf "%.2f"` 로 찍습니다.',
     SOL2, gen(G2),
     [chk('저장한 장치별 파티션 수가 맞다', pl(C2))])

# ---------------------------------------------------------------- 3 SLO 매니페스트
S = '/srv/lab/slo'
G3 = r'''
system('mkdir', '-p', '/srv/lab/slo') == 0 or die;
my $name = pick('db', 'wiki', 'mail', 'git') . '-' . (20260100 + 1 + rnd(28)) . '.tar';
my $size = 2 * 1048576 + 1 + rnd(3 * 1048576);
system("head -c $size /dev/urandom > /srv/lab/slo/$name") == 0 or die;
my $md5 = `md5sum < /srv/lab/slo/$name`; $md5 =~ s/\s.*//s;
wfile('/var/tmp/.lab_slo', "$name $size $md5\n");
'''
C3 = r'''
use JSON::PP;
my ($name, $size, $md5) = split ' ', rfile('/var/tmp/.lab_slo');
my $t = rfile('/srv/lab/slo/manifest.json') // exit 1;
my $m = eval { JSON::PP->new->decode($t) }; exit 1 unless ref $m eq 'ARRAY' && @$m >= 2;
my $mode = shift @ARGV; my $all = Digest::MD5->new; my $prev = '';
for my $s (@$m) {
  exit 1 unless ref $s eq 'HASH' && join(',', sort keys %$s) eq 'etag,path,size_bytes';
  my $p = $s->{path}; exit 1 unless defined $p && !ref $p;
  if ($mode eq 'path') { exit 1 unless $p =~ m{^/?backups_segments/\Q$name\E/[^/]+$} && $p !~ m{/\.\.?(/|$)} }
  (my $f = $p) =~ s{^/?}{/srv/lab/slo/};
  exit 1 unless -f $f && !-l $f; my $d = rfile($f); my $n = length $d;
  if ($mode eq 'seg') {
    exit 1 unless $n >= 1 && $n <= 1048576 && "$s->{size_bytes}" =~ /^\d+$/ && $s->{size_bytes} == $n
      && defined $s->{etag} && !ref $s->{etag} && $s->{etag} eq Digest::MD5::md5_hex($d) }
  $all->add($d) }
if ($mode eq 'whole') { exit 1 unless $all->hexdigest eq $md5 }
exit 0;
'''
SOL3 = f'''cd {S}; ls -l
F=$(ls *.tar); mkdir -p backups_segments/$F
split -b 1048576 -d -a 6 $F backups_segments/$F/      # 1MiB 씩: backups_segments/<파일>/000000, 000001, ...
ls -l backups_segments/$F
{{ printf '['; sep=''
  for s in backups_segments/$F/*; do
    printf '%s\\n  {{"path": "/%s", "etag": "%s", "size_bytes": %s}}' "$sep" "$s" "$(md5sum < $s | cut -d' ' -f1)" "$(stat -c %s $s)"; sep=','
  done; printf '\\n]\\n'; }} > manifest.json
cat manifest.json
cat backups_segments/$F/* | md5sum; md5sum < $F      # 이어 붙이면 원본과 같다

# 실제로는 세그먼트를 각각 PUT 한 뒤, 이 JSON 을 ?multipart-manifest=put 을 붙여 backups/$F 로 PUT 한다. 프록시는 세그먼트마다 etag·크기를 대조하고 다르면 거부한다
# python-swiftclient 는 swift upload --use-slo -S 1048576 backups $F 한 번으로 나누기·세그먼트 올리기·매니페스트까지 해 준다(세그먼트 컨테이너 기본 이름이 backups_segments)
# 매니페스트 순서가 곧 내려받을 때 이어 붙이는 순서다. 매니페스트를 지워도 세그먼트는 남으니 ?multipart-manifest=delete 로 함께 지운다'''
b.nt('큰 파일을 세그먼트로 나눠 SLO 매니페스트 쓰기',
     f'`{S}` 의 `.tar` 파일을 정적 대용량 객체(SLO)로 올릴 준비를 합니다. 실제 한도(객체 하나 5GB)는 너무 커서, 여기서는 **세그먼트 하나를 1MiB(1048576바이트) 이하** 로 줄였습니다.\n\n'
     f'1. 파일을 1MiB 이하 세그먼트 여러 개로 나눠 `{S}/backups_segments/<파일이름>/` 아래에 둡니다(세그먼트 파일 이름은 자유). '
     '이 디렉터리를 Swift 의 `backups_segments` 컨테이너라고 생각합니다.\n'
     f'2. 매니페스트 `{S}/manifest.json` 을 씁니다. Swift 의 SLO 매니페스트는 세그먼트를 **이어 붙일 순서대로** 적은 JSON 목록이고, 항목마다 세 키를 둡니다.\n\n'
     '```\n[\n  {"path": "/backups_segments/<파일이름>/<세그먼트>", "etag": "<세그먼트의 md5 16진수>", "size_bytes": <세그먼트 바이트 수>},\n  ...\n]\n```\n\n'
     '`path` 는 `/컨테이너/객체` 형식이고, `size_bytes` 는 따옴표 없는 정수로 적습니다. 공백·줄바꿈 배치는 자유입니다. 원본 파일은 그대로 둡니다.',
     '`split -b 크기 -d 파일 접두어` 는 파일을 같은 크기로 자르고 이름 끝에 00, 01… 을 붙이며, `split -a 6` 처럼 주면 번호를 6자리로 늘립니다. '
     '각 세그먼트의 md5 는 `md5sum`, 바이트 수는 `stat -c %s` 로 얻어, 세그먼트마다 한 줄씩 매니페스트에 옮겨 적습니다. 마지막 항목 뒤에는 쉼표가 없어야 합니다.',
     SOL3, gen(G3),
     [chk('매니페스트가 JSON 목록이고 항목마다 path·etag·size_bytes 만 있다', pl(C3, 'shape')),
      chk('path 가 backups_segments 컨테이너의 세그먼트를 가리킨다', pl(C3, 'path')),
      chk('세그먼트마다 1MiB 이하이고 etag·size_bytes 가 실제와 맞다', pl(C3, 'seg')),
      chk('매니페스트 순서대로 이으면 원본 파일과 같다', pl(C3, 'whole'))])

# ---------------------------------------------------------------- 4 지울 시각 헤더
E = '/srv/lab/expire'
G4 = r'''
system('mkdir', '-p', '/srv/lab/expire') == 0 or die;
my ($Y, $M, $D, $H) = (2027, 1 + rnd(12), 1 + rnd(28), pick(0, 6, 9, 12, 18, 23));
my $kst = sprintf '%04d-%02d-%02d %02d:00', $Y, $M, $D, $H;
my $at = `date -d '$kst:00 +09:00' +%s`; chomp $at;
my $t0 = 1767225600 + rnd(150 * 86400); my $after = pick(7, 14, 30, 90) * 86400 + pick(0, 3600, 43200);
my $date = `date -u -d \@$t0 '+%a, %d %b %Y %H:%M:%S GMT'`; chomp $date;
my $obj = pick('contracts', 'hr-docs', 'legal') . '/' . pick('scan', 'signed', 'nda') . '-' . rnd(1000) . '.pdf';
wfile('/srv/lab/expire/request.txt', "법무팀 요청\n- 객체: $obj\n- 지울 시각: $kst (한국 시간, UTC+9)\n- 이 시각에 맞춰 Swift 가 스스로 지우게 올려 주세요.\n");
my $tx = 'tx' . hex_(21) . '-' . sprintf('%010x', $t0);
wfile('/srv/lab/expire/colleague_put.txt', "\$ curl -i -X PUT -H \"X-Auth-Token: \$TOKEN\" -H \"X-Delete-After: $after\" -T q3.pdf \$OS_STORAGE_URL/reports/q3.pdf\n"
  . "HTTP/1.1 201 Created\nContent-Type: text/html; charset=UTF-8\nContent-Length: 0\nEtag: " . hex_(32) . "\n"
  . "Last-Modified: $date\nX-Trans-Id: $tx\nX-Openstack-Request-Id: $tx\nDate: $date\n");
wfile('/var/tmp/.lab_exp', "$at " . ($t0 + $after) . "\n");
'''
SOL4 = f'''cd {E}; cat request.txt colleague_put.txt
# 1) 한국 시각을 유닉스 시각으로. 이 이미지에는 시간대 자료가 없어 TZ=Asia/Seoul 은 조용히 UTC 로 계산되니 +09:00 을 붙인다
at=$(date -d "$(sed -n 's/^- 지울 시각: \\([0-9-]* [0-9:]*\\).*/\\1/p' request.txt):00 +09:00" +%s)
echo "X-Delete-At: $at" > headers.txt
# 2) 동료의 X-Delete-After 는 요청이 도착한 시각 + 초. 응답의 Date 를 요청 시각으로 본다
d=$(date -d "$(sed -n 's/^Date: //p' colleague_put.txt)" +%s)
n=$(sed -n 's/.*X-Delete-After: \\([0-9]*\\).*/\\1/p' colleague_put.txt)
echo $((d + n)) > colleague.txt
cat headers.txt colleague.txt; date -u -d @$(cat colleague.txt)

# 프록시는 X-Delete-After 를 받으면 요청 시각을 더해 X-Delete-At 으로 바꿔 저장한다. 그래서 재시도·지연된 요청은 그만큼 늦게 지워진다
# 정해진 날짜에 지워야 하면 X-Delete-At 을 쓴다. 시각이 지나면 객체는 바로 404 가 되고, 실제 파일은 object-expirer 가 돌 때 지운다'''
b.nt('지울 시각을 X-Delete-At 헤더로 계산하기',
     f'`{E}/request.txt` 는 법무팀이 보낸, 객체를 지워야 할 **한국 시각** 입니다. `{E}/colleague_put.txt` 는 동료가 다른 파일을 '
     '`X-Delete-After` 로 올린 요청과 응답입니다.\n\n'
     f'1. 요청한 시각에 지워지도록 붙일 헤더 한 줄을 `{E}/headers.txt` 에 `X-Delete-At: <유닉스 시각(초)>` 형식으로 적으세요.\n'
     f'2. 동료의 파일이 실제로 지워지는 시각을 유닉스 시각(초, 숫자만)으로 `{E}/colleague.txt` 에 적으세요. '
     'Swift 프록시는 `X-Delete-After` 를 **요청을 받은 시각 + 초** 로 바꿔 `X-Delete-At` 으로 저장합니다. 요청을 받은 시각은 응답의 `Date` 로 봅니다.',
     'GNU `date -d "날짜 시각 +09:00" +%s` 는 시간대를 붙인 시각을 유닉스 시각으로 바꿉니다. 이 샌드박스에는 시간대 자료가 없어 `TZ=Asia/Seoul` 은 '
     '오류 없이 UTC 로 계산되니 쓰지 마세요. `Date:` 의 `Thu, 07 Jan 2027 ... GMT` 형식도 `date -d` 가 그대로 읽습니다.',
     SOL4, gen(G4),
     [chk('헤더 줄의 형식과 지울 시각이 맞다',
          'a=$(cut -d" " -f1 /var/tmp/.lab_exp); f=/srv/lab/expire/headers.txt; [ "$(grep -cvE "^[[:space:]]*(#|$)" $f)" = 1 ] && '
          'grep -vE "^[[:space:]]*(#|$)" $f | tr -d "\\r" | grep -Eiq "^[[:space:]]*X-Delete-At:[[:space:]]*$a[[:space:]]*$"'),
      chk('저장한 동료 파일의 삭제 시각이 맞다',
          'c=$(cut -d" " -f2 /var/tmp/.lab_exp); [ "$(tr -d " \\r\\n" < /srv/lab/expire/colleague.txt)" = "$c" ]')])

# ---------------------------------------------------------------- 5 정책별 원시 사용량, 새 EC 정책의 링
PO = '/srv/lab/policy'
G5 = r'''
system('mkdir', '-p', '/srv/lab/policy', '/etc/swift') == 0 or die;
my @k = (4, 2); my ($rs) = (pick(2, 3)); my $P = 10 + rnd(5); my $H = pick(1, 2, 24);
my ($nk, $nm) = @{ pick([6, 3], [8, 3], [10, 4], [8, 4]) };
my %idx = (gold => 0, pick('silver', 'bronze') => 1); my ($sil) = grep { $_ ne 'gold' } keys %idx; $idx{cold} = 2;
my $extra = "\n[storage-policy:1]\nname = $sil\npolicy_type = replication\n"
  . "\n[storage-policy:2]\nname = cold\npolicy_type = erasure_coding\nec_type = liberasurecode_rs_vand\nec_num_data_fragments = $k[0]\nec_num_parity_fragments = $k[1]\nec_object_segment_size = 1048576\n"
  . "\n# 다음 주에 더할 정책 (링은 아직 없음)\n[storage-policy:3]\nname = archive\npolicy_type = erasure_coding\nec_type = liberasurecode_rs_vand\nec_num_data_fragments = $nk\nec_num_parity_fragments = $nm\n";
wfile('/etc/swift/swift.conf', conf(hex_(16), hex_(16), $extra));
my %rep = (gold => 3, $sil => $rs, cold => $k[0] + $k[1]);
for my $p (keys %idx) { my $f = $idx{$p} ? "object-$idx{$p}" : 'object';
  wfile("/srv/lab/policy/$f.txt", ring_out(file => "/etc/swift/$f.builder", parts => 2 ** $P, replicas => $rep{$p}, zones => 3, ndev => 12)) }
my %by = map { $_ => (1 + rnd(900)) * 1000000000 + rnd(1000000000) } keys %idx;
my %ob = map { $_ => 1000 + rnd(500000) } keys %idx; my %ct = map { $_ => 1 + rnd(20) } keys %idx;
my ($tb, $to, $tc) = (0, 0, 0); $tb += $by{$_}, $to += $ob{$_}, $tc += $ct{$_} for keys %idx;
my @it = (['Account', 'AUTH_' . hex_(32)], ['Containers', $tc], ['Objects', $to], ['Bytes', $tb]);
for my $p ('cold', 'gold', $sil) { push @it, ["Containers in policy \"$p\"", $ct{$p}], ["Objects in policy \"$p\"", $ob{$p}], ["Bytes in policy \"$p\"", $by{$p}] }
push @it, ['X-Timestamp', '1767225600.' . sprintf('%05d', rnd(100000))], ['Content-Type', 'text/plain; charset=utf-8'], ['Accept-Ranges', 'bytes'];
wfile('/srv/lab/policy/stat.txt', join('', map { sprintf "%37s: %s\n", @$_ } @it));
my $raw = join('', map { my $r = $_ eq 'cold' ? int($by{$_} * ($k[0] + $k[1]) / $k[0]) : $by{$_} * $rep{$_}; "$_ $r\n" } sort keys %idx);
wfile('/var/tmp/.lab_raw', $raw);
wfile('/var/tmp/.lab_new', "$P " . ($nk + $nm) . " $H\n");
wfile('/srv/lab/policy/README', "링 출력 사본: object.txt(정책 0), object-1.txt(정책 1), object-2.txt(정책 2)\n"
  . "새 정책 archive(3) 의 링은 기존 링과 같은 파티션 파워 $P, min_part_hours $H 로 만든다.\n");
'''
C5 = r'''
my %e = map { split ' ' } split /\n/, rfile('/var/tmp/.lab_raw');
my $got = rfile('/srv/lab/policy/raw.txt') // exit 1; my %g;
for (split /\n/, $got) { next if /^\s*(#|$)/; /^\s*(\S+)\s+(\d+)\s*$/ or exit 1; exit 1 if exists $g{$1}; $g{$1} = $2 }
exit 1 unless keys(%g) == keys(%e);
for (keys %e) { exit 1 unless defined $g{$_} && $g{$_} eq $e{$_} }
exit 0;
'''
SOL5 = f'''cd {PO}; cat README stat.txt; grep -A6 'storage-policy' /etc/swift/swift.conf; head -2 object*.txt
# 정책 이름 → 번호 → 링(object, object-1, object-2). 복제 정책은 그 링의 replicas 만큼 통째로 복사한다
for n in 0 1 2; do
  name=$(awk -v s="[storage-policy:$n]" '$0 == s {{f = 1; next}} /^\\[/ {{f = 0}} f && $1 == "name" {{print $3}}' /etc/swift/swift.conf)
  [ $n = 0 ] && ring=object.txt || ring=object-$n.txt
  bytes=$(sed -n "s/.*Bytes in policy \\"$name\\": //p" stat.txt)
  if grep -A3 "^\\[storage-policy:$n\\]" /etc/swift/swift.conf | grep -q erasure_coding; then
    k=$(grep -A6 "^\\[storage-policy:$n\\]" /etc/swift/swift.conf | awk '$1 == "ec_num_data_fragments" {{print $3}}')
    m=$(grep -A6 "^\\[storage-policy:$n\\]" /etc/swift/swift.conf | awk '$1 == "ec_num_parity_fragments" {{print $3}}')
    echo "$name $(( bytes * (k + m) / k ))"          # 조각 k+m 개, 조각 하나는 원본의 1/k
  else
    r=$(sed -n '2s/.* \\([0-9]*\\)\\.[0-9]* replicas.*/\\1/p' $ring)
    echo "$name $(( bytes * r ))"
  fi
done > raw.txt
cat raw.txt
# 새 EC 정책의 링: 레플리카 자리 = 조각 수 k+m
k=$(awk '/storage-policy:3/ {{f = 1}} f && $1 == "ec_num_data_fragments" {{print $3}}' /etc/swift/swift.conf)
m=$(awk '/storage-policy:3/ {{f = 1}} f && $1 == "ec_num_parity_fragments" {{print $3}}' /etc/swift/swift.conf)
P=$(sed -n 's/.*파티션 파워 \\([0-9]*\\).*/\\1/p' README); H=$(sed -n 's/.*min_part_hours \\([0-9]*\\).*/\\1/p' README)
echo "swift-ring-builder /etc/swift/object-3.builder create $P $((k + m)) $H" > create.txt
cat create.txt

# EC 링도 replicas 칸을 쓰지만 그 수는 조각 수(k+m)다. 링의 replicas 를 그대로 곱하면 EC 정책의 사용량을 k 배 부풀린다
# Swift 는 EC 정책의 링 replicas 가 (k+m) × ec_duplication_factor 와 정확히 같지 않으면 그 링을 읽지 않는다
# 4+2 는 원본의 1.5배로 조각 2개를 잃어도 읽을 수 있고, 3복제는 3배로 사본 2개를 잃어도 읽을 수 있다. 대신 EC 는 읽고 쓸 때 계산이 더 든다'''
b.nt('정책별 원시 사용량과 새 EC 정책의 링',
     f'이 클러스터에는 저장 정책이 셋 있습니다. `/etc/swift/swift.conf` 의 `[storage-policy:N]` 이 정책 번호와 이름·방식을, `{PO}/object*.txt` 가 '
     '정책별 링 빌더 출력의 머리(정책 0 은 `object`, 정책 N 은 `object-N`)를, `{PO}/stat.txt` 가 계정의 `swift stat` 출력(정책별 바이트)을 보여 줍니다.\n\n'
     f'1. 정책마다 디스크에 실제로 쓰는 **원시 바이트** 를 계산해 `{PO}/raw.txt` 에 `정책이름 바이트` 로 한 줄씩 적으세요.\n'
     '   - 복제 정책: 그 정책 링의 `replicas` 만큼 통째로 복사합니다.\n'
     '   - 이레이저 코딩 정책: 객체를 데이터 조각 k 개(`ec_num_data_fragments`)와 패리티 조각 m 개(`ec_num_parity_fragments`)로 만들고, 조각 하나는 원본의 1/k 크기입니다. '
     '바이트 × (k+m) ÷ k 로 계산하고 소수점 아래는 버립니다(조각 머리말 같은 작은 추가분은 무시).\n'
     f'2. 다음 주에 더할 EC 정책 `archive`(번호 3)의 링을 만드는 `swift-ring-builder` 명령 한 줄을 `{PO}/create.txt` 에 적으세요(실행하지 않습니다). '
     f'형식은 `swift-ring-builder <빌더파일> create <파티션파워> <레플리카> <min_part_hours>` 이고, 파티션 파워와 min_part_hours 는 `{PO}/README` 에 있습니다.',
     'EC 정책의 링 출력에도 `replicas` 가 보이는데, 이 수가 무엇을 세는지 swift.conf 의 k·m 과 견줘 보세요. 빌더 파일 이름은 링 출력 첫 줄의 이름 짓기 규칙을 따릅니다.',
     SOL5, gen(G5),
     [chk('저장한 정책별 원시 바이트가 맞다', pl(C5))]
     + joined(f'{PO}/create.txt', [
         chk('정책 3 의 빌더 파일에 create 하는 명령이다',
             f'grep -Eq "^[[:space:]]*(sudo +)?swift-ring-builder +(/etc/swift/)?object-3\\.builder +create( |$)" {PO}/create.txt'),
         chk('파티션 파워·레플리카·min_part_hours 가 맞다',
             f'set -- $(cat /var/tmp/.lab_new); grep -Eq "^[[:space:]]*(sudo +)?swift-ring-builder +[^ ]+ +create +$1 +$2(\\.0+)? +$3[[:space:]]*$" {PO}/create.txt'),
         chk('주석이 아닌 명령이 한 줄이다', f'[ "$(grep -cvE "^[[:space:]]*(#|$)" {PO}/create.txt)" = 1 ]')]))

# ---------------------------------------------------------------- 퀴즈 (생성기가 형식 3종을 요구한다)
b.choice('EC 4+2 와 3복제 견주기',
         '정책 cold 는 EC 4+2(`liberasurecode_rs_vand`), gold 는 3복제입니다. 객체 1TB 를 저장할 때 원시 사용량과, 그 객체를 여전히 읽을 수 있는 잃은 조각·사본 수로 맞는 것은 무엇일까요?',
         '조각 하나의 크기는 원본의 1/k 이고, 리드-솔로몬 방식은 조각 k+m 개 중 아무 k 개만 있으면 원본을 되살립니다.',
         ['4+2 는 1.5TB 를 쓰고 조각 2개를, 3복제는 3TB 를 쓰고 사본 2개를 잃어도 읽힌다',
          '4+2 는 6TB 를 쓰고 조각 4개를, 3복제는 3TB 를 쓰고 사본 1개를 잃어도 읽힌다',
          '4+2 는 1.5TB 를 쓰고 조각 4개를, 3복제는 3TB 를 쓰고 사본 3개를 잃어도 읽힌다',
          '4+2 는 4TB 를 쓰고 조각 2개를, 3복제는 1TB 를 쓰고 사본 2개를 잃어도 읽힌다'], 0,
         '4+2 는 조각 6개(각 1/4 크기)라 1.5배를 쓰고, 아무 4조각으로 되살리므로 2조각까지 잃어도 됩니다. 3복제는 3배를 쓰고 사본 하나만 남아도 읽힙니다. '
         '견디는 수는 같아도 EC 는 원시 사용량이 절반이지만, 읽고 쓸 때와 복구할 때 계산이 더 듭니다.')
b.fill('장치 무게 바꾸기',
       '링에서 id 3 인 장치의 무게를 6000 으로 바꾸는 명령입니다. 빈칸을 채우세요.',
       '장치를 더하거나 레플리카 수를 바꾸는 하위 명령과 헷갈리지 마세요.',
       'swift-ring-builder /etc/swift/object.builder {0} d3 6000', ['set_weight', 'set_replicas', 'add', 'remove'], [0],
       'set_weight 는 검색 값(d3 은 id 3)으로 고른 장치의 무게를 바꿉니다. 파티션은 다음 rebalance 때부터 새 무게를 따라 옮겨 갑니다.')

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/lab/ring/part.sh', runs=['cat /srv/lab/ring/known.txt', '. /srv/lab/ring/known.txt; bash /srv/lab/ring/part.sh "$account" "$container" "$object"'], hint='`known.txt` 의 `hash` 는 해시할 문자열을 맞게 만들었을 때 나오는 MD5 전체입니다. 스크립트가 낸 번호가 `partition` 과 다르면 `printf \'%s\' "$path" | md5sum` 을 찍어 견줘 보세요. 셸 산술은 `$(( 0x16진수 >> 칸수 ))` 처럼 16진수를 바로 읽습니다.', code=r'''
#!/bin/bash
# 사용: part.sh 계정 컨테이너 객체  -> 파티션 번호
C=/etc/swift/swift.conf
prefix=$(sed -n 's/^swift_hash_path_prefix *= *//p' $C)
suffix=$(sed -n 's/^swift_hash_path_suffix *= *//p' $C)
parts=$(sed -n '2s/ partitions.*//p' /srv/lab/ring/object.txt)

# P: 파티션 수를 2 로 몇 번 나누면 1 이 되는지 (2048 이면 11)
P=0; n=$parts
while [ $n -gt 1 ]; do n=$((n / 2)); P=$((P + 1)); done

#[ 해시할 문자열을 만든다: 접두어/계정/컨테이너/객체 다음에 접미어를 바로 붙인다. 계정은 $1, 컨테이너는 $2, 객체는 $3
#> 변수 이름 바로 뒤에 / 나 $ 가 오므로 ${ } 로 감싸지 않아도 된다. 접미어 앞에는 / 가 없다
#| path=
path="$prefix/$1/$2/$3$suffix"
#]
# MD5 의 앞 8자리(16진수). printf 는 줄바꿈을 붙이지 않는다
h=$(printf '%s' "$path" | md5sum | cut -c1-8)

#[ 32비트 수 h 에서 위의 P 비트만 남긴 수(파티션 번호)를 찍는다. 셸 계산식 $(( )) 의 >> 를 쓰고, 16진수에는 0x 를 붙인다
#> 오른쪽으로 (32 - P) 비트 밀면 위의 P 비트만 남는다
echo $(( 0x$h >> (32 - P) ))
#]
'''),
})

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''cat /srv/lab/ring/plan.txt /srv/lab/ring/object.txt

# 장치마다 "id 무게" 를 한 줄씩 적는다. plan.txt 대로 1번의 무게는 8000 으로 바꾸고, 새 장치 6번(8000)을 더한다
```edit /srv/lab/ring/weights.txt
+0 8000
+1 8000
+2 8000
+3 6000
+4 6000
+5 4000
+6 8000
```

# 무게의 합
awk '{t += $2} END {print t}' /srv/lab/ring/weights.txt

# 원하는 수 = 파티션 수 4096 x 레플리카 3 x 무게 / 합계 48000
awk '{printf "%s %.2f\\n", $1, 4096 * 3 * $2 / 48000}' /srv/lab/ring/weights.txt > /srv/lab/ring/want.txt
cat /srv/lab/ring/want.txt

# 링 빌더는 "파티션 수 × 레플리카 수" 개의 자리를 무게 비율대로 나눈 값을 장치가 원하는 수로 본다. 표의 balance 는 지금 가진 수가 그 값에서 몇 % 벗어났는지다
# 장치 하나의 무게만 바꿔도 합계가 바뀌어 모든 장치의 몫이 달라진다. rebalance 는 이 목표에 가깝게 옮기되 min_part_hours 때문에 한 번에 다 옮기지 않는다
# 새 장치에 한꺼번에 많은 파티션이 몰리면 복제 트래픽이 커지므로, 현장에서는 무게를 몇 번에 나눠 올리기도 한다''',
    3: EX + '''cd /srv/lab/slo; ls -l
mkdir -p backups_segments/git-20260123.tar

# 1MiB 씩 자른다. 이름 끝에 00, 01, ... 이 붙는다
split -b 1048576 -d git-20260123.tar backups_segments/git-20260123.tar/

# 조각마다 md5 와 크기를 본다. 이 값들을 매니페스트에 옮긴다
md5sum backups_segments/git-20260123.tar/*
stat -c '%n %s' backups_segments/git-20260123.tar/*

# 조각 하나에 한 줄씩, 이어 붙일 순서대로 적는다. 마지막 줄에는 쉼표가 없다. 파일 크기에 따라 조각 수가 달라진다
```edit /srv/lab/slo/manifest.json
+[
+  {"path": "/backups_segments/git-20260123.tar/00", "etag": "5bdcd9c6ad4ed885ddf6c4e454827403", "size_bytes": 1048576},
+  {"path": "/backups_segments/git-20260123.tar/01", "etag": "a09260bf9ff1ac73a28134939eaf7878", "size_bytes": 1048576},
+  {"path": "/backups_segments/git-20260123.tar/02", "etag": "a5a0dfdee6b0a286967303caa3d4253b", "size_bytes": 1048576},
+  {"path": "/backups_segments/git-20260123.tar/03", "etag": "5e12466d47f38b15f8c0b2ad35421974", "size_bytes": 1048576},
+  {"path": "/backups_segments/git-20260123.tar/04", "etag": "211126b2e8b061e0ea97bf9945af2d62", "size_bytes": 999720}
+]
```

python3 -m json.tool /srv/lab/slo/manifest.json

# 실제로는 세그먼트를 각각 PUT 한 뒤, 이 JSON 을 ?multipart-manifest=put 을 붙여 backups/파일이름 으로 PUT 한다. 프록시는 세그먼트마다 etag·크기를 대조하고 다르면 거부한다
# python-swiftclient 는 swift upload --use-slo -S 1048576 backups 파일이름 한 번으로 나누기·세그먼트 올리기·매니페스트까지 해 준다(세그먼트 컨테이너 기본 이름이 backups_segments)
# 매니페스트 순서가 곧 내려받을 때 이어 붙이는 순서다. 매니페스트를 지워도 세그먼트는 남으니 ?multipart-manifest=delete 로 함께 지운다''',
    4: EX + '''cat /srv/lab/expire/request.txt /srv/lab/expire/colleague_put.txt

# 한국 시각을 유닉스 시각으로 바꾼다. 한국 시각이라는 뜻으로 +09:00 을 붙인다
date -d '2027-11-28 12:00 +09:00' +%s
echo 'X-Delete-At: 1827370800' > /srv/lab/expire/headers.txt

# 동료의 요청이 도착한 시각(Date)에 X-Delete-After 의 초를 더한다
date -d 'Tue, 06 Jan 2026 03:40:28 GMT' +%s
echo $(( 1767670828 + 7819200 )) > /srv/lab/expire/colleague.txt

# 프록시는 X-Delete-After 를 받으면 요청 시각을 더해 X-Delete-At 으로 바꿔 저장한다. 그래서 재시도·지연된 요청은 그만큼 늦게 지워진다
# 정해진 날짜에 지워야 하면 X-Delete-At 을 쓴다. 시각이 지나면 객체는 바로 404 가 되고, 실제 파일은 object-expirer 가 돌 때 지운다''',
    5: EX + '''cat /srv/lab/policy/README /srv/lab/policy/stat.txt /etc/swift/swift.conf
head -2 /srv/lab/policy/object*.txt

# gold: 통째로 3 벌 복사한다(object.txt 의 replicas)
# silver: 통째로 2 벌 복사한다(object-1.txt 의 replicas)
# cold: 조각을 만드는 정책이다. 바이트 x (데이터 4 + 패리티 2) / 4
rm -f /srv/lab/policy/raw.txt
echo "gold $(( 725525349274 * 3 ))" >> /srv/lab/policy/raw.txt
echo "silver $(( 263365211531 * 2 ))" >> /srv/lab/policy/raw.txt
echo "cold $(( 552619127977 * (4 + 2) / 4 ))" >> /srv/lab/policy/raw.txt
cat /srv/lab/policy/raw.txt

# 새 정책 archive 의 레플리카 자리에는 조각 수(8 + 3 = 11)를 적는다
echo 'swift-ring-builder /etc/swift/object-3.builder create 11 11 2' > /srv/lab/policy/create.txt

# EC 링도 replicas 칸을 쓰지만 그 수는 조각 수(k+m)다. 링의 replicas 를 그대로 곱하면 EC 정책의 사용량을 k 배 부풀린다
# Swift 는 EC 정책의 링 replicas 가 (k+m) × ec_duplication_factor 와 정확히 같지 않으면 그 링을 읽지 않는다
# 4+2 는 원본의 1.5배로 조각 2개를 잃어도 읽을 수 있고, 3복제는 3배로 사본 2개를 잃어도 읽을 수 있다. 대신 EC 는 읽고 쓸 때 계산이 더 든다''',
}, no_run=[2])

if __name__ == '__main__':
    preview(b)
