import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1382: 가상화 단원 48(가상화 기초) 쉬운 실습 — 퀴즈 599(가상화는 어떻게 가능한가: 하이퍼바이저, 하드웨어 보조, KVM·QEMU·libvirt) 바로 뒤에 둔다.
#   실습 5개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 가상화는 실습 비율(문제 기준) 37.1% 로 다른 비공개 분야(대부분 47% 이상)보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 599·380 은 "vCPU 의 실체(QEMU 프로세스의 스레드)", "TCG 란(가속기 없는 소프트웨어 흉내)",
#   "EPT 와 2단계 주소 변환" 을 퀴즈로만 다룬다.
# 주제: 1) VM 의 vCPU 가 호스트의 어느 스레드인지 /proc 사본에서 찾기, 2) vcpupin 이 실제 스레드에 걸렸는지 Cpus_allowed_list 로 확인하기,
#   3) TCG 로 도는 도메인 정의(type='qemu') 를 kvm 으로 고치기, 4) 2단계 주소 변환(EPT·NPT)을 못 쓰는 호스트와 그 이유 가리기,
#   5) 정의는 고쳤지만 아직 TCG 로 도는 QEMU 프로세스 찾기(정의 변경은 다음 시작부터).
# 겹침 점검: 가상화 분야 전체 실습 제목(600·1352·1132·1108·1018·1014·1280·602·1353·1354·603·610·1043·614·1138·1144·1251·1259·1269·1279·1039·1260·
#   1036·1032·604·1047·1046·601·1009·1034·1355·1270·612·1010·609·1033·605·611·613·624·583·584) 과 new_sets·migrations 를
#   "CPU 0/KVM"·"/KVM"·Cpus_allowed·"task/"·"type='qemu'"·TCG·"-accel"·"ept"·"npt"·kvm_intel·kvm_amd·"vmx flags"·"2단계"·"스레드" 로 grep 했다.
#   600:1·3 은 lscpu 의 Virtualization 줄과 virt-host-validate 실패 항목, 583:3 은 dmesg 로 KVM 이 꺼진 이유(BIOS) 라 여기서는 모듈 매개변수
#   (ept·npt)와 vmx flags 로 2단계 주소 변환만 본다. 1014:1 은 vcpupin 을 XML 에 쓰는 문제, 1280 은 quota·shares·emulatorpin 이라
#   여기서는 "스레드에 정말 걸렸나" 를 /proc 의 Cpus_allowed_list 로 확인만 한다. vCPU 스레드·TCG·accel 을 손으로 보는 실습은 없었다.
#   같은 회차의 단원 72 세트(1387~)와 주제가 겹치지 않는다(이 세트는 퀴즈 599·380 의 개념만 쓴다).
# 샌드박스 linux(etude-linux): libvirt·QEMU 시스템 에뮬레이터·KVM 이 없다. 실제 호스트에서 모은 /proc·/sys 사본과 정의 파일(/etc/libvirt/qemu 꼴)을
#   읽고 고치는 방식(1352·1010·1014 와 같음). 풀이·채점은 sh(dash)·awk·sed·grep·perl 만 쓴다(python3 에 기대지 않는다). 생성 스크립트는 base64 로 감싼 perl.
# 기대값은 /var/tmp/.lab_* 에 남긴다. 학습자가 root 라 읽을 수 있지만 위협 모델(사내 구성원) 안이다. 이름·PID·개수는 매번 바꾼다.

V = '/srv/vm'
Q = '/etc/libvirt/qemu'


def pl(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | perl -"


HEAD = r'''use strict; use warnings; use List::Util qw(shuffle); umask 022;
system('rm -rf /srv/vm /var/tmp/.lab_* /tmp/*.txt /tmp/*.j; mkdir -p /srv/vm');
sub wf { my ($p, $t) = @_; open my $f, '>', $p or die "$p: $!"; print $f $t; close $f }
sub hx { my $n = shift; join '', map { sprintf '%x', int rand 16 } 1 .. $n }
sub uuid { join '-', hx(8), hx(4), '4' . hx(3), (qw(8 9 a b))[int rand 4] . hx(3), hx(12) }
sub mac { sprintf '52:54:00:%02x:%02x:%02x', map { int rand 256 } 1 .. 3 }
my @POOL = qw(web01 web02 api01 api02 db01 db02 mon01 ci01 log01 cache01 mail01 git01 wiki01 build01 vpn01 dns01 mq01 auth01);
sub dom {
    my ($n, $type, $cpu, $tune) = @_;
    "<domain type='$type'>\n  <name>$n</name>\n  <uuid>" . uuid() . "</uuid>\n  <memory unit='KiB'>" . (2 ** (1 + int rand 3)) * 1048576 . "</memory>\n"
  . "  <vcpu placement='static'>$cpu</vcpu>\n" . ($tune // '')
  . "  <os>\n    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>\n  </os>\n  <devices>\n    <emulator>/usr/bin/qemu-system-x86_64</emulator>\n"
  . "    <disk type='file' device='disk'>\n      <driver name='qemu' type='qcow2'/>\n      <source file='/var/lib/libvirt/images/$n.qcow2'/>\n"
  . "      <target dev='vda' bus='virtio'/>\n    </disk>\n    <interface type='network'>\n      <mac address='" . mac() . "'/>\n"
  . "      <source network='default'/>\n      <model type='virtio'/>\n    </interface>\n  </devices>\n</domain>\n";
}
# QEMU 프로세스 하나를 /srv/vm/proc/<pid> 아래에 /proc 꼴로 만든다. vCPU 스레드 이름은 libvirt 가 debug-threads=on 으로 붙이는 'CPU N/KVM'(TCG 면 'CPU N/TCG')
my %used;
sub newid { my $x; do { $x = 1000 + int rand 60000 } while $used{$x}++; $x }
sub qproc {
    my ($n, $cpu, $accel, $allowed) = @_;   # $allowed: vCPU 번호 => Cpus_allowed_list
    my $pid = newid(); my $d = "/srv/vm/proc/$pid";
    system("mkdir -p $d/task");
    my $mem = 2048 * (1 + int rand 4);
    wf("$d/cmdline", join("\0", '/usr/bin/qemu-system-x86_64', '-name', "guest=$n,debug-threads=on", '-S', '-object',
        "{\"qom-type\":\"secret\",\"id\":\"masterKey0\",\"format\":\"raw\",\"file\":\"/var/lib/libvirt/qemu/domain-$n/master-key.aes\"}",
        '-machine', 'pc-q35-6.2,usb=off,dump-guest-core=off,memory-backend=pc.ram', '-accel', $accel, '-cpu', ($accel eq 'kvm' ? 'host,migratable=on' : 'qemu64'),
        '-m', $mem, '-smp', "$cpu,sockets=$cpu,cores=1,threads=1", '-uuid', uuid(), '-no-user-config', '-nodefaults',
        '-drive', "file=/var/lib/libvirt/images/$n.qcow2,format=qcow2,if=none,id=drive-virtio-disk0", '-msg', 'timestamp=on') . "\0");
    wf("$d/comm", "qemu-system-x86\n");
    my $all = '0-' . 15;
    my @th = ([$pid, 'qemu-system-x86'], [newid(), 'call_rcu'], [newid(), 'IO mon_iothread'], [newid(), 'vnc_worker'], [newid(), 'worker']);
    my $an = $accel eq 'kvm' ? 'KVM' : 'TCG';
    my @v = map { [newid(), "CPU $_/$an", $_] } 0 .. $cpu - 1;
    my @t = ($th[0], shuffle(@th[1 .. $#th], @v));
    for (@t) {
        my ($tid, $comm, $vc) = @$_;
        system("mkdir -p $d/task/$tid");
        wf("$d/task/$tid/comm", "$comm\n");
        my $al = defined $vc && $allowed && defined $allowed->{$vc} ? $allowed->{$vc} : $all;
        wf("$d/task/$tid/status", "Name:\t$comm\nUmask:\t0007\nState:\tS (sleeping)\nTgid:\t$pid\nNgid:\t0\nPid:\t$tid\nPPid:\t1\nTracerPid:\t0\n"
            . "Uid:\t64055\t64055\t64055\t64055\nGid:\t108\t108\t108\t108\nThreads:\t" . scalar(@t) . "\n"
            . "Cpus_allowed:\t" . mask($al) . "\nCpus_allowed_list:\t$al\nMems_allowed_list:\t0-1\nvoluntary_ctxt_switches:\t" . int(rand 900000) . "\n");
    }
    return ($pid, { map { $_->[2] => $_->[0] } @v });
}
sub mask { my %c; for (split /,/, shift) { my ($a, $b) = split /-/; $b //= $a; $c{$_} = 1 for $a .. $b } my $m = 0; $m |= 1 << $_ for keys %c; sprintf '%04x', $m }
'''


def same_set(f, exp):
    # 빈 줄·줄 끝 공백을 무시하고, 칸 사이 공백을 하나로 맞춘 뒤 정렬해서 비교한다
    return (f'[ -s {exp} ] && [ "$(grep -v "^[[:space:]]*$" {f} | sed "s/[[:space:]][[:space:]]*/ /g; s/^ //; s/ $//" | sort)" = "$(sort {exp})" ]')


b = SetBuilder(1382, '호스트에서 가상화의 실체 보기: vCPU 스레드 찾기, vCPU 고정 확인, TCG 로 도는 VM, 2단계 주소 변환을 못 쓰는 호스트',
               '앞 퀴즈에서 본 "vCPU 는 QEMU 프로세스의 스레드", "가속기 없이 CPU 를 흉내 내는 TCG", "하드웨어가 돕는 2단계 주소 변환(EPT·NPT)" 을 '
               '실제 KVM 호스트에서 모은 /proc·/sys 사본과 정의 파일로 확인합니다. VM 의 vCPU 스레드를 찾고, vCPU 고정이 스레드에 정말 걸렸는지 보고, '
               'TCG 로 도는 VM 을 KVM 으로 바로잡고, 2단계 주소 변환을 못 쓰는 호스트를 가립니다. 이 실습 장비에는 KVM·libvirt 가 없어 사본으로 합니다.',
               'linux', '가상화', 48, 0, '🧠',
               [{"title": "QEMU: Accelerators (KVM, TCG)", "url": "https://www.qemu.org/docs/master/system/introduction.html"},
                {"title": "libvirt: Domain XML format (domain type, cputune)", "url": "https://libvirt.org/formatdomain.html"},
                {"title": "proc(5): /proc/[pid]/task, status", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"}], 1382)
b.use_case = 'VM 이 이유 없이 느릴 때 vCPU 스레드·고정·가속 방식(KVM 인지 TCG 인지)·EPT 를 호스트에서 직접 확인해 원인을 좁힐 수 있어요.'

# ---------------------------------------------------------------- 1 vCPU 스레드 찾기
G1 = HEAD + r'''
my @n = (shuffle @POOL)[0 .. 2];
my %exp;
for my $v (@n) { my ($pid, $map) = qproc($v, 2 + int rand 3, 'kvm'); $exp{$v} = $map }
my $t = $n[int rand 3];
wf('/srv/vm/target.txt', "$t\n");
wf('/var/tmp/.lab_vcpu', join('', map { "$_ $exp{$t}{$_}\n" } sort { $a <=> $b } keys %{ $exp{$t} }));
'''

b.nt('VM 의 vCPU 가 호스트의 어느 스레드인지 찾기',
     'KVM 에서 VM 하나는 호스트의 QEMU 프로세스 하나이고, vCPU 하나는 그 프로세스 안의 **스레드** 하나입니다. libvirt 는 QEMU 를 `-name guest=VM이름,debug-threads=on` 으로 띄우므로 '
     'vCPU 스레드의 이름(comm)은 `CPU 0/KVM`, `CPU 1/KVM` 처럼 붙습니다.\n\n'
     f'호스트의 `/proc` 중 QEMU 프로세스 부분을 `{V}/proc/` 에 그대로 떠 왔습니다(`<PID>/cmdline`, `<PID>/task/<TID>/comm` 등). '
     f'`{V}/target.txt` 에 적힌 VM 의 vCPU 스레드를 찾아 `vCPU번호 TID` 꼴로 한 줄에 하나씩 `/tmp/vcpu.txt` 에 쓰세요. 예: `0 41523`',
     '`cmdline` 은 인자 사이가 NUL 문자라 `tr \'\\0\' \' \' < 파일` 로 바꿔 보면 읽기 쉽습니다. 어느 PID 가 그 VM 인지 정한 뒤, '
     '그 PID 의 `task/` 아래 디렉터리 이름이 스레드 번호(TID)이고 그 안의 `comm` 이 스레드 이름입니다.',
     f"t=$(cat {V}/target.txt)\n"
     f"for p in {V}/proc/*; do echo \"$p: $(tr '\\0' ' ' < $p/cmdline | cut -c1-80)\"; done\n"
     f"p=$(grep -la \"guest=$t,\" {V}/proc/*/cmdline | cut -d/ -f5); echo $p\n"
     f"grep . {V}/proc/$p/task/*/comm\n"
     f"for d in {V}/proc/$p/task/*; do c=$(cat $d/comm); case \"$c\" in \"CPU \"*/KVM) n=${{c#CPU }}; echo \"${{n%/KVM}} ${{d##*/}}\";; esac; done | sort -n > /tmp/vcpu.txt\n"
     "cat /tmp/vcpu.txt\n\n"
     "# 실제 호스트에서는 ps -T -p $(pgrep -f guest=web01,) 나 top -H -p PID 로 같은 스레드를 본다. virsh qemu-monitor-command web01 --hmp 'info cpus' 도 thread_id 를 보여 준다\n"
     "# 그래서 VM 하나의 CPU 사용률이 top 에서 100% 를 넘어 보이고(vCPU 4개면 400% 까지), taskset·cgroup 같은 리눅스 도구가 vCPU 에 그대로 쓰인다",
     pl(G1),
     [chk('/tmp/vcpu.txt 의 목록이 맞다', same_set('/tmp/vcpu.txt', '/var/tmp/.lab_vcpu'))])

# ---------------------------------------------------------------- 2 vCPU 고정 확인
G2 = HEAD + r'''
my $n = (shuffle @POOL)[0];
my $cpu = 4;
my @host = (shuffle 2 .. 15)[0 .. 3];
my $tune = "  <cputune>\n" . join('', map { "    <vcpupin vcpu='$_' cpuset='$host[$_]'/>\n" } 0 .. 3) . "  </cputune>\n";
system("mkdir -p /srv/vm/qemu");
wf("/srv/vm/qemu/$n.xml", dom($n, 'kvm', $cpu, $tune));
my @bad = (shuffle 0 .. 3)[0 .. int rand 2];
my %bad = map { $_ => 1 } @bad;
my %al;
for (0 .. 3) {
    if (!$bad{$_}) { $al{$_} = $host[$_] }
    else { my $w; do { $w = (int rand 2) ? '0-15' : (2 + int rand 14) } while $w eq $host[$_]; $al{$_} = $w }
}
qproc($n, $cpu, 'kvm', \%al);
qproc($_, 2, 'kvm') for (grep { $_ ne $n } shuffle @POOL)[0 .. 1];
wf('/srv/vm/target.txt', "$n\n");
wf('/var/tmp/.lab_bad', join('', map { "$_\n" } sort { $a <=> $b } @bad));
'''

b.nt('vCPU 고정이 스레드에 정말 걸렸는지 확인하기',
     f'`{V}/target.txt` 의 VM 은 정의 `{V}/qemu/<VM>.xml` 의 `<cputune><vcpupin vcpu=\'N\' cpuset=\'C\'/>` 로 vCPU 마다 호스트 CPU 하나에 고정돼 있어야 합니다. '
     '그런데 성능이 들쭉날쭉해서, 고정이 지금 돌고 있는 스레드에도 적용됐는지 보려 합니다. (정의만 `--config` 로 고치고 실행 중인 VM 에는 적용하지 않으면 이렇게 어긋날 수 있습니다.)\n\n'
     f'`{V}/proc/` 의 `/proc` 사본에서 그 VM 의 vCPU 스레드마다 실제로 허용된 호스트 CPU 를 보고, **정의와 다르게 돌고 있는 vCPU 번호**를 한 줄에 하나씩 `/tmp/unpinned.txt` 에 쓰세요.',
     '스레드가 어느 CPU 에서 돌 수 있는지는 `task/<TID>/status` 의 `Cpus_allowed_list` 줄에 있습니다. 앞 문제처럼 vCPU 번호와 TID 를 먼저 짝지으세요.',
     f"t=$(cat {V}/target.txt); grep vcpupin {V}/qemu/$t.xml\n"
     f"p=$(grep -la \"guest=$t,\" {V}/proc/*/cmdline | cut -d/ -f5)\n"
     f"for d in {V}/proc/$p/task/*; do c=$(cat $d/comm); case \"$c\" in \"CPU \"*/KVM) n=${{c#CPU }}; n=${{n%/KVM}}\n"
     f"  want=$(grep \"vcpu='$n'\" {V}/qemu/$t.xml | sed \"s/.*cpuset='\\([^']*\\)'.*/\\1/\")\n"
     "  got=$(awk '/^Cpus_allowed_list/ {print $2}' $d/status)\n"
     "  echo \"vcpu $n: want=$want got=$got\"; [ \"$want\" = \"$got\" ] || echo $n >> /tmp/unpinned.txt;; esac; done\n"
     "cat /tmp/unpinned.txt\n\n"
     "# 실제 호스트에서는 virsh vcpupin VM 으로 지금 값을, taskset -pc TID 로 스레드의 실제 허용 CPU 를 본다\n"
     "# 고치려면 실행 중인 VM 에 virsh vcpupin VM N C --live (정의까지 함께면 --live --config). 0-15 처럼 전체로 보이면 고정이 아예 안 걸린 것이다",
     pl(G2),
     [chk('/tmp/unpinned.txt 의 목록이 맞다', same_set('/tmp/unpinned.txt', '/var/tmp/.lab_bad'))])

# ---------------------------------------------------------------- 3 TCG 정의 고치기
G3 = HEAD + r'''
my $Q = '/etc/libvirt/qemu';
system("rm -rf $Q; mkdir -p $Q /srv/vm");
my @n = (shuffle @POOL)[0 .. 4];
my @tcg = @n[0 .. 1 + int rand 2];
my %tcg = map { $_ => 1 } @tcg;
wf("$Q/$_.xml", dom($_, $tcg{$_} ? 'qemu' : 'kvm', 2)) for @n;
wf('/var/tmp/.lab_tcg', join('', map { "$_\n" } @tcg));
open my $m, '>', '/var/tmp/.lab_canon' or die;
for (sort @n) { open my $f, '<', "$Q/$_.xml" or die; local $/; my $x = <$f>; $x =~ s/^<domain type='[a-z]+'>/<domain>/; print $m "$_ ", length($x), ' ', unpack('%32C*', $x), "\n" }
close $m;
'''

C3 = r'''use strict;
sub slurp { open my $f, '<', $_[0] or exit 1; local $/; <$f> }
my $Q = '/etc/libvirt/qemu';
for (split /\n/, slurp('/var/tmp/.lab_canon')) {
    my ($n, $len, $sum) = split ' ';
    my $x = slurp("$Q/$n.xml");
    exit 1 unless $x =~ s/^<domain\s+type\s*=\s*(['"])kvm\1\s*>/<domain>/;
    exit 1 unless length($x) == $len && unpack('%32C*', $x) == $sum;
}
exit 0;
'''

b.nt('TCG 로 도는 VM 정의를 KVM 으로 바로잡기',
     f'몇몇 VM 이 다른 VM 보다 몇 배 느립니다. 이 호스트의 VM 정의가 `{Q}/*.xml` 에 있습니다. 도메인 XML 첫 줄의 `<domain type=\'...\'>` 은 '
     '이 VM 을 어떤 가속 방식으로 돌릴지 정합니다. `kvm` 이면 CPU 의 하드웨어 가상화(KVM)로, `qemu` 면 가속기 없이 QEMU 가 CPU 명령을 소프트웨어로 번역하는 **TCG** 로 돕니다.\n\n'
     f'TCG 로 돌게 정의된 VM 을 찾아 `{Q}/` 의 그 정의 파일에서 **가속 방식만** KVM 으로 고치세요. 다른 줄과 다른 VM 의 정의는 그대로 둡니다. '
     '(실제 서버라면 `virsh edit` 으로 고칩니다. 이 장비에는 libvirt 가 없어 파일을 직접 고칩니다.)',
     '`grep -l` 로 첫 줄이 `type=\'qemu\'` 인 파일을 고르고, `sed -i` 로 그 줄만 바꿉니다(예: `sed -i "1s/old/new/" 파일`). '
     '`<emulator>` 의 `qemu-system-x86_64` 는 두 방식 모두 같으니 건드리지 않습니다.',
     f"cd {Q}; head -1 *.xml\n"
     "for f in $(grep -l \"^<domain type='qemu'>\" *.xml); do sed -i \"1s/type='qemu'/type='kvm'/\" $f; done\n"
     "head -1 *.xml\n\n"
     "# type='qemu' 는 TCG(Tiny Code Generator) 로 게스트 명령을 호스트 명령으로 번역해서 돌린다. /dev/kvm 이 없어도 뜨지만 몇 배~수십 배 느리다\n"
     "# virt-install 이 KVM 을 못 찾았을 때(모듈이 안 올라온 호스트) 만든 VM 이나, 그런 VM 의 XML 을 복사해 만든 VM 에 이렇게 남는다\n"
     "# 실제 서버에서는 virsh edit VM 으로 고치고, 다음에 VM 을 껐다 켤 때부터 KVM 으로 돈다(다음 문제)",
     pl(G3),
     [chk('모든 정의가 KVM 이고 그 밖의 내용은 그대로다', pl(C3))])

# ---------------------------------------------------------------- 4 2단계 주소 변환
G4 = HEAD + r'''
my @hosts = map { sprintf 'kvm%02d', $_ } (shuffle 1 .. 30)[0 .. 4];
my @kind = shuffle('ok', 'ok', 'nocpu', 'off', (qw(ok nocpu off))[int rand 3]);
my (@no, @off);
my $vmx = 'vnmi preemption_timer posted_intr invvpid ept_x_only ept_ad ept_1gb flexpriority apicv tsc_offset vtpr mtf vapic ept vpid unrestricted_guest vapic_reg vid ple shadow_vmcs pml';
my $vmx_old = 'vnmi preemption_timer invvpid tsc_offset vtpr mtf vapic vid ple';
my $base = 'fpu vme de pse tsc msr pae mce cx8 apic sep mtrr pge mca cmov pat pse36 clflush mmx fxsr sse sse2 ht syscall nx lm constant_tsc rep_good nopl xtopology cpuid pni pclmulqdq';
for my $i (0 .. 4) {
    my $h = $hosts[$i]; my $k = $kind[$i]; my $amd = int rand 3 == 0;
    my $d = "/srv/vm/hosts/$h"; system("mkdir -p $d/sys/module/" . ($amd ? 'kvm_amd' : 'kvm_intel') . "/parameters $d/etc/modprobe.d");
    my $p = "$d/sys/module/" . ($amd ? 'kvm_amd' : 'kvm_intel') . '/parameters';
    my $cpuinfo = "processor\t: 0\nvendor_id\t: " . ($amd ? 'AuthenticAMD' : 'GenuineIntel') . "\ncpu family\t: " . ($amd ? 23 : 6) . "\n"
        . "model name\t: " . ($amd ? ($k eq 'nocpu' ? 'AMD Opteron(tm) Processor 2218' : 'AMD EPYC 7302 16-Core Processor')
                                  : ($k eq 'nocpu' ? 'Intel(R) Xeon(R) CPU 5160 @ 3.00GHz' : 'Intel(R) Xeon(R) Silver 4214 CPU @ 2.20GHz')) . "\n";
    if ($amd) {
        $cpuinfo .= "flags\t\t: $base svm " . ($k eq 'nocpu' ? '' : 'npt lbrv svm_lock nrip_save tsc_scale vmcb_clean flushbyasid decodeassists ') . "extapic cr8_legacy\n";
        wf("$p/npt", ($k eq 'ok' ? 'Y' : 'N') . "\n");
    } else {
        $cpuinfo .= "flags\t\t: $base vmx sse4_1 sse4_2 popcnt\nvmx flags\t: " . ($k eq 'nocpu' ? $vmx_old : $vmx) . "\n";
        wf("$p/ept", ($k eq 'ok' ? 'Y' : 'N') . "\n");
        wf("$p/unrestricted_guest", ($k eq 'ok' ? 'Y' : 'N') . "\n");
    }
    wf("$p/nested", (int rand 2 ? ($amd ? '1' : 'Y') : ($amd ? '0' : 'N')) . "\n");   # kvm_amd 의 nested 는 1/0, kvm_intel 은 Y/N
    wf("$d/cpuinfo", $cpuinfo);
    wf("$d/etc/modprobe.d/kvm.conf", $k eq 'off' ? '# 2019 장애 때 넣음' . "\noptions " . ($amd ? 'kvm_amd npt=0' : 'kvm_intel ept=0') . "\n"
                                                   : "# options kvm_" . ($amd ? 'amd' : 'intel') . " nested=1\n");
    push @no, $h if $k ne 'ok'; push @off, $h if $k eq 'off';
}
wf('/var/tmp/.lab_no', join('', map { "$_\n" } @no));
wf('/var/tmp/.lab_off', join('', map { "$_\n" } @off));
'''

b.nt('2단계 주소 변환(EPT·NPT)을 못 쓰는 호스트 가리기',
     '앞 퀴즈에서 본 것처럼 Intel 의 EPT, AMD 의 NPT 는 게스트 주소를 호스트 물리 주소로 바꾸는 2단계 변환을 하드웨어가 해 줍니다. 이것을 못 쓰면 KVM 은 '
     '소프트웨어(섀도 페이지 테이블)로 대신해서 메모리를 많이 쓰는 VM 이 눈에 띄게 느려집니다.\n\n'
     f'호스트 다섯 대에서 모은 파일이 `{V}/hosts/<호스트>/` 에 있습니다. `cpuinfo` 는 `/proc/cpuinfo` 의 첫 CPU 부분, `sys/module/kvm_intel/parameters/`(Intel) 또는 '
     '`sys/module/kvm_amd/parameters/`(AMD) 는 KVM 모듈이 지금 쓰는 값, `etc/modprobe.d/kvm.conf` 는 모듈 옵션입니다.\n\n'
     '1. 지금 **2단계 주소 변환을 쓰지 못하는** 호스트 이름을 한 줄에 하나씩 `/tmp/no-tdp.txt` 에 쓰세요.\n'
     '2. 그 가운데 CPU 는 지원하는데 **모듈 옵션으로 꺼 둔** 호스트 이름을 `/tmp/disabled.txt` 에 쓰세요.',
     '모듈이 지금 쓰는 값은 `ept` 또는 `npt` 파일에 `Y`/`N` 으로 있습니다. CPU 가 지원하는지는 Intel 이면 `cpuinfo` 의 `vmx flags` 줄에, AMD 면 `flags` 줄에 '
     '그 기능 이름이 낱말로 있는지 봅니다(`grep -w`). `ept_x_only` 같은 다른 낱말과 헷갈리지 않게 하세요.',
     f"cd {V}/hosts; grep -r . */sys/module/*/parameters/ | grep -v nested\n"
     "grep -Hwo 'ept\\|npt' */cpuinfo\n"
     "grep -H options */etc/modprobe.d/kvm.conf\n"
     "for h in *; do v=$(cat $h/sys/module/kvm_*/parameters/ept $h/sys/module/kvm_*/parameters/npt 2>/dev/null)\n"
     "  [ \"$v\" = Y ] && continue; echo $h >> /tmp/no-tdp.txt\n"
     "  grep -E '^(vmx flags|flags)' $h/cpuinfo | grep -qw 'ept\\|npt' && echo $h >> /tmp/disabled.txt; done\n"
     "cat /tmp/no-tdp.txt; echo; cat /tmp/disabled.txt\n\n"
     "# 모듈 매개변수 파일은 실제 호스트의 /sys/module/kvm_intel/parameters/ept (AMD 는 kvm_amd/parameters/npt) 다. Y 면 쓰고 있다\n"
     "# CPU 가 지원하지 않으면 모듈이 스스로 N 으로 둔다(옛 CPU). 이런 호스트는 하드웨어를 바꾸기 전에는 방법이 없다\n"
     "# 옵션으로 꺼 둔 호스트는 /etc/modprobe.d 의 ept=0 (npt=0) 줄을 지우고, VM 을 모두 옮기거나 끈 뒤 modprobe -r kvm_intel && modprobe kvm_intel 로 다시 올리면 된다",
     pl(G4),
     [chk('/tmp/no-tdp.txt 의 목록이 맞다', same_set('/tmp/no-tdp.txt', '/var/tmp/.lab_no')),
      chk('/tmp/disabled.txt 의 목록이 맞다', same_set('/tmp/disabled.txt', '/var/tmp/.lab_off'))])

# ---------------------------------------------------------------- 5 아직 TCG 로 도는 프로세스
G5 = HEAD + r'''
my $Q = '/etc/libvirt/qemu';
system("rm -rf $Q; mkdir -p $Q");
my @n = (shuffle @POOL)[0 .. 5];
my @run = @n[0 .. 3];
my @tcg = @run[0 .. int rand 2];
my %tcg = map { $_ => 1 } @tcg;
wf("$Q/$_.xml", dom($_, 'kvm', 2)) for @n;
qproc($_, 1 + int rand 4, $tcg{$_} ? 'tcg' : 'kvm') for @run;
wf('/srv/vm/note.txt', "어제 TCG 로 정의돼 있던 VM 들의 정의를 type='kvm' 으로 고쳤음 (virsh edit). 일부 VM 은 게스트 안에서 reboot 만 했음.\n");
wf('/var/tmp/.lab_tcg', join('', map { "$_\n" } @tcg));
'''

b.nt('정의는 고쳤지만 아직 TCG 로 도는 VM 찾기',
     f'어제 TCG 로 정의된 VM 들의 정의를 KVM 으로 고쳤습니다(`{V}/note.txt`). 지금 `{Q}/*.xml` 은 모두 `type=\'kvm\'` 입니다. 그런데 몇 VM 은 여전히 느립니다.\n\n'
     f'호스트의 `/proc` 중 QEMU 프로세스 부분을 `{V}/proc/` 에 떠 왔습니다. 지금 **실제로 TCG 로 돌고 있는** VM 의 이름을 한 줄에 하나씩 `/tmp/restart.txt` 에 쓰세요. '
     '이 VM 들은 완전히 껐다가 다시 켜야 합니다.',
     'QEMU 는 가속 방식을 `-accel` 인자로 받습니다. 프로세스마다 `cmdline` 에서 VM 이름(`guest=`)과 `-accel` 바로 뒤의 값을 함께 뽑아 보세요. '
     '`tr \'\\0\' \'\\n\'` 로 인자를 한 줄씩 나누면 "다음 줄" 을 보기 쉽습니다.',
     f"for p in {V}/proc/*; do tr '\\0' '\\n' < $p/cmdline | awk -F'[=,]' '/^guest=/ {{n=$2}} a {{acc=$0; a=0}} /^-accel$/ {{a=1}} END {{print n, acc}}'; done | tee /tmp/accel.all\n"
     "awk '$2==\"tcg\" {print $1}' /tmp/accel.all > /tmp/restart.txt\n"
     "cat /tmp/restart.txt\n\n"
     "# 정의를 바꿔도 이미 떠 있는 QEMU 프로세스는 처음 받은 인자 그대로다. 게스트 안의 reboot 는 같은 QEMU 프로세스 안에서 일어나서 바뀌지 않는다\n"
     "# virsh shutdown VM 으로 끈 뒤(완전히 꺼질 때까지 기다린 뒤) virsh start VM 해야 새 정의로 QEMU 를 다시 띄운다. virsh reboot 도 같은 프로세스라 부족하다\n"
     "# 실제 호스트에서는 ps -o args= -p PID 나 /proc/PID/cmdline 으로 같은 것을 본다\n"
     "# vCPU 스레드 이름 끝도 가속 방식을 따른다(KVM 이면 CPU 0/KVM, TCG 면 CPU 0/TCG). task/*/comm 으로도 가릴 수 있다",
     pl(G5),
     [chk('/tmp/restart.txt 의 목록이 맞다', same_set('/tmp/restart.txt', '/var/tmp/.lab_tcg'))])

b.choice('VM 하나가 400% 로 보이는 이유',
         '호스트에서 `top` 을 보니 VM `db01` 의 QEMU 프로세스 하나가 CPU 사용률 **390%** 로 나옵니다. 이 VM 의 vCPU 는 4개입니다. 가장 알맞은 설명은 무엇일까요?',
         'vCPU 하나가 호스트에서 무엇인지 떠올려 보세요.',
         ['vCPU 4개가 각각 QEMU 프로세스 안의 스레드라서 네 스레드가 동시에 거의 다 돌고 있다',
          'top 이 VM 의 메모리 사용량을 CPU 칸에 잘못 더해서 400% 가까이 보인다',
          'QEMU 가 TCG 로 돌 때만 생기는 일이라 KVM 으로 바꾸면 100% 를 넘지 않는다',
          '호스트 CPU 가 부족해 같은 vCPU 를 네 번씩 다시 실행해서 시간이 겹쳐 잡힌다'], 0,
         'KVM 에서 vCPU 하나는 QEMU 프로세스 안의 스레드 하나입니다. top 의 프로세스 사용률은 스레드 사용률의 합이라 vCPU 4개가 바쁘면 400% 가까이 나옵니다. '
         '`top -H -p PID` 로 보면 `CPU 0/KVM` 같은 스레드별 값이 보입니다. KVM·TCG 와 상관없이 스레드 합으로 보이고, 메모리는 CPU 칸에 더해지지 않습니다.')

b.fill('KVM 가속을 쓰는 정의',
       '도메인 XML 의 첫 줄입니다. 이 VM 이 하드웨어 가상화(KVM)로 돌게 하는 값을 고르세요.',
       '이 값이 `qemu` 면 TCG 로 돕니다.',
       "<domain type='{0}'>",
       ['kvm', 'qemu', 'hvm', 'tcg'], [0],
       "`type='kvm'` 이면 /dev/kvm 으로 하드웨어 가상화를 쓰고, `type='qemu'` 면 가속기 없이 TCG 로 CPU 를 흉내 냅니다. "
       "`hvm` 은 `<os><type>hvm</type>` 에 쓰는 게스트 종류(전가상화)이고, `tcg` 는 domain type 값이 아니라 QEMU 의 `-accel` 값입니다.")

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/vm/target.txt

# cmdline 에 그 이름이 있는 폴더가 이 VM 의 PID 다
grep -l "guest=vpn01," /srv/vm/proc/*/cmdline

# 스레드 이름을 모두 본다. 'CPU 0/KVM' 줄의 폴더 번호가 vCPU 0 의 TID 다
grep . /srv/vm/proc/43956/task/*/comm

cat > /tmp/vcpu.txt <<'EOF'
0 47111
1 23859
EOF

# 실제 호스트에서는 ps -T -p $(pgrep -f guest=web01,) 나 top -H -p PID 로 같은 스레드를 본다. virsh qemu-monitor-command web01 --hmp 'info cpus' 도 thread_id 를 보여 준다
# 그래서 VM 하나의 CPU 사용률이 top 에서 100% 를 넘어 보이고(vCPU 4개면 400% 까지), taskset·cgroup 같은 리눅스 도구가 vCPU 에 그대로 쓰인다''',
    2: EX + '''# 정의에서 vCPU 마다 고정하려던 CPU 를 본다
cat /srv/vm/target.txt
grep vcpupin /srv/vm/qemu/wiki01.xml

# 이 VM 의 PID 를 찾고, 스레드마다 이름과 실제로 허용된 CPU 를 본다
grep -l "guest=wiki01," /srv/vm/proc/*/cmdline
grep -h -e Name -e Cpus_allowed_list /srv/vm/proc/50002/task/*/status

# 'CPU N/KVM' 아래 줄이 정의와 다른 vCPU 번호를 적는다
cat > /tmp/unpinned.txt <<'EOF'
1
0
EOF

# 실제 호스트에서는 virsh vcpupin VM 으로 지금 값을, taskset -pc TID 로 스레드의 실제 허용 CPU 를 본다
# 고치려면 실행 중인 VM 에 virsh vcpupin VM N C --live (정의까지 함께면 --live --config). 0-15 처럼 전체로 보이면 고정이 아예 안 걸린 것이다''',
    4: EX + '''cd /srv/vm/hosts

# 모듈이 지금 쓰는 값이다. ept 나 npt 가 N 인 호스트를 적는다
grep . */sys/module/*/parameters/ept */sys/module/*/parameters/npt
cat > /tmp/no-tdp.txt <<'EOF'
kvm09
kvm11
kvm29
EOF

# 그 가운데 cpuinfo 에 ept 나 npt 가 있으면(CPU 는 지원) 옵션으로 꺼 둔 것이다. 옵션 줄로 확인한다
grep -o -w -e ept -e npt */cpuinfo
grep . */etc/modprobe.d/kvm.conf
cat > /tmp/disabled.txt <<'EOF'
kvm09
kvm11
EOF

# 모듈 매개변수 파일은 실제 호스트의 /sys/module/kvm_intel/parameters/ept (AMD 는 kvm_amd/parameters/npt) 다. Y 면 쓰고 있다
# CPU 가 지원하지 않으면 모듈이 스스로 N 으로 둔다(옛 CPU). 이런 호스트는 하드웨어를 바꾸기 전에는 방법이 없다
# 옵션으로 꺼 둔 호스트는 /etc/modprobe.d 의 ept=0 (npt=0) 줄을 지우고, VM 을 모두 옮기거나 끈 뒤 modprobe -r kvm_intel && modprobe kvm_intel 로 다시 올리면 된다''',
    5: EX + '''cat /srv/vm/note.txt
cd /srv/vm/proc

# vCPU 스레드 이름이 TCG 로 끝나는 프로세스의 폴더 번호(PID)를 본다
grep TCG */task/*/comm

# PID 마다 어느 VM 인지 본다
grep -a -o 'guest=[^,]*' */cmdline

cat > /tmp/restart.txt <<'EOF'
mail01
api01
EOF

# 정의를 바꿔도 이미 떠 있는 QEMU 프로세스는 처음 받은 인자 그대로다. 게스트 안의 reboot 는 같은 QEMU 프로세스 안에서 일어나서 바뀌지 않는다
# virsh shutdown VM 으로 끈 뒤(완전히 꺼질 때까지 기다린 뒤) virsh start VM 해야 새 정의로 QEMU 를 다시 띄운다. virsh reboot 도 같은 프로세스라 부족하다
# 실제 호스트에서는 ps -o args= -p PID 나 /proc/PID/cmdline 으로 같은 것을 본다
# vCPU 스레드 이름 끝도 가속 방식을 따른다(KVM 이면 CPU 0/KVM, TCG 면 CPU 0/TCG). task/*/comm 으로도 가릴 수 있다''',
})

if __name__ == '__main__':
    preview(b)
