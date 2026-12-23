import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1383: 가상화 단원 48(가상화 기초) 쉬운 실습 — 퀴즈 394(VM 상태 보존: 저장·스냅샷·체크포인트·백업과 백킹 체인) 바로 뒤에 둔다.
#   실습 5개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 가상화는 실습 비율(문제 기준) 37.1% 로 다른 비공개 분야보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 394 는 백업(virDomainBackupBegin)·체크포인트·save·스냅샷이 잡는 것(메모리 유무)·
#   일관된 디스크 백업 순서를 퀴즈로만 다룬다.
# 주제: 1) backup-begin 에 줄 백업 XML(<domainbackup>) 쓰기 — 뺄 디스크는 backup='no', 2) 증분 백업 XML 과 새 체크포인트 XML(<domaincheckpoint>) 쓰기 —
#   기준은 마지막으로 "쓸 수 있는" 백업의 체크포인트, 3) virsh save 파일 머리말(LibvirtQemudSave/LibvirtQemudPart)과 안에 든 정의를 읽어 주인과
#   되살릴 수 없는 파일 가리기, 4) 스냅샷 메타데이터의 state·memory 로 "그때 상태로 이어지는 것" 과 "전원이 끊긴 것과 같은 것" 가리기,
#   5) 디스크만 외부 스냅샷을 건 뒤 백업으로 복사할 파일 고르기(진짜 qemu-img 체인).
# 겹침 점검: 가상화 분야 전체 실습 제목 + new_sets·migrations 를 domainbackup·domaincheckpoint·backup-begin·checkpoint-list·"<incremental"·
#   LibvirtQemudSave·save-image·"state>disk-snapshot"·"memory snapshot"·"snapshot/"·"--disk-only"·blockcommit·"체크포인트"·"백업 XML" 로 grep 했다.
#   1108:4·1279:2 는 qemu-img bitmap 달기·떼기와 비트맵 상태로 증분/전체 정하기(qemu-img 쪽), 여기서는 libvirt 가 받는 백업·체크포인트 XML 만 쓴다.
#   1352:5 는 managedsave 파일이 있는지로 이어서 켤 VM 고르기(파일 이름만), 여기서는 save 파일 안의 머리말과 정의를 읽는다.
#   1132:2 는 꺼진 VM 에 외부 스냅샷을 손으로 만들기, 1036 은 체인 읽기·commit, 604:1 은 qemu-img snapshot -l 읽기라, 여기서는 "백업으로 무엇을 복사하나"
#   (실행 중 오버레이를 뺀 아래 파일 전부)와 libvirt 스냅샷 메타데이터의 state·memory 만 본다. 1144:3 은 --quiesce 가능한 VM(에이전트) 이라 다루지 않는다.
# 샌드박스 linux(etude-linux): libvirt·virsh 가 없다. qemu-img 6.2 는 있다. XML 은 일반 파일로 쓰고 채점은 perl 정규식으로 구조를 본다(xmllint·python3 쓰지 않음).
# 기대값은 /var/tmp/.lab_* 에 남긴다(위협 모델 안). 이름·날짜·디스크 수는 매번 바꾼다.

V = '/srv/vm'


def pl(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | perl -"


def same(f, e):
    # 빈 줄·줄 끝 공백을 무시하고, 칸 사이 공백을 하나로 맞춘 뒤 정렬해서 비교한다
    return (f'[ -s {e} ] && [ "$(grep -v "^[[:space:]]*$" {f} | sed "s/[[:space:]][[:space:]]*/ /g; s/^ //; s/ $//" | sort)" = "$(sort {e})" ]')


HEAD = r'''use strict; use warnings; use List::Util qw(shuffle); umask 022;
system('rm -rf /srv/vm /var/tmp/.lab_* /tmp/*.txt /tmp/*.xml /tmp/*.j; mkdir -p /srv/vm');
sub wf { my ($p, $t) = @_; open my $f, '>', $p or die "$p: $!"; print $f $t; close $f }
sub hx { my $n = shift; join '', map { sprintf '%x', int rand 16 } 1 .. $n }
sub uuid { join '-', hx(8), hx(4), '4' . hx(3), (qw(8 9 a b))[int rand 4] . hx(3), hx(12) }
sub mac { sprintf '52:54:00:%02x:%02x:%02x', map { int rand 256 } 1 .. 3 }
my @POOL = qw(web01 web02 api01 api02 db01 db02 mon01 ci01 log01 cache01 mail01 git01 wiki01 build01 vpn01 dns01 mq01 auth01);
# 디스크: [device, 형식, 경로, target]
sub dom {
    my ($n, @d) = @_;
    my $x = "<domain type='kvm'>\n  <name>$n</name>\n  <uuid>" . uuid() . "</uuid>\n  <memory unit='KiB'>4194304</memory>\n"
          . "  <vcpu placement='static'>2</vcpu>\n  <os>\n    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>\n  </os>\n"
          . "  <devices>\n    <emulator>/usr/bin/qemu-system-x86_64</emulator>\n";
    for my $k (@d) {
        my ($dev, $fmt, $p, $t) = @$k;
        $x .= "    <disk type='file' device='$dev'>\n      <driver name='qemu' type='$fmt'/>\n      <source file='$p'/>\n"
            . "      <target dev='$t' bus='" . ($dev eq 'cdrom' ? 'sata' : 'virtio') . "'/>\n" . ($dev eq 'cdrom' ? "      <readonly/>\n" : '') . "    </disk>\n";
    }
    $x . "    <interface type='network'>\n      <mac address='" . mac() . "'/>\n      <source network='default'/>\n      <model type='virtio'/>\n"
       . "    </interface>\n  </devices>\n</domain>\n";
}
'''

# 학습자가 쓴 XML 에서 <disk> 요소를 읽는 perl 조각 (채점 공용). 자기 닫힘·본문 있는 꼴 모두, 따옴표 둘 다 받는다
XMLP = r'''
sub slurp { open my $f, '<', $_[0] or exit 1; local $/; <$f> }
sub attrs { my %a; my $s = shift; while ($s =~ /([\w:-]+)\s*=\s*(['"])(.*?)\2/gs) { $a{$1} = $3 } \%a }
sub disks {
    my ($x) = @_; my %d;
    while ($x =~ m{<disk\b([^>]*?)(?:/>|>(.*?)</disk\s*>)}gs) {
        my ($a, $body) = (attrs($1), $2 // '');
        exit 1 unless defined $a->{name} && !$d{$a->{name}};
        my %c;
        while ($body =~ m{<(\w+)\b([^>]*?)/?>}gs) { $c{$1} = attrs($2) }
        $d{$a->{name}} = [$a, \%c];
    }
    \%d;
}
'''

b = SetBuilder(1383, 'VM 상태 보존 손연습: 백업 XML 쓰기, 증분 백업과 새 체크포인트, save 파일 속 정의 읽기, 메모리를 담은 스냅샷 가리기, 디스크 스냅샷 뒤 복사할 파일',
               '앞 퀴즈에서 본 libvirt 백업·체크포인트·save·스냅샷을 손으로 다룹니다. `virsh backup-begin` 에 줄 백업 XML 과 체크포인트 XML 을 직접 쓰고, '
               'save 파일 안에 든 정의를 읽어 되살릴 수 있는지 가리고, 스냅샷이 메모리까지 담았는지 보고, 디스크만 스냅샷을 건 뒤 백업으로 복사할 파일을 진짜 qemu-img 로 고릅니다. '
               '이 실습 장비에는 libvirt 가 없어 실제 서버의 파일 꼴과 출력 사본으로 합니다.',
               'linux', '가상화', 48, 0, '💾',
               [{"title": "libvirt: Backup XML format", "url": "https://libvirt.org/formatbackup.html"},
                {"title": "libvirt: Checkpoint XML format", "url": "https://libvirt.org/formatcheckpoint.html"},
                {"title": "libvirt: Snapshot XML format", "url": "https://libvirt.org/formatsnapshot.html"},
                {"title": "libvirt: Domain state capture using Libvirt", "url": "https://libvirt.org/kbase/domainstatecapture.html"}], 1383)
b.use_case = 'VM 을 끄지 않고 백업·증분 백업을 걸 때, 저장해 둔 VM 상태를 되살리기 전에, 스냅샷으로 되돌릴지 고를 때 무엇이 담겨 있는지 정확히 알고 다룰 수 있어요.'

# ---------------------------------------------------------------- 1 백업 XML
G1 = HEAD + r'''
my $n = (shuffle @POOL)[0]; my $I = '/var/lib/libvirt/images';
my @extra = (shuffle ['qcow2', "$I/$n-data.qcow2", 'data'], ['raw', "$I/$n-logs.raw", 'logs'])[0 .. int rand 2];
my @d = (['qcow2', "$I/$n.qcow2", 'os'], @extra, ['qcow2', "$I/$n-scratch.qcow2", 'scratch']);
@d = ($d[0], shuffle @d[1 .. $#d]);
my $i = 0; my (@dk, @yes, $no);
for (@d) { my $t = 'vd' . chr(97 + $i++); push @dk, ['disk', $_->[0], $_->[1], $t]; if ($_->[2] eq 'scratch') { $no = $t } else { push @yes, $t } }
push @dk, ['cdrom', 'raw', "$I/iso/ubuntu-22.04.5-live-server-amd64.iso", 'sda'];
system('mkdir -p /srv/vm/qemu');
wf("/srv/vm/qemu/$n.xml", dom($n, @dk));
wf('/srv/vm/ticket.txt', "대상 VM: $n (실행 중, 끄지 않고 백업)\n- 임시 작업 공간 디스크($I/$n-scratch.qcow2)는 백업하지 않는다\n"
    . "- 나머지 디스크(설치 ISO 제외)는 /backup/$n/<target 이름>.qcow2 에 qcow2 형식으로 받는다 (예: /backup/$n/vda.qcow2)\n");
wf('/var/tmp/.lab_b1', "$n\n" . join(' ', @yes) . "\n$no\n");
'''

C1 = XMLP + r'''
my ($n, $yes, $no) = split /\n/, slurp('/var/tmp/.lab_b1');
my $x = slurp('/tmp/backup.xml');
$x =~ s/<!--.*?-->//gs;
exit 1 unless $x =~ m{^\s*(<\?xml[^>]*>\s*)?<domainbackup\b([^>]*)>(.*)</domainbackup>\s*$}s;
my ($ra, $body) = (attrs($2), $3);
exit 1 if defined $ra->{mode} && $ra->{mode} ne 'push';
exit 1 if $body =~ /<incremental/;
exit 1 unless $body =~ m{<disks>.*</disks>}s;
my $d = disks($body);
for my $t (split ' ', $yes) {
    my $e = $d->{$t} or exit 1; my ($a, $c) = @$e;
    exit 1 if defined $a->{backup} && $a->{backup} ne 'yes';
    exit 1 if defined $a->{type} && $a->{type} ne 'file';
    exit 1 unless $c->{target} && ($c->{target}{file} // '') eq "/backup/$n/$t.qcow2";
    exit 1 unless $c->{driver} && ($c->{driver}{type} // '') eq 'qcow2';
}
my $e = $d->{$no} or exit 1;
exit 1 unless ($e->[0]{backup} // '') eq 'no';
for (keys %$d) { next if $_ eq $no || $_ eq 'sda' || index(" $yes ", " $_ ") >= 0; exit 1 }
exit 1 if $d->{sda} && ($d->{sda}[0]{backup} // 'yes') ne 'no';
exit 0;
'''

b.nt('VM 을 끄지 않고 백업할 백업 XML 쓰기',
     '`virsh backup-begin VM 백업.xml` 은 실행 중인 VM 의 디스크를 **시작한 순간의 상태**로 받아 냅니다(push 모드). 무엇을 어디에 받을지는 백업 XML 로 정합니다.\n\n'
     '```xml\n<domainbackup mode=\'push\'>\n  <disks>\n    <disk name=\'vda\' backup=\'yes\' type=\'file\'>\n      <target file=\'/backup/x/vda.qcow2\'/>\n'
     '      <driver type=\'qcow2\'/>\n    </disk>\n    <disk name=\'vdb\' backup=\'no\'/>\n  </disks>\n</domainbackup>\n```\n\n'
     f'`{V}/ticket.txt` 의 요청과 VM 정의 `{V}/qemu/<VM>.xml` 을 보고 이 VM 의 백업 XML 을 `/tmp/backup.xml` 에 쓰세요. `name` 에는 정의의 `<target dev>` 값을 씁니다. '
     '뺄 디스크는 `backup=\'no\'` 로 적어 둡니다. (이 장비에는 libvirt 가 없어 실행하지 않습니다.)',
     '정의에서 `<disk>` 마다 `device`, `<source file>`, `<target dev>` 를 짝지어 봅니다. CD-ROM 은 백업 대상이 아니니 적지 않거나 `backup=\'no\'` 로 둡니다.',
     f"cat {V}/ticket.txt; x=$(ls {V}/qemu/*.xml); n=$(basename $x .xml)\n"
     "grep -n \"<disk\\|source file\\|target dev\" $x\n"
     "{ echo \"<domainbackup mode='push'>\"; echo '  <disks>'\n"
     "  awk -F\"'\" -v n=$n '/<disk /{d=$4} /<source file/{p=$2} /<target dev/{t=$2} /<\\/disk>/{ if (d!=\"disk\") next;\n"
     "    if (p ~ /-scratch\\./) printf \"    <disk name=\\x27%s\\x27 backup=\\x27no\\x27/>\\n\", t;\n"
     "    else printf \"    <disk name=\\x27%s\\x27 backup=\\x27yes\\x27 type=\\x27file\\x27>\\n      <target file=\\x27/backup/%s/%s.qcow2\\x27/>\\n      <driver type=\\x27qcow2\\x27/>\\n    </disk>\\n\", t, n, t }' $x\n"
     "  echo '  </disks>'; echo '</domainbackup>'; } > /tmp/backup.xml\n"
     "cat /tmp/backup.xml\n\n"
     "# 실제 서버: virsh backup-begin VM /tmp/backup.xml 로 시작하고 virsh domjobinfo VM 으로 진행을 본다. 끝나면 /backup/VM/ 에 디스크별 파일이 생긴다\n"
     "# 백업은 시작한 순간의 디스크 상태를 담는다. 그 뒤 게스트가 쓴 것은 들어가지 않는다(다음 백업 몫)\n"
     "# 메모리 상태는 담지 않는다. 그래서 되살리면 전원이 끊겼다 켜진 것과 같다. 일관성이 중요하면 게스트 에이전트로 파일시스템을 잠깐 얼린 뒤 시작한다",
     pl(G1),
     [chk('/tmp/backup.xml 이 요청대로 디스크를 받고 뺀다', pl(C1))])

# ---------------------------------------------------------------- 2 증분 백업 + 새 체크포인트
G2 = HEAD + r'''
my $n = (shuffle @POOL)[0]; my $I = '/var/lib/libvirt/images';
system('mkdir -p /srv/vm/qemu');
wf("/srv/vm/qemu/$n.xml", dom($n, ['disk', 'qcow2', "$I/$n.qcow2", 'vda'], ['disk', 'qcow2', "$I/$n-data.qcow2", 'vdb'], ['disk', 'qcow2', "$I/$n-swap.qcow2", 'vdc']));
my $day = 14 + int rand 6;                 # 오늘 = 12월 $day 일
my @c = map { sprintf 'cp-202612%02d', $day - $_ } reverse 1 .. 5;  # 지난 5일
my $bad = 1 + int rand 2;                  # 최근 며칠의 백업이 못 쓰게 됨
my $base = $c[$#c - $bad];
my $log = ''; for my $i (0 .. $#c) {
    (my $d = $c[$i]) =~ s/^cp-//;
    my $ok = $i < @c - $bad;
    $log .= sprintf("%s-%s-%s 01:%02d %s 백업 %s (%s) -> /backup/%s/%s/\n", substr($d, 0, 4), substr($d, 4, 2), substr($d, 6, 2), 5 + int rand 20, $n,
        $i == 0 ? '전체' : '증분', $ok ? '완료, 검증 통과' : '완료, 검증 실패: 백업 파일 손상 -> 백업 디렉터리 삭제함', $n, $d);
}
my $out = " Name          Creation Time               Parent\n" . ('-' x 66) . "\n";
for my $i (0 .. $#c) { (my $d = $c[$i]) =~ s/^cp-//; $out .= sprintf(" %-13s %s-%s-%s 01:%02d:%02d +0900   %s\n", $c[$i], substr($d, 0, 4), substr($d, 4, 2), substr($d, 6, 2), 5 + int rand 20, int rand 60, $i ? $c[$i - 1] : '') }
wf('/srv/vm/checkpoint-list.txt', $out);
wf('/srv/vm/backup.log', $log);
my $today = sprintf 'cp-202612%02d', $day;
wf('/srv/vm/ticket.txt', "대상 VM: $n, 오늘 날짜: 2026-12-$day\n- 오늘 밤 증분 백업: 마지막으로 '검증 통과' 한 백업 이후 바뀐 것을 받는다\n"
    . "- 받을 곳: /backup/$n/202612$day/<target 이름>.qcow2 (qcow2)\n- 백업과 함께 오늘 체크포인트 $today 를 만든다. 다음 증분의 기준이 된다\n"
    . "- 스왑 디스크(vdc)는 백업하지도, 체크포인트로 추적하지도 않는다\n");
wf('/var/tmp/.lab_b2', "$n\n$base\n$today\n202612$day\n");
'''

C2 = XMLP + r'''
my ($n, $base, $today, $dir) = split /\n/, slurp('/var/tmp/.lab_b2');
my $x = slurp('/tmp/backup.xml'); $x =~ s/<!--.*?-->//gs;
exit 1 unless $x =~ m{^\s*(<\?xml[^>]*>\s*)?<domainbackup\b([^>]*)>(.*)</domainbackup>\s*$}s;
my ($ra, $body) = (attrs($2), $3);
exit 1 if defined $ra->{mode} && $ra->{mode} ne 'push';
my @inc = $body =~ m{<incremental>\s*([^<]*?)\s*</incremental>}g;
exit 1 unless @inc == 1 && $inc[0] eq $base;
my $d = disks($body);
for my $t (qw(vda vdb)) {
    my $e = $d->{$t} or exit 1; my ($a, $c) = @$e;
    exit 1 if defined $a->{backup} && $a->{backup} ne 'yes';
    exit 1 if defined $a->{type} && $a->{type} ne 'file';
    exit 1 unless $c->{target} && ($c->{target}{file} // '') eq "/backup/$n/$dir/$t.qcow2";
    exit 1 unless $c->{driver} && ($c->{driver}{type} // '') eq 'qcow2';
}
exit 1 unless $d->{vdc} && ($d->{vdc}[0]{backup} // '') eq 'no';
exit 1 if grep { !/^vd[abc]$/ } keys %$d;
exit 0;
'''

C2b = XMLP + r'''
my ($n, $base, $today) = split /\n/, slurp('/var/tmp/.lab_b2');
my $x = slurp('/tmp/checkpoint.xml'); $x =~ s/<!--.*?-->//gs;
exit 1 unless $x =~ m{^\s*(<\?xml[^>]*>\s*)?<domaincheckpoint\b[^>]*>(.*)</domaincheckpoint>\s*$}s;
my $body = $2;
my @nm = $body =~ m{<name>\s*([^<]*?)\s*</name>}g;
exit 1 unless @nm == 1 && $nm[0] eq $today;
my $d = disks($body);
for (qw(vda vdb)) { exit 1 unless $d->{$_} && ($d->{$_}[0]{checkpoint} // 'bitmap') eq 'bitmap' }
exit 1 unless $d->{vdc} && ($d->{vdc}[0]{checkpoint} // '') eq 'no';
exit 1 if grep { !/^vd[abc]$/ } keys %$d;
exit 0;
'''

b.nt('증분 백업 XML 과 오늘의 체크포인트 XML 쓰기',
     '체크포인트는 "이 순간 이후 바뀐 블록" 을 디스크마다 비트맵으로 추적하기 시작하는 표시입니다. 백업 XML 에 `<incremental>체크포인트이름</incremental>` 을 넣으면 '
     '그 체크포인트 이후 바뀐 부분만 받는 증분 백업이 됩니다. `virsh backup-begin VM 백업.xml 체크포인트.xml` 처럼 체크포인트 XML 을 함께 주면 백업 시작과 같은 순간에 새 체크포인트를 만듭니다.\n\n'
     '```xml\n<domaincheckpoint>\n  <name>cp-이름</name>\n  <disks>\n    <disk name=\'vda\' checkpoint=\'bitmap\'/>\n    <disk name=\'vdb\' checkpoint=\'no\'/>\n  </disks>\n</domaincheckpoint>\n```\n\n'
     f'`{V}/ticket.txt` 의 요청, `{V}/checkpoint-list.txt`(`virsh checkpoint-list VM --parent` 결과), `{V}/backup.log`(지난 백업 기록), 정의 `{V}/qemu/<VM>.xml` 을 보고\n\n'
     '1. 오늘 밤 증분 백업 XML 을 `/tmp/backup.xml` 에\n2. 오늘 만들 체크포인트 XML 을 `/tmp/checkpoint.xml` 에 쓰세요.\n\n'
     '디스크 형식과 경로 규칙은 앞 문제와 같습니다. 백업하지 않을 디스크는 백업 XML 에 `backup=\'no\'` 로, 추적하지 않을 디스크는 체크포인트 XML 에 `checkpoint=\'no\'` 로 **적어 두세요**(빠뜨리지 않고 적어야 의도가 분명합니다). (이 장비에는 libvirt 가 없어 실행하지 않습니다.)',
     '증분의 기준은 가장 최근 체크포인트가 아니라, 그 체크포인트에서 받은 백업이 지금도 남아 있고 믿을 수 있는 것이어야 합니다. 기록에서 날짜별로 결과를 보세요.',
     f"cat {V}/ticket.txt {V}/checkpoint-list.txt {V}/backup.log\n"
     f"n=$(basename {V}/qemu/*.xml .xml); base=cp-$(grep '검증 통과' {V}/backup.log | tail -1 | awk '{{print $1}}' | tr -d -)\n"
     f"day=$(sed -n 's/.*오늘 날짜: 2026-12-\\([0-9]*\\).*/\\1/p' {V}/ticket.txt); d=202612$day; echo $base $d\n"
     "cat > /tmp/backup.xml <<EOF\n<domainbackup mode='push'>\n  <incremental>$base</incremental>\n  <disks>\n"
     "    <disk name='vda' backup='yes' type='file'>\n      <target file='/backup/$n/$d/vda.qcow2'/>\n      <driver type='qcow2'/>\n    </disk>\n"
     "    <disk name='vdb' backup='yes' type='file'>\n      <target file='/backup/$n/$d/vdb.qcow2'/>\n      <driver type='qcow2'/>\n    </disk>\n"
     "    <disk name='vdc' backup='no'/>\n  </disks>\n</domainbackup>\nEOF\n"
     "cat > /tmp/checkpoint.xml <<EOF\n<domaincheckpoint>\n  <name>cp-$d</name>\n  <disks>\n    <disk name='vda' checkpoint='bitmap'/>\n"
     "    <disk name='vdb' checkpoint='bitmap'/>\n    <disk name='vdc' checkpoint='no'/>\n  </disks>\n</domaincheckpoint>\nEOF\n"
     "cat /tmp/backup.xml /tmp/checkpoint.xml\n\n"
     "# 지운 백업의 체크포인트를 기준으로 증분을 받으면 그 사이 바뀐 것을 담은 백업이 없어 되살릴 수 없다. 기준은 마지막으로 남아 있는 좋은 백업의 체크포인트다\n"
     "# 실제 서버: virsh backup-begin VM /tmp/backup.xml /tmp/checkpoint.xml. 되살릴 때는 전체 백업 위에 증분들을 차례로 얹는다\n"
     "# 체크포인트는 디스크 안의 비트맵(qemu-img info 의 bitmaps)으로 남는다. 쓸모없는 체크포인트는 virsh checkpoint-delete 로 지운다",
     pl(G2),
     [chk('/tmp/backup.xml 이 요청대로 증분을 받는다', pl(C2)),
      chk('/tmp/checkpoint.xml 이 요청대로 체크포인트를 만든다', pl(C2b))])

# ---------------------------------------------------------------- 3 save 파일 읽기
G3 = HEAD + r'''
my $I = '/var/lib/libvirt/images'; my $S = '/srv/save';
system("rm -rf $S $I; mkdir -p $S $I");
my @n = (shuffle @POOL)[0 .. 3];
my @files = (shuffle qw(before-patch.sav nightly-1.sav nightly-2.sav test.sav old.sav keep-me.sav))[0 .. 3];
my $part = int rand 4; my $miss; do { $miss = int rand 4 } while $miss == $part;
my (@own, @cant);
for my $i (0 .. 3) {
    my $v = $n[$i]; my $disk = "$I/$v" . ($i == $miss ? '-old' : '') . '.qcow2';
    system("touch $disk") unless $i == $miss;
    my $x = dom($v, ['disk', 'qcow2', $disk, 'vda']);
    my $hdr = ($i == $part ? 'LibvirtQemudPart' : 'LibvirtQemudSave') . pack('V5', 2, length($x) + 1, 1, 0, 0) . ("\0" x 60);
    open my $f, '>', "$S/$files[$i]" or die; binmode $f;
    print $f $hdr, $x, "\0", join('', map { chr int rand 256 } 1 .. 4096 * (2 + int rand 6));
    close $f;
    push @own, "$files[$i] $v"; push @cant, $files[$i] if $i == $part || $i == $miss;
}
system("touch $I/$_.qcow2") for (grep { my $p = $_; !grep { $_ eq $p } @n } @POOL)[0 .. 1];
wf('/var/tmp/.lab_own', join('', map { "$_\n" } @own));
wf('/var/tmp/.lab_cant', join('', map { "$_\n" } @cant));
'''

b.nt('save 파일 안의 정의를 읽고 되살릴 수 있는지 가리기',
     '`virsh save VM 파일` 은 VM 의 메모리 상태를 사람이 정한 파일에 저장하고 VM 을 끕니다. 그 파일에는 메모리뿐 아니라 저장할 때의 **도메인 XML 정의**도 함께 들어 있어서, '
     '`virsh restore 파일` 은 그 정의로 VM 을 되살립니다. 파일 맨 앞 16바이트는 표시(magic)인데, 저장이 끝난 파일은 `LibvirtQemudSave`, 저장하다 끊긴 파일은 `LibvirtQemudPart` 입니다.\n\n'
     f'`/srv/save/` 에 이름만 봐서는 누구 것인지 모를 save 파일이 있습니다. VM 디스크는 `/var/lib/libvirt/images/` 에 있습니다.\n\n'
     '1. 파일마다 `파일이름 VM이름` 을 한 줄에 하나씩 `/tmp/owners.txt` 에 쓰세요.\n'
     '2. 지금 그대로는 `restore` 할 수 없는 파일(저장이 끝나지 않았거나, 안의 정의가 가리키는 디스크 파일이 없는 것)의 이름을 `/tmp/cannot.txt` 에 쓰세요.',
     '바이너리 파일이라 `head -c 16 파일` 로 앞부분을, `grep -a -o \'<name>[^<]*</name>\' 파일` 처럼 `-a`(바이너리도 글자로 다룸)를 준 grep 으로 안의 XML 조각을 뽑습니다.',
     "cd /srv/save; for f in *; do printf '%s ' $f; head -c 16 $f; echo; done\n"
     "for f in *; do n=$(grep -a -o '<name>[^<]*</name>' $f | head -1 | sed 's/<[^>]*>//g'); d=$(grep -a -o \"<source file='[^']*'\" $f | head -1 | cut -d\"'\" -f2)\n"
     "  echo \"$f $n\" >> /tmp/owners.txt\n"
     "  if [ \"$(head -c 16 $f)\" != LibvirtQemudSave ] || [ ! -e \"$d\" ]; then echo $f >> /tmp/cannot.txt; fi; done\n"
     "cat /tmp/owners.txt; echo; cat /tmp/cannot.txt\n\n"
     "# 실제 서버에서는 virsh save-image-dumpxml 파일 로 안의 정의를 보고, 디스크 경로가 바뀌었으면 virsh save-image-edit 파일 로 고친 뒤 restore 한다\n"
     "# LibvirtQemudPart 는 저장이 끝나지 않은 파일이다(디스크가 가득 찼거나 중간에 끊김). 되살릴 수 없으니 원인을 정리한 뒤 지운다\n"
     "# save 파일은 디스크 내용은 담지 않는다. 저장한 뒤 디스크를 바꾸면 되살린 메모리와 디스크가 어긋나 게스트 파일시스템이 망가질 수 있다",
     pl(G3),
     [chk('/tmp/owners.txt 의 짝이 맞다', same('/tmp/owners.txt', '/var/tmp/.lab_own')),
      chk('/tmp/cannot.txt 의 목록이 맞다', same('/tmp/cannot.txt', '/var/tmp/.lab_cant'))])

# ---------------------------------------------------------------- 4 스냅샷 메타데이터
G4 = HEAD + r'''
my $n = (shuffle @POOL)[0];
my $D = "/var/lib/libvirt/qemu/snapshot/$n";
system("rm -rf /var/lib/libvirt/qemu/snapshot; mkdir -p $D");
my @names = (shuffle qw(before-upgrade after-install pre-kernel nightly-a nightly-b pre-db-migrate clean-os before-config weekly))[0 .. 5];
my @kind = shuffle(qw(mem-int mem-ext disk off), (qw(mem-int disk off mem-ext))[int rand 4], (qw(disk mem-int))[int rand 2]);
my (@mem, @crash); my $t = 1795000000 + int rand 2000000; my $prev;
for my $i (0 .. 5) {
    my ($s, $k) = ($names[$i], $kind[$i]); $t += 3600 * (5 + int rand 90);
    my ($state, $memx, $dsk);
    if ($k eq 'mem-int') { $state = (qw(running running paused))[int rand 3]; $memx = "<memory snapshot='internal'/>"; $dsk = "<disk name='vda' snapshot='internal'/>" }
    elsif ($k eq 'mem-ext') { $state = 'running'; $memx = "<memory snapshot='external' file='/var/lib/libvirt/images/$n.$s.mem'/>";
                              $dsk = "<disk name='vda' snapshot='external' type='file'>\n      <driver type='qcow2'/>\n      <source file='/var/lib/libvirt/images/$n.$s.qcow2'/>\n    </disk>" }
    elsif ($k eq 'disk') { $state = 'disk-snapshot'; $memx = "<memory snapshot='no'/>";
                           $dsk = "<disk name='vda' snapshot='external' type='file'>\n      <driver type='qcow2'/>\n      <source file='/var/lib/libvirt/images/$n.$s.qcow2'/>\n    </disk>" }
    else { $state = 'shutoff'; $memx = "<memory snapshot='no'/>"; $dsk = "<disk name='vda' snapshot='internal'/>" }
    wf("$D/$s.xml", "<!--\nWARNING: THIS IS AN AUTO-GENERATED FILE. CHANGES TO IT ARE LIKELY TO BE\nOVERWRITTEN AND LOST. Changes to this xml configuration should be made using:\n"
        . "  virsh snapshot-edit\nor other application using the libvirt API.\n-->\n\n<domainsnapshot>\n  <name>$s</name>\n  <state>$state</state>\n"
        . ($prev ? "  <parent>\n    <name>$prev</name>\n  </parent>\n" : '') . "  <creationTime>$t</creationTime>\n  $memx\n  <disks>\n    $dsk\n  </disks>\n"
        . "  <domain type='kvm'>\n    <name>$n</name>\n    <!-- (정의 생략) -->\n  </domain>\n</domainsnapshot>\n");
    push @mem, $s if $k =~ /^mem/; push @crash, $s if $k eq 'disk';
    $prev = $s;
}
wf('/var/tmp/.lab_mem', join('', map { "$_\n" } @mem));
wf('/var/tmp/.lab_crash', join('', map { "$_\n" } @crash));
'''

b.nt('메모리까지 담은 스냅샷과 전원이 끊긴 것과 같은 스냅샷 가리기',
     '앞 퀴즈에서 본 것처럼 스냅샷은 메모리 상태를 담을 수도, 디스크만 담을 수도 있습니다. libvirt 는 스냅샷마다 메타데이터를 '
     '`/var/lib/libvirt/qemu/snapshot/<VM>/<스냅샷>.xml` 에 둡니다. `<state>` 는 찍을 때 VM 의 상태이고(`disk-snapshot` 은 실행 중에 디스크만 찍은 것), '
     '`<memory snapshot=\'...\'>` 는 메모리를 담았는지(`internal`·`external`) 아닌지(`no`)입니다.\n\n'
     '이 호스트의 VM 하나에 스냅샷이 여럿 있습니다.\n\n'
     '1. 되돌리면 **찍을 때의 메모리 상태까지 되살아나는** 스냅샷 이름을 `/tmp/with-mem.txt` 에\n'
     '2. 되돌리면 **전원이 갑자기 끊겼다 켜진 것과 같은** 스냅샷(실행 중에 메모리 없이 디스크만 찍은 것) 이름을 `/tmp/crash.txt` 에\n\n'
     '한 줄에 하나씩 쓰세요. 꺼진 VM 에서 찍은 스냅샷은 둘 다 아닙니다.',
     '파일마다 `<state>` 줄과 `<memory` 줄을 함께 뽑아 보세요(`grep -H`). 머리말 주석 안의 글자와 헷갈리지 않게 태그로 찾습니다.',
     "cd /var/lib/libvirt/qemu/snapshot/*/ && grep -H '<state>\\|<memory' *.xml\n"
     "for f in *.xml; do s=$(sed -n 's/.*<state>\\(.*\\)<\\/state>.*/\\1/p' $f); m=$(sed -n \"s/.*<memory snapshot='\\([a-z]*\\)'.*/\\1/p\" $f)\n"
     "  case \"$m\" in internal|external) echo ${f%.xml} >> /tmp/with-mem.txt;; esac\n"
     "  [ \"$s\" = disk-snapshot ] && echo ${f%.xml} >> /tmp/crash.txt; done\n"
     "cat /tmp/with-mem.txt; echo; cat /tmp/crash.txt\n\n"
     "# 메모리를 담은 스냅샷(state running·paused, memory internal·external)으로 되돌리면 그 순간의 프로그램·연결 상태까지 이어진다\n"
     "# 실행 중에 --disk-only 로 찍은 스냅샷은 메모리에만 있던(아직 디스크에 안 쓴) 데이터가 빠져 있어 정전 뒤 부팅과 같다. 저널·DB 복구가 돈다\n"
     "# 꺼진 상태(shutoff)에서 찍은 스냅샷은 메모리가 없어도 깨끗하게 종료된 디스크다. 실제 서버에서는 virsh snapshot-list VM --details, virsh snapshot-dumpxml VM 이름 으로 본다\n"
     "# 참고: 외부(external) 스냅샷으로 snapshot-revert 하는 기능은 libvirt 9.9 부터 들어왔다. Ubuntu 22.04 의 libvirt 8.0 에서는 외부 스냅샷으로 되돌릴 수 없어 손으로 체인을 다뤄야 한다",
     pl(G4),
     [chk('/tmp/with-mem.txt 의 목록이 맞다', same('/tmp/with-mem.txt', '/var/tmp/.lab_mem')),
      chk('/tmp/crash.txt 의 목록이 맞다', same('/tmp/crash.txt', '/var/tmp/.lab_crash'))])

# ---------------------------------------------------------------- 5 디스크 스냅샷 뒤 복사할 파일
G5 = HEAD + r'''
my $n = (shuffle @POOL)[0]; my $I = '/var/lib/libvirt/images';
system("rm -rf $I; mkdir -p $I");
sub run { system(@_) == 0 or die "@_" }
my @copy;
# vda: base <- (있으면) 패치 전 오버레이 <- 오늘 백업용 오버레이
run('qemu-img', 'create', '-q', '-f', 'qcow2', "$I/$n.qcow2", '64M'); push @copy, "$I/$n.qcow2";
my $top = "$I/$n.qcow2";
if (int rand 2) { run('qemu-img', 'create', '-q', '-f', 'qcow2', '-b', $top, '-F', 'qcow2', "$I/$n.pre-patch"); push @copy, "$I/$n.pre-patch"; $top = "$I/$n.pre-patch" }
run('qemu-img', 'create', '-q', '-f', 'qcow2', '-b', $top, '-F', 'qcow2', "$I/$n.backup-snap");
# vdb: raw 데이터 디스크 <- 오늘 백업용 오버레이
run('truncate', '-s', '32M', "$I/$n-data.raw"); push @copy, "$I/$n-data.raw";
run('qemu-img', 'create', '-q', '-f', 'qcow2', '-b', "$I/$n-data.raw", '-F', 'raw', "$I/$n-data.backup-snap");
# 다른 VM 의 것, 이 VM 이 예전에 쓰던 것 (복사 대상 아님)
run('qemu-img', 'create', '-q', '-f', 'qcow2', "$I/$n-old.qcow2", '64M');
my $o = (grep { $_ ne $n } shuffle @POOL)[0];
run('qemu-img', 'create', '-q', '-f', 'qcow2', "$I/$o.qcow2", '64M');
wf('/srv/vm/domblklist.txt', " Target   Source\n" . ('-' x 50) . "\n vda      $I/$n.backup-snap\n vdb      $I/$n-data.backup-snap\n sda      -\n");
wf('/srv/vm/note.txt', "$n: 백업을 위해 virsh snapshot-create-as $n backup-snap --disk-only --atomic --no-metadata 실행함 (VM 은 계속 실행 중)\n");
wf('/var/tmp/.lab_copy', join('', map { "$_\n" } @copy));
'''

b.nt('디스크 스냅샷을 건 뒤 백업으로 복사할 파일 고르기',
     '`backup-begin` 이 없던 시절부터 쓰던 실행 중 백업 방법이 있습니다. ① 디스크만 외부 스냅샷을 걸어 VM 의 쓰기를 새 오버레이로 돌리고, ② 이제 아무도 쓰지 않는 **아래쪽 파일들**을 복사한 뒤, '
     '③ `virsh blockcommit --active --shallow --pivot` 으로 **오늘 만든 오버레이만** 바로 아래 파일에 다시 합칩니다.\n\n'
     f'①까지 마쳤습니다(`{V}/note.txt`). 지금 VM 이 쓰는 파일은 `{V}/domblklist.txt`(`virsh domblklist` 결과)에 있고, 이미지는 `/var/lib/libvirt/images/` 에 있습니다. '
     '②에서 **복사해야 할 파일의 전체 경로**를 한 줄에 하나씩 `/tmp/copy.txt` 에 쓰세요. 지금 VM 이 쓰고 있는 오버레이와, 이 VM 이 지금 쓰지 않는 이미지는 빼야 합니다.',
     '`qemu-img info --backing-chain 파일` 은 오버레이에서 시작해 백킹 파일을 끝까지 따라가며 보여 줍니다(실행 중인 VM 이 열어 둔 이미지라면 `-U` 를 붙여 잠금 없이 읽기만 합니다. 예: `qemu-img info -U --backing-chain a.qcow2`). '
     '디스크마다 맨 위(지금 쓰는 파일)를 빼고 그 아래를 모두 모읍니다.',
     f"cat {V}/note.txt {V}/domblklist.txt\n"
     f"for t in $(awk '$2 ~ /^\\// {{print $2}}' {V}/domblklist.txt); do qemu-img info -U --backing-chain $t | awk '/^image:/ {{print $2}}' | tail -n +2; done > /tmp/copy.txt\n"
     "cat /tmp/copy.txt\n\n"
     "# 체인 아래의 파일은 오버레이가 생긴 순간부터 읽기만 되므로, 그 순간의 일관된(전원이 끊긴 것과 같은) 사본을 VM 을 멈추지 않고 뜰 수 있다\n"
     "# 백킹 파일이 여럿이면(패치 전 오버레이 등) 모두 있어야 체인이 완성된다. 맨 아래 바탕만 복사하면 되살릴 수 없다\n"
     "# 복사가 끝나면 virsh blockcommit VM vda --active --shallow --pivot (vdb 도) 로 오늘 만든 오버레이만 바로 아래 파일에 합치고, 남은 오버레이 파일을 지운다\n"
     "# --shallow(또는 --base)를 빼면 체인 맨 아래까지 모두 합쳐 버려 패치 전 오버레이 같은 중간 단계도 사라진다",
     pl(G5),
     [chk('/tmp/copy.txt 의 목록이 맞다', same('/tmp/copy.txt', '/var/tmp/.lab_copy'))])

b.choice('백업이 도는 동안 쓴 데이터',
         '`virsh backup-begin` 으로 시작한 전체 백업이 30분 걸렸습니다. 그 30분 동안 게스트가 디스크에 쓴 데이터는 이번 백업 파일에 어떻게 될까요?',
         '백업이 "어느 순간" 의 디스크를 담는지 떠올려 보세요.',
         ['들어가지 않는다. 백업은 시작한 순간의 디스크 상태를 담고, 그 뒤 쓴 것은 다음 백업에서 받는다',
          '들어간다. 백업은 끝나는 순간의 디스크를 담으므로 30분 동안 쓴 것이 모두 반영된다',
          '반쯤 들어간다. 이미 복사가 지나간 영역만 옛 값이고 아직 안 지나간 영역은 새 값이다',
          '들어가지 않는다. 백업이 도는 동안에는 게스트의 디스크 쓰기가 멈춰 있어서 쓴 데이터가 없다'], 0,
         'libvirt 백업은 시작 순간의 상태를 담습니다. 백업이 아직 복사하지 않은 블록에 게스트가 쓰려 하면 QEMU 가 옛 내용을 먼저 백업 쪽으로 넘긴 뒤 쓰게 해서, '
         '복사가 진행 중이어도 결과는 한 순간의 모습입니다. 게스트는 그동안 멈추지 않고 계속 씁니다. 새로 쓴 것은 다음(증분) 백업이 받습니다.')

b.fill('체크포인트로 추적하기',
       '체크포인트 XML 에서 디스크 `vda` 의 바뀐 블록을 추적하게 하는 값입니다. 빈칸을 고르세요.',
       '바뀐 블록을 표시하는 방식의 이름입니다.',
       "<disk name='vda' checkpoint='{0}'/>",
       ['bitmap', 'yes', 'internal', 'dirty'], [0],
       "`checkpoint='bitmap'` 이면 qcow2 디스크 안에 체크포인트 이름의 dirty bitmap 을 만들어 그 뒤 바뀐 블록을 표시합니다. 추적하지 않을 디스크는 `checkpoint='no'` 입니다. "
       "`internal` 은 스냅샷 XML 에서 쓰는 값이고, `yes`·`dirty` 는 이 속성의 값이 아닙니다.")

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/vm/ticket.txt

# 디스크마다 종류, 파일, target 이름을 짝지어 본다
grep -e '<disk ' -e 'source file' -e 'target dev' /srv/vm/qemu/web02.xml

# scratch 디스크는 backup='no' 로, 나머지 디스크는 yes 로 적는다. cdrom 은 적지 않는다
cat > /tmp/backup.xml <<'EOF'
<domainbackup mode='push'>
  <disks>
    <disk name='vda' backup='yes' type='file'>
      <target file='/backup/web02/vda.qcow2'/>
      <driver type='qcow2'/>
    </disk>
    <disk name='vdb' backup='no'/>
    <disk name='vdc' backup='yes' type='file'>
      <target file='/backup/web02/vdc.qcow2'/>
      <driver type='qcow2'/>
    </disk>
  </disks>
</domainbackup>
EOF

# 실제 서버: virsh backup-begin VM /tmp/backup.xml 로 시작하고 virsh domjobinfo VM 으로 진행을 본다. 끝나면 /backup/VM/ 에 디스크별 파일이 생긴다
# 백업은 시작한 순간의 디스크 상태를 담는다. 그 뒤 게스트가 쓴 것은 들어가지 않는다(다음 백업 몫)
# 메모리 상태는 담지 않는다. 그래서 되살리면 전원이 끊겼다 켜진 것과 같다. 일관성이 중요하면 게스트 에이전트로 파일시스템을 잠깐 얼린 뒤 시작한다''',
    2: EX + '''cat /srv/vm/ticket.txt /srv/vm/checkpoint-list.txt
grep '검증 통과' /srv/vm/backup.log

# 마지막으로 통과한 백업이 2026-12-16 것이니 그날의 체크포인트가 기준이다
cat > /tmp/backup.xml <<'EOF'
<domainbackup mode='push'>
  <incremental>cp-20261216</incremental>
  <disks>
    <disk name='vda' backup='yes' type='file'>
      <target file='/backup/db01/20261219/vda.qcow2'/>
      <driver type='qcow2'/>
    </disk>
    <disk name='vdb' backup='yes' type='file'>
      <target file='/backup/db01/20261219/vdb.qcow2'/>
      <driver type='qcow2'/>
    </disk>
    <disk name='vdc' backup='no'/>
  </disks>
</domainbackup>
EOF

cat > /tmp/checkpoint.xml <<'EOF'
<domaincheckpoint>
  <name>cp-20261219</name>
  <disks>
    <disk name='vda' checkpoint='bitmap'/>
    <disk name='vdb' checkpoint='bitmap'/>
    <disk name='vdc' checkpoint='no'/>
  </disks>
</domaincheckpoint>
EOF

# 지운 백업의 체크포인트를 기준으로 증분을 받으면 그 사이 바뀐 것을 담은 백업이 없어 되살릴 수 없다. 기준은 마지막으로 남아 있는 좋은 백업의 체크포인트다
# 실제 서버: virsh backup-begin VM /tmp/backup.xml /tmp/checkpoint.xml. 되살릴 때는 전체 백업 위에 증분들을 차례로 얹는다
# 체크포인트는 디스크 안의 비트맵(qemu-img info 의 bitmaps)으로 남는다. 쓸모없는 체크포인트는 virsh checkpoint-delete 로 지운다''',
    3: EX + '''cd /srv/save

# 파일마다 앞 16바이트를 본다. Part 로 끝나면 저장이 끝나지 않은 파일이다
for f in *; do echo "$f $(head -c 16 $f)"; done

# 안에 든 VM 이름과 디스크 경로를 뽑고, 그 디스크가 정말 있는지 견준다
grep -a -o -e '<name>[^<]*</name>' -e "<source file='[^']*'" *
ls /var/lib/libvirt/images/

cat > /tmp/owners.txt <<'EOF'
before-patch.sav mon01
keep-me.sav mail01
old.sav dns01
test.sav cache01
EOF

cat > /tmp/cannot.txt <<'EOF'
old.sav
test.sav
EOF

# 실제 서버에서는 virsh save-image-dumpxml 파일 로 안의 정의를 보고, 디스크 경로가 바뀌었으면 virsh save-image-edit 파일 로 고친 뒤 restore 한다
# LibvirtQemudPart 는 저장이 끝나지 않은 파일이다(디스크가 가득 찼거나 중간에 끊김). 되살릴 수 없으니 원인을 정리한 뒤 지운다
# save 파일은 디스크 내용은 담지 않는다. 저장한 뒤 디스크를 바꾸면 되살린 메모리와 디스크가 어긋나 게스트 파일시스템이 망가질 수 있다''',
    4: EX + '''cd /var/lib/libvirt/qemu/snapshot/mon01
grep -e '<state>' -e '<memory' *.xml

# memory 가 internal 이나 external 인 스냅샷
cat > /tmp/with-mem.txt <<'EOF'
after-install
nightly-a
pre-kernel
EOF

# state 가 disk-snapshot 인 스냅샷
cat > /tmp/crash.txt <<'EOF'
nightly-b
pre-db-migrate
EOF

# 메모리를 담은 스냅샷(state running·paused, memory internal·external)으로 되돌리면 그 순간의 프로그램·연결 상태까지 이어진다
# 실행 중에 --disk-only 로 찍은 스냅샷은 메모리에만 있던(아직 디스크에 안 쓴) 데이터가 빠져 있어 정전 뒤 부팅과 같다. 저널·DB 복구가 돈다
# 꺼진 상태(shutoff)에서 찍은 스냅샷은 메모리가 없어도 깨끗하게 종료된 디스크다. 실제 서버에서는 virsh snapshot-list VM --details, virsh snapshot-dumpxml VM 이름 으로 본다
# 참고: 외부(external) 스냅샷으로 snapshot-revert 하는 기능은 libvirt 9.9 부터 들어왔다. Ubuntu 22.04 의 libvirt 8.0 에서는 외부 스냅샷으로 되돌릴 수 없어 손으로 체인을 다뤄야 한다''',
    5: EX + '''cat /srv/vm/note.txt /srv/vm/domblklist.txt

# 지금 쓰는 파일마다 그 아래 파일들을 끝까지 따라가 본다
qemu-img info -U --backing-chain /var/lib/libvirt/images/web02.backup-snap | grep ^image
qemu-img info -U --backing-chain /var/lib/libvirt/images/web02-data.backup-snap | grep ^image

# 디스크마다 첫 줄(지금 쓰는 오버레이)을 빼고 적는다
cat > /tmp/copy.txt <<'EOF'
/var/lib/libvirt/images/web02.pre-patch
/var/lib/libvirt/images/web02.qcow2
/var/lib/libvirt/images/web02-data.raw
EOF

# 체인 아래의 파일은 오버레이가 생긴 순간부터 읽기만 되므로, 그 순간의 일관된(전원이 끊긴 것과 같은) 사본을 VM 을 멈추지 않고 뜰 수 있다
# 백킹 파일이 여럿이면(패치 전 오버레이 등) 모두 있어야 체인이 완성된다. 맨 아래 바탕만 복사하면 되살릴 수 없다
# 복사가 끝나면 virsh blockcommit VM vda --active --shallow --pivot (vdb 도) 로 오늘 만든 오버레이만 바로 아래 파일에 합치고, 남은 오버레이 파일을 지운다
# --shallow(또는 --base)를 빼면 체인 맨 아래까지 모두 합쳐 버려 패치 전 오버레이 같은 중간 단계도 사라진다''',
})

if __name__ == '__main__':
    preview(b)
