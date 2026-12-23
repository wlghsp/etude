import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1373: 스토리지 단원 21(스토리지 기초) 쉬운 실습 — 퀴즈 398(NFS 서버 내보내기)·399(NFS 클라이언트 마운트) 바로 뒤, 1011 앞에 둔다.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 스토리지 실습 비율(35.6%)이 다른 비공개 분야보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조": 398 의 all_squash·anonuid, sync·async, 변경 적용·확인(exportfs -v),
#   399 의 rsize·wsize, 속성 캐시(actimeo·noac) 를 설정 파일과 현장 출력으로 손으로 해 본다.
# 겹침 점검(분야 전체 실습 제목 + new_sets·migrations 를 exports, exportfs, all_squash, anonuid, async, rsize, wsize, actimeo, acregmax, noac, /proc/mounts, 우선 으로 grep):
#   1011(읽기 전용 내보내기 줄 더하기, 괄호 앞 공백 함정, no_root_squash 찾기, 클라이언트 fstab 줄 쓰기, soft 마운트 찾기),
#   595(export 목록의 허용 대상 읽기, Stale file handle, hard 마운트), 598:6(NFS 서버 무응답 증상), 1020·1005·1044(fstab 일반).
#   겹치지 않게: 1 한 클라이언트가 여러 항목에 맞을 때의 우선순위(1011:2 는 공백 함정만), 2 all_squash+anonuid/anongid 로 소유자 통일(1011 은 ro·root_squash),
#   3 exportfs -v 의 기본값까지 펼친 출력에서 async 찾기(1011:3 은 exports 파일의 no_root_squash), 4 rsize·wsize 협상 결과, 5 속성 캐시 최대 시간.
# 샌드박스 linux: nfs-kernel-server·nfs-common 이 없고 마운트 권한도 없어 exports 파일은 실제 /etc/exports 에 쓰되 exportfs 는 실행하지 않고,
#   exportfs -v·/proc/mounts 는 현장 출력 사본을 읽는다. 값·이름·순서는 매번 바뀌고 기대값은 /var/tmp/.lab_*(위협 모델 안). setup 은 python3 없이 perl.
#   우선순위 규칙은 exports(5) 의 "first match from the above list order takes precedence ... same type ... order they appear on the export line" 를 따른다.

D = '/srv/nfs'
PREP = 'set -e\numask 022\nrm -rf /srv/nfs /var/tmp/.lab_*; mkdir -p /srv/nfs\ncd /srv/nfs\n'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def setup(body, retry=False):
    run = 'for i in $(seq 1 30); do bash /var/tmp/.s.sh && break; done' if retry else 'bash /var/tmp/.s.sh'
    return put('/var/tmp/.s.sh', PREP + body) + f' && {run}; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def lines_eq(f, ans):
    """빈 줄을 빼고, 줄마다 공백을 하나로 줄인 목록이 기대값과 같다(순서 무관)"""
    return (f'[ -s /var/tmp/{ans} ] && [ -f {f} ] && [ "$(grep -v "^[[:space:]]*$" {f} | tr -s " \\t" "  " | sed "s/^ //; s/ $//" | sort -u)" = "$(sort -u /var/tmp/{ans})" ] '
            f'&& [ "$(grep -cv "^[[:space:]]*$" {f})" = "$(sort -u /var/tmp/{ans} | wc -l)" ]')


b = SetBuilder(1373, 'NFS 내보내기와 마운트 옵션 따져 보기: 여러 항목에 맞는 클라이언트의 권한, all_squash 로 소유자 맞추기, exportfs -v 의 async, 줄어든 rsize, 속성 캐시 시간',
               '앞 퀴즈에서 배운 NFS 내보내기 옵션과 클라이언트 마운트 옵션을 설정 파일과 현장 출력으로 손으로 따져 봅니다. '
               '이 실습 환경에는 NFS 서버·클라이언트가 없어서 exports 줄은 실제 파일에 쓰고, exportfs -v 와 /proc/mounts 는 현장에서 모은 출력 사본을 읽습니다.',
               'linux', '스토리지', 21, 625, '📂',
               [{"title": "exports(5)", "url": "https://man7.org/linux/man-pages/man5/exports.5.html"},
                {"title": "exportfs(8)", "url": "https://man7.org/linux/man-pages/man8/exportfs.8.html"},
                {"title": "nfs(5): rsize·wsize, actimeo, noac", "url": "https://man7.org/linux/man-pages/man5/nfs.5.html"}], 1373)
b.use_case = 'NFS 클라이언트가 실제로 받는 권한을 따지고, 모든 쓰기를 한 계정 소유로 맞추고, 적용된 옵션과 협상된 마운트 값을 읽고, 다른 서버의 변경이 늦게 보이는 시간을 셀 수 있어요.'

# 1 여러 항목에 맞는 클라이언트
S1 = setup(r'''perl -e '
srand();
sub ip2n { my @o = split /\./, shift; ($o[0] << 24) + ($o[1] << 16) + ($o[2] << 8) + $o[3] }
sub innet { my ($ip, $net) = @_; my ($n, $l) = split m{/}, $net; my $m = $l ? (0xffffffff << (32 - $l)) & 0xffffffff : 0; (ip2n($ip) & $m) == (ip2n($n) & $m) }
my %rank = (host => 1, net => 2, wild => 3, anon => 5);
sub kind { my $s = shift; return "anon" if $s eq "*"; return "wild" if $s =~ /[*?]/; return "net" if $s =~ m{/}; return "host" }
sub match { my ($s, $name, $ip) = @_; my $k = kind($s);
  return 1 if $k eq "anon";
  if ($k eq "wild") { (my $re = $s) =~ s/\./\\./g; $re =~ s/\*/.*/g; $re =~ s/\?/./g; return $name =~ /^$re$/ }
  return innet($ip, $s) if $k eq "net";
  return $s eq $name || $s eq $ip }
sub pick { my @a = @_; $a[int(rand(@a))] }
sub shuf { my @a = @_; for my $i (reverse 1..$#a) { my $j = int(rand($i + 1)); @a[$i, $j] = @a[$j, $i] } @a }
my $a1 = 10 + int(rand(100)); my $a2 = 140 + int(rand(100)); my $a3 = 10 + int(rand(100)); my $a4 = 20 + int(rand(200));
my @cl = (["app01.example.com", "192.0.2.$a1"], ["web01.example.com", "192.0.2.$a2"], ["db01.dev.example.com", "192.0.2." . ($a1 + 3)],
          ["ci.dev.example.com", "203.0.113.$a4"], ["bk01.example.com", "198.51.100.$a3"], ["mon.ops.example.com", "198.51.100." . ($a3 + 7)],
          ["laptop7.example.com", "203.0.113." . ($a4 + 11)], ["jump.ops.example.com", "203.0.113." . ($a4 + 23)]);
my %ex = ("/srv/data" => [shuf("*", "*.dev.example.com", "192.0.2.0/24", "192.0.2.0/25", "app01.example.com")],
          "/srv/backup" => [shuf("198.51.100.0/24", "bk01.example.com", "*.ops.example.com", "203.0.113." . ($a4 + 23))]);
my (%mode, @ans, $diff);
for my $e (sort keys %ex) { $mode{$e}{$_} = pick("ro", "rw") for @{$ex{$e}} }
for my $e (sort keys %ex) {
  for my $c (@cl) { my ($name, $ip) = @$c;
    my @m = grep { match($_, $name, $ip) } @{$ex{$e}};
    my $naive = @m ? $mode{$e}{$m[0]} : "none";
    my @r = sort { $rank{kind($a)} <=> $rank{kind($b)} } @m;          # perl sort 는 안정 정렬: 같은 종류는 줄 순서
    my $got = @r ? $mode{$e}{$r[0]} : "none";
    $diff++ if $got ne $naive;
    push @ans, "$e $name $got\n";
  } }
exit 3 if $diff < 2;
open F, ">exports";
print F "# nfs01 의 /etc/exports 사본\n";
for my $e (sort keys %ex) { printf F "%-12s %s\n", $e, join(" ", map { "$_(" . $mode{$e}{$_} . ",sync)" } @{$ex{$e}}) }
close F;
open F, ">clients.txt"; print F "# 이름                  IP 주소\n"; printf F "%-24s %s\n", @$_ for shuf(@cl); close F;
open F, ">/var/tmp/.lab_q1"; print F sort @ans; close F;
' || exit 3
''', retry=True)

b.nt('여러 항목에 맞는 클라이언트가 받는 권한',
     f'NFS 서버의 `/etc/exports` 사본이 `{D}/exports` 에, 붙을 클라이언트의 이름과 IP 가 `{D}/clients.txt` 에 있습니다. '
     '한 내보내기 줄에 대상이 여러 개 있으면 한 클라이언트가 여러 대상에 맞을 수 있는데, 이때 어느 항목의 옵션을 받는지는 **줄에 적힌 순서가 아니라 대상의 종류**로 정해집니다(exports(5)).\n\n'
     '1. 호스트 하나(이름 `app01.example.com` 또는 IP 하나)\n'
     '2. IP 네트워크(`192.0.2.0/24`)\n'
     '3. 와일드카드 이름(`*.dev.example.com`)\n'
     '4. 넷그룹(여기는 없음)\n'
     '5. `*`(모든 클라이언트)\n\n'
     '번호가 작은 종류가 이깁니다. **같은 종류**가 여럿 맞으면(예: 네트워크 두 개) 그때는 줄에서 앞에 적힌 것을 씁니다.\n\n'
     f'두 내보내기 각각에 대해 클라이언트마다 받는 권한을 `{D}/access.txt` 에 `내보낸경로 클라이언트이름 권한` 으로 한 줄에 하나씩 적으세요. '
     '권한은 `ro`·`rw`, 어느 항목에도 맞지 않으면 `none` 입니다. 클라이언트 8개 × 내보내기 2개 = 16줄입니다.',
     '클라이언트 하나씩, 그 줄의 대상 가운데 맞는 것을 모두 고른 뒤 종류 번호가 가장 작은 것(같으면 앞의 것)을 고릅니다. '
     '`192.0.2.0/25` 는 192.0.2.0~127, `/24` 는 0~255 입니다. 와일드카드는 이름으로, 네트워크는 IP 로 맞춰 봅니다. 손으로 표를 만들어도 되고 awk 로 짜도 됩니다.',
     f"cd {D}; cat exports clients.txt\n"
     "awk '\n"
     "function n(ip,   o) { split(ip, o, \".\"); return ((o[1] * 256 + o[2]) * 256 + o[3]) * 256 + o[4] }\n"
     "function kind(s) { if (s == \"*\") return 5; if (s ~ /[*]/) return 3; if (s ~ /\\//) return 2; return 1 }\n"
     "function hit(s, name, ip,   k, p, re) { k = kind(s); if (k == 5) return 1\n"
     "  if (k == 3) { re = s; gsub(/\\./, \"\\\\.\", re); gsub(/\\*/, \".*\", re); return name ~ (\"^\" re \"$\") }\n"
     "  if (k == 2) { split(s, p, \"/\"); return int(n(ip) / 2 ^ (32 - p[2])) == int(n(p[1]) / 2 ^ (32 - p[2])) }\n"
     "  return s == name || s == ip }\n"
     "NR == FNR { if (!/^#/ && NF) { c++; nm[c] = $1; ad[c] = $2 }; next }\n"
     "!/^#/ && NF { for (i = 1; i <= c; i++) { best = 9; mode = \"none\"\n"
     "    for (f = 2; f <= NF; f++) { s = $f; sub(/\\(.*/, \"\", s); o = $f; sub(/.*\\(/, \"\", o); sub(/,.*/, \"\", o)\n"
     "      if (hit(s, nm[i], ad[i]) && kind(s) < best) { best = kind(s); mode = o } }\n"
     "    print $1, nm[i], mode } }' clients.txt exports > access.txt\n"
     "cat access.txt\n\n"
     "# 예: '*(rw) 192.0.2.0/24(ro)' 이면 192.0.2.x 는 줄 뒤쪽이어도 네트워크 항목(ro)을 받는다. 반대로 같은 종류 둘은 줄 순서를 따른다\n"
     "# 실제 서버에서는 exportfs -v 와 클라이언트의 mount 결과로 확인한다. 헷갈리지 않게 한 클라이언트가 두 항목에 맞지 않도록 쓰는 편이 낫다",
     S1,
     [chk('클라이언트마다 받는 권한이 맞다', lines_eq(f'{D}/access.txt', '.lab_q1'))])

# 2 all_squash + anonuid/anongid
S2 = setup(r'''U=$(( 2000 + RANDOM % 3000 )); G=$(( U + 100 + RANDOM % 200 ))
userdel media 2>/dev/null || true; groupdel media 2>/dev/null || true; groupdel mediagrp 2>/dev/null || true
groupadd -g $G mediagrp && useradd -u $U -g $G -M -s /usr/sbin/nologin media
echo "$U $G" > /var/tmp/.lab_q2
cat > /etc/exports <<'EOF'
# /etc/exports: NFS 로 내보낼 디렉터리
/srv/home      192.0.2.0/24(rw,sync,root_squash)
/srv/manual    *(ro,sync)
EOF
mkdir -p /srv/share
grep -v '^/srv/share' /etc/exports | sha256sum > /var/tmp/.lab_q2keep
''')

b.nt('모든 쓰기를 한 계정 소유로 맞추기: all_squash',
     '사진 팀이 `192.0.2.0/24` 대역의 여러 PC 에서 `/srv/share` 에 파일을 올립니다. PC 마다 사용자 uid 가 달라서, 올린 파일의 주인이 제각각이 되어 서로 지우거나 고치지 못합니다. '
     '그래서 서버에서는 **누가 쓰든(root 포함) 파일 주인이 `media` 사용자와 그 사용자의 주 그룹**이 되게 하려 합니다.\n\n'
     '`/etc/exports` 에 `/srv/share` 를 그 대역에 **읽기·쓰기, sync** 로 내보내는 줄을 더하세요. 다른 줄은 그대로 둡니다. '
     '이 서버의 `media` uid·gid 는 직접 확인해야 합니다(서버마다 다릅니다). 실습 환경에 NFS 서버가 없으니 `exportfs` 는 실행하지 않아도 됩니다.',
     '`all_squash` 는 모든 요청의 uid·gid 를 익명 계정으로 바꾸고, 그 익명 계정의 번호는 `anonuid=`·`anongid=` 로 정합니다. 번호는 `id media` 로 한 번에 보거나, `id -u media`(uid 만)·`id -g media`(주 그룹 gid 만)로 따로 꺼냅니다. '
     '대상과 `(` 사이에 공백을 넣지 않습니다.',
     "id media\n"
     "U=$(id -u media); G=$(id -g media)\n"
     "echo \"/srv/share     192.0.2.0/24(rw,sync,all_squash,anonuid=$U,anongid=$G)\" >> /etc/exports\n"
     "cat /etc/exports\n\n"
     "# 실제 서버에서는 exportfs -ra 로 반영하고 exportfs -v 로 all_squash,anonuid=…,anongid=… 가 붙었는지 본다\n"
     "# 서버의 /srv/share 디렉터리도 media 가 쓸 수 있어야 한다(chown media: /srv/share). anonuid 를 안 주면 nobody(65534)로 바뀐다",
     S2,
     [chk('/srv/share 줄이 하나 있고 대상이 그 대역이다',
          r'''[ "$(grep -cE '^[[:space:]]*/srv/share/?[[:space:]]' /etc/exports)" = 1 ] && grep -E '^[[:space:]]*/srv/share/?[[:space:]]' /etc/exports | perl -ne 'chomp; s/\s+#.*//; my @t = split " "; exit 1 unless @t == 2 && $t[1] =~ m{^192\.0\.2\.0/(24|255\.255\.255\.0)\(}; exit 0' '''),
      chk('옵션이 rw·sync 에 모든 사용자를 media 로 바꾼다',
          r'''[ "$(grep -cE '^[[:space:]]*/srv/share/?[[:space:]]' /etc/exports)" = 1 ] && grep -E '^[[:space:]]*/srv/share/?[[:space:]]' /etc/exports | perl -ne 'BEGIN { open A, "/var/tmp/.lab_q2"; ($u, $g) = split " ", <A> } chomp; s/\s+#.*//; my ($o) = /\(([^)]*)\)\s*$/ or exit 1;
             my %h = map { $_ => 1 } split /,/, $o; exit 1 unless $h{rw} && $h{sync} && $h{all_squash} && $h{"anonuid=$u"} && $h{"anongid=$g"};
             exit 1 if grep { $h{$_} } qw(ro async no_all_squash); exit 1 if grep { /^anon(uid|gid)=/ && !/^anonuid=$u$/ && !/^anongid=$g$/ } keys %h; exit 0' '''),
      chk('다른 줄은 그대로다', '[ "$(grep -v "^[[:space:]]*/srv/share" /etc/exports | sha256sum)" = "$(cat /var/tmp/.lab_q2keep)" ]')])

# 3 exportfs -v 에서 async 찾기
S3 = setup(r'''perl -e '
srand();
my @p = ("/srv/home", "/srv/www", "/srv/data/projects", "/srv/build-cache", "/export/vm-images", "/srv/logs", "/export/scratch/render");
my @c = ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.15", "*.ci.example.com", "192.0.2.40");
my (@out, @ans, $wrap_async);
for my $path (@p) {
  my @cs = (splice(@{[sort { rand() <=> 0.5 } @c]}, 0, 1 + int(rand(2))));
  for my $cl (@cs) {
    my $as = rand() < 0.35;
    $wrap_async++ if $as && length($path) > 14;
    my $rw = rand() < 0.7 ? "rw" : "ro"; my $sq = rand() < 0.85 ? "root_squash" : "no_root_squash";
    my $opt = join(",", ($as ? "async" : "sync"), (rand() < 0.9 ? "wdelay" : "no_wdelay"), "hide", "no_subtree_check", "sec=sys", $rw, "secure", $sq, "no_all_squash");
    push @out, length($path) > 14 ? sprintf("%-14s\n\t\t%s(%s)\n", $path, $cl, $opt) : sprintf("%-14s\t%s(%s)\n", $path, $cl, $opt);
    push @ans, "$path $cl\n" if $as;
  } }
exit 3 unless @ans >= 2 && @ans <= 5 && $wrap_async;
open F, ">exportfs-v.txt"; print F "# nfs01 에서 exportfs -v\n", @out; close F;
open F, ">/var/tmp/.lab_q3"; print F sort @ans; close F;
' || exit 3
''', retry=True)

b.nt('exportfs -v 출력에서 async 로 내보낸 항목 찾기',
     f'서버의 `exportfs -v` 출력이 `{D}/exportfs-v.txt` 에 있습니다. `exportfs -v` 는 `/etc/exports` 에 적지 않은 기본값까지 펼쳐서 지금 **실제로 적용된** 옵션을 보여 줍니다.\n\n'
     '`async` 로 내보낸 항목은 서버가 디스크에 쓰기 전에 클라이언트에 "다 썼다" 고 답하므로, 서버가 갑자기 꺼지면 클라이언트가 저장했다고 믿은 데이터를 잃을 수 있습니다. '
     f'`async` 가 적용된 항목을 모두 찾아 `{D}/async.txt` 에 `경로 대상` 으로 한 줄에 하나씩 적으세요(예: `/srv/home 192.0.2.0/24`).\n\n'
     '경로가 길면 `exportfs -v` 는 경로만 한 줄에 쓰고 대상과 옵션을 **다음 줄**에 들여 씁니다.',
     '대상 줄이 공백·탭으로 시작하면 바로 위 줄의 경로를 이어서 씁니다. awk 에서 `/^[^ \\t]/` 인 줄은 경로를 기억해 두고, 대상 칸은 `(` 앞까지, 옵션은 괄호 안을 쉼표로 나눠 `async` 가 있는지 봅니다.',
     f"cd {D}; cat exportfs-v.txt\n"
     "awk '/^#/ {next}\n"
     "     /^[^ \\t]/ {path = $1; if (NF == 1) next; e = $2}\n"
     "     /^[ \\t]/ {e = $1}\n"
     "     {c = e; sub(/\\(.*/, \"\", c); o = e; sub(/^[^(]*\\(/, \"\", o); sub(/\\)$/, \"\", o)\n"
     "      n = split(o, a, \",\"); for (i = 1; i <= n; i++) if (a[i] == \"async\") print path, c}' exportfs-v.txt > async.txt\n"
     "cat async.txt\n\n"
     "# async 는 빠르지만 서버 장애 때 데이터가 조용히 사라진다. 다시 만들 수 있는 캐시·임시 파일이 아니면 sync 로 바꾸고 exportfs -ra 로 반영한다\n"
     "# 기본값은 sync 이다. exportfs -v 로 '적지 않았지만 적용된' 옵션까지 확인하는 습관을 들인다",
     S3,
     [chk('async 항목 목록이 맞다', lines_eq(f'{D}/async.txt', '.lab_q3'))])

# 4 rsize·wsize 가 협상으로 줄어든 마운트
S4 = setup(r'''perl -e '
srand();
my @m = (["nfs01.example.com:/srv/data", "/data"], ["nfs01.example.com:/srv/home", "/home"], ["nfs02.example.com:/export/media", "/mnt/media"],
         ["nfs02.example.com:/export/backup", "/backup"], ["nfs03.example.com:/srv/build", "/var/cache/build"], ["nfs03.example.com:/srv/logs", "/mnt/logs"]);
my %smax = ("nfs01.example.com" => (1048576, 524288, 262144)[int(rand(3))], "nfs02.example.com" => (1048576, 131072, 65536)[int(rand(3))], "nfs03.example.com" => 1048576);
my @sizes = (32768, 65536, 131072, 262144, 524288, 1048576);
my (@fs, @pm, @ans); my $ip = 10;
for my $x (@m) { my ($src, $mp) = @$x; my ($srv) = split /:/, $src;
  my ($rq, $wq);
  my $r = rand();
  if ($r < 0.2) { } elsif ($r < 0.45) { $rq = $wq = 1048576 } else { $rq = $sizes[int(rand(@sizes))]; $wq = $sizes[int(rand(@sizes))] }
  my $ar = defined $rq ? ($rq < $smax{$srv} ? $rq : $smax{$srv}) : $smax{$srv};
  my $aw = defined $wq ? ($wq < $smax{$srv} ? $wq : $smax{$srv}) : $smax{$srv};
  push @ans, "$mp\n" if (defined $rq && $ar < $rq) || (defined $wq && $aw < $wq);
  my $opt = "rw,hard,vers=4.2" . (defined $rq ? ",rsize=$rq,wsize=$wq" : "") . ",noatime,_netdev";
  push @fs, sprintf("%-34s %-17s nfs4  %s  0 0\n", $src, $mp, $opt);
  my $sip = { "nfs01.example.com" => "192.0.2.21", "nfs02.example.com" => "192.0.2.22", "nfs03.example.com" => "192.0.2.23" }->{$srv};
  push @pm, "$src $mp nfs4 rw,noatime,vers=4.2,rsize=$ar,wsize=$aw,namlen=255,hard,proto=tcp,timeo=600,retrans=2,sec=sys,clientaddr=192.0.2.15,local_lock=none,addr=$sip 0 0\n";
}
exit 3 unless @ans >= 2 && @ans <= 4;
open F, ">fstab"; print F "# app03 의 /etc/fstab\nUUID=3f1c9a7e-52b4-4c1e-9d0a-7b6e2f8c4d11 /      ext4  defaults  0 1\nUUID=8a7d2c61-0e3f-4b9a-a5c2-19f04e6b7d38 /boot  ext4  defaults  0 2\n", @fs; close F;
open F, ">proc-mounts.txt"; print F "/dev/sda2 / ext4 rw,relatime 0 0\nproc /proc proc rw,nosuid,nodev,noexec,relatime 0 0\n/dev/sda1 /boot ext4 rw,relatime 0 0\n", sort { rand() <=> 0.5 } @pm; close F;
open F, ">/var/tmp/.lab_q4"; print F sort @ans; close F;
' || exit 3
''', retry=True)

b.nt('요청보다 rsize·wsize 가 줄어든 마운트 찾기',
     f'클라이언트 app03 의 `/etc/fstab` 사본이 `{D}/fstab` 에, 지금 붙어 있는 상태(`/proc/mounts`)가 `{D}/proc-mounts.txt` 에 있습니다. '
     'fstab 에 `rsize`·`wsize` 를 적어도, 클라이언트와 서버가 연결할 때 **서버가 허용하는 최대값을 넘으면 그 최대값으로 줄어듭니다**. 그래서 실제 값은 `/proc/mounts` 로 봐야 합니다.\n\n'
     f'fstab 에서 요청한 `rsize` 나 `wsize` 보다 **실제 값이 작아진** NFS 마운트 지점을 `{D}/smaller.txt` 에 한 줄에 하나씩 적으세요. '
     'fstab 에 rsize·wsize 를 적지 않은 마운트는 요청한 값이 없으므로 적지 않습니다.',
     '두 파일을 마운트 지점(둘째 칸)으로 맞춥니다. 넷째 칸의 옵션을 쉼표로 나누고 `rsize=`·`wsize=` 값을 꺼내 비교하세요. awk 로 fstab 을 먼저 읽어 배열에 담고 `/proc/mounts` 를 읽으며 비교하면 됩니다.',
     f"cd {D}; grep nfs fstab; grep nfs proc-mounts.txt\n"
     "awk 'function get(o, k,   a, n, i) { n = split(o, a, \",\"); for (i = 1; i <= n; i++) if (index(a[i], k \"=\") == 1) return substr(a[i], length(k) + 2); return \"\" }\n"
     "     NR == FNR { if ($3 ~ /^nfs/) { r[$2] = get($4, \"rsize\"); w[$2] = get($4, \"wsize\") }; next }\n"
     "     $3 ~ /^nfs/ && ($2 in r) { ar = get($4, \"rsize\"); aw = get($4, \"wsize\")\n"
     "       if ((r[$2] != \"\" && ar + 0 < r[$2] + 0) || (w[$2] != \"\" && aw + 0 < w[$2] + 0)) print $2 }' fstab proc-mounts.txt > smaller.txt\n"
     "cat smaller.txt\n\n"
     "# 줄어든 것은 오류가 아니라 협상 결과다. 큰 순차 I/O 가 기대만큼 빠르지 않으면 서버의 최대 블록 크기(/proc/fs/nfsd/max_block_size)를 확인한다\n"
     "# fstab 을 고치는 것만으로는 바뀌지 않고, 서버 쪽 한도를 올린 뒤 다시 마운트해야 한다",
     S4,
     [chk('줄어든 마운트 목록이 맞다', lines_eq(f'{D}/smaller.txt', '.lab_q4'))])

# 5 속성 캐시 최대 시간
S5 = setup(r'''perl -e '
srand();
my @m = (["/data", "nfs01.example.com:/srv/data"], ["/home", "nfs01.example.com:/srv/home"], ["/etc/app/shared", "nfs02.example.com:/export/conf"],
         ["/mnt/media", "nfs02.example.com:/export/media"], ["/var/spool/jobs", "nfs03.example.com:/srv/jobs"], ["/mnt/logs", "nfs03.example.com:/srv/logs"]);
my @kinds = ("none", "actimeo", "acregmax", "noac", "acdirmax", "acregmin");
for my $i (reverse 1..$#kinds) { my $j = int(rand($i + 1)); @kinds[$i, $j] = @kinds[$j, $i] }
my (@fs, @ans);
for my $i (0..$#m) { my ($mp, $src) = @{$m[$i]}; my $k = $kinds[$i]; my ($extra, $sec) = ("", 60);
  if ($k eq "actimeo") { my $v = (1, 3, 5, 10, 30, 120)[int(rand(6))]; $extra = ",actimeo=$v"; $sec = $v }
  elsif ($k eq "acregmax") { my $v = (5, 10, 15, 20, 30, 90)[int(rand(6))]; $extra = ",acregmax=$v"; $sec = $v }
  elsif ($k eq "noac") { $extra = ",noac"; $sec = 0 }
  elsif ($k eq "acdirmax") { $extra = ",acdirmax=" . (5, 10, 20)[int(rand(3))] }
  elsif ($k eq "acregmin") { $extra = ",acregmin=" . (1, 5, 10)[int(rand(3))] }
  push @fs, sprintf("%-33s %-17s nfs4  rw,hard,vers=4.2,noatime%s,_netdev  0 0\n", $src, $mp, $extra);
  push @ans, "$mp $sec\n";
}
open F, ">fstab"; print F "# app05 의 /etc/fstab\nUUID=0b6f1d2e-7a3c-4e95-8c1d-5f2a9e7b3c60 /  ext4  defaults  0 1\n", @fs; close F;
open F, ">/var/tmp/.lab_q5"; print F sort @ans; close F;
'
''')

b.nt('다른 서버의 변경이 늦게 보일 수 있는 최대 시간',
     f'클라이언트 app05 의 `/etc/fstab` 사본이 `{D}/fstab` 에 있습니다. NFS 클라이언트는 파일의 속성(크기·바뀐 시각)을 잠시 기억해 두고(속성 캐시) 서버에 묻지 않습니다. '
     '그래서 다른 서버가 파일을 바꿔도, 이 클라이언트는 **일반 파일 속성 캐시의 최대 시간**만큼 옛 내용을 볼 수 있습니다. '
     '단, 파일을 새로 열 때는 서버에 속성을 다시 확인하므로(close-to-open), 이 지연은 주로 이미 열어 둔 파일이나 `ls -l`·`stat` 같은 속성 조회에서 드러납니다.\n\n'
     '관련 옵션(nfs(5)):\n'
     '- `acregmin`·`acregmax`: 일반 파일 속성 캐시의 최소·최대 시간(초). 기본 3·60\n'
     '- `acdirmin`·`acdirmax`: 디렉터리 속성 캐시의 최소·최대 시간(초). 기본 30·60\n'
     '- `actimeo=N`: 위 넷을 모두 N 으로 정한다\n'
     '- `noac`: 속성을 캐시하지 않는다(0초)\n\n'
     f'NFS 마운트마다 일반 파일 속성 캐시의 최대 시간을 계산해 `{D}/stale.txt` 에 `마운트지점 초` 로 한 줄에 하나씩 적으세요(예: `/data 60`).',
     '마운트마다 옵션 칸에 위 네 가지 가운데 어느 것이 있는지 봅니다. 아무것도 없으면 기본값이고, 디렉터리용 옵션(acdir…)이나 최소값(acregmin)만 바꾼 줄은 최대값이 그대로입니다.',
     f"cd {D}; grep nfs fstab\n"
     "awk '$3 ~ /^nfs/ { s = 60; n = split($4, a, \",\")\n"
     "  for (i = 1; i <= n; i++) { if (a[i] == \"noac\") s = 0; if (a[i] ~ /^actimeo=/ || a[i] ~ /^acregmax=/) { split(a[i], kv, \"=\"); s = kv[2] } }\n"
     "  print $2, s }' fstab > stale.txt\n"
     "cat stale.txt\n\n"
     "# 설정 파일처럼 다른 서버의 변경을 바로 봐야 하는 디렉터리는 actimeo 를 짧게 하거나 noac 를 쓴다. 대신 속성을 묻는 요청(GETATTR)이 늘어 느려진다\n"
     "# 큰 미디어·로그처럼 한 서버만 쓰는 곳은 길게 두면 서버 부하가 준다. 디렉터리 목록이 늦게 보이는 문제는 acdir… 쪽이다",
     S5,
     [chk('마운트마다 최대 시간이 맞다', lines_eq(f'{D}/stale.txt', '.lab_q5'))])

b.choice('noac 의 대가',
         '설정 파일을 여러 서버가 NFS 로 나눠 보는데, 한 서버에서 바꾼 내용이 다른 서버에 1분 가까이 늦게 보입니다. 그래서 그 디렉터리를 `noac` 로 다시 붙이려 합니다. 무엇을 각오해야 할까요?',
         '캐시를 끄면 그 대신 무엇을 더 자주 해야 할지 생각해 보세요.',
         ['속성이 필요할 때마다 서버에 묻고 쓰기도 동기가 되어 느려진다',
          '서버가 꺼지면 그 디렉터리에 쓴 데이터를 잃을 수 있게 된다',
          '다른 서버가 쓰는 동안에는 그 파일을 읽을 수 없게 잠긴다',
          '읽기 전용으로 붙으므로 그 디렉터리에는 더 이상 쓸 수 없다'], 0,
         '`noac` 는 속성 캐시를 끄므로 변경은 바로 보이지만, 속성이 필요할 때마다(stat·열어 둔 파일 읽기 등) GETATTR 요청이 서버로 가고 쓰기도 동기로 바뀌어 느려지고 서버 부하가 늘어납니다. '
         '(noac 가 없어도 파일을 새로 열 때는 close-to-open 으로 서버에 다시 확인하므로, 늦게 보이는 것은 주로 열어 둔 파일과 stat 결과입니다.) '
         '데이터를 잃는 위험은 서버 쪽 async 의 문제이고, noac 가 잠금이나 읽기 전용을 만들지는 않습니다. 보통은 그 디렉터리만 `actimeo` 를 몇 초로 줄이는 절충을 먼저 씁니다.')

b.fill('적용된 옵션을 기본값까지 보기',
       '서버에서 지금 내보내고 있는 항목과, `/etc/exports` 에 적지 않은 기본값까지 포함한 실제 옵션을 모두 보려 합니다. 빈칸을 고르세요.',
       '내보내기를 바꾸는 옵션이 아니라 자세히 보여 주는 옵션입니다.',
       'exportfs -{0}',
       ['v', 'ra', 'u', 'f'], [0],
       '`exportfs -v` 는 지금 내보낸 항목을 sync·wdelay·root_squash 같은 기본값까지 펼쳐 보여 줍니다. `-ra` 는 /etc/exports 를 다시 읽어 반영하고, '
       '`-u` 는 내보내기를 거두며, `-f` 는 커널의 내보내기 표를 비웁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/nfs
cat exports clients.txt

# 클라이언트마다 줄에서 맞는 대상을 모두 찾고, 호스트 하나 > 네트워크 > 와일드카드 > * 순서로 먼저인 것의 ro·rw 를 받는다
# 네트워크가 둘 맞으면 줄에서 앞에 적힌 쪽이다. 맞는 것이 없으면 none
cat > access.txt <<'EOF'
/srv/backup ci.dev.example.com none
/srv/backup web01.example.com none
/srv/backup mon.ops.example.com rw
/srv/backup jump.ops.example.com ro
/srv/backup laptop7.example.com none
/srv/backup bk01.example.com ro
/srv/backup app01.example.com none
/srv/backup db01.dev.example.com none
/srv/data ci.dev.example.com rw
/srv/data web01.example.com ro
/srv/data mon.ops.example.com rw
/srv/data jump.ops.example.com rw
/srv/data laptop7.example.com rw
/srv/data bk01.example.com rw
/srv/data app01.example.com ro
/srv/data db01.dev.example.com ro
EOF

# 예: '*(rw) 192.0.2.0/24(ro)' 이면 192.0.2.x 는 줄 뒤쪽이어도 네트워크 항목(ro)을 받는다. 반대로 같은 종류 둘은 줄 순서를 따른다
# 실제 서버에서는 exportfs -v 와 클라이언트의 mount 결과로 확인한다. 헷갈리지 않게 한 클라이언트가 두 항목에 맞지 않도록 쓰는 편이 낫다''',
    3: EX + '''cd /srv/nfs

# async 가 적용된 줄과 그 바로 윗줄을 본다. 줄이 대상으로 시작하면 경로는 윗줄에 있다
grep -B 1 '(async' exportfs-v.txt

# "경로 대상" 으로 적는다. 대상은 ( 앞까지다
cat > async.txt <<'EOF'
/srv/www 192.0.2.40
/srv/data/projects 192.0.2.40
/srv/data/projects *.ci.example.com
/export/vm-images 192.0.2.40
/export/scratch/render 192.0.2.40
EOF

# async 는 빠르지만 서버 장애 때 데이터가 조용히 사라진다. 다시 만들 수 있는 캐시·임시 파일이 아니면 sync 로 바꾸고 exportfs -ra 로 반영한다
# 기본값은 sync 이다. exportfs -v 로 '적지 않았지만 적용된' 옵션까지 확인하는 습관을 들인다''',
    4: EX + '''cd /srv/nfs

# 마운트 지점과 rsize·wsize 만 뽑아 요청한 값과 실제 값을 나란히 본다
grep nfs fstab | grep -oE ' /[a-z/-]+ |[rw]size=[0-9]+'
grep nfs proc-mounts.txt | grep -oE ' /[a-z/-]+ |[rw]size=[0-9]+'

# 실제 값이 요청보다 작아진 마운트 지점만 적는다. fstab 에 크기를 적지 않은 줄은 넣지 않는다
printf '%s\\n' /data /mnt/media /home > smaller.txt

# 줄어든 것은 오류가 아니라 협상 결과다. 큰 순차 I/O 가 기대만큼 빠르지 않으면 서버의 최대 블록 크기(/proc/fs/nfsd/max_block_size)를 확인한다
# fstab 을 고치는 것만으로는 바뀌지 않고, 서버 쪽 한도를 올린 뒤 다시 마운트해야 한다''',
    5: EX + '''cd /srv/nfs
grep nfs fstab

# 옵션 칸에서 일반 파일의 최대 시간을 정하는 것만 본다
#   noac 이면 0, actimeo=N 이나 acregmax=N 이면 N, 둘 다 없으면 기본값 60
#   acregmin(최소)과 acdir…(디렉터리)은 답을 바꾸지 않는다
cat > stale.txt <<'EOF'
/data 60
/home 15
/etc/app/shared 0
/mnt/media 60
/var/spool/jobs 60
/mnt/logs 5
EOF

# 설정 파일처럼 다른 서버의 변경을 바로 봐야 하는 디렉터리는 actimeo 를 짧게 하거나 noac 를 쓴다. 대신 속성을 묻는 요청(GETATTR)이 늘어 느려진다
# 큰 미디어·로그처럼 한 서버만 쓰는 곳은 길게 두면 서버 부하가 준다. 디렉터리 목록이 늦게 보이는 문제는 acdir… 쪽이다''',
})

if __name__ == '__main__':
    preview(b)
