import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 806: 단원 53(운영 도구 한 줄씩: 성능·스케줄·sed·awk)의 짝 실습 9. 성능·스케줄 진단을 "표본을 읽고 결론을 내는" 스크립트와 실제 cron 줄 고치기로 해 본다.
# 비교한 기존 세트(리눅스 terminal·quiz 전체 + 같은 단원 퀴즈 162·165·169·173·177·269~273 + 형제 파일 641~805):
#  642·652·668·680·690·709·728·754(좀비·renice·ulimit·cron.d 줄 쓰기·vmstat 샘플·/proc/PID/stat CPU%·loadavg÷코어·MemAvailable·PSI·fd 누수·월말 판정·빠진 실행·스레드 수·코어별 /proc/stat·cron.d 줄 검사기),
#  725(k8s Pod 의 cpu.max·nr_throttled 한 개 읽기), 729:6(cgroup memory.events oom_kill·한도 90% 서비스 가리기), 548(iostat·sar·dmesg OOM 샘플 읽기), 123·677(flock·중복 실행 가드), 698(시작·종료 짝짓기), 270(cron 에서만 실패하는 작업),
#  269·652(load average·CPU 대기 구분 퀴즈), 711(쓰기 바이트), 688/733(같은 이름 프로세스 구분).
# 새로운 점 (DB·set 검색: nr_throttled 는 725 한 곳, wchan·pidstat·memory.stat·"cpus.effective" 는 0건):
#  1 서비스 열 개의 cgroup cpu.stat 중 "한도에 붙잡혀 기다린 시간 비율(throttled_usec/usage_usec)"로 가리기 — nr_throttled 횟수만 크고 비율은 작은 미끼, 많이 쓰지만 한 번도 안 붙잡힌 미끼 (725 는 한 Pod 에서 값 읽기)
#  2 memory.current 에서 page cache(memory.stat 의 file)를 빼고 실사용을 판정, events 의 high·oom 이력은 현재 압박과 다르다는 미끼 (729 는 oom_kill 과 current/max 만 봤다)
#  3 부하는 높은데 CPU 는 놀 때: ps 의 D 상태 작업이 가장 많이 몰린 대기 지점(wchan)과 그 작업 이름 (D 가 아닌 같은 wchan 과 이름에 D 가 든 미끼)
#  4 crontab 줄 세 개가 조용히 실패하는 이유(% 잘림·PATH·SHELL)를 cron 규칙으로 돌려 보며 고치기 (270 은 퀴즈, 728 은 환경을 비운 스크립트 한 개). 의도적으로 %를 쓴 줄을 건드리면 깨진다
#  5 같은 명령이 겹치는 두 스케줄로 같은 시각에 두 번 도는 시각 찾기 (분·시 칸 범위·간격·목록을 펼치는 계산; 668 은 다음 실행 시각 하나, 709 는 빠진 실행, 754 는 문법 검사)
#  6 pidstat 표본에서 "가장 많이 쓴 프로세스"가 아니라 평소보다 가장 크게 늘어난 프로세스 가리기 (680 은 한 PID 두 표본, 711 은 쓰기 바이트)
#  7 컨테이너에서 쓸 수 있는 CPU 수(cpu.max 쿼터와 cpuset 중 작은 값)로 load 판정 — 680 은 nproc 로 나눴다 (nproc 은 호스트 코어 수)
# 퀴즈: 마운트된 page cache 가 많은 컨테이너의 memory.current 판단(선택), 한도 대기 시간 키 고르기(빈칸), cpu.stat 두 번 읽어 비율 내는 순서(순서).
# 샌드박스 한계: /sys/fs/cgroup 은 읽기 전용(mkdir 불가)이고 이 컨테이너 한 개의 값뿐이라 서비스별 cgroup 은 /srv/lab 의 표본 폴더로 흉내 낸다. cron·pidstat·systemd 없음, D 상태 프로세스는 만들 수 없어 ps 출력 표본을 쓴다.
#   /proc/loadavg 는 호스트 값이다. 채점은 전부 채점 시각에 새로 만든 무작위 표본으로 하고, 표본·정답 파일은 채점 뒤 지운다. awk=mawk, perl 5.34, bash 있음.
# 학습자는 root (etude-linux, Ubuntu 22.04). 스크립트는 `bash 파일 인자` 로 실행된다.

CLEAN = "rm -rf /srv/lab /opt/etl /tmp/.g806 /tmp/.s806*; mkdir -p /srv/lab/out"

GEN1 = r'''my ($dir,$exp,$seed)=@ARGV; srand($seed);
my @pool=qw(api web batch worker cache queue search mailer report ingest sync auth);
@pool = sort { rand() <=> 0.5 } @pool;
my @roles=qw(busy busy short short big big tiny low high edge);
@roles = sort { rand() <=> 0.5 } @roles;
mkdir $dir; open(E,">$exp"); my @hit;
for my $i (0..$#roles) {
  my $n=$pool[$i]; my $r=$roles[$i]; mkdir "$dir/$n";
  my ($u,$per,$thr,$max,$ratio);
  my $mx = ["50000 100000","150000 100000","200000 100000","25000 100000"]->[int rand 4];
  if ($r eq 'busy') { $u=40_000_000+int rand 200_000_000; $per=int($u/90000); $thr=0; $ratio=0; $max= rand()<0.5 ? "max 100000" : "400000 100000"; }
  elsif ($r eq 'short') { $u=30_000_000+int rand 100_000_000; $per=int($u/100000)+200; $thr=int($per*0.8); $ratio=0.02+rand()*0.06; $max=$mx; }
  elsif ($r eq 'big') { $u=20_000_000+int rand 60_000_000; $per=int($u/50000); $thr=int($per*(0.3+rand()*0.5)); $ratio=0.15+rand()*0.4; $max=$mx; }
  elsif ($r eq 'tiny') { $u=200_000+int rand 900_000; $per=40+int rand 30; $thr=5+int rand 20; $ratio=0.25+rand()*0.4; $max=$mx; }
  elsif ($r eq 'low') { $u=10_000_000+int rand 50_000_000; $per=int($u/80000); $thr=int($per*0.3); $ratio=0.085+rand()*0.0049; $max=$mx; }
  elsif ($r eq 'high') { $u=10_000_000+int rand 50_000_000; $per=int($u/80000); $thr=int($per*0.3); $ratio=0.1105+rand()*0.02; $max=$mx; }
  else { $u=5_000_000+int rand 5_000_000; $per=int($u/70000); $thr=int($per*0.4); $ratio=0.0905+rand()*0.003; $max=$mx; }
  my $x=int($u*$ratio);
  my $usr=int($u*0.8); my $sys=$u-$usr;
  open(F,">$dir/$n/cpu.stat");
  print F "usage_usec $u\nuser_usec $usr\nsystem_usec $sys\ncore_sched.force_idle_usec 0\nnr_periods $per\nnr_throttled $thr\nthrottled_usec $x\nnr_bursts 0\nburst_usec 0\n"; close F;
  open(F,">$dir/$n/cpu.max"); print F "$max\n"; close F;
  push @hit,$n if $x*10 >= $u;
}
print E "$_\n" for sort @hit; close E;
'''
GEN2 = r'''my ($dir,$exp,$seed)=@ARGV; srand($seed);
my @pool=qw(api web batch worker cache queue search mailer report ingest sync auth);
@pool = sort { rand() <=> 0.5 } @pool;
my @roles=qw(real real cache cache calm calm nolimit edgeok edgebad oldoom);
@roles = sort { rand() <=> 0.5 } @roles;
mkdir $dir; my (@real,@cache);
my $M=1048576;
for my $i (0..$#roles) {
  my $n=$pool[$i]; my $r=$roles[$i]; mkdir "$dir/$n";
  my $max = (256,512,1024,2048)[int rand 4] * $M;
  my ($cur,$file,$high,$oom,$kill)=(0,0,0,0,0); my $mx=$max;
  if ($r eq 'real') { $cur=int($max*(0.85+rand()*0.1)); $file=int($cur*(0.03+rand()*0.1)); }
  elsif ($r eq 'cache') { $cur=int($max*(0.85+rand()*0.14)); $file=int($cur*(0.7+rand()*0.2)); $high=1000+int rand 9000; }
  elsif ($r eq 'calm') { $cur=int($max*(0.2+rand()*0.4)); $file=int($cur*(0.1+rand()*0.5)); }
  elsif ($r eq 'nolimit') { $mx='max'; $cur=(900+int rand 900)*$M; $file=int($cur*0.1); }
  elsif ($r eq 'edgeok') { $cur=int($max*0.93); $file=int($max*(0.93-0.7925-rand()*0.005)); }
  elsif ($r eq 'edgebad') { $cur=int($max*0.93); $file=int($max*(0.93-0.8075+rand()*0.005)); }
  else { $cur=int($max*(0.3+rand()*0.2)); $file=int($cur*0.2); $oom=3; $kill=3; $high=40; }
  my $anon=$cur-$file-int($cur*0.02); my $kern=$cur-$file-$anon;
  my $fm=int($file*0.2); my $fd=int($file*0.01); my $af=int($file*0.4); my $if=$file-$af;
  open(F,">$dir/$n/memory.current"); print F "$cur\n"; close F;
  open(F,">$dir/$n/memory.max"); print F "$mx\n"; close F;
  open(F,">$dir/$n/memory.events"); print F "low 0\nhigh $high\nmax $oom\noom $oom\noom_kill $kill\noom_group_kill 0\n"; close F;
  open(F,">$dir/$n/memory.stat");
  print F "anon $anon\nfile $file\nkernel $kern\nkernel_stack 0\npagetables 0\nsec_pagetables 0\npercpu 0\nsock 0\nvmalloc 0\nshmem 0\nzswap 0\nzswapped 0\nfile_mapped $fm\nfile_dirty $fd\nfile_writeback 0\nswapcached 0\nanon_thp 0\nfile_thp 0\nshmem_thp 0\ninactive_anon 0\nactive_anon $anon\ninactive_file $if\nactive_file $af\nunevictable 0\nslab_reclaimable 0\nslab_unreclaimable 0\nslab 0\nworkingset_refault_anon 0\nworkingset_refault_file 0\npgfault 12345\npgmajfault 12\n"; close F;
  next if $mx eq 'max';
  my $real=$cur-$file;
  if ($real*100 >= 80*$max) { push @real,$n } elsif ($cur*100 >= 80*$max) { push @cache,$n }
}
open(E,">$exp"); print E "$_\n" for sort ((map {"$_ REAL"} @real), (map {"$_ CACHE"} @cache)); close E;
'''
GEN3 = r'''my ($file,$exp,$seed)=@ARGV; srand($seed);
sub shuf { my @a=@_; for (my $i=$#a;$i>0;$i--){ my $j=int rand($i+1); @a[$i,$j]=@a[$j,$i]; } @a }
my @dw=shuf(qw(nfs_wait_bit_killable io_schedule jbd2_log_wait_commit blk_mq_get_tag rpc_wait_bit_killable wait_on_page_bit_common folio_wait_bit_common));
my @dc=shuf(qw(rsync backup mysqld php-fpm find tar logrotate cp updatedb dockerd python3));
my @cnt=(6+int rand 4, 3+int rand 2, 1+int rand 2, 1);
my @rows;
my @dstat=('D','Ds','D+','DN','D<','Dl');
for my $k (0..3) {
  for my $t (1..$cnt[$k]) { push @rows,[ $dstat[int rand 6], $dw[$k], $dc[int rand 11] ]; }
}
# 이긴 wchan 의 comm
my %w; for my $r (@rows) { $w{$r->[1]}{$r->[2]}=1 if $r->[1] eq $dw[0]; }
my @sw=qw(do_epoll_wait futex_wait_queue hrtimer_nanosleep pipe_read do_wait unix_stream_read_generic);
my @sc=qw(Dispatcher nginx sshd systemd bash sleep Dbus-daemon cron node java redis-server cupsd chronyd);
for (1..(30+int rand 20)) { push @rows,[ ('S','Ss','Sl','S<','Ssl')[int rand 5], $sw[int rand 6], $sc[int rand 13] ]; }
for (1..(2+int rand 3)) { push @rows,[ 'R', '-', ('stress','gzip','awk')[int rand 3] ]; }
push @rows,[ 'Z','-','defunct' ] for 1..2;
for (1..5) { push @rows,[ 'I','worker_thread','kworker/'.int(rand 9).':'.int(rand 4) ]; }
push @rows,[ 'S', $dw[0], 'Dnsmasq' ], [ 'Ss', $dw[0], 'nfsiod' ];   # 같은 wchan 이라도 상태가 S 면 세지 않는다 (이름에 D 가 든 것도 미끼)
@rows = shuf(@rows);
my $pid=1; open(F,">$file");
printf F "%7s %-5s %-24s %s\n","PID","STAT","WCHAN","COMMAND";
for my $r (@rows) { $pid += 1+int rand 40; printf F "%7d %-5s %-24s %s\n",$pid,$r->[0],$r->[1],$r->[2]; }
close F;
open(E,">$exp"); print E "$dw[0]\n"; print E join(',',sort keys %{$w{$dw[0]}}),"\n"; close E;
'''
GEN5 = r'''my ($file,$exp,$seed)=@ARGV; srand($seed);
sub r { int rand($_[0]) }
sub exp1 { my ($f,$lo,$hi)=@_; my %s; for my $p (split /,/,$f) { my $st=1; if ($p=~s{/(\d+)$}{}) { $st=$1 } my ($a,$b); if ($p eq '*') {($a,$b)=($lo,$hi)} elsif ($p=~/^(\d+)-(\d+)$/) {($a,$b)=($1,$2)} else {($a,$b)=($p,$p)} for (my $v=$a;$v<=$b;$v+=$st){$s{$v}=1} } sort {$a<=>$b} keys %s }
my @cmd=map {"/opt/jobs/$_.sh"} (sort { rand()<=>0.5 } qw(sync backup report cleanup index export rotate))[0..5];
my @L;
my $h=1+r(5); my $m=5*(1+r(3));
# A: 겹침 하나 (간격 + 목록)
push @L,["*/15",$h,$cmd[0]]; push @L,["0,$m",join(',',$h,$h+1),$cmd[0]];
# B: 같은 명령 다른 시각 (겹치지 않음)
push @L,["5",$h+3,$cmd[1]]; push @L,["35",$h+3,$cmd[1]];
# C: 시각만 같고 명령이 다름
push @L,["0",$h+8,$cmd[2]]; push @L,["0",$h+8,$cmd[3]];
# D: 간격이 두 군데에서 만나는 경우
push @L,["0","*/6",$cmd[4]]; push @L,["0","0-12/4",$cmd[4]];
# E: 같은 줄 안에서 목록이 겹침 (한 번만 센다) + 다른 줄은 겹치지 않음
push @L,["30","7,7-8",$cmd[5]]; push @L,["31","7-8",$cmd[5]];
@L = sort { rand()<=>0.5 } @L;
open(F,">$file"); print F "# crontab\nSHELL=/bin/sh\n\n";
for my $l (@L) { my $sep=(" ","  ","\t")[r(3)]; print F join($sep,$l->[0],$l->[1],'*','*','*',$l->[2]),"\n"; } close F;
my %fire;
for my $i (0..$#L) { my @mm=exp1($L[$i][0],0,59); my @hh=exp1($L[$i][1],0,23); my %seen; for my $x (@hh){ for my $y (@mm){ $fire{sprintf("%02d:%02d",$x,$y)." $L[$i][2]"}++ } } }
open(E,">$exp"); print E "$_\n" for sort grep {$fire{$_}>1} keys %fire; close E;
'''
GEN6 = r'''my ($file,$exp,$seed)=@ARGV; srand($seed);
sub r { int rand($_[0]) }
my $N=12; my $bi=2+r(8); my $zi; do { $zi=1+r(10) } while ($zi==$bi);
my %p; my @pid; my %used; sub np { my $x; do { $x=1000+r(30000) } while ($used{$x}++); $x }
my @cm=qw(mysqld nginx php-fpm java python3 node cron rsyslogd);
my @s=sort { rand()<=>0.5 } @cm;
my $A={pid=>np(),cm=>$s[0]}; my $X={pid=>np(),cm=>$s[1]}; my $Y={pid=>np(),cm=>$s[2]}; my $Z={pid=>np(),cm=>$s[3]};
my $W={pid=>np(),cm=>$s[4]}; my @wk=map {{pid=>np(),cm=>'worker'}} 1..3;
my @tot; my @rows;
for my $i (0..$N-1) {
  my @r;
  push @r,[$A,55+r(10)];
  push @r,[$W,22+r(6)];
  push @r,[$X,(r(2)? 1+r(4) : 0)] if $i != $bi; 
  push @r,[$X,45+r(15)] if $i==$bi;
  push @r,[$Y,28+r(8)] if $i==$bi;
  push @r,[$Z,48+r(10)] if $i==$zi;
  for my $w (@wk) { push @r,[$w,2+r(14)] if r(10)<7; }
  @r = grep { $_->[1] > 0 } @r;
  $rows[$i]=\@r; my $t=0; $t+=$_->[1] for @r; $tot[$i]=$t;
}
# 이 표본의 최대 합 구간이 bi 가 되도록 확인
my $mx=0; my $mi=-1; for my $i (0..$N-1) { if ($tot[$i]>$mx) { $mx=$tot[$i]; $mi=$i } }
my $ties=0; for my $i (0..$N-1) { $ties++ if $tot[$i]==$mx }
my %v0; for my $i (0..$N-1) { for my $e (@{$rows[$i]}) { $v0{$e->[0]{pid}}[$i]=$e->[1]; } }
my @dl; for my $pd (keys %v0) { my $sum=0; for my $i (0..$N-1) { next if $i==$bi; $sum+=($v0{$pd}[$i]||0); } push @dl, ($v0{$pd}[$bi]||0)-$sum/($N-1); }
@dl = sort { $b <=> $a } @dl;
exec $^X, $0, $file, $exp, $seed+1000 if $mi != $bi || $ties != 1 || $dl[0]-$dl[1] < 2;
open(F,">$file"); print F "Linux 5.15.0-91-generic (app01) \t11/27/2026 \t_x86_64_\t(4 CPU)\n\n";
for my $i (0..$N-1) {
  my $t=sprintf("10:%02d:%02d",int((5*($i+1))/60),(5*($i+1))%60);
  printf F "%s      UID       PID    %%usr %%system  %%guest   %%wait    %%CPU   CPU  Command\n",$t;
  for my $e (sort { rand()<=>0.5 } @{$rows[$i]}) { my ($pp,$c)=@$e; my $sy=int($c*0.2); my $us=$c-$sy; printf F "%s %8d %9d %7.2f %7.2f %7.2f %7.2f %7.2f %5d  %s\n",$t,1000,$pp->{pid},$us,$sy,0,0,$c,r(4),$pp->{cm}; }
  print F "\n";
}
print F "Average:      UID       PID    %usr %system  %guest   %wait    %CPU   CPU  Command\nAverage:     1000       $A->{pid}   40.00   10.00    0.00    0.00   50.00     -  $A->{cm}\nAverage:     1000       $Z->{pid}  900.00  900.00    0.00    0.00  999.00     -  $Z->{cm}\n";
close F;
# 기대값
my $best=-1; my $bp;
my %pids; for my $i (0..$N-1) { for my $e (@{$rows[$i]}) { $pids{$e->[0]{pid}}=$e->[0]; } }
my %v; for my $i (0..$N-1) { for my $e (@{$rows[$i]}) { $v{$e->[0]{pid}}[$i]=$e->[1]; } }
for my $pd (keys %pids) { my $sum=0; for my $i (0..$N-1) { next if $i==$bi; $sum+=($v{$pd}[$i]||0); } my $d=($v{$pd}[$bi]||0)-$sum/($N-1); if ($d>$best) {$best=$d;$bp=$pd} }
open(E,">$exp"); print E "$bp $pids{$bp}{cm}\n"; close E;
'''
GEN7 = r'''my ($dir,$la,$exp,$seed)=@ARGV; srand($seed);
sub r { int rand($_[0]) }
my @sets=(["0-3",4],["0-7",8],["0-1,4-5",4],["2-3",2],["0,2,4-6",5]);
my $cs=$sets[r(5)]; my $n=$cs->[1];
my ($max,$eff);
my $k=r(3);
if ($k==0) { my $q=(50,150,250,350)[r(4)]*1000; $max="$q 100000"; $eff=$q/100000; }
elsif ($k==1) { $max="max 100000"; $eff=$n; }
else { my $q=($n+2)*100000; $max="$q 100000"; $eff=$n; }
if ($eff>$n) { $eff=$n }
mkdir $dir; open(F,">$dir/cpu.max"); print F "$max\n"; close F;
open(F,">$dir/cpuset.cpus.effective"); print F "$cs->[0]\n"; close F;
my $load = r(2) ? sprintf("%.2f",$eff*(1.15+rand()*1.5)) : sprintf("%.2f",$eff*(0.1+rand()*0.75));
open(F,">$la"); printf F "%s %.2f %.2f %d/%d %d\n",$load,$load*0.8,$load*0.6,1+r(5),100+r(900),1000+r(30000); close F;
open(E,">$exp"); printf E "cpus %.2f\n%s\n",$eff,($load>$eff?"OVERLOADED":"OK"); close E;
'''
RUN4 = r'''# 사용법: perl cronrun.pl 파일  (cron 이 줄을 실행하는 방식을 흉내 낸다)
my %env = (PATH => '/usr/bin:/bin', SHELL => '/bin/sh', HOME => '/root', LOGNAME => 'root');
open(my $f, '<', $ARGV[0]) or die "열 수 없음: $ARGV[0]\n";
my $n = 0;
while (my $l = <$f>) {
  chomp $l;
  next if $l =~ /^\s*(#|$)/;
  if ($l =~ /^\s*([A-Za-z_]\w*)\s*=\s*(.*?)\s*$/) { my ($k, $v) = ($1, $2); $v =~ s/^(["'])(.*)\1$/$2/; $env{$k} = $v; next }
  next unless $l =~ /^\s*(\S+\s+\S+\s+\S+\s+\S+\s+\S+)\s+(.*)$/;
  my ($t, $cmd) = ($1, $2); $n++;
  my ($c, @rest) = split /(?<!\\)%/, $cmd, -1;
  $c =~ s/\\%/%/g; s/\\%/%/g for @rest;
  my $in = '/dev/null';
  if (@rest) { $in = "/tmp/.cronin.$$.$n"; open(my $o, '>', $in); print $o join("\n", @rest), "\n"; close $o }
  my $pid = fork();
  if (!$pid) { open(STDIN, '<', $in); %ENV = %env; exec { $env{SHELL} } $env{SHELL}, '-c', $c; exit 127 }
  waitpid($pid, 0); unlink $in if @rest;
  print STDERR "[작업 $n] 종료 코드 ", $? >> 8, "\n";
}
'''


def mk_setup(gen, call):
    """표본 생성기를 임시 파일로 두고 한 번 돌린 뒤 지운다 (학습자가 생성기를 읽지 못하게)."""
    return CLEAN + "\ncat > /tmp/.s806.pl <<'GENEOF'\n" + gen + "\nGENEOF\n" + call + "\nrm -f /tmp/.s806.pl /tmp/.s806.e\n"


def gchk(label, gen, body, nargs_note=''):
    """채점 시각에 생성기로 새 표본과 정답을 만들고 body 를 돌린 뒤 모두 지운다."""
    cmd = ("G=/tmp/.g806; rm -rf $G; mkdir -p $G; cat > $G/gen.pl <<'GENEOF'\n" + gen + "\nGENEOF\n"
           "S=1$(date +%N | tail -c 6); r=1; ( " + body + " ) && r=0; rm -rf $G; exit $r")
    return chk(label, cmd)


b = SetBuilder(806, '성능·스케줄 진단 손연습: 한도에 붙잡힌 서비스, 진짜 메모리 압박, D 상태 대기, cron 조용한 실패, 겹친 스케줄, 치솟은 원인, 컨테이너 CPU 예산',
               '앞 단원에서 한 줄씩 읽어 본 성능·스케줄 도구를 "결론을 내는 일"로 직접 해 봅니다. 서비스별 cgroup 기록에서 CPU 한도에 붙잡힌 서비스를 가려내고, 페이지 캐시와 진짜 메모리 압박을 구분하고, 부하는 높은데 CPU 가 노는 서버에서 D 상태 작업이 몰린 곳을 찾고, 조용히 실패하는 cron 줄을 고치고, 같은 명령이 겹쳐 두 번 도는 시각과 갑자기 치솟은 원인 프로세스를 찾습니다. 채점은 매번 새로 만든 무작위 표본으로 하니 손으로 쓴 답은 통하지 않습니다.',
               'linux', '리눅스', 53, 90, '🩺',
               [{"title": "Control Group v2 — Documentation (cpu.stat, memory.stat)", "url": "https://docs.kernel.org/admin-guide/cgroup-v2.html"},
                {"title": "crontab(5)", "url": "https://man7.org/linux/man-pages/man5/crontab.5.html"},
                {"title": "ps(1) — STAT, WCHAN", "url": "https://man7.org/linux/man-pages/man1/ps.1.html"},
                {"title": "pidstat(1)", "url": "https://man7.org/linux/man-pages/man1/pidstat.1.html"},
                {"title": "GNU awk User's Guide", "url": "https://www.gnu.org/software/gawk/manual/gawk.html"}], 806)

# ---------- 1 한도에 붙잡힌 서비스
b.nt('사용량은 비슷한데 응답이 느린 서비스: 서비스별 CPU 기록에서 가려내기',
     '서비스 여러 개가 각자 cgroup 한도를 받고 돕니다. 서비스마다 폴더가 있고 그 안에 `cpu.stat` 과 `cpu.max` 가 들어 있는 표본이 `/srv/lab/cg` 에 있습니다. 표본 폴더를 인자로 받아 **CPU 한도 때문에 기다린 시간이 쓴 시간의 10% 이상인 서비스**의 이름을 한 줄에 하나씩, 이름 순으로 출력하는 `/srv/lab/throttled.sh` 를 만드세요(`bash /srv/lab/throttled.sh 폴더` 로 실행됩니다).\n\n'
     '- `cpu.stat` 의 값은 모두 누적입니다. 쓴 시간은 `usage_usec`, 한도 때문에 기다린 시간은 `throttled_usec` 입니다.\n'
     '- 해당하는 서비스가 없으면 아무것도 출력하지 않습니다.\n'
     '- 채점은 새로 만든 다른 표본 폴더로 합니다.',
     '"몇 번 붙잡혔나"와 "얼마나 오래 기다렸나"는 다른 값이고, 이 문제는 기다린 시간을 쓴 시간에 견줍니다. 키 이름으로 값을 골라 곱셈으로 비교하면 소수점 걱정이 없습니다.',
     "cat > /srv/lab/throttled.sh <<'EOF'\n#!/bin/bash\nfor d in \"$1\"/*/; do\n  n=$(basename \"$d\")\n  awk -v n=\"$n\" '$1==\"usage_usec\"{u=$2} $1==\"throttled_usec\"{t=$2} END{ if (t*10>=u) print n }' \"$d/cpu.stat\"\ndone | sort\nEOF\nbash /srv/lab/throttled.sh /srv/lab/cg\n\n# nr_throttled 가 커도 짧게 기다렸으면 비율이 낮고, 한 번도 안 붙잡힌 서비스는 사용량이 커도 제외된다",
     mk_setup(GEN1, "perl /tmp/.s806.pl /srv/lab/cg /tmp/.s806.e 7"),
     [gchk('새로 만든 표본 폴더에서 해당하는 서비스 이름만 이름 순으로 나온다', GEN1,
           'perl $G/gen.pl $G/d $G/e $S; [ -f /srv/lab/throttled.sh ] && timeout 8 bash /srv/lab/throttled.sh $G/d > $G/o 2>/dev/null </dev/null; cmp -s $G/o $G/e && [ -s $G/e ]'),
      gchk('다른 표본 폴더 위치와 다른 값에서도 맞다', GEN1,
           'mkdir -p $G/x; perl $G/gen.pl $G/x/d2 $G/e $((S+17)); [ -f /srv/lab/throttled.sh ] && timeout 8 bash /srv/lab/throttled.sh $G/x/d2 > $G/o 2>/dev/null </dev/null; cmp -s $G/o $G/e && [ -s $G/e ]')])

# ---------- 2 진짜 메모리 압박
b.nt('메모리가 한도 끝까지 찬 서비스들: 정말 위험한 것과 캐시인 것',
     '서비스별 cgroup 메모리 기록이 `/srv/lab/mem` 에 있습니다. 서비스마다 `memory.current`(지금 쓰는 바이트), `memory.max`(한도, `max` 면 한도 없음), `memory.stat`, `memory.events` 가 있습니다. 폴더를 인자로 받아 한도의 **80% 이상을 쓰는 서비스**를 이름 순으로 `이름 REAL` 또는 `이름 CACHE` 형식으로 한 줄씩 출력하는 `/srv/lab/mempress.sh` 를 만드세요(`bash /srv/lab/mempress.sh 폴더`).\n\n'
     '- 페이지 캐시는 부족하면 커널이 회수하니, `memory.stat` 의 `file` 값을 뺀 **`memory.current - file` 이 한도의 80% 이상이면 `REAL`** 입니다.\n'
     '- 그렇지 않지만 `memory.current` 자체는 한도의 80% 이상이면 `CACHE` 입니다.\n'
     '- 한도가 `max` 인 서비스와 둘 다 80% 미만인 서비스는 출력하지 않습니다. `memory.events` 의 값은 판정에 쓰지 않습니다(과거의 누적입니다). 채점은 새로 만든 표본으로 합니다.',
     '`memory.stat` 에는 이름이 `file` 로 시작하는 줄이 여러 개 있습니다. 줄이 아니라 첫 칸이 정확히 같은 줄을 골라야 합니다. 곱셈으로 비교하면 소수점 없이 비율을 가릅니다.',
     "cat > /srv/lab/mempress.sh <<'EOF'\n#!/bin/bash\nfor d in \"$1\"/*/; do\n  n=$(basename \"$d\"); cur=$(cat \"$d/memory.current\"); max=$(cat \"$d/memory.max\")\n  [ \"$max\" = max ] && continue\n  file=$(awk '$1==\"file\"{print $2}' \"$d/memory.stat\")\n  if [ $(( (cur-file)*100 )) -ge $(( max*80 )) ]; then echo \"$n REAL\"\n  elif [ $(( cur*100 )) -ge $(( max*80 )) ]; then echo \"$n CACHE\"; fi\ndone | LC_ALL=C sort\nEOF\nbash /srv/lab/mempress.sh /srv/lab/mem\n\n# file 은 file_mapped·file_dirty 와 다른 줄이다. current 가 거의 찼어도 대부분 file 이면 회수 가능한 캐시다",
     mk_setup(GEN2, "perl /tmp/.s806.pl /srv/lab/mem /tmp/.s806.e 11"),
     [gchk('새로 만든 표본에서 서비스별 판정 줄이 이름 순으로 맞게 나온다', GEN2,
           'perl $G/gen.pl $G/d $G/e $S; [ -f /srv/lab/mempress.sh ] && timeout 8 bash /srv/lab/mempress.sh $G/d > $G/o 2>/dev/null </dev/null; cmp -s $G/o $G/e && [ -s $G/e ]'),
      gchk('한도 근처 경계값이 든 다른 표본에서도 맞다', GEN2,
           'perl $G/gen.pl $G/d $G/e $((S+29)); [ -f /srv/lab/mempress.sh ] && timeout 8 bash /srv/lab/mempress.sh $G/d > $G/o 2>/dev/null </dev/null; cmp -s $G/o $G/e && [ -s $G/e ]')])

# ---------- 3 D 상태
b.nt('load average 는 높은데 CPU 는 놀고 있다: 작업이 몰려 기다리는 곳 찾기',
     '서버의 load average 는 높은데 `top` 의 CPU 는 대부분 놀고 있습니다. 누군가 `ps -eo pid,stat,wchan:24,comm` 으로 떠 둔 출력이 `/srv/lab/ps_sample.txt` 에 있습니다(첫 줄은 머리글, 칸은 PID·STAT·WCHAN·COMMAND). 파일을 인자로 받아 아래 두 줄을 출력하는 `/srv/lab/waiters.sh` 를 만드세요(`bash /srv/lab/waiters.sh 파일`).\n\n'
     '- 첫 줄: **STAT 이 `D` 로 시작하는 작업**(디스크·네트워크 입출력을 기다리며 깨울 수 없는 상태)이 가장 많이 몰려 기다리는 WCHAN 이름(가장 많은 곳은 하나뿐입니다).\n'
     '- 둘째 줄: 그 WCHAN 에서 기다리는 `D` 작업들의 COMMAND 를 **중복 없이 이름 순(바이트 순서)** 으로 쉼표(공백 없이)로 이은 한 줄.\n'
     '채점은 새로 만든 다른 표본으로 합니다.',
     '전체 작업 수가 아니라 상태가 정해진 작업만 세어야 합니다. 상태 칸에는 D 뒤에 다른 문자가 붙은 것도 있고, 이름 칸에 D 가 들어 있는 작업은 상태와 무관합니다.',
     "cat > /srv/lab/waiters.sh <<'EOF'\n#!/bin/bash\nw=$(awk 'NR>1 && $2 ~ /^D/ {c[$3]++} END{for(k in c) print c[k], k}' \"$1\" | sort -rn | head -1 | cut -d' ' -f2)\necho \"$w\"\nawk -v w=\"$w\" 'NR>1 && $2 ~ /^D/ && $3==w {print $4}' \"$1\" | LC_ALL=C sort -u | paste -sd, -\nEOF\nbash /srv/lab/waiters.sh /srv/lab/ps_sample.txt\n\n# 같은 WCHAN 에 있어도 STAT 이 S 인 작업, COMMAND 에 D 가 든 작업은 세지 않는다",
     mk_setup(GEN3, "perl /tmp/.s806.pl /srv/lab/ps_sample.txt /tmp/.s806.e 3"),
     [gchk('새로 만든 표본에서 가장 많이 몰린 대기 지점과 작업 이름이 맞다', GEN3,
           'perl $G/gen.pl $G/p $G/e $S; [ -f /srv/lab/waiters.sh ] && timeout 8 bash /srv/lab/waiters.sh $G/p > $G/o 2>/dev/null </dev/null; cmp -s $G/o $G/e && [ -s $G/e ]'),
      gchk('다른 표본에서도 맞다', GEN3,
           'perl $G/gen.pl $G/p $G/e $((S+41)); [ -f /srv/lab/waiters.sh ] && timeout 8 bash /srv/lab/waiters.sh $G/p > $G/o 2>/dev/null </dev/null; cmp -s $G/o $G/e && [ -s $G/e ]')])

# ---------- 4 cron 조용한 실패
CRON_ORIG = '''# 밤마다 도는 작업 (사용자 crontab 형식, 위에서 아래로 읽는다)
*/5 * * * * echo "stamp $(date +%s)" > /srv/lab/out/stamp.txt
10 2 * * * etl-report > /srv/lab/out/report.txt
20 2 * * * [[ -s /srv/lab/data/flag ]] && echo "flag-ok $(cat /srv/lab/data/flag)" > /srv/lab/out/flag.txt
30 2 * * * wc -c < /srv/lab/data/flag > /srv/lab/out/len.txt
40 2 * * * cat > /srv/lab/out/note.txt%line-A%line-B
'''
CRON4_SETUP = (CLEAN + "\nmkdir -p /srv/lab/data /opt/etl/bin\necho setup-flag-1 > /srv/lab/data/flag\n"
               "printf '#!/bin/sh\\necho \"report $(cat /srv/lab/data/flag)\"\\n' > /opt/etl/bin/etl-report; chmod +x /opt/etl/bin/etl-report\n"
               "cat > /srv/lab/jobs.cron <<'EOF'\n" + CRON_ORIG + "EOF\n"
               "cat > /srv/lab/cronrun.pl <<'EOF'\n" + RUN4 + "EOF\n")
CRON4_RUN = (r'''G=/tmp/.g806; rm -rf $G; mkdir -p $G; cat > $G/run.pl <<'RUNEOF'
''' + RUN4 + r'''RUNEOF
T=$(date +%s%N | tail -c 8); mkdir -p /srv/lab/data /opt/etl/bin; echo "tok-$T" > /srv/lab/data/flag
printf '#!/bin/sh\necho "report $(cat /srv/lab/data/flag)"\n' > /opt/etl/bin/etl-report; chmod +x /opt/etl/bin/etl-report
rm -rf /srv/lab/out; mkdir -p /srv/lab/out; t0=$(date +%s); timeout 10 perl $G/run.pl /srv/lab/jobs.cron >/dev/null 2>&1 </dev/null; t1=$(date +%s); r=1; ( ''')
CRON4_END = r''' ) && r=0; rm -rf $G /srv/lab/out/*; exit $r'''

b.nt('밤마다 도는 작업 중 세 개가 결과 파일을 남기지 않는다',
     '`/srv/lab/jobs.cron` 은 crontab 형식의 작업 다섯 줄입니다. 작업마다 `/srv/lab/out/` 아래에 결과 파일을 남겨야 하는데, 어젯밤 세 작업은 제대로 된 결과가 없었고 나머지 두 작업은 잘 남겼습니다. 이 샌드박스에는 cron 이 없어서, cron 이 줄을 실행하는 방식을 흉내 내는 `perl /srv/lab/cronrun.pl /srv/lab/jobs.cron` 이 있습니다(각 작업의 종료 코드를 알려 주고 파일은 위에서 아래로 읽습니다).\n\n'
     '`/srv/lab/jobs.cron` 을 고쳐 **다섯 작업이 모두 제대로 된 결과 파일을 남기게** 하세요.\n'
     '- 작업 줄의 시간 5칸과 결과 파일 경로는 그대로 두고, 줄을 지우거나 합치지 않습니다.\n'
     '- 잘 돌던 두 작업은 계속 같은 결과를 내야 합니다.\n'
     '- 도구를 `/usr/bin` 같은 시스템 폴더로 복사하거나 링크해서 해결하지 않습니다.\n'
     '- crontab 의 환경 줄(`이름=값`)에서는 `$PATH` 같은 변수 확장이 되지 않고, 환경 줄은 작업 줄보다 위에 있어야 그 아래 작업에 적용됩니다.',
     'cron 은 최소한의 환경(PATH 는 /usr/bin:/bin, 쉘은 /bin/sh 라 [[ 는 안 됨)으로 작업을 실행하고, crontab 줄에서 % 는 특별한 글자입니다. `cronrun.pl` 이 알려 주는 종료 코드와 오류 메시지를 줄마다 읽고, 잘 돌던 줄이 왜 잘 도는지도 함께 보세요.',
     "cat > /srv/lab/jobs.cron <<'EOF'\nSHELL=/bin/bash\nPATH=/opt/etl/bin:/usr/bin:/bin\n*/5 * * * * echo \"stamp $(date +\\%s)\" > /srv/lab/out/stamp.txt\n10 2 * * * etl-report > /srv/lab/out/report.txt\n20 2 * * * [[ -s /srv/lab/data/flag ]] && echo \"flag-ok $(cat /srv/lab/data/flag)\" > /srv/lab/out/flag.txt\n30 2 * * * wc -c < /srv/lab/data/flag > /srv/lab/out/len.txt\n40 2 * * * cat > /srv/lab/out/note.txt%line-A%line-B\nEOF\nperl /srv/lab/cronrun.pl /srv/lab/jobs.cron\n\n# 첫 % 부터는 명령이 잘리고 나머지는 표준입력이 된다(\\% 로 막는다). 마지막 줄은 일부러 % 로 입력을 넘기니 그대로 둔다. 환경 줄은 작업 줄보다 위에 쓴다. PATH 는 기본값에 덧붙인다",
     CRON4_SETUP,
     [chk('작업 줄 다섯 개와 시간 칸·결과 파일 경로가 그대로이고 시스템 폴더에 도구를 복사하지 않았다',
          r'''l=/srv/lab/jobs.cron; [ -f $l ] || exit 1; [ ! -e /usr/bin/etl-report ] && [ ! -e /bin/etl-report ] && [ ! -e /usr/local/bin/etl-report ] || exit 1; [ "$(grep -cE '^\*/5 \* \* \* \* .*out/stamp\.txt' $l)" = 1 ] && [ "$(grep -cE '^10 2 \* \* \* .*out/report\.txt' $l)" = 1 ] && [ "$(grep -cE '^20 2 \* \* \* .*out/flag\.txt' $l)" = 1 ] && [ "$(grep -cE '^30 2 \* \* \* .*out/len\.txt' $l)" = 1 ] && [ "$(grep -cE '^40 2 \* \* \* .*out/note\.txt' $l)" = 1 ] && [ "$(grep -cE '^[0-9*]' $l)" = 5 ]'''),
      chk('시각을 남기는 작업이 결과 파일에 지금 시각을 한 줄 남긴다',
          CRON4_RUN + r'''[ "$(wc -l < /srv/lab/out/stamp.txt)" = 1 ] && n=$(sed -n 's/^stamp \([0-9]*\)$/\1/p' /srv/lab/out/stamp.txt) && [ -n "$n" ] && [ $n -ge $((t0-1)) ] && [ $n -le $((t1+1)) ]''' + CRON4_END),
      chk('도구를 부르는 작업이 새 보고서 줄을 남긴다',
          CRON4_RUN + r'''[ "$(cat /srv/lab/out/report.txt)" = "report tok-$T" ]''' + CRON4_END),
      chk('파일 검사 뒤 확인 줄을 남기는 작업이 결과를 남긴다',
          CRON4_RUN + r'''[ "$(cat /srv/lab/out/flag.txt)" = "flag-ok tok-$T" ]''' + CRON4_END),
      chk('잘 돌던 두 작업은 같은 결과를 낸다',
          CRON4_RUN + r'''[ "$(cat /srv/lab/out/len.txt | tr -d ' ')" = "$(printf 'tok-%s\n' $T | wc -c | tr -d ' ')" ] && [ "$(cat /srv/lab/out/note.txt)" = "$(printf 'line-A\nline-B')" ]''' + CRON4_END)])

# ---------- 5 겹친 스케줄
b.nt('같은 작업이 어떤 시각에는 두 번 돈다: 겹치는 스케줄 찾기',
     '`/srv/lab/cron_all.txt` 는 한 서버의 crontab 입니다. 같은 명령을 서로 다른 두 줄로 걸어 둔 곳이 있어, 두 줄이 같은 분에 겹치면 그 시각에 작업이 두 번 돕니다. crontab 파일을 인자로 받아 **같은 명령이 둘 이상의 줄에서 같은 분에 실행되는 시각**을 `HH:MM 명령` 한 줄씩(시각 순, 같은 시각이면 명령 순)으로 출력하는 `/srv/lab/dups.sh` 를 만드세요(`bash /srv/lab/dups.sh 파일`). 겹침이 없으면 아무것도 출력하지 않습니다.\n\n'
     '- 작업 줄은 `분 시 * * * 명령` 형태이고 일·월·요일 칸은 항상 `*` 입니다. 분·시 칸은 `*`, 숫자, 범위 `a-b`, 쉼표 목록, 간격 `*/n`·`a-b/n` 으로 쓰이고 이들이 섞일 수도 있습니다(`a-b/n` 은 a 부터 n 씩). 칸 사이는 공백이나 탭 몇 개든 올 수 있고 명령은 6번째 칸부터 줄 끝까지(공백 한 칸으로 이어 붙임)입니다.\n'
     '- 한 줄 안에서 목록이 겹쳐 같은 시각이 두 번 펼쳐져도 그 줄은 한 번으로 셉니다.\n'
     '- 빈 줄, `#` 주석, `이름=값` 환경 줄은 건너뜁니다. 채점은 새로 만든 다른 파일로 합니다.',
     '줄마다 분과 시를 실제 숫자 목록으로 펼친 뒤, 시각과 명령을 묶은 키를 세어 두 줄 이상에서 나온 것만 고르는 흐름을 생각해 보세요. 칸 하나를 펼치는 일은 함수로 빼면 두 번 씁니다.',
     "cat > /srv/lab/dups.sh <<'EOF'\n#!/bin/sh\nperl -e '\nsub ex { my ($f,$lo,$hi)=@_; my %s; for my $p (split /,/,$f) { my $st=1; $st=$1 if $p=~s{/(\\d+)$}{}; my ($a,$b)= $p eq \"*\" ? ($lo,$hi) : $p=~/^(\\d+)-(\\d+)$/ ? ($1,$2) : ($p,$p); for (my $v=$a;$v<=$b;$v+=$st) { $s{$v}=1 } } keys %s }\nwhile (<>) { next if /^\\s*(#|$)/ || /^\\s*[A-Za-z_]\\w*\\s*=/; my @f=split \" \"; my $c=join \" \",@f[5..$#f];\n  for my $h (ex($f[1],0,23)) { for my $m (ex($f[0],0,59)) { $n{sprintf(\"%02d:%02d %s\",$h,$m,$c)}++ } } }\nprint \"$_\\n\" for sort grep { $n{$_}>1 } keys %n;' \"$1\"\nEOF\nbash /srv/lab/dups.sh /srv/lab/cron_all.txt\n\n# 줄 하나가 같은 시각을 두 번 펼쳐도 해시 키라 한 번만 센다",
     mk_setup(GEN5, "perl /tmp/.s806.pl /srv/lab/cron_all.txt /tmp/.s806.e 4"),
     [gchk('새로 만든 crontab 에서 겹치는 시각과 명령이 맞게 나온다', GEN5,
           'perl $G/gen.pl $G/c $G/e $S; [ -f /srv/lab/dups.sh ] && timeout 8 bash /srv/lab/dups.sh $G/c > $G/o 2>/dev/null </dev/null; cmp -s $G/o $G/e && [ -s $G/e ]'),
      gchk('다른 시각과 다른 칸 모양을 가진 crontab 에서도 맞다', GEN5,
           'perl $G/gen.pl $G/c $G/e $((S+53)); [ -f /srv/lab/dups.sh ] && timeout 8 bash /srv/lab/dups.sh $G/c > $G/o 2>/dev/null </dev/null; cmp -s $G/o $G/e && [ -s $G/e ]'),
      chk('겹침이 없는 파일에는 아무것도 출력하지 않는다',
          r'''G=/tmp/.g806; rm -rf $G; mkdir -p $G; printf '# jobs\nSHELL=/bin/sh\n\n*/20 3 * * * /opt/jobs/a.sh\n10 4 * * * /opt/jobs/a.sh\n0 5 * * * /opt/jobs/b.sh\n0 5 * * * /opt/jobs/c.sh\n1,2 6 * * * /opt/jobs/d.sh\n3-4 6 * * * /opt/jobs/d.sh\n' > $G/c; r=1; [ -f /srv/lab/dups.sh ] && timeout 8 bash /srv/lab/dups.sh $G/c > $G/o 2>/dev/null </dev/null; [ -f /srv/lab/dups.sh ] && [ ! -s $G/o ] && r=0; rm -rf $G; exit $r''')])

# ---------- 6 치솟은 원인
b.nt('CPU 가 갑자기 치솟았다: 평소보다 가장 크게 늘어난 프로세스',
     '`pidstat` 로 5초마다 CPU 를 떠 둔 기록이 `/srv/lab/pidstat.log` 에 있습니다. 기록에는 머리글 줄, 빈 줄, 맨 끝의 `Average:` 줄이 섞여 있고, 데이터 줄은 `시각 UID PID %usr %system %guest %wait %CPU CPU Command` 칸으로 되어 있습니다. 시각이 `HH:MM:SS` 로 시작하는 데이터 줄만 쓰는 `/srv/lab/burst.sh` 를 만드세요(`bash /srv/lab/burst.sh 파일`). 출력은 한 줄 `PID Command` 입니다.\n\n'
     '1. 시각별로 모든 프로세스의 `%CPU` 합이 **가장 큰 시각**을 치솟은 시각으로 봅니다.\n'
     '2. 그 시각의 `%CPU` 에서, 그 프로세스가 **나머지 모든 시각에 낸 `%CPU` 의 평균**(기록에 줄이 없던 시각은 0, 나눌 개수는 나머지 시각의 수)을 뺀 값이 **가장 큰 프로세스**가 원인입니다.\n'
     '3. 같은 이름의 프로세스가 여럿이면 PID 로 구분합니다. 채점은 새로 만든 다른 기록으로 합니다.',
     '"가장 많이 쓴 프로세스"와 "평소보다 가장 많이 늘어난 프로세스"는 다릅니다. 시각별 합계와 프로세스별 값을 모두 배열에 담아 두고, 입력을 다 읽은 뒤에 비교하세요.',
     "cat > /srv/lab/burst.sh <<'EOF'\n#!/bin/bash\nawk '$1 ~ /^[0-9][0-9]:[0-9][0-9]:[0-9][0-9]$/ && $3 ~ /^[0-9]+$/ {\n  t=$1; tot[t]+=$8; v[t,$3]=$8; cm[$3]=$10; p[$3]=1; if (!(t in seen)) { seen[t]=1; n++ } }\nEND {\n  for (t in tot) if (best==\"\" || tot[t]>tot[best]) best=t\n  for (pid in p) { s=0; for (t in tot) if (t!=best) s+=v[t,pid]; d=v[best,pid]-s/(n-1); if (!f || d>bd) { f=1; bd=d; bp=pid } }\n  print bp, cm[bp] }' \"$1\"\nEOF\nbash /srv/lab/burst.sh /srv/lab/pidstat.log\n\n# 항상 많이 쓰는 프로세스는 치솟은 시각에도 크지만 늘어난 폭은 작다. Average 줄은 시각 칸이 달라 걸러진다",
     mk_setup(GEN6, "perl /tmp/.s806.pl /srv/lab/pidstat.log /tmp/.s806.e 6"),
     [gchk('새로 만든 기록에서 치솟은 시각의 원인 PID 와 이름이 맞다', GEN6,
           'perl $G/gen.pl $G/p $G/e $S; [ -f /srv/lab/burst.sh ] && timeout 8 bash /srv/lab/burst.sh $G/p > $G/o 2>/dev/null </dev/null; cmp -s $G/o $G/e && [ -s $G/e ]'),
      gchk('다른 기록에서도 맞다', GEN6,
           'perl $G/gen.pl $G/p $G/e $((S+61)); [ -f /srv/lab/burst.sh ] && timeout 8 bash /srv/lab/burst.sh $G/p > $G/o 2>/dev/null </dev/null; cmp -s $G/o $G/e && [ -s $G/e ]'),
      gchk('세 번째 기록에서도 맞다', GEN6,
           'perl $G/gen.pl $G/p $G/e $((S+97)); [ -f /srv/lab/burst.sh ] && timeout 8 bash /srv/lab/burst.sh $G/p > $G/o 2>/dev/null </dev/null; cmp -s $G/o $G/e && [ -s $G/e ]')])

# ---------- 7 CPU 예산
b.nt('load 는 2.8 인데 코어는 8개: 이 컨테이너가 쓸 수 있는 CPU 로 판단하기',
     '컨테이너에서 `nproc` 는 호스트 코어 수를 보여 주지만, 실제로 쓸 수 있는 CPU 는 cgroup 의 `cpu.max` 쿼터(`쿼터 주기`, 첫 값이 `max` 면 쿼터 없음)와 `cpuset.cpus.effective`(쓸 수 있는 코어 번호, 예 `0-1,4-5`)가 정합니다. 쓸 수 있는 CPU 는 **쿼터÷주기와 코어 수 중 작은 값**(쿼터 없음이면 코어 수)입니다. `/srv/lab/cpubudget.sh [cgroup 폴더] [loadavg 파일]` 을 만드세요(`bash` 로 실행, 인자를 생략하면 `/sys/fs/cgroup` 과 `/proc/loadavg`). 출력은 두 줄입니다.\n\n'
     '- `cpus 쓸수있는CPU수` (소수 둘째 자리까지, 예 `cpus 1.50`)\n'
     '- 첫 번째 loadavg 값(1분)이 쓸 수 있는 CPU 보다 **크면 `OVERLOADED`**, 아니면 `OK`\n'
     '연습용 표본은 `/srv/lab/cgdemo` 폴더와 `/srv/lab/loadavg_demo` 파일에 있습니다. 채점은 새로 만든 표본과 실제 `/sys/fs/cgroup` 둘 다로 합니다.',
     '코어 번호 목록은 쉼표로 나눈 조각마다 하나이거나 범위입니다. `nproc` 대신 폴더 안의 파일을 읽어야 인자로 준 표본이 반영됩니다.',
     "cat > /srv/lab/cpubudget.sh <<'EOF'\n#!/bin/bash\nd=${1:-/sys/fs/cgroup}; la=${2:-/proc/loadavg}\nn=$(tr ',' '\\n' < \"$d/cpuset.cpus.effective\" | awk -F- 'NF==2{c+=$2-$1+1; next} NF==1&&$1!=\"\"{c++} END{print c}')\nread q p < \"$d/cpu.max\"\nread l _ < \"$la\"\nawk -v n=\"$n\" -v q=\"$q\" -v p=\"$p\" -v l=\"$l\" 'BEGIN { e=n; if (q!=\"max\" && q/p<n) e=q/p; printf \"cpus %.2f\\n\", e; print (l>e ? \"OVERLOADED\" : \"OK\") }'\nEOF\nbash /srv/lab/cpubudget.sh /srv/lab/cgdemo /srv/lab/loadavg_demo\nbash /srv/lab/cpubudget.sh\n\n# 쿼터가 코어 수보다 커도 코어 수가 상한이다",
     CLEAN + "\nmkdir -p /srv/lab/cgdemo\necho '150000 100000' > /srv/lab/cgdemo/cpu.max\necho '0-7' > /srv/lab/cgdemo/cpuset.cpus.effective\necho '2.80 2.40 1.90 3/312 4021' > /srv/lab/loadavg_demo\n",
     [gchk('새로 만든 표본 폴더와 loadavg 파일에서 쓸 수 있는 CPU 와 판정이 맞다', GEN7,
           'perl $G/gen.pl $G/d $G/la $G/e $S; [ -f /srv/lab/cpubudget.sh ] && timeout 8 bash /srv/lab/cpubudget.sh $G/d $G/la > $G/o 2>/dev/null </dev/null; cmp -s $G/o $G/e'),
      gchk('다른 표본 세 개에서도 맞다', GEN7,
           'for k in 1 2 3; do rm -rf $G/d $G/la $G/e $G/o; perl $G/gen.pl $G/d $G/la $G/e $((S+k*13)); [ -f /srv/lab/cpubudget.sh ] && timeout 8 bash /srv/lab/cpubudget.sh $G/d $G/la > $G/o 2>/dev/null </dev/null; cmp -s $G/o $G/e || exit 1; done'),
      chk('인자 없이 실행하면 이 컨테이너의 실제 cgroup 값으로 쓸 수 있는 CPU 를 구한다',
          r'''G=/tmp/.g806; rm -rf $G; mkdir -p $G; [ -f /srv/lab/cpubudget.sh ] && timeout 8 bash /srv/lab/cpubudget.sh > $G/o 2>/dev/null </dev/null; r=1; n=$(tr ',' '\n' < /sys/fs/cgroup/cpuset.cpus.effective | awk -F- 'NF==2{c+=$2-$1+1;next} NF==1&&$1!=""{c++} END{print c}'); read q p < /sys/fs/cgroup/cpu.max; e=$(awk -v n=$n -v q=$q -v p=$p 'BEGIN{e=n; if (q!="max" && q/p<n) e=q/p; printf "%.2f", e}'); [ "$(sed -n 1p $G/o)" = "cpus $e" ] && [ "$(wc -l < $G/o)" = 2 ] && sed -n 2p $G/o | grep -qxE 'OK|OVERLOADED' && r=0; rm -rf $G; exit $r''')])

# ---------- 퀴즈
b.choice('memory.current 가 한도의 95% 인데 OOM 은 한 번도 없다',
         '컨테이너 cgroup 의 `memory.current` 가 `memory.max` 의 95% 에 몇 주째 머물러 있습니다. `memory.events` 의 `oom_kill` 은 0 이고, `memory.stat` 에서 `file` 은 `memory.current` 의 약 80% 입니다. 가장 알맞은 판단은?',
         '`memory.current` 에는 어떤 종류의 메모리가 들어 있고 그중 부족할 때 커널이 되돌려 받을 수 있는 것이 무엇인지 생각해 보세요.',
         ['대부분 회수되는 페이지 캐시라 당장은 괜찮고 anon 의 증가를 지켜본다', '한도에 거의 닿았으니 곧 OOM 이 날 것이므로 지금 한도를 올려야 한다', 'oom_kill 이 0 이므로 현재 사용량과 상관없이 아무 문제도 없는 상태다', 'file 은 디스크 사용량이라 메모리 판단에는 쓰지 않고 current 만 믿으면 된다'], 0,
         '`memory.current` 에는 프로세스가 직접 잡은 anon 메모리뿐 아니라 읽고 쓴 파일이 남은 페이지 캐시(file)도 들어 있습니다. 캐시는 메모리가 모자라면 커널이 먼저 회수하므로, current 가 한도 가까이 찼어도 file 이 대부분이면 바로 위험하지 않습니다. 따져 볼 것은 current 에서 file 을 뺀 값(anon 과 커널 메모리)이고, 이 값이 한도에 가까워질 때 OOM 이 납니다. oom_kill 은 지난 사건의 누적일 뿐 지금의 여유를 알려 주지 않습니다.')
b.fill('한도 때문에 기다린 누적 시간', '컨테이너 cgroup 의 `cpu.stat` 에서 **CPU 한도(`cpu.max`) 때문에 실행하지 못하고 기다린 누적 시간(마이크로초)** 을 보여 주는 줄을 보려 합니다. 빈칸에 알맞은 키를 고르세요.',
       '횟수를 세는 키와 시간을 재는 키가 따로 있습니다.',
       "grep '^{0} ' /sys/fs/cgroup/cpu.stat", ['nr_throttled', 'usage_usec', 'throttled_usec', 'nr_periods', 'burst_usec'], [2],
       '`throttled_usec` 이 한도 때문에 기다린 누적 시간입니다. `nr_throttled` 는 붙잡힌 주기의 횟수라 짧게 자주 붙잡혀도, 길게 한 번 붙잡혀도 비슷하게 보입니다. `usage_usec` 은 실제로 쓴 CPU 시간, `nr_periods` 는 지나간 주기 수, `burst_usec` 은 버스트로 더 쓴 시간입니다. 값은 모두 누적이라 두 번 읽어 증가분을 봐야 지금의 상태를 압니다.')
b.order('cpu.stat 을 두 번 읽어 최근 스로틀 비율을 내는 순서',
        '서비스가 요즘 CPU 한도에 얼마나 붙잡히는지 보려고 `cpu.stat` 의 `nr_throttled` 와 `nr_periods` 로 비율을 냅니다. 이 값들은 cgroup 이 만들어진 뒤부터의 누적이고, **두 번 읽는 사이에 서비스가 평소처럼 일한 시간이 있어야** 최근 상태를 담은 증가분이 됩니다. 처리하는 순서대로 놓으세요.',
        '누적 값에서 "최근"을 얻으려면 무엇이 두 개 필요한지 생각해 보세요.',
        ['두 번째 값을 읽는다', '늘어난 nr_throttled 를 늘어난 nr_periods 로 나눠 비율을 본다', '서비스가 평소처럼 일하도록 일정 시간 둔다', '첫 번째 값을 읽어 적어 둔다', '두 번째 값에서 첫 번째 값을 빼 그 시간의 증가분을 구한다'], [3, 2, 0, 4, 1],
        '시작 값을 먼저 적어 두고, 서비스가 일하는 시간을 둔 뒤, 다시 읽어야 두 값 사이에 측정 구간이 생깁니다. 두 값의 차이가 그 구간의 증가분이고, 마지막으로 증가분끼리 나눠 비율을 봅니다. 누적 값을 한 번만 읽어 나누면 cgroup 이 생긴 뒤 전체 평균이라 지금의 문제가 묻힙니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    4: '''# cron 처럼 돌려 보고, 세 작업의 오류를 읽는다
perl /srv/lab/cronrun.pl /srv/lab/jobs.cron
find / -name etl-report 2>/dev/null

# [[ ]] 는 bash 문법이고 etl-report 는 PATH 에 없다. 맨 위에 셸과 PATH 를 적는다. crontab 에서 % 는 줄바꿈이라 \\% 로 적는다
```edit /srv/lab/jobs.cron
-*/5 * * * * echo "stamp $(date +%s)" > /srv/lab/out/stamp.txt
+SHELL=/bin/bash
+PATH=/opt/etl/bin:/usr/bin:/bin
+*/5 * * * * echo "stamp $(date +\\%s)" > /srv/lab/out/stamp.txt
 10 2 * * * etl-report > /srv/lab/out/report.txt
```

perl /srv/lab/cronrun.pl /srv/lab/jobs.cron
cat /srv/lab/out/*

# note.txt 작업의 % 는 일부러 쓴 것이다. 첫 % 뒤의 글이 명령의 입력으로 들어가고, 그 뒤의 % 는 줄바꿈이 된다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/lab/mempress.sh', runs=['bash /srv/lab/mempress.sh /srv/lab/mem'], code=r'''
#!/bin/bash
for d in "$1"/*/; do
  name=$(basename "$d")
  cur=$(cat "$d/memory.current")
  max=$(cat "$d/memory.max")
  [ "$max" = max ] && continue                 # 한도가 없는 서비스
  #[ memory.stat 에서 첫 칸이 file 인 줄의 값을 file 에 담는다 (awk 로 $1 == "file")
  #> file 이 페이지 캐시의 크기다. grep file 로 찾으면 file_mapped, file_dirty 까지 걸린다
  #| file=0
  file=$(awk '$1 == "file" {print $2}' "$d/memory.stat")
  #]
  #[ (cur - file) 이 max 의 80% 이상이면 "이름 REAL", 아니고 cur 가 80% 이상이면 "이름 CACHE" 를 출력한다
  #> 셸은 정수만 계산하므로 양쪽에 100 과 80 을 곱해 견준다
  if [ $(( (cur - file) * 100 )) -ge $(( max * 80 )) ]; then
    echo "$name REAL"
  elif [ $(( cur * 100 )) -ge $(( max * 80 )) ]; then
    echo "$name CACHE"
  fi
  #]
done | LC_ALL=C sort
'''),
    3: dict(file='/srv/lab/waiters.sh', runs=['bash /srv/lab/waiters.sh /srv/lab/ps_sample.txt'], end='이 서버는 CPU 를 늘려도 빨라지지 않는다. 작업들이 몰려 있는 곳(디스크, 네트워크 저장소)을 봐야 한다', code=r'''
#!/bin/bash
# 가장 많이 몰린 WCHAN 이름
top=$(awk '
#[ 첫 줄(머리글)이 아니고 STAT($2)이 D 로 시작하는 줄이면 WCHAN($3)을 출력한다
#> D 는 입출력을 기다리며 깨울 수 없는 상태다. load average 는 이런 작업도 센다
NR > 1 && $2 ~ /^D/ { print $3 }
#]
' "$1" | sort | uniq -c | sort -rn | awk 'NR == 1 {print $2}')
echo "$top"
# 그곳에서 기다리는 작업 이름
awk -v top="$top" '
#[ STAT 이 D 로 시작하고 WCHAN 이 top 과 같은 줄의 COMMAND($4)를 출력한다
#> 같은 곳에 있어도 S 상태인 작업은 load 에 들어가지 않으니 뺀다
$2 ~ /^D/ && $3 == top { print $4 }
#]
' "$1" | LC_ALL=C sort -u | paste -sd, -
'''),
    5: dict(file='/srv/lab/dups.sh', runs=['bash /srv/lab/dups.sh /srv/lab/cron_all.txt'], end='같은 작업이 두 번 도는 것이 위험하면 명령을 flock 으로 감싸 두는 것이 안전하다', code=r'''
#!/bin/bash
awk '
# 칸 f 를 풀어 set 에 담는다. "*/15" 는 0 15 30 45 가 된다
function expand(f, lo, hi, set,   n, part, i, p, step, r, x) {
  split("", set)                                   # 비우기
  n = split(f, part, ",")
  for (i = 1; i <= n; i++) {
    p = part[i]; step = 1
    if (split(p, r, "/") == 2) { p = r[1]; step = r[2] }
    if (p == "*") p = lo "-" hi
    if (split(p, r, "-") == 1) r[2] = r[1]         # 숫자 하나는 시작과 끝이 같다
    #[ r[1] 부터 r[2] 까지 step 씩 늘리며 set[숫자] = 1 로 적는다. r[1] + 0 으로 숫자로 만들어 시작한다
    #> 배열의 번호로 적으므로 목록이 겹쳐도 한 번만 남는다
    for (x = r[1] + 0; x <= r[2] + 0; x += step) set[x] = 1
    #]
  }
}
/^[ \t]*(#|$)/ || /^[ \t]*[A-Za-z_][A-Za-z0-9_]*[ \t]*=/ { next }
{
  cmd = $6
  for (i = 7; i <= NF; i++) cmd = cmd " " $i
  expand($1, 0, 59, mins); expand($2, 0, 23, hours)
  for (h in hours) for (m in mins) {
    key = sprintf("%02d:%02d %s", h, m, cmd)
    #[ 이 시각에 이 명령이 도는 줄의 수 count[key] 를 하나 늘린다
    #> 줄마다 한 번씩만 늘어나므로 2 이상이면 서로 다른 두 줄이 겹친 것이다
    count[key]++
    #]
  }
}
END { for (k in count) if (count[k] > 1) print k }' "$1" | LC_ALL=C sort
'''),
    6: dict(file='/srv/lab/burst.sh', runs=['bash /srv/lab/burst.sh /srv/lab/pidstat.log'], end='치솟은 순간에 가장 많이 쓴 프로세스가 원인이라는 법은 없다. 늘 많이 쓰던 프로세스는 평소와 견주면 늘지 않았다', code=r'''
#!/bin/bash
awk '
$1 ~ /^[0-9][0-9]:[0-9][0-9]:[0-9][0-9]$/ && $3 ~ /^[0-9]+$/ {   # 데이터 줄만
  t = $1; pid = $3; name[pid] = $10
  cpu[t, pid] = $8
  #[ 이 시각의 합 total[t] 와 이 프로세스의 합 sum[pid] 에 %CPU($8)를 더한다
  #> 시각별 합은 치솟은 때를, 프로세스별 합은 평소 평균을 구하는 데 쓴다
  total[t] += $8
  sum[pid] += $8
  #]
}
END {
  for (t in total) { n++; if (peak == "" || total[t] > total[peak]) peak = t }   # 치솟은 시각
  first = 1
  for (pid in sum) {
    now = cpu[peak, pid]
    #[ 나머지 시각의 평균 usual 을 구한다. 전체 합에서 now 를 빼고 나머지 시각의 수(n - 1)로 나눈다
    #> 줄이 없던 시각은 0 으로 친 셈이 된다
    #| usual = 0
    usual = (sum[pid] - now) / (n - 1)
    #]
    if (first || now - usual > best) { first = 0; best = now - usual; who = pid }
  }
  print who, name[who]
}' "$1"
'''),
    7: dict(file='/srv/lab/cpubudget.sh', runs=['bash /srv/lab/cpubudget.sh /srv/lab/cgdemo /srv/lab/loadavg_demo', 'bash /srv/lab/cpubudget.sh'], end='컨테이너 안의 nproc 와 load 는 호스트 이야기일 수 있다. 판단은 그 컨테이너의 한도로 한다', code=r'''
#!/bin/bash
dir=${1:-/sys/fs/cgroup}
load=${2:-/proc/loadavg}
# cpuset 의 "0-1,4-5" 를 세어 코어 수를 구한다
cores=$(tr ',' '\n' < "$dir/cpuset.cpus.effective" | awk -F- 'NF == 2 {n += $2 - $1 + 1} NF == 1 {n++} END {print n}')
read -r quota period < "$dir/cpu.max"
read -r load1 rest < "$load"
awk -v cores="$cores" -v quota="$quota" -v period="$period" -v load1="$load1" 'BEGIN {
  can = cores
  #[ quota 가 max 가 아니고 quota / period 가 cores 보다 작으면 can 을 quota / period 로 바꾼다
  #> 쿼터 150000 에 주기 100000 이면 1.5개만큼 쓸 수 있다는 뜻이다. 코어 수보다 커도 코어 수가 상한이다
  if (quota != "max" && quota / period < cores) can = quota / period
  #]
  printf "cpus %.2f\n", can
  #[ load1 이 can 보다 크면 OVERLOADED, 아니면 OK 를 출력한다. + 0 으로 숫자로 만들어 견준다
  #> load 2.8 은 8코어에서는 여유지만 1.5 만 쓸 수 있는 컨테이너에서는 넘친 것이다
  if (load1 + 0 > can + 0) print "OVERLOADED"; else print "OK"
  #]
}'
'''),
})

if __name__ == '__main__':
    preview(b)
