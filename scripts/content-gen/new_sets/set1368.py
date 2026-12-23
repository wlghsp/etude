import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1368: 메시지 큐 단원 147(메시지 큐 기초) 쉬운 실습 — 퀴즈 66(RabbitMQ 입문: Exchange·Queue·Binding과 안정적 전달) 바로 뒤에 둔다.
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니".
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조": 66 에서 배운 exchange 타입(direct·fanout·topic), 바인딩, durable·persistent 를
#   rabbitmqctl 출력과 정의 파일로 손으로 따라가 본다. 단원 147 의 실습(1350·1203)은 Kafka·개념 위주라 RabbitMQ 라우팅을 손으로 해 보는 것이 없다.
# 샌드박스 linux: RabbitMQ 는 어느 샌드박스에도 없다. rabbitmqctl list_bindings·list_exchanges·list_queues 출력과 정의 파일(definitions.json)을
#   읽고 고치는 방식이다(1012·1205·1201 과 같은 방식). 생성·채점은 perl(JSON::PP 포함, 이미지 기본)로 한다.
#   값·이름·키는 실행마다 무작위이고 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 겹침 점검: 분야 전체 실습 제목과 new_sets·migrations 를 "list_bindings", "fanout", "direct", "unroutable", "mandatory", "delivery_mode",
#   "messages_persistent", "바인딩", "버려" 로 grep 했다.
#   - 1012(단원 149): 소비자 없는 큐, unacked 큐, topic 키 하나가 가는 큐들, 재시작하면 사라질 "큐"(durable=false), DLX 인자 넣기.
#     여기서는 그 다섯을 다시 묻지 않는다. topic 은 "어느 큐로 가나" 가 아니라 "어느 키가 아무 큐에도 못 가고 버려지나"(3번)와
#     "새 큐가 정해진 키만 받게 바인딩을 더하기"(4번)를 다루고, 지속성은 큐가 아니라 "메시지" 단위로 무엇이 사라지나(5번, messages_persistent)를 본다.
#   - 1205·1201(단원 149·151, 운영·장애): prefetch 상한, 정책, 길이 상한, TTL, shovel, 권한, 메모리 알람, 연결 누수, 쿼럼 큐. 겹치는 것 없음.
#   - 1053(Redis 큐), 1203(큐 대 로그 개념), Kafka 실습들: 같은 도구가 아니다. 시스템 설계 838 의 fanout 은 피드 배포 계산이라 다르다.
#   - direct 정확 일치(1번)와 fanout 이 키를 보지 않는 것(2번)은 66:3·4 퀴즈의 개념을 바인딩 출력으로 직접 따라가는 첫 실습이다.


def pl(src):
    return 'perl -e "$(echo ' + base64.b64encode(src.encode()).decode() + ' | base64 -d)"'


R = "/srv/rabbit"
PREP = f"rm -rf {R} /root/*.txt /var/tmp/.lab*; mkdir -p {R}"

LIB = r'''
use strict; use warnings;
sub rnd { int(rand($_[0])) }
sub shuffled { my @a = @_; for (my $i = $#a; $i > 0; $i--) { my $j = rnd($i + 1); @a[$i, $j] = @a[$j, $i] } @a }
sub w { my ($p, $t) = @_; open(my $f, '>', $p) or die "$p\n"; print $f $t; close $f }
sub m2 { my ($p, $w) = @_; return !@$w if !@$p; my ($h, @r) = @$p;
  if ($h eq '#') { for my $i (0 .. scalar @$w) { return 1 if m2(\@r, [@$w[$i .. $#$w]]) } return 0 }
  return 0 if !@$w; return 0 unless $h eq '*' || $h eq $w->[0]; m2(\@r, [@$w[1 .. $#$w]]) }
sub tmatch { my ($p, $k) = @_; m2([split /\./, $p, -1], [split /\./, $k, -1]) }
# rabbitmqctl list_bindings (기본 열). 기본 exchange(이름 없음) 바인딩이 먼저 나온다
sub bindings_txt { my ($queues, $rows) = @_;
  "Listing bindings for vhost /...\nsource_name\tsource_kind\tdestination_name\tdestination_kind\trouting_key\targuments\n"
  . join('', map { "\texchange\t$_\tqueue\t$_\t[]\n" } @$queues)
  . join('', map { "$_->[0]\texchange\t$_->[1]\tqueue\t$_->[2]\t[]\n" } @$rows) }
sub exchanges_txt { my ($mine) = @_;
  my @all = (['', 'direct'], ['amq.direct', 'direct'], ['amq.fanout', 'fanout'], ['amq.headers', 'headers'], ['amq.match', 'headers'],
             ['amq.rabbitmq.trace', 'topic'], ['amq.topic', 'topic'], @$mine);
  "Listing exchanges for vhost / ...\nname\ttype\n" . join('', map { "$_->[0]\t$_->[1]\n" } @all) }
sub uniq { my %s; grep { !$s{$_}++ } @_ }
'''

# ---------------------------------------------------------------- 1. direct: 키가 정확히 같은 바인딩만
GEN1 = LIB + r'''
my @ev = shuffled(qw(created paid cancelled shipped refunded));
my $k = $ev[0];
my @qs = shuffled(qw(billing mail stock report audit search point));
my @rows; my @ans;
# 정답 큐 1~2개
my $n = 1 + rnd(2);
for my $i (0 .. $n - 1) { push @rows, ['orders', $qs[$i], $k]; push @ans, $qs[$i] }
# 같은 큐가 다른 키로도 묶여 있을 수 있다
push @rows, ['orders', $qs[0], $ev[1]] if rnd(2);
# 비슷하지만 다른 키, 다른 exchange 의 같은 키
push @rows, ['orders', $qs[$n], "$k.kr"];
push @rows, ['orders', $qs[$n + 1], $ev[1]];
push @rows, ['orders', $qs[$n + 2], $ev[2]];
push @rows, ['orders.retry', $qs[$n + 3], $k];
push @rows, ['orders', $qs[$n + 4], "order.$k"];
@rows = sort { $a->[0] cmp $b->[0] || $a->[1] cmp $b->[1] } @rows;
my @used = uniq(sort map { $_->[1] } @rows);
w('/srv/rabbit/bindings.txt', bindings_txt(\@used, \@rows));
w('/srv/rabbit/exchanges.txt', exchanges_txt([['orders', 'direct'], ['orders.retry', 'direct']]));
w('/srv/rabbit/publish.txt', "exchange=orders routing_key=$k\n");
w('/var/tmp/.lab_answer', join('', map { "$_\n" } sort @ans));
'''
S1 = PREP + "; " + pl(GEN1)

# ---------------------------------------------------------------- 2. fanout: 키를 보지 않는다
GEN2 = LIB + r'''
my $ex = ('notify', 'broadcast', 'cache.purge')[rnd(3)];
my @qs = shuffled(qw(sms.send push.send mail.send web.cache api.cache audit.log slack.alert));
my @keys = shuffled(qw(sms push mail urgent all));
my $k = $keys[0];
my $n = 3 + rnd(2);                              # 3개 이상: 키가 같은 줄·키가 빈 줄만 골라도 답이 되지 않는다
my @rows; my @ans;
for my $i (0 .. $n - 1) { push @rows, [$ex, $qs[$i], $i == 0 ? $k : ($i == 1 ? '' : $keys[$i])]; push @ans, $qs[$i] }
push @rows, [$ex, $qs[1], $keys[1]];             # 같은 큐가 두 번 묶여 있어도 한 번만 받는다(키는 보낸 키와 다르다)
push @rows, ['alerts', $qs[$n], $k];             # 다른 exchange(direct)의 같은 키
push @rows, ['alerts', $qs[$n + 1], $keys[1]];
push @rows, ['events', $qs[$n + 2], "$k.#"];     # topic
@rows = sort { $a->[0] cmp $b->[0] || $a->[1] cmp $b->[1] } @rows;
my @used = uniq(sort map { $_->[1] } @rows);
w('/srv/rabbit/bindings.txt', bindings_txt(\@used, \@rows));
w('/srv/rabbit/exchanges.txt', exchanges_txt([sort { $a->[0] cmp $b->[0] } ['alerts', 'direct'], ['events', 'topic'], [$ex, 'fanout']]));
w('/srv/rabbit/publish.txt', "exchange=$ex routing_key=$k\n");
w('/var/tmp/.lab_answer', join('', map { "$_\n" } sort @ans));
'''
S2 = PREP + "; " + pl(GEN2)

# ---------------------------------------------------------------- 3. topic: 아무 큐에도 못 가고 버려지는 키
GEN3 = LIB + r'''
my @A = shuffled(qw(order payment user stock coupon));
my @B = shuffled(qw(created paid deleted failed updated));
my @C = qw(kr us jp);
my @pat = (["$A[0].*", 'q.' . $A[0]], ["*.$B[0]", 'q.' . $B[0]], ["$A[1].#", 'q.' . $A[1] . '-all'], ['#.error', 'q.error'], ["$A[2].*.$B[1]", 'q.' . $A[2] . '-' . $B[1]]);
my (@keys, @drop, @ok);
for my $try (1 .. 2000) {
  my @w = ($A[rnd(5)]);
  my $f = rnd(5);
  push @w, $B[rnd(5)] if $f >= 1;
  push @w, ($f == 2 ? $C[rnd(3)] : $f == 3 ? 'error' : $f == 4 ? $B[rnd(5)] : ()) if $f >= 2;
  push @w, $C[rnd(3)] if $f == 4 && rnd(2);
  my $key = join '.', @w;
  next if grep { $_ eq $key } @keys;
  my $hit = grep { tmatch($_->[0], $key) } @pat;
  if ($hit) { next if @ok >= 6; push @ok, $key } else { next if @drop >= 3; push @drop, $key }
  push @keys, $key;
  last if @ok >= 6 && @drop >= 3;
}
die "gen\n" unless @drop == 3 && @ok == 6;
my @rows = sort { $a->[1] cmp $b->[1] } map { ['events', $_->[1], $_->[0]] } @pat;
my @used = uniq(sort map { $_->[1] } @rows);
w('/srv/rabbit/bindings.txt', bindings_txt(\@used, \@rows));
w('/srv/rabbit/exchanges.txt', exchanges_txt([['events', 'topic']]));
my $t = 0; my $log = '';
for my $key (shuffled(@keys)) { $t += 1 + rnd(40); $log .= sprintf("2026-12-15T10:%02d:%02d+09:00 published exchange=events routing_key=%s\n", int($t / 60) % 60, $t % 60, $key) }
w('/srv/rabbit/publish.log', $log);
w('/var/tmp/.lab_answer', join('', map { "$_\n" } sort @drop));
'''
S3 = PREP + "; " + pl(GEN3)

# ---------------------------------------------------------------- 4. 새 큐가 정해진 키만 받게 바인딩 더하기
GEN4 = LIB + r'''
use JSON::PP;
my @A = shuffled(qw(order payment user stock coupon));
my @B = shuffled(qw(created paid deleted failed updated));
my $mode = rnd(2);   # 0: 앞 단어로 시작하는 모든 키, 1: 두 단어이고 둘째가 정해진 단어
my ($q, $rule, @pos, @neg);
if ($mode == 0) {
  my $p = $A[0]; $q = "audit.$p";
  $rule = "`$p.` 으로 시작하는 키라면 뒤에 단어가 몇 개든 모두 받는다(예: `$p.$B[0]`, `$p.card.$B[1]`, `$p.$B[2].kr.retry`). 다른 단어로 시작하는 키는 받지 않는다";
  @pos = ("$p.$B[0]", "$p.$B[1]", "$p.card.$B[2]", "$p.$B[3].kr", "$p.$B[0].kr.retry", "$p.x.y.z.w");
  @neg = ("$A[1].$B[0]", "$A[2].$p", "x.$p.$B[0]", "${p}s.$B[0]", "$A[1].$B[1].kr");
} else {
  my $s = $B[0]; $q = "audit.$s";
  $rule = "단어가 정확히 두 개이고 둘째 단어가 `$s` 인 키만 받는다(예: `$A[0].$s`, `$A[1].$s`). `$A[0].card.$s` 처럼 단어가 세 개 이상이면 받지 않는다";
  @pos = ("$A[0].$s", "$A[1].$s", "$A[2].$s", "$A[3].$s", "anything.$s");
  @neg = ("$A[0].$B[1]", "$A[0].card.$s", "$s", "$A[1].$s.kr", "$s.$A[0]", "a.b.$s");
}
my @qs = ('q.' . $A[0], 'q.' . $B[1], 'q.' . $A[1] . '-all', 'q.error');
my @bind = (['q.' . $A[0], "$A[0].*"], ['q.' . $B[1], "*.$B[1]"], ['q.' . $A[1] . '-all', "$A[1].#"], ['q.error', '#.error']);
my $j = "{\n  \"rabbit_version\": \"3.13.7\",\n  \"vhosts\": [{\"name\": \"/\"}],\n  \"exchanges\": [\n"
  . "    {\"name\": \"events\", \"vhost\": \"/\", \"type\": \"topic\", \"durable\": true, \"auto_delete\": false, \"internal\": false, \"arguments\": {}}\n  ],\n  \"queues\": [\n"
  . join(",\n", map { "    {\"name\": \"$_\", \"vhost\": \"/\", \"durable\": true, \"auto_delete\": false, \"arguments\": {}}" } (@qs, $q)) . "\n  ],\n"
  . "  \"bindings\": [\n"
  . join(",\n", map { "    {\"source\": \"events\", \"vhost\": \"/\", \"destination\": \"$_->[0]\", \"destination_type\": \"queue\", \"routing_key\": \"$_->[1]\", \"arguments\": {}}" } @bind)
  . "\n  ]\n}\n";
w('/srv/rabbit/definitions.json', $j);
my $d = decode_json($j); my $c = JSON::PP->new->canonical;
w('/var/tmp/.lab_q', "$q\n");
w('/var/tmp/.lab_rule', $c->encode({ pos => \@pos, neg => \@neg }));
w('/var/tmp/.lab_rest', $c->encode({ exchanges => $d->{exchanges}, queues => $d->{queues}, bindings => $d->{bindings} }));
w('/srv/rabbit/request.txt', "[요청] 감사(audit) 팀이 새 큐 $q 로 events exchange 의 메시지를 받으려 합니다.\n- 받을 메시지: $rule\n- 큐 $q 는 definitions.json 에 이미 있습니다. 바인딩만 없습니다.\n");
'''
S4 = PREP + "; " + pl(GEN4)

JSON_OK = pl(r'''use JSON::PP; local $/; open(my $f, '<', '/srv/rabbit/definitions.json') or exit 1; my $d = eval { decode_json(<$f>) }; exit(ref($d) eq 'HASH' ? 0 : 1);''')
C4_ROUTE = pl(r'''
use JSON::PP;
sub m2 { my ($p, $w) = @_; return !@$w if !@$p; my ($h, @r) = @$p;
  if ($h eq '#') { for my $i (0 .. scalar @$w) { return 1 if m2(\@r, [@$w[$i .. $#$w]]) } return 0 }
  return 0 if !@$w; return 0 unless $h eq '*' || $h eq $w->[0]; m2(\@r, [@$w[1 .. $#$w]]) }
sub slurp { local $/; open(my $f, '<', $_[0]) or exit 1; <$f> }
my $q = slurp('/var/tmp/.lab_q'); $q =~ s/\s+//g; exit 1 unless length $q;
my $rule = decode_json(slurp('/var/tmp/.lab_rule'));
my $d = eval { decode_json(slurp('/srv/rabbit/definitions.json')) } or exit 1;
my @b = grep { ref($_) eq 'HASH' && ($_->{destination} // '') eq $q } @{ $d->{bindings} || [] };
exit 1 unless @b;
for (@b) { exit 1 unless ($_->{source} // '') eq 'events' && ($_->{destination_type} // '') eq 'queue' && ($_->{vhost} // '') eq '/' && defined $_->{routing_key} }
my $hit = sub { my $k = shift; scalar grep { m2([split /\./, $_->{routing_key}, -1], [split /\./, $k, -1]) } @b };
for (@{ $rule->{pos} }) { exit 1 unless $hit->($_) }
for (@{ $rule->{neg} }) { exit 1 if $hit->($_) }
exit 0;
''')
C4_REST = pl(r'''
use JSON::PP;
sub slurp { local $/; open(my $f, '<', $_[0]) or exit 1; <$f> }
my $q = slurp('/var/tmp/.lab_q'); $q =~ s/\s+//g;
my $d = eval { decode_json(slurp('/srv/rabbit/definitions.json')) } or exit 1;
my $c = JSON::PP->new->canonical;
my $now = $c->encode({ exchanges => $d->{exchanges}, queues => $d->{queues},
  bindings => [grep { !(ref($_) eq 'HASH' && ($_->{destination} // '') eq $q) } @{ $d->{bindings} || [] }] });
exit($now eq slurp('/var/tmp/.lab_rest') ? 0 : 1);
''')

# ---------------------------------------------------------------- 5. 재시작하면 메시지를 잃는 큐
GEN5 = LIB + r'''
my @qs = shuffled(qw(order.created payment.done mail.send report.build audit.log sms.send cache.purge search.index));
my @kind = shuffled('safe', 'safe', 'empty', 'mixed', 'transient', (('mixed', 'transient', 'safe')[rnd(3)]), (('safe', 'mixed')[rnd(2)]));
my $out = "Timeout: 60.0 seconds ...\nListing queues for vhost / ...\nname\tdurable\tmessages\tmessages_persistent\n"; my @ans;
for my $i (0 .. $#kind) {
  my ($k, $q) = ($kind[$i], $qs[$i]); my $m = 20 + rnd(3000);
  my ($d, $p) = $k eq 'safe' ? ('true', $m) : $k eq 'empty' ? ('true', 0) : $k eq 'mixed' ? ('true', int($m * (0.2 + rand(0.6)))) : ('false', 0);
  $m = 0 if $k eq 'empty';
  $out .= "$q\t$d\t$m\t$p\n";
  push @ans, $q if $k eq 'mixed' || $k eq 'transient';
}
w('/srv/rabbit/queues.txt', $out);
w('/var/tmp/.lab_answer', join('', map { "$_\n" } sort @ans));
'''
S5 = PREP + "; " + pl(GEN5)


def same_sorted(f):
    return (f'[ -s /var/tmp/.lab_answer ] && [ -s {f} ] && '
            f'[ "$(tr -s " \\t" "\\n\\n" < {f} | grep . | sort -u | tr "\\n" " ")" = "$(sort /var/tmp/.lab_answer | tr "\\n" " ")" ]')


b = SetBuilder(1368, 'RabbitMQ 라우팅 손으로 따라가기: direct 정확 일치, 키를 보지 않는 fanout, 버려지는 topic 키, 바인딩 더하기, 재시작에 잃는 메시지',
               '앞 퀴즈에서 본 Exchange 타입·Binding·durable·persistent 를 rabbitmqctl 출력과 정의 파일로 직접 따라가 봅니다. '
               '메시지 하나가 어느 큐에 들어가는지, 어느 키가 아무 큐에도 못 가고 버려지는지 가려내고, 새 큐에 바인딩을 더하고, 브로커를 재시작하면 어떤 메시지를 잃는지 찾습니다.',
               'linux', '메시지 큐', 147, 111, '🐰',
               [{"title": "RabbitMQ: Exchanges", "url": "https://www.rabbitmq.com/docs/exchanges"},
                {"title": "RabbitMQ 튜토리얼: Routing(direct)", "url": "https://www.rabbitmq.com/tutorials/tutorial-four-python"},
                {"title": "RabbitMQ 튜토리얼: Topics", "url": "https://www.rabbitmq.com/tutorials/tutorial-five-python"},
                {"title": "RabbitMQ: Queues(Durability)", "url": "https://www.rabbitmq.com/docs/queues#durability"},
                {"title": "RabbitMQ: Definitions(export·import)", "url": "https://www.rabbitmq.com/docs/definitions"}], 1368)
b.use_case = '메시지가 엉뚱한 큐로 가거나 아무 데도 안 갈 때 바인딩을 따라가 원인을 찾고, 새 큐를 붙이거나 재시작 전에 잃을 메시지를 확인할 때 써요.'

NOTE = '이 연습 서버에는 RabbitMQ 가 없어서, 실제 서버에서 받은 출력을 파일로 두었습니다.'
BIND_NOTE = (f'`{R}/bindings.txt` 는 `rabbitmqctl list_bindings` 출력이고 칸은 탭으로 나뉩니다. `source_name` 이 비어 있는 줄은 기본 exchange(이름 없는 direct)의 바인딩으로, '
             '모든 큐가 자기 이름을 키로 자동으로 묶여 있습니다. `{R}/exchanges.txt` 는 `rabbitmqctl list_exchanges name type` 출력입니다.').replace('{R}', R)

# 1
b.nt('direct exchange 에서 메시지를 받는 큐',
     f'{NOTE} {BIND_NOTE}\n\n`{R}/publish.txt` 에 적힌 exchange 와 라우팅 키로 메시지 하나를 보냈습니다. 이 메시지를 받는 큐 이름을 한 줄에 하나씩 `/root/direct.txt` 에 적으세요.',
     '먼저 그 exchange 의 타입을 확인하세요. direct 는 바인딩 키와 라우팅 키를 글자 그대로 비교합니다. 다른 exchange 의 바인딩은 상관이 없습니다.',
     f"cat {R}/publish.txt; grep -P '^orders\\t' {R}/exchanges.txt\n"
     f"k=$(sed -n 's/.*routing_key=//p' {R}/publish.txt)\n"
     f"awk -F'\\t' -v k=\"$k\" '$1 == \"orders\" && $5 == k {{print $3}}' {R}/bindings.txt | sort -u > /root/direct.txt\ncat /root/direct.txt\n\n"
     "# direct 는 정확히 같은 키만 맞다. created.kr 이나 order.created 는 created 와 다른 키다\n"
     "# 같은 키로 여러 큐를 묶으면 각 큐가 한 부씩 받는다(direct 로도 여러 곳에 나눠 줄 수 있다)",
     S1,
     [chk('적은 큐 목록이 맞다', same_sorted('/root/direct.txt'))])

# 2
b.nt('라우팅 키를 보지 않는 exchange',
     f'{NOTE} {BIND_NOTE}\n\n`{R}/publish.txt` 에 적힌 exchange 와 라우팅 키로 메시지 하나를 보냈습니다. 이 메시지를 받는 큐 이름을 한 줄에 하나씩 `/root/fanout.txt` 에 적으세요. '
     '같은 큐는 한 번만 적습니다.',
     '바인딩 줄의 키부터 보기 전에, 메시지를 보낸 exchange 가 어떤 타입인지 먼저 확인해 보세요. 그 타입이 키를 쓰는지가 답을 가릅니다.',
     f"cat {R}/publish.txt\nex=$(sed -n 's/^exchange=\\([^ ]*\\) .*/\\1/p' {R}/publish.txt); echo $ex\n"
     f"awk -F'\\t' -v e=\"$ex\" '$1 == e' {R}/exchanges.txt        # 타입이 fanout\n"
     f"awk -F'\\t' -v e=\"$ex\" '$1 == e {{print $3}}' {R}/bindings.txt | sort -u > /root/fanout.txt\ncat /root/fanout.txt\n\n"
     "# fanout 은 라우팅 키와 바인딩 키를 보지 않고 묶인 모든 큐에 한 부씩 보낸다. 바인딩에 적힌 키는 무시된다\n"
     "# 한 큐가 같은 exchange 에 바인딩이 여러 개 있어도 메시지는 그 큐에 한 번만 들어간다",
     S2,
     [chk('적은 큐 목록이 맞다', same_sorted('/root/fanout.txt'))])

# 3
b.nt('아무 큐에도 가지 못하고 버려지는 topic 키',
     f'{NOTE} {BIND_NOTE}\n\n`events` 는 topic exchange 입니다. `{R}/publish.log` 는 생산자가 `events` 로 보낸 메시지의 라우팅 키 기록입니다. '
     '맞는 바인딩이 하나도 없는 메시지는 큐에 들어가지 못하고 버려집니다(생산자가 따로 설정하지 않았다면 오류도 나지 않습니다).\n\n'
     '**버려진** 라우팅 키를 한 줄에 하나씩 `/root/unroutable.txt` 에 적으세요.\n\n'
     'topic 의 바인딩 키는 점(`.`)으로 나눈 단어 단위로 비교합니다. `*` 는 정확히 한 단어, `#` 는 0개 이상의 단어와 맞습니다.',
     '키를 하나씩 바인딩 키 다섯 개와 단어 단위로 맞춰 보세요. 단어 수를 먼저 세면 `*` 가 든 패턴은 빨리 걸러집니다.',
     f"awk -F'\\t' '$1 == \"events\" {{print $5, \"->\", $3}}' {R}/bindings.txt\n"
     f"sed 's/.*routing_key=//' {R}/publish.log | sort -u > /root/keys.txt\n"
     "# 바인딩 키를 정규식으로 바꿔 맞춰 본다: 점은 글자 그대로, * 는 점 없는 한 단어, 맨 앞 #. 과 맨 뒤 .# 는 '있어도 없어도 되는 단어들'\n"
     "awk -F'\\t' '$1 == \"events\" {print $5}' /srv/rabbit/bindings.txt | sed -e 's/\\./\\\\./g' -e 's/\\*/[^.]+/g' -e 's/^#\\\\\\./(.*\\\\.)?/' -e 's/\\\\\\.#$/(\\\\..*)?/' -e 's/^/^/' -e 's/$/$/' > /root/re.txt\n"
     "cat /root/re.txt\n"
     "grep -v -E -f /root/re.txt /root/keys.txt > /root/unroutable.txt\ncat /root/unroutable.txt\n\n"
     "# 위 정규식 변환은 이 문제의 패턴(# 가 맨 앞이나 맨 뒤에 하나)에 맞춘 것이다. 손으로 하나씩 따져도 된다\n"
     "# 실제로 버려지는 메시지를 막으려면 alternate-exchange 로 따로 받거나, mandatory 플래그로 생산자에게 돌려받는다",
     S3,
     [chk('적은 키 목록이 맞다', same_sorted('/root/unroutable.txt'))])

# 4
b.nt('새 큐가 요청한 키만 받게 바인딩 더하기',
     f'`{R}/request.txt` 의 요청대로, `{R}/definitions.json`(브로커 정의를 내보낸 파일, 고친 뒤 `rabbitmqctl import_definitions` 로 다시 넣습니다)에 바인딩을 더하세요.\n\n'
     '- `bindings` 배열에 `events` exchange 에서 새 큐로 가는 바인딩을 넣는다(`source`, `vhost`, `destination`, `destination_type`, `routing_key`, `arguments` 는 기존 바인딩과 같은 꼴로)\n'
     '- 요청에 맞는 키는 모두 받고, 맞지 않는 키는 하나도 받지 않아야 한다. 바인딩 키는 `*`(한 단어)와 `#`(0개 이상의 단어)로 만든다\n'
     '- 다른 바인딩·큐·exchange 는 그대로 둔다. JSON 형식이 깨지면 안 된다(객체 사이 쉼표에 주의)',
     '요청의 예와 "받지 않는다" 조건을 함께 보고, 한 단어와 여러 단어 가운데 어느 쪽이 필요한지 정하세요. 고친 뒤 JSON 이 맞는지는 `perl -MJSON::PP -e \'local $/; decode_json(<>)\' 파일` 이 오류 없이 끝나는지로 봅니다.',
     f"cat {R}/request.txt; grep -n bindings -A6 {R}/definitions.json\n"
     "q=$(sed -n '1s/.*새 큐 \\([^ ]*\\) 로.*/\\1/p' /srv/rabbit/request.txt); echo $q\n"
     "# '뒤에 단어가 몇 개든' 이면 앞단어.#, '단어가 정확히 두 개이고 둘째가 정해진 단어' 면 *.둘째단어\n"
     "if grep -q '몇 개든' /srv/rabbit/request.txt; then key=\"${q#audit.}.#\"; else key=\"*.${q#audit.}\"; fi; echo $key\n"
     f"sed -i \"s|^  \\\"bindings\\\": \\[\\$|  \\\"bindings\\\": [\\n    {{\\\"source\\\": \\\"events\\\", \\\"vhost\\\": \\\"/\\\", \\\"destination\\\": \\\"$q\\\", \\\"destination_type\\\": \\\"queue\\\", \\\"routing_key\\\": \\\"$key\\\", \\\"arguments\\\": {{}}}},|\" {R}/definitions.json\n"
     f"perl -MJSON::PP -e 'local $/; decode_json(<>); print \"JSON OK\\n\"' {R}/definitions.json\ngrep -n \"$q\" {R}/definitions.json\n\n"
     "# order.# 는 order.created 도 order.card.paid.kr 도 받는다. order.* 는 order.created 만 받는다\n"
     "# *.paid 는 단어가 정확히 두 개인 키만 받는다. 단어 수에 상관없이 끝이 paid 인 키를 받으려면 #.paid 를 쓴다",
     S4,
     [chk('JSON 형식이 맞다', JSON_OK),
      chk('새 큐가 요청한 키만 받는다', C4_ROUTE),
      chk('다른 바인딩·큐·exchange 는 그대로다', C4_REST)])

# 5
b.nt('브로커를 재시작하면 메시지를 잃는 큐',
     f'{NOTE} RabbitMQ 노드를 재시작할 예정입니다. `{R}/queues.txt` 는 `rabbitmqctl list_queues name durable messages messages_persistent` 출력입니다(모두 classic 큐).\n\n'
     '- `durable` 이 `false` 인 큐는 재시작하면 큐째 사라지고, 안의 메시지도 모두 사라집니다\n'
     '- `durable` 큐라도 디스크에 남는 것은 persistent(`delivery_mode=2`)로 보낸 메시지뿐입니다. `messages_persistent` 가 그 수입니다\n\n'
     '재시작하면 **메시지를 하나라도 잃는** 큐 이름을 한 줄에 하나씩 `/root/lose.txt` 에 적으세요.',
     '큐마다 "재시작 뒤 남는 메시지 수" 를 먼저 생각해 보고, 지금 메시지 수와 비교해 보세요. 맨 위 두 줄은 안내 문구입니다.',
     f"cat {R}/queues.txt\n"
     f"awk -F'\\t' 'NR > 3 {{ keep = ($2 == \"true\") ? $4 : 0; if ($3 > keep) print $1 }}' {R}/queues.txt > /root/lose.txt\ncat /root/lose.txt\n\n"
     "# 큐만 durable 이고 메시지를 persistent 로 보내지 않으면 재시작 때 메시지를 잃는다. 둘 다 맞춰야 한다(퀴즈 66)\n"
     "# 메시지가 없는 큐는 잃을 것이 없다. 재시작 전에는 non-durable 큐를 비우거나, 생산자가 delivery_mode=2 로 보내는지 확인한다",
     S5,
     [chk('적은 큐 목록이 맞다', same_sorted('/root/lose.txt'))])

b.choice('exchange 이름을 비우고 보낸 메시지',
         '생산자가 exchange 이름을 빈 문자열(`""`)로 두고 라우팅 키 `mail.send` 로 메시지를 보냈습니다. 이 메시지는 어디로 갈까요?',
         '`list_bindings` 에서 `source_name` 이 비어 있던 줄들을 떠올려 보세요.',
         ['이름이 `mail.send` 인 큐로 간다', '모든 큐에 한 부씩 복사되어 간다', '`mail.*` 로 바인딩된 큐로 간다', 'exchange 가 없어 오류로 거절된다'], 0,
         '이름이 빈 exchange 는 기본 exchange(direct)이고, 모든 큐가 **자기 이름**을 키로 자동으로 묶여 있습니다. 그래서 라우팅 키가 큐 이름과 같으면 그 큐로 갑니다. '
         '그런 큐가 없으면 맞는 바인딩이 없어 메시지는 버려집니다. 모든 큐로 보내는 것은 fanout 이고, `mail.*` 같은 패턴은 topic 에서만 쓰입니다.')

b.fill('버려질 메시지를 생산자에게 돌려받기',
       '맞는 바인딩이 없어 큐에 들어가지 못한 메시지를 조용히 버리지 않고 생산자에게 돌려받으려 합니다(pika). '
       '`basic_publish` 에는 메시지마다 붙이는 발행 옵션이 있고, 그 가운데 하나를 켜면 브로커가 어느 큐에도 넣지 못한 메시지를 생산자에게 돌려보냅니다. 빈칸을 고르세요.',
       '발행할 때 "반드시 어느 큐엔가 들어가야 한다" 는 뜻의 플래그입니다.',
       "channel.basic_publish(exchange='events', routing_key=key, body=msg, {0}=True)",
       ['mandatory', 'durable', 'exclusive', 'auto_delete'], [0],
       '`mandatory=True` 로 보내면 어느 큐에도 가지 못한 메시지를 브로커가 `basic.return` 으로 생산자에게 돌려보냅니다(생산자가 그 반환을 받아 처리해야 합니다). '
       '`durable`·`exclusive`·`auto_delete` 는 큐나 exchange 를 선언할 때 쓰는 속성이지 발행 옵션이 아닙니다. 생산자 코드를 바꾸지 않고 받으려면 exchange 에 alternate-exchange 를 걸어 따로 모읍니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/rabbit/publish.txt

# source 가 orders 이고 routing_key 칸이 정확히 refunded 인 줄의 큐를 찾는다
head -3 /srv/rabbit/bindings.txt; grep '^orders' /srv/rabbit/bindings.txt

cat > /root/direct.txt <<'EOF'
point
stock
EOF

# direct 는 정확히 같은 키만 맞다. created.kr 이나 order.created 는 created 와 다른 키다
# 같은 키로 여러 큐를 묶으면 각 큐가 한 부씩 받는다(direct 로도 여러 곳에 나눠 줄 수 있다)''',
    2: EX + '''cat /srv/rabbit/publish.txt

# 이 exchange 는 fanout 이다. 키는 보지 않고 묶인 큐를 모두 적는다(같은 큐는 한 번만)
grep '^broadcast' /srv/rabbit/exchanges.txt
grep '^broadcast' /srv/rabbit/bindings.txt

cat > /root/fanout.txt <<'EOF'
audit.log
mail.send
sms.send
web.cache
EOF

# fanout 은 라우팅 키와 바인딩 키를 보지 않고 묶인 모든 큐에 한 부씩 보낸다. 바인딩에 적힌 키는 무시된다
# 한 큐가 같은 exchange 에 바인딩이 여러 개 있어도 메시지는 그 큐에 한 번만 들어간다''',
    3: EX + '''# events 의 바인딩 키를 본다
grep '^events' /srv/rabbit/bindings.txt

# 보낸 키를 한 번씩만 본다
grep -o 'routing_key=.*' /srv/rabbit/publish.log | sort -u

# 키마다 맞는 바인딩이 있는지 따진다. * 는 꼭 한 단어, # 는 단어가 없어도 맞는다. 하나도 안 맞는 키만 적는다

cat > /root/unroutable.txt <<'EOF'
order
order.failed.deleted
order.paid.us
EOF

# 실제로 버려지는 메시지를 막으려면 alternate-exchange 로 따로 받거나, mandatory 플래그로 생산자에게 돌려받는다''',
    4: EX + '''cat /srv/rabbit/request.txt

# 뒤에 단어가 몇 개든 받으려면 '앞단어.#', 단어가 정확히 두 개면 '*.뒷단어' 다. 여기서는 *.created
```edit /srv/rabbit/definitions.json
   "bindings": [
+    {"source": "events", "vhost": "/", "destination": "audit.created", "destination_type": "queue", "routing_key": "*.created", "arguments": {}},
```

# 형식이 깨지지 않았는지 본다
python3 -m json.tool /srv/rabbit/definitions.json

# order.# 는 order.created 도 order.card.paid.kr 도 받는다. order.* 는 order.created 만 받는다
# *.paid 는 단어가 정확히 두 개인 키만 받는다. 단어 수에 상관없이 끝이 paid 인 키를 받으려면 #.paid 를 쓴다''',
    5: EX + '''# durable 이 false 면 messages 가 1 이상일 때 잃는다. true 면 messages 가 messages_persistent 보다 많을 때 잃는다
cat /srv/rabbit/queues.txt

cat > /root/lose.txt <<'EOF'
search.index
mail.send
EOF

# 큐만 durable 이고 메시지를 persistent 로 보내지 않으면 재시작 때 메시지를 잃는다. 둘 다 맞춰야 한다(퀴즈 66)
# 메시지가 없는 큐는 잃을 것이 없다. 재시작 전에는 non-durable 큐를 비우거나, 생산자가 delivery_mode=2 로 보내는지 확인한다'''
})

if __name__ == '__main__':
    preview(b)
