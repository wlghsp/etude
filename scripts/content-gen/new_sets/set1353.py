import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1353: 가상화 단원 48 쉬운 실습 — 퀴즈 416(libvirt 가상 네트워크: forward 모드 nat·route·open·bridge, 격리, default) 바로 뒤에 둔다. 실습 5개 + 퀴즈 2개.
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니".
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 416 은 forward 모드 차이·mode 생략·forward 없음·default 구성을 퀴즈로만 다룬다.
# 겹침 점검(가상화 분야 전체 실습 제목 + new_sets·migrations 를 forward mode·route·open·bridge·LIBVIRT_PRT·MASQUERADE·virbr0·dhcp range,
#   "격리"·"경로"·"브리지" 로 grep):
#   1010:3·4·5 는 서브넷 밖 DHCP 범위 고치기·forward 를 지워 격리·DHCP 고정 할당(그래서 범위를 고치지 않고 크기를 세고, 격리를 만들지 않고 가린다),
#   1132:4 는 겹치지 않는 NAT 네트워크 새로 정의(그래서 NAT 를 새로 쓰지 않고 bridge 모드 네트워크를 쓴다), 605 는 호스트 브리지 만들기·VM NIC 를 브리지로,
#   572·1274 는 네트워크 분야의 NAT·iptables 읽기(LIBVIRT_PRT 사슬과 libvirt XML 을 맞춰 보는 것은 없다), 583:4·6 은 net-list 상태·net-start 명령.
#   forward 모드 가르기, route 모드의 위쪽 라우터 경로, bridge 모드 네트워크 XML, nat 표와 XML 대조, default 의 DHCP 크기 세기는 없었다.
# 샌드박스 linux(etude-linux): libvirt·virsh·iptables 를 쓸 수 없다. 네트워크 XML 파일과 ip·iptables 출력 사본을 읽고 쓰는 방식(1010·601·609·1132 와 같음).
#   풀이·채점은 sh(dash)·awk·sed·grep·perl 만 쓴다(python3 에 기대지 않는다). 생성 스크립트는 base64 로 감싼 perl.
#   주소는 사설 대역(VM 망)과 문서용 대역(198.51.100.0/24, 호스트 LAN)만 쓴다.
# 기대값은 /var/tmp/.lab_* 에 남긴다(위협 모델 안). 이름·대역·범위는 매번 바꾼다.

N = '/srv/net'


def pl(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | perl -"


HEAD = r'''use strict; use warnings; use List::Util qw(shuffle); umask 022;
system('rm -rf /srv/net /var/tmp/.lab_* /tmp/*.txt /tmp/*.j; mkdir -p /srv/net');
sub wf { my ($p, $t) = @_; open my $f, '>', $p or die "$p: $!"; print $f $t; close $f }
sub hx { my $n = shift; join '', map { sprintf '%x', int rand 16 } 1 .. $n }
sub uuid { join '-', hx(8), hx(4), '4' . hx(3), (qw(8 9 a b))[int rand 4] . hx(3), hx(12) }
sub mac { sprintf '52:54:00:%02x:%02x:%02x', map { int rand 256 } 1 .. 3 }
# 네트워크 XML. $fwd 는 forward 부분(빈 문자열이면 격리), $ip 가 없으면 ip 요소를 넣지 않는다
sub net {
    my ($n, $fwd, $br, $ip, $mask, $rs, $re) = @_;
    my $x = "<network>\n  <name>$n</name>\n  <uuid>" . uuid() . "</uuid>\n" . $fwd;
    return $x . "  <bridge name='$br'/>\n</network>\n" unless $ip;
    $x . "  <bridge name='$br' stp='on' delay='0'/>\n  <mac address='" . mac() . "'/>\n  <ip address='$ip' netmask='$mask'>\n    <dhcp>\n"
       . "      <range start='$rs' end='$re'/>\n    </dhcp>\n  </ip>\n</network>\n";
}
my $NAT = "  <forward mode='nat'>\n    <nat>\n      <port start='1024' end='65535'/>\n    </nat>\n  </forward>\n";
sub nets24 { my %u; my @o; while (@o < $_[0]) { my $c = 10 + int rand 240; next if $u{$c}++ || $c == 122; push @o, $c } @o }
'''


def same_set(f, exp):
    return (f'[ -s {exp} ] && [ "$(grep -v "^[[:space:]]*$" {f} | sed "s/[[:space:]]*$//; s/[[:space:]][[:space:]]*/ /g" | sort)" = "$(sort {exp})" ]')


b = SetBuilder(1353, '가상 네트워크 forward 모드 다루기: 모드 가르기, route 의 돌아오는 경로, bridge 모드 네트워크, 빠진 MASQUERADE, default 의 DHCP 크기',
               '앞 퀴즈에서 본 libvirt 가상 네트워크의 forward 모드(nat·route·open·bridge·격리)를 실제 XML 과 호스트 출력으로 다뤄 봅니다. '
               'XML 만 보고 모드를 가르고, route 모드 망이 바깥과 통하도록 위쪽 라우터에 넣을 경로를 적고, 호스트 브리지를 쓰는 bridge 모드 네트워크를 정의하고, '
               'iptables 출력에서 NAT 규칙이 빠진 망을 찾고, default 망의 주소와 DHCP 범위를 셉니다. 이 실습 장비에는 libvirt 가 없어 실제 서버의 파일과 출력 사본으로 합니다.',
               'linux', '가상화', 48, 0, '🛣️',
               [{"title": "libvirt: Network XML format (forward modes)", "url": "https://libvirt.org/formatnetwork.html"},
                {"title": "libvirt: Firewall and network filtering", "url": "https://libvirt.org/firewall.html"},
                {"title": "virsh 매뉴얼 (net-define, net-dumpxml)", "url": "https://www.libvirt.org/manpages/virsh.html"}], 1353)
b.use_case = 'VM 망이 밖으로 안 나가거나 응답이 안 돌아올 때 forward 모드와 NAT 규칙·경로를 확인하고, VM 을 LAN 에 바로 붙이는 네트워크를 정의할 때 써요.'

# ---------------------------------------------------------------- 1 forward 모드 가르기
G1 = HEAD + r'''
my @n = (shuffle qw(lab dmz backend storage public mgmt pxe build office guest))[0 .. 5];
my @m = shuffle qw(nat nat0 isolated route open bridge);
my @c = nets24(6);
my $lan = (qw(eno1 eno2 enp3s0))[int rand 3];
my @exp; my $i = 0;
for my $k (0 .. 5) {
    my ($n, $m, $c) = ($n[$k], $m[$k], $c[$k]);
    my $br = 'virbr' . (1 + $k);
    my ($fwd, $mode);
    if ($m eq 'nat') { ($fwd, $mode) = ($NAT, 'nat') }
    elsif ($m eq 'nat0') { ($fwd, $mode) = (rand() < 0.5 ? "  <forward/>\n" : "  <forward dev='$lan'/>\n", 'nat') }
    elsif ($m eq 'isolated') { ($fwd, $mode) = ('', 'isolated') }
    elsif ($m eq 'route') { ($fwd, $mode) = ("  <forward mode='route' dev='$lan'/>\n", 'route') }
    elsif ($m eq 'open') { ($fwd, $mode) = ("  <forward mode='open'/>\n", 'open') }
    else { ($fwd, $mode) = ("  <forward mode='bridge'/>\n", 'bridge') }
    my $x = $mode eq 'bridge' ? net($n, $fwd, 'br0') : net($n, $fwd, $br, "192.168.$c.1", '255.255.255.0', "192.168.$c.100", "192.168.$c.200");
    wf("/srv/net/$n.xml", $x);
    push @exp, "$n $mode";
}
wf('/var/tmp/.lab_modes', join('', map { "$_\n" } @exp));
'''

b.nt('XML 만 보고 forward 모드 가르기',
     f'팀원들이 `virsh net-define` 하려고 손으로 써 둔 네트워크 XML 여섯 개가 `{N}/*.xml` 에 있습니다. 정의하기 전에 각 네트워크가 어떤 방식으로 바깥과 이어지는지 정리하려 합니다.\n\n'
     '`/tmp/modes.txt` 에 네트워크마다 `이름 모드` 를 한 줄씩 쓰세요. 이름은 XML 의 `<name>` 이고, 모드는 `nat`, `route`, `open`, `bridge`, `isolated`(forward 요소가 없는 격리 네트워크) 가운데 하나입니다. '
     '줄 순서는 상관없습니다.',
     '`<forward>` 요소의 `mode` 속성을 봅니다. 앞 퀴즈에서 본 것처럼 forward 요소는 있는데 mode 가 없을 때와, forward 요소 자체가 없을 때의 뜻이 다릅니다. '
     '`dev` 같은 다른 속성은 모드가 아닙니다.',
     f"cd {N}; grep -H '<name>\\|<forward' *.xml\n"
     "for f in *.xml; do\n"
     "  n=$(sed -n 's|.*<name>\\(.*\\)</name>.*|\\1|p' $f)\n"
     "  m=$(sed -n \"s/.*<forward[^>]*mode='\\([a-z]*\\)'.*/\\1/p\" $f)\n"
     "  if [ -z \"$m\" ]; then if grep -q '<forward' $f; then m=nat; else m=isolated; fi; fi\n"
     "  echo \"$n $m\"\n"
     "done > /tmp/modes.txt\ncat /tmp/modes.txt\n\n"
     "# <forward/> 나 <forward dev='eno1'/> 처럼 mode 가 없으면 nat 이다. net-define 한 뒤 virsh net-dumpxml 로 보면 mode='nat' 이 채워져 나온다\n"
     "# forward 가 아예 없으면 격리 네트워크다. VM 끼리와 호스트까지만 통한다\n"
     "# bridge 모드는 libvirt 가 만들지 않은 호스트 브리지를 그대로 쓰므로 ip·dhcp 가 없다",
     pl(G1),
     [chk('/tmp/modes.txt 의 이름과 모드가 맞다', same_set('/tmp/modes.txt', '/var/tmp/.lab_modes'))])

# ---------------------------------------------------------------- 2 route 모드의 돌아오는 경로
G2 = HEAD + r'''
my $p = (24, 25, 26)[int rand 3];
my %mask = (24 => '255.255.255.0', 25 => '255.255.255.128', 26 => '255.255.255.192');
my $blk = 2 ** (32 - $p);
my ($b, $c) = (20 + int rand 200, 1 + int rand 250);
my $d = $blk * int rand(256 / $blk);
my $gw = "10.$b.$c." . ($d + 1);
my $h = 10 + int rand 200;
my $lan = (qw(eno1 eno2))[int rand 2];
my $vb = 'virbr' . (2 + int rand 6);
wf('/srv/net/routed.xml', net('routed', "  <forward mode='route' dev='$lan'/>\n", $vb, $gw, $mask{$p}, "10.$b.$c." . ($d + 10), "10.$b.$c." . ($d + $blk - 2)));
my $oth = $lan eq 'eno1' ? 'eno2' : 'eno1';
wf('/srv/net/host-addr.txt', "# 이 KVM 호스트의 ip -4 addr 출력\n"
  . "1: lo: <LOOPBACK,UP,LOWER_UP> mtu 65536 qdisc noqueue state UNKNOWN group default qlen 1000\n    inet 127.0.0.1/8 scope host lo\n       valid_lft forever preferred_lft forever\n"
  . "2: $lan: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc mq state UP group default qlen 1000\n    inet 198.51.100.$h/24 brd 198.51.100.255 scope global $lan\n       valid_lft forever preferred_lft forever\n"
  . "3: $oth: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc mq state UP group default qlen 1000\n    inet 172.16.40." . (10 + int rand 200) . "/24 brd 172.16.40.255 scope global $oth\n       valid_lft forever preferred_lft forever\n"
  . "5: virbr0: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc noqueue state UP group default qlen 1000\n    inet 192.168.122.1/24 brd 192.168.122.255 scope global virbr0\n       valid_lft forever preferred_lft forever\n"
  . "8: $vb: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 qdisc noqueue state UP group default qlen 1000\n    inet $gw/$p scope global $vb\n       valid_lft forever preferred_lft forever\n");
wf('/var/tmp/.lab_route', "10.$b.$c.$d/$p 198.51.100.$h\n");
'''

C2 = r'''use strict;
sub slurp { open my $f, '<', $_[0] or exit 1; local $/; <$f> }
my ($net, $via) = split ' ', slurp('/var/tmp/.lab_route');
my $t = slurp('/tmp/upstream.txt'); $t =~ s/\\\n[ \t]*//g;
my @l = grep { !/^\s*(#|$)/ } split /\n/, $t;
exit 1 unless @l == 1;
my @w = split ' ', $l[0];
shift @w if @w && $w[0] eq 'sudo';
exit 1 unless @w && shift(@w) eq 'ip';
shift @w if @w && $w[0] eq '-4';
exit 1 unless @w && shift(@w) =~ /^r(o(u(te?)?)?)?$/;
exit 1 unless @w && shift(@w) =~ /^(a|ad|add|replace)$/;
my ($dst, $gw);
while (@w) {
    my $a = shift @w;
    if ($a eq 'via') { $gw = shift @w }
    elsif ($a =~ /^(dev|metric|proto|onlink|table)$/) { shift @w unless $a eq 'onlink' }
    elsif ($a eq 'to') { $dst = shift @w }
    elsif (!defined $dst) { $dst = $a }
    else { exit 1 }
}
exit(defined $dst && defined $gw && $dst eq $net && $gw eq $via ? 0 : 1);
'''

b.nt('route 모드 망의 응답이 돌아오게 하기',
     f'`{N}/routed.xml` 은 NAT 없이 호스트가 라우팅만 해 주는 **route 모드** 네트워크입니다. 이 망의 VM 이 LAN 으로 패킷을 보내면 나가기는 하는데, '
     'LAN 라우터가 이 망으로 돌아오는 길을 몰라 응답이 오지 않습니다.\n\n'
     f'LAN 라우터에 넣을 경로 명령 한 줄을 `/tmp/upstream.txt` 에 적으세요. 꼴은 `ip route add <VM 망 대역>/<접두사 길이> via <KVM 호스트의 LAN 쪽 주소>` 입니다. '
     f'호스트의 주소는 `{N}/host-addr.txt`(`ip -4 addr` 출력)에 있고, LAN 쪽 인터페이스는 XML 의 forward 에 적혀 있습니다.',
     'VM 망 대역은 ip 요소의 address 와 netmask 로 셉니다. netmask 가 255.255.255.0 이 아니면 대역의 시작 주소와 접두사 길이가 달라집니다. '
     '라우터가 패킷을 넘길 곳은 라우터와 같은 LAN 에 있는 주소여야 합니다.',
     f"grep -n 'forward\\|ip address' {N}/routed.xml; cat {N}/host-addr.txt\n"
     "lan=$(sed -n \"s/.*<forward[^>]*dev='\\([^']*\\)'.*/\\1/p\" " + N + "/routed.xml)\n"
     "net=$(awk -F\"'\" '/<ip address/{split($2,a,\".\"); split($4,m,\".\"); b=256-m[4]; p=24; x=m[4]; while(x>0){p++; x=(x*2)%256}; print a[1]\".\"a[2]\".\"a[3]\".\"(a[4]-a[4]%b)\"/\"p}' " + N + "/routed.xml)\n"
     "host=$(awk -v l=$lan '$1==\"inet\" && $NF==l {sub(/\\/.*/, \"\", $2); print $2}' " + N + "/host-addr.txt)\n"
     "echo \"ip route add $net via $host\" > /tmp/upstream.txt\ncat /tmp/upstream.txt\n\n"
     "# 255.255.255.128 은 /25, 255.255.255.192 는 /26 이다. 대역 시작 주소는 게이트웨이 주소를 블록 크기(128, 64)로 내린 값이다\n"
     "# via 에 virbr 주소를 쓰면 라우터가 그 주소에 닿지 못한다. 라우터와 같은 LAN 에 있는 호스트 주소로 보내야 호스트가 virbr 로 넘긴다\n"
     "# nat 모드라면 이 경로가 필요 없다. 호스트 주소로 바꿔 나가므로 응답이 호스트로 돌아오기 때문이다",
     pl(G2),
     [chk('/tmp/upstream.txt 가 VM 망을 호스트로 보내는 경로 명령 한 줄이다', pl(C2))])

# ---------------------------------------------------------------- 3 bridge 모드 네트워크
G3 = HEAD + r'''
my @br = shuffle qw(br0 br1 br-lan);
my @ob = shuffle qw(br-mgmt br-stor);
my ($lanif, $oif) = shuffle qw(eno1 eno2);
my @m = map { '3c:ec:ef:' . join ':', map { sprintf '%02x', int rand 256 } 1 .. 3 } 1 .. 4;
wf('/srv/net/host-links.txt', "# ip -br link\n"
  . sprintf("%-16s %-14s %s %s\n", 'lo', 'UNKNOWN', '00:00:00:00:00:00', '<LOOPBACK,UP,LOWER_UP>')
  . sprintf("%-16s %-14s %s %s\n", 'eno1', 'UP', $m[0], '<BROADCAST,MULTICAST,UP,LOWER_UP>')
  . sprintf("%-16s %-14s %s %s\n", 'eno2', 'UP', $m[1], '<BROADCAST,MULTICAST,UP,LOWER_UP>')
  . sprintf("%-16s %-14s %s %s\n", $br[0], 'UP', $m[$lanif eq 'eno1' ? 0 : 1], '<BROADCAST,MULTICAST,UP,LOWER_UP>')
  . sprintf("%-16s %-14s %s %s\n", $ob[0], 'UP', $m[$lanif eq 'eno1' ? 1 : 0], '<BROADCAST,MULTICAST,UP,LOWER_UP>')
  . sprintf("%-16s %-14s %s %s\n", 'virbr0', 'UP', '52:54:00:' . join(':', map { sprintf '%02x', int rand 256 } 1 .. 3), '<BROADCAST,MULTICAST,UP,LOWER_UP>')
  . "\n# bridge link\n"
  . "2: eno1: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 master " . ($lanif eq 'eno1' ? $br[0] : $ob[0]) . " state forwarding priority 32 cost 4\n"
  . "3: eno2: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu 1500 master " . ($lanif eq 'eno2' ? $br[0] : $ob[0]) . " state forwarding priority 32 cost 4\n");
wf('/srv/net/ticket.txt', "VM 을 서버 LAN 에 바로 붙일 libvirt 네트워크를 정의한다\n- 네트워크 이름: host-bridge\n- 서버 LAN 은 $lanif 에 연결돼 있다. $lanif 는 이미 호스트 브리지에 들어 있다\n"
  . "- VM 주소는 LAN 의 DHCP 서버가 준다 (libvirt 가 주소·DHCP 를 맡지 않는다)\n- 저장할 곳: /srv/net/host-bridge.xml\n");
wf('/var/tmp/.lab_br', "$br[0]\n");
'''

C3_HEAD = r'''use strict;
sub slurp { open my $f, '<', $_[0] or exit 1; local $/; <$f> }
my ($br) = split /\n/, slurp('/var/tmp/.lab_br');
my $t = slurp('/srv/net/host-bridge.xml');
$t =~ s/<!--.*?-->//gs; $t =~ s/"/'/g; $t =~ s/\s+/ /g; $t =~ s/\s*([<>])\s*/$1/g; $t =~ s/\s*(\/?>)/$1/g;
'''
C3a = C3_HEAD + r'''
exit 1 unless $t =~ m{^<network( [^>]*)?>.*</network>$} && $t =~ m{<name>host-bridge</name>};
my @f = $t =~ m{(<forward\b[^>]*>)}g;
exit(@f == 1 && $f[0] =~ / mode='bridge'/ ? 0 : 1);
'''
C3b = C3_HEAD + r'''
my @b = $t =~ m{(<bridge\b[^>]*>)}g;
exit 1 unless @b == 1 && $b[0] =~ / name='\Q$br\E'/ && $b[0] !~ /\b(stp|delay)=/;
exit($t =~ /<(ip|dhcp)\b/ ? 1 : 0);
'''

b.nt('호스트 브리지를 쓰는 bridge 모드 네트워크 쓰기',
     f'`{N}/ticket.txt` 대로 VM 을 서버 LAN 에 바로 붙이는 libvirt 네트워크 `host-bridge` 를 정의하려 합니다. 호스트의 링크 상태는 `{N}/host-links.txt` 에 있습니다.\n\n'
     f'**forward 모드가 bridge 인** 네트워크 XML 을 `{N}/host-bridge.xml` 에 쓰세요. 서버 LAN 이 연결된 인터페이스가 들어 있는 **이미 있는 호스트 브리지**를 씁니다.',
     '`bridge link` 출력의 `master` 가 그 인터페이스가 들어 있는 브리지입니다. 앞 퀴즈에서 본 것처럼 bridge 모드에서는 libvirt 가 그 브리지를 직접 관리하지 않으므로 '
     '브리지의 `stp`·`delay` 를 정하지 않고, 주소와 DHCP 도 libvirt 가 맡지 않습니다. 네트워크 XML 의 큰 꼴은 이름·forward·bridge 요소입니다.',
     f"cat {N}/ticket.txt {N}/host-links.txt\n"
     f"lan=$(sed -n 's/^- 서버 LAN 은 \\([^ ]*\\) 에.*/\\1/p' {N}/ticket.txt)\n"
     f"br=$(awk -v l=\"$lan:\" '$2==l {{for(i=1;i<NF;i++) if($i==\"master\") print $(i+1)}}' {N}/host-links.txt)\n"
     f"printf \"<network>\\n  <name>host-bridge</name>\\n  <forward mode='bridge'/>\\n  <bridge name='%s'/>\\n</network>\\n\" \"$br\" > {N}/host-bridge.xml\n"
     f"cat {N}/host-bridge.xml\n\n"
     "# 실제 서버에서는 virsh net-define /srv/net/host-bridge.xml; virsh net-start host-bridge; virsh net-autostart host-bridge\n"
     "# VM 쪽은 <interface type='network'><source network='host-bridge'/> 로 붙인다. 브리지 이름이 바뀌어도 네트워크 정의 하나만 고치면 된다\n"
     "# virbr0 은 libvirt 가 만든 default 망의 브리지라 LAN 과 이어져 있지 않다",
     pl(G3),
     [chk('이름이 host-bridge 이고 forward 모드가 bridge 다', pl(C3a)),
      chk('LAN 쪽 호스트 브리지를 쓰고, libvirt 가 맡지 않는 설정이 없다', pl(C3b))])

# ---------------------------------------------------------------- 4 빠진 MASQUERADE
G4 = HEAD + r'''
my @n = (shuffle qw(backend lab build office guest pxe))[0 .. 3];
my @c = nets24(4);
# n[0], n[1] 은 nat, n[2] 는 route, n[3] 은 격리. default 도 nat
my %sub = (default => '192.168.122.0/24');
wf('/srv/net/default.xml', net('default', $NAT, 'virbr0', '192.168.122.1', '255.255.255.0', '192.168.122.2', '192.168.122.254'));
my @fwd = ($NAT, $NAT, "  <forward mode='route' dev='eno1'/>\n", '');
for my $k (0 .. 3) {
    wf("/srv/net/$n[$k].xml", net($n[$k], $fwd[$k], 'virbr' . ($k + 1), "192.168.$c[$k].1", '255.255.255.0', "192.168.$c[$k].100", "192.168.$c[$k].200"));
    $sub{$n[$k]} = "192.168.$c[$k].0/24";
}
my @nat = shuffle('default', @n[0, 1]);
my $bad = $nat[int rand 3];
my $o = "# 이 KVM 호스트의 iptables -t nat -S 출력\n-P PREROUTING ACCEPT\n-P INPUT ACCEPT\n-P OUTPUT ACCEPT\n-P POSTROUTING ACCEPT\n-N LIBVIRT_PRT\n-A POSTROUTING -j LIBVIRT_PRT\n";
for my $x (@nat) {
    my $s = $sub{$x};
    $o .= "-A LIBVIRT_PRT -s $s -d 224.0.0.0/24 -j RETURN\n-A LIBVIRT_PRT -s $s -d 255.255.255.255/32 -j RETURN\n";
    next if $x eq $bad;
    $o .= "-A LIBVIRT_PRT -s $s ! -d $s -p tcp -j MASQUERADE --to-ports 1024-65535\n-A LIBVIRT_PRT -s $s ! -d $s -p udp -j MASQUERADE --to-ports 1024-65535\n"
        . "-A LIBVIRT_PRT -s $s ! -d $s -j MASQUERADE\n";
}
wf('/srv/net/iptables-nat.txt', $o);
wf('/var/tmp/.lab_bad', "$bad\n");
'''

b.nt('NAT 규칙이 빠진 망 찾기',
     '누군가 호스트에서 방화벽 정리 스크립트를 돌린 뒤로, 가상 네트워크 하나의 VM 들이 바깥으로 나가지 못합니다. '
     f'이 호스트의 네트워크 정의(`virsh net-dumpxml` 결과)는 `{N}/*.xml` 에, NAT 표는 `{N}/iptables-nat.txt`(`iptables -t nat -S` 출력)에 있습니다.\n\n'
     'libvirt 는 nat 모드 네트워크를 시작할 때 `LIBVIRT_PRT` 사슬에 그 망의 대역에서 나가는 패킷을 호스트 주소로 바꾸는 `MASQUERADE` 규칙을 넣습니다. '
     '**nat 모드인데 이 규칙이 빠진 네트워크**의 이름을 `/tmp/broken-nat.txt` 에 쓰세요.',
     '먼저 nat 모드인 네트워크만 골라 각각의 대역(ip address·netmask)을 셉니다. 그 대역을 `-s` 로 가진 줄 중에 `-j MASQUERADE` 로 끝나는 것이 있는지 봅니다. '
     '같은 대역의 다른 줄(RETURN)만 남아 있을 수도 있습니다. route 모드와 격리 네트워크에는 원래 MASQUERADE 가 없습니다.',
     f"cd {N}; grep -H \"<forward\\|ip address\" *.xml; cat iptables-nat.txt\n"
     "for f in *.xml; do\n"
     "  grep -q \"<forward mode='nat'\" $f || continue\n"
     "  s=$(awk -F\"'\" '/<ip address/{split($2,a,\".\"); print a[1]\".\"a[2]\".\"a[3]\".0/24\"}' $f)\n"
     "  grep -q -- \"-s $s .*-j MASQUERADE\" iptables-nat.txt || sed -n 's|.*<name>\\(.*\\)</name>.*|\\1|p' $f\n"
     "done > /tmp/broken-nat.txt\ncat /tmp/broken-nat.txt\n\n"
     "# MASQUERADE 가 없으면 VM 의 사설 주소 그대로 밖으로 나가고, 바깥에서는 그 주소로 응답을 돌려보낼 수 없다\n"
     "# libvirt 는 네트워크를 시작할 때 규칙을 넣으므로, 그 네트워크를 다시 시작(virsh net-destroy·net-start)하면 보통 다시 생긴다. 붙어 있던 VM 의 연결이 끊길 수 있어 시간을 잡는다\n"
     "# 호스트의 방화벽을 다시 읽는 스크립트가 libvirt 규칙을 지우지 않게 하는 것이 근본 대책이다",
     pl(G4),
     [chk('/tmp/broken-nat.txt 의 이름이 맞다', '[ -s /var/tmp/.lab_bad ] && [ "$(grep -c . /tmp/broken-nat.txt)" = 1 ] && [ "$(tr -d "[:space:]" < /tmp/broken-nat.txt)" = "$(tr -d "[:space:]" < /var/tmp/.lab_bad)" ]')])

# ---------------------------------------------------------------- 5 default 의 주소와 DHCP 크기
G5 = HEAD + r'''
my $p23 = rand() < 0.5;
my ($mask, @r);
my $hosts = '';
if ($p23) {
    $mask = '255.255.254.0';
    my ($x, $y) = (100 + int rand 150, 10 + int rand 190);
    push @r, ["192.168.122.$x", "192.168.123.$y", 256 - $x + $y + 1];
    $hosts .= "      <host mac='" . mac() . "' name='db01' ip='192.168.122." . (10 + int rand 80) . "'/>\n";
} else {
    $mask = '255.255.255.0';
    my $s1 = 20 + int rand 40; my $e1 = $s1 + 10 + int rand 50; my $s2 = $e1 + 10 + int rand 30; my $e2 = $s2 + 10 + int rand(254 - $s2 - 10);
    push @r, ["192.168.122.$s1", "192.168.122.$e1", $e1 - $s1 + 1], ["192.168.122.$s2", "192.168.122.$e2", $e2 - $s2 + 1];
    $hosts .= "      <host mac='" . mac() . "' name='db01' ip='192.168.122." . (2 + int rand 15) . "'/>\n";
}
my $tot = 0; $tot += $_->[2] for @r;
wf('/srv/net/default.xml', "<network>\n  <name>default</name>\n  <uuid>" . uuid() . "</uuid>\n$NAT  <bridge name='virbr0' stp='on' delay='0'/>\n  <mac address='" . mac() . "'/>\n"
   . "  <ip address='192.168.122.1' netmask='$mask'>\n    <dhcp>\n" . join('', map { "      <range start='$_->[0]' end='$_->[1]'/>\n" } @r) . $hosts
   . "    </dhcp>\n  </ip>\n</network>\n");
wf('/var/tmp/.lab_v0', '192.168.122.1/' . ($p23 ? 23 : 24) . "\n");
wf('/var/tmp/.lab_n', "$tot\n");
'''

b.nt('default 망의 호스트 주소와 DHCP 범위 크기',
     f'이 호스트의 default 네트워크는 설치 때 값에서 바뀌었습니다. `{N}/default.xml`(`virsh net-dumpxml default` 결과)을 보고 두 값을 저장하세요.\n\n'
     '- `/tmp/virbr0.txt`: 호스트 쪽 브리지 `virbr0` 에 붙는 주소를 `주소/접두사길이` 꼴로 (예: `10.0.0.1/16`)\n'
     '- `/tmp/dhcp-size.txt`: DHCP 범위(`range`)들로 VM 에 나눠 줄 수 있는 주소의 개수 (숫자만, 시작·끝 주소 포함)',
     'ip 요소의 address 가 virbr0 의 주소이고, netmask 를 접두사 길이로 바꿉니다(255 하나가 8). 범위가 둘 이상이면 모두 더하고, '
     '세 번째 숫자가 바뀌는 범위는 세 번째 숫자 하나가 256 개라는 것을 생각합니다. 고정 할당(`host`)은 범위가 아닙니다.',
     f"grep -n 'ip address\\|range\\|host ' {N}/default.xml\n"
     f"awk -F\"'\" '/<ip address/{{split($4,m,\".\"); p=0; for(i=1;i<=4;i++){{x=m[i]; while(x>0){{p++; x=(x*2)%256}}}}; print $2\"/\"p}}' {N}/default.xml > /tmp/virbr0.txt\n"
     f"awk -F\"'\" '/<range/{{split($2,a,\".\"); split($4,b,\".\"); n+=(b[3]*256+b[4])-(a[3]*256+a[4])+1}} END{{print n}}' {N}/default.xml > /tmp/dhcp-size.txt\n"
     "cat /tmp/virbr0.txt /tmp/dhcp-size.txt\n\n"
     "# 설치 때 default 는 192.168.122.1/24 에 범위 .2~.254(253개)다. 범위를 줄였다면 VM 이 늘어날 때 주소가 모자랄 수 있다\n"
     "# 고정 할당(host)은 보통 범위 밖에 둔다. 범위 안에 두면 다른 VM 에 먼저 나간 주소와 겹칠 수 있다\n"
     "# 지금 나간 주소는 virsh net-dhcp-leases default 로 본다",
     pl(G5),
     [chk('/tmp/virbr0.txt 의 주소가 맞다', '[ -s /var/tmp/.lab_v0 ] && [ "$(tr -d "[:space:]" < /tmp/virbr0.txt)" = "$(tr -d "[:space:]" < /var/tmp/.lab_v0)" ]'),
      chk('/tmp/dhcp-size.txt 의 개수가 맞다', '[ -s /var/tmp/.lab_n ] && [ "$(grep -c . /tmp/dhcp-size.txt)" = 1 ] && [ "$(tr -d "[:space:]" < /tmp/dhcp-size.txt)" = "$(tr -d "[:space:]" < /var/tmp/.lab_n)" ]')])

b.choice('route 망 대역에 MASQUERADE 가 없는 이유',
         '`iptables -t nat -S` 를 보니 nat 모드 망의 대역에는 `MASQUERADE` 줄이 있는데, route 모드 망의 대역에는 없습니다. 알맞은 설명은 무엇일까요?',
         'route 모드가 패킷의 출발 주소를 어떻게 다루는지 떠올려 보세요.',
         ['route 는 주소를 바꾸지 않고 라우팅만 하므로 NAT 규칙을 넣지 않는다', 'route 망은 꺼져 있을 때만 NAT 규칙이 nat 표에서 빠진다',
          'route 는 open 과 같아서 libvirt 가 어떤 방화벽 규칙도 넣지 않는다', 'iptables -S 는 route 망의 규칙을 nat 표에서 숨겨서 보여 준다'], 0,
         'route 모드는 VM 의 주소를 그대로 둔 채 호스트가 라우팅만 합니다. 그래서 nat 표에 MASQUERADE 가 없고, 바깥 라우터에 돌아오는 경로가 필요합니다. '
         'route 모드에서도 libvirt 는 filter 표에 전달 허용 규칙을 넣습니다. 방화벽 규칙을 전혀 넣지 않는 것은 open 모드입니다.')

b.fill('방화벽 규칙 없이 라우팅만',
       'NAT 없이 라우팅하되, 방화벽은 따로 관리하므로 libvirt 가 **어떤 방화벽 규칙도 넣지 않게** 하려 합니다. 빈칸을 고르세요.',
       'route 와 비슷하지만 규칙을 하나도 넣지 않는 모드입니다.',
       "<forward mode='{0}'/>",
       ['open', 'route', 'nat', 'bridge'], [0],
       'open 은 route 처럼 NAT 없이 라우팅하지만 libvirt 가 방화벽 규칙을 넣지 않습니다. route 는 전달 허용 규칙을 넣고, nat 은 주소 변환 규칙까지 넣으며, '
       'bridge 는 libvirt 가 관리하지 않는 호스트 브리지를 그대로 씁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/net
grep -e '<name>' -e '<forward' *.xml

# forward 줄이 없으면 isolated, forward 는 있는데 mode 가 없으면 nat 다
cat > /tmp/modes.txt <<'EOF'
backend isolated
dmz route
guest bridge
lab nat
mgmt nat
public open
EOF

# <forward/> 나 <forward dev='eno1'/> 처럼 mode 가 없으면 nat 이다. net-define 한 뒤 virsh net-dumpxml 로 보면 mode='nat' 이 채워져 나온다
# forward 가 아예 없으면 격리 네트워크다. VM 끼리와 호스트까지만 통한다
# bridge 모드는 libvirt 가 만들지 않은 호스트 브리지를 그대로 쓰므로 ip·dhcp 가 없다''',
    2: EX + '''grep -e '<forward' -e '<ip address' /srv/net/routed.xml
cat /srv/net/host-addr.txt

# netmask 끝이 192 이면 /26 이고 대역은 256 - 192 = 64 개씩 나뉜다. 129 가 든 칸의 시작 번호를 구한다. 255.255.255.0 은 /24 라 늘 0 이다
echo $((129 / 64 * 64))

# via 는 forward 의 dev(eno1) 에 붙은 호스트 주소다
cat > /tmp/upstream.txt <<'EOF'
ip route add 10.199.38.128/26 via 198.51.100.193
EOF

# 255.255.255.128 은 /25, 255.255.255.192 는 /26 이다. 대역 시작 주소는 게이트웨이 주소를 블록 크기(128, 64)로 내린 값이다
# via 에 virbr 주소를 쓰면 라우터가 그 주소에 닿지 못한다. 라우터와 같은 LAN 에 있는 호스트 주소로 보내야 호스트가 virbr 로 넘긴다
# nat 모드라면 이 경로가 필요 없다. 호스트 주소로 바꿔 나가므로 응답이 호스트로 돌아오기 때문이다''',
    3: EX + '''cat /srv/net/ticket.txt

# eno1 줄의 master 가 우리가 쓸 브리지다
grep master /srv/net/host-links.txt

cat > /srv/net/host-bridge.xml <<'EOF'
<network>
  <name>host-bridge</name>
  <forward mode='bridge'/>
  <bridge name='br1'/>
</network>
EOF

# 실제 서버에서는 virsh net-define /srv/net/host-bridge.xml; virsh net-start host-bridge; virsh net-autostart host-bridge
# VM 쪽은 <interface type='network'><source network='host-bridge'/> 로 붙인다. 브리지 이름이 바뀌어도 네트워크 정의 하나만 고치면 된다
# virbr0 은 libvirt 가 만든 default 망의 브리지라 LAN 과 이어져 있지 않다''',
    4: EX + '''cd /srv/net

# nat 모드인 망의 대역을 보고, MASQUERADE 줄에 그 대역이 있는지 견준다
grep -e '<forward' -e 'ip address' *.xml
grep MASQUERADE iptables-nat.txt

echo office > /tmp/broken-nat.txt

# MASQUERADE 가 없으면 VM 의 사설 주소 그대로 밖으로 나가고, 바깥에서는 그 주소로 응답을 돌려보낼 수 없다
# libvirt 는 네트워크를 시작할 때 규칙을 넣으므로, 그 네트워크를 다시 시작(virsh net-destroy·net-start)하면 보통 다시 생긴다. 붙어 있던 VM 의 연결이 끊길 수 있어 시간을 잡는다
# 호스트의 방화벽을 다시 읽는 스크립트가 libvirt 규칙을 지우지 않게 하는 것이 근본 대책이다''',
    5: EX + '''grep -e 'ip address' -e '<range' /srv/net/default.xml

# netmask 를 접두사 길이로 바꾼다. 255 는 8, 254 는 7, 0 은 0 으로 세어 더한다. 255.255.255.0 은 24, 255.255.254.0 은 23 이다
echo 192.168.122.1/23 > /tmp/virbr0.txt

# 범위마다 (끝 - 시작 + 1) 을 구해 더한다. 범위가 둘이면 두 번 구해 더한다. 세 번째 숫자 하나는 주소 256개다
echo $(((123 * 256 + 48 - 122 * 256 - 123 + 1))) > /tmp/dhcp-size.txt
cat /tmp/dhcp-size.txt

# 설치 때 default 는 192.168.122.1/24 에 범위 .2~.254(253개)다. 범위를 줄였다면 VM 이 늘어날 때 주소가 모자랄 수 있다
# 고정 할당(host)은 보통 범위 밖에 둔다. 범위 안에 두면 다른 VM 에 먼저 나간 주소와 겹칠 수 있다
# 지금 나간 주소는 virsh net-dhcp-leases default 로 본다''',
})

if __name__ == '__main__':
    preview(b)
