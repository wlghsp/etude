import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 548 성능 병목 찾기 심화: iostat -x·sar·OOM 로그·열린 파일·ulimit -n. 명세: docs/specs/spec_gap_set548.md
# 샌드박스(etude-linux, Ubuntu 22.04)에는 iostat·sar·lsof 가 없고(직접 확인) dmesg 는 커널 버퍼 읽기가 막혀 있다(Operation not permitted).
# 그래서 iostat -x·sar -u·dmesg(OOM)·lsof 는 실제 출력 형식의 샘플 파일(/srv/lab/...)을 읽는 실습으로,
# /proc/PID/fd 와 ulimit -n 은 실제 명령으로 실습한다.

CLEAN = "pkill -x sleep 2>/dev/null; rm -rf /srv/lab /tmp/*.txt; mkdir -p /srv/lab"

IOSTAT = r"""cat > /srv/lab/iostat.txt <<'EOF'
Linux 5.15.0-91-generic (host01) 	11/19/2026 	_x86_64_	(4 CPU)

avg-cpu:  %user   %nice %system %iowait  %steal   %idle
          12.50    0.00    4.10   30.20    0.00   53.20

Device            r/s     rkB/s   rrqm/s  %rrqm r_await rareq-sz     w/s     wkB/s   wrqm/s  %wrqm w_await wareq-sz     d/s     dkB/s   drqm/s  %drqm d_await dareq-sz     f/s f_await  aqu-sz  %util
nvme0n1        900.00  57600.00     0.00   0.00    0.30    64.00  700.00  44800.00     0.00   0.00    0.42    64.00    0.00      0.00     0.00   0.00    0.00     0.00    0.00    0.00    0.56  85.00
sda              5.00     40.00     0.00   0.00    8.00     8.00  210.00   8400.00     0.00   0.00   48.00    40.00    0.00      0.00     0.00   0.00    0.00     0.00    0.00    0.00   10.12  97.80
sdb              2.00      8.00     0.00   0.00    1.00     4.00    3.00     24.00     0.00   0.00    1.20     8.00    0.00      0.00     0.00   0.00    0.00     0.00    0.00    0.00    0.01   1.20
EOF
"""
SAR = r"""cat > /srv/lab/sar-u.txt <<'EOF'
Linux 5.15.0-91-generic (host01) 	11/19/2026 	_x86_64_	(4 CPU)

10:00:01        CPU     %user     %nice   %system   %iowait    %steal     %idle
10:10:01        all      8.10      0.00      2.50      0.40      0.00     89.00
10:20:01        all     10.20      0.00      3.10      1.20      0.00     85.50
10:30:01        all     35.00      0.00     20.10     38.50      0.00      6.40
10:40:01        all     22.40      0.00      9.80     15.30      0.00     52.50
10:50:01        all      9.00      0.00      2.90      0.80      0.00     87.30
Average:        all     16.94      0.00      7.68     11.24      0.00     64.14
EOF
"""
OOM = r"""cat > /srv/lab/dmesg-oom.txt <<'EOF'
[Wed Nov 19 13:58:02 2026] eth0: Link is Up - 1000Mbps/Full
[Wed Nov 19 14:02:11 2026] java invoked oom-killer: gfp_mask=0x100cca(GFP_HIGHUSER_MOVABLE), order=0, oom_score_adj=0
[Wed Nov 19 14:02:11 2026] Mem-Info:
[Wed Nov 19 14:02:11 2026] active_anon:1950000 inactive_anon:20000 isolated_anon:0
[Wed Nov 19 14:02:11 2026] Tasks state (memory values in pages):
[Wed Nov 19 14:02:11 2026] [  pid  ]   uid  tgid total_vm      rss pgtables_bytes swapents oom_score_adj name
[Wed Nov 19 14:02:11 2026] [    812]     0   812    32000     1200   200000        0             0 systemd-journal
[Wed Nov 19 14:02:11 2026] [   2210]   999  2210  1800000  1500000 12000000        0             0 mysqld
[Wed Nov 19 14:02:11 2026] [   4321]  1000  4321   900000   400000  8000000        0             0 java
[Wed Nov 19 14:02:11 2026] oom-kill:constraint=CONSTRAINT_NONE,nodemask=(null),cpuset=/,mems_allowed=0,global_oom,task_memcg=/,task=mysqld,pid=2210,uid=999
[Wed Nov 19 14:02:11 2026] Out of memory: Killed process 2210 (mysqld) total-vm:7200000kB, anon-rss:6000000kB, file-rss:0kB, shmem-rss:0kB, UID:999 pgtables:12000kB oom_score_adj:0
[Wed Nov 19 14:02:12 2026] oom_reaper: reaped process 2210 (mysqld), now anon-rss:0kB, file-rss:0kB, shmem-rss:0kB
EOF
"""
LSOF = r"""cat > /srv/lab/lsof.txt <<'EOF'
COMMAND   PID     USER   FD   TYPE  DEVICE SIZE/OFF NODE NAME
sshd      700     root    3u  IPv4   18000      0t0  TCP *:22 (LISTEN)
nginx     812     root    6u  IPv4   20511      0t0  TCP *:80 (LISTEN)
nginx     813 www-data    6u  IPv4   20511      0t0  TCP *:80 (LISTEN)
java     4321      app   45u  IPv6   30112      0t0  TCP *:8080 (LISTEN)
java     4321      app   61u  IPv6   30990      0t0  TCP 192.0.2.5:8080->192.0.2.10:51234 (ESTABLISHED)
curl     5100      app    3u  IPv4   31001      0t0  TCP 192.0.2.20:40222->192.0.2.30:8080 (ESTABLISHED)
EOF
"""
SETLINES = lambda f: f"tr -s ' \\n' '\\n' < {f} | grep -v '^$' | sort | tr '\\n' ' '"

b = SetBuilder(548, '성능 병목 찾기 심화: iostat·sar·OOM 로그·열린 파일',
               '서버가 느릴 때 CPU·메모리 다음으로 의심할 곳을 읽는 법을 익힙니다. `iostat -x` 의 await·%util 로 디스크 병목을, `sar` 로 지나간 시간의 CPU 값을, 커널 로그(dmesg)로 OOM killer 가 죽인 프로세스를, `lsof`·`/proc/PID/fd` 로 열린 파일과 포트를, `ulimit -n` 으로 `Too many open files` 를 직접 재현해 봅니다. 샌드박스에는 iostat·sar·lsof 가 없고 커널 로그도 읽을 수 없어, 실제 출력과 같은 모양의 샘플 파일을 읽는 실습과 실제 명령 실습을 섞었습니다.',
               'linux', '리눅스', 4, 807, '🔬',
               [{"title": "man7: iostat(1)", "url": "https://man7.org/linux/man-pages/man1/iostat.1.html"},
                {"title": "man7: sar(1)", "url": "https://man7.org/linux/man-pages/man1/sar.1.html"},
                {"title": "man7: getrlimit(2) (RLIMIT_NOFILE)", "url": "https://man7.org/linux/man-pages/man2/getrlimit.2.html"}], 3)

# 1 -------------------------------------------------------------
b.choice('iostat -x 의 await 와 %util', '`vmstat` 의 `wa`(CPU 가 I/O 를 기다린 비율)가 높으면 디스크를 의심하고, 어느 디스크가 문제인지는 `iostat -x` 로 장치별로 봅니다. `iostat -x 1` 처럼 간격을 주면 그 간격마다의 값이 나옵니다(간격 없이 한 번 실행하면 부팅 이후 평균이라 지금 상태를 못 봅니다). 두 열을 읽을 수 있어야 합니다. 알맞은 설명은 무엇일까요?',
         '이름을 풀어 보세요. await 는 "기다림(wait)"의 평균, %util 은 "이용률(utilization)"입니다. 각각 시간인지 비율인지 생각해 보세요.',
         ["await 는 I/O 요청 하나가 대기열에서 기다린 시간과 처리된 시간을 합친 평균(ms)이고, %util 은 측정 간격 중 장치가 I/O 를 처리하느라 바빴던 시간의 비율이다", "await 는 CPU 가 I/O 를 기다리며 아무 일도 못 하고 놀았던 시간의 평균(ms)이고, %util 은 측정 간격 동안 그 장치가 쓴 캐시 메모리의 사용률이다", "await 는 측정 간격 동안 그 장치에서 초당 읽어 들인 KB 이고, %util 은 그 장치 파일시스템의 사용량 비율이라 `df` 의 Use% 와 같은 값이다", "await 는 디스크가 요청 없이 놀고 있던 시간의 평균(ms)이고, %util 은 측정 간격이 끝난 시점에 그 디스크에 아직 남아 있는 빈 용량의 비율이다"], 0,
         '`await` 가 길수록 요청이 오래 걸린다는 뜻이라 **체감 지연**에 가깝고(sysstat 11 이후의 실제 출력에서는 `await` 가 읽기 `r_await`·쓰기 `w_await` 로 나뉘어 나오니 둘 중 큰 쪽을 봅니다), `%util` 은 장치가 바빴던 시간 비율입니다. 용량은 `df`, 메모리는 `free` 가 담당합니다. `aqu-sz`(평균 대기열 길이)가 크면 요청이 줄 서 있다는 뜻입니다. (예전 sysstat 에서는 `avgqu-sz`, `svctm` 같은 이름도 보이는데 `svctm` 은 더 이상 믿지 않는 값입니다.)')
# 2 -------------------------------------------------------------
b.nt('iostat 샘플에서 느린 디스크 찾기', '`iostat -x`(sysstat 12.x) 실제 출력과 같은 모양의 샘플이 `/srv/lab/iostat.txt` 에 있습니다. (샌드박스에는 `iostat` 가 없어 파일을 읽습니다.) 위쪽 `avg-cpu` 블록은 CPU 요약이고, `Device` 로 시작하는 줄 아래가 장치별 값입니다.\n\n읽기 대기(`r_await`)나 쓰기 대기(`w_await`) 중 **하나라도 20ms 이상**인 디스크의 이름만 `/tmp/slow.txt` 에 저장하세요.',
     '`Device` 표 헤더를 세어 `r_await`·`w_await` 가 각각 몇 번째 칸인지 찾고, 둘 중 하나가 기준 이상인 줄의 첫 칸(장치 이름)만 출력하세요. CPU 블록의 숫자 줄이 섞이지 않게 주의하세요.',
     "cat /srv/lab/iostat.txt\nawk '/^Device/ {t=1; next} t && ($6+0 >= 20 || $12+0 >= 20) {print $1}' /srv/lab/iostat.txt > /tmp/slow.txt\ncat /tmp/slow.txt   # sda",
     CLEAN + "; " + IOSTAT,
     [chk('await 가 20ms 이상인 디스크가 맞다', '[ "$(' + SETLINES('/tmp/slow.txt') + ')" = "sda " ]')])
# 3 -------------------------------------------------------------
b.choice('%util 85% 인데 괜찮은 디스크', '앞 문제의 샘플에서 두 디스크는 이렇습니다.\n- `nvme0n1` : r/s 900, w/s 700, r_await 0.30ms, w_await 0.42ms, aqu-sz 0.56, %util 85\n- `sda` : r/s 5, w/s 210, r_await 8.0ms, w_await 48.0ms, aqu-sz 10.12, %util 97.8\n\n그리고 CPU 의 `%iowait` 는 30% 입니다. 가장 알맞은 해석은 무엇일까요?',
         '%util 숫자만 보지 말고 요청이 얼마나 오래 걸리는지(r_await·w_await)와 줄이 얼마나 긴지(aqu-sz)를 함께 보세요. NVMe 는 여러 요청을 동시에 처리합니다.',
         ["병목 후보는 `sda` 다. w_await 가 길고 대기열(aqu-sz)도 길어 요청이 밀리고 있다. `nvme0n1` 은 %util 이 높아도 동시 처리가 가능하고 await 가 짧아 포화로 보지 않는다", "%util 이 80% 를 넘으면 장치 종류와 상관없이 포화이므로, `nvme0n1` 과 `sda` 는 둘 다 같은 정도로 심각한 병목이고 둘 다 교체를 검토해야 한다", "병목 후보는 `nvme0n1` 이다. r/s·w/s 가 `sda` 보다 훨씬 많아 처리량이 몰려 있고, r_await·w_await 가 짧은 것은 밀린 요청이 처리되지 못하고 버려졌기 때문이다", "`%iowait` 는 CPU 가 계산으로 바빠서 생기는 값이므로 디스크와 무관하다. 두 디스크 모두 정상 범위이고, CPU 사용률이 높은 프로세스부터 `top` 으로 찾아야 한다"], 0,
         "%util 은 \"그 시간 동안 장치에 요청이 하나라도 있었던 비율\"에 가까워, 동시에 여러 개를 처리하는 NVMe·RAID 에서는 100% 여도 여유가 있을 수 있습니다. 그래서 **await 류(지연)와 aqu-sz(대기열)** 를 같이 봅니다. `nvme0n1` 은 요청이 많아도 지연이 1ms 미만이고 대기열도 짧아 잘 처리하고 있습니다. `%iowait` 는 CPU 가 I/O 완료를 기다린 비율이라 디스크 병목의 신호입니다. 병목 디스크를 찾았다면 다음은 `iotop` 이나 프로세스 조사로 **누가** 그 I/O 를 만드는지 찾는 일입니다.")
# 4 -------------------------------------------------------------
b.nt('sar 샘플에서 가장 바빴던 시각 찾기', '`top`·`vmstat` 은 지금 값만 보여 줍니다. 서버가 느렸던 때를 지나서 보려면 sysstat 이 10분마다 기록해 두는 **`sar`** 를 씁니다. `sar -u` 는 CPU 사용률이고, `-f 파일` 로 과거 기록 파일(배포판에 따라 `/var/log/sa/saDD` 또는 `/var/log/sysstat/saDD`)을 읽습니다. (샌드박스에는 `sar` 가 없어 같은 형식의 `/srv/lab/sar-u.txt` 를 읽습니다.)\n\n하루 중 **CPU 가 가장 바빴던 시각**, 즉 `%idle` 이 가장 낮았던 시각(맨 앞 칸 `HH:MM:SS`)을 `/tmp/peak.txt` 에 저장하세요. 마지막 `Average:` 줄은 대상이 아닙니다.',
     '`%idle` 이 가장 낮은 줄이 찾는 줄입니다. 헤더와 `Average:` 줄이 섞이지 않게 걸러야 합니다.',
     "cat /srv/lab/sar-u.txt\ngrep -E '^[0-9]{2}:' /srv/lab/sar-u.txt | grep -v CPU | sort -k8 -n | head -1 | awk '{print $1}' > /tmp/peak.txt\ncat /tmp/peak.txt   # 10:30:01 (idle 6.4, iowait 38.5)\n# iowait 도 같이 높다: 이 시각의 병목은 CPU 가 아니라 디스크일 가능성이 크다",
     CLEAN + "; " + SAR,
     [chk('가장 바빴던 시각이 맞다', '[ "$(tr -d " \\n" < /tmp/peak.txt)" = "10:30:01" ]')])
# 5 -------------------------------------------------------------
b.fill('sar 로 메모리 과거 값 보기', '`sar` 는 옵션 한 글자로 지표 종류를 고릅니다. `-u` 는 CPU, `-d` 는 디스크 장치별 I/O, `-q` 는 load average(실행 대기 큐) 입니다. 같은 방식으로 **메모리 사용률**을 어제 기록 파일에서 읽으려 합니다. 빈칸에 알맞은 옵션을 채우세요.',
       '메모리는 영어로 RAM 입니다. 보기 중 CPU·디스크·네트워크가 아닌 것을 고르세요.',
       'sar -{0} -f /var/log/sysstat/sa18', ['u', 'r', 'd', 'n'], [1],
       '`sar -r` 은 메모리(kbmemfree·kbavail·%memused 등), `-u` 는 CPU, `-d` 는 디스크, `-n DEV` 는 네트워크(뒤에 종류 키워드가 필요), `-q` 는 load average 입니다. `-f` 로 파일을 지정하지 않으면 오늘 기록이 나옵니다. 기록 파일 위치는 배포판마다 달라 Ubuntu 는 `/var/log/sysstat/saDD`, Rocky 계열은 `/var/log/sa/saDD` 입니다. 기록이 없다면 수집이 켜져 있는지 확인하세요(Ubuntu 는 `/etc/default/sysstat` 의 `ENABLED="true"` 와 `sysstat` 서비스).')
# 6 -------------------------------------------------------------
b.nt('dmesg 의 OOM 로그에서 죽은 프로세스 찾기', '서버 메모리가 바닥나면 커널의 **OOM killer** 가 프로세스 하나를 골라 강제로 종료하고, 그 기록을 커널 로그에 남깁니다(`dmesg -T` 로 시각 포함해서 봅니다. 일반 사용자에게 막힌 배포판에서는 `sudo dmesg -T`). 샌드박스에서는 커널 로그를 읽을 수 없어 같은 형식의 `/srv/lab/dmesg-oom.txt` 를 읽습니다.\n\n로그 첫머리의 `java invoked oom-killer` 는 **메모리를 요청하다 OOM 을 일으킨 쪽**일 뿐, 죽은 쪽이 아닙니다. 실제로 **종료된 프로세스의 이름**을 `/tmp/victim.txt` 에, **PID** 를 `/tmp/victim_pid.txt` 에 각각 저장하세요.',
     '죽었다는 결과를 직접 알려 주는 줄은 "Out of memory" 로 시작하는 한 줄입니다. 그 줄에서 PID 와 괄호 속 이름을 뽑으세요.',
     "cat /srv/lab/dmesg-oom.txt\ngrep 'Out of memory: Killed process' /srv/lab/dmesg-oom.txt | awk '{print $12}' | tr -d '()' > /tmp/victim.txt\ngrep 'Out of memory: Killed process' /srv/lab/dmesg-oom.txt | awk '{print $11}' > /tmp/victim_pid.txt\ncat /tmp/victim.txt /tmp/victim_pid.txt   # mysqld, 2210",
     CLEAN + "; " + OOM,
     [chk('죽은 프로세스 이름이 맞다', '[ "$(tr -d " \\n" < /tmp/victim.txt)" = mysqld ]'),
      chk('죽은 프로세스 PID 가 맞다', '[ "$(tr -d " \\n" < /tmp/victim_pid.txt)" = 2210 ]')])
# 7 -------------------------------------------------------------
b.choice('아무 에러 없이 Killed 로 끝난 프로세스', '배치 작업이 앱 로그에 에러 한 줄 없이 갑자기 사라졌고, 셸에는 `Killed` 라고만 찍혔습니다. 메모리를 많이 쓰는 작업이었습니다. 원인을 확인하는 가장 알맞은 첫 조치는 무엇일까요?',
         '앱이 스스로 죽은 게 아니라 **밖에서 신호로 죽인** 경우라 앱 로그에는 남지 않습니다. 밖에서 죽이는 주체가 기록을 남기는 곳을 보세요.',
         ["`sudo dmesg -T | grep -i oom` 으로 커널 로그에서 OOM killer 기록을 찾는다(systemd 환경은 `journalctl -k` 도 가능)", "`iostat -x 1` 로 디스크의 await 와 %util 을 확인해, I/O 가 밀려 작업이 시간 초과로 강제 종료됐는지부터 본다(디스크가 느리면 커널이 작업을 끝낸다)", "`ulimit -n` 으로 열린 파일 한도를 확인한다. 파일을 너무 많이 열면 커널이 앱에 에러를 돌려주지 않고 프로세스를 바로 `Killed` 로 끝내기 때문이다", "앱 로그에 에러가 없으면 앱 쪽 원인은 아니므로, 일시적인 현상으로 보고 같은 작업을 그대로 다시 실행해 재현되는지 지켜본다"], 0,
         "OOM killer 는 `SIGKILL`(9)로 프로세스를 죽이므로 앱이 마지막 말을 남길 수 없어 셸에는 `Killed` 만 나옵니다. 근거는 **커널 로그**에 `Out of memory: Killed process PID (이름)` 으로 남습니다. 컨테이너에서는 호스트의 커널 로그를 봐야 하거나 `docker inspect` 의 `OOMKilled` 로 확인합니다. 디스크 지연은 프로세스를 죽이지 않고, 파일 한도 문제는 증상(`Too many open files` 같은 에러)과 로그가 다르고, 원인을 확인하지 않고 재실행하면 같은 일이 반복됩니다.")
# 8 -------------------------------------------------------------
b.nt('/proc/PID/fd 로 프로세스가 연 파일 보기', '`lsof` 는 "열린 파일 목록"을 보여 주는 도구이고, 샌드박스에는 없지만 같은 정보를 리눅스가 `/proc/프로세스번호/fd/` 에 파일 목록으로 내줍니다. `ls -l` 하면 각 번호가 가리키는 실제 경로가 화살표 뒤에 보입니다(리눅스에서는 소켓·파이프도 파일처럼 열린 것으로 셉니다).\n\n지금 백그라운드에 `sleep 3000` 과 `sleep 3001` 두 프로세스가 돌고 있고, 각각 `/srv/lab/` 아래 파일을 몇 개 열어 두고 있습니다. **`sleep 3000` 프로세스가 열고 있는** `/srv/lab/` 아래 파일 경로를 확인해 `/tmp/openfiles.txt` 에 저장하세요. (`sleep 3001` 의 파일은 들어가면 안 됩니다. 프로세스 번호는 `ps` 로 찾습니다.)',
     '`ps` 나 `pgrep` 으로 해당 프로세스 PID 를 찾은 뒤, 그 PID 이름의 디렉터리 안 `fd` 를 자세히(`-l`) 나열하고 `/srv/lab` 이 들어간 줄만 남기세요.',
     "ps -ef | grep 'sleep 300'\nP=$(pgrep -f '^sleep 3000$')\nls -l /proc/$P/fd | grep /srv/lab > /tmp/openfiles.txt\ncat /tmp/openfiles.txt   # 7 -> data.csv, 8 -> app.log",
     CLEAN + "; echo a > /srv/lab/data.csv; : > /srv/lab/other.log; "
     "nohup bash -c 'exec 7</srv/lab/data.csv 8>>/srv/lab/app.log; exec sleep 3000' >/dev/null 2>&1 & "
     "nohup bash -c 'exec 9>>/srv/lab/other.log; exec sleep 3001' >/dev/null 2>&1 & sleep 1",
     [chk('sleep 3000 이 연 파일이 모두 들어 있다', 'grep -q -- "-> /srv/lab/data.csv" /tmp/openfiles.txt && grep -q -- "-> /srv/lab/app.log" /tmp/openfiles.txt'),
      chk('다른 프로세스의 파일은 없다', '! grep -q other.log /tmp/openfiles.txt')])
# 9 -------------------------------------------------------------
b.nt('lsof 출력에서 8080 포트를 쓰는 프로세스 찾기', '"포트가 이미 사용 중" 오류가 나면 누가 그 포트를 쥐고 있는지 `lsof -i :8080` 으로 찾습니다. (`-i` 는 네트워크 연결 필터, `-nP` 를 더하면 이름 변환을 생략해 빠릅니다.) 샌드박스에는 `lsof` 가 없어 같은 형식의 출력이 `/srv/lab/lsof.txt` 에 있습니다. 칸은 `COMMAND PID USER FD TYPE DEVICE SIZE/OFF NODE NAME` 순이고, 마지막 괄호는 연결 상태입니다.\n\n8080 포트에서 **연결을 기다리는(LISTEN) 프로세스의 PID** 를 `/tmp/pid8080.txt` 에 저장하세요. 8080 에 접속한 클라이언트 쪽 줄(`ESTABLISHED`)은 대상이 아닙니다.',
     '`8080` 이 들어간 줄 중에서 상태가 LISTEN 인 줄만 고르고, 두 번째 칸(PID)을 출력하세요. 포트 번호 앞에 `:` 가 붙는 모양을 이용하세요.',
     "cat /srv/lab/lsof.txt\ngrep ':8080 (LISTEN)' /srv/lab/lsof.txt | awk '{print $2}' > /tmp/pid8080.txt\ncat /tmp/pid8080.txt   # 4321 (java)\n# 실제 서버에서는: lsof -nP -iTCP:8080 -sTCP:LISTEN",
     CLEAN + "; " + LSOF,
     [chk('LISTEN 중인 PID 가 맞다', '[ "$(tr -d " \\n" < /tmp/pid8080.txt)" = 4321 ]')])
# 10 ------------------------------------------------------------
b.nt('ulimit -n 으로 Too many open files 재현', '프로세스 하나가 열 수 있는 파일 수에는 한도가 있고, 넘으면 `Too many open files` 오류가 납니다. `ulimit -n` 은 현재 셸(과 그 자식 프로세스)의 한도를 보고 바꿉니다. 소켓·파이프도 파일 하나로 세기 때문에 접속이 많은 서버에서 자주 만납니다.\n\n괄호 `( ... )` 로 만든 **서브셸 안에서만** 한도를 12 로 낮추고, 반복문으로 `/etc/hostname` 을 계속 열어(`exec {fd}</etc/hostname`) 오류를 일부러 일으켜 보세요. 발생한 오류 메시지(표준 에러)를 `/tmp/err.txt` 에 저장하면 됩니다. 서브셸이라 지금 셸의 한도는 그대로입니다.',
     '`( ulimit -n 숫자; for ...; do exec {fd}<파일; done ) 2> 파일` 모양입니다. 반복 횟수를 한도(12)보다 충분히 크게 잡고, 에러는 `2>` 로 파일에 보내세요.',
     "bash -c '( ulimit -n 12; for i in $(seq 1 30); do exec {fd}</etc/hostname || break; done )' 2> /tmp/err.txt   # (bash 에서는 괄호 부분만 치면 된다)\ncat /tmp/err.txt   # ...Too many open files\nulimit -n          # 현재 셸은 그대로(서브셸에서만 낮췄다)",
     CLEAN,
     [chk('err.txt 에 Too many open files 오류가 들어 있다', 'grep -q "Too many open files" /tmp/err.txt')])
# 11 ------------------------------------------------------------
b.choice('열린 파일 한도를 영구히 올리는 곳', 'systemd 서비스로 도는 앱이 `Too many open files` 로 자꾸 죽습니다. 한도를 **재부팅 후에도 유지되게** 올리려 합니다. 가장 알맞은 방법은 무엇일까요?',
         '`ulimit -n` 은 실행한 셸과 그 자식에게만 적용됩니다. 서비스는 사용자의 로그인 셸에서 뜨는 것이 아니라 systemd 가 직접 띄웁니다.',
         ["서비스 유닛에 `LimitNOFILE=65536` 을 설정하고(drop-in 파일 권장) `systemctl daemon-reload` 후 서비스를 재시작한다", "터미널에서 `ulimit -n 65536` 을 실행하고 `~/.bashrc` 에도 적어 두어, 재부팅 뒤 systemd 가 띄우는 서비스에도 같은 한도가 적용되게 한다", "`/etc/security/limits.conf` 에 `* hard nofile 65536` 을 적는다. 이 파일은 systemd 서비스를 포함한 모든 프로세스에 항상 적용된다", "`sysctl -w fs.file-max=65536` 으로 프로세스별 열린 파일 한도를 올리고 서비스를 재시작한다"], 0,
         "`ulimit -n` 은 지금 셸과 그 뒤에 만든 자식에만 영향을 주고, **이미 떠 있는 서비스나 systemd 가 띄우는 서비스에는 미치지 않습니다**(`~/.bashrc` 도 로그인 셸만 읽습니다). `/etc/security/limits.conf` 는 로그인 세션(PAM)에 적용되어 systemd 가 직접 띄우는 서비스에는 기본적으로 적용되지 않으므로 서비스는 유닛의 `LimitNOFILE` 로 정합니다. `fs.file-max` 는 시스템 전체 상한이라 프로세스별 한도와 별개이고, `sysctl -w` 는 재부팅하면 사라집니다. 적용 후 `cat /proc/PID/limits` 의 `Max open files` 로 확인합니다. 값을 올리기 전에 파일 누수(계속 늘기만 하는 `ls /proc/PID/fd | wc -l`)가 아닌지도 확인하세요.")
# 12 ------------------------------------------------------------
b.order('Too many open files 점검 순서', '앱이 `Too many open files` 로 요청을 못 받고 있습니다. 알맞은 순서로 카드를 놓으세요. (증상을 로그에서 확인하고 대상 프로세스를 찾은 뒤, 그 프로세스의 **한도를 먼저 보고** 현재 **사용 개수를 센** 다음에, 마지막으로 고치고 다시 확인합니다)',
        '고치는 일은 증거를 모은 뒤입니다. 모은 증거 중 어느 것이 다른 것의 비교 기준이 되는지 생각해 보세요.',
        ['문제 프로세스의 PID 를 `ps`·`pgrep` 으로 찾는다', '`ls /proc/PID/fd | wc -l` 로 지금 열려 있는 파일 수를 센다', '한도가 모자라면 서비스 설정을 고치고 재시작한 뒤 `/proc/PID/limits` 를 다시 확인한다', '앱 로그에서 `Too many open files` 메시지를 확인한다', '`cat /proc/PID/limits` 의 `Max open files` 로 그 프로세스의 한도를 본다'], [3, 0, 4, 1, 2],
        '로그로 증상을 확인(`Too many open files`) → PID 찾기 → `/proc/PID/limits` 로 한도 보기 → `ls /proc/PID/fd | wc -l` 로 사용량 세기 → 한도와 비교해 모자라면(또는 누수면 앱 수정) 조치하고 재확인합니다. 한도는 프로세스마다 다를 수 있어 **셸의 `ulimit -n` 이 아니라 그 프로세스의 `/proc/PID/limits`** 를 봐야 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 표를 본다. r_await 와 w_await 칸이 20 이상인 줄을 찾는다
cat /srv/lab/iostat.txt

# sda 의 w_await 가 48.00 이다. nvme0n1 은 훨씬 많이 쓰지만 0.42 라 빠르다
echo sda > /tmp/slow.txt

# 장치가 많으면 awk 로 칸 번호를 골라 거를 수 있다. 바쁜 장치와 느린 장치는 다르다''',
    4: '''# 맨 끝 칸이 %idle 이다. 가장 작은 줄을 찾는다
cat /srv/lab/sar-u.txt

# 10:30:01 줄이 6.40 으로 가장 작다
echo 10:30:01 > /tmp/peak.txt

# 그 시각에 %iowait 도 38.50 으로 높다. 이때의 병목은 CPU 가 아니라 디스크일 가능성이 크다''',
})

if __name__ == '__main__':
    preview(b)
