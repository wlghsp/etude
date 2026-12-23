import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1386: 가상화 단원 48(가상화 기초) 쉬운 실습 — 퀴즈 417(libvirt 스토리지 풀: 풀과 볼륨, dir·fs·netfs·logical·disk·iscsi·rbd) 바로 뒤,
#   실습 1354(스토리지 풀 종류별로 다루기) 앞이나 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 가상화는 실습 비율(문제 기준) 37.1% 로 다른 비공개 분야보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 417 은 iscsi·fs·disk 풀을 퀴즈로만 다룬다(1354 는 dir·netfs·logical·rbd 실습).
# 주제: 1) iscsiadm 탐색 결과로 iscsi 풀 XML 쓰기, 2) iscsi 풀의 LUN 볼륨(unit:0:0:N)을 type='volume' 디스크로 VM 에 붙이는 XML,
#   3) 진짜 파일시스템 이미지를 blkid 로 읽어 아직 쓰지 않는 장치로 fs 풀 XML 쓰기, 4) 진짜 파티션 표를 fdisk 로 읽어 disk 풀 XML(format)과
#   볼륨(파티션) 이름 적기, 5) sfdisk -F 로 disk 풀에 만들 수 있는 가장 큰 새 볼륨 크기 구하기.
# 겹침 점검: 가상화 분야 전체 실습 제목 + new_sets·migrations 를 "type='iscsi'"·"type='fs'"·"type='disk'"·iscsiadm·"unit:0:0"·by-path·
#   "type='volume'"·"pool="·blkid·"sfdisk -F"·"list-free"·"Disklabel" 로 grep 했다. 1354 는 netfs·logical·rbd 풀 XML 과 여유가 가장 적은 풀,
#   609 는 dir 풀 만들기·볼륨 만들기·VM 에 붙이기(파일 경로), 스토리지 분야 1037 은 sfdisk 로 GPT 나누기·정렬(파티션 작업 자체)이라, 여기서는
#   iscsi·fs·disk 풀 XML 과 풀 볼륨을 type='volume' 으로 붙이기, disk 풀에서 만들 수 있는 크기만 다룬다.
# 샌드박스 linux(etude-linux): libvirt·iscsiadm 이 없다. iscsiadm 출력·vol-list 는 사본, 장치는 진짜 이미지 파일(/srv/vm/dev/sdX 가 그 호스트의 /dev/sdX 사본)이라
#   blkid·fdisk·sfdisk 를 실제로 쓴다. 채점은 perl 정규식으로 XML 구조를 본다.
# 기대값은 /var/tmp/.lab_* 에 남긴다(위협 모델 안). 이름·주소·크기는 매번 바꾼다.

V = '/srv/vm'


def pl(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | perl -"


def same(f, e):
    # 빈 줄·줄 끝 공백을 무시하고, 칸 사이 공백을 하나로 맞춘 뒤 정렬해서 비교한다
    return (f'[ -s {e} ] && [ "$(grep -v "^[[:space:]]*$" {f} | sed "s/[[:space:]][[:space:]]*/ /g; s/^ //; s/ $//" | sort)" = "$(sort {e})" ]')


HEAD = r'''use strict; use warnings; use List::Util qw(shuffle max); umask 022;
system('rm -rf /srv/vm /var/tmp/.lab_* /tmp/*.txt /tmp/*.xml /tmp/*.j; mkdir -p /srv/vm');
sub wf { my ($p, $t) = @_; open my $f, '>', $p or die "$p: $!"; print $f $t; close $f }
sub run { system(@_) == 0 or die "@_" }
'''

XMLP = r'''
sub slurp { open my $f, '<', $_[0] or exit 1; local $/; <$f> }
sub attrs { my %a; my $s = shift; while ($s =~ /([\w:-]+)\s*=\s*(['"])(.*?)\2/gs) { $a{$1} = $3 } \%a }
# <pool type=T> 를 읽어 이름, source 안 요소들의 속성, target path 를 돌려준다
sub pool {
    my $x = shift; $x =~ s/<!--.*?-->//gs;
    exit 1 unless $x =~ m{^\s*(<\?xml[^>]*>\s*)?<pool\b([^>]*)>(.*)</pool>\s*$}s;
    my ($a, $b) = (attrs($2), $3);
    my @nm = $b =~ m{<name>\s*([^<]*?)\s*</name>}g; exit 1 unless @nm == 1;
    exit 1 unless $b =~ m{<source>(.*?)</source>}s; my $s = $1; my %s;
    while ($s =~ m{<(\w+)\b([^>]*?)/?>}gs) { exit 1 if $s{$1}; $s{$1} = attrs($2) }
    exit 1 unless $b =~ m{<target>.*?<path>\s*([^<]*?)\s*</path>.*?</target>}s; (my $p = $1) =~ s{/+$}{};
    return ($a->{type} // '', $nm[0], \%s, $p);
}
'''

b = SetBuilder(1386, 'iscsi·fs·disk 스토리지 풀 손연습: iSCSI 타깃으로 풀 쓰기, LUN 을 VM 에 붙이기, 포맷된 장치로 fs 풀, 파티션 표로 disk 풀, 새 볼륨 크기',
               '앞 퀴즈에서 본 스토리지 풀 가운데 iscsi·fs·disk 풀을 직접 정의합니다. iSCSI 탐색 결과로 풀 XML 을 쓰고 LUN 볼륨을 VM 에 붙이고, '
               '진짜 디스크 이미지를 blkid·fdisk·sfdisk 로 읽어 fs 풀과 disk 풀을 정의하고 새로 만들 수 있는 볼륨 크기를 구합니다. '
               '이 실습 장비에는 libvirt·iSCSI 가 없어 장치는 이미지 파일로, iSCSI 쪽은 출력 사본으로 합니다.',
               'linux', '가상화', 48, 0, '🗄️',
               [{"title": "libvirt: Storage pool and volume XML format", "url": "https://libvirt.org/formatstorage.html"},
                {"title": "libvirt: Storage Management (iSCSI, filesystem, disk pools)", "url": "https://libvirt.org/storage.html"},
                {"title": "libvirt: Domain XML format (Hard drives, type='volume')", "url": "https://libvirt.org/formatdomain.html#hard-drives-floppy-disks-cdroms"}], 1386)
b.use_case = 'SAN 의 iSCSI LUN, 새로 꽂은 디스크, 미리 포맷한 장치를 libvirt 풀로 묶어 VM 디스크로 나눠 줄 때 바로 쓸 수 있어요.'

# ---------------------------------------------------------------- 1 iscsi 풀 XML
G1 = HEAD + r'''
my $ip = '192.0.2.' . (10 + int rand 200);
my $d = sprintf '%04d-%02d', 2019 + int rand 6, 1 + int rand 12;
my @t = (shuffle qw(vmstore backup archive dbstore scratch logs))[0 .. 3];
my $want = $t[int rand 4];
my $pool = (shuffle qw(san-vm san-a iscsi-pool1 lun-pool))[0];
my $out = "\$ iscsiadm -m discovery -t sendtargets -p $ip\n";
$out .= "$ip:3260,1 iqn.$d.com.example:storage.$_\n" for @t;
wf('/srv/vm/discovery.txt', $out);
wf('/srv/vm/ticket.txt', "- 스토리지 서버 $ip 의 iSCSI 타깃 중 이름이 '.$want' 로 끝나는 것을 libvirt 풀로 만든다\n- 풀 이름: $pool\n"
    . "- 볼륨 경로는 재부팅해도 바뀌지 않게 /dev/disk/by-path 아래 이름을 쓴다\n");
wf('/var/tmp/.lab_i1', "$pool\n$ip\niqn.$d.com.example:storage.$want\n");
'''

C1 = XMLP + r'''
my ($pool, $ip, $iqn) = split /\n/, slurp('/var/tmp/.lab_i1');
my ($type, $name, $s, $p) = pool(slurp('/tmp/iscsi-pool.xml'));
exit 1 unless $type eq 'iscsi' && $name eq $pool && $p eq '/dev/disk/by-path';
exit 1 unless $s->{host} && ($s->{host}{name} // '') eq $ip && ($s->{host}{port} // 3260) == 3260;
exit 1 unless $s->{device} && ($s->{device}{path} // '') eq $iqn;
exit 1 if grep { !/^(host|device|initiator|iqn|auth|secret)$/ } keys %$s;
exit 0;
'''

b.nt('iSCSI 탐색 결과로 iscsi 풀 정의하기',
     'iscsi 풀은 원격 iSCSI 타깃 하나에 로그인해 그 안의 LUN 들을 볼륨으로 보여 줍니다. 풀 XML 은 이런 꼴입니다.\n\n'
     '```xml\n<pool type=\'iscsi\'>\n  <name>풀이름</name>\n  <source>\n    <host name=\'스토리지 서버 주소\' port=\'3260\'/>\n    <device path=\'타깃 IQN\'/>\n'
     '  </source>\n  <target>\n    <path>볼륨이 보일 디렉터리</path>\n  </target>\n</pool>\n```\n\n'
     f'스토리지 서버에서 받은 타깃 목록(`iscsiadm` 탐색 결과)이 `{V}/discovery.txt` 에, 요청이 `{V}/ticket.txt` 에 있습니다. '
     '요청에 맞는 풀 XML 을 `/tmp/iscsi-pool.xml` 에 쓰세요. (실제 서버라면 `virsh pool-define` 으로 등록합니다.)',
     '탐색 결과 한 줄은 `주소:포트,태그 IQN` 꼴입니다. `<device path>` 에는 장치 파일이 아니라 타깃의 IQN 을 그대로 씁니다.',
     f"cat {V}/discovery.txt {V}/ticket.txt\n"
     f"want=$(sed -n \"s/.*'\\.\\([a-z]*\\)' 로 끝나는.*/\\1/p\" {V}/ticket.txt); pool=$(sed -n 's/^- 풀 이름: //p' {V}/ticket.txt)\n"
     f"set -- $(grep \"storage\\.$want$\" {V}/discovery.txt); ip=${{1%%:*}}; iqn=$2\n"
     "cat > /tmp/iscsi-pool.xml <<EOF\n<pool type='iscsi'>\n  <name>$pool</name>\n  <source>\n    <host name='$ip' port='3260'/>\n    <device path='$iqn'/>\n"
     "  </source>\n  <target>\n    <path>/dev/disk/by-path</path>\n  </target>\n</pool>\nEOF\n"
     "cat /tmp/iscsi-pool.xml\n\n"
     "# 실제 서버: virsh pool-define /tmp/iscsi-pool.xml; virsh pool-start 풀; virsh pool-autostart 풀. pool-start 때 libvirt 가 타깃에 로그인한다\n"
     "# /dev/sdX 이름은 로그인 순서·재부팅에 따라 바뀔 수 있어서, 주소·IQN·LUN 번호가 들어간 /dev/disk/by-path 를 쓴다\n"
     "# CHAP 인증이 필요하면 <source> 안에 <auth type='chap' username='...'><secret usage='...'/></auth> 를 더한다",
     pl(G1),
     [chk('/tmp/iscsi-pool.xml 이 요청한 타깃의 iscsi 풀이다', pl(C1))])

# ---------------------------------------------------------------- 2 LUN 을 VM 에 붙이기
G2 = HEAD + r'''
my $ip = '192.0.2.' . (10 + int rand 200);
my $iqn = 'iqn.2023-0' . (1 + int rand 9) . '.com.example:storage.' . (shuffle qw(vmstore dbstore appstore))[0];
my $pool = (shuffle qw(san-vm san-a iscsi-pool1 lun-pool))[0];
my @sz = shuffle(50, 100, 200, 500, 1024, 20);
my $k = 4 + int rand 2; @sz = @sz[0 .. $k - 1];
my $want = $sz[int rand $k];
my $vm = (shuffle qw(db01 db02 app01 mail01 git01))[0];
my $out = "\$ virsh vol-list $pool --details\n Name         Path                                                                         Type    Capacity     Allocation\n"
        . ('-' x 124) . "\n";
my $lun;
for my $i (0 .. $k - 1) {
    my $n = $i + 1; my $c = $sz[$i] >= 1024 ? sprintf('%.2f TiB', $sz[$i] / 1024) : sprintf('%.2f GiB', $sz[$i]);
    $out .= sprintf(" %-12s %-76s %-7s %-12s %s\n", "unit:0:0:$n", "/dev/disk/by-path/ip-$ip:3260-iscsi-$iqn-lun-$n", 'block', $c, $c);
    $lun = "unit:0:0:$n" if $sz[$i] == $want;
}
wf('/srv/vm/vol-list.txt', $out);
my $wc = $want >= 1024 ? sprintf('%.2f TiB', $want / 1024) : "$want GiB";
wf('/srv/vm/ticket.txt', "- 풀 $pool 의 LUN 가운데 용량이 $wc 인 것을 VM $vm 의 두 번째 디스크(vdb, virtio)로 붙인다\n"
    . "- 장치 경로가 아니라 풀의 볼륨으로 적는다 (<disk type='volume'>). 형식은 raw\n");
wf('/var/tmp/.lab_i2', "$pool\n$lun\n");
'''

C2 = XMLP + r'''
my ($pool, $lun) = split /\n/, slurp('/var/tmp/.lab_i2');
my $x = slurp('/tmp/disk.xml'); $x =~ s/<!--.*?-->//gs;
exit 1 unless $x =~ m{^\s*(<\?xml[^>]*>\s*)?<disk\b([^>]*)>(.*)</disk>\s*$}s;
my ($a, $b) = (attrs($2), $3);
exit 1 unless ($a->{type} // '') eq 'volume' && ($a->{device} // 'disk') eq 'disk';
my %c; while ($b =~ m{<(\w+)\b([^>]*?)/?>}gs) { exit 1 if $c{$1}; $c{$1} = attrs($2) }
exit 1 unless $c{source} && ($c{source}{pool} // '') eq $pool && ($c{source}{volume} // '') eq $lun;
exit 1 unless $c{target} && ($c{target}{dev} // '') eq 'vdb' && ($c{target}{bus} // '') eq 'virtio';
exit 1 if $c{driver} && ($c{driver}{type} // 'raw') ne 'raw';
exit 0;
'''

b.nt('iscsi 풀의 LUN 을 VM 디스크로 붙이는 XML 쓰기',
     'iscsi 풀의 볼륨은 LUN 하나하나이고, 이름이 `unit:0:0:N` 꼴입니다(N 이 LUN 번호). VM 정의에는 장치 경로 대신 **풀과 볼륨 이름**으로 디스크를 적을 수 있습니다. '
     '그러면 장치 경로가 바뀌어도 libvirt 가 풀에서 찾아 줍니다.\n\n'
     '```xml\n<disk type=\'volume\' device=\'disk\'>\n  <driver name=\'qemu\' type=\'raw\'/>\n  <source pool=\'풀이름\' volume=\'볼륨이름\'/>\n  <target dev=\'vdb\' bus=\'virtio\'/>\n</disk>\n```\n\n'
     f'풀의 볼륨 목록이 `{V}/vol-list.txt` 에, 요청이 `{V}/ticket.txt` 에 있습니다. 요청에 맞는 디스크 장치 XML 을 `/tmp/disk.xml` 에 쓰세요. '
     '(실제 서버라면 `virsh attach-device VM /tmp/disk.xml --config` 로 붙입니다.)',
     '용량 칸의 단위(GiB·TiB)까지 맞춰 보고 그 줄의 Name 칸을 씁니다. 1 TiB 는 1024 GiB 입니다.',
     f"cat {V}/vol-list.txt {V}/ticket.txt\n"
     f"pool=$(sed -n 's/^- 풀 \\([^ ]*\\) 의.*/\\1/p' {V}/ticket.txt); cap=$(sed -n 's/.*용량이 \\([0-9.]*\\) \\([GT]iB\\) 인.*/\\1 \\2/p' {V}/ticket.txt); echo $pool $cap\n"
     f"set -- $cap; lun=$(awk -v c=$1 -v u=$2 '$1 ~ /^unit:/ && $4+0==c+0 && $5==u {{print $1}}' {V}/vol-list.txt); echo $lun\n"
     "cat > /tmp/disk.xml <<EOF\n<disk type='volume' device='disk'>\n  <driver name='qemu' type='raw'/>\n  <source pool='$pool' volume='$lun'/>\n"
     "  <target dev='vdb' bus='virtio'/>\n</disk>\nEOF\ncat /tmp/disk.xml\n\n"
     "# iscsi 풀의 볼륨은 스토리지 서버에서 미리 만든 LUN 이라 virsh vol-create 로 새로 만들 수 없다(앞 퀴즈). 새 LUN 은 스토리지 쪽에서 만든 뒤 virsh pool-refresh 로 보인다\n"
     "# 여러 호스트가 같은 LUN 을 보는 공유 스토리지면 마이그레이션 때 디스크를 복사할 필요가 없다\n"
     "# 실제 서버: virsh attach-device VM /tmp/disk.xml --live --config",
     pl(G2),
     [chk('/tmp/disk.xml 이 요청한 LUN 을 풀의 볼륨으로 vdb 에 붙인다', pl(C2))])

# ---------------------------------------------------------------- 3 fs 풀
G3 = HEAD + r'''
my $D = '/srv/vm/dev';
run("mkdir -p $D /srv/vm/pools");
my @dev = (shuffle qw(sdb sdc sdd sde))[0 .. 2];
my ($used, $free, $blank) = @dev;
my %fsx = ($used => (qw(xfs ext4))[int rand 2], $free => (qw(xfs ext4))[int rand 2]);
for my $d ($used, $free) {
    run('truncate', '-s', '320M', "$D/$d");
    if ($fsx{$d} eq 'xfs') { run('mkfs.xfs', '-q', "$D/$d") } else { run('sh', '-c', "mkfs.ext4 -q -F $D/$d >/dev/null 2>&1") }
}
run('truncate', '-s', '320M', "$D/$blank");
my $up = (shuffle qw(bulk old-images media))[0];
wf("/srv/vm/pools/$up.xml", "<pool type='fs'>\n  <name>$up</name>\n  <source>\n    <device path='/dev/$used'/>\n    <format type='$fsx{$used}'/>\n  </source>\n"
    . "  <target>\n    <path>/var/lib/libvirt/$up</path>\n  </target>\n</pool>\n");
my $name = (shuffle qw(fast ssd-pool fastvm))[0];
wf('/srv/vm/ticket.txt', "- 이미 파일시스템이 만들어져 있고 아직 어느 풀도 쓰지 않는 장치를 fs 풀 '$name' 으로 만든다 (새로 포맷하지 않는다)\n"
    . "- 마운트할 곳: /var/lib/libvirt/images/$name\n- 이 호스트의 기존 풀 정의: /srv/vm/pools/\n- 장치 사본: /srv/vm/dev/<이름> 은 이 호스트의 /dev/<이름> 이다\n");
wf('/var/tmp/.lab_f', "$name\n/dev/$free\n$fsx{$free}\n");
'''

C3 = XMLP + r'''
my ($name, $dev, $fs) = split /\n/, slurp('/var/tmp/.lab_f');
my ($type, $nm, $s, $p) = pool(slurp('/tmp/fs-pool.xml'));
exit 1 unless $type eq 'fs' && $nm eq $name && $p eq "/var/lib/libvirt/images/$name";
exit 1 unless $s->{device} && ($s->{device}{path} // '') eq $dev;
exit 1 unless $s->{format} && ($s->{format}{type} // '') eq $fs;
exit 1 if grep { !/^(device|format)$/ } keys %$s;
exit 0;
'''

b.nt('포맷된 장치로 fs 풀 정의하기',
     'fs 풀은 이미 파일시스템이 있는 블록 장치를 `pool-start` 때 대상 디렉터리에 마운트하고, 그 안의 파일을 볼륨으로 다룹니다.\n\n'
     '```xml\n<pool type=\'fs\'>\n  <name>풀이름</name>\n  <source>\n    <device path=\'/dev/장치\'/>\n    <format type=\'파일시스템 종류\'/>\n  </source>\n'
     '  <target>\n    <path>마운트할 디렉터리</path>\n  </target>\n</pool>\n```\n\n'
     f'`{V}/ticket.txt` 의 요청대로 풀 XML 을 `/tmp/fs-pool.xml` 에 쓰세요. 어느 장치에 어떤 파일시스템이 있는지는 장치 사본을 직접 읽어 확인합니다.',
     '`blkid 파일` 은 파일이나 장치에 든 파일시스템의 TYPE 을 알려 줍니다(아무것도 없으면 아무것도 출력하지 않고 종료 코드 2). 이미 다른 풀이 쓰는 장치는 기존 풀 정의의 `<device path>` 로 압니다.',
     f"cat {V}/ticket.txt; cat {V}/pools/*.xml\n"
     f"for d in {V}/dev/*; do echo \"$d: $(blkid -o value -s TYPE $d)\"; done\n"
     f"name=$(sed -n \"s/.*fs 풀 '\\([^']*\\)'.*/\\1/p\" {V}/ticket.txt)\n"
     f"for d in {V}/dev/*; do t=$(blkid -o value -s TYPE $d) || continue; grep -q \"/dev/${{d##*/}}'\" {V}/pools/*.xml && continue; dev=/dev/${{d##*/}}; fs=$t; done; echo $dev $fs\n"
     "cat > /tmp/fs-pool.xml <<EOF\n<pool type='fs'>\n  <name>$name</name>\n  <source>\n    <device path='$dev'/>\n    <format type='$fs'/>\n  </source>\n"
     "  <target>\n    <path>/var/lib/libvirt/images/$name</path>\n  </target>\n</pool>\nEOF\ncat /tmp/fs-pool.xml\n\n"
     "# 실제 서버: virsh pool-define /tmp/fs-pool.xml; virsh pool-start 이름 (이때 마운트된다). 대상 디렉터리가 없으면 pool-build 로 만든다\n"
     "# format 을 틀리게 적으면 pool-start 의 마운트가 실패한다. 빈 장치를 fs 풀로 쓰려면 먼저 파일시스템을 만들어야 한다\n"
     "# 같은 장치를 두 풀이 마운트하면 파일시스템이 망가질 수 있다. 장치를 고르기 전에 기존 풀 정의와 findmnt 를 확인한다",
     pl(G3),
     [chk('/tmp/fs-pool.xml 이 알맞은 장치와 종류로 fs 풀을 정의한다', pl(C3))])

# ---------------------------------------------------------------- 4 disk 풀
GDISK = r'''
my $D = '/srv/vm/dev'; run("mkdir -p $D");
my $dev = (shuffle qw(sdb sdc sdd))[0];
my $lab = (qw(gpt dos))[int rand 2];
my $np = 2 + int rand 2;
# MiB 단위 배치: 1 부터 시작, 파티션과 빈 구간을 번갈아 둔다. 가장 큰 빈 구간은 한 곳만
my @gap = shuffle((40 + 8 * int rand 10), map { 4 + int rand 24 } 1 .. $np - 2);
my @psz = map { 16 * (2 + int rand 6) } 1 .. $np;
my $total = 1 + sum0(@psz) + sum0(@gap) + 8;
run('truncate', '-s', "${total}M", "$D/$dev");
my $s = "label: $lab\nunit: sectors\n\n"; my $at = 1;
for my $i (0 .. $np - 1) {
    $s .= sprintf("start=%d, size=%d, type=%s\n", $at * 2048, $psz[$i] * 2048, $lab eq 'gpt' ? '0FC63DAF-8483-4772-8E79-3D69D8477DE4' : '83');
    $at += $psz[$i] + ($i < $np - 1 ? $gap[$i] : 0);
}
run('sh', '-c', "printf '$s' | sfdisk -q $D/$dev >/dev/null 2>&1");
my $largest = max(@gap);
'''

G4 = HEAD + "use List::Util qw(sum0);\n" + GDISK + r'''
my $name = (shuffle qw(rawdisk disk-pool2 parts))[0];
wf('/srv/vm/ticket.txt', "- 장치 /dev/$dev 를 disk 풀 '$name' 으로 만든다. 파티션 표는 이미 있으니 그대로 쓴다\n- 장치 사본: /srv/vm/dev/$dev\n");
wf('/var/tmp/.lab_d', "$name\n/dev/$dev\n$lab\n");
wf('/var/tmp/.lab_vols', join('', map { "$dev$_\n" } 1 .. $np));
'''

C4 = XMLP + r'''
my ($name, $dev, $lab) = split /\n/, slurp('/var/tmp/.lab_d');
my ($type, $nm, $s, $p) = pool(slurp('/tmp/disk-pool.xml'));
exit 1 unless $type eq 'disk' && $nm eq $name && $p eq '/dev';
exit 1 unless $s->{device} && ($s->{device}{path} // '') eq $dev;
exit 1 unless $s->{format} && ($s->{format}{type} // '') eq $lab;
exit 1 if grep { !/^(device|format)$/ } keys %$s;
exit 0;
'''

b.nt('파티션 표를 읽어 disk 풀 정의하고 볼륨 이름 적기',
     'disk 풀은 디스크 하나를 통째로 맡아 그 **파티션**을 볼륨으로 다룹니다. 볼륨 이름은 파티션 장치 이름(예: `sdb1`)이고, `<format type>` 에는 디스크의 파티션 표 종류를 '
     '씁니다(GPT 면 `gpt`, MBR 이면 `dos`). 표 종류를 틀리게 적으면 libvirt 가 디스크를 제대로 읽지 못합니다.\n\n'
     '```xml\n<pool type=\'disk\'>\n  <name>풀이름</name>\n  <source>\n    <device path=\'/dev/장치\'/>\n    <format type=\'표 종류\'/>\n  </source>\n'
     '  <target>\n    <path>/dev</path>\n  </target>\n</pool>\n```\n\n'
     f'`{V}/ticket.txt` 의 요청입니다.\n\n'
     '1. 풀 XML 을 `/tmp/disk-pool.xml` 에 쓰세요.\n'
     '2. 풀을 시작하면 보일 볼륨 이름(지금 있는 파티션)을 한 줄에 하나씩 `/tmp/disk-vols.txt` 에 쓰세요.',
     '`fdisk -l 파일` 의 `Disklabel type:` 줄이 표 종류이고, 아래 표의 줄 하나가 파티션 하나입니다. 이미지 파일이라 파티션 이름이 `파일경로1` 꼴로 나오니 장치 이름으로 바꿔 씁니다.',
     f"cat {V}/ticket.txt; f=$(ls {V}/dev/*); d=${{f##*/}}; fdisk -l $f\n"
     f"name=$(sed -n \"s/.*disk 풀 '\\([^']*\\)'.*/\\1/p\" {V}/ticket.txt); lab=$(fdisk -l $f | awk '/^Disklabel type:/ {{print $3}}')\n"
     "cat > /tmp/disk-pool.xml <<EOF\n<pool type='disk'>\n  <name>$name</name>\n  <source>\n    <device path='/dev/$d'/>\n    <format type='$lab'/>\n  </source>\n"
     "  <target>\n    <path>/dev</path>\n  </target>\n</pool>\nEOF\n"
     "fdisk -l $f | awk -v f=$f -v d=$d 'index($1, f)==1 {sub(f, d, $1); print $1}' > /tmp/disk-vols.txt\n"
     "cat /tmp/disk-pool.xml /tmp/disk-vols.txt\n\n"
     "# 실제 서버: virsh pool-define /tmp/disk-pool.xml; virsh pool-start 이름; virsh vol-list 이름 --details 로 sdb1 같은 볼륨이 보인다\n"
     "# 새 볼륨(virsh vol-create-as)은 새 파티션을 만들고, vol-delete 는 파티션을 지운다. 지운 파티션의 데이터는 되돌리기 어렵다\n"
     "# 빈 디스크에 새 파티션 표를 쓰는 virsh pool-build 는 기존 파티션을 모두 잃게 할 수 있으니, 표가 이미 있는 디스크에는 쓰지 않는다",
     pl(G4),
     [chk('/tmp/disk-pool.xml 이 그 장치와 표 종류로 disk 풀을 정의한다', pl(C4)),
      chk('/tmp/disk-vols.txt 의 목록이 맞다', same('/tmp/disk-vols.txt', '/var/tmp/.lab_vols'))])

# ---------------------------------------------------------------- 5 새 볼륨 최대 크기
G5 = HEAD + "use List::Util qw(sum0);\n" + GDISK + r'''
my $name = (shuffle qw(rawdisk disk-pool2 parts))[0];
wf('/srv/vm/ticket.txt', "- disk 풀 '$name' 은 장치 /dev/$dev 를 쓴다 (장치 사본: /srv/vm/dev/$dev)\n"
    . "- 이 풀에 virsh vol-create-as 로 새 볼륨(파티션) 하나를 가능한 한 크게 만들려 한다\n");
wf('/var/tmp/.lab_max', "$largest\n");
'''

b.nt('disk 풀에 만들 수 있는 가장 큰 새 볼륨 크기 구하기',
     'disk 풀의 새 볼륨은 새 파티션이라 **이어진 빈 구간 하나** 안에 들어가야 합니다. 빈 공간의 합이 커도 여러 조각으로 흩어져 있으면 그중 가장 큰 조각만큼만 만들 수 있습니다.\n\n'
     f'`{V}/ticket.txt` 의 풀에 지금 만들 수 있는 새 볼륨의 최대 크기를 **MiB 단위 정수**로 `/tmp/max-mib.txt` 에 쓰세요.',
     '`sfdisk -F 장치` 는 파티션이 없는 빈 구간을 Start·End·Sectors 로 보여 줍니다. 섹터는 512 바이트이고 1 MiB 는 2048 섹터입니다. 맨 위 요약 줄의 크기는 모든 빈 구간의 합입니다.',
     f"cat {V}/ticket.txt; f=$(ls {V}/dev/*); sfdisk -F $f\n"
     "sfdisk -F $f | awk '$1 ~ /^[0-9]+$/ && $3+0 > m {m = $3} END {print int(m / 2048)}' > /tmp/max-mib.txt\n"
     "cat /tmp/max-mib.txt\n\n"
     "# 맨 뒤의 짧은 빈 구간(GPT 면 백업 표 자리를 뺀 나머지)도 나오지만 작다. 요약 줄의 합을 그대로 쓰면 만들 수 없는 크기가 된다\n"
     "# 실제 서버: virsh pool-info 이름 의 Available 도 합계라 같은 함정이 있다. virsh vol-create-as 이름 sdb4 40G 처럼 만들고, 너무 크면 거절된다\n"
     "# 흩어진 빈 공간은 파티션을 옮기지 않는 한 합칠 수 없다. 처음부터 크게 남겨 두거나 LVM(logical 풀)을 쓴다",
     pl(G5),
     [chk('저장한 크기가 맞다', "[ -s /var/tmp/.lab_max ] && [ \"$(tr -d ' \\n' < /tmp/max-mib.txt)\" = \"$(tr -d ' \\n' < /var/tmp/.lab_max)\" ]")])

b.choice('iSCSI 볼륨을 by-path 로 쓰는 이유',
         'iscsi 풀의 `<target><path>` 에 `/dev` 대신 `/dev/disk/by-path` 를 적는 이유로 가장 알맞은 것은 무엇일까요?',
         '`/dev/sdX` 이름이 언제 정해지는지 떠올려 보세요.',
         ['sdX 이름은 인식 순서로 바뀔 수 있어, 서버·타깃·LUN 이 담긴 고정된 이름을 쓰려고',
          'by-path 아래에 있어야만 libvirt 가 iSCSI 타깃에 로그인할 권한을 얻을 수 있어서',
          '/dev 아래에는 iSCSI 장치 파일이 만들어지지 않고 by-path 아래에만 장치가 생겨서',
          'by-path 경로를 쓰면 여러 호스트가 같은 LUN 을 써도 쓰기가 서로 겹치지 않게 잠가 줘서'], 0,
         '`/dev/sdb` 같은 이름은 장치가 인식된 순서로 붙어서 재부팅이나 다시 로그인할 때 바뀔 수 있습니다. `/dev/disk/by-path` 의 이름에는 서버 주소·IQN·LUN 번호가 들어 있어 '
         '같은 LUN 이면 늘 같은 이름입니다. 로그인 권한이나 여러 호스트의 쓰기 잠금과는 상관없고, iSCSI 장치도 `/dev/sdX` 로 만들어집니다.')

b.fill('볼륨 경로를 바꾸지 않게',
       'iscsi 풀 XML 의 target 부분입니다. 서버·타깃·LUN 이 이름에 들어가는 디렉터리를 고르세요.',
       '앞 문제들에서 쓴 디렉터리입니다.',
       '<target><path>/dev/disk/{0}</path></target>',
       ['by-path', 'by-uuid', 'by-label', 'by-partuuid'], [0],
       '`/dev/disk/by-path` 의 이름은 `ip-주소:3260-iscsi-IQN-lun-N` 꼴이라 서버·타깃·LUN 으로 정해집니다. `by-uuid`·`by-label`·`by-partuuid` 는 파일시스템이나 파티션 안의 값으로 '
       '정해져서, 아직 아무것도 없는 새 LUN 은 그 아래에 나타나지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/vm/ticket.txt /srv/vm/discovery.txt

# 티켓의 이름으로 끝나는 IQN 을 그대로 옮긴다
cat > /tmp/iscsi-pool.xml <<'EOF'
<pool type='iscsi'>
  <name>lun-pool</name>
  <source>
    <host name='192.0.2.85' port='3260'/>
    <device path='iqn.2023-11.com.example:storage.dbstore'/>
  </source>
  <target>
    <path>/dev/disk/by-path</path>
  </target>
</pool>
EOF

# 실제 서버: virsh pool-define /tmp/iscsi-pool.xml; virsh pool-start 풀; virsh pool-autostart 풀. pool-start 때 libvirt 가 타깃에 로그인한다
# /dev/sdX 이름은 로그인 순서·재부팅에 따라 바뀔 수 있어서, 주소·IQN·LUN 번호가 들어간 /dev/disk/by-path 를 쓴다
# CHAP 인증이 필요하면 <source> 안에 <auth type='chap' username='...'><secret usage='...'/></auth> 를 더한다''',
    2: EX + '''cat /srv/vm/ticket.txt /srv/vm/vol-list.txt

# 티켓의 용량과 같은 줄의 Name 을 volume 에 쓴다
cat > /tmp/disk.xml <<'EOF'
<disk type='volume' device='disk'>
  <driver name='qemu' type='raw'/>
  <source pool='san-vm' volume='unit:0:0:4'/>
  <target dev='vdb' bus='virtio'/>
</disk>
EOF

# iscsi 풀의 볼륨은 스토리지 서버에서 미리 만든 LUN 이라 virsh vol-create 로 새로 만들 수 없다(앞 퀴즈). 새 LUN 은 스토리지 쪽에서 만든 뒤 virsh pool-refresh 로 보인다
# 여러 호스트가 같은 LUN 을 보는 공유 스토리지면 마이그레이션 때 디스크를 복사할 필요가 없다
# 실제 서버: virsh attach-device VM /tmp/disk.xml --live --config''',
    3: EX + '''cat /srv/vm/ticket.txt

# 다른 풀이 쓰는 장치를 보고, 파일시스템이 든 장치를 찾는다
grep 'device path' /srv/vm/pools/*.xml
blkid /srv/vm/dev/*

# 파일시스템이 있는데 풀이 쓰지 않는 장치로 쓴다
cat > /tmp/fs-pool.xml <<'EOF'
<pool type='fs'>
  <name>ssd-pool</name>
  <source>
    <device path='/dev/sdc'/>
    <format type='ext4'/>
  </source>
  <target>
    <path>/var/lib/libvirt/images/ssd-pool</path>
  </target>
</pool>
EOF

# 실제 서버: virsh pool-define /tmp/fs-pool.xml; virsh pool-start 이름 (이때 마운트된다). 대상 디렉터리가 없으면 pool-build 로 만든다
# format 을 틀리게 적으면 pool-start 의 마운트가 실패한다. 빈 장치를 fs 풀로 쓰려면 먼저 파일시스템을 만들어야 한다
# 같은 장치를 두 풀이 마운트하면 파일시스템이 망가질 수 있다. 장치를 고르기 전에 기존 풀 정의와 findmnt 를 확인한다''',
    4: EX + '''cat /srv/vm/ticket.txt

# Disklabel type 과 아래 파티션 줄들을 본다. format 에는 Disklabel type 값(gpt 나 dos)을 그대로 적는다
fdisk -l /srv/vm/dev/*

cat > /tmp/disk-pool.xml <<'EOF'
<pool type='disk'>
  <name>rawdisk</name>
  <source>
    <device path='/dev/sdc'/>
    <format type='gpt'/>
  </source>
  <target>
    <path>/dev</path>
  </target>
</pool>
EOF

cat > /tmp/disk-vols.txt <<'EOF'
sdc1
sdc2
sdc3
EOF

# 실제 서버: virsh pool-define /tmp/disk-pool.xml; virsh pool-start 이름; virsh vol-list 이름 --details 로 sdb1 같은 볼륨이 보인다
# 새 볼륨(virsh vol-create-as)은 새 파티션을 만들고, vol-delete 는 파티션을 지운다. 지운 파티션의 데이터는 되돌리기 어렵다
# 빈 디스크에 새 파티션 표를 쓰는 virsh pool-build 는 기존 파티션을 모두 잃게 할 수 있으니, 표가 이미 있는 디스크에는 쓰지 않는다''',
    5: EX + '''cat /srv/vm/ticket.txt
sfdisk -F /srv/vm/dev/*

# Sectors 가 가장 큰 줄의 값을 MiB 로 바꾼다
echo $((147456 / 2048)) > /tmp/max-mib.txt

# 맨 뒤의 짧은 빈 구간(GPT 면 백업 표 자리를 뺀 나머지)도 나오지만 작다. 요약 줄의 합을 그대로 쓰면 만들 수 없는 크기가 된다
# 실제 서버: virsh pool-info 이름 의 Available 도 합계라 같은 함정이 있다. virsh vol-create-as 이름 sdb4 40G 처럼 만들고, 너무 크면 거절된다
# 흩어진 빈 공간은 파티션을 옮기지 않는 한 합칠 수 없다. 처음부터 크게 남겨 두거나 LVM(logical 풀)을 쓴다''',
})

if __name__ == '__main__':
    preview(b)
