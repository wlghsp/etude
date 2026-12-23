import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1352: 가상화 단원 48 쉬운 실습 — 퀴즈 381(virsh 로 VM 운영하기: 시작·종료·정지·정의와 삭제) 뒤, 600 다음에 둔다. 실습 5개 + 퀴즈 2개.
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니".
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 381 은 list --all·suspend/resume·define/undefine·autostart·save 를 퀴즈로만 다룬다.
# 겹침 점검(가상화 분야 전체 실습 제목 + new_sets·migrations 를 virsh list·dominfo·Persistent·autostart·undefine·--storage·managedsave·qemu/save,
#   "자동 시작"·"일시"·"정의" 로 grep):
#   1010:1·2 는 net-list 의 일시 네트워크·자동 시작 꺼진 네트워크(그래서 여기서는 도메인 상태와 dominfo, 그리고 링크로 켜고 끄기),
#   583:4·5 는 net-list 의 State·Autostart 값과 paused 이유(그래서 이유는 묻지 않고 start 와 resume 으로 가르기),
#   600:5 는 domblklist 의 이미지 경로, 1033 은 어느 VM 도 쓰지 않는 이미지·shareable 없이 같이 쓰는 디스크(그래서 여기서는 폐기할 VM 하나의
#   undefine --storage 범위), 609:1 은 pool-list 의 자동 시작. managedsave·autostart 링크·undefine --storage 를 손으로 하는 실습은 없었다.
# 샌드박스 linux(etude-linux): libvirt·virsh 가 없다. virsh 출력 사본과 정의 파일(/etc/libvirt/qemu 꼴)을 읽고 고치는 방식(1010·601·609·1132 와 같음).
#   풀이·채점은 sh(dash)·awk·sed·perl 만 쓴다(python3 에 기대지 않는다). 생성 스크립트는 base64 로 감싼 perl.
# 기대값은 /var/tmp/.lab_* 에 남긴다. 학습자가 root 라 읽을 수 있지만 위협 모델(사내 구성원) 안이다. 이름·상태·개수는 매번 바꾼다.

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
# 디스크: [device, 형식, 경로, target, shareable]
sub dom {
    my ($n, $mem, $cpu, @d) = @_;
    my $x = "<domain type='kvm'>\n  <name>$n</name>\n  <uuid>" . uuid() . "</uuid>\n  <memory unit='KiB'>" . ($mem * 1024) . "</memory>\n"
          . "  <vcpu placement='static'>$cpu</vcpu>\n  <os>\n    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>\n  </os>\n"
          . "  <devices>\n    <emulator>/usr/bin/qemu-system-x86_64</emulator>\n";
    for my $k (@d) {
        my ($dev, $fmt, $p, $t, $sh) = @$k;
        $x .= "    <disk type='file' device='$dev'>\n      <driver name='qemu' type='$fmt'/>\n      <source file='$p'/>\n"
            . "      <target dev='$t' bus='" . ($dev eq 'cdrom' ? 'sata' : 'virtio') . "'/>\n"
            . ($dev eq 'cdrom' ? "      <readonly/>\n" : '') . ($sh ? "      <shareable/>\n" : '') . "    </disk>\n";
    }
    $x . "    <interface type='network'>\n      <mac address='" . mac() . "'/>\n      <source network='default'/>\n      <model type='virtio'/>\n"
       . "    </interface>\n  </devices>\n</domain>\n";
}
# virsh list --all 꼴. 실행 중(running·paused)은 Id 순, 꺼진 것은 이름순으로 뒤에
sub vlist {
    my %st = @_; my @n = keys %st; my $w = 4; for (@n) { $w = length if length > $w }
    my @act = shuffle grep { $st{$_} ne 'shut off' } @n; my @off = sort grep { $st{$_} eq 'shut off' } @n;
    my $id = 1 + int rand 5; my $o = sprintf(" %-4s %-${w}s   %s\n", 'Id', 'Name', 'State') . ('-' x ($w + 18)) . "\n";
    for (@act) { $o .= sprintf(" %-4s %-${w}s   %s\n", $id, $_, $st{$_}); $id += 1 + int rand 3 }
    $o .= sprintf(" %-4s %-${w}s   %s\n", '-', $_, 'shut off') for @off;
    $o;
}
my @POOL = qw(web01 web02 api01 api02 db01 db02 mon01 ci01 log01 cache01 mail01 git01 wiki01 build01 vpn01 dns01 mq01 auth01);
'''

# ---------------------------------------------------------------- 1 start 와 resume 가르기
G1 = HEAD + r'''
my @st = shuffle(('running') x (2 + int rand 2), ('paused') x (1 + int rand 2), ('shut off') x (2 + int rand 2));
my @n = (shuffle @POOL)[0 .. $#st];
my %s; @s{@n} = @st;
wf('/srv/vm/list-all.txt', vlist(%s));
wf('/var/tmp/.lab_start', join('', map { "$_\n" } grep { $s{$_} eq 'shut off' } @n));
wf('/var/tmp/.lab_resume', join('', map { "$_\n" } grep { $s{$_} eq 'paused' } @n));
'''


def same_set(f, exp):
    # 빈 줄·줄 끝 공백을 무시하고 정렬해서 비교한다
    return (f'[ -s {exp} ] && [ "$(grep -v "^[[:space:]]*$" {f} | sed "s/[[:space:]]*$//" | sort)" = "$(sort {exp})" ]')


b = SetBuilder(1352, 'virsh 로 VM 수명주기 정리하기: 켤 VM 과 되살릴 VM, 일시 도메인, 자동 시작 링크, undefine 전 디스크, managedsave 이미지',
               '앞 퀴즈에서 본 virsh 의 시작·정지·정의·삭제·자동 시작을 손으로 해 봅니다. virsh 출력 사본과 정의 파일을 읽어 켜야 할 VM 과 되살려야 할 VM 을 가르고, '
               '꺼지면 사라질 일시 도메인을 영구로 만들고, libvirt 처럼 자동 시작 링크를 고치고, VM 을 지우기 전에 함께 지울 디스크를 고르고, 남은 저장 이미지를 정리합니다. '
               '이 실습 장비에는 libvirt 가 없어 실제 서버의 파일과 출력 사본으로 합니다.',
               'linux', '가상화', 48, 0, '🔁',
               [{"title": "virsh 매뉴얼 (list, dominfo, define, undefine, autostart, managedsave)", "url": "https://www.libvirt.org/manpages/virsh.html"},
                {"title": "libvirt: Domain lifecycle", "url": "https://wiki.libvirt.org/VM_lifecycle.html"}], 1352)
b.use_case = '호스트 재부팅·정전 뒤 VM 을 되살리고, 꺼지면 사라질 VM 을 지키고, 자동 시작과 VM 폐기·저장 이미지를 실수 없이 정리할 때 써요.'

# 1
b.nt('정전 뒤 켤 VM 과 다시 돌릴 VM',
     f'호스트 점검을 마친 뒤 `virsh list --all` 결과를 `{V}/list-all.txt` 에 남겼습니다. 이제 VM 을 원래대로 돌리려 합니다.\n\n'
     '- `virsh start` 로 켜야 하는 VM(꺼져 있는 VM)의 이름을 `/tmp/start.txt` 에\n'
     '- 켜져는 있지만 일시 정지돼 있어 `virsh resume` 으로 다시 돌려야 하는 VM 의 이름을 `/tmp/resume.txt` 에\n\n'
     '한 줄에 하나씩 쓰세요. 순서는 상관없습니다.',
     '옵션 없는 `virsh list` 는 실행 중인 VM 만 보여 주고 `--all` 은 꺼진 것까지 보여 줍니다. State 칸의 값과 Id 칸이 `-` 인 줄을 함께 보세요. '
     'State 값 `shut off` 는 가운데 띄어쓰기가 있어 awk 에서는 두 칸으로 나뉩니다.',
     f"cat {V}/list-all.txt\n"
     f"awk '$3==\"shut\" {{print $2}}' {V}/list-all.txt > /tmp/start.txt\n"
     f"awk '$3==\"paused\" {{print $2}}' {V}/list-all.txt > /tmp/resume.txt\n"
     "cat /tmp/start.txt /tmp/resume.txt\n\n"
     "# 꺼진 VM 은 Id 가 '-' 이고 State 가 'shut off' 다. paused 는 QEMU 프로세스와 메모리가 그대로 있는 상태라 start 가 아니라 resume 으로 돌린다\n"
     "# paused 인 VM 에 virsh start 를 하면 이미 실행 중(active)이라는 오류가 난다. 왜 멈췄는지는 virsh domstate VM --reason 으로 먼저 본다",
     pl(G1),
     [chk('/tmp/start.txt 의 목록이 맞다', same_set('/tmp/start.txt', '/var/tmp/.lab_start')),
      chk('/tmp/resume.txt 의 목록이 맞다', same_set('/tmp/resume.txt', '/var/tmp/.lab_resume'))])

# ---------------------------------------------------------------- 2 일시 도메인
G2 = HEAD + r'''
system('mkdir -p /srv/vm/dominfo /srv/vm/dumpxml');
my @n = (shuffle @POOL)[0 .. 4];
my $k = 1 + int rand 2;
my @tr = @n[0 .. $k - 1];
my %tr = map { $_ => 1 } @tr;
my @rest = @n[$k .. $#n];
my %noauto = map { $_ => 1 } (shuffle @rest)[0 .. int rand 2];
my $id = 1 + int rand 4;
for my $v (shuffle @n) {
    my $mem = (1024, 2048, 4096, 8192)[int rand 4] * 1024; my $cpu = (1, 2, 4)[int rand 3]; my $u = uuid();
    wf("/srv/vm/dominfo/$v.txt", sprintf("Id:             %d\nName:           %s\nUUID:           %s\nOS Type:        hvm\nState:          running\n"
        . "CPU(s):         %d\nCPU time:       %.1fs\nMax memory:     %d KiB\nUsed memory:    %d KiB\nPersistent:     %s\nAutostart:      %s\n"
        . "Managed save:   no\nSecurity model: apparmor\nSecurity DOI:   0\nSecurity label: libvirt-%s (enforcing)\n",
        $id, $v, $u, $cpu, 100 + rand 90000, $mem, $mem, $tr{$v} ? 'no' : 'yes', ($tr{$v} || $noauto{$v}) ? 'disable' : 'enable', $u));
    my $x = dom($v, $mem / 1024, $cpu, ['disk', 'qcow2', "/var/lib/libvirt/images/$v.qcow2", 'vda']);
    $x =~ s{<uuid>[^<]*</uuid>}{<uuid>$u</uuid>};
    wf("/srv/vm/dumpxml/$v.xml", $x);
    $id += 1 + int rand 3;
}
wf('/var/tmp/.lab_tr', join('', map { "$_\n" } @tr));
'''

C2 = r'''use strict;
sub slurp { open my $f, '<', $_[0] or exit 1; local $/; <$f> }
my %exp = map { $_ => 1 } grep { length } split /\n/, slurp('/var/tmp/.lab_tr');
my $t = slurp('/tmp/persist.txt'); $t =~ s/\\\n[ \t]*//g;
my @l = grep { !/^\s*(#|$)/ } split /\n/, $t;
exit 1 unless %exp && @l == keys %exp;
my %got;
for (@l) {
    my @w = split ' '; s/^['"]|['"]$//g for @w;
    shift @w if @w && $w[0] eq 'sudo';
    exit 1 unless @w && shift(@w) eq 'virsh';
    if (@w && $w[0] =~ /^(-c|--connect)$/) { splice @w, 0, 2 } elsif (@w && $w[0] =~ /^--connect=/) { shift @w }
    exit 1 unless @w && shift(@w) eq 'define';
    @w = grep { !/^--(validate|file)$/ } @w;
    exit 1 unless @w == 1 && $w[0] =~ m{^/srv/vm/dumpxml/([^/]+)\.xml$} && $exp{$1};
    $got{$1} = 1;
}
exit(keys %got == keys %exp ? 0 : 1);
'''

b.nt('꺼지면 사라질 VM 을 영구로 남기기',
     f'실행 중인 VM 들의 `virsh dominfo` 결과가 `{V}/dominfo/<VM이름>.txt` 에, `virsh dumpxml` 로 받아 둔 정의가 `{V}/dumpxml/<VM이름>.xml` 에 있습니다. '
     '이 중에는 `virsh create` 로 띄웠거나 실행 중에 `undefine` 되어 **정의가 남지 않은(일시, transient) VM** 이 있습니다. 이런 VM 은 종료하면 목록에서 아예 사라집니다.\n\n'
     '1. 일시 VM 의 이름을 한 줄에 하나씩 `/tmp/transient.txt` 에 쓰세요.\n'
     f'2. 그 VM 들을 영구로 등록하는 `virsh` 명령을 VM 하나에 한 줄씩 `/tmp/persist.txt` 에 적으세요. 받아 둔 `{V}/dumpxml/` 의 파일을 씁니다. '
     '(이 장비에는 libvirt 가 없어 실행하지 않습니다.)',
     'dominfo 에는 정의가 남는지와 자동 시작 여부를 알려 주는 줄이 따로 있습니다. 자동 시작이 꺼진 것과 정의가 없는 것은 다릅니다. '
     '정의를 등록만 하고 시작하지 않는 하위 명령은 앞 퀴즈에서 봤습니다. 실행 중인 VM 에 쓰면 지금 VM 은 그대로 두고 정의만 남깁니다.',
     f"grep -H '^Persistent\\|^Autostart' {V}/dominfo/*.txt\n"
     f"grep -l '^Persistent: *no' {V}/dominfo/*.txt | sed 's|.*/||; s|\\.txt$||' > /tmp/transient.txt\n"
     f"for n in $(cat /tmp/transient.txt); do echo \"virsh define {V}/dumpxml/$n.xml\"; done > /tmp/persist.txt\n"
     "cat /tmp/transient.txt /tmp/persist.txt\n\n"
     "# 실행 중인 일시 VM 에 같은 이름·UUID 의 XML 로 define 하면 지금 돌아가는 VM 은 그대로이고 정의가 생긴다(dominfo 의 Persistent 가 yes 로 바뀐다)\n"
     "# Autostart: disable 은 정의는 남지만 호스트가 켜질 때 저절로 켜지지 않는다는 뜻이라 별개다. 일시 VM 은 autostart 를 켤 수도 없다\n"
     "# 실제 서버에서는 virsh dumpxml VM > VM.xml 로 받은 뒤 define 한다",
     pl(G2),
     [chk('/tmp/transient.txt 의 목록이 맞다', same_set('/tmp/transient.txt', '/var/tmp/.lab_tr')),
      chk('/tmp/persist.txt 가 그 VM 들을 받아 둔 XML 로 등록하는 명령이다', pl(C2))])

# ---------------------------------------------------------------- 3 자동 시작 링크
G3 = HEAD + r'''
my $Q = '/etc/libvirt/qemu';
system("mkdir -p $Q; rm -rf $Q/*.xml $Q/autostart; mkdir -p $Q/autostart");
my @prod = (shuffle qw(prod-web prod-db prod-mq prod-api prod-cache prod-auth))[0 .. 2];
my @oth = (shuffle qw(test-web test-db dev-ci dev-api stage-mq stage-web))[0 .. 2];
wf("$Q/$_.xml", dom($_, 2048, 2, ['disk', 'qcow2', "/var/lib/libvirt/images/$_.qcow2", 'vda'])) for @prod, @oth;
my @p = shuffle @prod; my @o = shuffle @oth;
my @on = ($o[0], (grep { rand() < 0.5 } @o[1, 2]), @p[1, 2]);   # p[0] 은 꺼져 있고 o[0] 은 켜져 있다
@on = grep { $_ ne $p[2] || rand() < 0.6 } @on;
symlink("$Q/$_.xml", "$Q/autostart/$_.xml") for @on;
wf('/srv/vm/autostart-policy.txt', "# 자동 시작 규칙 (호스트가 켜질 때)\n- prod- 로 시작하는 VM: 자동 시작한다\n- 그 밖의 VM(test-, dev-, stage-): 자동 시작하지 않는다. 필요할 때 손으로 켠다\n");
wf('/var/tmp/.lab_on', join('', map { "$_\n" } @prod));
wf('/var/tmp/.lab_off', join('', map { "$_\n" } @oth));
system("cd $Q && md5sum *.xml > /var/tmp/.lab_md5");
'''

b.nt('자동 시작을 libvirt 처럼 켜고 끄기',
     f'`virsh autostart VM` 은 `{Q}/autostart/VM.xml` 에 그 VM 의 정의 파일(`{Q}/VM.xml`)을 가리키는 **심볼릭 링크**를 만들고, '
     '`virsh autostart --disable VM` 은 그 링크를 지웁니다. libvirt 는 호스트가 켜질 때 이 링크가 있는 VM 만 저절로 켭니다.\n\n'
     f'이 호스트의 VM 정의는 `{Q}/*.xml` 에 있고, 자동 시작 규칙은 `{V}/autostart-policy.txt` 에 있습니다. 이 장비에는 virsh 가 없으니 '
     f'`{Q}/autostart/` 의 링크를 직접 만들고 지워서 규칙에 맞추세요. VM 정의 파일은 지우거나 고치지 않습니다.',
     '`ls -l` 로 보면 링크가 어디를 가리키는지(`->`) 보입니다. 링크는 `ln -s 대상 링크이름` 으로 만들고(예: `ln -s /etc/hosts /tmp/h`), '
     '링크만 지울 때는 `rm 링크이름` 을 씁니다. 정의 파일을 복사해 넣으면 링크가 아닙니다.',
     f"cat {V}/autostart-policy.txt\nls -l {Q}/ {Q}/autostart/\n"
     f"cd {Q}\n"
     "for f in prod-*.xml; do [ -L autostart/$f ] || ln -s /etc/libvirt/qemu/$f autostart/$f; done\n"
     "for l in autostart/*.xml; do case ${l#autostart/} in prod-*) ;; *) rm -f $l ;; esac; done\n"
     "ls -l autostart/\n\n"
     "# 실제 서버에서는 virsh autostart prod-xx / virsh autostart --disable test-xx 로 한다. virsh dominfo 의 Autostart 줄이 enable/disable 로 바뀐다\n"
     "# libvirt 가 떠 있을 때 손으로 링크를 바꾸면 libvirt 가 정의를 다시 읽기 전까지 dominfo 에 반영되지 않을 수 있다. 그래서 운영에서는 virsh 를 쓴다\n"
     "# autostart 는 호스트가 켜질 때만 동작한다. 지금 꺼져 있는 VM 을 켜 주지는 않는다",
     pl(G3),
     [chk('자동 시작해야 할 VM 마다 정의 파일을 가리키는 링크가 있다',
          f'[ -s /var/tmp/.lab_on ] && for n in $(cat /var/tmp/.lab_on); do [ -L {Q}/autostart/$n.xml ] && [ "$(readlink -f {Q}/autostart/$n.xml)" = "{Q}/$n.xml" ] || exit 1; done'),
      chk('자동 시작하지 않을 VM 의 링크가 없다',
          f'[ -s /var/tmp/.lab_off ] && for n in $(cat /var/tmp/.lab_off); do [ ! -e {Q}/autostart/$n.xml ] && [ ! -L {Q}/autostart/$n.xml ] || exit 1; done'),
      chk('VM 정의 파일은 그대로다', f'cd {Q} && md5sum -c --quiet /var/tmp/.lab_md5 >/dev/null 2>&1 && [ "$(ls {Q}/*.xml | wc -l)" = 6 ]')])

# ---------------------------------------------------------------- 4 undefine 전에 지울 디스크 고르기
G4 = HEAD + r'''
system('mkdir -p /srv/vm/retire');
my $I = '/var/lib/libvirt/images';
my $vm = (shuffle qw(old-crm old-erp legacy-web old-mail legacy-db old-wiki))[0];
my @own = ("$I/$vm.qcow2", (shuffle "$I/$vm-data.raw", "$I/$vm-logs.qcow2", "$I/$vm-swap.raw")[0 .. int rand 2]);
my $shared = "$I/" . (shuffle qw(shared-quorum.raw cluster-fence.raw shared-config.raw))[0];
my @d = map { [$_, 0] } @own;
splice @d, 1 + int rand @own, 0, [$shared, 1];
my @dk; my $i = 0; my %tgt;
for (@d) {
    my ($p, $sh) = @$_; my $t = 'vd' . chr(97 + $i++);
    push @dk, ['disk', ($p =~ /raw$/ ? 'raw' : 'qcow2'), $p, $t, $sh];
    $tgt{$t} = $p unless $sh;
}
push @dk, ['cdrom', 'raw', "$I/iso/ubuntu-22.04.5-live-server-amd64.iso", 'sda'];
wf("/srv/vm/retire/$vm.xml", dom($vm, 4096, 2, @dk));
wf('/srv/vm/retire/ticket.txt', "폐기할 VM: $vm (이미 꺼 둠, 정의: /srv/vm/retire/$vm.xml)\n"
    . "- 이 VM 만 쓰던 디스크 파일은 정의와 함께 지운다\n- 다른 VM 과 함께 쓰는 디스크와 설치 ISO 는 남긴다\n");
wf('/var/tmp/.lab_vm', "$vm\n");
wf('/var/tmp/.lab_del', join('', map { "$_\n" } @own));
wf('/var/tmp/.lab_tgt', join('', map { "$_ $tgt{$_}\n" } sort keys %tgt));
'''

C4 = r'''use strict;
sub slurp { open my $f, '<', $_[0] or exit 1; local $/; <$f> }
my ($vm) = split /\n/, slurp('/var/tmp/.lab_vm');
my %tgt = map { split ' ' } grep { length } split /\n/, slurp('/var/tmp/.lab_tgt');
my %exp = map { $_ => 1 } values %tgt;
my $t = slurp('/tmp/undefine.txt'); $t =~ s/\\\n[ \t]*//g;
my @l = grep { !/^\s*(#|$)/ } split /\n/, $t;
exit 1 unless @l == 1;
my @w = split ' ', $l[0]; s/^['"]|['"]$//g for @w;
shift @w if @w && $w[0] eq 'sudo';
exit 1 unless @w && shift(@w) eq 'virsh';
if (@w && $w[0] =~ /^(-c|--connect)$/) { splice @w, 0, 2 } elsif (@w && $w[0] =~ /^--connect=/) { shift @w }
exit 1 unless @w && shift(@w) eq 'undefine';
my ($dom, @st);
while (@w) {
    my $a = shift @w;
    if ($a eq '--storage') { push @st, split /,/, (shift(@w) // '') }
    elsif ($a =~ /^--storage=(.*)$/) { push @st, split /,/, $1 }
    elsif ($a eq '--domain') { $dom = shift @w }
    elsif ($a =~ /^--remove-all-storage/) { exit 1 }
    elsif ($a =~ /^-/) { }
    else { exit 1 if defined $dom; $dom = $a }
}
exit 1 unless defined $dom && $dom eq $vm && @st;
my %got;
for (@st) { s/^['"]|['"]$//g; next unless length; my $p = $tgt{$_} // $_; exit 1 unless $exp{$p}; $got{$p} = 1 }
exit(keys %got == keys %exp ? 0 : 1);
'''

b.nt('VM 을 지우기 전에 함께 지울 디스크 고르기',
     f'`{V}/retire/ticket.txt` 의 VM 을 폐기합니다. 앞 퀴즈에서 본 것처럼 `virsh undefine VM` 만 하면 정의만 지워지고 디스크 파일은 남습니다. '
     '`--remove-all-storage` 는 libvirt 가 저장 볼륨으로 아는 그 VM 의 디스크를 모두 지우고, `--storage vda,vdb` 처럼 주면 적은 것만 지웁니다(target 이름이나 파일 경로를 쉼표로 잇습니다).\n\n'
     f'1. 정의 `{V}/retire/<VM>.xml` 을 보고, 티켓대로 **지울 디스크 파일의 경로**를 한 줄에 하나씩 `/tmp/cleanup.txt` 에 쓰세요.\n'
     '2. 정의와 그 파일들만 함께 지우는 `virsh undefine` 명령 한 줄을 `/tmp/undefine.txt` 에 적으세요. (이 장비에는 libvirt 가 없어 실행하지 않습니다.)',
     '각 `<disk>` 의 `device` 속성, `<source file>`, `<target dev>` 를 짝지어 보고, 함께 쓰는 디스크에 붙는 표시가 있는지 봅니다. '
     '`--remove-all-storage` 를 쓰면 지우면 안 되는 것까지 지울 수 있습니다.',
     f"cd {V}/retire; cat ticket.txt\n"
     "x=$(ls *.xml); grep -n \"<disk\\|source file\\|target dev\\|shareable\" $x\n"
     "awk -F\"'\" '/<disk /{d=$4; s=0} /<source file/{p=$2} /<target dev/{t=$2} /<shareable/{s=1} /<\\/disk>/{if(d==\"disk\" && !s){print p > \"/tmp/cleanup.txt\"; l=l (l?\",\":\"\") t}} END{print l > \"/tmp/tgts\"}' $x\n"
     "echo \"virsh undefine ${x%.xml} --storage $(cat /tmp/tgts)\" > /tmp/undefine.txt\n"
     "cat /tmp/cleanup.txt /tmp/undefine.txt\n\n"
     "# <shareable/> 디스크는 다른 VM 도 쓰고 있다. 지우면 그 VM 이 망가진다. 설치 ISO 도 여러 VM 이 함께 쓰는 미디어라 남긴다\n"
     "# --storage 에는 target(vda) 이나 경로를 쓸 수 있다. 꺼진 VM 이어야 하고, 지운 디스크는 되살릴 수 없으니 먼저 백업 여부를 확인한다\n"
     "# UEFI VM 이면 --nvram 도 함께 줘야 정의가 지워진다",
     pl(G4),
     [chk('/tmp/cleanup.txt 의 목록이 맞다', same_set('/tmp/cleanup.txt', '/var/tmp/.lab_del')),
      chk('/tmp/undefine.txt 가 그 VM 과 그 디스크만 지우는 명령 한 줄이다', pl(C4))])

# ---------------------------------------------------------------- 5 managedsave 이미지
G5 = HEAD + r'''
my $S = '/var/lib/libvirt/qemu/save';
system("rm -rf $S; mkdir -p $S");
my @st = shuffle(('running') x (2 + int rand 2), ('shut off') x (3 + int rand 2));
my @all = shuffle @POOL;
my @n = @all[0 .. $#st];
my @gone = @all[$#st + 1 .. $#st + 1 + int rand 2];
my %s; @s{@n} = @st;
wf('/srv/vm/list-all.txt', vlist(%s));
my @off = shuffle grep { $s{$_} eq 'shut off' } @n;
my @saved = @off[0 .. int rand 2];
for (@saved, @gone) { open my $f, '>', "$S/$_.save" or die; truncate $f, (1 + int rand 8) * 256 * 1024 * 1024; close $f }
wf('/var/tmp/.lab_saved', join('', map { "$_\n" } @saved));
wf('/var/tmp/.lab_keep', join('', map { "$S/$_.save\n" } @saved));
wf('/var/tmp/.lab_stale', join('', map { "$S/$_.save\n" } @gone));
'''

b.nt('남아 있는 managedsave 이미지 정리하기',
     '`virsh managedsave VM` 은 실행 중인 VM 의 메모리 상태를 `/var/lib/libvirt/qemu/save/VM.save` 에 저장하고 VM 을 끕니다. '
     '그 VM 을 다음에 `virsh start` 하면 새로 부팅하지 않고 저장된 상태에서 이어서 시작하며, 그때 저장 파일은 지워집니다.\n\n'
     f'`{V}/list-all.txt` 는 지금의 `virsh list --all` 결과이고, 저장 파일은 `/var/lib/libvirt/qemu/save/` 에 있습니다.\n\n'
     '1. 다음에 켜면 **저장된 상태에서 이어서 시작할 VM** 의 이름을 한 줄에 하나씩 `/tmp/saved.txt` 에 쓰세요.\n'
     '2. 저장 파일 가운데 **이 호스트에 더는 정의가 없는 VM**(목록에 없는 VM)의 것은 쓸 곳이 없으니 지우세요. 정의가 있는 VM 의 저장 파일은 남깁니다.',
     '저장 파일 이름에서 `.save` 를 뗀 것이 VM 이름입니다. 그 이름이 목록의 Name 칸에 있는지 하나씩 맞춰 봅니다. '
     '저장된 VM 도 목록에서는 꺼진 VM 처럼 보입니다.',
     "cat /srv/vm/list-all.txt; ls -lh /var/lib/libvirt/qemu/save/\n"
     "cd /var/lib/libvirt/qemu/save\n"
     "for f in *.save; do n=${f%.save}; if awk -v n=$n '$2==n {f=1} END {exit !f}' /srv/vm/list-all.txt; then echo $n; else rm -f $f; fi; done > /tmp/saved.txt\n"
     "cat /tmp/saved.txt; ls /var/lib/libvirt/qemu/save/\n\n"
     "# 실제 서버에서는 virsh list --all --managed-save 로 보면 이런 VM 의 State 가 saved 로 나오고, virsh dominfo 의 Managed save 줄이 yes 다\n"
     "# 저장된 상태를 버리고 새로 부팅하려면 virsh managedsave-remove VM 을 쓴다. QEMU 를 크게 올린 뒤에는 옛 저장 상태가 안 맞아 시작이 실패할 수 있어 미리 정리한다\n"
     "# virsh undefine 은 저장 이미지가 있는 VM 이면 --managed-save 를 줘야 정의를 지우고, 그때 이미지도 함께 지운다. 정의 파일을 손으로 지우면 이렇게 주인 없는 저장 파일이 남는다",
     pl(G5),
     [chk('/tmp/saved.txt 의 목록이 맞다', same_set('/tmp/saved.txt', '/var/tmp/.lab_saved')),
      chk('정의가 없는 VM 의 저장 파일이 지워졌다', '[ -s /var/tmp/.lab_stale ] && for p in $(cat /var/tmp/.lab_stale); do [ ! -e $p ] || exit 1; done'),
      chk('정의가 있는 VM 의 저장 파일은 남아 있다', '[ -s /var/tmp/.lab_keep ] && for p in $(cat /var/tmp/.lab_keep); do [ -f $p ] || exit 1; done')])

b.choice('managedsave 이미지가 있는 VM 을 켜면',
         '`virsh managedsave db01` 로 꺼 둔 VM 에 `virsh start db01` 을 했습니다. 어떻게 될까요?',
         '저장 파일에 무엇이 들어 있었는지 떠올려 보세요.',
         ['저장해 둔 메모리 상태에서 이어서 돌아가고 저장 파일은 지워진다', '저장 파일은 그대로 두고 게스트 OS 가 처음부터 새로 부팅한다',
          '저장 파일이 있으면 start 가 거부되고 resume 만 쓸 수 있다', '저장 파일을 디스크에 합친 뒤 새로 부팅하므로 시간이 오래 걸린다'], 0,
         'managedsave 는 메모리 상태를 libvirt 가 관리하는 위치에 저장하고 VM 을 끕니다. 다음 start 는 그 상태를 읽어 이어서 실행하고 저장 파일을 지웁니다. '
         '새로 부팅하려면 먼저 managedsave-remove 로 저장 상태를 버립니다. resume 은 일시 정지(paused)한 VM 에 쓰는 명령입니다.')

b.fill('정의와 함께 모든 디스크 지우기',
       'VM `tmp01` 을 지우면서 그 VM 이 쓰는 저장 볼륨도 **모두** 함께 지우려 합니다. 빈칸을 고르세요.',
       '저장소를 하나하나 적지 않고 전부 지우는 옵션입니다.',
       'virsh undefine tmp01 {0}',
       ['--remove-all-storage', '--storage', '--managed-save', '--nvram'], [0],
       '`--remove-all-storage` 는 libvirt 가 저장 볼륨으로 아는 그 VM 의 디스크를 모두 지웁니다. `--storage` 는 뒤에 지울 target·경로 목록을 줘야 하고, `--managed-save` 는 저장 상태를, '
       '`--nvram` 은 UEFI 변수 파일을 함께 지웁니다. 다른 VM 과 함께 쓰는 디스크가 있으면 `--remove-all-storage` 대신 `--storage` 로 골라 지웁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''cat /srv/vm/autostart-policy.txt
cd /etc/libvirt/qemu
ls -l . autostart

# prod- 인데 autostart 에 없는 VM 은 링크를 만든다
ln -s /etc/libvirt/qemu/prod-auth.xml autostart/
ln -s /etc/libvirt/qemu/prod-mq.xml autostart/

# prod- 가 아닌데 autostart 에 있는 VM 은 링크만 지운다
rm autostart/test-db.xml
rm autostart/test-web.xml
ls -l autostart

# 실제 서버에서는 virsh autostart prod-xx / virsh autostart --disable test-xx 로 한다. virsh dominfo 의 Autostart 줄이 enable/disable 로 바뀐다
# libvirt 가 떠 있을 때 손으로 링크를 바꾸면 libvirt 가 정의를 다시 읽기 전까지 dominfo 에 반영되지 않을 수 있다. 그래서 운영에서는 virsh 를 쓴다
# autostart 는 호스트가 켜질 때만 동작한다. 지금 꺼져 있는 VM 을 켜 주지는 않는다''',
    4: EX + '''cd /srv/vm/retire
cat ticket.txt
grep -n -e '<disk' -e 'source file' -e 'target dev' -e shareable legacy-db.xml

# device='disk' 이면서 <shareable/> 이 없는 디스크만 적는다
cat > /tmp/cleanup.txt <<'EOF'
/var/lib/libvirt/images/legacy-db.qcow2
/var/lib/libvirt/images/legacy-db-logs.qcow2
/var/lib/libvirt/images/legacy-db-swap.raw
EOF

# --storage 에는 그 디스크들의 target 이름을 쉼표로 잇는다
cat > /tmp/undefine.txt <<'EOF'
virsh undefine legacy-db --storage vda,vdb,vdc
EOF

# <shareable/> 디스크는 다른 VM 도 쓰고 있다. 지우면 그 VM 이 망가진다. 설치 ISO 도 여러 VM 이 함께 쓰는 미디어라 남긴다
# --storage 에는 target(vda) 이나 경로를 쓸 수 있다. 꺼진 VM 이어야 하고, 지운 디스크는 되살릴 수 없으니 먼저 백업 여부를 확인한다
# UEFI VM 이면 --nvram 도 함께 줘야 정의가 지워진다''',
    5: EX + '''cat /srv/vm/list-all.txt
cd /var/lib/libvirt/qemu/save
ls -lh

# 저장 파일이 있고 목록에도 있는 VM
cat > /tmp/saved.txt <<'EOF'
web01
EOF

# 목록에 없는 VM 의 저장 파일은 지운다
rm git01.save mail01.save
ls

# 실제 서버에서는 virsh list --all --managed-save 로 보면 이런 VM 의 State 가 saved 로 나오고, virsh dominfo 의 Managed save 줄이 yes 다
# 저장된 상태를 버리고 새로 부팅하려면 virsh managedsave-remove VM 을 쓴다. QEMU 를 크게 올린 뒤에는 옛 저장 상태가 안 맞아 시작이 실패할 수 있어 미리 정리한다
# virsh undefine 은 저장 이미지가 있는 VM 이면 --managed-save 를 줘야 정의를 지우고, 그때 이미지도 함께 지운다. 정의 파일을 손으로 지우면 이렇게 주인 없는 저장 파일이 남는다''',
})

if __name__ == '__main__':
    preview(b)
