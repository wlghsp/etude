import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1389: 가상화 단원 72 쉬운 실습 — 퀴즈 461(이벤트 동작: on_lockfailure·pm)·465(인터페이스 옵션: vlan·trunk·acpi index) 를 손으로 한다.
#   465 와 1355(NIC 연결 방식 바로잡기) 바로 뒤에 둔다. 실습 5개 + 퀴즈 2개(choice·fill), is_advanced=0.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 가상화 실습 비율(문제 기준) 37.1%. 규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조".
# 주제: 1) 락(lease)을 쓰는 VM 에 on_lockfailure=pause  2) 서버 VM 에 S3·S4 절전 광고 끄기(<pm>), 데스크톱 VDI 는 그대로, 템플릿에서 따라온 enabled='yes' 고치기
#   3) Open vSwitch 에 붙은 NIC 에 VLAN 태그 달기, libvirt 가상 네트워크(NAT)에 붙은 NIC 는 VLAN 을 못 달아 따로 적기
#   4) 방화벽 VM 의 OVS NIC 를 여러 VLAN 트렁크로, 태그 없는 프레임은 한 VLAN 으로(nativeMode='untagged')
#   5) 관리망·서비스망 NIC 에 acpi index 를 줘 게스트 안 이름(eno1·eno2)을 고정
# 겹침 점검(2026-12-22): 가상화 분야 실습 문제 제목 전체(단원 48·72), new_sets·migrations 를 grep —
#   on_lockfailure·<pm>·suspend-to·<vlan·nativeMode·trunk='yes'·acpi index 실습 없음. 611:4 는 ovs-vsctl 로 포트에 tag 를 거는 것(XML vlan 아님),
#   1009:1·2 는 on_crash·on_reboot(그래서 금지 조합·on_crash 는 다루지 않음), 1355 는 link·port isolated·target 이름, 1144:4 는 장치별 boot order(그래서 NIC 부팅 순서 뺌),
#   1009:5 는 bandwidth, 1270:2 는 MTU. 같은 회차 형제 세트(1387 qemu-img, 1388 디스크 옵션, 1390 virsh 볼륨·네트워크 명령)와 겹치지 않는다.
# 샌드박스 linux(etude-linux): libvirt·virsh·OVS 가 없어 VM 정의는 /srv/vm/domains/*.xml 파일이다(실제 서버라면 virsh edit). setup·채점은 perl(Digest::MD5),
#   풀이는 grep·sed. python3 는 쓰지 않는다. 사실 근거는 libvirt formatdomain(Events configuration, Power Management, Setting VLAN tag, ACPI index)와 퀴즈 461·465 해설.
#   게스트가 acpi index 로 eno<번호> 이름을 짓는 것은 systemd 의 이름 규칙이라 "systemd 를 쓰는 게스트는" 으로만 쓴다. 실제 VM 에서 확인하지 않았다.
# 기대값과 원본 사본은 /var/tmp/.lab_ev* (위협 모델 안). 고치는 문제는 "넣을 요소를 뺀 나머지" 를 원본 사본과 비교해 다른 곳을 건드리지 않았는지 본다.

V = '/srv/vm'


def pl(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | perl -"


GEN = r'''use strict; use warnings; use List::Util qw(shuffle); use JSON::PP;
umask 022;
my $V = '/srv/vm';
system("rm -rf $V /var/tmp/.lab_ev* /tmp/vlan_skip.txt");
mkdir $V; mkdir "$V/domains"; mkdir '/var/tmp/.lab_ev_orig';
sub r { int(rand($_[0])) }
sub pick { $_[r(scalar @_)] }
my %seen;
sub mac { my $m; do { $m = sprintf('52:54:00:%02x:%02x:%02x', r(256), r(256), r(256)) } while $seen{$m}++; $m }
my @srv = (shuffle qw(web01 web02 api01 api02 db01 db02 mq01 cache01 git01 ci01))[0..4];
my @vdi = map { 'vdi' . sprintf('%02d', $_) } (shuffle 1..30)[0..1];
my $fw = pick(qw(fw01 edge01 gw01));
my @vms = shuffle(@srv, @vdi, $fw);
my %e = (lease => [], pmoff => [], pmkeep => {}, vlan => {}, skip => [], trunk => {}, acpi => {});
my @lease = (shuffle @srv)[0..1 + r(2)]; my %lease = map { $_ => 1 } @lease;
my @pmcopy = (shuffle @srv)[0..r(2)]; my %pmcopy = map { $_ => 1 } @pmcopy;
# 서비스 NIC: OVS 셋~넷, NAT(default) 하나
my @ovs = (shuffle @srv)[0..3]; my %ovs = map { $_ => 1 } @ovs;
my ($nat) = grep { !$ovs{$_} } @srv;
my %used; my @vl = grep { !$used{$_}++ } map { 100 + r(80) } 1..20;
my %vid; $vid{$_} = shift @vl for @ovs, $nat;
my @tr = @vl[0..2]; my $native = $tr[r(3)];
my @ticket;
for my $v (@vms) {
  my @L = ("<domain type='kvm'>", "  <name>$v</name>", "  <memory unit='GiB'>" . pick(2, 4, 8) . "</memory>", "  <vcpu placement='static'>" . pick(2, 4) . "</vcpu>",
           "  <os>", "    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>", "    <boot dev='hd'/>", "  </os>",
           "  <on_poweroff>destroy</on_poweroff>", "  <on_reboot>restart</on_reboot>", "  <on_crash>" . pick('destroy', 'coredump-restart') . "</on_crash>");
  my $isvdi = grep { $_ eq $v } @vdi;
  if ($isvdi || $pmcopy{$v}) {
    push @L, "  <pm>", "    <suspend-to-mem enabled='yes'/>", "    <suspend-to-disk enabled='" . ($isvdi ? 'yes' : pick('yes', 'no')) . "'/>", "  </pm>";
  }
  push @L, "  <devices>", "    <emulator>/usr/bin/qemu-system-x86_64</emulator>",
           "    <disk type='file' device='disk'>", "      <driver name='qemu' type='qcow2'/>", "      <source file='/var/lib/libvirt/images/$v.qcow2'/>",
           "      <target dev='vda' bus='virtio'/>", "    </disk>";
  if ($lease{$v}) { push @L, "    <lease>", "      <lockspace>vmspace</lockspace>", "      <key>$v-vda</key>", "      <target path='/var/lib/libvirt/sanlock/$v.lease'/>", "    </lease>" }
  my @nic;
  if (!$isvdi) { my $m = mac(); push @nic, [$m, "    <interface type='network'>", "      <mac address='$m'/>", "      <source network='mgmt'/>", "      <model type='virtio'/>", "    </interface>"]; $e{acpi}{$m} = 1 if $v ne $fw }
  my $m = mac();
  if ($ovs{$v} || $v eq $fw) {
    push @nic, [$m, "    <interface type='bridge'>", "      <mac address='$m'/>", "      <source bridge='ovsbr0'/>", "      <virtualport type='openvswitch'/>", "      <model type='virtio'/>", "    </interface>"];
    if ($v eq $fw) { $e{trunk}{$m} = { tags => [sort { $a <=> $b } @tr], native => $native } } else { $e{vlan}{$m} = $vid{$v} }
  } else {
    push @nic, [$m, "    <interface type='network'>", "      <mac address='$m'/>", "      <source network='default'/>", "      <model type='virtio'/>", "    </interface>"];
  }
  $e{acpi}{$m} = 2 if !$isvdi && $v ne $fw;
  @nic = reverse @nic if r(2);
  push @L, @{$_}[1 .. $#$_] for @nic;
  push @L, "    <graphics type='spice' autoport='yes'/>" if $isvdi;
  push @L, "  </devices>", "</domain>";
  open my $f, '>', "$V/domains/$v.xml"; print $f join("\n", @L), "\n"; close $f;
  push @{$e{lease}}, $v if $lease{$v};
  push @{$e{pmoff}}, $v if !$isvdi;
  $e{pmkeep}{$v} = 1 if $isvdi;
}
$e{skip} = [$nat];
system("cp $V/domains/*.xml /var/tmp/.lab_ev_orig/");
my @vm_vlan = map { "  $_ → VLAN $vid{$_}" } sort(@ovs, $nat);
open my $t, '>', "$V/ticket.txt";
print $t "VM 정리 메모\n"
 . "- VM 정의: $V/domains/*.xml (실제 서버라면 virsh edit 로 고친다)\n"
 . "1) 공유 스토리지 락(<lease>, sanlock)을 쓰는 VM 은 락을 잃으면 VM 을 일시 정지해 두고, 사람이 확인한 뒤 다시 돌린다\n"
 . "2) 서버 VM 은 게스트가 절전(S3 메모리 절전, S4 디스크 절전)에 들어가지 않게 BIOS 가 절전을 광고하지 않는다.\n"
 . "   데스크톱 VDI(" . join(', ', sort @vdi) . ")는 사용자가 절전을 쓰니 지금 그대로 둔다\n"
 . "3) 서비스 NIC 의 VLAN (관리망 mgmt NIC 는 VLAN 없음):\n" . join("\n", @vm_vlan) . "\n"
 . "4) 방화벽 VM($fw)의 ovsbr0 NIC 는 VLAN " . join(', ', sort { $a <=> $b } @tr) . " 를 태그 달린 채로 받는다(트렁크). 태그 없이 들어오는 프레임은 VLAN $native 로 본다\n"
 . "5) NIC 가 둘인 서버 VM 은 게스트 안에서 관리망(mgmt) NIC 가 eno1, 서비스 NIC 가 eno2 로 늘 같은 이름이 되게 한다\n";
close $t;
open my $o, '>', '/var/tmp/.lab_ev'; print $o encode_json(\%e); close $o;
'''

CK = r'''use strict; use warnings; use JSON::PP; use Digest::MD5 qw(md5_hex);
sub slurp { local $/; open my $f, '<', $_[0] or return undef; my $t = <$f>; close $f; $t }
my $e = decode_json(slurp('/var/tmp/.lab_ev') // exit 1);
my @files = map { s{.*/}{}r } glob('/var/tmp/.lab_ev_orig/*.xml'); exit 1 unless @files;
sub cur { my $t = slurp("/srv/vm/domains/$_[0]") // exit 1; $t =~ s/"/'/g; $t }
sub canon { my ($t, @rm) = @_; $t =~ s/"/'/g; for my $re (@rm) { $t =~ s/$re//g } my @o;
  for my $l (split /\n/, $t) { $l =~ s/^\s+|\s+$//g; $l =~ s/\s+/ /g; $l =~ s{\s*/>}{/>}; push @o, $l if length $l } md5_hex(join "\n", @o) }
sub same { my @rm = @_; for my $f (@files) { exit 1 unless canon(cur($f), @rm) eq canon(slurp("/var/tmp/.lab_ev_orig/$f"), @rm) } }
sub vmname { my ($t) = $_[0] =~ /<name>\s*([^<]+?)\s*<\/name>/; $t // '' }
sub nics { my @r; for my $f (@files) { my $t = cur($f);
  while ($t =~ /<interface\b[^>]*>(.*?)<\/interface>/gs) { my $b = $1; my %h;
    ($h{mac}) = $b =~ /<mac\s+address\s*=\s*'([^']+)'/; $h{mac} = lc($h{mac} // '');
    my ($vl) = $b =~ /(<vlan\b.*?<\/vlan>)/s; $h{vlan} = $vl; $h{nvlan} = () = $b =~ /<vlan\b/g;
    ($h{acpi}) = $b =~ /<acpi\s+index\s*=\s*'(\d+)'\s*\/>/; $h{nacpi} = () = $b =~ /<acpi\b/g; push @r, \%h } } @r }
sub tags { my $v = shift; my @t; while ($v =~ /<tag\b([^>]*)\/>/g) { my $a = $1; my ($id) = $a =~ /\bid\s*=\s*'(\d+)'/; my ($nm) = $a =~ /\bnativeMode\s*=\s*'(\w+)'/; push @t, [$id // -1, $nm // ''] } @t }
'''

C1a = CK + r'''my %l = map { $_ => 1 } @{$e->{lease}};
for my $f (@files) { my $t = cur($f); my $v = vmname($t); my @a = $t =~ /<on_lockfailure>\s*(\w+)\s*<\/on_lockfailure>/g; my $n = () = $t =~ /<on_lockfailure/g;
  if ($l{$v}) { exit 1 unless $n == 1 && @a == 1 && $a[0] eq 'pause' } else { exit 1 if $n } } exit 0;'''
C1b = CK + r'''same(qr{<on_lockfailure>\s*\w*\s*</on_lockfailure>}); exit 0;'''
C2a = CK + r'''my %s = map { $_ => 1 } @{$e->{pmoff}};
for my $f (@files) { my $t = cur($f); my $v = vmname($t); next unless $s{$v}; my $np = () = $t =~ /<pm\b/g; exit 1 unless $np == 1;
  my ($pm) = $t =~ /<pm>(.*?)<\/pm>/s; exit 1 unless defined $pm;
  for my $k ('suspend-to-mem', 'suspend-to-disk') { my @x = $pm =~ /<$k\s+enabled\s*=\s*'(\w+)'\s*\/>/g; my $n = () = $pm =~ /<$k\b/g; exit 1 unless $n == 1 && @x == 1 && $x[0] eq 'no' } } exit 0;'''
C2b = CK + r'''for my $f (@files) { my $o = slurp("/var/tmp/.lab_ev_orig/$f"); next unless $e->{pmkeep}{vmname($o)}; exit 1 unless canon(cur($f)) eq canon($o) }
same(qr{</?pm>}, qr{<pm\s*/>}, qr{<suspend-to-(mem|disk)\b[^>]*/>}); exit 0;'''
C3a = CK + r'''for my $n (nics()) { my $want = $e->{vlan}{$n->{mac}};
  if (defined $want) { exit 1 unless $n->{nvlan} == 1; my @t = tags($n->{vlan}); exit 1 unless @t == 1 && $t[0][0] == $want; exit 1 if $n->{vlan} =~ /trunk\s*=\s*'yes'/ }
  elsif (!$e->{trunk}{$n->{mac}}) { exit 1 if $n->{nvlan} } } exit 0;'''
C3b = CK + r'''my $g = slurp('/tmp/vlan_skip.txt') // exit 1; $g = join ' ', sort grep { length } map { s/^\s+|\s+$//gr } split /\n/, $g;
exit($g eq join(' ', sort @{$e->{skip}}) ? 0 : 1);'''
C3c = CK + r'''same(qr{<vlan\b[^>]*>}, qr{</vlan>}, qr{<tag\b[^>]*/>}); exit 0;'''
C4a = CK + r'''for my $n (nics()) { my $w = $e->{trunk}{$n->{mac}} or next; exit 1 unless $n->{nvlan} == 1;
  my @t = tags($n->{vlan}); exit 1 unless join(',', sort { $a <=> $b } map { $_->[0] } @t) eq join(',', @{$w->{tags}});
  my @u = grep { $_->[1] eq 'untagged' } @t; exit 1 unless @u == 1 && $u[0][0] == $w->{native}; exit 1 if grep { $_->[1] ne '' && $_->[1] ne 'untagged' } @t; exit 0 } exit 1;'''
C4b = CK + r'''for my $n (nics()) { next if $e->{trunk}{$n->{mac}}; exit 1 if $n->{nvlan} } same(qr{<vlan\b[^>]*>}, qr{</vlan>}, qr{<tag\b[^>]*/>}); exit 0;'''
C5a = CK + r'''my $k = 0; for my $n (nics()) { my $w = $e->{acpi}{$n->{mac}};
  if (defined $w) { exit 1 unless $n->{nacpi} == 1 && defined $n->{acpi} && $n->{acpi} == $w; $k++ } else { exit 1 if $n->{nacpi} } } exit($k == keys %{$e->{acpi}} ? 0 : 1);'''
C5b = CK + r'''same(qr{<acpi\b[^>]*/>}); exit 0;'''

SETUP = pl(GEN)

b = SetBuilder(1389, 'VM 이벤트·절전·NIC 옵션 넣기: 락을 잃으면 멈출 VM, 절전을 끌 서버 VM, OVS NIC 의 VLAN, 방화벽 트렁크, 게스트 안 NIC 이름 고정',
               '앞 퀴즈에서 본 on_lockfailure·pm 과 NIC 의 vlan·acpi index 를 VM 정의 파일 여러 개에 직접 넣습니다. 공유 스토리지 락을 쓰는 VM 은 락을 잃으면 멈추게 하고, '
               '서버 VM 의 절전 광고를 끄고, Open vSwitch 에 붙은 NIC 에 VLAN 태그와 트렁크를 달고(가상 네트워크 NIC 는 VLAN 을 못 단다), acpi index 로 게스트 안 NIC 이름을 고정합니다. '
               '샌드박스에는 libvirt 가 없어 정의 파일로 합니다.',
               'linux', '가상화', 72, 0, '🏷️',
               [{"title": "libvirt: Domain XML — Events configuration", "url": "https://libvirt.org/formatdomain.html#events-configuration"},
                {"title": "libvirt: Domain XML — Power Management", "url": "https://libvirt.org/formatdomain.html#power-management"},
                {"title": "libvirt: Setting VLAN tag", "url": "https://libvirt.org/formatdomain.html#setting-vlan-tag-on-supported-network-types-only"},
                {"title": "libvirt: Network interfaces (acpi index)", "url": "https://libvirt.org/formatdomain.html#network-interfaces"}], 1389)
b.use_case = '공유 스토리지 락을 쓰는 VM, 절전에 들어가면 안 되는 서버 VM, VLAN 이 여럿인 OVS 망, NIC 이름이 바뀌면 설정이 깨지는 게스트를 도메인 XML 로 바로 맞출 수 있어요.'

INTRO = (f'`{V}/ticket.txt` 에 정리 메모가 있습니다. VM 정의는 `{V}/domains/*.xml` 이고(실제 서버라면 `virsh edit`), NIC 하나는 `<interface …>` 부터 `</interface>` 까지, '
         'NIC 는 `<mac address=…>` 로 구별합니다. 정의 파일은 `vi` 나 `sed` 로 고치고, 메모에 없는 VM·NIC 와 다른 줄은 그대로 둡니다.\n\n')

# 1
b.nt('락을 잃으면 멈춰 둘 VM 정하기',
     INTRO + 'ticket 1번대로, 공유 스토리지 락(`<lease>`)을 쓰는 VM 마다 **락을 잃었을 때의 동작**을 넣으세요. `<on_crash>` 줄 다음에 `<on_lockfailure>값</on_lockfailure>` 을 둡니다. '
     '`<lease>` 가 없는 VM 에는 넣지 않습니다.',
     '퀴즈 461 에서 본 on_lockfailure 의 값(poweroff·restart·pause·ignore) 가운데 "멈춰 두고 사람이 확인한 뒤 다시 돌린다" 에 맞는 것을 고르세요. '
     '`grep -l "<lease>"` 로 파일을 고른 뒤 sed 의 `a` 명령으로 `<on_crash>` 줄 뒤에 한 줄을 더할 수 있습니다.',
     r'''cd /srv/vm/domains; grep -l "<lease>" *.xml
sed -i "/<on_crash>/a\\  <on_lockfailure>pause</on_lockfailure>" $(grep -l "<lease>" *.xml)
grep -n -A1 "<on_crash>" *.xml

# 락(sanlock 등)을 잃었다는 것은 다른 호스트가 같은 디스크로 VM 을 켤 수 있다는 뜻이다. 그대로 쓰기를 이어 가면 디스크가 깨질 수 있다
# pause 는 VM 을 멈춰 두어 락 문제를 푼 뒤 virsh resume 으로 이어 가게 한다. poweroff 는 바로 끄고, restart 는 락을 다시 얻어 새로 켜고, ignore 는 그대로 둔다''',
     SETUP,
     [chk('락을 잃었을 때의 동작이 요청대로 들어 있다', pl(C1a)),
      chk('정의 파일의 다른 부분은 그대로다', pl(C1b))])

# 2
b.nt('서버 VM 의 절전 광고 끄기',
     INTRO + 'ticket 2번대로, **서버 VM** 은 BIOS 가 S3(메모리 절전)·S4(디스크 절전)를 광고하지 않게 하세요. `<pm>` 요소 안에 '
     '`<suspend-to-mem enabled=\'…\'/>` 와 `<suspend-to-disk enabled=\'…\'/>` 를 둡니다. 데스크톱 VDI VM 의 `<pm>` 은 지금 그대로 둡니다.\n\n'
     '- 서버 VM 가운데 데스크톱 템플릿에서 `<pm>` 을 따라온 것이 있습니다. 새로 넣지 말고 있는 것을 고치세요(`<pm>` 은 VM 하나에 하나)\n'
     '- `<pm>` 이 없는 VM 은 `</os>` 다음에 넣으면 됩니다',
     '`grep -c "<pm>"` 로 `<pm>` 이 이미 있는 서버 VM 부터 가려 보세요. 있는 것은 `enabled=\'yes\'` 를 바꾸고, 없는 것에는 세 줄(여는 줄·두 요소·닫는 줄)을 더합니다. '
     'sed 의 `a` 에 `\\n` 을 넣으면 여러 줄을 한 번에 더할 수 있습니다.',
     r'''cd /srv/vm; grep VDI ticket.txt; grep -c "<pm>" domains/*.xml
vdi=$(sed -n 's/.*데스크톱 VDI(\([^)]*\)).*/\1/p' ticket.txt | tr -d ',')
for f in domains/*.xml; do
  v=$(basename $f .xml)
  case " $vdi " in *" $v "*) continue;; esac
  if grep -q "<pm>" $f; then
    sed -i "/<suspend-to-\(mem\|disk\)/s/enabled='yes'/enabled='no'/" $f
  else
    sed -i "/<\/os>/a\\  <pm>\n    <suspend-to-mem enabled='no'/>\n    <suspend-to-disk enabled='no'/>\n  </pm>" $f
  fi
done
grep -n -A3 "<pm>" domains/*.xml

# pm 은 게스트에게 "이 기계는 절전을 할 수 있다" 고 알리는 것만 끈다. 게스트 OS 가 다른 길로 절전하려는 것까지 막지는 못한다(퀴즈 461)
# 서버 VM 이 S3 로 잠들면 서비스는 멈추고 VM 상태는 pmsuspended 로 보인다(virsh dompmwakeup 으로 깨운다)''',
     SETUP,
     [chk('서버 VM 마다 pm 이 하나이고 메모리·디스크 절전이 꺼져 있다', pl(C2a)),
      chk('VDI VM 과 정의 파일의 다른 부분은 그대로다', pl(C2b))])

# 3
b.nt('OVS 에 붙은 NIC 에 VLAN 태그 달기',
     INTRO + 'ticket 3번의 VM 마다 **서비스 NIC**(관리망 `mgmt` 이 아닌 NIC) 안에 `<vlan><tag id=\'번호\'/></vlan>` 을 넣으세요. '
     '그런데 libvirt 는 게스트 모르게 VLAN 태그를 다는 것을 Open vSwitch 브리지(`<virtualport type=\'openvswitch\'/>`) 같은 일부 연결에서만 지원하고, libvirt 가 직접 만드는 NAT 등 가상 네트워크(여기서는 `<source network=\'default\'/>`)에서는 지원하지 않습니다. '
     '서비스 NIC 가 **가상 네트워크에 붙어 있어 VLAN 을 달 수 없는 VM** 은 정의를 고치지 말고 이름을 `/tmp/vlan_skip.txt` 에 한 줄에 하나씩 적으세요. 4번의 방화벽 VM 은 여기서 다루지 않습니다.',
     '메모의 VM 마다 서비스 NIC 의 `<source …>` 가 `bridge=\'ovsbr0\'` 인지 `network=\'default\'` 인지 먼저 보세요. '
     '태그를 넣을 곳은 그 NIC 의 `<virtualport type=\'openvswitch\'/>` 줄 뒤가 편합니다(파일마다 그 줄이 하나입니다).',
     r'''cd /srv/vm; sed -n '/^3)/,/^4)/p' ticket.txt
sed -n 's/^  \([^ ]*\) → VLAN \([0-9]*\)$/\1 \2/p' ticket.txt | while read v id; do
  if grep -q "<virtualport type='openvswitch'/>" domains/$v.xml; then
    sed -i "/<virtualport type='openvswitch'\/>/a\\      <vlan>\n        <tag id='$id'/>\n      </vlan>" domains/$v.xml
  else
    echo $v >> /tmp/vlan_skip.txt
  fi
done
cat /tmp/vlan_skip.txt; grep -n -B4 "<tag " domains/*.xml

# 태그는 OVS 포트에 걸려 게스트는 태그 없는 프레임만 본다(게스트 설정이 필요 없다). ovs-vsctl set port vnetN tag=번호 를 libvirt 가 대신 해 준다
# 가상 네트워크 NIC 에 VLAN 이 필요하면 그 VM 을 OVS·브리지 쪽으로 옮기거나, 게스트 안에서 VLAN 인터페이스를 만든다''',
     SETUP,
     [chk('OVS NIC 마다 메모의 VLAN 태그가 하나 달렸다', pl(C3a)),
      chk('VLAN 을 달 수 없는 VM 목록이 맞다', pl(C3b)),
      chk('정의 파일의 다른 부분은 그대로다', pl(C3c))])

# 4
b.nt('방화벽 VM 의 OVS NIC 를 VLAN 트렁크로',
     INTRO + 'ticket 4번대로 방화벽 VM 의 `ovsbr0` NIC 가 여러 VLAN 을 **태그 달린 채로** 받게 하세요. `<vlan>` 안에 `<tag id=\'번호\'/>` 를 VLAN 마다 하나씩 두고, '
     '태그 없이 들어오는 프레임을 볼 VLAN 의 tag 에는 `nativeMode=\'untagged\'` 를 더합니다. 다른 VM 과 다른 NIC 는 그대로 둡니다.',
     'tag 가 여럿이면 트렁크가 됩니다(`<vlan trunk=\'yes\'>` 는 적어도 됩니다). 방화벽 VM 의 파일에서 `<virtualport type=\'openvswitch\'/>` 줄 뒤에 넣으면 됩니다.',
     r'''cd /srv/vm; grep "^4)" ticket.txt
fw=$(sed -n 's/^4) 방화벽 VM(\([^)]*\)).*/\1/p' ticket.txt)
ids=$(sed -n 's/^4) .*VLAN \([0-9, ]*\) 를 태그.*/\1/p' ticket.txt | tr -d ',')
nat=$(sed -n 's/.*프레임은 VLAN \([0-9]*\) 로 본다.*/\1/p' ticket.txt)
x="      <vlan trunk='yes'>"
for i in $ids; do
  if [ $i = $nat ]; then x="$x\n        <tag id='$i' nativeMode='untagged'/>"; else x="$x\n        <tag id='$i'/>"; fi
done
x="$x\n      </vlan>"
sed -i "/<virtualport type='openvswitch'\/>/a\\$x" domains/$fw.xml
grep -n -A6 "<virtualport" domains/$fw.xml

# nativeMode='untagged' 는 그 VLAN 의 프레임을 태그 없이 주고받는다(게스트의 기본 인터페이스가 그 VLAN). 'tagged' 는 태그를 단 채로 기본 VLAN 으로 쓴다
# 게스트(방화벽) 안에서는 eth1.번호 처럼 VLAN 인터페이스를 만들어 태그 달린 프레임을 나눠 받는다''',
     SETUP,
     [chk('방화벽 NIC 의 VLAN 목록과 태그 없는 VLAN 이 메모와 같다', pl(C4a)),
      chk('다른 NIC 와 정의 파일의 다른 부분은 그대로다', pl(C4b))])

# 5
b.nt('관리망·서비스망 NIC 의 게스트 안 이름 고정하기',
     INTRO + 'ticket 5번대로, NIC 가 둘인 서버 VM 마다 관리망(`<source network=\'mgmt\'/>`) NIC 에 `<acpi index=\'1\'/>`, 서비스 NIC 에 `<acpi index=\'2\'/>` 를 넣으세요. '
     'systemd 를 쓰는 게스트는 이 번호로 NIC 이름을 `eno1`·`eno2` 처럼 짓습니다. NIC 가 하나인 VM 과 방화벽 VM 은 그대로 둡니다.',
     '정의 파일 안에서 NIC 의 순서는 VM 마다 다릅니다(관리망이 먼저인 것도, 나중인 것도 있습니다). 순서가 아니라 `<source …>` 를 보고 정하세요. '
     'NIC 마다 `<source …/>` 줄 뒤에 넣으면 됩니다. 방화벽 VM 은 메모에 이름이 있습니다.',
     r'''cd /srv/vm; fw=$(sed -n 's/^4) 방화벽 VM(\([^)]*\)).*/\1/p' ticket.txt)
for f in $(grep -l "<source network='mgmt'/>" domains/*.xml); do
  [ "$f" = "domains/$fw.xml" ] && continue
  [ "$(grep -c '<interface ' $f)" = 2 ] || continue
  sed -i -e "/<source network='mgmt'\/>/a\\      <acpi index='1'/>" \
         -e "/<source network='default'\/>/a\\      <acpi index='2'/>" \
         -e "/<source bridge='ovsbr0'\/>/a\\      <acpi index='2'/>" $f
done
grep -n -B3 "<acpi" domains/*.xml

# PCI 주소는 장치를 더하거나 빼면 바뀔 수 있어 enp1s0 같은 이름도 따라 바뀐다. acpi index 는 주소와 상관없이 게스트에 같은 번호를 알린다
# 번호는 한 VM 의 모든 장치에서 겹치면 안 되고 1 부터 16*1024-1 사이다(퀴즈 465)''',
     SETUP,
     [chk('NIC 가 둘인 서버 VM 의 관리망은 1, 서비스는 2 이다', pl(C5a)),
      chk('정의 파일의 다른 부분은 그대로다', pl(C5b))])

b.choice('가상 네트워크 NIC 에 vlan 을 넣으면',
         '`<source network=\'default\'/>`(libvirt 의 NAT 가상 네트워크)에 붙은 NIC 에 `<vlan><tag id=\'120\'/></vlan>` 을 넣으려 합니다. 퀴즈 465 의 설명으로 볼 때 맞는 것은 무엇일까요?',
         'libvirt 가 게스트 모르게 태그를 달아 줄 수 있는 연결이 무엇이었는지 떠올려 보세요.',
         ['이 NAT 가상 네트워크에서는 이 태그를 쓸 수 없다', 'NAT 를 거치며 태그가 바깥까지 그대로 나간다', '게스트 안에서 VLAN 120 인터페이스가 생긴다', '태그는 MAC 주소에 더해져 전달된다'], 0,
         'libvirt 의 투명한 VLAN 태깅은 Open vSwitch 브리지에 붙은 bridge 유형, SR-IOV VF 같은 일부 연결에서만 쓸 수 있고 libvirt 가 직접 만드는 NAT 등 가상 네트워크는 지원하지 않습니다. '
         'VLAN 이 필요한 VM 은 OVS·브리지 쪽으로 옮기거나 게스트 안에서 VLAN 인터페이스를 만듭니다.')

b.fill('락을 잃으면 멈춰 두기',
       '공유 스토리지 락을 잃으면 VM 을 멈춰 두고 사람이 확인한 뒤 다시 돌리려 합니다. 빈칸을 고르세요.',
       '퀴즈 461 의 on_lockfailure 값 가운데 "일시 정지" 입니다.',
       '<on_lockfailure>{0}</on_lockfailure>',
       ['pause', 'poweroff', 'restart', 'ignore'], [0],
       '`pause` 는 락을 잃은 VM 을 일시 정지해 문제를 푼 뒤 수동으로 재개하게 합니다. `poweroff` 는 바로 끄고, `restart` 는 끈 뒤 락을 다시 얻어 시작하고, `ignore` 는 아무것도 하지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''cd /srv/vm
cat ticket.txt

# <pm> 이 이미 있는 VM 을 본다. 데스크톱 VDI 는 손대지 않는다
grep '<suspend' domains/*.xml

# 이미 있는 서버는 yes 를 no 로 바꾼다
sed -i "/<suspend-to/s/'yes'/'no'/" domains/db01.xml

# 없는 서버는 </os> 아래에 끼워 넣는다
cat > /tmp/pm.xml <<'EOF'
  <pm>
    <suspend-to-mem enabled='no'/>
    <suspend-to-disk enabled='no'/>
  </pm>
EOF
sed -i '/<\\/os>/r /tmp/pm.xml' domains/api01.xml domains/api02.xml domains/cache01.xml domains/gw01.xml domains/web01.xml
grep '<suspend' domains/*.xml

# pm 은 게스트에게 "이 기계는 절전을 할 수 있다" 고 알리는 것만 끈다. 게스트 OS 가 다른 길로 절전하려는 것까지 막지는 못한다(퀴즈 461)
# 서버 VM 이 S3 로 잠들면 서비스는 멈추고 VM 상태는 pmsuspended 로 보인다(virsh dompmwakeup 으로 깨운다)''',
    3: EX + '''cd /srv/vm
cat ticket.txt

# 서비스 NIC 가 어디에 붙었는지 본다. network='default' 인 VM 에는 달 수 없다
grep -e 'source bridge' -e 'source network' domains/*.xml
cat > /tmp/vlan_skip.txt <<'EOF'
web01
EOF

# 나머지 VM 의 openvswitch 줄 아래에 메모의 번호를 넣는다
sed -i "/<virtualport type='openvswitch'/a \\      <vlan><tag id='167'/></vlan>" domains/api01.xml
sed -i "/<virtualport type='openvswitch'/a \\      <vlan><tag id='177'/></vlan>" domains/api02.xml
sed -i "/<virtualport type='openvswitch'/a \\      <vlan><tag id='129'/></vlan>" domains/db01.xml
sed -i "/<virtualport type='openvswitch'/a \\      <vlan><tag id='163'/></vlan>" domains/mq01.xml
grep '<vlan>' domains/*.xml

# 태그는 OVS 포트에 걸려 게스트는 태그 없는 프레임만 본다(게스트 설정이 필요 없다). ovs-vsctl set port vnetN tag=번호 를 libvirt 가 대신 해 준다
# 가상 네트워크 NIC 에 VLAN 이 필요하면 그 VM 을 OVS·브리지 쪽으로 옮기거나, 게스트 안에서 VLAN 인터페이스를 만든다''',
    4: EX + '''cd /srv/vm
grep '^4)' ticket.txt

# vi 로 정의를 열어 메모의 VLAN 을 모두 적고, 태그 없는 프레임이 갈 131 에만 nativeMode 를 더한다
```edit /srv/vm/domains/gw01.xml
       <virtualport type='openvswitch'/>
+      <vlan>
+        <tag id='113'/>
+        <tag id='131' nativeMode='untagged'/>
+        <tag id='174'/>
+      </vlan>
```

# nativeMode='untagged' 는 그 VLAN 의 프레임을 태그 없이 주고받는다(게스트의 기본 인터페이스가 그 VLAN). 'tagged' 는 태그를 단 채로 기본 VLAN 으로 쓴다
# 게스트(방화벽) 안에서는 eth1.번호 처럼 VLAN 인터페이스를 만들어 태그 달린 프레임을 나눠 받는다''',
    5: EX + '''cd /srv/vm
cat ticket.txt

# NIC 가 둘인 VM 을 고른다. 방화벽(fw01)은 뺀다
grep -c '<interface ' domains/*.xml
grep -e 'source network' -e 'source bridge' domains/*.xml

# 관리망 NIC 는 1번, 서비스 NIC(default 나 ovsbr0 에 붙은 것)는 2번이다. vi 로 넣어도 된다
sed -i "/<source network='mgmt'/a \\\\      <acpi index='1'/>" domains/api01.xml domains/db01.xml domains/git01.xml domains/mq01.xml domains/web01.xml
sed -i "/<source network='default'/a \\\\      <acpi index='2'/>" domains/api01.xml domains/db01.xml domains/git01.xml domains/mq01.xml domains/web01.xml
sed -i "/<source bridge='ovsbr0'/a \\\\      <acpi index='2'/>" domains/api01.xml domains/db01.xml domains/git01.xml domains/mq01.xml domains/web01.xml
grep -B1 '<acpi' domains/*.xml

# PCI 주소는 장치를 더하거나 빼면 바뀔 수 있어 enp1s0 같은 이름도 따라 바뀐다. acpi index 는 주소와 상관없이 게스트에 같은 번호를 알린다
# 번호는 한 VM 의 모든 장치에서 겹치면 안 되고 1 부터 16*1024-1 사이다(퀴즈 465)''',
}, vi=[4])

if __name__ == '__main__':
    preview(b)
