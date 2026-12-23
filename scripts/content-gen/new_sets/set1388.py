import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1388: 가상화 단원 72 쉬운 실습 — 퀴즈 462(disk 요소: target dev·snapshot 모드)·463(driver: error_policy·rerror_policy·copy_on_read·transient) 바로 뒤,
#   1009 앞에 둔다. 실습 5개 + 퀴즈 2개(choice·fill), is_advanced=0.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 가상화 실습 비율(문제 기준) 37.1%. 규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조".
# 주제: 퀴즈 462·463 에서만 본 disk 옵션을 VM 정의 파일 여러 개에서 직접 읽고 고친다.
#   1) 한 VM 안에서 target dev 가 겹친 디스크 찾기(다른 VM 끼리 같은 이름은 괜찮다, bus 가 달라도 겹침)
#   2) error_policy·rerror_policy: DB 데이터 디스크는 쓰기 오류면 멈추고 읽기 오류는 게스트에 알리기, 로그 디스크는 공간이 찼을 때만 멈추기(enospace)
#   3) swap·임시 디스크를 스냅샷에서 빼기(<disk snapshot='no'>)  4) 교육용 VM 의 하드디스크를 끌 때마다 되돌리기(<transient/>)
#   5) 진짜 qemu-img 로 백킹 파일 위치를 보고, 느린 NFS 의 골든 이미지를 읽는 디스크에만 copy_on_read='on'
# 겹침 점검(2026-12-22): 가상화 분야 실습 문제 제목 전체(단원 48·72), new_sets·migrations 를 grep —
#   error_policy 는 1039 해설 한 줄뿐(실습 없음), rerror·copy_on_read·snapshot='no'·<transient/> 실습 없음(transient 는 1010·1352 의 "임시 네트워크·VM" 뜻).
#   target dev 겹침: 1034 는 MAC·UUID 겹침, 1033:3 은 두 VM 이 같은 디스크 파일을 쓰는 것, 1144:1 은 템플릿의 데이터 디스크 — 한 VM 안 dev 겹침은 없다.
#   피한 것: 1009:3(cache·io·discard), 1009:4(startupPolicy), 1270:3(virtio-scsi), 1132:1(driver type), 610:5·1280(iotune·iothread), 1269:1(discard).
#   같은 회차 형제 세트(1387 qemu-img 잠금·commit -b, 1389 이벤트·NIC 옵션, 1390 virsh 볼륨·네트워크 명령)와 겹치지 않는다.
# 샌드박스 linux(etude-linux): libvirt·virsh 가 없어 VM 정의는 /srv/vm/domains/*.xml 파일이다(실제 서버라면 virsh edit). 5번의 이미지는 진짜 qcow2 이고
#   /mnt/nfs-golden 은 NFS 마운트를 흉내 낸 일반 디렉터리다. setup·채점은 perl(Digest::MD5), 풀이는 grep·sed·awk·qemu-img. python3 는 쓰지 않는다.
#   libvirt 가 실제로 정의·시작할 때의 동작(dev 겹침 거부, transient 와 스냅샷·마이그레이션 제한)은 libvirt 문서(formatdomain "Hard drives, floppy disks, CDROMs") 기준으로
#   "~수 있다" 로만 쓴다. error_policy 값 뜻(enospace 는 읽기에 쓸 수 없음)은 퀴즈 463 해설과 같은 문서 기준.
# 기대값과 원본 사본은 /var/tmp/.lab_disk* (위협 모델 안). 고치는 문제는 "고칠 속성·요소를 뺀 나머지" 를 원본 사본과 비교해 다른 곳을 건드리지 않았는지 본다.

V = '/srv/vm'


def pl(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | perl -"


GEN = r'''use strict; use warnings; use List::Util qw(shuffle);
umask 022;
my $V = '/srv/vm'; my $I = "$V/images"; my $N = '/mnt/nfs-golden';
system("rm -rf $V $N /var/tmp/.lab_disk* /tmp/dup_dev.txt");
mkdir $V; mkdir "$V/domains"; mkdir $I; mkdir $N; mkdir '/var/tmp/.lab_disk_orig';
sub r { int(rand($_[0])) }
sub pick { $_[r(scalar @_)] }
my @names = shuffle qw(web01 web02 web03 api01 api02 mq01 cache01 ci01 git01 mon01);
my $db = pick(qw(db01 db02 pg01)); my $log = pick(qw(log01 log02 elk01));
my @tr = map { "train" . sprintf('%02d', $_) } (shuffle 1..20)[0..1];
my @gen = @names[0..3];
my @vms = shuffle($db, $log, @tr, @gen);
# 골든 이미지: 로컬 둘, NFS 둘
my @gl = map { "$I/golden-$_.qcow2" } qw(ubuntu22 rocky9);
my @gn = map { "$N/golden-$_.qcow2" } qw(ubuntu22 rocky9);
system("qemu-img create -q -f qcow2 $_ 10G") for @gl, @gn;
my (%exp, @dups, @snapno, @trans, @cor);
# NFS 위 골든을 쓰는 VM: 일반·교육 VM 가운데 둘~셋
my @nfsvm = (shuffle(@gen, @tr))[0 .. 1 + r(2)];
my %nfs = map { $_ => 1 } @nfsvm;
# target dev 가 겹친 VM 둘(일반 VM 가운데)
my @dupvm = (shuffle @gen)[0..1];
my %dup = map { $_ => 1 } @dupvm;
for my $v (@vms) {
  my $mem = pick(2, 4, 8);
  my @D;
  my $bk = $nfs{$v} ? pick(@gn) : pick(@gl);
  system("qemu-img create -q -f qcow2 -b $bk -F qcow2 $I/$v.qcow2");
  push @D, { type => 'qcow2', src => "$I/$v.qcow2", dev => 'vda', bus => 'virtio', os => 1, nfs => ($nfs{$v} ? 1 : 0) };
  if ($v eq $db) { push @D, { type => 'raw', src => "$I/$v-data.raw", dev => 'vdb', bus => 'virtio', dbdata => 1 } }
  if ($v eq $log) { push @D, { type => 'qcow2', src => "$I/$v-logs.qcow2", dev => 'vdb', bus => 'virtio', logdata => 1 } }
  if ($v ne $db && $v ne $log && r(2)) { push @D, { type => 'qcow2', src => "$I/$v-data.qcow2", dev => 'vdb', bus => 'virtio' } }
  if (!grep { $_ eq $v } @tr) {
    my $sw = r(3);
    push @D, { type => 'raw', src => "$I/$v-swap.raw", dev => (@D == 1 ? 'vdb' : 'vdc'), bus => 'virtio', snapno => 1 } if $sw >= 1;
    push @D, { type => 'raw', src => "$I/$v-scratch.raw", dev => 'vd' . chr(ord('a') + scalar @D), bus => 'virtio', snapno => 1 } if $sw != 1;
  }
  push @D, { type => 'raw', src => "$V/iso/tools-2024.iso", dev => 'sda', bus => 'sata', cdrom => 1 } if r(2) || $dup{$v};
  if ($dup{$v}) {
    # 겹침: 복사해 붙인 디스크가 이미 있는 이름을 그대로 쓴다. 하나는 sata 의 sda 와 겹치는 scsi 디스크
    if (r(2)) { my @h = grep { !$_->{cdrom} } @D; my $dv = $h[r(scalar @h)]{dev};
      push @D, { type => 'qcow2', src => "$I/$v-extra.qcow2", dev => $dv, bus => 'virtio' }; push @dups, "$v $dv" }
    else { push @D, { type => 'qcow2', src => "$I/$v-extra.qcow2", dev => 'sda', bus => 'scsi' }; push @dups, "$v sda" }
  }
  my @L = ("<domain type='kvm'>", "  <name>$v</name>", "  <memory unit='GiB'>$mem</memory>", "  <vcpu placement='static'>" . pick(2, 4) . "</vcpu>",
           "  <os>", "    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>", "    <boot dev='hd'/>", "  </os>", "  <devices>",
           "    <emulator>/usr/bin/qemu-system-x86_64</emulator>");
  for my $d (@D) {
    push @L, "    <disk type='file' device='" . ($d->{cdrom} ? 'cdrom' : 'disk') . "'>",
             "      <driver name='qemu' type='$d->{type}'" . ($d->{dbdata} ? " cache='none' io='native'" : '') . "/>",
             "      <source file='$d->{src}'/>", "      <target dev='$d->{dev}' bus='$d->{bus}'/>";
    push @L, "      <readonly/>" if $d->{cdrom};
    push @L, "    </disk>";
    system("truncate -s 64M $d->{src}") if $d->{type} eq 'raw' && !$d->{cdrom};
    system("qemu-img create -q -f qcow2 $d->{src} 1G") if $d->{type} eq 'qcow2' && !$d->{os};
    push @snapno, $d->{src} if $d->{snapno};
    push @trans, $d->{src} if (grep { $_ eq $v } @tr) && !$d->{cdrom};
    push @cor, $d->{src} if $d->{nfs};
    $exp{dbsrc} = $d->{src} if $d->{dbdata};
    $exp{logsrc} = $d->{src} if $d->{logdata};
  }
  push @L, "    <interface type='network'>", "      <source network='default'/>", "      <model type='virtio'/>", "    </interface>",
           "  </devices>", "</domain>";
  open my $f, '>', "$V/domains/$v.xml"; print $f join("\n", @L), "\n"; close $f;
}
mkdir "$V/iso"; system("truncate -s 4M $V/iso/tools-2024.iso");
system("cp $V/domains/*.xml /var/tmp/.lab_disk_orig/");
open my $t, '>', "$V/ticket.txt";
print $t "디스크 설정 정리 메모\n"
 . "- VM 정의: $V/domains/*.xml (실제 서버라면 virsh edit 로 고친다), 이미지: $I\n"
 . "- DB VM($db)의 데이터 디스크(vdb): 쓰기 오류가 나면 VM 을 멈춘다(데이터를 지키려고). 읽기 오류는 게스트에 알린다\n"
 . "- 로그 VM($log)의 로그 디스크(vdb): 호스트 공간이 가득 찼을 때만 VM 을 멈추고(공간을 비운 뒤 다시 돌린다), 그 밖의 오류는 게스트에 알린다\n"
 . "- 각 VM 의 swap 디스크(*-swap.raw)와 임시 디스크(*-scratch.raw)는 VM 스냅샷에 넣지 않는다\n"
 . "- 교육용 VM(" . join(', ', sort @tr) . ")은 실습이 끝나 VM 이 꺼지면 하드디스크가 처음 상태로 돌아가야 한다\n"
 . "- $N 은 사무동 NAS 의 NFS 마운트다. 느려서, 여기 있는 골든 이미지를 백킹으로 읽는 디스크는 한 번 읽은 블록을 이미지에 복사해 두게 한다\n";
close $t;
sub dump_list { my ($n, @a) = @_; open my $o, '>', "/var/tmp/.lab_disk_$n"; print $o map { "$_\n" } sort @a; close $o }
dump_list('dups', @dups); dump_list('snapno', @snapno); dump_list('trans', @trans); dump_list('cor', @cor);
dump_list('db', $exp{dbsrc}); dump_list('log', $exp{logsrc});
'''

CK = r'''use strict; use warnings; use Digest::MD5 qw(md5_hex);
sub slurp { local $/; open my $f, '<', $_[0] or return undef; my $t = <$f>; close $f; $t }
sub list { my $t = slurp("/var/tmp/.lab_disk_$_[0]") // exit 1; grep { length } split /\n/, $t }
my @files = map { s{.*/}{}r } glob('/var/tmp/.lab_disk_orig/*.xml'); exit 1 unless @files;
# 정규화: 따옴표·공백을 맞추고, 이 문제가 바꿀 속성·요소를 뺀다
sub canon { my ($t, $attrs, $drop) = @_; my @o;
  for my $l (split /\n/, $t) { $l =~ s/"/'/g; $l =~ s/^\s+|\s+$//g; $l =~ s/\s+/ /g; $l =~ s{\s*/>}{/>};
    for my $a (@$attrs) { $l =~ s/\s+$a='[^']*'//g } next if !length $l; next if $drop && $l =~ $drop; push @o, $l } md5_hex(join "\n", @o) }
sub same { my ($attrs, $drop) = @_; for my $f (@files) { my $c = slurp("/srv/vm/domains/$f") // exit 1;
  exit 1 unless canon($c, $attrs, $drop) eq canon(slurp("/var/tmp/.lab_disk_orig/$f"), $attrs, $drop) } }
sub disks { my @r; for my $f (@files) { my $t = slurp("/srv/vm/domains/$f") // exit 1; $t =~ s/"/'/g;
  while ($t =~ /(<disk\b[^>]*>)(.*?)<\/disk>/gs) { my ($o, $b) = ($1, $2); my %h;
    ($h{snap}) = $o =~ /\bsnapshot\s*=\s*'([^']*)'/; ($h{src}) = $b =~ /<source\s+file\s*=\s*'([^']*)'/; $h{src} //= '';
    my ($drv) = $b =~ /(<driver\b[^>]*>)/; $drv //= '';
    ($h{ep}) = $drv =~ /\berror_policy\s*=\s*'([^']*)'/; ($h{rp}) = $drv =~ /\brerror_policy\s*=\s*'([^']*)'/;
    ($h{cor}) = $drv =~ /\bcopy_on_read\s*=\s*'([^']*)'/; $h{tr} = $b =~ /<transient\s*\/>/ ? 1 : 0; push @r, \%h } } @r }
sub inset { my %s = map { $_ => 1 } list($_[0]); \%s }
'''

C1 = CK + r'''my $g = slurp('/tmp/dup_dev.txt') // exit 1;
$g = join "\n", sort grep { length } map { s/^\s+|\s+$//gr =~ s/\s+/ /gr } split /\n/, $g;
exit($g eq join("\n", list('dups')) ? 0 : 1);'''
C2a = CK + r'''my ($db) = list('db'); for my $d (disks()) { next unless $d->{src} eq $db; exit((($d->{ep} // '') eq 'stop' && ($d->{rp} // '') eq 'report') ? 0 : 1) } exit 1;'''
C2b = CK + r'''my ($lg) = list('log'); for my $d (disks()) { next unless $d->{src} eq $lg; exit((($d->{ep} // '') eq 'enospace' && ($d->{rp} // 'report') eq 'report') ? 0 : 1) } exit 1;'''
C2c = CK + r'''my %k = (list('db'), 1, list('log'), 1); for my $d (disks()) { next if $k{$d->{src}}; exit 1 if defined $d->{ep} || defined $d->{rp} } same(['error_policy', 'rerror_policy']); exit 0;'''
C3a = CK + r'''my $s = inset('snapno'); my $n = 0; for my $d (disks()) { my $no = ($d->{snap} // '') eq 'no' ? 1 : 0; exit 1 if $no != ($s->{$d->{src}} ? 1 : 0); $n += $no } exit($n == keys %$s ? 0 : 1);'''
C3b = CK + r'''same(['snapshot']); exit 0;'''
C4a = CK + r'''my $s = inset('trans'); my $n = 0; for my $d (disks()) { exit 1 if $d->{tr} != ($s->{$d->{src}} ? 1 : 0); $n += $d->{tr} } exit($n == keys %$s ? 0 : 1);'''
C4b = CK + r'''same([], qr{^<transient/>$}); exit 0;'''
C5a = CK + r'''my $s = inset('cor'); my $n = 0; for my $d (disks()) { my $on = ($d->{cor} // 'off') eq 'on' ? 1 : 0; exit 1 if $on != ($s->{$d->{src}} ? 1 : 0); $n += $on } exit($n == keys %$s ? 0 : 1);'''
C5b = CK + r'''same(['copy_on_read']); exit 0;'''

SETUP = pl(GEN)

b = SetBuilder(1388, 'VM 디스크 설정 고치기: 겹친 target 이름, 오류가 나면 멈출 디스크, 스냅샷에서 뺄 디스크, 끄면 되돌아가는 디스크, 느린 백킹을 읽는 디스크',
               '앞 퀴즈에서 본 disk 요소와 driver 옵션(target dev, error_policy·rerror_policy, snapshot, transient, copy_on_read)을 VM 정의 파일 여러 개에서 직접 읽고 고칩니다. '
               '한 VM 안에서 겹친 장치 이름을 찾고, 디스크 오류가 났을 때 VM 이 멈출지 게스트에 알릴지 정하고, 스냅샷에서 뺄 디스크·끄면 되돌아갈 디스크를 표시하고, '
               '진짜 qemu-img 로 백킹 위치를 확인해 느린 NFS 를 읽는 디스크에 copy_on_read 를 켭니다. 샌드박스에는 libvirt 가 없어 정의 파일로 합니다.',
               'linux', '가상화', 72, 0, '💽',
               [{"title": "libvirt: Domain XML — Hard drives, floppy disks, CDROMs", "url": "https://libvirt.org/formatdomain.html#hard-drives-floppy-disks-cdroms"},
                {"title": "qemu-img 문서", "url": "https://www.qemu.org/docs/master/tools/qemu-img.html"}], 1388)
b.use_case = 'VM 정의를 복사해 만들다 디스크 이름이 겹치거나, 스토리지 장애·공간 부족 때 VM 이 어떻게 움직일지, 스냅샷·교육용 VM·느린 NAS 를 디스크마다 따로 정해야 할 때 도메인 XML 로 바로 고칠 수 있어요.'

INTRO = (f'`{V}/ticket.txt` 에 정리 메모가 있습니다. VM 정의는 `{V}/domains/*.xml` 이고(실제 서버라면 `virsh edit`), 디스크 하나는 `<disk …>` 부터 `</disk>` 까지입니다. '
         '디스크는 `<source file=…>` 의 경로로 가리킵니다. 정의 파일은 `vi` 나 `sed` 로 고치고, 메모에 없는 디스크와 다른 줄은 그대로 둡니다.\n\n')

# 1
b.nt('한 VM 안에서 target 이름이 겹친 디스크 찾기',
     INTRO + '정의 파일을 복사해 디스크를 붙이다가, 한 VM 안에서 두 디스크가 같은 `<target dev=…>` 이름을 쓰게 된 곳이 있습니다(libvirt 는 이런 정의를 `target \'sda\' duplicated` 오류로 받지 않습니다). '
     '겹친 곳마다 `VM이름 장치이름` 을 한 줄씩 정렬해 `/tmp/dup_dev.txt` 에 쓰세요. 서로 다른 VM 이 같은 이름(`vda` 등)을 쓰는 것은 겹친 것이 아닙니다.',
     '파일마다 target 의 dev 값만 뽑아 `sort | uniq -d` 하면 그 파일 안에서 두 번 이상 나온 이름이 남습니다. bus 가 달라도 이름이 같으면 겹친 것입니다.',
     r'''cd /srv/vm/domains; grep -n "<target dev" *.xml
for f in *.xml; do
  n=$(sed -n 's:.*<name>\(.*\)</name>.*:\1:p' $f)
  sed -n "s/.*<target dev='\([^']*\)'.*/\1/p" $f | sort | uniq -d | sed "s/^/$n /"
done | sort > /tmp/dup_dev.txt
cat /tmp/dup_dev.txt

# target dev 는 게스트 안의 실제 이름을 보장하지 않는 "순서 힌트" 지만, 한 VM 안에서는 서로 달라야 한다
# 고칠 때는 비어 있는 다음 이름(vdc, sdb 처럼)을 준다. 실제 서버라면 virsh domblklist VM이름 으로 Target 목록을 본다''',
     SETUP,
     [chk('겹친 VM 과 장치 이름 목록이 맞다', pl(C1))])

# 2
b.nt('디스크 오류가 나면 멈출지 게스트에 알릴지 정하기',
     INTRO + 'ticket 의 DB VM 데이터 디스크와 로그 VM 로그 디스크에 **디스크 오류가 났을 때의 동작**을 넣으세요. 두 디스크의 `<driver>` 에 속성을 더합니다.\n\n'
     '- `error_policy` 는 오류가 나면 할 일입니다: `stop`(VM 을 멈춤), `report`(게스트에 알림), `ignore`(무시), `enospace`(호스트 공간이 찼을 때만 멈추고 다른 오류는 알림)\n'
     '- `rerror_policy` 를 따로 주면 **읽기** 오류에는 그것을 씁니다. 없으면 `error_policy` 가 읽기·쓰기 모두에 쓰입니다\n'
     '- 이미 있는 `cache`·`io` 속성은 그대로 둡니다',
     '쓰기와 읽기를 다르게 다뤄야 하는 디스크가 어느 것인지 메모에서 가려 보세요. `enospace` 는 읽기 오류에는 쓸 수 없습니다. '
     '특정 디스크의 driver 줄만 고치려면 sed 의 범위 `/<disk/,/<\\/disk>/` 를 쓰거나 vi 로 그 줄을 고칩니다.',
     r'''cd /srv/vm; cat ticket.txt
db=$(sed -n 's/.*DB VM(\([^)]*\)).*/\1/p' ticket.txt); lg=$(sed -n 's/.*로그 VM(\([^)]*\)).*/\1/p' ticket.txt)
grep -n -A1 "<disk" domains/$db.xml domains/$lg.xml
# DB: 데이터 디스크(-data.raw) 의 driver 줄. 쓰기 오류면 멈추고, 읽기 오류는 알린다
sed -i "/<disk/{N;s#\(<driver name='qemu' type='raw' cache='none' io='native'\)/>#\1 error_policy='stop' rerror_policy='report'/>#}" domains/$db.xml
# 로그: -logs.qcow2 디스크. 공간이 찼을 때만 멈춘다
sed -i "/<driver name='qemu' type='qcow2'\/>/{N;s#<driver name='qemu' type='qcow2'/>\(\n *<source file='[^']*-logs.qcow2'/>\)#<driver name='qemu' type='qcow2' error_policy='enospace'/>\1#}" domains/$lg.xml
grep -n "error_policy" domains/*.xml

# DB 는 쓰기 오류를 게스트에 넘기면 DB 가 일부만 쓰인 채 계속 돌 수 있다. 멈춰 두면 스토리지를 고친 뒤 virsh resume 으로 이어 간다
# 읽기 오류까지 멈추게 하면 읽기 한 번 실패로 DB 전체가 멈춘다. 그래서 읽기는 rerror_policy='report' 로 게스트(DB)가 처리하게 한다
# 실제 서버에서 멈춘 VM 은 virsh domstate --reason 에 paused (I/O error) 로 보인다''',
     SETUP,
     [chk('DB 데이터 디스크는 쓰기 오류면 멈추고 읽기 오류는 알린다', pl(C2a)),
      chk('로그 디스크는 공간이 찼을 때만 멈춘다', pl(C2b)),
      chk('다른 디스크와 다른 줄은 그대로다', pl(C2c))])

# 3
b.nt('swap·임시 디스크를 스냅샷에서 빼기',
     INTRO + 'ticket 대로 VM 마다 swap 디스크(`*-swap.raw`)와 임시 디스크(`*-scratch.raw`)는 **VM 스냅샷에 넣지 않게** 표시하세요. '
     '`<disk>` 여는 태그에 `snapshot` 속성을 더합니다. 다른 디스크는 지금처럼 둡니다.',
     '퀴즈에서 본 snapshot 속성의 값 가운데 "이 디스크는 스냅샷에 참여하지 않는다" 는 값을 고르세요. '
     '`<disk …>` 줄 바로 다음 다음 줄에 source 가 있으니, sed 로 `<disk` 줄부터 몇 줄을 함께 읽어(`N`) source 가 맞을 때만 고칠 수 있습니다.',
     r'''cd /srv/vm/domains; grep -n -B2 -- "-swap.raw\|-scratch.raw" *.xml
sed -i "/<disk type='file' device='disk'>/{N;N;/-swap\.raw'\|-scratch\.raw'/s/<disk type='file' device='disk'>/<disk type='file' device='disk' snapshot='no'>/}" *.xml
grep -n -A2 "snapshot=" *.xml

# snapshot='no' 인 디스크는 스냅샷을 만들 때 기본으로 빠진다. 되돌려도 swap·임시 디스크는 그대로라 되돌릴 일이 없는 데이터만 둔다
# 실제 서버에서는 virsh snapshot-create-as VM이름 이름 --disk-only --diskspec vdc,snapshot=no 처럼 한 번만 뺄 수도 있다''',
     SETUP,
     [chk('swap·임시 디스크만 스냅샷에서 빠졌다', pl(C3a)),
      chk('정의 파일의 다른 부분은 그대로다', pl(C3b))])

# 4
b.nt('교육용 VM 의 디스크를 끌 때마다 처음으로 되돌리기',
     INTRO + 'ticket 의 교육용 VM 은 실습이 끝나 VM 이 꺼지면 하드디스크가 처음 상태로 돌아가야 합니다. 그 VM 들의 **하드디스크(`device=\'disk\'`) 마다** '
     '`<disk>` 안에 `<transient/>` 한 줄을 넣으세요. CD-ROM 과 다른 VM 의 디스크는 그대로 둡니다.',
     'transient 는 "게스트가 끝나면 바뀐 내용을 되돌린다" 는 표시입니다. sed 의 `a` 명령으로 교육용 VM 파일의 하드디스크 `<target …>` 줄 뒤에 한 줄을 더할 수 있는데, '
     'CD-ROM 의 target 줄은 빼야 합니다(CD-ROM 은 bus 가 `sata` 입니다).',
     r'''cd /srv/vm; grep "교육용" ticket.txt
for v in $(sed -n 's/.*교육용 VM(\([^)]*\)).*/\1/p' ticket.txt | tr -d ','); do
  sed -i "/<target dev='[^']*' bus='virtio'\/>/a\\      <transient/>" domains/$v.xml
  grep -n -B4 "transient" domains/$v.xml
done

# QEMU 는 VM 이 뜰 때 원본 위에 임시 오버레이(원본경로.TRANSIENT-VM이름)를 만들어 쓰고, VM 이 끝나면 버린다. 원본 이미지는 바뀌지 않는다
# libvirt 문서는 transient 디스크가 있으면 마이그레이션·스냅샷·블록 작업이 막힐 수 있다고 한다. 교육용처럼 되돌리는 것이 목적인 VM 에만 쓴다
# 같은 원본을 여러 VM 이 transient 로 함께 쓰려면 shareBacking='yes' 를 더한다''',
     SETUP,
     [chk('교육용 VM 의 하드디스크에만 transient 가 있다', pl(C4a)),
      chk('정의 파일의 다른 부분은 그대로다', pl(C4b))])

# 5
b.nt('느린 NFS 의 골든 이미지를 읽는 디스크에 copy_on_read 켜기',
     INTRO + 'ticket 대로 백킹 파일(골든 이미지)이 `/mnt/nfs-golden` 에 있는 디스크는, 한 번 읽은 블록을 이미지 파일에 복사해 두게 하세요(`<driver>` 에 `copy_on_read=\'on\'`). '
     '어느 디스크가 어느 골든 이미지 위에 있는지는 정의 파일에 없으니, 이미지 파일을 **qemu-img 로 직접** 보세요. 다른 디스크는 그대로 둡니다.',
     '`qemu-img info 이미지` 의 `backing file:` 줄이 백킹 파일 경로입니다. 해당하는 이미지 경로를 모은 뒤, 그 경로가 source 인 디스크의 driver 줄을 고칩니다'
     '(driver 줄 바로 다음 줄이 source 입니다).',
     r'''cd /srv/vm
for f in images/*.qcow2; do echo "$f: $(qemu-img info $f | sed -n 's/^backing file: //p')"; done
for f in $(for i in images/*.qcow2; do qemu-img info $i | grep -q '^backing file: /mnt/nfs-golden/' && echo $i; done); do
  p=/srv/vm/$f
  sed -i "/<driver /{N;s#\(<driver [^>]*\)/>\(\n *<source file='$p'/>\)#\1 copy_on_read='on'/>\2#}" domains/*.xml
done
grep -n -A1 "copy_on_read" domains/*.xml

# copy_on_read 는 백킹에서 읽은 블록을 위 이미지에 써 두어, 같은 곳을 다시 읽을 때 느린 NFS 까지 가지 않게 한다. 대신 이미지가 그만큼 커진다
# 로컬 디스크의 골든 이미지를 읽는 디스크에는 이득이 적다. 처음부터 다 옮겨 오려면 꺼진 VM 에서 qemu-img rebase(백킹 바꾸기)나 convert 로 펴는 방법도 있다''',
     SETUP,
     [chk('NFS 의 골든 이미지를 읽는 디스크에만 copy_on_read 가 켜져 있다', pl(C5a)),
      chk('정의 파일의 다른 부분은 그대로다', pl(C5b))])

b.choice('DB 디스크의 읽기 오류까지 멈추게 하면',
         'DB VM 의 데이터 디스크에 `error_policy=\'stop\'` 만 넣고 `rerror_policy` 는 넣지 않았습니다. 스토리지에서 **읽기** 오류가 한 번 나면 어떻게 될까요?',
         'rerror_policy 가 없을 때 error_policy 가 어디까지 쓰이는지 떠올려 보세요.',
         ['VM 이 멈춘다', '게스트 DB 에 읽기 오류로 전달된다', '읽기 오류는 늘 무시된다', '호스트 공간이 찼을 때만 멈춘다'], 0,
         '`rerror_policy` 가 없으면 `error_policy` 가 읽기·쓰기 오류 모두에 쓰여, 읽기 오류에도 VM 이 멈춥니다. 읽기 오류를 게스트에 알리려면 `rerror_policy=\'report\'` 를 따로 줍니다. '
         '`enospace` 는 공간이 찼을 때만 멈추는 값이고 읽기 오류에는 쓸 수 없습니다.')

b.fill('스냅샷에 참여하지 않는 디스크',
       'swap 디스크를 VM 스냅샷에서 빼려고 `<disk>` 여는 태그에 속성을 더했습니다. 빈칸을 고르세요.',
       '퀴즈 462 의 snapshot 값 가운데 "불참" 을 뜻하는 것입니다.',
       "<disk type='file' device='disk' snapshot='{0}'>",
       ['no', 'external', 'internal', 'manual'], [0],
       '`snapshot=\'no\'` 는 이 디스크가 스냅샷에 참여하지 않는다는 뜻입니다. `internal` 은 qcow2 안에 함께 저장, `external` 은 별도 파일로 분리, `manual` 은 libvirt 가 관리하지 않는 스토리지를 사용자가 직접 처리한다는 뜻입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/vm/domains

# VM 마다 두 번 나온 target 이름만 본다. 파일 이름이 VM 이름이다
for f in *.xml; do echo $f; grep -o "target dev='[^']*'" $f | sort | uniq -d; done

cat > /tmp/dup_dev.txt <<'EOF'
web01 sda
web03 vdc
EOF

# target dev 는 게스트 안의 실제 이름을 보장하지 않는 "순서 힌트" 지만, 한 VM 안에서는 서로 달라야 한다
# 고칠 때는 비어 있는 다음 이름(vdc, sdb 처럼)을 준다. 실제 서버라면 virsh domblklist VM이름 으로 Target 목록을 본다''',
    2: EX + '''cd /srv/vm
cat ticket.txt

# vi 로 두 정의를 고친다. DB 데이터 디스크: 쓰기 오류면 멈추고, 읽기 오류는 게스트에 알린다
```edit /srv/vm/domains/db02.xml
-      <driver name='qemu' type='raw' cache='none' io='native'/>
+      <driver name='qemu' type='raw' cache='none' io='native' error_policy='stop' rerror_policy='report'/>
```

# 로그 디스크: 호스트 공간이 찼을 때만 멈춘다
```edit /srv/vm/domains/log01.xml
-      <driver name='qemu' type='qcow2'/>
+      <driver name='qemu' type='qcow2' error_policy='enospace'/>
       <source file='/srv/vm/images/log01-logs.qcow2'/>
```

# DB 는 쓰기 오류를 게스트에 넘기면 DB 가 일부만 쓰인 채 계속 돌 수 있다. 멈춰 두면 스토리지를 고친 뒤 virsh resume 으로 이어 간다
# 읽기 오류까지 멈추게 하면 읽기 한 번 실패로 DB 전체가 멈춘다. 그래서 읽기는 rerror_policy='report' 로 게스트(DB)가 처리하게 한다
# 실제 서버에서 멈춘 VM 은 virsh domstate --reason 에 paused (I/O error) 로 보인다''',
    4: EX + '''cd /srv/vm
grep 교육용 ticket.txt
grep -e 'device=' -e '<target dev' domains/train11.xml domains/train19.xml

# 이 VM 들의 하드디스크는 target 줄에 bus='virtio' 가 있다. 그 줄 아래에 한 줄씩 넣는다. vi 로 넣어도 된다
sed -i "/<target dev=.*bus='virtio'/a \\\\      <transient/>" domains/train11.xml domains/train19.xml
grep -B4 '<transient' domains/train11.xml domains/train19.xml

# QEMU 는 VM 이 뜰 때 원본 위에 임시 오버레이(원본경로.TRANSIENT-VM이름)를 만들어 쓰고, VM 이 끝나면 버린다. 원본 이미지는 바뀌지 않는다
# libvirt 문서는 transient 디스크가 있으면 마이그레이션·스냅샷·블록 작업이 막힐 수 있다고 한다. 교육용처럼 되돌리는 것이 목적인 VM 에만 쓴다
# 같은 원본을 여러 VM 이 transient 로 함께 쓰려면 shareBacking='yes' 를 더한다''',
    5: EX + '''cd /srv/vm
cat ticket.txt

# 이미지마다 백킹 파일을 본다. /mnt/nfs-golden 으로 시작하는 것이 대상이다
for i in images/*.qcow2; do echo $i; qemu-img info $i | grep '^backing file:'; done

# 그 이미지를 쓰는 디스크의 driver 줄 번호를 본다. source file 바로 위 줄이다
grep -n -B1 'source file' domains/*.xml

# 그 번호의 driver 줄에만 넣는다. vi 로 고쳐도 된다
sed -i "12s|/>| copy_on_read='on'/>|" domains/api02.xml
sed -i "12s|/>| copy_on_read='on'/>|" domains/ci01.xml
sed -i "12s|/>| copy_on_read='on'/>|" domains/web03.xml
grep -A1 copy_on_read domains/*.xml

# copy_on_read 는 백킹에서 읽은 블록을 위 이미지에 써 두어, 같은 곳을 다시 읽을 때 느린 NFS 까지 가지 않게 한다. 대신 이미지가 그만큼 커진다
# 로컬 디스크의 골든 이미지를 읽는 디스크에는 이득이 적다. 처음부터 다 옮겨 오려면 꺼진 VM 에서 qemu-img rebase(백킹 바꾸기)나 convert 로 펴는 방법도 있다''',
}, vi=[2])

if __name__ == '__main__':
    preview(b)
