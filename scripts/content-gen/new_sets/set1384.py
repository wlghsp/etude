import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1384: 가상화 단원 48(가상화 기초) 쉬운 실습 — 퀴즈 395(libvirt 마이그레이션: 제어 방식, 터널링, 오프라인, 설정 옵션, 스토리지 복사) 바로 뒤에 둔다.
#   실습 5개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 가상화는 실습 비율(문제 기준) 37.1% 로 다른 비공개 분야보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 395 는 --undefinesource·--persistent·p2p·터널링·오프라인·--copy-storage-inc 를 퀴즈로만 다루고,
#   606 은 "CPU 모델이 다른 호스트로" 를 퀴즈로만 다룬다.
# 주제: 1) --undefinesource 없이 옮겨 두 호스트에 남은 정의 가리기, 2) 목적지의 바탕 이미지가 같은지 qemu-img compare 로 보고 --copy-storage-inc 와
#   --copy-storage-all 가르기, 3) 두 호스트의 CPU 플래그를 comm 으로 비교하고 목적지에서 못 뜰 VM(<feature policy='require'>) 찾기,
#   4) 22번만 열린 망에서 p2p·터널링 마이그레이션 명령 쓰기, 5) --offline 으로 정의만 옮긴 VM 의 디스크를 목적지에 옮기기(진짜 qemu-img).
# 겹침 점검: 가상화 분야 전체 실습 제목 + new_sets·migrations 를 migrate·undefinesource·copy-storage·tunnelled·"--p2p"·"--offline"·cpu-compare·
#   cpu-baseline·"policy='require'"·"comm -"·"qemu-img compare"·마이그레이션·"옮기" 로 grep 했다.
#   584:2 는 --copy-storage-all 명령 적기, 1018 은 domjobinfo 로 끝날지 판단·Unsafe migration(cache)·공유 스토리지 밖 디스크 VM 찾기,
#   1014:5 는 host-passthrough VM 찾기, 1108:1 은 형식이 다른 복사본 중 다른 것 찾기(compare). 여기서는 바탕 이미지가 목적지에 같은 내용으로 있는지로
#   inc/all 을 가르고(compare 는 도구로만), CPU 는 플래그 차이와 require 기능으로, 명령은 p2p·터널링, 디스크는 오프라인 뒤 손으로 옮기기만 다룬다.
# 샌드박스 linux(etude-linux): libvirt 가 없다. 두 호스트는 /srv/hostA·/srv/hostB 디렉터리로 흉내 낸다. qemu-img·qemu-io 6.2 는 진짜다.
#   풀이·채점은 sh(dash)·awk·sed·perl·coreutils 만 쓴다. 생성 스크립트는 base64 로 감싼 perl.
# 기대값은 /var/tmp/.lab_* 에 남긴다(위협 모델 안). 이름·무늬·플래그는 매번 바꾼다.

V = '/srv/vm'


def pl(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | perl -"


def same(f, e):
    # 빈 줄·줄 끝 공백을 무시하고, 칸 사이 공백을 하나로 맞춘 뒤 정렬해서 비교한다
    return (f'[ -s {e} ] && [ "$(grep -v "^[[:space:]]*$" {f} | sed "s/[[:space:]][[:space:]]*/ /g; s/^ //; s/ $//" | sort)" = "$(sort {e})" ]')


HEAD = r'''use strict; use warnings; use List::Util qw(shuffle); umask 022;
system('rm -rf /srv/vm /srv/hostA /srv/hostB /var/tmp/.lab_* /tmp/*.txt /tmp/*.j; mkdir -p /srv/vm');
sub wf { my ($p, $t) = @_; open my $f, '>', $p or die "$p: $!"; print $f $t; close $f }
sub run { system(@_) == 0 or die "@_" }
sub hx { my $n = shift; join '', map { sprintf '%x', int rand 16 } 1 .. $n }
sub uuid { join '-', hx(8), hx(4), '4' . hx(3), (qw(8 9 a b))[int rand 4] . hx(3), hx(12) }
sub mac { sprintf '52:54:00:%02x:%02x:%02x', map { int rand 256 } 1 .. 3 }
my @POOL = qw(web01 web02 api01 api02 db01 db02 mon01 ci01 log01 cache01 mail01 git01 wiki01 build01 vpn01 dns01 mq01 auth01);
sub dom {
    my ($n, $disk, $cpu) = @_;
    "<domain type='kvm'>\n  <name>$n</name>\n  <uuid>" . uuid() . "</uuid>\n  <memory unit='KiB'>4194304</memory>\n  <vcpu placement='static'>2</vcpu>\n"
  . "  <os>\n    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>\n  </os>\n" . ($cpu // "  <cpu mode='host-model' check='partial'/>\n")
  . "  <devices>\n    <emulator>/usr/bin/qemu-system-x86_64</emulator>\n    <disk type='file' device='disk'>\n      <driver name='qemu' type='qcow2'/>\n"
  . "      <source file='$disk'/>\n      <target dev='vda' bus='virtio'/>\n    </disk>\n    <interface type='network'>\n      <mac address='" . mac() . "'/>\n"
  . "      <source network='default'/>\n      <model type='virtio'/>\n    </interface>\n  </devices>\n</domain>\n";
}
sub vlist {
    my %st = @_; my @n = keys %st; my $w = 4; for (@n) { $w = length if length > $w }
    my @act = shuffle grep { $st{$_} ne 'shut off' } @n; my @off = sort grep { $st{$_} eq 'shut off' } @n;
    my $id = 1 + int rand 5; my $o = sprintf(" %-4s %-${w}s   %s\n", 'Id', 'Name', 'State') . ('-' x ($w + 18)) . "\n";
    for (@act) { $o .= sprintf(" %-4s %-${w}s   %s\n", $id, $_, $st{$_}); $id += 1 + int rand 3 }
    $o .= sprintf(" %-4s %-${w}s   %s\n", '-', $_, 'shut off') for @off;
    $o;
}
'''

b = SetBuilder(1384, 'VM 마이그레이션 손연습: 두 호스트에 남은 정의, 증분 스토리지 복사가 되는 VM, 목적지 CPU 에 없는 기능, 22번만 열린 망, 오프라인 뒤 디스크 옮기기',
               '앞 퀴즈에서 본 libvirt 마이그레이션 옵션을 손으로 다룹니다. `--undefinesource` 없이 옮겨 두 호스트에 남은 정의를 가리고, 목적지의 바탕 이미지가 같은지 '
               '진짜 qemu-img 로 보고 증분 스토리지 복사를 쓸 수 있는 VM 을 고르고, 두 호스트의 CPU 플래그를 비교하고, 방화벽이 막힌 망에서 터널링 명령을 쓰고, '
               '정의만 옮긴 VM 의 디스크를 목적지로 옮깁니다. 두 호스트는 디렉터리로 흉내 냅니다(libvirt 없음).',
               'linux', '가상화', 48, 0, '🚚',
               [{"title": "virsh 매뉴얼 (migrate)", "url": "https://www.libvirt.org/manpages/virsh.html#migrate"},
                {"title": "libvirt: Guest migration", "url": "https://libvirt.org/migration.html"},
                {"title": "QEMU: qemu-img compare", "url": "https://www.qemu.org/docs/master/tools/qemu-img.html"}], 1384)
b.use_case = '호스트 점검·교체로 VM 을 옮길 때 옵션을 잘못 골라 정의가 두 곳에 남거나, 목적지에서 못 뜨거나, 디스크가 어긋나는 일을 미리 막을 수 있어요.'

# ---------------------------------------------------------------- 1 두 호스트에 남은 정의
G1 = HEAD + r'''
my @n = (shuffle @POOL)[0 .. 8];
my (%a, %b, @src, @dst);
my @k = shuffle(qw(moved moved back aonly aonly bonly bonly), (qw(moved back))[int rand 2], (qw(aonly bonly moved))[int rand 3]);
for my $i (0 .. 8) {
    my ($v, $k) = ($n[$i], $k[$i]);
    if ($k eq 'moved') { $a{$v} = 'shut off'; $b{$v} = 'running'; push @src, $v }
    elsif ($k eq 'back') { $a{$v} = 'running'; $b{$v} = 'shut off'; push @dst, $v }
    elsif ($k eq 'aonly') { $a{$v} = (int rand 4) ? 'running' : 'shut off' }
    else { $b{$v} = (int rand 4) ? 'running' : 'shut off' }
}
wf('/srv/vm/hostA-list.txt', vlist(%a));
wf('/srv/vm/hostB-list.txt', vlist(%b));
wf('/var/tmp/.lab_src', join('', map { "$_\n" } @src));
wf('/var/tmp/.lab_dst', join('', map { "$_\n" } @dst));
'''

b.nt('--undefinesource 없이 옮겨 두 호스트에 남은 정의 가리기',
     '`virsh migrate --live --persistent` 만으로 옮기면 VM 은 목적지에서 돌고 목적지에 정의도 생기지만, **원래 호스트의 정의는 꺼진 채로 남습니다**(`--undefinesource` 를 빠뜨림). '
     '이 남은 정의로 누가 VM 을 켜면 같은 디스크를 두 호스트가 동시에 써서 디스크가 망가질 수 있습니다.\n\n'
     f'두 호스트 hostA·hostB 는 VM 디스크를 **공유 스토리지**에 두고 함께 씁니다. 둘 사이에서 여러 번 옮겼습니다. 각 호스트의 `virsh list --all` 결과가 `{V}/hostA-list.txt`, `{V}/hostB-list.txt` 에 있습니다.\n\n'
     '1. hostB 에서 돌고 있는데 hostA 에 꺼진 정의가 남은 VM 이름을 `/tmp/undefine-on-A.txt` 에\n'
     '2. hostA 에서 돌고 있는데 hostB 에 꺼진 정의가 남은 VM 이름을 `/tmp/undefine-on-B.txt` 에\n\n'
     '한 줄에 하나씩 쓰세요. 한 호스트에만 정의된 VM 은 그대로 둡니다.',
     '두 목록을 VM 이름으로 맞춰 봐야 합니다. awk 로 파일 두 개를 차례로 읽을 때 `NR==FNR` 이면 첫 파일을 읽는 중입니다. State 의 `shut off` 는 두 칸으로 나뉩니다.',
     f"cd {V}; cat hostA-list.txt hostB-list.txt\n"
     "awk 'NR==FNR {if ($3==\"shut\") offA[$2]=1; else if ($1 ~ /^[0-9]+$/) runA[$2]=1; next}\n"
     "     $3==\"running\" && offA[$2] {print $2 > \"/tmp/undefine-on-A.txt\"}\n"
     "     $3==\"shut\" && runA[$2] {print $2 > \"/tmp/undefine-on-B.txt\"}' hostA-list.txt hostB-list.txt\n"
     "cat /tmp/undefine-on-A.txt; echo; cat /tmp/undefine-on-B.txt\n\n"
     "# 정리는 꺼진 쪽 호스트에서 virsh undefine VM (디스크는 지우지 않는다. 공유 스토리지의 같은 디스크다)\n"
     "# 다음부터는 virsh migrate --live --persistent --undefinesource VM qemu+ssh://목적지/system 으로 옮기면 원래 호스트의 정의가 함께 지워진다\n"
     "# 두 호스트에서 같은 VM 이 동시에 켜지는 것을 막으려면 sanlock·virtlockd 같은 디스크 잠금도 함께 쓴다",
     pl(G1),
     [chk('/tmp/undefine-on-A.txt 의 목록이 맞다', same('/tmp/undefine-on-A.txt', '/var/tmp/.lab_src')),
      chk('/tmp/undefine-on-B.txt 의 목록이 맞다', same('/tmp/undefine-on-B.txt', '/var/tmp/.lab_dst'))])

# ---------------------------------------------------------------- 2 copy-storage-inc 가능 여부
G2 = HEAD + r'''
my ($A, $B) = ('/srv/hostA/images', '/srv/hostB/images');
run("mkdir -p $A $B");
my @g = (shuffle qw(golden-u22 golden-u24 golden-rocky9 golden-deb12 golden-win22))[0 .. 2];
my @kind = shuffle qw(same diff missing);
for my $i (0 .. 2) {
    my $f = "$g[$i].qcow2";
    run('qemu-img', 'create', '-q', '-f', 'qcow2', "$A/$f", '16M');
    run('sh', '-c', "qemu-io -f qcow2 -c 'write -P 0x" . sprintf('%02x', 16 + int rand 200) . " 0 1M' $A/$f >/dev/null");
    if ($kind[$i] eq 'same') { run('cp', "$A/$f", "$B/$f") }
    elsif ($kind[$i] eq 'diff') { run('cp', "$A/$f", "$B/$f"); run('sh', '-c', "qemu-io -f qcow2 -c 'write -P 0xee 2M 64k' $B/$f >/dev/null") }
}
my %ok = map { ("$g[$_].qcow2" => ($kind[$_] eq 'same')) } 0 .. 2;
my @vms = (shuffle @POOL)[0 .. 4];
my (@inc, @all);
my @bases = shuffle(map { "$_.qcow2" } @g, $g[int rand 3], $g[int rand 3]);
for my $i (0 .. 4) {
    my ($v, $base) = ($vms[$i], $bases[$i]);
    run('sh', '-c', "cd $A && qemu-img create -q -f qcow2 -b $base -F qcow2 $v.qcow2 && qemu-io -f qcow2 -c 'write -P 0x77 4M 64k' $v.qcow2 >/dev/null");
    push @{ $ok{$base} ? \@inc : \@all }, $v;
}
wf('/srv/vm/ticket.txt', "hostA 의 VM 을 hostB 로 옮긴다. 두 호스트는 스토리지를 공유하지 않는다.\n"
    . "- VM 디스크: hostA 의 /srv/hostA/images/<VM>.qcow2 (모두 골든 이미지 위의 오버레이, 백킹 이름은 같은 디렉터리 기준)\n"
    . "- hostB 의 이미지 디렉터리: /srv/hostB/images/ (골든 이미지 일부를 예전에 복사해 둠)\n"
    . "- 옮길 VM: " . join(' ', sort @vms) . "\n");
wf('/var/tmp/.lab_inc', join('', map { "$_\n" } @inc));
wf('/var/tmp/.lab_all', join('', map { "$_\n" } @all));
'''

b.nt('목적지의 바탕 이미지를 확인해 증분 스토리지 복사가 되는 VM 고르기',
     '공유 스토리지가 없을 때 `--copy-storage-all` 은 백킹 체인을 펴서 디스크 전체를 보내고, `--copy-storage-inc` 는 **맨 위 오버레이만** 보냅니다. '
     '그래서 `--copy-storage-inc` 는 목적지에 **내용이 똑같은 바탕 이미지가 같은 이름으로 이미 있을 때만** 쓸 수 있습니다. 이름만 같고 내용이 다르면 VM 이 엉뚱한 디스크를 보게 됩니다.\n\n'
     f'`{V}/ticket.txt` 를 보고 옮길 VM 을 둘로 나누세요.\n\n'
     '- `--copy-storage-inc` 로 옮겨도 되는 VM 이름을 `/tmp/inc.txt` 에\n- `--copy-storage-all` 로 옮겨야 하는 VM 이름을 `/tmp/all.txt` 에\n\n한 줄에 하나씩 씁니다.',
     '`qemu-img info 오버레이` 의 `backing file` 줄에 바탕 이미지 이름이 있습니다. 두 이미지의 내용(게스트가 보는 디스크)이 같은지는 '
     '`qemu-img compare 파일1 파일2` 로 봅니다. 같으면 종료 코드 0 과 `Images are identical.`, 다르면 1, 열 수 없으면 2 이상입니다.',
     "cd /srv/hostA/images; cat /srv/vm/ticket.txt\n"
     "for v in $(sed -n 's/^- 옮길 VM: //p' /srv/vm/ticket.txt); do\n"
     "  base=$(qemu-img info $v.qcow2 | awk -F': ' '/^backing file:/ {print $2}')\n"
     "  if [ -e /srv/hostB/images/$base ] && qemu-img compare $base /srv/hostB/images/$base >/dev/null 2>&1; then echo $v >> /tmp/inc.txt; else echo $v >> /tmp/all.txt; fi\n"
     "  echo \"$v <- $base\"; done\n"
     "cat /tmp/inc.txt; echo; cat /tmp/all.txt\n\n"
     "# 실제 명령: virsh migrate --live --persistent --undefinesource --copy-storage-inc VM qemu+ssh://hostB/system\n"
     "# inc 를 쓰기 전에 목적지에 같은 경로로 빈 오버레이를 미리 만들어 둔다: (hostB 에서) qemu-img create -f qcow2 -b 바탕.qcow2 -F qcow2 VM.qcow2 (크기는 원본과 같게)\n"
     "# 목적지에 바탕 이미지가 없거나 내용이 다르면 --copy-storage-all 을 쓴다. 바탕 이미지를 먼저 복사해 두고 inc 를 쓰는 방법도 있다\n"
     "# 이름만 보고 판단하지 않는다. 골든 이미지를 같은 이름으로 다시 만드는 일이 흔하다. compare 는 형식이 달라도 게스트가 보는 내용을 비교한다",
     pl(G2),
     [chk('/tmp/inc.txt 의 목록이 맞다', same('/tmp/inc.txt', '/var/tmp/.lab_inc')),
      chk('/tmp/all.txt 의 목록이 맞다', same('/tmp/all.txt', '/var/tmp/.lab_all'))])

# ---------------------------------------------------------------- 3 CPU 플래그 비교
G3 = HEAD + r'''
# hostB 는 Broadwell(E5 v4), hostA 는 Ice Lake. 정의의 CPU 모델 Haswell-noTSX 가 담은 기능은 두 호스트 모두에 있다.
# @both 는 모델 밖이지만 두 호스트에 다 있는 것(Broadwell 이 Haswell 에 더한 것), @iclx 는 Ice Lake 에만 있는 것(모델 밖, libvirt 이름과 cpuinfo 이름이 같은 것만)
my @common = qw(fpu vme de pse tsc msr pae mce cx8 apic sep mtrr pge mca cmov pat pse36 clflush mmx fxsr sse sse2 ss ht syscall nx pdpe1gb rdtscp lm
    constant_tsc rep_good nopl xtopology cpuid pni pclmulqdq vmx ssse3 fma cx16 pcid sse4_1 sse4_2 x2apic movbe popcnt aes xsave avx f16c rdrand
    lahf_lm abm fsgsbase bmi1 avx2 smep bmi2 erms invpcid xsaveopt arat);
my @both = qw(rdseed adx smap 3dnowprefetch);
my @iclx = shuffle qw(avx512f avx512dq avx512cd avx512bw avx512vl avx512vbmi pku ospke vaes vpclmulqdq gfni clwb clflushopt umip xsavec xgetbv1 xsaves rdpid);
my $k = 6 + int rand 6;
my @miss = @iclx[0 .. $k - 1];
my %miss = map { $_ => 1 } @miss;
my @fa = shuffle(@common, @miss, @both); my @fb = shuffle(@common, @both);
my $ord = sub { my %pos; @pos{@common, @both, @iclx} = 0 .. 999; sort { $pos{$a} <=> $pos{$b} } @_ };
system('mkdir -p /srv/vm/xml');
wf('/srv/vm/hostA-cpuinfo.txt', "processor\t: 0\nvendor_id\t: GenuineIntel\nmodel name\t: Intel(R) Xeon(R) Gold 6338 CPU @ 2.00GHz\nflags\t\t: " . join(' ', $ord->(@fa)) . "\n");
wf('/srv/vm/hostB-cpuinfo.txt', "processor\t: 0\nvendor_id\t: GenuineIntel\nmodel name\t: Intel(R) Xeon(R) CPU E5-2690 v4 @ 2.60GHz\nflags\t\t: " . join(' ', $ord->(@fb)) . "\n");
my @vms = (shuffle @POOL)[0 .. 4];
my @blk;
for my $i (0 .. 4) {
    my $v = $vms[$i];
    my @req = $i < 2 ? ((shuffle @miss)[0], (shuffle @both, @common[-5 .. -1])[0]) : $i < 4 ? (shuffle @both)[0 .. 1] : ();
    @req = grep { defined } @req;
    my $cpu = "  <cpu mode='custom' match='exact' check='partial'>\n    <model fallback='forbid'>Haswell-noTSX</model>\n"
            . join('', map { "    <feature policy='require' name='$_'/>\n" } @req)
            . "    <feature policy='disable' name='" . (shuffle grep { my $f = $_; !grep { $_ eq $f } @req } @both)[0] . "'/>\n  </cpu>\n";
    wf("/srv/vm/xml/$v.xml", dom($v, "/var/lib/libvirt/images/$v.qcow2", $cpu));
    push @blk, $v if grep { $miss{$_} } @req;
}
wf('/var/tmp/.lab_miss', join('', map { "$_\n" } sort @miss));
wf('/var/tmp/.lab_blk', join('', map { "$_\n" } @blk));
'''

b.nt('목적지 CPU 에 없는 기능과 그 때문에 못 뜰 VM 찾기',
     '앞 퀴즈에서 본 것처럼 CPU 가 다른 호스트로 옮기면 게스트가 쓰던 CPU 기능이 목적지에 없을 수 있습니다. '
     f'hostA(지금 VM 이 도는 곳)와 hostB(목적지)의 `/proc/cpuinfo` 첫 CPU 부분이 `{V}/hostA-cpuinfo.txt`, `{V}/hostB-cpuinfo.txt` 에 있고, '
     f'옮길 VM 의 정의가 `{V}/xml/` 에 있습니다. 정의의 CPU 모델(`Haswell-noTSX`)이 담은 기능은 두 호스트 모두에 있습니다.\n\n'
     '1. hostA 에는 있고 hostB 에는 **없는 CPU 플래그**를 한 줄에 하나씩 `/tmp/missing.txt` 에 쓰세요.\n'
     '2. 정의의 `<feature policy=\'require\' name=\'...\'/>` 로 그런 기능을 반드시 요구해서 **hostB 에서는 시작조차 못 할 VM** 이름을 `/tmp/blocked.txt` 에 쓰세요. '
     '(`disable` 은 그 기능을 끄라는 뜻이라 상관없습니다.)',
     '`flags` 줄의 낱말을 `tr \' \' \'\\n\'` 로 한 줄에 하나씩 나누고 `sort` 한 뒤, 정렬된 두 목록을 `comm` 으로 비교합니다. '
     '`comm -23 A B` 는 A 에만 있는 줄입니다(예: `comm -23 a.txt b.txt`).',
     f"cd {V}\n"
     "for h in hostA hostB; do sed -n 's/^flags[[:space:]]*: //p' $h-cpuinfo.txt | tr ' ' '\\n' | sort > /tmp/$h.flags; done\n"
     "comm -23 /tmp/hostA.flags /tmp/hostB.flags > /tmp/missing.txt; cat /tmp/missing.txt\n"
     "for f in xml/*.xml; do sed -n \"s/.*policy='require' name='\\([^']*\\)'.*/\\1/p\" $f | grep -qxFf /tmp/missing.txt && basename $f .xml; done > /tmp/blocked.txt\n"
     "cat /tmp/blocked.txt\n\n"
     "# require 로 적은 기능이 목적지 CPU 에 없으면 그 VM 은 hostB 에서 시작도, 그쪽으로 마이그레이션도 안 된다\n"
     "# CPU 모델(<model>)이 담은 기능은 require 를 적지 않아도 필요하다. 빠진 플래그가 모델 안의 것이라면 그 모델을 쓰는 VM 이 모두 못 뜬다. 여기서는 모델 밖 기능만 빠졌다\n"
     "# 실제 서버에서는 virsh hypervisor-cpu-compare 로 정의의 CPU 를 목적지에서 확인하고, 여러 호스트에서 다 되는 모델은 virsh hypervisor-cpu-baseline 으로 구한다\n"
     "# cpuinfo 의 플래그 이름과 libvirt 기능 이름은 대부분 같지만 다른 것도 있다(sse4_1 ↔ sse4.1). 여기서 쓴 이름은 같은 것들이다",
     pl(G3),
     [chk('/tmp/missing.txt 의 목록이 맞다', same('/tmp/missing.txt', '/var/tmp/.lab_miss')),
      chk('/tmp/blocked.txt 의 목록이 맞다', same('/tmp/blocked.txt', '/var/tmp/.lab_blk'))])

# ---------------------------------------------------------------- 4 터널링 명령
G4 = HEAD + r'''
my $v = (shuffle @POOL)[0];
my $d = (shuffle qw(kvm-b01 kvm-b02 kvm-b07 kvm-c03 kvm-c11))[0] . '.example.com';
wf('/srv/vm/ticket.txt', "옮길 VM: $v (실행 중, 멈추지 않고 옮긴다)\n목적지: $d\n"
    . "- 디스크는 두 호스트가 함께 마운트한 NFS 에 있다 (스토리지 복사 없음)\n"
    . "- 두 호스트 사이 방화벽은 SSH(22/tcp) 만 연다. libvirtd 포트(16509·16514)와 QEMU 마이그레이션 포트(49152~)는 막혀 있다\n"
    . "- 옮긴 뒤 목적지에 정의가 남고, 원래 호스트에는 정의가 남지 않아야 한다\n");
wf('/var/tmp/.lab_t', "$v\n$d\n");
'''

C4 = r'''use strict;
sub slurp { open my $f, '<', $_[0] or exit 1; local $/; <$f> }
my ($v, $d) = split /\n/, slurp('/var/tmp/.lab_t');
my $t = slurp('/tmp/migrate.txt'); $t =~ s/\\\n[ \t]*//g;
my @l = grep { !/^\s*(#|$)/ } split /\n/, $t;
exit 1 unless @l == 1;
my @w = split ' ', $l[0]; s/^['"]|['"]$//g for @w;
shift @w if @w && $w[0] eq 'sudo';
exit 1 unless @w && shift(@w) eq 'virsh';
if (@w && $w[0] =~ /^(-c|--connect)$/) { splice @w, 0, 2 } elsif (@w && $w[0] =~ /^--connect=/) { shift @w }
exit 1 unless @w && shift(@w) eq 'migrate';
my (%o, @pos, $dom, $uri);
while (@w) {
    my $a = shift @w;
    if ($a eq '--domain') { $dom = shift @w } elsif ($a eq '--desturi') { $uri = shift @w }
    elsif ($a =~ /^--(domain|desturi)=(.*)$/) { $1 eq 'domain' ? ($dom = $2) : ($uri = $2) }
    elsif ($a =~ /^--?[\w-]+$/) { $o{$a} = 1 }
    else { push @pos, $a }
}
$dom //= shift @pos; $uri //= shift @pos;
exit 1 if @pos || !defined $dom || !defined $uri;
exit 1 unless $dom eq $v && $uri =~ m{^qemu\+ssh://(root\@)?\Q$d\E(:22)?/system$};
exit 1 unless $o{'--live'} && $o{'--p2p'} && $o{'--tunnelled'} && $o{'--persistent'} && $o{'--undefinesource'};
exit 1 if grep { /copy-storage|--offline|--direct/ } keys %o;
exit 0;
'''

b.nt('SSH 만 열린 망에서 VM 을 옮기는 명령 쓰기',
     '기본 마이그레이션은 virsh 가 두 libvirtd 에 따로 붙고, 메모리 데이터는 QEMU 끼리 따로 연 포트로 보냅니다. 방화벽이 그 포트를 막으면 '
     '**p2p**(원래 호스트의 libvirtd 가 목적지 libvirtd 에 직접 붙음)와 **터널링**(메모리 데이터를 그 libvirt 연결 안으로 보냄)을 함께 써서 하나의 연결로만 옮길 수 있습니다. '
     '연결 주소를 `qemu+ssh://` 로 주면 그 연결이 SSH 를 탑니다.\n\n'
     f'`{V}/ticket.txt` 의 조건에 맞는 `virsh migrate` 명령 한 줄을 `/tmp/migrate.txt` 에 적으세요. 목적지 주소는 `qemu+ssh://호스트/system` 꼴로 씁니다. '
     '(이 장비에는 libvirt 가 없어 실행하지 않습니다.)',
     '실행 중 이동, 연결 방식 둘, 목적지에 정의 남기기, 원래 호스트의 정의 지우기 — 앞 퀴즈에서 본 옵션 다섯 개가 필요합니다. 공유 스토리지라 스토리지 복사 옵션은 쓰지 않습니다.',
     "cat /srv/vm/ticket.txt\n"
     "v=$(sed -n 's/^옮길 VM: \\([^ ]*\\).*/\\1/p' /srv/vm/ticket.txt); d=$(sed -n 's/^목적지: //p' /srv/vm/ticket.txt)\n"
     "echo \"virsh migrate --live --p2p --tunnelled --persistent --undefinesource $v qemu+ssh://$d/system\" > /tmp/migrate.txt\n"
     "cat /tmp/migrate.txt\n\n"
     "# --tunnelled 는 --p2p 와 함께여야 한다. p2p 에서는 원래 호스트의 libvirtd(root) 가 목적지에 SSH 로 붙으므로 그 계정의 SSH 키가 목적지에 등록돼 있어야 한다\n"
     "# 터널링은 데이터가 libvirtd 를 한 번 더 거쳐 느릴 수 있다. 포트를 열 수 있으면 --migrateuri 나 TLS(--tls) 쪽이 빠르다\n"
     "# --persistent 가 없으면 목적지에서는 일시(transient) VM 이 되고, --undefinesource 가 없으면 원래 호스트에 정의가 남는다(1번 문제)",
     pl(G4),
     joined('/tmp/migrate.txt', [chk('/tmp/migrate.txt 가 조건에 맞는 명령 한 줄이다', pl(C4))]))

# ---------------------------------------------------------------- 5 오프라인 뒤 디스크 옮기기
G5 = HEAD + r'''
my ($A, $B) = ('/srv/hostA/var/lib/libvirt/images', '/srv/hostB/var/lib/libvirt/images');
run("mkdir -p $A $B /srv/hostA/etc/libvirt/qemu /srv/hostB/etc/libvirt/qemu");
my $v = (shuffle @POOL)[0]; my $g = (shuffle qw(golden-u22 golden-rocky9 golden-deb12))[0];
my ($p1, $p2) = map { sprintf '0x%02x', 16 + int rand 200 } 1, 2;
run('sh', '-c', "cd $A && qemu-img create -q -f qcow2 $g.qcow2 32M && qemu-io -f qcow2 -c 'write -P $p1 0 1M' $g.qcow2 >/dev/null"
    . " && qemu-img create -q -f qcow2 -b $g.qcow2 -F qcow2 $v.qcow2 && qemu-io -f qcow2 -c 'write -P $p2 8M 2M' $v.qcow2 >/dev/null");
my $o = (grep { $_ ne $v } shuffle @POOL)[0];
run('sh', '-c', "cd $B && qemu-img create -q -f qcow2 $o.qcow2 32M");
my $x = dom($v, "/var/lib/libvirt/images/$v.qcow2");
wf("/srv/hostA/etc/libvirt/qemu/$v.xml", $x); wf("/srv/hostB/etc/libvirt/qemu/$v.xml", $x);
wf('/srv/vm/note.txt', "hostA 에서 꺼 둔 $v 를 virsh migrate --offline --persistent --undefinesource $v qemu+ssh://hostB/system 으로 옮겼음.\n"
    . "hostB 에서 virsh start $v 하니 디스크 파일이 없다는 오류. 두 호스트는 스토리지를 공유하지 않는다.\n"
    . "흉내: hostA 의 / 는 /srv/hostA, hostB 의 / 는 /srv/hostB 다. (hostA 의 정의는 원래 지워졌어야 하지만 참고용으로 남겨 둠)\n");
system("cd $A && md5sum * > /var/tmp/.lab_srcmd5; md5sum /srv/hostB/etc/libvirt/qemu/$v.xml >> /var/tmp/.lab_srcmd5");
wf('/var/tmp/.lab_v', "$v\n");
'''

b.nt('정의만 옮겨 간 VM 의 디스크를 목적지에 옮기기',
     '`--offline` 마이그레이션은 꺼진 VM 의 **정의만** 목적지로 옮깁니다. 공유 스토리지가 아니면 디스크는 직접 옮겨야 합니다.\n\n'
     f'`{V}/note.txt` 의 상황입니다. hostB 에서 VM 이 뜨도록, 정의(`/srv/hostB/etc/libvirt/qemu/<VM>.xml`)가 가리키는 디스크를 hostB 쪽 같은 경로에 만들어 주세요. '
     '정의는 고치지 않습니다. 디스크는 정의에 적힌 형식(`<driver type>`)이어야 하고, hostB 에 있는 파일만으로 열려야 하고, 게스트가 보는 내용은 hostA 의 디스크와 같아야 합니다. hostA 의 파일은 그대로 둡니다.',
     '`qemu-img info --backing-chain` 으로 이 디스크가 무엇에 기대는지 먼저 보세요. 오버레이만 복사하면 hostB 에 바탕 이미지가 없습니다. '
     '바탕까지 함께 복사하거나, `qemu-img convert -O qcow2 원본 사본` 으로 체인을 편 한 파일을 만들 수 있습니다. 결과는 `qemu-img compare` 로 확인합니다.',
     "cat /srv/vm/note.txt; v=$(ls /srv/hostB/etc/libvirt/qemu/ | sed 's/\\.xml$//'); grep 'source file' /srv/hostB/etc/libvirt/qemu/$v.xml\n"
     "cd /srv/hostA/var/lib/libvirt/images; qemu-img info --backing-chain $v.qcow2 | grep -E '^image|^backing file:'\n"
     "qemu-img convert -O qcow2 $v.qcow2 /srv/hostB/var/lib/libvirt/images/$v.qcow2\n"
     "qemu-img info /srv/hostB/var/lib/libvirt/images/$v.qcow2 | grep -c backing\n"
     "qemu-img compare $v.qcow2 /srv/hostB/var/lib/libvirt/images/$v.qcow2\n\n"
     "# 바탕 이미지까지 같은 디렉터리에 cp 해도 된다(백킹 이름이 같은 디렉터리 기준이라). 다른 VM 도 같은 바탕을 쓴다면 이쪽이 공간을 아낀다\n"
     "# 실제로는 scp·rsync 로 옮긴다. 큰 디스크는 qemu-img convert 가 빈 영역을 건너뛰어 빠르고 작다\n"
     "# 처음부터 디스크까지 옮기려면 VM 을 켜 둔 채 --copy-storage-all 로 라이브 마이그레이션한다",
     pl(G5),
     [chk('hostB 의 그 경로에 디스크가 있고 hostB 안의 파일만으로 열린다',
          "v=$(cat /var/tmp/.lab_v); B=/srv/hostB/var/lib/libvirt/images; [ -f $B/$v.qcow2 ] && "
          "qemu-img info -U --backing-chain $B/$v.qcow2 >/tmp/.chain 2>&1 && ! awk '/^image:/ {print $2}' /tmp/.chain | while read p; do case \"$(cd $B && readlink -f \"$p\")\" in /srv/hostB/*) ;; *) echo bad;; esac; done | grep -q bad"),
      chk('hostB 의 디스크가 정의에 적힌 형식이다',
          "v=$(cat /var/tmp/.lab_v); qemu-img info -U /srv/hostB/var/lib/libvirt/images/$v.qcow2 2>/dev/null | grep -qx 'file format: qcow2'"),
      chk('게스트가 보는 내용이 hostA 의 디스크와 같다',
          "v=$(cat /var/tmp/.lab_v); cd /srv/hostA/var/lib/libvirt/images && qemu-img compare -U $v.qcow2 /srv/hostB/var/lib/libvirt/images/$v.qcow2 >/dev/null 2>&1"),
      chk('hostA 의 파일과 hostB 의 정의는 그대로다', "cd /srv/hostA/var/lib/libvirt/images && md5sum -c --quiet /var/tmp/.lab_srcmd5 >/dev/null 2>&1")])

b.choice('이름만 같은 바탕 이미지로 증분 복사하면',
         '목적지에 같은 이름의 골든 이미지가 있어서 `--copy-storage-inc` 로 VM 을 옮겼습니다. 그런데 목적지의 골든 이미지는 이름만 같고 나중에 다시 만든 것이라 내용이 다릅니다. 어떻게 될까요?',
         '증분 복사가 무엇을 보내는지, 목적지가 무엇 위에 그것을 얹는지 생각해 보세요.',
         ['보낸 오버레이가 다른 바탕 위에 얹혀 게스트가 원래와 다른 디스크 내용을 본다',
          '목적지 libvirt 가 바탕 이미지가 다른 것을 알아채고 디스크 전체 복사로 바꿔 준다',
          '바탕 이미지 내용은 디스크 내용과 상관없으므로 게스트에는 아무 일도 생기지 않는다',
          'QEMU 가 두 바탕 이미지를 비교해 다른 블록만 골라 자동으로 다시 보내 맞춰 준다'], 0,
         '`--copy-storage-inc` 는 맨 위 오버레이만 보내고, 목적지는 자기 쪽 같은 이름의 바탕 이미지 위에 그것을 얹어 씁니다. 오버레이에 없는 블록은 바탕에서 읽으므로 '
         '바탕 내용이 다르면 게스트는 원래와 다른 디스크를 보게 됩니다. 그래서 옮기기 전에 `qemu-img compare` 처럼 내용으로 확인하거나 `--copy-storage-all` 을 씁니다.')

b.fill('터널링과 함께 쓰는 옵션',
       '메모리 데이터를 libvirt 연결 안으로 보내는 터널링 마이그레이션입니다. 빈칸을 고르세요.',
       '터널링은 원래 호스트의 libvirtd 가 목적지에 직접 붙는 방식에서만 됩니다.',
       'virsh migrate --live {0} --tunnelled web01 qemu+ssh://dest.example.com/system',
       ['--p2p', '--direct', '--offline', '--persistent'], [0],
       '`--tunnelled` 는 `--p2p` 와 함께 써야 합니다. p2p 에서 원래 호스트의 libvirtd 가 목적지 libvirtd 에 연결하고, 터널링은 그 연결로 메모리 데이터를 보냅니다. '
       '`--direct` 는 libvirtd 를 거치지 않는 다른 방식이고, `--offline` 은 정의만 옮기며, `--persistent` 는 목적지에 정의를 남기는 옵션이라 빈칸의 조건을 채우지 못합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/vm
cat hostA-list.txt hostB-list.txt

# A 에서 shut off 이고 B 에서 running 인 VM
cat > /tmp/undefine-on-A.txt <<'EOF'
build01
db01
EOF

# B 에서 shut off 이고 A 에서 running 인 VM
cat > /tmp/undefine-on-B.txt <<'EOF'
log01
wiki01
EOF

# 정리는 꺼진 쪽 호스트에서 virsh undefine VM (디스크는 지우지 않는다. 공유 스토리지의 같은 디스크다)
# 다음부터는 virsh migrate --live --persistent --undefinesource VM qemu+ssh://목적지/system 으로 옮기면 원래 호스트의 정의가 함께 지워진다
# 두 호스트에서 같은 VM 이 동시에 켜지는 것을 막으려면 sanlock·virtlockd 같은 디스크 잠금도 함께 쓴다''',
    2: EX + '''cat /srv/vm/ticket.txt
cd /srv/hostA/images

# VM 마다 어느 골든 이미지 위에 있는지 본다
for v in db01 db02 mon01 web01 web02; do echo $v; qemu-img info $v.qcow2 | grep '^backing file:'; done

# 골든 이미지마다 hostB 에 있는 같은 이름의 파일과 내용을 견준다
for g in golden-*; do echo $g; qemu-img compare $g /srv/hostB/images/$g; done

# 바탕이 identical 이면 inc, 다르거나 hostB 에 없으면 all 이다
cat > /tmp/inc.txt <<'EOF'
mon01
EOF

cat > /tmp/all.txt <<'EOF'
db01
db02
web01
web02
EOF

# 실제 명령: virsh migrate --live --persistent --undefinesource --copy-storage-inc VM qemu+ssh://hostB/system
# inc 를 쓰기 전에 목적지에 같은 경로로 빈 오버레이를 미리 만들어 둔다: (hostB 에서) qemu-img create -f qcow2 -b 바탕.qcow2 -F qcow2 VM.qcow2 (크기는 원본과 같게)
# 목적지에 바탕 이미지가 없거나 내용이 다르면 --copy-storage-all 을 쓴다. 바탕 이미지를 먼저 복사해 두고 inc 를 쓰는 방법도 있다
# 이름만 보고 판단하지 않는다. 골든 이미지를 같은 이름으로 다시 만드는 일이 흔하다. compare 는 형식이 달라도 게스트가 보는 내용을 비교한다''',
    3: EX + '''cd /srv/vm

# 플래그를 한 줄에 하나씩 펴서 견준다. < 로 시작하는 줄이 hostA 에만 있는 플래그다
grep ^flags hostA-cpuinfo.txt | tr ' ' '\\n' | sort > /tmp/a.txt
grep ^flags hostB-cpuinfo.txt | tr ' ' '\\n' | sort > /tmp/b.txt
diff /tmp/a.txt /tmp/b.txt

cat > /tmp/missing.txt <<'EOF'
avx512bw
avx512vbmi
avx512vl
clwb
gfni
vaes
xsaves
EOF

# 그 이름을 require 로 요구하는 VM 을 찾는다
grep "policy='require'" xml/*.xml | grep -w -f /tmp/missing.txt

cat > /tmp/blocked.txt <<'EOF'
ci01
mq01
EOF

# require 로 적은 기능이 목적지 CPU 에 없으면 그 VM 은 hostB 에서 시작도, 그쪽으로 마이그레이션도 안 된다
# CPU 모델(<model>)이 담은 기능은 require 를 적지 않아도 필요하다. 빠진 플래그가 모델 안의 것이라면 그 모델을 쓰는 VM 이 모두 못 뜬다. 여기서는 모델 밖 기능만 빠졌다
# 실제 서버에서는 virsh hypervisor-cpu-compare 로 정의의 CPU 를 목적지에서 확인하고, 여러 호스트에서 다 되는 모델은 virsh hypervisor-cpu-baseline 으로 구한다
# cpuinfo 의 플래그 이름과 libvirt 기능 이름은 대부분 같지만 다른 것도 있다(sse4_1 ↔ sse4.1). 여기서 쓴 이름은 같은 것들이다''',
    4: EX + '''cat /srv/vm/ticket.txt

cat > /tmp/migrate.txt <<'EOF'
virsh migrate --live --p2p --tunnelled --persistent --undefinesource api02 qemu+ssh://kvm-c03.example.com/system
EOF

# --tunnelled 는 --p2p 와 함께여야 한다. p2p 에서는 원래 호스트의 libvirtd(root) 가 목적지에 SSH 로 붙으므로 그 계정의 SSH 키가 목적지에 등록돼 있어야 한다
# 터널링은 데이터가 libvirtd 를 한 번 더 거쳐 느릴 수 있다. 포트를 열 수 있으면 --migrateuri 나 TLS(--tls) 쪽이 빠르다
# --persistent 가 없으면 목적지에서는 일시(transient) VM 이 되고, --undefinesource 가 없으면 원래 호스트에 정의가 남는다(1번 문제)''',
    5: EX + '''cat /srv/vm/note.txt
grep -B1 'source file' /srv/hostB/etc/libvirt/qemu/wiki01.xml

# hostA 의 디스크는 바탕 이미지 위에 얹힌 것이다
cd /srv/hostA/var/lib/libvirt/images
qemu-img info --backing-chain wiki01.qcow2 | grep -e '^image' -e '^backing file:'

# convert 는 바탕까지 합쳐 혼자서도 열리는 파일을 만든다
qemu-img convert -O qcow2 wiki01.qcow2 /srv/hostB/var/lib/libvirt/images/wiki01.qcow2
qemu-img info /srv/hostB/var/lib/libvirt/images/wiki01.qcow2
qemu-img compare wiki01.qcow2 /srv/hostB/var/lib/libvirt/images/wiki01.qcow2

# 바탕 이미지까지 같은 디렉터리에 cp 해도 된다(백킹 이름이 같은 디렉터리 기준이라). 다른 VM 도 같은 바탕을 쓴다면 이쪽이 공간을 아낀다
# 실제로는 scp·rsync 로 옮긴다. 큰 디스크는 qemu-img convert 가 빈 영역을 건너뛰어 빠르고 작다
# 처음부터 디스크까지 옮기려면 VM 을 켜 둔 채 --copy-storage-all 로 라이브 마이그레이션한다''',
})

if __name__ == '__main__':
    preview(b)
