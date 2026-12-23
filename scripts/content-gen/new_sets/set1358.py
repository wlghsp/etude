import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1358: OpenStack 단원 39 쉬운 실습 — 퀴즈 359(Cinder 기초)·386(Cinder 심화: 멀티어태치, 마이그레이션, 백업 전체·증분·force) 뒤, 618(Ceph 연계) 앞에 둔다.
#   실습 5개 + 퀴즈 2개(choice·fill), is_advanced=0.
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니". 규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조".
# 주제: 퀴즈 359·386 에서 배운 Cinder 개념을 현장 출력 사본에서 grep·awk·sed 로 읽고 결정한다.
#   1) volume show 의 attachments 에서 한 서버에 붙은 볼륨과 장치 찾기(server list 로 이름→ID, 멀티어태치 볼륨은 연결이 둘)
#   2) backup show 의 volume_id·created_at·is_incremental 로 증분 백업 하나가 기대는 백업 사슬을 전체 백업부터 적기
#      (API 의 백업 상세에는 부모 ID 가 없다. cinder/api/views/backups.py detail() 확인 2026-12-16. 부모는 같은 볼륨의 가장 최근 available 백업(data_timestamp 기준):
#       cinder/db/sqlalchemy/api.py backup_get_parent_for_incremental. 다른 볼륨의 백업·중간의 새 전체 백업이 함정)
#   3) volume type show 의 properties 에서 multiattach='<is> True' 인 타입 고르기(<is> False·설명에만 적힌 것은 아님)
#   4) 관리자 volume show 의 os-vol-mig-status-attr:migstat 로 마이그레이션이 끝난 것과 다시 요청할 것 가리기
#   5) volume list 의 Status 로 백업 명령을 쓰되 in-use 에만 --force, error 볼륨은 빼기
# 겹침 점검(2026-12-16): OpenStack 분야 실습 문제 제목 전체(단원 36~41), new_sets·migrations 를 grep —
#   "volume backup"(퀴즈 359·386·362 뿐), multiattach·멀티어태치(퀴즈 386 뿐), migration_status·migstat·is_incremental·has_dependent_backups·"volume type show" 없음,
#   attachments(1073 은 Swift 아닌 웹 첨부 파일). 586:1~3(volume list 에서 error 볼륨, 스냅샷 때문에 안 지워지는 볼륨)과는 상황이 다르다:
#   여기서 volume list 는 백업 명령의 --force 판단에만 쓴다. 618(Ceph 풀·RBD)과 608(서버 마이그레이션)과도 겹치지 않는다.
# 샌드박스 linux(etude-linux): OpenStack·Cinder 가 없어 586·618 처럼 현장 출력 사본(/srv/cinder)을 읽는다. setup·채점은 perl(JSON::PP), 풀이는 grep·awk·sed.
#   출력 모양은 문서·경험 기준이며 실제 클라우드에서 확인하지 않았다(특히 attachments 의 키 순서, OSC 가 backup show 에 보이는 칸, migstat 값 이름).
#   그래서 글에서는 "현장에서 뽑아 둔 출력" 으로만 소개하고 버전별 차이를 단정하지 않는다.
# 기대값은 /var/tmp/.lab_cinder (위협 모델 안).

C = '/srv/cinder'


def pl(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | perl -"


GEN = r'''use strict; use warnings; use List::Util qw(shuffle max); use JSON::PP;
umask 022;
my $C = '/srv/cinder';
system("rm -rf $C /var/tmp/.lab_cinder /tmp/attached.txt /tmp/chain.txt /tmp/ma_type.txt /tmp/mig_done.txt /tmp/mig_retry.txt /tmp/backup.sh");
mkdir $C; mkdir "$C/$_" for qw(volumes backups types);
sub r { int(rand($_[0])) }
sub pick { $_[r(scalar @_)] }
sub uuid { my $h = join '', map { sprintf '%02x', r(256) } 1..16; join '-', substr($h,0,8), substr($h,8,4), '4'.substr($h,13,3), (qw(8 9 a b))[r(4)].substr($h,17,3), substr($h,20,12) }
sub tbl { my ($hdr, @rows) = @_;
  my @w = map { my $i = $_; max map { length $_->[$i] } ($hdr, @rows) } 0..$#$hdr;
  my $sep = '+' . join('+', map { '-' x ($_ + 2) } @w) . '+';
  my $ln = sub { my $r = shift; '| ' . join(' | ', map { sprintf '%-*s', $w[$_], $r->[$_] } 0..$#w) . ' |' };
  join("\n", $sep, $ln->($hdr), $sep, (map { $ln->($_) } @rows), $sep) . "\n" }
sub show { my %h = @_; tbl(['Field', 'Value'], map { [$_, $h{$_}] } sort keys %h) }
sub put { open my $f, '>', $_[0] or die; print $f $_[1]; close $f }
my $proj = join '', map { sprintf '%02x', r(256) } 1..16; my $user = join '', map { sprintf '%02x', r(256) } 1..16;
sub ts { my ($d, $h, $m) = @_; sprintf '2026-12-%02dT%02d:%02d:%02d.000000', $d, $h, $m, r(60) }

# 서버
my @sv = map { sprintf '%s-%02d', $_, 1 + r(20) } (shuffle qw(web app batch db ci file mon))[0..3];
my ($S, $T, $U, $W) = @sv;
my %sid = map { $_ => uuid() } @sv;
my $other = sprintf '%s-%02d', $S =~ s/-\d+$//r, 21 + r(9);   # 이름이 비슷한 다른 서버
$sid{$other} = uuid();
put("$C/server-list.txt", "\$ openstack server list -c ID -c Name -c Status\n" . tbl(['ID', 'Name', 'Status'], map { [$sid{$_}, $_, $_ eq $other ? 'SHUTOFF' : 'ACTIVE'] } shuffle(@sv, $other)));

# 볼륨 타입: 진짜 멀티어태치 하나, <is> False 하나, 설명에만 적힌 것 하나, 보통 하나
my @tn = shuffle qw(gold silver bronze platinum);
my %types = (
  $tn[0] => ["multiattach='<is> True', volume_backend_name='ceph-ssd'", 'None'],
  $tn[1] => ["multiattach='<is> False', volume_backend_name='ceph-ssd'", 'None'],
  $tn[2] => ["volume_backend_name='ceph-ssd'", "'for multiattach (not ready yet)'"],
  $tn[3] => ["volume_backend_name='lvm-hdd'", 'None']);
my $MA = $tn[0];
for my $t (keys %types) {
  my $desc = $types{$t}[1] eq 'None' ? 'None' : ($types{$t}[1] =~ s/'//gr);
  put("$C/types/$t.txt", "\$ openstack volume type show $t\n" . show(description => $desc, id => uuid(), is_public => 'True', name => $t, properties => $types{$t}[0], qos_specs_id => 'None'));
}

# 볼륨
my @vn = map { sprintf '%s-%02d', $_, 1 + r(30) } (shuffle qw(pg-data mysql-data es-data app-data logs minio-data redis-aof nfs-home kafka-data git-repo))[0..8];
my @V;
my %K = (ma => 0, s1 => 1, t1 => 2, u1 => 3, w1 => 4, av1 => 5, av2 => 6, av3 => 7, err => 8);
for my $i (0..8) { push @V, { name => $vn[$i], id => uuid(), size => pick(20, 50, 100, 200, 500), att => [], type => pick(@tn[1..3]) } }
$V[0]{type} = $MA;
my %dev;
sub attach { my ($v, $s) = @_; my $d = '/dev/vd' . chr(ord('b') + ($dev{$s}++ // 0)); push @{$v->{att}}, [$s, $d] }
my @sorder = shuffle(0, 1); attach($V[$sorder[$_] ? 1 : 0], $S) for 0..1;
# T 쪽 장치 이름은 S 와 다르게, attachments 에는 T 의 연결이 먼저 오게(첫 연결만 읽는 풀이를 막는다)
my @torder = $V[0]{att}[0][1] eq '/dev/vdb' ? (2, 0) : (0, 2); attach($V[$_], $T) for @torder;
@{$V[0]{att}} = reverse @{$V[0]{att}};
attach($V[3], $U); attach($V[4], $W);
$V[8]{status} = 'error';
for my $v (@V) { $v->{status} //= @{$v->{att}} ? 'in-use' : 'available' }

# 백업할 볼륨(5): error 하나, in-use 1~2, available 나머지
my @inuse = shuffle(1, 2, 4); my @avail = shuffle(5, 6, 7);
my $ni = 1 + r(2);
my @bt = (8, @inuse[0..$ni-1], @avail[0..(3-$ni)]);
my %isbt = map { $_ => 1 } @bt;
# 마이그레이션 요청(4): 백업 대상이 아닌 것 셋(멀티어태치 제외) + 백업 대상 하나(error 볼륨 제외)
my @rest = grep { !$isbt{$_} && $_ != 0 } 0..8;
my @st = shuffle('success', 'migrating', 'error');
my %mig; $mig{$rest[$_]} = $st[$_] for 0..2;
$mig{pick(grep { $_ != 8 } @bt)} = pick('success', 'error');
my $src = pick('stor01@lvm-hdd#hdd', 'stor03@lvm-hdd#hdd'); my $dst = 'stor02@ceph-ssd#ssd';
my $d0 = 1 + r(5);
for my $i (0..8) {
  my $v = $V[$i]; my $m = $mig{$i} // 'None';
  my $att = '[' . join(', ', map { "{'id': '$v->{id}', 'attachment_id': '" . uuid() . "', 'volume_id': '$v->{id}', 'server_id': '$sid{$_->[0]}', 'host_name': 'cmp-0" . (1 + r(6)) . "', 'device': '$_->[1]', 'attached_at': '" . ts($d0 + 2, 1 + r(9), r(60)) . "'}" } @{$v->{att}}) . ']';
  put("$C/volumes/$v->{name}.txt", "\$ openstack volume show $v->{name}\n" . show(
    attachments => $att, availability_zone => 'nova', bootable => 'false', consistencygroup_id => 'None', created_at => ts($d0, 1 + r(9), r(60)),
    description => 'None', encrypted => 'False', id => $v->{id}, multiattach => ($v->{type} eq $MA ? 'True' : 'False'), name => $v->{name},
    'os-vol-host-attr:host' => ($m eq 'success' ? $dst : $src), 'os-vol-mig-status-attr:migstat' => $m,
    'os-vol-mig-status-attr:name_id' => ($m eq 'success' ? uuid() : 'None'), 'os-vol-tenant-attr:tenant_id' => $proj,
    properties => '', replication_status => 'None', size => $v->{size}, snapshot_id => 'None', source_volid => 'None',
    status => $v->{status}, type => $v->{type}, updated_at => ts($d0 + 9, 1 + r(9), r(60)), user_id => $user));
}
my @vl;
for my $v (shuffle @V) {
  my @a = @{$v->{att}};
  push @vl, [$v->{id}, $v->{name}, $v->{status}, $v->{size}, @a ? "Attached to $a[0][0] on $a[0][1] " : ''];
  push @vl, ['', '', '', '', "Attached to $_->[0] on $_->[1] "] for @a[1..$#a];
}
put("$C/volume-list.txt", "\$ openstack volume list\n" . tbl(['ID', 'Name', 'Status', 'Size', 'Attached to'], @vl));

# 백업: u1 볼륨의 두 사슬(전체←증분←증분, 전체←증분←증분←증분), av1 볼륨의 사슬 하나. 날짜가 이름에 들어간다
my $db = $V[3]; my $ot = $V[5];
my @B;
my $day = 1;
sub bk { my ($v, $parent) = @_; my $b = { v => $v, id => uuid(), parent => $parent, day => $day, name => sprintf('%s-12%02d', $v->{name}, $day) }; $day += 1; push @B, $b; $b }
my $f1 = bk($db, undef); my $o1 = bk($ot, undef); my $i1 = bk($db, $f1); my $i2 = bk($db, $i1);
my $f2 = bk($db, undef); my $o2 = bk($ot, $o1); my $i3 = bk($db, $f2); my $i4 = bk($db, $i3); my $i5 = bk($db, $i4);
my $tg = pick($i3, $i4, $i5);   # 늘 새 전체 백업($f2) 뒤라 "같은 볼륨 앞의 것 전부" 는 틀린다
my @chain; for (my $b = $tg; $b; $b = $b->{parent}) { unshift @chain, $b->{name} }
my %haskid; $haskid{$_->{parent}{id}} = 1 for grep { $_->{parent} } @B;
for my $b (@B) {
  my $ct = ts($b->{day}, 2, 10 + r(40));   # 볼륨에서 바로 뜬 백업은 data_timestamp 가 created_at 과 같다
  put("$C/backups/$b->{name}.txt", "\$ openstack volume backup show $b->{name}\n" . show(
    availability_zone => 'None', container => 'volumebackups', created_at => $ct, data_timestamp => $ct,
    description => 'None', fail_reason => 'None', has_dependent_backups => ($haskid{$b->{id}} ? 'True' : 'False'), id => $b->{id},
    is_incremental => ($b->{parent} ? 'True' : 'False'), name => $b->{name}, object_count => 10 + r(90),
    size => $b->{v}{size}, snapshot_id => 'None', status => 'available', updated_at => ts($b->{day}, 3, r(60)), volume_id => $b->{v}{id}));
}

my @req = sort map { $V[$_]{name} } keys %mig;
put("$C/ticket.txt", "Cinder 운영 메모\n"
 . "- 출력 사본: $C/server-list.txt, $C/volume-list.txt, $C/volumes/(볼륨마다 관리자 계정의 volume show), $C/backups/(백업마다 backup show), $C/types/(볼륨 타입마다 type show)\n"
 . "1) 서버 $S: 다시 만들기 전에 이 서버에 붙어 있는 볼륨과 서버 안의 장치 이름을 적어 둔다\n"
 . "2) $db->{name} 볼륨을 백업 $tg->{name} 시점으로 복원하려 한다. 그 백업이 기대는 백업이 지워지지 않게 표시해 둔다\n"
 . "3) 웹 서버 두 대가 함께 붙여 쓸 볼륨을 만들 타입을 고른다\n"
 . "4) 어젯밤 백엔드 $dst 로 마이그레이션을 요청한 볼륨: " . join(', ', @req) . "\n"
 . "5) 오늘 백업할 볼륨: " . join(', ', map { $V[$_]{name} } shuffle @bt) . "\n"
 . "   --force 는 꼭 필요한 볼륨에만 쓴다(붙은 채로 뜬 백업은 충돌 일관성이라 따로 표시하려고). error 상태 볼륨은 백업하지 말고 따로 보고한다\n");

my %e;
$e{attached} = [sort map { my $v = $_; map { "$v->{name} $_->[1]" } grep { $_->[0] eq $S } @{$v->{att}} } @V];
$e{chain} = \@chain;
$e{ma} = $MA;
$e{done} = [sort map { $V[$_]{name} } grep { $mig{$_} eq 'success' } keys %mig];
$e{retry} = [sort map { $V[$_]{name} } grep { $mig{$_} eq 'error' } keys %mig];
$e{vols} = [map { $_->{name} } @V];
$e{bk} = { map { ($V[$_]{name} => ($V[$_]{status} eq 'in-use' ? 'force' : 'plain')) } grep { $_ != 8 } @bt };
open my $o, '>', '/var/tmp/.lab_cinder'; print $o encode_json(\%e); close $o;
'''

CK = r'''use strict; use warnings; use JSON::PP;
sub slurp { local $/; open my $f, '<', $_[0] or return undef; my $t = <$f>; close $f; $t }
my $s = decode_json(slurp('/var/tmp/.lab_cinder') // exit 1);
sub lines { my $t = slurp($_[0]) // return undef; grep { length } map { s/^\s+|\s+$//gr =~ s/\s+/ /gr } split /\n/, $t }
'''
C1 = CK + r'''my @g = lines('/tmp/attached.txt'); exit(@g && join("\n", sort @g) eq join("\n", @{$s->{attached}}) ? 0 : 1);'''
C2 = CK + r'''my @g = lines('/tmp/chain.txt'); exit(@g && join("\n", @g) eq join("\n", @{$s->{chain}}) ? 0 : 1);'''
C3 = CK + r'''my @g = lines('/tmp/ma_type.txt'); exit(@g == 1 && $g[0] eq $s->{ma} ? 0 : 1);'''
C4a = CK + r'''my @g = lines('/tmp/mig_done.txt'); exit(join("\n", sort @g) eq join("\n", @{$s->{done}}) ? 0 : 1);'''
C4b = CK + r'''my @g = lines('/tmp/mig_retry.txt'); exit(join("\n", sort @g) eq join("\n", @{$s->{retry}}) ? 0 : 1);'''
# 백업 명령: 주석·빈 줄은 빼고, 줄 끝 역슬래시는 이어 붙인다. 줄마다 openstack volume backup create 이고, 볼륨 이름(낱말)이 정확히 하나
C5 = CK + r'''my $t = slurp('/tmp/backup.sh') // exit 1; $t =~ s/\\\n//g;
my %vol = map { $_ => 1 } @{$s->{vols}}; my %got;
for my $l (split /\n/, $t) {
  $l =~ s/^\s+|\s+$//g; next if $l eq '' || $l =~ /^#/ || $l =~ /^set\s/;
  exit 1 unless $l =~ /^(sudo\s+)?openstack\s+(.*\s)?volume\s+backup\s+create(\s|$)/;
  my @tok = map { s/^['"]|['"]$//gr } split /\s+/, $l;
  my @v = grep { $vol{$_} } @tok; my %u = map { $_ => 1 } @v;
  exit 1 unless keys %u == 1; my ($n) = keys %u; exit 1 if $got{$n};
  $got{$n} = (grep { $_ eq '--force' } @tok) ? 'force' : 'plain';
}
exit(join(',', map { "$_=$got{$_}" } sort keys %got) eq join(',', map { "$_=$s->{bk}{$_}" } sort keys %{$s->{bk}}) ? 0 : 1);'''

SETUP = pl(GEN)

b = SetBuilder(1358, 'Cinder 출력 읽고 결정하기: 서버에 붙은 볼륨, 증분 백업 사슬, 멀티어태치 타입, 마이그레이션 결과, --force 가 필요한 백업',
               '앞 퀴즈에서 배운 Cinder 볼륨·백업·멀티어태치·마이그레이션을 현장에서 뽑아 둔 `openstack` 출력에서 직접 읽습니다. '
               'attachments 에서 서버에 붙은 볼륨을 찾고, 같은 볼륨의 백업을 시각 순으로 놓고 증분 백업의 사슬을 따라가고, 멀티어태치 타입을 고르고, 마이그레이션이 끝났는지 가리고, '
               '볼륨 상태를 보고 백업 명령에 --force 를 붙일지 정합니다. 샌드박스에는 OpenStack 이 없어 출력 사본을 grep·awk·sed 로 읽습니다.',
               'linux', 'OpenStack', 39, 0, '💾',
               [{"title": "Cinder: Back up and restore volumes and snapshots", "url": "https://docs.openstack.org/cinder/latest/admin/volume-backups.html"},
                {"title": "Cinder: Volume multi-attach", "url": "https://docs.openstack.org/cinder/latest/admin/volume-multiattach.html"},
                {"title": "Cinder: Migrate volumes", "url": "https://docs.openstack.org/cinder/latest/admin/volume-migration.html"},
                {"title": "python-openstackclient: volume", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/volume.html"}], 1358)
b.use_case = '서버를 다시 만들기 전에 붙은 디스크를 적어 두거나, 증분 백업을 지워도 되는지, 마이그레이션이 끝났는지, 붙은 볼륨을 어떻게 백업할지 출력만 보고 바로 판단할 수 있어요.'

INTRO = (f'`{C}/ticket.txt` 에 운영 메모가 있습니다. 샌드박스에는 OpenStack 이 없어서, 현장에서 뽑아 둔 `openstack` 출력을 `{C}/` 에 파일로 두었습니다'
         '(파일 첫 줄이 뽑은 명령입니다). 표는 `|` 로 칸이 나뉘어 있어 `grep` 으로 줄을 고르고 `awk -F\'|\'` 로 칸을 꺼내면 됩니다.\n\n')

# 1
b.nt('다시 만들 서버에 붙은 볼륨과 장치 적어 두기',
     INTRO + 'ticket 1번의 서버에 **붙어 있는 볼륨과 서버 안의 장치 이름**을 `볼륨이름 장치` 형식으로 한 줄씩 `/tmp/attached.txt` 에 저장하세요(예: `my-vol /dev/vdb`). '
     '여러 서버에 함께 붙은 볼륨도 있습니다.',
     '`volume show` 의 `attachments` 줄에는 연결마다 `{…}` 가 하나씩 있고, 그 안에 `server_id` 와 `device` 가 함께 들어 있습니다. 서버 이름이 아니라 ID 로 적혀 있으니 '
     '`server-list.txt` 에서 ID 부터 찾으세요(이름이 비슷한 서버가 있으니 이름 전체가 같은 줄). 연결이 둘인 줄은 `sed "s/}, {/}\\n{/g"` 처럼 연결마다 줄을 나누면 짝을 맞추기 쉽습니다.',
     r'''cd /srv/cinder; cat ticket.txt; cat server-list.txt
s=$(sed -n 's/^1) 서버 \([^:]*\):.*/\1/p' ticket.txt); echo "서버: $s"
sid=$(awk -F'|' -v n="$s" '{gsub(/ /, "", $3)} $3 == n {gsub(/ /, "", $2); print $2}' server-list.txt); echo "ID: $sid"
grep -l "$sid" volumes/*.txt
for f in $(grep -l "$sid" volumes/*.txt); do
  v=$(awk -F'|' '$2 ~ /^ name +$/ {gsub(/ /, "", $3); print $3}' $f)
  grep '^| attachments' $f | sed "s/}, {/}\n{/g" | grep "'server_id': '$sid'" | sed "s/.*'device': '\([^']*\)'.*/$v \1/"
done | sort > /tmp/attached.txt
cat /tmp/attached.txt

# attachments 의 연결 하나에는 server_id 와 device 가 함께 있다. 멀티어태치 볼륨은 서버마다 연결이 하나씩 있어서, 서버마다 장치 이름이 다를 수 있다
# 서버를 다시 만든 뒤 openstack server add volume 서버 볼륨 --device 로 붙여도 게스트가 꼭 그 이름을 쓰는 것은 아니니, 서버 안에서는 UUID·레이블로 마운트한다''',
     SETUP,
     [chk('적은 볼륨과 장치 목록이 맞다', pl(C1))])

# 2
b.nt('증분 백업 하나가 기대는 백업 사슬 찾기',
     INTRO + 'ticket 2번처럼 볼륨을 증분 백업 하나의 시점으로 복원하려 합니다. 증분 백업은 부모 백업에 기대므로, 그 백업으로 복원하려면 부모들이 남아 있어야 합니다. '
     '`backups/` 의 백업 상세(`backup show`)에는 부모 백업의 ID 가 나오지 않습니다. 대신 Cinder 는 증분 백업을 만들 때 **같은 볼륨**(`volume_id`)의 '
     '가장 최근 성공한 백업(`data_timestamp` 기준. 볼륨에서 바로 뜬 백업은 `created_at` 과 같습니다)을 부모로 삼습니다. 그래서 같은 볼륨의 백업을 시각 순으로 늘어놓고 '
     '목표 백업에서 거꾸로 올라가다 `is_incremental` 이 `False` 인 전체 백업에서 멈추면 사슬이 됩니다(여기 백업은 모두 `available` 입니다). '
     '`has_dependent_backups` 는 그 백업에 기대는 증분 백업이 있는지(`True`)를 보여 줍니다.\n\n'
     '전체 백업부터 ticket 의 백업까지, **사슬에 든 백업 이름을 차례로** 한 줄씩 `/tmp/chain.txt` 에 저장하세요.',
     '목표 백업의 `volume_id` 로 같은 볼륨의 백업 파일을 고르세요(`grep -l "^| volume_id  *| ID "`). 다른 볼륨의 백업이 사이사이 끼어 있습니다. '
     '`created_at` 순으로 정렬해 목표 백업까지 자른 뒤, 뒤에서부터 `is_incremental` 이 `False` 인 줄까지 모으면 됩니다. 그 사이에 새 전체 백업이 있을 수 있으니 날짜만 보고 앞의 것을 모두 넣으면 틀립니다. '
     '모은 이름을 거꾸로 뒤집는 것은 `tac` 입니다.',
     r'''cd /srv/cinder/backups; grep -H 'volume_id\|created_at\|is_incremental' *.txt
t=$(sed -n 's/^2) .* 백업 \([^ ]*\) 시점.*/\1/p' ../ticket.txt); echo "목표: $t"
val() { awk -F'|' -v k="$1" '{f=$2; gsub(/ /, "", f)} f == k {gsub(/ /, "", $3); print $3}' "$2"; }
vid=$(val volume_id $t.txt); tc=$(val created_at $t.txt); echo "볼륨 ID: $vid, 시각: $tc"
for f in $(grep -l "^| volume_id  *| $vid " *.txt); do
  echo "$(val created_at $f) $(val name $f) $(val is_incremental $f)"
done | sort | awk -v tc="$tc" '$1 <= tc' | tee /tmp/same_vol.txt
tac /tmp/same_vol.txt | awk '{print $2} $3 == "False" {exit}' | tac > /tmp/chain.txt
cat /tmp/chain.txt

# 증분 백업은 직전 백업(부모)과 달라진 부분만 담는다. 복원할 때는 Cinder 가 사슬을 따라가며 맞춰 주므로 명령은 openstack volume backup restore 백업 볼륨 하나지만, 부모가 없으면 복원할 수 없다
# 그래서 Cinder 는 has_dependent_backups 가 True 인 백업(자식이 있는 백업)을 지우지 않는다. 사슬을 지울 때는 가장 새 증분부터 지운다''',
     SETUP,
     [chk('사슬에 든 백업을 차례대로 적었다', pl(C2))])

# 3
b.nt('여러 서버에 붙일 볼륨의 타입 고르기',
     INTRO + 'ticket 3번처럼 볼륨 하나를 서버 두 대에 함께 붙이려 합니다. 멀티어태치 볼륨은 멀티어태치 볼륨 타입으로 만들어야 합니다. '
     '`types/` 의 타입 가운데 **멀티어태치 볼륨을 만들 수 있는 타입의 이름**을 `/tmp/ma_type.txt` 에 저장하세요.',
     '타입의 `properties` 칸(extra spec)을 보세요. 퀴즈 386 에서 본 값과 글자까지 같은지 확인합니다. 설명(description)에 적힌 말은 설정이 아닙니다.',
     r'''cd /srv/cinder/types; grep -H 'properties\|description' *.txt
grep -l "multiattach='<is> True'" *.txt
awk -F'|' '$2 ~ /^ name +$/ {gsub(/ /, "", $3); print $3}' $(grep -l "multiattach='<is> True'" *.txt) > /tmp/ma_type.txt
cat /tmp/ma_type.txt

# 멀티어태치는 볼륨 타입의 extra spec multiattach='<is> True' 로만 켠다. '<is> False' 이거나 없으면 보통 볼륨이다
# 만든 뒤에는 openstack volume create --type 타입 --size 크기 이름 으로 볼륨을 만들고, volume show 의 multiattach 가 True 인지 본다
# 서버 두 대가 함께 쓰려면 클러스터 파일시스템처럼 동시 쓰기를 다루는 방식이 필요하다. ext4·xfs 를 두 서버가 함께 마운트하면 깨진다''',
     SETUP,
     [chk('고른 타입이 맞다', pl(C3))])

# 4
b.nt('어젯밤 볼륨 마이그레이션이 끝났는지 가리기',
     INTRO + 'ticket 4번의 볼륨들은 어젯밤 다른 백엔드로 마이그레이션을 요청했습니다. 관리자 계정으로 뽑은 `volumes/` 의 `volume show` 에서 '
     '`os-vol-mig-status-attr:migstat` 줄이 마이그레이션 상태(migration_status)이고, `os-vol-host-attr:host` 가 지금 볼륨이 있는 백엔드입니다. '
     '상태는 `migrating`(옮기는 중), `success`(끝남), `error`(실패), `None`(진행 중인 것 없음) 가운데 하나입니다.\n\n'
     '- 요청한 볼륨 가운데 **마이그레이션이 끝난** 볼륨 이름을 한 줄씩 `/tmp/mig_done.txt` 에\n'
     '- **실패해서 다시 요청해야 할** 볼륨 이름을 한 줄씩 `/tmp/mig_retry.txt` 에 저장하세요(아직 옮기는 중인 것은 어느 쪽에도 넣지 않습니다)',
     'ticket 4번의 볼륨 이름마다 `volumes/이름.txt` 의 migstat 칸을 꺼내 보세요. 끝난 볼륨은 host 도 요청한 백엔드로 바뀌어 있습니다.',
     r'''cd /srv/cinder; sed -n 's/^4) .*: //p' ticket.txt | tr -d ',' > /tmp/req
grep -H 'migstat\|vol-host' $(for v in $(cat /tmp/req); do echo volumes/$v.txt; done)
: > /tmp/mig_done.txt; : > /tmp/mig_retry.txt
for v in $(cat /tmp/req); do
  m=$(awk -F'|' '$2 ~ /migstat/ {gsub(/ /, "", $3); print $3}' volumes/$v.txt)
  [ "$m" = success ] && echo $v >> /tmp/mig_done.txt
  [ "$m" = error ] && echo $v >> /tmp/mig_retry.txt
done
cat /tmp/mig_done.txt; echo ---; cat /tmp/mig_retry.txt

# 실패한 볼륨은 원래 백엔드에 그대로 남는다(host 가 바뀌지 않음). 원인은 cinder-volume 로그에서 보고 고친 뒤 다시 요청한다
# 끝난 볼륨은 os-vol-mig-status-attr:name_id 에 백엔드에서 쓰는 새 이름의 바탕 ID 가 들어간다. 볼륨 ID 자체는 바뀌지 않아 서버의 연결은 그대로다
# 다시 요청할 때는 관리자가 openstack volume migrate --host 목적지백엔드 볼륨 을 쓴다''',
     SETUP,
     [chk('끝난 볼륨 목록이 맞다', pl(C4a)),
      chk('다시 요청할 볼륨 목록이 맞다', pl(C4b))])

# 5
b.nt('오늘 백업할 볼륨에 맞는 백업 명령 쓰기',
     INTRO + 'ticket 5번의 볼륨들을 백업하는 명령을 `/tmp/backup.sh` 에 볼륨 하나에 한 줄씩 쓰세요(실행하지는 않습니다). 볼륨 상태는 `volume-list.txt` 에 있습니다.\n\n'
     '- 명령은 `openstack volume backup create [옵션] 볼륨이름` 입니다. `--name` 같은 다른 옵션은 붙여도 됩니다\n'
     '- 서버에 붙어 있는(`in-use`) 볼륨에만 `--force` 를 붙이고, `available` 볼륨에는 붙이지 않습니다\n'
     '- `error` 상태 볼륨은 백업하지 않습니다(줄을 쓰지 않음)',
     '`volume-list.txt` 에서 볼륨 이름 칸과 Status 칸을 함께 꺼내 보세요. 퀴즈 386 에서 force 없이 백업되는 상태가 무엇이었는지 떠올리면 됩니다.',
     r'''cd /srv/cinder; cat volume-list.txt; grep '^5)' ticket.txt
for v in $(sed -n 's/^5) .*: //p' ticket.txt | tr -d ','); do
  st=$(awk -F'|' -v n=$v '{gsub(/ /, "", $3); gsub(/ /, "", $4)} $3 == n {print $4}' volume-list.txt)
  case $st in
    in-use) echo "openstack volume backup create --force $v" ;;
    available) echo "openstack volume backup create $v" ;;
    *) echo "# $v: $st 라서 백업하지 않음" ;;
  esac
done > /tmp/backup.sh
cat /tmp/backup.sh

# force 없이는 available 볼륨만 백업된다. in-use 볼륨에 --force 를 주면 백업은 되지만 쓰는 중에 뜬 것이라 충돌 일관성(전원을 뽑았을 때와 같은 상태)이다
# 앱 일관성이 필요하면 서버 안에서 쓰기를 멈추거나(fsfreeze·DB 잠금) 볼륨을 떼고 백업한다
# error 볼륨은 백업보다 원인부터 본다(cinder-volume 로그, openstack volume show 의 상태)''',
     SETUP,
     [chk('백업 명령이 볼륨마다 하나이고 --force 를 쓴 볼륨이 맞다', pl(C5))])

b.choice('증분 백업이 딸린 전체 백업 지우기',
         '전체 백업 하나 위에 증분 백업 둘이 이어져 있습니다. 공간이 모자라 **전체 백업만** 먼저 지우려 합니다. 어떻게 될까요?',
         '실습 2번에서 본 has_dependent_backups 칸(기대는 증분 백업이 있는지)을 생각해 보세요.',
         ['딸린 증분 백업이 있어 삭제가 거부된다', '전체 백업만 지워지고 증분 백업은 그대로 쓸 수 있다', '증분 백업 둘도 함께 자동으로 지워진다', '증분 백업 가운데 하나가 새 전체 백업으로 바뀐다'], 0,
         '증분 백업은 부모 백업과 달라진 부분만 담으므로 부모가 없으면 복원할 수 없습니다. 그래서 Cinder 는 딸린 백업이 있는(has_dependent_backups 가 True 인) 백업의 삭제를 거부합니다. '
         '사슬을 지우려면 가장 새 증분 백업부터 차례로 지웁니다.')

b.fill('표에서 한 칸만 꺼내기',
       '`openstack volume show` 출력 파일에서 `status` 줄의 값 칸만 꺼내려 합니다. 빈칸을 고르세요.',
       '표의 칸을 나누는 글자를 구분자로 정합니다.',
       "awk {0} '$2 ~ /^ status +$/ {print $3}' volumes/my-vol.txt",
       ["-F'|'", "-F':'", "-v n=3", '-f'], [0],
       "`awk -F'|'` 는 `|` 를 구분자로 칸을 나눕니다. 줄이 `|` 로 시작하므로 `$1` 은 빈 칸, `$2` 가 Field, `$3` 이 Value 입니다. "
       "값 앞뒤의 공백은 `gsub(/ /, \"\", $3)` 로 지웁니다. `-F':'` 는 시각·attachments 안의 `:` 에서도 잘라 칸이 어긋납니다.")

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/cinder/ticket.txt /srv/cinder/server-list.txt

# 서버 ci-05 의 ID 를 표에서 찾아, 그 ID 가 적힌 볼륨과 바로 뒤의 장치 이름을 본다
grep -o "f7d2103f-e2b1-4cf6-b299-f8a004af0fdb[^}]*" /srv/cinder/volumes/*.txt

# 줄마다 앞의 파일 이름이 볼륨이고, device 가 장치 이름이다
printf 'es-data-22 /dev/vdb\\nlogs-09 /dev/vdc\\n' > /tmp/attached.txt

# attachments 의 연결 하나에는 server_id 와 device 가 함께 있다. 멀티어태치 볼륨은 서버마다 연결이 하나씩 있어서, 서버마다 장치 이름이 다를 수 있다
# 서버를 다시 만든 뒤 openstack server add volume 서버 볼륨 --device 로 붙여도 게스트가 꼭 그 이름을 쓰는 것은 아니니, 서버 안에서는 UUID·레이블로 마운트한다''',
    2: EX + '''grep '^2)' /srv/cinder/ticket.txt
grep volume_id /srv/cinder/backups/es-data-17-1207.txt

# 같은 볼륨의 백업만 골라 시각과 전체·증분 여부를 본다. 파일 이름 끝이 날짜라 시각 순으로 나온다
cd /srv/cinder/backups; grep 'created_at\\|is_incremental' $(grep -l ccda79b8-37a6-4700-a0fd-fa13e3531a44 *.txt)

# es-data-17-1207 에서 위로 올라가며 is_incremental 이 False 인 전체 백업까지 모은다. 전체 백업부터 차례로 적는다
printf 'es-data-17-1205\\nes-data-17-1207\\n' > /tmp/chain.txt

# 증분 백업은 직전 백업(부모)과 달라진 부분만 담는다. 복원할 때는 Cinder 가 사슬을 따라가며 맞춰 주므로 명령은 openstack volume backup restore 백업 볼륨 하나지만, 부모가 없으면 복원할 수 없다
# 그래서 Cinder 는 has_dependent_backups 가 True 인 백업(자식이 있는 백업)을 지우지 않는다. 사슬을 지울 때는 가장 새 증분부터 지운다''',
    3: EX + '''grep 'properties\\|description' /srv/cinder/types/*.txt

# properties 에 multiattach='<is> True' 가 있는 타입의 이름을 적는다. 설명에 적힌 말은 설정이 아니다
echo bronze > /tmp/ma_type.txt

# 멀티어태치는 볼륨 타입의 extra spec multiattach='<is> True' 로만 켠다. '<is> False' 이거나 없으면 보통 볼륨이다
# 만든 뒤에는 openstack volume create --type 타입 --size 크기 이름 으로 볼륨을 만들고, volume show 의 multiattach 가 True 인지 본다
# 서버 두 대가 함께 쓰려면 클러스터 파일시스템처럼 동시 쓰기를 다루는 방식이 필요하다. ext4·xfs 를 두 서버가 함께 마운트하면 깨진다''',
    4: EX + '''grep '^4)' /srv/cinder/ticket.txt

# 요청한 볼륨마다 상태(migstat)를 본다
cd /srv/cinder/volumes; for v in app-data-14 mysql-data-28 pg-data-22 redis-aof-25; do echo "$v $(grep -o 'migstat *| [A-Za-z]*' $v.txt)"; done

# success 는 끝난 것, error 는 다시 요청할 것이다. migrating 은 어느 쪽에도 넣지 않는다
printf 'app-data-14\\nmysql-data-28\\n' > /tmp/mig_done.txt
printf 'redis-aof-25\\n' > /tmp/mig_retry.txt

# 실패한 볼륨은 원래 백엔드에 그대로 남는다(host 가 바뀌지 않음). 원인은 cinder-volume 로그에서 보고 고친 뒤 다시 요청한다
# 끝난 볼륨은 os-vol-mig-status-attr:name_id 에 백엔드에서 쓰는 새 이름의 바탕 ID 가 들어간다. 볼륨 ID 자체는 바뀌지 않아 서버의 연결은 그대로다
# 다시 요청할 때는 관리자가 openstack volume migrate --host 목적지백엔드 볼륨 을 쓴다''',
    5: EX + '''grep '^5)' /srv/cinder/ticket.txt; cat /srv/cinder/volume-list.txt

# 티켓의 볼륨 가운데 in-use 에는 --force 를 붙이고, available 에는 붙이지 않는다. error 는 줄을 쓰지 않는다. 볼륨 수에 따라 줄 수가 달라진다
```edit /tmp/backup.sh
+openstack volume backup create git-repo-02
+openstack volume backup create redis-aof-10
+openstack volume backup create --force mysql-data-23
+openstack volume backup create --force nfs-home-29
```

# force 없이는 available 볼륨만 백업된다. in-use 볼륨에 --force 를 주면 백업은 되지만 쓰는 중에 뜬 것이라 충돌 일관성(전원을 뽑았을 때와 같은 상태)이다
# 앱 일관성이 필요하면 서버 안에서 쓰기를 멈추거나(fsfreeze·DB 잠금) 볼륨을 떼고 백업한다
# error 볼륨은 백업보다 원인부터 본다(cinder-volume 로그, openstack volume show 의 상태)''',
})

if __name__ == '__main__':
    preview(b)
