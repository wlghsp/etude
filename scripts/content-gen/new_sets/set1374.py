import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1374: 스토리지 단원 21(스토리지 기초) 쉬운 실습 — 퀴즈 440(mdadm 으로 RAID 만들기)·441(mdadm 으로 배열 운영하기) 바로 뒤, 1027 앞에 둔다.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 스토리지 실습 비율(35.6%)이 다른 비공개 분야보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조": 440 의 create 옵션(수준·장치 수·스페어·chunk), 441 의 --fail·--remove 로 디스크 교체,
#   메타데이터 버전(슈퍼블록 위치), zero-superblock, write-mostly 를 손으로 해 본다. 빈칸은 441:11(zero-superblock)과 겹치지 않게 --replace … --with.
# 겹침 점검(분야 전체 실습 제목 + new_sets·migrations 를 mdadm, --create, --add, --remove, --fail, zero-superblock, write-mostly, writemostly, metadata, a92b4efc,
#   슈퍼블록, 스페어, chunk 로 grep):
#   580(mdstat 의 [U_]·(F) 로 장애 배열·디스크 찾기, mdadm --detail 읽기), 598:5(성능 저하 RAID 읽기), 1013(mdadm.conf 를 바뀐 배열에 맞추기, Events 로 뒤처진 디스크,
#   --examine 출력의 Magic 줄은 샘플에만), 1027(손으로 RAID 0·5 되살리기, chunk 와 디스크 순서 추측), 1272:3(다음에 잃으면 끝나는 디스크), 623(용량 계산).
#   겹치지 않게: 1 장애 디스크를 빼고 새 디스크를 넣는 명령(580·598 은 찾기만), 2 디스크 이미지의 실제 바이트에서 슈퍼블록 위치로 메타데이터 버전 가리기,
#   3 지금 배열과 무관한 옛 슈퍼블록만 지우는 대상 고르기, 4 요구대로 --create 명령 쓰기, 5 느린 디스크에 write-mostly 붙이기.
# 샌드박스 linux: mdadm·md 커널 모듈을 쓸 수 없어(비특권) 명령은 파일에 적고, /proc/mdstat·lsblk·--examine 은 현장 출력 사본을 읽는다.
#   2 는 일반 파일(희소 파일)에 슈퍼블록 첫 8바이트(magic a92b4efc, major_version)를 실제 위치에 써 두고 od·grep 으로 찾는다.
#   슈퍼블록 위치: md(4)·mdadm(8) — 0.90 은 장치 끝의 64KiB 경계에서 64KiB 앞, 1.0 은 끝에서 8~12KiB 앞(4KiB 경계), 1.1 은 0, 1.2 는 4KiB.
#   명령 적기 문제는 sudo, 짧은·긴 옵션, = 유무, --manage, 줄 끝 역슬래시(joined)를 받는다. 값·장치 이름은 매번 바뀌고 기대값은 /var/tmp/.lab_*(위협 모델 안).

D = '/srv/md'
PREP = 'set -e\numask 022\nrm -rf /srv/md /var/tmp/.lab_*; mkdir -p /srv/md\ncd /srv/md\n'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def setup(body, retry=False):
    run = 'for i in $(seq 1 30); do bash /var/tmp/.s.sh && break; done' if retry else 'bash /var/tmp/.s.sh'
    return put('/var/tmp/.s.sh', PREP + body) + f' && {run}; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def lines_eq(f, ans):
    """빈 줄을 빼고, 줄마다 공백을 하나로 줄인 목록이 기대값과 같다(순서 무관)"""
    return (f'[ -s /var/tmp/{ans} ] && [ -f {f} ] && [ "$(grep -v "^[[:space:]]*$" {f} | tr -s " \\t" "  " | sed "s/^ //; s/ $//" | sort -u)" = "$(sort -u /var/tmp/{ans})" ] '
            f'&& [ "$(grep -cv "^[[:space:]]*$" {f})" = "$(sort -u /var/tmp/{ans} | wc -l)" ]')


# mdadm 명령 줄을 읽는 perl. 줄마다 (배열, 동작, 장치) 사건 목록을 만든다. 주석·빈 줄은 건너뛴다.
PARSE = r'''
sub events { my ($file) = @_; my @ev; open my $fh, "<", $file or return; my $ln = 0;
  while (<$fh>) { s/#.*//; next unless /\S/; $ln++; my @t = split " "; shift @t if $t[0] eq "sudo";
    return ("BAD") unless $t[0] eq "mdadm" || $t[0] eq "/sbin/mdadm" || $t[0] eq "/usr/sbin/mdadm"; shift @t;
    my ($md, $op);
    for (my $i = 0; $i < @t; $i++) { my $x = $t[$i];
      if ($x eq "--manage") { next }
      if ($x =~ m{^/dev/md\d+$} && !defined $md) { $md = $x; next }
      if ($x =~ /^--(fail|set-faulty)$/ || $x eq "-f") { $op = "fail"; next }
      if ($x eq "--remove" || $x eq "-r") { $op = "remove"; next }
      if ($x eq "--add" || $x eq "-a") { $op = "add"; next }
      if ($x =~ /^-/) { $op = "other:$x"; next }
      push @ev, [$ln, $md // "", $op // "", $x] } }
  return @ev }
'''


b = SetBuilder(1374, 'mdadm 배열을 손으로 다루기: 장애 디스크 바꾸는 명령, 바이트로 메타데이터 버전 가리기, 옛 슈퍼블록만 지우기, 요구대로 --create, 느린 디스크에 write-mostly',
               '앞 퀴즈에서 배운 mdadm 의 만들기·교체·메타데이터·zero-superblock·write-mostly 를 현장 자료로 손으로 해 봅니다. '
               '이 실습 환경에서는 RAID 를 실제로 만들 수 없어서, /proc/mdstat·lsblk·--examine 출력 사본을 읽고 실행할 명령을 파일에 적습니다. '
               '메타데이터 버전은 디스크 이미지 파일의 실제 바이트에서 찾습니다.',
               'linux', '스토리지', 21, 635, '🧩',
               [{"title": "mdadm(8)", "url": "https://man7.org/linux/man-pages/man8/mdadm.8.html"},
                {"title": "md(4): 슈퍼블록 형식과 위치", "url": "https://man7.org/linux/man-pages/man4/md.4.html"},
                {"title": "Linux 커널 문서: md (sysfs 의 dev-XXX/state, writemostly)", "url": "https://docs.kernel.org/admin-guide/md.html"}], 1374)
b.use_case = '장애 디스크를 빼고 새 디스크를 넣는 mdadm 명령을 쓰고, 슈퍼블록 위치로 메타데이터 버전을 가리고, 지워도 되는 옛 슈퍼블록만 골라 지울 수 있어요.'

# 1 장애 디스크 교체 명령
S1 = setup(r'''perl -e '
srand();
my @d = map { "sd$_" } ("b" .. "k"); for my $i (reverse 1..$#d) { my $j = int(rand($i + 1)); @d[$i, $j] = @d[$j, $i] }
my @md = ([0, "raid1", 2], [1, "raid5", 4], [2, "raid1", 2]);
my $bad = 1 + int(rand(2)); my %mem; my $fail;
open F, ">mdstat.txt"; print F "Personalities : [raid1] [raid6] [raid5] [raid4]\n";
for my $a (reverse @md) { my ($n, $lvl, $cnt) = @$a; my @m = splice(@d, 0, $cnt); $mem{$n} = [@m];
  my $f = $n == $bad ? int(rand($cnt)) : -1; $fail = "$m[$f]1" if $f >= 0;
  my @parts = map { sprintf("%s1[%d]%s", $m[$_], $_, $_ == $f ? "(F)" : "") } reverse 0 .. $cnt - 1;
  my $blocks = $lvl eq "raid1" ? 976630464 : 2929891392;
  my $st = join("", map { $_ == $f ? "_" : "U" } 0 .. $cnt - 1);
  printf F "md%d : active %s %s\n      %d blocks super 1.2 %s[%d/%d] [%s]\n      bitmap: %d/8 pages [%dKB], 65536KB chunk\n\n",
    $n, $lvl, join(" ", @parts), $blocks, ($lvl eq "raid5" ? "level 5, 512k chunk, algorithm 2 " : ""), $cnt, $cnt - ($f >= 0 ? 1 : 0), $st, 1 + int(rand(3)), 4 + int(rand(8));
}
print F "unused devices: <none>\n"; close F;
my $new = shift @d; my $spare = shift @d;
open F, ">lsblk.txt"; print F "NAME     SIZE TYPE  FSTYPE            MOUNTPOINT\nsda    238.5G disk\n|-sda1     1G part  vfat              /boot/efi\n`-sda2 237.5G part  ext4              /\n";
for my $n (sort { $a <=> $b } keys %mem) { for my $x (@{$mem{$n}}) { next if "${x}1" eq $fail; printf F "%-6s 931.5G disk\n`-%-5s 931.5G part  linux_raid_member\n  `-md%-3d %6s raid%s\n", $x, "${x}1", $n, ($n == 1 ? "2.7T" : "931.4G"), ($n == 1 ? "5" : "1") } }
printf F "%-6s 931.5G disk\n`-%-5s 931.5G part  linux_raid_member\n", substr($fail, 0, -1), $fail;
printf F "%-6s 931.5G disk\n`-%-5s 931.5G part\n", $new, "${new}1";
printf F "%-6s   1.8T disk\n`-%-5s   1.8T part  xfs               /backup\n", $spare, "${spare}1";
close F;
open F, ">/var/tmp/.lab_q1"; print F "/dev/md$bad /dev/$fail /dev/${new}1\n"; close F;
open F, ">note.txt"; print F "새 디스크 /dev/$new 를 꽂고, 다른 멤버와 같은 크기로 파티션 ${new}1 을 만들어 두었습니다(종류: Linux RAID).\n"; close F;
'
''')

b.nt('장애 디스크를 빼고 새 디스크 넣기',
     f'`{D}/mdstat.txt` 는 `/proc/mdstat`, `{D}/lsblk.txt` 는 `lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINT` 출력입니다. 배열 하나에 고장 난 디스크가 있어 새 디스크를 꽂아 두었습니다(`{D}/note.txt`).\n\n'
     f'고장 난 멤버를 배열에서 **빼고**, 새 파티션을 그 배열에 **넣는** mdadm 명령을 순서대로 `{D}/replace.sh` 에 적으세요(실행하지 않습니다). '
     '배열과 장치는 `/dev/md번호`, `/dev/sdX1` 처럼 전체 경로로 씁니다. 다른 멤버나 다른 배열은 건드리지 않습니다.',
     '`/proc/mdstat` 에서 `(F)` 가 붙은 멤버가 고장 난 디스크이고, 줄 맨 앞이 그 배열 이름입니다. 관리 모드에서는 `mdadm /dev/mdN --remove 장치` 처럼 배열 뒤에 동작과 장치를 적고, '
     '넣을 때는 `--add` 를 씁니다. 이미 faulty 로 표시된 멤버라 `--fail` 은 생략해도 됩니다.',
     f"cd {D}; cat mdstat.txt lsblk.txt note.txt\n"
     "md=$(grep '(F)' mdstat.txt | awk '{print $1}')\n"
     "bad=$(grep '(F)' mdstat.txt | grep -o 'sd[a-z]*1\\[[0-9]*\\](F)' | cut -d'[' -f1)\n"
     "new=$(grep -o '/dev/sd[a-z]*' note.txt | head -1)1\n"
     "echo \"md=$md bad=$bad new=$new\"\n"
     "cat > replace.sh <<EOF\n"
     "mdadm /dev/$md --fail /dev/$bad\n"
     "mdadm /dev/$md --remove /dev/$bad\n"
     "mdadm /dev/$md --add $new\n"
     "EOF\n"
     "cat replace.sh\n\n"
     "# 넣은 뒤에는 cat /proc/mdstat 의 recovery 진행률과 mdadm --detail 의 State 로 재구축을 지켜본다\n"
     "# 고장 난 디스크를 뽑기 전에 ls -l /dev/disk/by-id 나 smartctl -i 로 일련번호를 확인해야 엉뚱한 디스크를 뽑지 않는다",
     S1,
     joined(f'{D}/replace.sh', [
         chk('mdadm 명령만 적었다', f'[ -f {D}/replace.sh ] && perl -e \'{PARSE} my @e = events(shift); exit(!@e || $e[0] eq "BAD")\' {D}/replace.sh'),
         chk('고장 난 멤버를 빼고 새 파티션을 넣는다', f'perl -e \'{PARSE} my @e = events(shift); exit 1 if !@e || $e[0] eq "BAD";'
             ' open A, "/var/tmp/.lab_q1"; my ($md, $bad, $new) = split " ", <A>; my ($rm, $add);'
             ' for my $x (@e) { my ($ln, $m, $op, $dev) = @$x; exit 1 if $m ne $md;'
             '   if ($op eq "fail") { exit 1 unless $dev eq $bad }'
             '   elsif ($op eq "remove") { exit 1 unless $dev eq $bad || $dev eq "failed"; $rm //= $ln }'
             '   elsif ($op eq "add") { exit 1 unless $dev eq $new; $add //= $ln }'
             '   else { exit 1 } }'
             ' exit !(defined $rm && defined $add && $rm <= $add)\' ' + f'{D}/replace.sh')])
)

# 2 바이트로 메타데이터 버전 가리기
S2 = setup(r'''perl -e '
srand();
my @v = ("0.90", "1.0", "1.1", "1.2", (rand() < 0.5 ? "1.2" : "1.0"), "none");
for my $i (reverse 1..$#v) { my $j = int(rand($i + 1)); @v[$i, $j] = @v[$j, $i] }
my @ans;
for my $k (0..$#v) { my $f = "disk" . ($k + 1) . ".img";
  my $size = (40 + int(rand(60))) * 1048576 + 512 * int(rand(4000));   # 섹터 단위로 끝이 들쭉날쭉
  open F, ">", $f; truncate F, $size; close F;
  my $ver = $v[$k]; my $off;
  if ($ver eq "1.1") { $off = 0 } elsif ($ver eq "1.2") { $off = 4096 }
  elsif ($ver eq "1.0") { my $s = int($size / 512) - 16; $s &= ~7; $off = $s * 512 }
  elsif ($ver eq "0.90") { $off = ($size & ~65535) - 65536 }
  if (defined $off) {
    open F, "+<", $f; binmode F; seek F, $off, 0;
    print F pack("V V V V", 0xa92b4efc, ($ver eq "0.90" ? 0 : 1), 0, 0);
    print F pack("C16", map { int(rand(256)) } 1..16);
    close F }
  # 파일시스템 데이터처럼 보이는 바이트를 여기저기 뿌린다
  open F, "+<", $f; binmode F; for (1..6) { seek F, int(rand($size / 4096)) * 4096 + 512, 0; print F pack("C64", map { int(rand(256)) } 1..64) } close F;
  push @ans, "$f $ver\n" }
open F, ">/var/tmp/.lab_q2"; print F @ans; close F;
'
''')

b.nt('슈퍼블록 위치로 메타데이터 버전 가리기',
     f'다른 서버에서 떼어 온 디스크들을 통째로 뜬 이미지가 `{D}/disk1.img`~`disk6.img` 에 있습니다. md 슈퍼블록은 4바이트 magic `a92b4efc` 로 시작하는데, '
     '디스크에는 리틀엔디언이라 **`fc 4e 2b a9`** 순서로 놓입니다. 메타데이터 버전마다 슈퍼블록 위치가 다릅니다(md(4)).\n\n'
     '| 버전 | 슈퍼블록 위치 |\n|---|---|\n'
     '| 1.1 | 장치 맨 앞(0 바이트) |\n| 1.2 | 앞에서 4KiB(4096 바이트) |\n'
     '| 1.0 | 장치 끝에서 8KiB 이상 12KiB 미만 앞(4KiB 경계) |\n| 0.90 | 장치 끝을 64KiB 경계로 내린 곳에서 64KiB 앞 |\n\n'
     '1.0 과 0.90 은 둘 다 끝 쪽이라 위치가 헷갈리면, magic 바로 뒤 4바이트(주 버전)를 봅니다: 1.x 는 `01 00 00 00`, 0.90 은 `00 00 00 00` 입니다.\n\n'
     f'이미지마다 버전을 `{D}/versions.txt` 에 `이미지이름 버전` 으로 한 줄에 하나씩 적으세요(예: `disk1.img 1.2`). 슈퍼블록이 없으면 버전 대신 `none` 이라고 씁니다.',
     '`LC_ALL=C grep -obUaP "\\xfc\\x4e\\x2b\\xa9" 파일` 은 그 바이트가 나온 위치(바이트)를 찍습니다. 같은 일을 `od -A d -t x1 파일 | grep "fc 4e 2b a9"` 로도 할 수 있습니다. '
     '파일 크기는 `stat -c %s` 로, 끝에서 몇 바이트 앞인지는 `크기 - 위치` 로 계산합니다. 특정 위치의 8바이트는 `od -A d -t x1 -j 위치 -N 8 파일` 로 봅니다.',
     f"cd {D}; ls -l disk*.img\n"
     "for f in disk*.img; do\n"
     "  s=$(stat -c %s $f)\n"
     "  o=$(LC_ALL=C grep -obUaP '\\xfc\\x4e\\x2b\\xa9' $f | head -1 | cut -d: -f1)\n"
     "  if [ -z \"$o\" ]; then echo \"$f none\"; continue; fi\n"
     "  major=$(od -A n -t x1 -j $((o + 4)) -N 4 $f | tr -d ' ')\n"
     "  back=$((s - o))\n"
     "  echo \"# $f size=$s at=$o from_end=$back major=$major\" >&2\n"
     "  if [ $o -eq 0 ]; then v=1.1; elif [ $o -eq 4096 ]; then v=1.2; elif [ $major = 00000000 ]; then v=0.90; else v=1.0; fi\n"
     "  echo \"$f $v\"\n"
     "done > versions.txt\n"
     "cat versions.txt\n\n"
     "# 1.0·0.90 은 슈퍼블록이 끝에 있어서 RAID1 멤버 하나를 따로 꺼내도 파일시스템이 맨 앞부터 보인다. 그래서 예전에는 /boot 에 1.0 을 썼다\n"
     "# 그 대신 멤버 하나를 RAID 없이 마운트해 쓰면 두 사본이 어긋나니 조심한다. 1.2 가 mdadm 의 기본값이다",
     S2,
     [chk('이미지마다 버전이 맞다', lines_eq(f'{D}/versions.txt', '.lab_q2'))])

# 3 옛 슈퍼블록만 지우기
S3 = setup(r'''perl -e '
srand();
sub uuid { join(":", map { sprintf("%08x", int(rand(2**32))) } 1..4) }
my @cur = (uuid(), uuid()); my @old = (uuid(), uuid());
my @d = map { "sd$_" } ("b" .. "j"); for my $i (reverse 1..$#d) { my $j = int(rand($i + 1)); @d[$i, $j] = @d[$j, $i] }
open C, ">mdadm.conf"; print C "# /etc/mdadm/mdadm.conf (이 서버)\nHOMEHOST <system>\nMAILADDR root\n";
printf C "ARRAY /dev/md/0  metadata=1.2 UUID=%s name=stor07:0\nARRAY /dev/md/1  metadata=1.2 UUID=%s name=stor07:1\n", @cur; close C;
my @role = ("c0", "c0", "c1", "c1", "c1", "o0", "o0", "o1", "none");
for my $i (reverse 1..$#role) { my $j = int(rand($i + 1)); @role[$i, $j] = @role[$j, $i] }
my (@ans, %slot);
open E, ">examine.txt";
for my $i (0..$#d) { my $dev = "/dev/$d[$i]1"; my $r = $role[$i];
  print E "# mdadm --examine $dev\n";
  if ($r eq "none") { print E "mdadm: No md superblock detected on $dev.\n\n"; next }
  my ($u, $name, $lvl, $n) = $r eq "c0" ? ($cur[0], "stor07:0", "raid1", 2) : $r eq "c1" ? ($cur[1], "stor07:1", "raid5", 3)
                           : $r eq "o0" ? ($old[0], "stor02:0", "raid1", 2) : ($old[1], "stor02:3", "raid5", 3);
  push @ans, "$dev\n" if $r =~ /^o/;
  my $role = $slot{$r}++;
  printf E "%s:\n          Magic : a92b4efc\n        Version : 1.2\n    Feature Map : 0x1\n     Array UUID : %s\n           Name : %s\n  Creation Time : %s\n     Raid Level : %s\n   Raid Devices : %d\n\n",
    $dev, $u, $name, ($r =~ /^o/ ? "Thu Jun 13 09:41:07 2019" : "Mon Mar  3 14:22:51 2025"), $lvl, $n;
  printf E " Avail Dev Size : 1953257472 sectors (931.39 GiB 1000.07 GB)\n    Data Offset : 264192 sectors\n   Super Offset : 8 sectors\n          State : clean\n    Device UUID : %s\n\n    Update Time : %s\n         Events : %d\n\n   Device Role : Active device %d\n\n",
    uuid(), ($r =~ /^o/ ? "Fri Nov  8 17:03:12 2024" : "Mon Dec 21 03:00:0" . int(rand(10)) . " 2026"), 100 + int(rand(9000)), $role;
}
close E;
open F, ">/var/tmp/.lab_q3"; print F sort @ans; close F;
'
''')

b.nt('지금 배열과 무관한 옛 슈퍼블록만 지우기',
     f'이 서버(stor07)에 퇴역한 서버의 디스크를 몇 장 옮겨 꽂았습니다. 옛 디스크에 남은 md 슈퍼블록이 부팅 때 엉뚱한 배열로 조립되지 않게 지우려 합니다. '
     f'이 서버의 배열 설정은 `{D}/mdadm.conf`, 파티션마다 `mdadm --examine` 을 한 결과는 `{D}/examine.txt` 에 있습니다.\n\n'
     f'**이 서버의 배열(mdadm.conf 의 UUID)에 속하지 않는** 슈퍼블록이 남은 파티션만 골라, 그 슈퍼블록을 지우는 `mdadm --zero-superblock 장치` 명령을 `{D}/wipe.sh` 에 적으세요(실행하지 않습니다). '
     '지금 배열의 멤버는 절대 넣으면 안 되고, 슈퍼블록이 없는 파티션도 넣지 않습니다. 한 줄에 장치 여럿을 적어도 됩니다.',
     '`mdadm.conf` 의 `UUID=` 값과 examine 의 `Array UUID` 를 맞춰 봅니다. awk 로 examine 을 읽으며 장치 이름(`/dev/...:` 줄)을 기억했다가 `Array UUID` 줄에서 비교하면 됩니다.',
     f"cd {D}; cat mdadm.conf; grep -E '^/dev|Array UUID|Name|No md' examine.txt\n"
     "grep -o 'UUID=[0-9a-f:]*' mdadm.conf | cut -d= -f2 > /tmp/cur-uuids\n"
     "awk 'NR == FNR {cur[$1] = 1; next} /^\\/dev\\/.*:$/ {dev = substr($1, 1, length($1) - 1)} /Array UUID/ && !($4 in cur) {print \"mdadm --zero-superblock \" dev}' /tmp/cur-uuids examine.txt > wipe.sh\n"
     "cat wipe.sh\n\n"
     "# 지우기 전에 그 디스크에 남길 데이터가 없는지, 장치 이름이 정말 옮겨 온 디스크인지(일련번호) 한 번 더 본다. 지운 슈퍼블록은 되돌리기 어렵다\n"
     "# 옛 배열이 이미 자동으로 조립돼 있으면 먼저 mdadm --stop /dev/md12X 로 멈춰야 지울 수 있다",
     S3,
     [chk('지우는 명령만 적었다', f'[ -f {D}/wipe.sh ] && sed "s/#.*//" {D}/wipe.sh | grep -q "[^[:space:]]" && ! sed "s/#.*//" {D}/wipe.sh | grep -v "^[[:space:]]*$" | grep -vqE "^[[:space:]]*(sudo[[:space:]]+)?(/(usr/)?sbin/)?mdadm[[:space:]]+--zero-superblock([[:space:]]+/dev/sd[a-z]+[0-9]+)+[[:space:]]*$"'),
      chk('지우는 대상이 옛 배열의 멤버와 같다', f'[ "$(sed "s/#.*//" {D}/wipe.sh | tr -s " \\t" "\\n\\n" | grep "^/dev/" | sort -u)" = "$(cat /var/tmp/.lab_q3)" ] '
          f'&& [ "$(sed "s/#.*//" {D}/wipe.sh | tr -s " \\t" "\\n\\n" | grep -c "^/dev/")" = "$(wc -l < /var/tmp/.lab_q3)" ]')])

# 4 요구대로 --create
S4 = setup(r'''perl -e '
srand();
my @plans = (["raid10", 4, 1], ["raid6", 5, 1], ["raid5", 4, 1], ["raid10", 6, 0], ["raid6", 6, 0], ["raid5", 3, 1]);
my ($lvl, $n, $sp) = @{$plans[int(rand(@plans))]}; my $chunk = (64, 128, 256, 1024)[int(rand(4))]; my $md = 3 + int(rand(6));
my @d = map { "sd$_" } ("b" .. "m"); for my $i (reverse 1..$#d) { my $j = int(rand($i + 1)); @d[$i, $j] = @d[$j, $i] }
my @free = sort splice(@d, 0, $n + $sp);
my %use; $use{$d[0]} = ["xfs", "/data"]; $use{$d[1]} = ["linux_raid_member", ""]; $use{$d[2]} = ["linux_raid_member", ""]; $use{$d[3]} = ["LVM2_member", ""];
open F, ">lsblk.txt"; print F "NAME    SIZE TYPE FSTYPE            MOUNTPOINT\nsda   238.5G disk\n`-sda1 238.5G part ext4              /\n";
for my $x (sort (@free, @d[0..3])) {
  if ($use{$x}) { printf F "%-5s   3.6T disk\n`-%-4s  3.6T part %-17s %s\n", $x, "${x}1", @{$use{$x}} }
  else { printf F "%-5s   3.6T disk\n", $x } }
close F;
open F, ">request.txt";
printf F "[요청] 새 배열 /dev/md%d 를 만들어 주세요.\n- RAID 수준: %s\n- 배열에서 동작할 디스크(스페어 제외, 패리티·미러 몫 포함): %d장\n%s- chunk: %dKiB\n- 쓸 디스크: 파티션도 파일시스템도 없는 빈 디스크 전부(통째로 쓴다)\n",
  $md, $lvl, $n, ($sp ? "- 핫 스페어: ${sp}장\n" : "- 핫 스페어: 없음\n"), $chunk;
close F;
open F, ">/var/tmp/.lab_q4"; print F "/dev/md$md $lvl $n $sp $chunk ", join(",", map { "/dev/$_" } @free), "\n"; close F;
'
''')

CREATE_OK = r'''perl -e '
open A, "/var/tmp/.lab_q4"; my ($md, $lvl, $n, $sp, $chunk, $devs) = split " ", <A>; (my $lnum = $lvl) =~ s/^raid//;
open F, shift; my @l = grep { /\S/ } map { s/#.*//r } <F>; exit 1 unless @l == 1;
my @t = split " ", $l[0]; shift @t if $t[0] eq "sudo"; exit 1 unless $t[0] =~ m{^(/(usr/)?sbin/)?mdadm$}; shift @t;
my (%o, @pos, $create);
for (my $i = 0; $i < @t; $i++) { my $x = $t[$i];
  if ($x =~ /^-C([vR]*)$/ || $x eq "--create") { $create = 1; next }
  if ($x =~ /^-[vR]+$/) { next }
  if ($x =~ /^--(level|raid-devices|spare-devices|chunk|metadata|name|bitmap|layout|homehost)=(.*)$/) { $o{$1} = $2; next }
  if ($x =~ /^--(level|raid-devices|spare-devices|chunk|metadata|name|bitmap|layout|homehost)$/) { $o{$1} = $t[++$i]; next }
  my %s = (l => "level", n => "raid-devices", x => "spare-devices", c => "chunk", e => "metadata", N => "name", b => "bitmap", p => "layout");
  if ($x =~ /^-([lnxcebNp])(.*)$/) { my $v = $2 ne "" ? $2 : $t[++$i]; $v =~ s/^=//; $o{$s{$1}} = $v; next }
  if ($x =~ /^--(verbose|run|force|assume-clean)$/) { exit 1 if $1 eq "assume-clean"; next }
  if ($x =~ /^-/) { exit 1 }
  push @pos, $x }
exit 1 unless $create && @pos >= 1 && $pos[0] eq $md;
shift @pos;
(my $L = $o{level} // "") =~ s/^raid//; exit 1 unless $L eq $lnum;
exit 1 unless ($o{"raid-devices"} // "") eq $n;
exit 1 unless ($o{"spare-devices"} // "0") eq $sp;
(my $c = lc($o{chunk} // "")) =~ s/k$//; exit 1 unless $c eq $chunk;
exit 1 unless join(",", sort @pos) eq $devs;
exit 0' '''

b.nt('요청대로 --create 명령 쓰기',
     f'새 배열을 만들어 달라는 요청이 `{D}/request.txt` 에, 서버의 디스크 상태가 `{D}/lsblk.txt` 에 있습니다. '
     f'요청을 그대로 만족하는 `mdadm --create` 명령 **한 줄**을 `{D}/create.sh` 에 적으세요(실행하지 않습니다).\n\n'
     '- 배열 장치, RAID 수준, 동작 디스크 수, 핫 스페어 수, chunk 를 모두 옵션으로 적습니다(스페어가 없으면 스페어 옵션은 빼도 됩니다).\n'
     '- 디스크는 `/dev/sdX` 꼴로 하나씩 적습니다. 다른 용도로 쓰는 디스크는 넣으면 안 됩니다.\n'
     '- 메타데이터·이름 같은 다른 옵션은 넣어도 되지만, 동기화를 건너뛰는 `--assume-clean` 은 쓰지 않습니다.',
     '`--level`(`-l`), `--raid-devices`(`-n`), `--spare-devices`(`-x`), `--chunk`(`-c`, KiB 단위) 를 씁니다. `--raid-devices` 는 스페어를 뺀 장수이고, 패리티·미러 몫도 그 안에 들어갑니다. '
     'lsblk 에서 자식 줄(파티션)이 없는 disk 가 빈 디스크입니다.',
     f"cd {D}; cat request.txt lsblk.txt\n"
     "free=$(awk '$3 == \"disk\" {print $1}' lsblk.txt | while read d; do grep -q \"^\\`-$d\" lsblk.txt || echo /dev/$d; done | tr '\\n' ' ')\n"
     "echo \"빈 디스크: $free\"\n"
     "md=$(grep -o '/dev/md[0-9]*' request.txt); lvl=$(sed -n 's/^- RAID 수준: //p' request.txt)\n"
     "n=$(sed -n 's/^- 배열에서 동작할 디스크.*: \\([0-9]*\\)장/\\1/p' request.txt); x=$(sed -n 's/^- 핫 스페어: \\([0-9]*\\)장/\\1/p' request.txt)\n"
     "c=$(sed -n 's/^- chunk: \\([0-9]*\\)KiB/\\1/p' request.txt)\n"
     "echo \"mdadm --create $md --level=$lvl --raid-devices=$n --spare-devices=${x:-0} --chunk=$c $free\" > create.sh\n"
     "cat create.sh\n\n"
     "# 실제로는 만든 뒤 cat /proc/mdstat 로 초기 동기화(resync)를 보고, mdadm --detail --scan >> /etc/mdadm/mdadm.conf 와 update-initramfs -u 로 부팅 때도 같은 이름으로 조립되게 한다\n"
     "# 빈 디스크인지는 lsblk 와 wipefs -n /dev/sdX 로 서명이 없는지까지 본다",
     S4,
     joined(f'{D}/create.sh', [
         chk('주석이 아닌 명령이 한 줄이다', f'[ -f {D}/create.sh ] && [ "$(grep -cvE "^[[:space:]]*(#|$)" {D}/create.sh)" = 1 ]'),
         chk('요청한 배열·수준·장수·chunk·디스크로 만든다', CREATE_OK + f'{D}/create.sh')]))

# 5 느린 디스크에 write-mostly
S5 = setup(r'''perl -e '
srand();
my $md = int(rand(4)); my @d = ("sda", "sdb", "sdc", "nvme0n1"); my $hdd = (1, 2)[int(rand(2))];
my ($fast, $slow) = $hdd == 1 ? ("sda", "sdb") : ("sdc", "sda");
my $pf = 1 + int(rand(3)); my $ps = 1 + int(rand(3));
open F, ">mdstat.txt"; printf F "Personalities : [raid1]\nmd%d : active raid1 %s%d[1] %s%d[0]\n      468719616 blocks super 1.2 [2/2] [UU]\n      bitmap: 1/4 pages [4KB], 65536KB chunk\n\nunused devices: <none>\n", $md, $slow, $ps, $fast, $pf; close F;
my %m = ($fast => ["0", "SAMSUNG MZ7L3480HCHQ-00A07", "480G"], $slow => ["1", "ST2000NM001A-2J2192", "1.8T"]);
open F, ">lsblk-d.txt"; print F "NAME     ROTA MODEL                       SIZE\n";
printf F "%-8s %4s %-27s %5s\n", $_, @{$m{$_}} for sort keys %m;
printf F "%-8s %4s %-27s %5s\n", "nvme0n1", 0, "KXG60ZNV256G TOSHIBA", "238.5G"; close F;
open F, ">/var/tmp/.lab_q5"; print F "/sys/block/md$md/md/dev-$slow$ps/state\n"; close F;
'
''')

b.nt('느린 디스크를 write-mostly 로 두기',
     f'SSD 와 HDD 로 짝을 지은 RAID1 이 있습니다(`{D}/mdstat.txt`). md 는 읽기를 두 멤버에 나눠 주므로, 읽기의 절반 가까이가 느린 HDD 로 가서 응답이 들쭉날쭉합니다. '
     '디스크 종류는 `lsblk -d -o NAME,ROTA,MODEL,SIZE` 출력 `{D}/lsblk-d.txt` 에 있습니다(`ROTA` 1 은 회전하는 HDD).\n\n'
     'HDD 멤버에 **write-mostly** 표시를 붙이면, 쓰기는 두 멤버에 똑같이 하되 읽기는 다른 멤버가 있는 한 SSD 에서만 합니다. 배열을 멈추지 않고 붙이려면 sysfs 의 그 멤버 상태 파일에 `writemostly` 를 씁니다:\n\n'
     '`/sys/block/<배열>/md/dev-<멤버>/state`\n\n'
     f'이 배열의 HDD 멤버에 write-mostly 를 붙이는 명령 한 줄을 `{D}/wm.sh` 에 적으세요(실행하지 않습니다). `<배열>` 은 `md0` 처럼, `<멤버>` 는 `sdb1` 처럼 씁니다.',
     'mdstat 에서 배열 이름과 두 멤버 파티션을 읽고, lsblk 의 ROTA 로 어느 디스크가 HDD 인지 봅니다. 파일에 글자를 쓰는 데는 `echo 값 > 파일` 을 씁니다.',
     f"cd {D}; cat mdstat.txt lsblk-d.txt\n"
     "md=$(awk '/^md/ {print $1}' mdstat.txt)\n"
     "hdd=$(awk '$2 == 1 {print $1}' lsblk-d.txt)\n"
     "part=$(grep -o \"${hdd}[0-9]*\\[\" mdstat.txt | tr -d '[')\n"
     "echo \"echo writemostly > /sys/block/$md/md/dev-$part/state\" > wm.sh\n"
     "cat wm.sh\n\n"
     "# 실제 서버에서 실행한 뒤 cat /proc/mdstat 를 보면 그 멤버 뒤에 (W) 가 붙는다. 풀 때는 -writemostly 를 쓴다\n"
     "# 처음 만들 때 정하려면 mdadm --create ... /dev/SSD --write-mostly /dev/HDD 처럼 HDD 앞에 --write-mostly 를 둔다",
     S5,
     joined(f'{D}/wm.sh', [
         chk('주석이 아닌 명령이 한 줄이다', f'[ -f {D}/wm.sh ] && [ "$(grep -cvE "^[[:space:]]*(#|$)" {D}/wm.sh)" = 1 ]'),
         chk('HDD 멤버의 state 에 writemostly 를 쓴다',
             f'p=$(cat /var/tmp/.lab_q5) && grep -vE "^[[:space:]]*(#|$)" {D}/wm.sh | sed "s/#.*//" | '
             'grep -qE "^[[:space:]]*(sudo[[:space:]]+)?((echo|printf)[[:space:]]+(-n[[:space:]]+)?[\\"\']?writemostly[\\"\']?[[:space:]]*(>[[:space:]]*$p|\\|[[:space:]]*(sudo[[:space:]]+)?tee([[:space:]]+-a)?[[:space:]]+$p([[:space:]]*>[[:space:]]*/dev/null)?)|(sudo[[:space:]]+)?sh[[:space:]]+-c[[:space:]]+[\\"\']echo[[:space:]]+writemostly[[:space:]]*>[[:space:]]*$p[\\"\'])[[:space:]]*$"')]))

b.choice('옮겨 온 디스크로 배열 다시 켜기',
         '서버가 고장 나 RAID5 멤버 디스크 넷을 새 서버로 옮겼습니다. 디스크마다 md 슈퍼블록이 그대로 있습니다. 배열을 다시 쓰려면 어떤 모드를 써야 할까요?',
         '슈퍼블록에 배열 정보가 이미 다 들어 있습니다.',
         ['--assemble 로 슈퍼블록을 읽어 기존 배열을 다시 모은다',
          '--create 로 같은 수준과 장수를 주어 배열을 다시 만든다',
          '--build 로 슈퍼블록 없이 같은 디스크들을 묶어 쓴다',
          '--grow 로 새 서버에 맞게 배열 크기를 다시 정한다'], 0,
         '기존 배열은 `mdadm --assemble --scan`(또는 `mdadm -A /dev/md0 멤버들`)으로 슈퍼블록을 읽어 다시 모읍니다. '
         '`--create` 는 새 슈퍼블록을 쓰므로 디스크 순서·chunk·data offset 이 조금만 달라도 데이터를 못 읽게 될 수 있어 마지막 수단입니다. '
         '`--build` 는 슈퍼블록 없는 배열(linear·RAID0 등)용이고, `--grow` 는 이미 돌고 있는 배열의 모양을 바꿉니다.')

b.fill('성능 저하 없이 멤버 바꾸기',
       '1번처럼 빼고 넣으면 재구축이 끝날 때까지 배열이 성능 저하 상태가 됩니다. 아직 동작하는 `/dev/sdc1` 을 새 파티션 `/dev/sdg1` 로 바꾸되, 먼저 새 장치에 복사한 뒤 옛 장치를 빼려 합니다(`/dev/sdg1` 은 이미 스페어로 넣어 두었습니다). 빈칸을 고르세요.',
       '`--replace` 뒤에 "무엇으로" 바꿀지 정하는 옵션입니다.',
       'mdadm /dev/md0 --replace /dev/sdc1 {0} /dev/sdg1',
       ['--with', '--add', '--to', '--new'], [0],
       '`--replace` 는 표시한 멤버를 스페어로 먼저 복사하고, 복사가 끝나면 옛 멤버를 고장(faulty)으로 표시합니다. 그동안 배열은 중복을 잃지 않습니다. '
       '`--with` 로 어느 스페어를 쓸지 정하고, 빼면 스페어 가운데 하나를 씁니다. 다 끝나면 옛 멤버는 `--remove` 로 뺍니다(mdadm(8)).')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/md

# (F) 가 붙은 멤버가 고장 난 디스크, 그 줄 맨 앞이 배열 이름이다
grep '(F)' mdstat.txt
cat note.txt

cat > replace.sh <<'EOF'
mdadm /dev/md2 --fail /dev/sdd1
mdadm /dev/md2 --remove /dev/sdd1
mdadm /dev/md2 --add /dev/sdh1
EOF

# 넣은 뒤에는 cat /proc/mdstat 의 recovery 진행률과 mdadm --detail 의 State 로 재구축을 지켜본다
# 고장 난 디스크를 뽑기 전에 ls -l /dev/disk/by-id 나 smartctl -i 로 일련번호를 확인해야 엉뚱한 디스크를 뽑지 않는다''',
    2: EX + '''cd /srv/md

# 이미지마다 크기와 magic 의 위치를 찍는다. 위치가 안 나오면 슈퍼블록이 없는 것(none)이다
for f in disk*.img; do echo "$f 크기 $(stat -c %s $f)"; LC_ALL=C grep -obUaP '\\xfc\\x4e\\x2b\\xa9' $f | cut -d: -f1; done

# 위치가 0 이면 1.1, 4096 이면 1.2 다. 끝 쪽이면 크기에서 위치를 뺀다. 8192~12287 이면 1.0, 65536 이상이면 0.90 이다
echo $((80649216 - 80637952))

cat > versions.txt <<'EOF'
disk1.img 1.0
disk2.img none
disk3.img 1.2
disk4.img 1.1
disk5.img 0.90
disk6.img 1.0
EOF

# 1.0·0.90 은 슈퍼블록이 끝에 있어서 RAID1 멤버 하나를 따로 꺼내도 파일시스템이 맨 앞부터 보인다. 그래서 예전에는 /boot 에 1.0 을 썼다
# 그 대신 멤버 하나를 RAID 없이 마운트해 쓰면 두 사본이 어긋나니 조심한다. 1.2 가 mdadm 의 기본값이다''',
    3: EX + '''cd /srv/md

# 이 서버의 배열 UUID 와, 파티션마다 남은 슈퍼블록의 UUID 를 본다
grep UUID mdadm.conf
grep -E '^/dev|Array UUID|No md' examine.txt

# mdadm.conf 에 없는 UUID 를 가진 파티션만 적는다. UUID 앞 여덟 글자만 견줘도 된다
cat > wipe.sh <<'EOF'
mdadm --zero-superblock /dev/sdg1
mdadm --zero-superblock /dev/sde1
mdadm --zero-superblock /dev/sdd1
EOF

# 지우기 전에 그 디스크에 남길 데이터가 없는지, 장치 이름이 정말 옮겨 온 디스크인지(일련번호) 한 번 더 본다. 지운 슈퍼블록은 되돌리기 어렵다
# 옛 배열이 이미 자동으로 조립돼 있으면 먼저 mdadm --stop /dev/md12X 로 멈춰야 지울 수 있다''',
    4: EX + '''cd /srv/md

# 요청의 숫자와, 자식 줄(파티션)도 FSTYPE 도 없는 disk 를 찾는다
cat request.txt lsblk.txt

# raid-devices 에는 스페어를 뺀 장수를 적고, 빈 디스크를 모두 이어 적는다
cat > create.sh <<'EOF'
mdadm --create /dev/md5 --level=raid10 --raid-devices=4 --spare-devices=1 --chunk=256 /dev/sdb /dev/sdd /dev/sdf /dev/sdj /dev/sdk
EOF

# 실제로는 만든 뒤 cat /proc/mdstat 로 초기 동기화(resync)를 보고, mdadm --detail --scan >> /etc/mdadm/mdadm.conf 와 update-initramfs -u 로 부팅 때도 같은 이름으로 조립되게 한다
# 빈 디스크인지는 lsblk 와 wipefs -n /dev/sdX 로 서명이 없는지까지 본다''',
    5: EX + '''cd /srv/md

# 배열 이름과 두 멤버를 보고, ROTA 가 1 인 디스크가 어느 멤버인지 찾는다
cat mdstat.txt lsblk-d.txt

cat > wm.sh <<'EOF'
echo writemostly > /sys/block/md3/md/dev-sda2/state
EOF

# 실제 서버에서 실행한 뒤 cat /proc/mdstat 를 보면 그 멤버 뒤에 (W) 가 붙는다. 풀 때는 -writemostly 를 쓴다
# 처음 만들 때 정하려면 mdadm --create ... /dev/SSD --write-mostly /dev/HDD 처럼 HDD 앞에 --write-mostly 를 둔다''',
})

if __name__ == '__main__':
    preview(b)
