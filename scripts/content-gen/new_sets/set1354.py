import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1354: 가상화 단원 48 쉬운 실습 — 퀴즈 417(libvirt 스토리지 풀: 풀과 볼륨, dir·fs·netfs·logical·disk·iscsi·rbd) 바로 뒤에 둔다. 실습 5개 + 퀴즈 2개.
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니".
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 417 은 풀 종류별 특징(netfs 의 host·내보내기, logical 의 VG·lvm2, rbd 는 raw 만)을 퀴즈로만 다룬다.
# 겹침 점검(가상화 분야 전체 실습 제목 + new_sets·migrations 를 pool-list·pool-define·netfs·logical·lvm2·rbd·vgs·showmount·target path,
#   "풀"·"볼륨" 으로 grep):
#   609 는 dir 풀(pool-list --all 의 자동 시작, pool-define-as dir·start·autostart 명령, vol-create-as, attach-disk, vol-list 와 domblklist 로 안 쓰는 볼륨),
#   1138:1 은 이름을 잃은 볼륨의 주인, 1033 은 어느 VM 도 쓰지 않는 이미지, 1132:1 은 파일 디스크의 driver type 을 실제 형식에 맞추기(rbd 아님),
#   595(스토리지) 는 iSCSI·NFS 출력 읽기, 594·618 은 Ceph 상태와 OpenStack 연계. 그래서 여기서는 dir 풀을 다시 만들지 않고 --details 의 단위 섞인 여유 공간,
#   netfs·logical 풀 XML, target 경로로 볼륨의 풀 가리기, rbd 볼륨의 raw 만 다룬다.
# 샌드박스 linux(etude-linux): libvirt·virsh·LVM·NFS·Ceph 를 쓸 수 없다. virsh·LVM 출력 사본과 XML 파일을 읽고 쓰는 방식(1010·601·609·1132 와 같음).
#   풀이·채점은 sh(dash)·awk·sed·grep·perl 만 쓴다(python3 에 기대지 않는다). 생성 스크립트는 base64 로 감싼 perl.
#   주소는 문서용 대역(198.51.100.0/24, 203.0.113.0/24)과 example.com 만 쓴다.
# 기대값은 /var/tmp/.lab_* 에 남긴다(위협 모델 안). 이름·크기·경로는 매번 바꾼다.

P = '/srv/pool'


def pl(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | perl -"


HEAD = r'''use strict; use warnings; use List::Util qw(shuffle); umask 022;
system('rm -rf /srv/pool /var/tmp/.lab_* /tmp/*.txt /tmp/*.j; mkdir -p /srv/pool');
sub wf { my ($p, $t) = @_; open my $f, '>', $p or die "$p: $!"; print $f $t; close $f }
sub hx { my $n = shift; join '', map { sprintf '%x', int rand 16 } 1 .. $n }
sub uuid { join '-', hx(8), hx(4), '4' . hx(3), (qw(8 9 a b))[int rand 4] . hx(3), hx(12) }
# virsh 가 쓰는 꼴(소수 둘째 자리 + KiB·MiB·GiB·TiB)로 바이트를 적는다
sub cap { my $b = shift; my @u = qw(B KiB MiB GiB TiB); my $i = 0; while ($b >= 1024 && $i < 4) { $b /= 1024; $i++ } sprintf '%.2f %s', $b, $u[$i] }
my $GiB = 1024 ** 3;
'''


def same_set(f, exp):
    return (f'[ -s {exp} ] && [ "$(grep -v "^[[:space:]]*$" {f} | sed "s/[[:space:]]*$//; s/[[:space:]][[:space:]]*/ /g" | sort)" = "$(sort {exp})" ]')


# XML 을 비교하기 쉽게 한 줄로 편다: 주석 빼기, 큰따옴표를 작은따옴표로, 태그 둘레 공백 빼기
NORM = r'''sub norm { my $t = shift; $t =~ s/<!--.*?-->//gs; $t =~ s/<\?xml[^>]*\?>//; $t =~ s/"/'/g; $t =~ s/\s+/ /g; $t =~ s/\s*([<>])\s*/$1/g; $t =~ s{\s*(/?>)}{$1}g; $t }
sub slurp { open my $f, '<', $_[0] or exit 1; local $/; <$f> }
'''

b = SetBuilder(1354, '스토리지 풀 종류별로 다루기: 여유가 가장 적은 풀, NFS 풀, LVM 풀, 볼륨이 속한 풀, rbd 볼륨 형식',
               '앞 퀴즈에서 본 libvirt 스토리지 풀 종류(dir·netfs·logical·rbd)를 실제 출력과 XML 로 다뤄 봅니다. '
               '단위가 섞인 pool-list 에서 여유가 가장 적은 풀을 찾고, NFS 내보내기와 LVM 볼륨 그룹으로 풀 XML 을 쓰고, '
               '디스크 경로를 보고 어느 풀의 볼륨인지 가리고, raw 만 되는 rbd 볼륨을 qcow2 로 적은 VM 정의를 고칩니다. 이 실습 장비에는 libvirt 가 없어 출력 사본과 XML 파일로 합니다.',
               'linux', '가상화', 48, 0, '🗃️',
               [{"title": "libvirt: Storage pool and volume XML format", "url": "https://libvirt.org/formatstorage.html"},
                {"title": "libvirt: Storage management (pool types)", "url": "https://libvirt.org/storage.html"},
                {"title": "virsh 매뉴얼 (pool-list, pool-define, vol-list)", "url": "https://www.libvirt.org/manpages/virsh.html"}], 1354)
b.use_case = '풀 공간을 미리 살피고, NFS·LVM 을 libvirt 풀로 붙이고, 디스크가 어느 풀에 있는지 가리고, Ceph RBD 디스크를 맞는 형식으로 붙일 때 써요.'

# ---------------------------------------------------------------- 1 여유가 가장 적은 풀
G1 = HEAD + r'''
my @n = shuffle qw(default images backup iso nfs-vm lvm-vm ceph-vm scratch);
my ($low, $tib, $gibs, $off, @rest) = @n;
my %row;
# 답: MiB 단위로 남은 풀. 숫자만 보면 TiB·작은 GiB 쪽이 더 작아 보이게 한다
my %av = ($low => (100 + int rand 800) * 1024 ** 2, $tib => (1 + rand 0.9) * 1024 ** 4, $gibs => (1.1 + rand 8) * $GiB);
$av{$_} = (20 + int rand 900) * $GiB + int rand $GiB for @rest[0 .. 1];
my $o = '';
my @show = shuffle($low, $tib, $gibs, $off, @rest[0 .. 1]);
my $w = 4; for (@show) { $w = length if length > $w }
$o .= sprintf(" %-${w}s   %-10s %-11s %-12s %-12s %-12s %s\n", qw(Name State Autostart Persistent Capacity Allocation Available));
$o .= '-' x ($w + 80) . "\n";
for (sort @show) {
    if ($_ eq $off) { $o .= sprintf(" %-${w}s   %-10s %-11s %-12s %-12s %-12s %s\n", $_, 'inactive', 'no', 'yes', '-', '-', '-'); next }
    my $al = (5 + rand 300) * $GiB; $al = (0.5 + rand 2) * 1024 ** 4 if $_ eq $tib;
    $o .= sprintf(" %-${w}s   %-10s %-11s %-12s %-12s %-12s %s\n", $_, 'running', 'yes', 'yes', cap($al + $av{$_}), cap($al), cap($av{$_}));
}
wf('/srv/pool/pool-list.txt', $o);
wf('/var/tmp/.lab_low', "$low\n");
'''

b.nt('남은 공간이 가장 적은 풀',
     f'`{P}/pool-list.txt` 는 `virsh pool-list --all --details` 결과입니다. 새 VM 디스크를 만들기 전에, 지금 켜져 있는 풀 가운데 **남은 공간(Available)이 가장 적은 풀**을 찾아 '
     '그 이름을 `/tmp/lowpool.txt` 에 쓰세요.',
     'Available 칸은 숫자와 단위가 따로 있습니다. virsh 는 값마다 알맞은 단위(MiB·GiB·TiB)로 바꿔 보여 주므로 숫자만 비교하면 틀립니다. '
     '같은 단위로 바꿔서 비교하세요(1 TiB = 1024 GiB, 1 GiB = 1024 MiB). 꺼진(inactive) 풀은 크기를 모릅니다.',
     f"cat {P}/pool-list.txt\n"
     f"awk '$2==\"running\" {{v=$(NF-1); u=$NF; if(u==\"KiB\")v/=1024*1024; else if(u==\"MiB\")v/=1024; else if(u==\"TiB\")v*=1024; print v, $1}}' {P}/pool-list.txt | sort -n | head -1\n"
     f"awk '$2==\"running\" {{v=$(NF-1); u=$NF; if(u==\"KiB\")v/=1024*1024; else if(u==\"MiB\")v/=1024; else if(u==\"TiB\")v*=1024; print v, $1}}' {P}/pool-list.txt | sort -n | head -1 | awk '{{print $2}}' > /tmp/lowpool.txt\n"
     "cat /tmp/lowpool.txt\n\n"
     "# --details 를 빼면 Name·State·Autostart 만 나온다. 풀 하나만 볼 때는 virsh pool-info 풀이름\n"
     "# netfs·rbd 처럼 여러 호스트가 함께 쓰는 풀의 남은 공간은 다른 호스트가 쓰는 만큼 줄어든다. 숫자는 pool-refresh 뒤에 다시 본다",
     pl(G1),
     [chk('/tmp/lowpool.txt 의 이름이 맞다', '[ -s /var/tmp/.lab_low ] && [ "$(grep -c . /tmp/lowpool.txt)" = 1 ] && [ "$(tr -d "[:space:]" < /tmp/lowpool.txt)" = "$(tr -d "[:space:]" < /var/tmp/.lab_low)" ]')])

# ---------------------------------------------------------------- 2 netfs 풀 XML
G2 = HEAD + r'''
my $srv = 'nfs' . sprintf('%02d', 1 + int rand 9) . '.example.com';
my $h = 10 + int rand 200;
my @ex = map { "/export/$_" } shuffle qw(vmstore vmimages kvm-disks vm-pool);
my ($mine, $other, $bk) = @ex;
my $ours = rand() < 0.5 ? '198.51.100.0/24' : "198.51.100.$h";
wf('/srv/pool/showmount.txt', "# showmount -e $srv 출력\nExport list for $srv:\n"
   . join('', map { sprintf "%-20s %s\n", @$_ } shuffle([$mine, $ours], [$other, '203.0.113.0/24'], [$bk, '203.0.113.' . (10 + int rand 200)])));
wf('/srv/pool/ticket.txt', "NFS 의 VM 디스크 저장소를 libvirt 풀로 붙인다\n- 풀 이름: nfs-vm\n- NFS 서버: $srv\n"
   . "- 이 KVM 호스트의 주소: 198.51.100.$h (이 호스트에 열어 둔 내보내기를 쓴다)\n- 이 호스트에 붙일 곳: /var/lib/libvirt/images/nfs-vm\n- 저장할 곳: /srv/pool/nfs-vm.xml\n");
wf('/srv/pool/default.xml', "<pool type='dir'>\n  <name>default</name>\n  <uuid>" . uuid() . "</uuid>\n  <capacity unit='bytes'>0</capacity>\n"
   . "  <allocation unit='bytes'>0</allocation>\n  <available unit='bytes'>0</available>\n  <source>\n  </source>\n  <target>\n"
   . "    <path>/var/lib/libvirt/images</path>\n  </target>\n</pool>\n");
wf('/var/tmp/.lab_nfs', "$srv $mine\n");
'''

C2_HEAD = NORM + r'''
my ($srv, $exp) = split ' ', slurp('/var/tmp/.lab_nfs');
my $t = norm(slurp('/srv/pool/nfs-vm.xml'));
'''
C2a = C2_HEAD + r'''
exit 1 unless $t =~ m{^<pool type='netfs'( [^>]*)?>.*</pool>$};
my @n = $t =~ m{<name>([^<]*)</name>}g;
exit 1 unless @n && $n[0] eq 'nfs-vm';
exit(($t =~ m{<target>.*?<path>/var/lib/libvirt/images/nfs-vm/?</path>.*?</target>}) ? 0 : 1);
'''
C2b = C2_HEAD + r'''
my ($s) = $t =~ m{<source>(.*?)</source>} or exit 1;
exit 1 unless $s =~ m{<host name='\Q$srv\E'( port='\d+')?/>} && $s =~ m{<dir path='\Q$exp\E/?'/>};
my @f = $s =~ m{<format type='([^']*)'/>}g;
exit(@f <= 1 && (!@f || $f[0] =~ /^(nfs|auto)$/) ? 0 : 1);
'''

b.nt('NFS 내보내기로 netfs 풀 XML 쓰기',
     f'`{P}/ticket.txt` 대로 NFS 서버의 VM 디스크 저장소를 **netfs** 풀로 붙이려 합니다. NFS 서버가 내보내는 목록은 `{P}/showmount.txt` 에 있습니다. '
     f'풀 XML 을 `{P}/nfs-vm.xml` 에 쓰세요.\n\n'
     f'풀 XML 의 꼴은 이 호스트의 dir 풀 `{P}/default.xml` 을 보면 됩니다. netfs 풀은 여기에 더해 `<source>` 안에 NFS 서버(`<host name=.../>`)와 '
     '내보내기 경로(`<dir path=.../>`)를 적고, `<target>` 의 `<path>` 에 이 호스트에서 붙일 디렉터리를 적습니다.',
     'showmount 의 오른쪽 칸은 그 내보내기를 붙일 수 있는 클라이언트(호스트 주소나 대역)입니다. 티켓의 이 호스트 주소가 들어가는 줄을 고릅니다. '
     '`<format type=.../>` 은 빼도 되고(앞 퀴즈의 auto), 넣는다면 nfs 입니다. capacity 같은 숫자 요소와 uuid 는 정의할 때 libvirt 가 채웁니다.',
     f"cat {P}/ticket.txt {P}/showmount.txt {P}/default.xml\n"
     f"srv=$(sed -n 's/^- NFS 서버: //p' {P}/ticket.txt)\n"
     f"ex=$(awk '$2 ~ /^198\\.51\\.100\\./ {{print $1}}' {P}/showmount.txt)\n"
     f"printf \"<pool type='netfs'>\\n  <name>nfs-vm</name>\\n  <source>\\n    <host name='%s'/>\\n    <dir path='%s'/>\\n    <format type='nfs'/>\\n  </source>\\n  <target>\\n    <path>/var/lib/libvirt/images/nfs-vm</path>\\n  </target>\\n</pool>\\n\" \"$srv\" \"$ex\" > {P}/nfs-vm.xml\n"
     f"cat {P}/nfs-vm.xml\n\n"
     "# 실제 서버에서는 virsh pool-define /srv/pool/nfs-vm.xml; virsh pool-build nfs-vm(붙일 디렉터리 만들기); virsh pool-start nfs-vm; virsh pool-autostart nfs-vm\n"
     "# pool-start 가 NFS 를 붙인다(mount). 붙이지 못하면 풀이 시작되지 않으니 showmount 로 이 호스트에 열려 있는지 먼저 본다\n"
     "# 여러 호스트가 같은 내보내기를 같은 경로에 붙이면 VM 을 호스트 사이에서 옮길 때 디스크 경로가 그대로다",
     pl(G2),
     [chk('nfs-vm 이라는 netfs 풀이고 붙일 곳이 맞다', pl(C2a)),
      chk('NFS 서버와 이 호스트에 열린 내보내기를 쓴다', pl(C2b))])

# ---------------------------------------------------------------- 3 logical 풀 XML
G3 = HEAD + r'''
my ($vg, $vg2) = shuffle qw(vg_vms vg_data vg_kvm vg_guest);
my @d = shuffle qw(sdb sdc sdd sde);
my $two = rand() < 0.6;
my @mine = $two ? @d[0, 1] : ($d[0]);
my @oth = $two ? ($d[2]) : @d[1, 2];
my $pv = "  PV         VG        Fmt  Attr PSize    PFree   \n  /dev/sda3  ubuntu-vg lvm2 a--   <98.00g       0 \n";
$pv .= sprintf("  %-10s %-9s lvm2 a--   %-8s %-8s\n", "/dev/$_", $vg, '<1.82t', '<1.82t') for @mine;
$pv .= sprintf("  %-10s %-9s lvm2 a--   %-8s %-8s\n", "/dev/$_", $vg2, '<3.64t', '1.20t') for @oth;
my $vgs = "  VG        #PV #LV #SN Attr   VSize   VFree  \n  ubuntu-vg   1   2   0 wz--n- <98.00g      0 \n"
        . sprintf("  %-9s %3d %3d   0 wz--n- %7s %7s\n", $vg, scalar @mine, 0, $two ? '<3.64t' : '<1.82t', $two ? '<3.64t' : '<1.82t')
        . sprintf("  %-9s %3d %3d   0 wz--n- %7s %7s\n", $vg2, scalar @oth, 3 + int rand 5, $two ? '<3.64t' : '<7.28t', $two ? '1.20t' : '2.40t');
wf('/srv/pool/lvm.txt', "# pvs 출력\n$pv\n# vgs 출력\n$vgs");
wf('/srv/pool/ticket.txt', "새로 단 디스크 " . join('·', map { "/dev/$_" } @mine) . " 로 만든 볼륨 그룹을 libvirt 풀로 쓴다\n- 풀 이름: lvm-vm\n- 종류: logical\n"
   . "- 볼륨 그룹은 이미 있다 (풀을 build 하지 않는다)\n- 저장할 곳: /srv/pool/lvm-vm.xml\n");
wf('/var/tmp/.lab_vg', "$vg " . join(',', map { "/dev/$_" } @mine) . "\n");
'''

C3_HEAD = NORM + r'''
my ($vg, $pvs) = split ' ', slurp('/var/tmp/.lab_vg');
my %pv = map { $_ => 1 } split /,/, $pvs;
my $t = norm(slurp('/srv/pool/lvm-vm.xml'));
'''
C3a = C3_HEAD + r'''
exit 1 unless $t =~ m{^<pool type='logical'( [^>]*)?>.*</pool>$};
$t =~ s{<source>.*?</source>}{};
my @n = $t =~ m{<name>([^<]*)</name>}g;
exit(@n == 1 && $n[0] eq 'lvm-vm' ? 0 : 1);
'''
C3b = C3_HEAD + r'''
my ($s) = $t =~ m{<source>(.*?)</source>} or exit 1;
my @n = $s =~ m{<name>([^<]*)</name>}g;
exit 1 unless @n == 1 && $n[0] eq $vg;
my @f = $s =~ m{<format type='([^']*)'/>}g;
exit 1 unless @f <= 1 && (!@f || $f[0] eq 'lvm2');
for ($s =~ m{<device path='([^']*)'/>}g) { exit 1 unless $pv{$_} }
my @p = $t =~ m{<target>.*?<path>([^<]*)</path>}g;
exit(!@p || (@p == 1 && $p[0] =~ m{^/dev/\Q$vg\E/?$}) ? 0 : 1);
'''

b.nt('LVM 볼륨 그룹으로 logical 풀 XML 쓰기',
     f'`{P}/ticket.txt` 대로 새 디스크로 만든 LVM 볼륨 그룹(VG)을 **logical** 풀 `lvm-vm` 으로 쓰려 합니다. 이 호스트의 `pvs`·`vgs` 결과는 `{P}/lvm.txt` 에 있습니다. '
     f'풀 XML 을 `{P}/lvm-vm.xml` 에 쓰세요. OS 가 쓰는 VG 는 건드리지 않습니다.',
     'pvs 의 VG 칸이 그 디스크(PV)가 속한 볼륨 그룹입니다. 앞 퀴즈에서 본 것처럼 logical 풀은 VG 를 바탕으로 하고 형식은 lvm2 입니다. '
     'XML 에서는 `<pool type=...>` 바로 아래 `<name>` 이 풀 이름이고, `<source>` 안의 `<name>` 이 VG 이름, `<format type=.../>` 이 형식입니다. '
     '`<target>` 의 `<path>` 를 적는다면 VG 의 장치 디렉터리(`/dev/VG이름`)입니다.',
     f"cat {P}/ticket.txt {P}/lvm.txt\n"
     f"d=$(sed -n '1s|.*\\(/dev/[a-z]*\\).*|\\1|p' {P}/ticket.txt)\n"
     f"vg=$(awk -v d=$d '$1==d {{print $2}}' {P}/lvm.txt)\n"
     f"printf \"<pool type='logical'>\\n  <name>lvm-vm</name>\\n  <source>\\n    <name>%s</name>\\n    <format type='lvm2'/>\\n  </source>\\n  <target>\\n    <path>/dev/%s</path>\\n  </target>\\n</pool>\\n\" \"$vg\" \"$vg\" > {P}/lvm-vm.xml\n"
     f"cat {P}/lvm-vm.xml\n\n"
     "# 실제 서버에서는 virsh pool-define /srv/pool/lvm-vm.xml; virsh pool-start lvm-vm; virsh pool-autostart lvm-vm\n"
     "# 이 풀에서 vol-create-as 로 만든 볼륨은 파일이 아니라 논리 볼륨(/dev/VG/이름)이고 형식은 늘 raw 다\n"
     "# <source> 에 <device path='/dev/sdX'/> 를 적고 pool-build 하면 그 디스크로 VG 를 새로 만든다. 이미 있는 VG 에 build 하면 안 된다",
     pl(G3),
     [chk('lvm-vm 이라는 logical 풀이다', pl(C3a)),
      chk('새 디스크의 볼륨 그룹을 lvm2 형식으로 쓴다', pl(C3b))])

# ---------------------------------------------------------------- 4 볼륨이 속한 풀
G4 = HEAD + r'''
system('mkdir -p /srv/pool/pools');
my $I = '/var/lib/libvirt/images';
my $vg = (shuffle qw(vg_vms vg_kvm vg_guest))[0];
my $nfs = (shuffle qw(nfs-vm nfs-store))[0];
my %pool = (default => ['dir', $I], iso => ['dir', "$I/iso"], $nfs => ['netfs', "$I/$nfs"], 'lvm-vm' => ['logical', "/dev/$vg"], backup => ['dir', '/srv/backup/vm']);
for my $n (keys %pool) {
    my ($ty, $tp) = @{$pool{$n}};
    my $src = $ty eq 'netfs' ? "    <host name='nfs01.example.com'/>\n    <dir path='/export/vmstore'/>\n    <format type='nfs'/>\n"
            : $ty eq 'logical' ? "    <name>$vg</name>\n    <format type='lvm2'/>\n" : '';
    wf("/srv/pool/pools/$n.xml", "<pool type='$ty'>\n  <name>$n</name>\n  <uuid>" . uuid() . "</uuid>\n  <source>\n$src  </source>\n  <target>\n    <path>$tp</path>\n  </target>\n</pool>\n");
}
my @vm = (shuffle qw(web01 web02 api01 db01 mon01 ci01 mail01 git01))[0 .. 3];
my $iso = ["$I/iso/ubuntu-22.04.5-live-server-amd64.iso", 'iso'];
my @tpl = (sub { (["$I/$_[0].qcow2", 'default'], ["/dev/$vg/$_[0]-db", 'lvm-vm']) },
           sub { (["$I/$nfs/$_[0].qcow2", $nfs], ["/srv/backup/vm/$_[0]-restore.qcow2", 'backup']) },
           sub { (["$I/$nfs/$_[0].qcow2", $nfs], ["/dev/$vg/$_[0]-data", 'lvm-vm']) },
           sub { (["$I/$_[0].qcow2", 'default'], ["/srv/old/$_[0]-legacy.img", '-']) });
my @k = shuffle 0 .. 3; my $wi = int rand 4; my $we = int rand 4;
my (@disk, $o);
for my $j (0 .. 3) {
    my @d = $tpl[$k[$j]]->($vm[$j]);
    push @disk, @d;
    $o .= "# virsh domblklist $vm[$j]\n Target   Source\n" . ('-' x 60) . "\n";
    my $i = 0;
    $o .= sprintf(" %-8s %s\n", 'vd' . chr(97 + $i++), $_->[0]) for @d;
    if ($j == $wi) { $o .= sprintf(" %-8s %s\n", 'sda', $iso->[0]); push @disk, $iso }
    $o .= sprintf(" %-8s %s\n", 'sdb', '-') if $j == $we;
    $o .= "\n";
}
wf('/srv/pool/domblklist.txt', $o);
wf('/var/tmp/.lab_map', join('', map { "$_->[0] $_->[1]\n" } @disk));
'''

b.nt('디스크 경로로 어느 풀의 볼륨인지 가리기',
     f'이 호스트의 풀 정의(`virsh pool-dumpxml` 결과)가 `{P}/pools/*.xml` 에, VM 네 대의 `virsh domblklist` 결과가 `{P}/domblklist.txt` 에 있습니다. '
     '풀을 옮기기 전에 VM 디스크마다 어느 풀에 들어 있는지 정리하려 합니다.\n\n'
     '`/tmp/vol-pool.txt` 에 `디스크경로 풀이름` 을 디스크 하나에 한 줄씩 쓰세요. 어느 풀에도 속하지 않는 경로는 풀 이름 자리에 `-` 를 씁니다. '
     '비어 있는 장치(Source 가 `-`)는 뺍니다. 줄 순서는 상관없습니다.',
     '풀의 볼륨은 그 풀의 `<target>` 의 `<path>` 디렉터리 **바로 아래**에 있는 파일(logical 풀이면 장치)입니다. 그래서 경로를 디렉터리와 파일 이름으로 나눠, '
     '디렉터리가 어느 풀의 target 경로와 똑같은지 봅니다. 앞부분만 같다고 그 풀의 볼륨은 아닙니다. `dirname 경로` 가 디렉터리 부분을 줍니다(예: `dirname /a/b/c.img` 는 `/a/b`).',
     f"grep -H '<path>' {P}/pools/*.xml; cat {P}/domblklist.txt\n"
     f"for p in $(awk '$1 ~ /^(vd|sd)/ && $2 != \"-\" {{print $2}}' {P}/domblklist.txt); do\n"
     "  d=$(dirname $p); n=-\n"
     f"  for f in {P}/pools/*.xml; do grep -q \"<path>$d</path>\" $f && n=$(sed -n 's|.*<name>\\(.*\\)</name>.*|\\1|p' $f | head -1); done\n"
     "  echo \"$p $n\"\n"
     "done > /tmp/vol-pool.txt\ncat /tmp/vol-pool.txt\n\n"
     "# /var/lib/libvirt/images/iso/ 아래 ISO 는 default 가 아니라 iso 풀의 볼륨이다. NFS 를 붙인 하위 디렉터리도 마찬가지다\n"
     "# 실제 서버에서는 virsh vol-pool 경로 로 바로 물어볼 수 있다. 풀에 속하지 않은 경로는 오류가 난다\n"
     "# 어느 풀에도 없는 디스크는 libvirt 가 볼륨으로 관리하지 않으므로 vol-list·vol-delete 로 보이지 않는다",
     pl(G4),
     [chk('/tmp/vol-pool.txt 의 디스크와 풀이 맞다', same_set('/tmp/vol-pool.txt', '/var/tmp/.lab_map'))])

# ---------------------------------------------------------------- 5 rbd 볼륨은 raw
G5 = HEAD + r'''
my $vm = (shuffle qw(app01 app02 erp01 crm01))[0];
my $pool = (shuffle qw(vms libvirt-pool kvm))[0];
my @r = ("$vm-data", "$vm-logs", "$vm-cache");
my @bad = grep { rand() < 0.5 } @r[1, 2];
@bad = ($r[0], @bad);
my %bad = map { $_ => 1 } @bad;
my $sec = uuid();
my $x = "<domain type='kvm'>\n  <name>$vm</name>\n  <uuid>" . uuid() . "</uuid>\n  <memory unit='KiB'>4194304</memory>\n  <vcpu placement='static'>2</vcpu>\n"
      . "  <os>\n    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>\n  </os>\n  <devices>\n    <emulator>/usr/bin/qemu-system-x86_64</emulator>\n"
      . "    <disk type='file' device='disk'>\n      <driver name='qemu' type='qcow2'/>\n      <source file='/var/lib/libvirt/images/$vm.qcow2'/>\n"
      . "      <target dev='vda' bus='virtio'/>\n    </disk>\n";
my @t = shuffle @r; my $i = 1;
for my $v (@t) {
    $x .= "    <disk type='network' device='disk'>\n      <driver name='qemu' type='" . ($bad{$v} ? 'qcow2' : 'raw') . "' cache='none'/>\n"
        . "      <auth username='libvirt'>\n        <secret type='ceph' uuid='$sec'/>\n      </auth>\n"
        . "      <source protocol='rbd' name='$pool/$v'>\n        <host name='192.0.2.11' port='6789'/>\n        <host name='192.0.2.12' port='6789'/>\n      </source>\n"
        . "      <target dev='vd" . chr(97 + $i++) . "' bus='virtio'/>\n    </disk>\n";
}
$x .= "  </devices>\n</domain>\n";
wf("/srv/pool/$vm.xml", $x);
wf('/srv/pool/vol-list.txt', "# virsh vol-list ceph-$pool --details\n Name" . (' ' x 12) . "Path" . (' ' x 22) . "Type      Capacity    Allocation\n" . ('-' x 78) . "\n"
   . join('', map { my $c = (20 + int rand 200) * $GiB; sprintf " %-15s %-25s %-9s %-11s %s\n", $_, "$pool/$_", 'network', cap($c), cap($c * (0.05 + rand 0.9)) } sort @r));
(my $e = $x) =~ s/type='qcow2' cache='none'/type='raw' cache='none'/g;
$e =~ s/"/'/g; $e =~ s/\s+//g;
wf('/var/tmp/.lab_vm', "$vm\n");
wf('/var/tmp/.lab_exp', $e);
'''

C5_HEAD = r'''use strict;
sub slurp { open my $f, '<', $_[0] or exit 1; local $/; <$f> }
my ($vm) = split ' ', slurp('/var/tmp/.lab_vm');
my $t = slurp("/srv/pool/$vm.xml");
my @d = $t =~ m{(<disk\b.*?</disk>)}gs;
exit 1 unless @d;
'''
C5a = C5_HEAD + r'''
my $n = 0;
for (@d) {
    next unless /protocol=["']rbd["']/;
    $n++;
    my ($ty) = /<driver\b[^>]*\btype=["']([^"']*)["']/;
    exit 1 unless defined $ty && $ty eq 'raw';
}
exit($n == 3 ? 0 : 1);
'''
C5b = C5_HEAD + r'''
(my $c = $t) =~ s/"/'/g; $c =~ s/\s+//g;
exit($c eq slurp('/var/tmp/.lab_exp') ? 0 : 1);
'''

b.nt('rbd 볼륨을 qcow2 로 적은 VM 정의 고치기',
     f'Ceph RBD 풀의 볼륨을 붙인 VM 의 정의를 점검합니다. VM 정의는 `{P}/<VM>.xml` 하나이고, 풀의 볼륨 목록은 `{P}/vol-list.txt` 에 있습니다. '
     '앞 퀴즈에서 본 것처럼 libvirt 의 rbd 풀은 **raw 볼륨만** 다루므로 RBD 디스크의 driver type 은 raw 로 맞춰야 합니다. 그런데 누가 정의를 다른 VM 에서 복사해 오면서 일부 RBD 디스크의 형식을 qcow2 로 적었습니다.\n\n'
     'RBD 디스크(`<disk type=\'network\'>` 에 `protocol=\'rbd\'`)의 `<driver type=...>` 을 모두 맞게 고치세요. 로컬 파일 디스크와 XML 의 다른 부분은 그대로 둡니다.',
     '로컬 파일 디스크(`<disk type=\'file\'>`)는 진짜 qcow2 파일이라 바꾸면 안 됩니다. 파일 전체에서 qcow2 를 raw 로 한꺼번에 바꾸면 그 디스크까지 바뀝니다. '
     'RBD 디스크의 driver 줄에만 있는 다른 속성을 찾아 그 줄만 고치거나, 하나씩 고칩니다.',
     f"x=$(ls {P}/*.xml); grep -n \"<disk\\|driver\\|protocol\" $x; cat {P}/vol-list.txt\n"
     "sed -i \"s/<driver name='qemu' type='qcow2' cache='none'\\/>/<driver name='qemu' type='raw' cache='none'\\/>/\" $x\n"
     "grep -n \"<disk\\|driver\" $x\n\n"
     "# rbd 풀은 raw 볼륨만 다루므로 RBD 디스크의 driver type 은 raw 로 맞춘다\n"
     "# 로컬 파일 디스크의 cache 속성은 없으므로 이 sed 는 RBD 디스크의 driver 줄만 바꾼다\n"
     "# Ceph 쪽에서 스냅샷·복제(clone)를 쓰므로 qcow2 의 백킹 체인이 필요 없다. 실제 서버에서는 virsh edit VM 으로 고친다",
     pl(G5),
     [chk('RBD 디스크가 모두 raw 다', pl(C5a)),
      chk('로컬 디스크와 다른 부분은 그대로다', pl(C5b))])

b.choice('logical 풀에서 볼륨을 만들면',
         'logical 풀 `lvm-vm`(볼륨 그룹 `vg_vms`)에서 `virsh vol-create-as lvm-vm db01-data 50G` 를 실행했습니다. 실제로 무엇이 생길까요?',
         '앞 퀴즈에서 logical 풀이 무엇을 바탕으로 한다고 했는지 떠올려 보세요.',
         ['vg_vms 볼륨 그룹에 50G 짜리 논리 볼륨 /dev/vg_vms/db01-data 가 생긴다', '/var/lib/libvirt/images 에 50G 짜리 qcow2 파일 db01-data 가 생긴다',
          '새 디스크에 50G 짜리 파티션 db01-data 가 생기고 파티션 표가 바뀐다', 'Ceph 풀에 50G 짜리 RBD 이미지 db01-data 가 생기고 VM 에 붙는다'], 0,
         'logical 풀의 볼륨은 볼륨 그룹에서 잘라 낸 LVM 논리 볼륨이고 `/dev/VG/이름` 장치로 보입니다. 파일을 만드는 것은 dir·fs·netfs, 파티션을 만드는 것은 disk, '
         'RBD 이미지를 만드는 것은 rbd 풀입니다. 볼륨을 만든다고 VM 에 저절로 붙지는 않습니다.')

b.fill('NFS 풀의 형식',
       'netfs 풀의 `<source>` 에 NFS 로 붙인다고 형식을 적으려 합니다. 빈칸을 고르세요.',
       '앞 퀴즈에서 netfs 의 기본값은 auto 라고 했습니다. 여기서는 프로토콜을 정해서 적습니다.',
       "<format type='{0}'/>",
       ['nfs', 'lvm2', 'raw', 'dos'], [0],
       'netfs 풀의 형식은 붙이는 프로토콜(nfs 등)이고 적지 않으면 auto 입니다. lvm2 는 logical 풀, dos 는 disk 풀의 파티션 표 형식, raw 는 볼륨 형식입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# running 인 풀의 Available 을 단위까지 견준다. MiB < GiB < TiB 다
cat /srv/pool/pool-list.txt

echo backup > /tmp/lowpool.txt

# --details 를 빼면 Name·State·Autostart 만 나온다. 풀 하나만 볼 때는 virsh pool-info 풀이름
# netfs·rbd 처럼 여러 호스트가 함께 쓰는 풀의 남은 공간은 다른 호스트가 쓰는 만큼 줄어든다. 숫자는 pool-refresh 뒤에 다시 본다''',
    2: EX + '''cat /srv/pool/ticket.txt /srv/pool/default.xml

# 이 호스트의 주소가 든 줄의 경로를 쓴다
cat /srv/pool/showmount.txt

cat > /srv/pool/nfs-vm.xml <<'EOF'
<pool type='netfs'>
  <name>nfs-vm</name>
  <source>
    <host name='nfs02.example.com'/>
    <dir path='/export/kvm-disks'/>
    <format type='nfs'/>
  </source>
  <target>
    <path>/var/lib/libvirt/images/nfs-vm</path>
  </target>
</pool>
EOF

# 실제 서버에서는 virsh pool-define /srv/pool/nfs-vm.xml; virsh pool-build nfs-vm(붙일 디렉터리 만들기); virsh pool-start nfs-vm; virsh pool-autostart nfs-vm
# pool-start 가 NFS 를 붙인다(mount). 붙이지 못하면 풀이 시작되지 않으니 showmount 로 이 호스트에 열려 있는지 먼저 본다
# 여러 호스트가 같은 내보내기를 같은 경로에 붙이면 VM 을 호스트 사이에서 옮길 때 디스크 경로가 그대로다''',
    3: EX + '''cat /srv/pool/ticket.txt

# pvs 표에서 티켓의 디스크 줄에 적힌 VG 를 쓴다
cat /srv/pool/lvm.txt

cat > /srv/pool/lvm-vm.xml <<'EOF'
<pool type='logical'>
  <name>lvm-vm</name>
  <source>
    <name>vg_vms</name>
    <format type='lvm2'/>
  </source>
  <target>
    <path>/dev/vg_vms</path>
  </target>
</pool>
EOF

# 실제 서버에서는 virsh pool-define /srv/pool/lvm-vm.xml; virsh pool-start lvm-vm; virsh pool-autostart lvm-vm
# 이 풀에서 vol-create-as 로 만든 볼륨은 파일이 아니라 논리 볼륨(/dev/VG/이름)이고 형식은 늘 raw 다
# <source> 에 <device path='/dev/sdX'/> 를 적고 pool-build 하면 그 디스크로 VG 를 새로 만든다. 이미 있는 VG 에 build 하면 안 된다''',
    4: EX + '''# 풀마다 맡은 디렉터리를 보고, 디스크 경로에서 파일 이름을 뺀 부분과 견준다
grep '<path>' /srv/pool/pools/*.xml
cat /srv/pool/domblklist.txt

cat > /tmp/vol-pool.txt <<'EOF'
/var/lib/libvirt/images/ci01.qcow2 default
/dev/vg_vms/ci01-db lvm-vm
/var/lib/libvirt/images/iso/ubuntu-22.04.5-live-server-amd64.iso iso
/var/lib/libvirt/images/nfs-store/git01.qcow2 nfs-store
/srv/backup/vm/git01-restore.qcow2 backup
/var/lib/libvirt/images/api01.qcow2 default
/srv/old/api01-legacy.img -
/var/lib/libvirt/images/nfs-store/db01.qcow2 nfs-store
/dev/vg_vms/db01-data lvm-vm
EOF

# /var/lib/libvirt/images/iso/ 아래 ISO 는 default 가 아니라 iso 풀의 볼륨이다. NFS 를 붙인 하위 디렉터리도 마찬가지다
# 실제 서버에서는 virsh vol-pool 경로 로 바로 물어볼 수 있다. 풀에 속하지 않은 경로는 오류가 난다
# 어느 풀에도 없는 디스크는 libvirt 가 볼륨으로 관리하지 않으므로 vol-list·vol-delete 로 보이지 않는다''',
    5: EX + '''grep -n -e '<disk' -e '<driver' -e protocol /srv/pool/erp01.xml

# RBD 디스크의 driver 줄에만 cache='none' 이 있다. 그 줄의 qcow2 만 바꾼다
sed -i "/cache='none'/s/qcow2/raw/" /srv/pool/erp01.xml
grep -n -e '<disk' -e '<driver' /srv/pool/erp01.xml

# rbd 풀은 raw 볼륨만 다루므로 RBD 디스크의 driver type 은 raw 로 맞춘다
# 로컬 파일 디스크의 cache 속성은 없으므로 이 sed 는 RBD 디스크의 driver 줄만 바꾼다
# Ceph 쪽에서 스냅샷·복제(clone)를 쓰므로 qcow2 의 백킹 체인이 필요 없다. 실제 서버에서는 virsh edit VM 으로 고친다''',
})

if __name__ == '__main__':
    preview(b)
