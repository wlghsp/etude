import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1385: 가상화 단원 48(가상화 기초) 쉬운 실습 — 퀴즈 407(libvirt 메모리와 공유: memory·currentMemory·hugepages, numatune, virtiofs) 바로 뒤에 둔다.
#   실습 5개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 가상화는 실습 비율(문제 기준) 37.1% 로 다른 비공개 분야보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 407 은 virtiofs(전제: 공유 메모리, 마운트 태그, 게스트 마운트)와 maxMemory 를 퀴즈로만 다룬다.
#   같은 단원의 실습 1014 는 vcpupin·numatune·hugepages·currentMemory, 1280 은 quota·iothread·balloon 이라 virtiofs·메모리 핫플러그는 손으로 해 본 적이 없다.
# 주제: 1) 도메인 XML 에 virtiofs 공유 넣기(memoryBacking 공유 메모리 + filesystem), 2) 공유 디렉터리 둘을 게스트 fstab 에 태그로 적기,
#   3) 공유 메모리가 없어 virtiofs 로 못 뜨는 VM 가리기(memfd·hugepages·numa memAccess·private), 4) 메모리 핫플러그 준비(maxMemory slots + NUMA 셀),
#   5) DIMM 하나를 더 꽂을 수 있는 VM 고르고 attach-device 용 DIMM XML 쓰기.
# 겹침 점검: 가상화 분야 전체 실습 제목 + new_sets·migrations 를 virtiofs·memoryBacking·memfd·"access mode"·memAccess·filesystem·maxMemory·
#   "model='dimm'"·slots·핫플러그·hotplug·"공유 디렉터리"·fstab 로 grep 했다. virtiofs·maxMemory·dimm 은 실습에 없다(퀴즈 407 뿐).
#   1014:3 은 hugepages 로 메모리 받기(memoryBacking 의 hugepages)·4 는 currentMemory, 1138:2 는 virtio 로 바꾼 뒤 게스트 fstab(장치 이름) 이라
#   여기서는 hugepages 를 virtiofs 의 공유 메모리 조건으로만, fstab 은 virtiofs 태그 줄로만 다룬다.
# 샌드박스 linux(etude-linux): libvirt 가 없다. 정의 파일과 게스트 디스크 안 파일(일반 디렉터리)을 읽고 고치는 방식. 채점은 perl 정규식으로 구조를 본다(xmllint 없음).
# 기대값은 /var/tmp/.lab_* 에 남긴다(위협 모델 안). 이름·크기·태그는 매번 바꾼다.

V = '/srv/vm'


def pl(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | perl -"


def same(f, e):
    # 빈 줄·줄 끝 공백을 무시하고, 칸 사이 공백을 하나로 맞춘 뒤 정렬해서 비교한다
    return (f'[ -s {e} ] && [ "$(grep -v "^[[:space:]]*$" {f} | sed "s/[[:space:]][[:space:]]*/ /g; s/^ //; s/ $//" | sort)" = "$(sort {e})" ]')


HEAD = r'''use strict; use warnings; use List::Util qw(shuffle sum); umask 022;
system('rm -rf /srv/vm /srv/share /var/tmp/.lab_* /tmp/*.txt /tmp/*.xml /tmp/*.j; mkdir -p /srv/vm/qemu');
sub wf { my ($p, $t) = @_; open my $f, '>', $p or die "$p: $!"; print $f $t; close $f }
sub hx { my $n = shift; join '', map { sprintf '%x', int rand 16 } 1 .. $n }
sub uuid { join '-', hx(8), hx(4), '4' . hx(3), (qw(8 9 a b))[int rand 4] . hx(3), hx(12) }
sub mac { sprintf '52:54:00:%02x:%02x:%02x', map { int rand 256 } 1 .. 3 }
my @POOL = qw(web01 web02 api01 api02 db01 db02 mon01 ci01 log01 cache01 mail01 git01 wiki01 build01 vpn01 dns01 mq01 auth01);
# %o: mem(KiB), cpu, top(메모리 줄 뒤에 넣을 것), cpux(cpu 요소), dev(장치 끝에 넣을 것)
sub dom {
    my ($n, %o) = @_; my $m = $o{mem} // 4194304;
    "<domain type='kvm'>\n  <name>$n</name>\n  <uuid>" . uuid() . "</uuid>\n  <memory unit='KiB'>$m</memory>\n  <currentMemory unit='KiB'>$m</currentMemory>\n"
  . ($o{top} // '') . "  <vcpu placement='static'>" . ($o{cpu} // 2) . "</vcpu>\n  <os>\n    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>\n    <boot dev='hd'/>\n  </os>\n"
  . "  <features>\n    <acpi/>\n    <apic/>\n  </features>\n" . ($o{cpux} // "  <cpu mode='host-model' check='partial'/>\n")
  . "  <devices>\n    <emulator>/usr/bin/qemu-system-x86_64</emulator>\n    <disk type='file' device='disk'>\n      <driver name='qemu' type='qcow2'/>\n"
  . "      <source file='/var/lib/libvirt/images/$n.qcow2'/>\n      <target dev='vda' bus='virtio'/>\n    </disk>\n"
  . "    <interface type='network'>\n      <mac address='" . mac() . "'/>\n      <source network='default'/>\n      <model type='virtio'/>\n    </interface>\n"
  . ($o{dev} // '') . "  </devices>\n</domain>\n";
}
sub fs { my ($src, $tag) = @_; "    <filesystem type='mount' accessmode='passthrough'>\n      <driver type='virtiofs'/>\n      <source dir='$src'/>\n      <target dir='$tag'/>\n    </filesystem>\n" }
'''

XMLP = r'''
sub slurp { open my $f, '<', $_[0] or exit 1; local $/; <$f> }
sub attrs { my %a; my $s = shift; while ($s =~ /([\w:-]+)\s*=\s*(['"])(.*?)\2/gs) { $a{$1} = $3 } \%a }
sub kib { my ($v, $u) = @_; $u //= 'KiB'; my %f = (b => 1 / 1024, bytes => 1 / 1024, k => 1, kib => 1, kb => 1000 / 1024, m => 1024, mib => 1024, mb => 1e6 / 1024,
          g => 1048576, gib => 1048576, gb => 1e9 / 1024); my $k = $f{lc $u}; exit 1 unless defined $k; $v * $k }
sub norm { my $x = shift; $x =~ s/<!--.*?-->//gs; $x =~ s/>\s+</></g; $x =~ s/^\s+|\s+$//g; $x =~ s/"/'/g; $x }
'''

b = SetBuilder(1385, 'VM 메모리와 공유 손연습: virtiofs 로 호스트 디렉터리 공유, 게스트 fstab, 공유 메모리가 없는 VM, 메모리 핫플러그 준비, DIMM 꽂을 VM',
               '앞 퀴즈에서 본 virtiofs 와 maxMemory 를 도메인 XML 로 직접 다룹니다. 호스트 디렉터리를 virtiofs 로 VM 에 공유하고, 게스트 fstab 에 태그로 마운트를 적고, '
               '공유 메모리가 없어 virtiofs 로 뜨지 못할 VM 을 가리고, 끄지 않고 메모리를 늘릴 수 있게 maxMemory·NUMA 셀을 넣고, DIMM 을 더 꽂을 수 있는 VM 을 고릅니다. '
               '이 실습 장비에는 libvirt 가 없어 실제 서버의 파일 꼴로 합니다.',
               'linux', '가상화', 48, 0, '📂',
               [{"title": "libvirt: Sharing files with Virtiofs", "url": "https://libvirt.org/kbase/virtiofs.html"},
                {"title": "libvirt: Domain XML format (Memory Allocation, Memory devices)", "url": "https://libvirt.org/formatdomain.html#memory-allocation"},
                {"title": "virtiofs: shared file system for virtual machines", "url": "https://virtio-fs.gitlab.io/"}], 1385)
b.use_case = '호스트 디렉터리를 VM 에 바로 붙여 쓰고 싶을 때, VM 을 끄지 않고 메모리를 늘려야 할 때 도메인 XML 을 실수 없이 준비할 수 있어요.'

# ---------------------------------------------------------------- 1 virtiofs 공유 넣기
G1 = HEAD + r'''
my $n = (shuffle @POOL)[0]; my $p = (shuffle qw(reports datasets build-cache assets models))[0];
my $tag = (shuffle qw(share0 hostdata projfs labshare))[0] . (int rand 9);
system("mkdir -p /srv/share/$p");
wf("/srv/vm/qemu/$n.xml", dom($n, mem => 1048576 * (2 + 2 * int rand 3)));
wf('/srv/vm/ticket.txt', "VM: $n (정의: /srv/vm/qemu/$n.xml, 지금 꺼져 있음)\n- 호스트 디렉터리 /srv/share/$p 를 virtiofs 로 이 VM 에 공유한다\n- 마운트 태그: $tag\n");
open my $f, '<', "/srv/vm/qemu/$n.xml"; local $/; my $x = <$f>;
$x =~ s/>\s+</></g; $x =~ s/^\s+|\s+$//g;
wf('/var/tmp/.lab_v1', "$n\n/srv/share/$p\n$tag\n$x\n");
'''

C1 = XMLP + r'''
my ($n, $src, $tag, $orig) = split /\n/, slurp('/var/tmp/.lab_v1'), 4; chomp $orig;
my $x = slurp("/srv/vm/qemu/$n.xml"); $x =~ s/<!--.*?-->//gs;
exit 1 unless $x =~ m{^\s*<domain\b[^>]*>(.*)</domain>\s*$}s;
my $dom = $1;
my ($dev) = $dom =~ m{<devices>(.*)</devices>}s; exit 1 unless defined $dev;
(my $top = $dom) =~ s{<devices>.*</devices>}{}s;
# 공유 메모리: 도메인 바로 아래 memoryBacking 의 access shared, 또는 NUMA 셀 memAccess shared
my $ok = 0;
if ($top =~ m{<memoryBacking>(.*?)</memoryBacking>}s) { my $mb = $1; $ok = 1 if $mb =~ m{<access\b[^>]*mode\s*=\s*['"]shared['"]} }
$ok = 1 if $top =~ m{<cell\b[^>]*memAccess\s*=\s*['"]shared['"]};
exit 1 unless $ok;
my @fs = $dev =~ m{<filesystem\b([^>]*)>(.*?)</filesystem\s*>}gs;
exit 1 unless @fs == 2;
my ($fa, $fb) = (attrs($fs[0]), $fs[1]);
exit 1 if defined $fa->{type} && $fa->{type} ne 'mount';
exit 1 if defined $fa->{accessmode} && $fa->{accessmode} ne 'passthrough';
exit 1 unless $fb =~ m{<driver\b[^>]*type\s*=\s*['"]virtiofs['"]};
exit 1 unless $fb =~ m{<source\b([^>]*)/?>} && (attrs($1)->{dir} // '') =~ m{^\Q$src\E/?$};
exit 1 unless $fb =~ m{<target\b([^>]*)/?>} && (attrs($1)->{dir} // '') eq $tag;
# 넣은 것을 빼면 원래와 같아야 한다
(my $y = $x) =~ s{\s*<memoryBacking>.*?</memoryBacking>}{}s; $y =~ s{\s*<filesystem\b.*?</filesystem\s*>}{}s;
$y =~ s/>\s+</></g; $y =~ s/^\s+|\s+$//g; $y =~ s/"/'/g;
exit($y eq $orig ? 0 : 1);
'''

b.nt('virtiofs 로 호스트 디렉터리를 VM 에 공유하기',
     'virtiofs 는 호스트 디렉터리를 VM 안에서 파일시스템처럼 마운트하게 해 줍니다. 앞 퀴즈에서 본 것처럼 도메인 XML 에 두 가지가 필요합니다.\n\n'
     '- 도메인 바로 아래(`<devices>` 밖)에 **공유 메모리**: `<memoryBacking>` 안에 `<source type=\'memfd\'/>` 와 `<access mode=\'shared\'/>`\n'
     '- `<devices>` 안에 `<filesystem type=\'mount\' accessmode=\'passthrough\'>` 와 그 안의 `<driver type=\'virtiofs\'/>`, `<source dir=\'호스트 경로\'/>`, `<target dir=\'마운트 태그\'/>`\n\n'
     f'`{V}/ticket.txt` 의 요청대로 정의 파일을 고치세요. 이 두 가지만 넣고 다른 부분은 그대로 둡니다. (실제 서버라면 `virsh edit` 으로 고칩니다.)',
     '`<target dir>` 에는 게스트 쪽 경로가 아니라 **태그 이름**을 씁니다. 새 줄은 편집기나 `sed -i \'/찾을 줄/a 넣을 줄\' 파일` 로 넣을 수 있습니다(예: `/<\\/interface>/a`).',
     "cat /srv/vm/ticket.txt; f=$(ls /srv/vm/qemu/*.xml)\n"
     "src=$(sed -n 's/.*호스트 디렉터리 \\([^ ]*\\) .*/\\1/p' /srv/vm/ticket.txt); tag=$(sed -n 's/^- 마운트 태그: //p' /srv/vm/ticket.txt)\n"
     "sed -i \"/<\\/currentMemory>/a \\  <memoryBacking>\\n    <source type='memfd'/>\\n    <access mode='shared'/>\\n  </memoryBacking>\" $f\n"
     "sed -i \"/<\\/interface>/a \\    <filesystem type='mount' accessmode='passthrough'>\\n      <driver type='virtiofs'/>\\n      <source dir='$src'/>\\n      <target dir='$tag'/>\\n    </filesystem>\" $f\n"
     "cat $f\n\n"
     "# virtiofsd 데몬이 호스트 쪽에서 파일을 읽고 쓰고, 게스트와는 공유 메모리로 데이터를 주고받는다. 그래서 VM 메모리가 공유 가능해야 한다\n"
     "# 실제 서버: virsh edit VM 으로 고친 뒤 VM 을 껐다 켠다. Ubuntu 22.04 는 virtiofsd 가 qemu-system-common 에 들어 있다(/usr/lib/qemu/virtiofsd)\n"
     "# 게스트 안에서는 mount -t virtiofs 태그 /마운트지점 으로 붙인다(다음 문제)",
     pl(G1),
     [chk('정의에 공유 메모리와 virtiofs 공유가 요청대로 있고 나머지는 그대로다', pl(C1))])

# ---------------------------------------------------------------- 2 게스트 fstab
G2 = HEAD + r'''
my $n = (shuffle @POOL)[0];
my @src = (shuffle qw(/srv/share/logs-archive /srv/share/datasets /srv/share/build-cache /srv/share/reports))[0 .. 1];
my @tag = map { (shuffle qw(fs_a fs_b share1 share2 hostfs0 hostfs1 vfs0 vfs1))[$_] } 0 .. 1; $tag[1] = $tag[0] . 'x' if $tag[0] eq $tag[1];
my @mnt = (shuffle qw(/data /mnt/archive /srv/cache /opt/reports))[0 .. 1];
wf("/srv/vm/qemu/$n.xml", dom($n, top => "  <memoryBacking>\n    <source type='memfd'/>\n    <access mode='shared'/>\n  </memoryBacking>\n", dev => fs($src[0], $tag[0]) . fs($src[1], $tag[1])));
my $G = "/srv/vm/guest-$n";
system("mkdir -p $G/etc $G/mnt $G/srv $G/opt $G/home");
my $fstab = "# /etc/fstab: static file system information.\n#\n# <file system> <mount point>   <type>  <options>       <dump>  <pass>\n"
          . "UUID=" . uuid() . " /               ext4    errors=remount-ro 0       1\nUUID=" . uuid() . " none            swap    sw              0       0\n";
wf("$G/etc/fstab", $fstab);
wf('/srv/vm/ticket.txt', "VM: $n (정의: /srv/vm/qemu/$n.xml, virtiofs 공유 두 개가 이미 들어 있음)\n게스트 디스크를 꺼내 /srv/vm/guest-$n/ 에 풀어 두었음 (게스트의 / 에 해당)\n"
    . "- 호스트 $src[0] -> 게스트 $mnt[0]\n- 호스트 $src[1] -> 게스트 $mnt[1]\n- 부팅할 때 저절로 마운트되게 게스트 fstab 에 적고, 마운트 지점 디렉터리도 만들어 둔다\n");
wf('/var/tmp/.lab_v2', "$n\n$tag[0] $mnt[0]\n$tag[1] $mnt[1]\n");
wf('/var/tmp/.lab_fstab', $fstab);
'''

C2 = r'''use strict;
sub slurp { open my $f, '<', $_[0] or exit 1; local $/; <$f> }
my ($n, @want) = grep { length } split /\n/, slurp('/var/tmp/.lab_v2');
my $G = "/srv/vm/guest-$n";
my $orig = slurp('/var/tmp/.lab_fstab');
my $t = slurp("$G/etc/fstab");
exit 1 unless index($t, $orig) == 0 || do { my %have = map { $_ => 1 } split /\n/, $t; !grep { !$have{$_} } split /\n/, $orig };
my %orig = map { $_ => 1 } split /\n/, $orig;
my @new = grep { !$orig{$_} && !/^\s*(#|$)/ } split /\n/, $t;
exit 1 unless @new == 2;
my %got;
for (@new) {
    my @f = split ' ';
    exit 1 unless @f >= 4 && @f <= 6 && $f[2] eq 'virtiofs';
    (my $m = $f[1]) =~ s{/+$}{}; $got{"$f[0] $m"} = 1;
}
for (@want) { exit 1 unless $got{$_}; my (undef, $m) = split ' '; exit 1 unless -d "$G$m" }
exit 0;
'''

b.nt('virtiofs 공유 두 개를 게스트 fstab 에 적기',
     '게스트는 virtiofs 공유를 장치 이름이 아니라 **마운트 태그**로 찾습니다. 손으로는 `mount -t virtiofs 태그 /마운트지점` 으로 붙이고, 부팅할 때마다 붙이려면 '
     '`/etc/fstab` 에 `태그  /마운트지점  virtiofs  defaults  0  0` 꼴로 적습니다.\n\n'
     f'`{V}/ticket.txt` 의 요청입니다. 어느 태그가 어느 호스트 디렉터리인지는 정의 파일에 있습니다. 게스트의 `/` 는 `{V}/guest-<VM>/` 에 풀어 두었습니다.\n\n'
     '1. 게스트의 `etc/fstab` 끝에 공유마다 한 줄씩, 모두 두 줄을 더하세요. 원래 있던 줄은 그대로 둡니다.\n'
     '2. 두 마운트 지점 디렉터리를 게스트 쪽에 만드세요(예: 게스트의 `/data` 면 `guest-<VM>/data`).',
     '정의의 `<filesystem>` 마다 `<source dir>` 와 `<target dir>` 를 짝지어 보세요. 게스트 쪽 경로를 다룰 때는 앞에 풀어 둔 디렉터리 경로를 붙입니다.',
     "cat /srv/vm/ticket.txt; n=$(basename /srv/vm/qemu/*.xml .xml); G=/srv/vm/guest-$n\n"
     "grep -A3 '<filesystem' /srv/vm/qemu/$n.xml\n"
     "sed -n 's/^- 호스트 \\([^ ]*\\) -> 게스트 \\([^ ]*\\)$/\\1 \\2/p' /srv/vm/ticket.txt | while read src mnt; do\n"
     "  tag=$(awk -F\"'\" -v s=$src '/<source dir=/ {hit = ($2==s)} /<target dir=/ && hit {print $2; hit=0}' /srv/vm/qemu/$n.xml)\n"
     "  echo \"$tag  $mnt  virtiofs  defaults  0  0\" >> $G/etc/fstab; mkdir -p $G$mnt; done\n"
     "cat $G/etc/fstab\n\n"
     "# 태그는 정의의 <target dir> 값이다. 게스트에서는 장치 이름이 생기지 않으니 UUID·/dev 경로로는 찾을 수 없다\n"
     "# 공유가 빠진 채 부팅하면 이 줄 때문에 부팅이 멈출 수 있다. 꼭 필요하지 않은 공유는 옵션에 nofail 을 더한다\n"
     "# 게스트 커널에 virtiofs 모듈이 있어야 한다(리눅스 5.4 이상, Ubuntu 22.04 는 기본 포함)",
     pl(G2),
     [chk('게스트 fstab 에 두 공유가 태그와 마운트 지점으로 맞게 더해졌고 원래 줄은 그대로다', pl(C2))])

# ---------------------------------------------------------------- 3 공유 메모리 없는 VM
G3 = HEAD + r'''
my @n = (shuffle @POOL)[0 .. 5];
my @k = shuffle(qw(memfd none huge numa private), (qw(memfd none huge numa private))[int rand 5]);
my @bad;
for my $i (0 .. 5) {
    my ($v, $k) = ($n[$i], $k[$i]); my %o = (dev => fs("/srv/share/$v", "${v}fs"));
    if ($k eq 'memfd') { $o{top} = "  <memoryBacking>\n    <source type='memfd'/>\n    <access mode='shared'/>\n  </memoryBacking>\n" }
    elsif ($k eq 'huge') { $o{top} = "  <memoryBacking>\n    <hugepages/>\n  </memoryBacking>\n"; push @bad, $v }
    elsif ($k eq 'private') { $o{top} = "  <memoryBacking>\n    <source type='memfd'/>\n    <access mode='private'/>\n  </memoryBacking>\n"; push @bad, $v }
    elsif ($k eq 'numa') { $o{cpux} = "  <cpu mode='host-model' check='partial'>\n    <numa>\n      <cell id='0' cpus='0-1' memory='4194304' unit='KiB' memAccess='shared'/>\n    </numa>\n  </cpu>\n" }
    else { push @bad, $v }
    wf("/srv/vm/qemu/$v.xml", dom($v, %o));
}
wf('/var/tmp/.lab_bad', join('', map { "$_\n" } @bad));
'''

b.nt('공유 메모리가 없어 virtiofs 로 뜨지 못할 VM 가리기',
     f'`{V}/qemu/` 의 VM 들은 모두 virtiofs 공유(`<filesystem>` 의 `virtiofs`)를 쓰도록 정의돼 있습니다. virtiofs 는 VM 메모리가 **공유 가능**해야 해서, '
     '아래 둘 중 하나가 없으면 libvirt 가 정의하거나 시작할 때 거절합니다.\n\n'
     '- 도메인 바로 아래 `<memoryBacking>` 안의 `<access mode=\'shared\'/>`\n'
     '- `<cpu><numa>` 의 셀에 붙은 `memAccess=\'shared\'`\n\n'
     '이 조건을 채우지 못해 시작하지 못할 VM 이름을 한 줄에 하나씩 `/tmp/cannot-start.txt` 에 쓰세요.',
     '`<memoryBacking>` 이 있다고 다 되는 것은 아닙니다. 그 안에 무엇이 있는지, access 값이 무엇인지까지 보세요. `grep -L 패턴 파일들` 은 패턴이 **없는** 파일 이름을 보여 줍니다.',
     "cd /srv/vm/qemu; grep -A3 '<memoryBacking>' *.xml; grep -H memAccess *.xml\n"
     "grep -L \"mode='shared'\\|memAccess='shared'\" *.xml | sed 's/\\.xml$//' > /tmp/cannot-start.txt\n"
     "cat /tmp/cannot-start.txt\n\n"
     "# hugepages 만 있는 VM 은 공유가 아니다. hugepages 와 함께 <access mode='shared'/> 를 넣으면 된다\n"
     "# access mode='private' 는 공유가 아니라는 뜻이다. memfd 를 써도 private 면 virtiofs 가 안 된다\n"
     "# libvirt 는 이런 정의를 \"'virtiofs' requires shared memory\" 오류로 거절한다. libvirt 8.0 에서는 virsh define 부터 막히므로, 이미 떠 있는 VM 보다 복사해 온 정의에서 자주 만난다",
     pl(G3),
     [chk('/tmp/cannot-start.txt 의 목록이 맞다', same('/tmp/cannot-start.txt', '/var/tmp/.lab_bad'))])

# ---------------------------------------------------------------- 4 메모리 핫플러그 준비
G4 = HEAD + r'''
my $n = (shuffle @POOL)[0];
my $g = (4, 6, 8)[int rand 3]; my $cpu = (2, 4)[int rand 2];
my $max = $g * (3 + int rand 2); my $slots = (4, 8, 16)[int rand 3];
wf("/srv/vm/qemu/$n.xml", dom($n, mem => $g * 1048576, cpu => $cpu));
wf('/srv/vm/ticket.txt', "VM: $n (정의: /srv/vm/qemu/$n.xml, 지금 꺼져 있음)\n- 앞으로 VM 을 끄지 않고 메모리를 늘릴 수 있게 준비한다\n"
    . "- 최대 ${max} GiB 까지, 메모리 슬롯 $slots 개\n- 지금 메모리(${g} GiB)와 vCPU 수는 그대로\n");
open my $f, '<', "/srv/vm/qemu/$n.xml"; local $/; my $x = <$f>;
$x =~ s/>\s+</></g; $x =~ s/^\s+|\s+$//g;
wf('/var/tmp/.lab_v4', "$n\n$g\n$cpu\n$max\n$slots\n$x\n");
'''

C4 = XMLP + r'''
my ($n, $g, $cpu, $max, $slots, $orig) = split /\n/, slurp('/var/tmp/.lab_v4'), 6; chomp $orig;
my $x = slurp("/srv/vm/qemu/$n.xml"); $x =~ s/<!--.*?-->//gs;
exit 1 unless $x =~ m{^\s*<domain\b[^>]*>(.*)</domain>\s*$}s;
my $dom = $1; (my $top = $dom) =~ s{<devices>.*</devices>}{}s;
my @mm = $top =~ m{<maxMemory\b([^>]*)>\s*([\d.]+)\s*</maxMemory>}g;
exit 1 unless @mm == 2;
my $ma = attrs($mm[0]);
exit 1 unless ($ma->{slots} // '') eq $slots && kib($mm[1], $ma->{unit}) == $max * 1048576;
exit 1 unless $top =~ m{<memory\b([^>]*)>\s*([\d.]+)\s*</memory>} && kib($2, attrs($1)->{unit}) == $g * 1048576;
exit 1 unless $top =~ m{<vcpu\b[^>]*>\s*(\d+)\s*</vcpu>} && $1 == $cpu;
exit 1 unless $top =~ m{<cpu\b[^>]*>(.*?)</cpu>}s; my $c = $1;
exit 1 unless $c =~ m{<numa>(.*?)</numa>}s; my $nu = $1;
my @cells = $nu =~ m{<cell\b([^>]*?)/?>}g; exit 1 unless @cells;
my ($tot, %cp) = (0);
for (@cells) {
    my $a = attrs($_); exit 1 unless defined $a->{memory} && defined $a->{cpus};
    $tot += kib($a->{memory}, $a->{unit});
    for (split /,/, $a->{cpus}) { my ($s, $e) = split /-/; $e //= $s; exit 1 if $e < $s; $cp{$_}++ for $s .. $e }
}
exit 1 unless $tot == $g * 1048576;
exit 1 unless keys %cp == $cpu && !grep { $cp{$_} != 1 || $_ >= $cpu } keys %cp;
# 넣은 것을 빼면 원래와 같아야 한다 (cpu 요소는 모드 속성만 본다)
(my $y = $x) =~ s{\s*<maxMemory\b.*?</maxMemory>}{}s;
$y =~ s{<cpu\b([^>]*?)/?>.*?</cpu>|<cpu\b([^>]*?)/>}{'<cpu' . ($1 // $2) . '/>'}se;
$y =~ s/>\s+</></g; $y =~ s/^\s+|\s+$//g; $y =~ s/"/'/g; $y =~ s/\s+\/>/\/>/g;
(my $o = $orig) =~ s/\s+\/>/\/>/g;
exit($y eq $o ? 0 : 1);
'''

b.nt('VM 을 끄지 않고 메모리를 늘릴 수 있게 준비하기',
     '앞 퀴즈에서 본 `<maxMemory>` 는 실행 중에 메모리를 더 꽂을(핫플러그) 수 있는 상한과 슬롯 수를 정합니다. 이 값은 QEMU 를 띄울 때 정해지므로 **미리** 정의에 넣고 VM 을 다시 시작해야 합니다. '
     '또 libvirt 는 메모리 핫플러그를 쓰려면 NUMA 노드가 적어도 하나 정의돼 있기를 요구합니다.\n\n'
     '```xml\n<maxMemory slots=\'16\' unit=\'KiB\'>16777216</maxMemory>\n...\n<cpu mode=\'host-model\' check=\'partial\'>\n  <numa>\n'
     '    <cell id=\'0\' cpus=\'0-1\' memory=\'4194304\' unit=\'KiB\'/>\n  </numa>\n</cpu>\n```\n\n'
     f'`{V}/ticket.txt` 의 요청대로 정의 파일을 고치세요. NUMA 셀은 하나로 두고, 셀의 `cpus` 는 이 VM 의 vCPU 전부(0 부터)를, `memory` 는 지금 메모리 전부를 담습니다. '
     '`<maxMemory>` 는 `<memory>` 바로 앞에 넣습니다. 다른 부분은 그대로 둡니다.',
     '단위가 헷갈리면 `unit=\'GiB\'` 를 써도 됩니다. 지금 `<cpu ... />` 는 한 줄로 닫혀 있어서, 안에 `<numa>` 를 넣으려면 여는 태그와 `</cpu>` 로 나눠야 합니다.',
     "cat /srv/vm/ticket.txt; f=$(ls /srv/vm/qemu/*.xml)\n"
     "max=$(sed -n 's/.*최대 \\([0-9]*\\) GiB.*/\\1/p' /srv/vm/ticket.txt); slots=$(sed -n 's/.*메모리 슬롯 \\([0-9]*\\) 개.*/\\1/p' /srv/vm/ticket.txt)\n"
     "mem=$(sed -n \"s/.*<memory unit='KiB'>\\([0-9]*\\)<.*/\\1/p\" $f); cpu=$(sed -n 's/.*<vcpu[^>]*>\\([0-9]*\\)<.*/\\1/p' $f)\n"
     "sed -i \"/<memory unit=/i \\  <maxMemory slots='$slots' unit='GiB'>$max</maxMemory>\" $f\n"
     "sed -i \"s|^  <cpu mode='host-model' check='partial'/>|  <cpu mode='host-model' check='partial'>\\n    <numa>\\n      <cell id='0' cpus='0-$((cpu-1))' memory='$mem' unit='KiB'/>\\n    </numa>\\n  </cpu>|\" $f\n"
     "grep -B1 -A1 'maxMemory\\|numa\\|cell' $f\n\n"
     "# 실제 서버: virsh edit 으로 고친 뒤 VM 을 껐다 켠다. 그다음부터는 virsh attach-device VM dimm.xml --live --config 로 DIMM 을 꽂는다(다음 문제)\n"
     "# 셀 memory 의 합은 처음 메모리와 같아야 하고, 꽂은 DIMM 만큼 <memory> 가 늘어난다. maxMemory 를 넘을 수 없다\n"
     "# 게스트 커널이 메모리 핫플러그를 받아야 한다. 리눅스는 새 메모리를 온라인으로 올려야 쓸 수 있다(udev 규칙이나 memhp_default_state=online)",
     pl(G4),
     [chk('정의에 요청한 상한·슬롯과 vCPU·메모리를 모두 담은 NUMA 셀이 있고 나머지는 그대로다', pl(C4))])

# ---------------------------------------------------------------- 5 DIMM 꽂을 VM
G5 = HEAD + r'''
my @n = (shuffle @POOL)[0 .. 5];
my $add = (2, 4)[int rand 2];
my @k = shuffle(qw(ok full slots nomax ok), (qw(ok full slots nomax))[int rand 4]);
my @ok;
for my $i (0 .. 5) {
    my ($v, $k) = ($n[$i], $k[$i]);
    my $base = 4 * (1 + int rand 2); my $slots = 2 + int rand 3;
    my $used = $k eq 'slots' ? $slots : int rand $slots;
    my @d = $k eq 'nomax' ? () : map { (1, 2, 4)[int rand 3] } 1 .. $used;
    my $mem = $base + sum(0, @d);
    my $max = $k eq 'full' ? $mem + $add - 1 : $mem + $add + 2 * int rand 4;
    my $dev = join '', map { "    <memory model='dimm'>\n      <target>\n        <size unit='KiB'>" . $_ * 1048576 . "</size>\n        <node>0</node>\n      </target>\n      <address type='dimm' slot='X'/>\n    </memory>\n" } @d;
    my $sl = 0; $dev =~ s/slot='[^']*'/"slot='" . $sl++ . "'"/ge;
    my %o = (mem => $mem * 1048576, dev => $dev);
    if ($k ne 'nomax') {
        $o{cpux} = "  <cpu mode='host-model' check='partial'>\n    <numa>\n      <cell id='0' cpus='0-1' memory='" . $base * 1048576 . "' unit='KiB'/>\n    </numa>\n  </cpu>\n";
    }
    my $x = dom($v, %o);
    $x =~ s{(  <memory unit=)}{  <maxMemory slots='$slots' unit='KiB'>@{[$max * 1048576]}</maxMemory>\n$1} if $k ne 'nomax';
    wf("/srv/vm/qemu/$v.xml", $x);
    push @ok, $v if $k eq 'ok';
}
wf('/srv/vm/ticket.txt', "실행 중인 VM 에 끄지 않고 메모리 ${add} GiB 짜리 DIMM 하나를 더 꽂으려 한다. NUMA 노드는 0 번.\n");
wf('/var/tmp/.lab_ok', join('', map { "$_\n" } @ok));
wf('/var/tmp/.lab_add', "$add\n");
'''

C5 = XMLP + r'''
my ($add) = split /\n/, slurp('/var/tmp/.lab_add');
my $x = slurp('/tmp/dimm.xml'); $x =~ s/<!--.*?-->//gs;
exit 1 unless $x =~ m{^\s*(<\?xml[^>]*>\s*)?<memory\b([^>]*)>(.*)</memory>\s*$}s;
my ($a, $b) = (attrs($2), $3);
exit 1 unless ($a->{model} // '') eq 'dimm';
exit 1 unless $b =~ m{<target>(.*)</target>}s; my $t = $1;
exit 1 unless $t =~ m{<size\b([^>]*)>\s*([\d.]+)\s*</size>} && kib($2, attrs($1)->{unit}) == $add * 1048576;
exit 1 unless $t =~ m{<node>\s*0\s*</node>};
exit 1 if $b =~ /<address/;
exit 0;
'''

b.nt('DIMM 을 더 꽂을 수 있는 VM 고르고 DIMM XML 쓰기',
     '메모리 핫플러그는 `virsh attach-device VM dimm.xml --live` 로 DIMM 장치를 꽂는 방식입니다. 꽂으려면 그 VM 이 `<maxMemory>` 로 준비돼 있고, '
     '**빈 슬롯**이 있고, 꽂은 뒤의 `<memory>`(처음 메모리 + 꽂힌 DIMM 합)가 `<maxMemory>` 를 넘지 않아야 합니다. 이미 꽂힌 DIMM 은 `<devices>` 안의 `<memory model=\'dimm\'>` 입니다.\n\n'
     f'`{V}/ticket.txt` 의 요청입니다. 실행 중인 VM 들의 지금 정의가 `{V}/qemu/` 에 있습니다.\n\n'
     '1. 그 DIMM 을 지금 꽂을 수 있는 VM 이름을 한 줄에 하나씩 `/tmp/can-add.txt` 에 쓰세요.\n'
     '2. 꽂을 DIMM 장치 XML 을 `/tmp/dimm.xml` 에 쓰세요. 꼴은 정의 안의 DIMM 과 같고, `<address>` 는 libvirt 가 빈 슬롯을 골라 주니 빼고 씁니다.',
     'VM 마다 `maxMemory` 의 값과 `slots`, `<memory unit=` 줄의 값(KiB), DIMM 개수(`grep -c "model=\'dimm\'"`)를 뽑아 비교하세요. 1 GiB 는 1048576 KiB 입니다.',
     "cd /srv/vm/qemu; cat /srv/vm/ticket.txt; add=$(sed -n 's/.*메모리 \\([0-9]*\\) GiB.*/\\1/p' /srv/vm/ticket.txt)\n"
     "for f in *.xml; do max=$(sed -n \"s/.*<maxMemory slots='\\([0-9]*\\)' unit='KiB'>\\([0-9]*\\)<.*/\\1 \\2/p\" $f); mem=$(sed -n \"s/.*<memory unit='KiB'>\\([0-9]*\\)<.*/\\1/p\" $f)\n"
     "  d=$(grep -c \"model='dimm'\" $f); echo \"$f slots/max=[$max] mem=$mem dimms=$d\"\n"
     "  [ -n \"$max\" ] || continue; set -- $max\n"
     "  [ $d -lt $1 ] && [ $((mem + add * 1048576)) -le $2 ] && echo ${f%.xml} >> /tmp/can-add.txt; done\n"
     "printf \"<memory model='dimm'>\\n  <target>\\n    <size unit='GiB'>$add</size>\\n    <node>0</node>\\n  </target>\\n</memory>\\n\" > /tmp/dimm.xml\n"
     "cat /tmp/can-add.txt /tmp/dimm.xml\n\n"
     "# 실제 서버: virsh attach-device VM /tmp/dimm.xml --live --config (지금과 정의 둘 다). 정의에 maxMemory 가 없는 VM 은 먼저 정의를 고치고 다시 시작해야 한다\n"
     "# 슬롯이 다 찼거나 상한까지 여유가 모자라면 attach-device 가 거절된다. 작은 DIMM 여러 개보다 큰 DIMM 하나가 슬롯을 아낀다\n"
     "# 꽂은 메모리는 게스트에서 온라인으로 올려야 보인다(free -g 로 확인)",
     pl(G5),
     [chk('/tmp/can-add.txt 의 목록이 맞다', same('/tmp/can-add.txt', '/var/tmp/.lab_ok')),
      chk('/tmp/dimm.xml 이 요청한 DIMM 장치다', pl(C5))])

b.choice('maxMemory 를 늘려야 할 때',
         '실행 중인 VM 의 `<maxMemory>` 가 16 GiB 인데 이미 거기까지 DIMM 을 꽂았습니다. 32 GiB 까지 늘리려면 어떻게 해야 할까요?',
         '상한이 언제 정해지는지 떠올려 보세요.',
         ['정의의 maxMemory 를 32 GiB 로 고치고 VM 을 껐다가 다시 켠다',
          'virsh setmaxmem VM 32G --live 로 실행 중에 상한을 바로 올린다',
          'DIMM 을 하나 빼고 더 큰 DIMM 을 꽂으면 상한이 저절로 늘어난다',
          '게스트 안에서 memhp 설정을 바꾸고 재부팅하면 상한이 32 GiB 가 된다'], 0,
         '메모리 핫플러그 상한(maxMemory)과 슬롯 수는 QEMU 를 띄울 때 정해집니다. 그래서 정의를 고친 뒤 VM 을 완전히 껐다 켜야 바뀝니다. '
         '실행 중에는 상한 안에서 DIMM 을 꽂고 빼는 것만 됩니다. 게스트 안의 재부팅은 같은 QEMU 프로세스라 상한이 바뀌지 않습니다.')

b.fill('슬롯에 꽂는 메모리 장치',
       '실행 중인 VM 에 `virsh attach-device` 로 꽂는, 슬롯 하나를 차지하는 일반 메모리 모듈 장치입니다. 빈칸을 고르세요.',
       '실제 서버의 메모리 모듈 이름과 같습니다.',
       "<memory model='{0}'>",
       ['dimm', 'balloon', 'numa', 'hugepage'], [0],
       "`model='dimm'` 이 슬롯 하나를 차지하는 핫플러그 메모리입니다. 크기는 `<target><size>`, 붙일 NUMA 노드는 `<node>` 로 정합니다. "
       "`balloon` 은 `<memballoon>` 이라는 다른 장치이고, `numa`·`hugepage` 는 메모리 장치 모델이 아닙니다.")

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/vm/ticket.txt

# vi 로 열어 두 군데에 넣는다. 공유 메모리는 <devices> 밖이다
```edit /srv/vm/qemu/db02.xml
+  <memoryBacking>
+    <source type='memfd'/>
+    <access mode='shared'/>
+  </memoryBacking>
   <os>
```

# 파일시스템 장치는 <devices> 안 맨 끝에 넣는다
```edit /srv/vm/qemu/db02.xml
     </interface>
+    <filesystem type='mount' accessmode='passthrough'>
+      <driver type='virtiofs'/>
+      <source dir='/srv/share/models'/>
+      <target dir='projfs1'/>
+    </filesystem>
   </devices>
```

# virtiofsd 데몬이 호스트 쪽에서 파일을 읽고 쓰고, 게스트와는 공유 메모리로 데이터를 주고받는다. 그래서 VM 메모리가 공유 가능해야 한다
# 실제 서버: virsh edit VM 으로 고친 뒤 VM 을 껐다 켠다. Ubuntu 22.04 는 virtiofsd 가 qemu-system-common 에 들어 있다(/usr/lib/qemu/virtiofsd)
# 게스트 안에서는 mount -t virtiofs 태그 /마운트지점 으로 붙인다(다음 문제)''',
    2: EX + '''cat /srv/vm/ticket.txt

# 호스트 디렉터리마다 바로 아래 줄의 태그를 본다
grep -A1 'source dir' /srv/vm/qemu/wiki01.xml

# 게스트의 / 는 guest-wiki01 폴더다. >> 로 끝에 더한다
cd /srv/vm/guest-wiki01
echo 'vfs1  /mnt/archive  virtiofs  defaults  0  0' >> etc/fstab
echo 'vfs0  /opt/reports  virtiofs  defaults  0  0' >> etc/fstab
mkdir -p ./mnt/archive ./opt/reports
cat etc/fstab

# 태그는 정의의 <target dir> 값이다. 게스트에서는 장치 이름이 생기지 않으니 UUID·/dev 경로로는 찾을 수 없다
# 공유가 빠진 채 부팅하면 이 줄 때문에 부팅이 멈출 수 있다. 꼭 필요하지 않은 공유는 옵션에 nofail 을 더한다
# 게스트 커널에 virtiofs 모듈이 있어야 한다(리눅스 5.4 이상, Ubuntu 22.04 는 기본 포함)''',
    4: EX + '''cat /srv/vm/ticket.txt
grep -e '<memory' -e '<vcpu' -e '<cpu' /srv/vm/qemu/build01.xml

# vi 로 열어 두 군데를 고친다. 먼저 상한과 슬롯 수
```edit /srv/vm/qemu/build01.xml
+  <maxMemory slots='8' unit='GiB'>16</maxMemory>
   <memory unit='KiB'>4194304</memory>
```

# vCPU 가 4개라 번호는 0-3 이고, 셀 메모리는 위 <memory> 와 같다
```edit /srv/vm/qemu/build01.xml
-  <cpu mode='host-model' check='partial'/>
+  <cpu mode='host-model' check='partial'>
+    <numa>
+      <cell id='0' cpus='0-3' memory='4194304' unit='KiB'/>
+    </numa>
+  </cpu>
```

# 실제 서버: virsh edit 으로 고친 뒤 VM 을 껐다 켠다. 그다음부터는 virsh attach-device VM dimm.xml --live --config 로 DIMM 을 꽂는다(다음 문제)
# 셀 memory 의 합은 처음 메모리와 같아야 하고, 꽂은 DIMM 만큼 <memory> 가 늘어난다. maxMemory 를 넘을 수 없다
# 게스트 커널이 메모리 핫플러그를 받아야 한다. 리눅스는 새 메모리를 온라인으로 올려야 쓸 수 있다(udev 규칙이나 memhp_default_state=online)''',
    5: EX + '''cat /srv/vm/ticket.txt
cd /srv/vm/qemu

# VM 마다 상한과 슬롯 수, 지금 메모리, 꽂힌 DIMM 을 본다. maxMemory 줄이 없으면 꽂을 수 없다
grep -e '<maxMemory' -e '<memory' *.xml

# 2 GiB 는 2097152 KiB 다. DIMM 수가 slots 보다 적고, 지금 메모리에 이만큼 더해도 maxMemory 를 넘지 않는 VM 만 적는다
echo $((2 * 1048576))
cat > /tmp/can-add.txt <<'EOF'
api01
db01
EOF

cat > /tmp/dimm.xml <<'EOF'
<memory model='dimm'>
  <target>
    <size unit='GiB'>2</size>
    <node>0</node>
  </target>
</memory>
EOF

# 실제 서버: virsh attach-device VM /tmp/dimm.xml --live --config (지금과 정의 둘 다). 정의에 maxMemory 가 없는 VM 은 먼저 정의를 고치고 다시 시작해야 한다
# 슬롯이 다 찼거나 상한까지 여유가 모자라면 attach-device 가 거절된다. 작은 DIMM 여러 개보다 큰 DIMM 하나가 슬롯을 아낀다
# 꽂은 메모리는 게스트에서 온라인으로 올려야 보인다(free -g 로 확인)''',
}, vi=[1, 4])

if __name__ == '__main__':
    preview(b)
