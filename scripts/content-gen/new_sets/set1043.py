import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1043: 가상화 단원 72 실습 — 상황 실습 610(VM 이 느릴 때 보는 순서: steal·iowait) 바로 뒤에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 가상화 실습 비율 26%(기준 29%). 진짜 명령 실습 우선.
# 610 은 top·vmstat 출력을 읽는다. 여기서는 그 숫자의 출처인 /proc/stat 두 장을 VM 넷에서 받아 steal·iowait 비율을
#   awk 로 직접 계산한다(1029 가 /proc/diskstats 로 iostat 을 계산한 것과 같은 방식). 숫자는 setup 이 무작위로 만든다.
# 비교한 세트: 610(출력 읽기), 602(오버커밋 계산), 1029(diskstats 계산).
# 새 각도: /proc/stat 의 열 순서(user nice system idle iowait irq softirq steal guest guest_nice), 차이로 비율 구하기,
#   CPU 별 줄, 두 장의 간격을 jiffies 로 구하기, 호스트의 vCPU 오버커밋과 steal 잇기.

V = "/root/vmstat"
# VM 마다 CPU 수와 steal·iowait 비율을 무작위로 정하고, CPU 마다 간격(10·20·30·60초 가운데 무작위, USER_HZ=100)어치 차이를 만든다. iowait 가 큰 VM 도 무작위.
GEN = ("BEGIN { srand(s); split(\"web1 web2 db1 cache1\", vm, \" \"); split(\"1 2 3 6\", FF, \" \"); f = FF[1 + int(rand() * 4)]; print f * 10 > \"/var/tmp/.lab_intv\"; iv = 1 + int(rand() * 4); "
       "  for (v = 1; v <= 4; v++) { n = (v == 3) ? 4 : 2; st = int(rand() * 25); if (v == 1) st = 3 + int(rand() * 22); if (v == 2) st = 12 + int(rand() * 10); if (v == 4) st = int(rand() * 4); "
       "    io = int(rand() * 6); if (v == iv) io = 18 + int(rand() * 12); "
       "    f1 = D \"/\" vm[v] \".stat1\"; f2 = D \"/\" vm[v] \".stat2\"; "
       "    for (k = 0; k <= 9; k++) { A[k] = 0; B[k] = 0 } "
       "    hot = int(rand() * n); "
       "    for (c = 0; c < n; c++) { "
       "      base[0] = 1000000 + int(rand() * 900000); base[1] = int(rand() * 5000); base[2] = 300000 + int(rand() * 200000); base[3] = 9000000 + int(rand() * 3000000); "
       "      base[4] = 40000 + int(rand() * 20000); base[5] = 0; base[6] = 5000 + int(rand() * 3000); base[7] = 20000 + int(rand() * 20000); base[8] = 0; base[9] = 0; "
       "      d[7] = int(st * 10 + rand() * 20 - 10); if (d[7] < 0) d[7] = 0; d[4] = int(io * 10 + rand() * 10); "
       "      busy = (c == hot) ? 600 + int(rand() * 150) : 150 + int(rand() * 200); "
       "      d[0] = int(busy * 0.7); d[1] = 0; d[2] = busy - d[0] - 10; d[5] = 0; d[6] = 10; d[8] = 0; d[9] = 0; "
       "      d[3] = 1000 - d[0] - d[2] - d[4] - d[6] - d[7]; if (d[3] < 0) { d[0] += d[3]; d[3] = 0 } "
       "      for (k = 0; k <= 9; k++) d[k] = d[k] * f; "
       "      l1 = \"cpu\" c; l2 = \"cpu\" c; for (k = 0; k <= 9; k++) { l1 = l1 \" \" base[k]; l2 = l2 \" \" base[k] + d[k]; A[k] += base[k]; B[k] += base[k] + d[k] } "
       "      L1[c] = l1; L2[c] = l2 } "
       "    s1 = \"cpu \"; s2 = \"cpu \"; for (k = 0; k <= 9; k++) { s1 = s1 \" \" A[k]; s2 = s2 \" \" B[k] } "
       "    print s1 > f1; print s2 > f2; for (c = 0; c < n; c++) { print L1[c] > f1; print L2[c] > f2 } "
       "    ctx = 80000000 + int(rand() * 1000000); print \"intr 123456789 0 9 0\" > f1; print \"intr 123987654 0 9 0\" > f2; "
       "    print \"ctxt \" ctx > f1; print \"ctxt \" ctx + 40000 + int(rand() * 20000) > f2; print \"btime 1764800000\" > f1; print \"btime 1764800000\" > f2; "
       "    print vm[v], n > (D \"/../vmhost/vms.txt\") } }")
SETUP = (f"rm -rf {V} /root/vmhost /tmp/*.txt /var/tmp/.lab_*; mkdir -p {V} /root/vmhost && "
         f"awk -v s=$(( $(od -An -N2 -tu2 /dev/urandom) )) -v D={V} '{GEN}' && "
         "printf 'other-a 8\\nother-b 6\\n' >> /root/vmhost/vms.txt && echo 'cores 8' > /root/vmhost/host.txt")

# 정답 계산(체크용): VM 하나의 첫 줄(cpu) 두 장 차이로 k 열 비율(%), 반올림
def pct(vm, col):
    return (f"$(awk 'FNR == 1 {{ t = 0; for (i = 2; i <= 11; i++) t += $i; if (NR == 1) {{ t1 = t; c1 = ${col} }} else {{ printf \"%d\", ((${col} - c1) * 100 / (t - t1)) + 0.5 }} }}' "
            f"{V}/{vm}.stat1 {V}/{vm}.stat2)")
STEAL, IOW = 9, 6   # awk 의 열 번호($1 은 'cpu'): user=2 nice=3 system=4 idle=5 iowait=6 irq=7 softirq=8 steal=9
def near(f, expect):
    return f'v=$(tr -d " %\\n" < {f} 2>/dev/null); case "$v" in ""|*[!0-9]*) exit 1 ;; esac; e={expect} && [ $(( v - e )) -le 1 ] && [ $(( e - v )) -le 1 ]'
VMS = "web1 web2 db1 cache1"

b = SetBuilder(1043, '/proc/stat 두 장으로 VM 의 steal 계산하기: 한 VM 의 steal, steal 이 큰 VM, iowait 가 큰 VM, 가장 바쁜 CPU, 두 장의 간격, 호스트 오버커밋',
               'top 과 vmstat 의 st·wa 는 /proc/stat 두 장의 차이로 계산합니다. VM 넷에서 시간 간격을 두고 받은 /proc/stat 을 awk 로 직접 계산해 호스트가 CPU 를 빼앗는 정도(steal)와 디스크 대기(iowait)를 구하고, 가장 바쁜 CPU 와 호스트의 vCPU 오버커밋을 확인합니다.',
               'linux', '가상화', 72, 0, '⏱️',
               [{"title": "proc_stat(5)", "url": "https://man7.org/linux/man-pages/man5/proc_stat.5.html"}, {"title": "vmstat(8): st 열", "url": "https://man7.org/linux/man-pages/man8/vmstat.8.html"}], 1043)
b.use_case = 'VM 이 이유 없이 느릴 때, /proc/stat 으로 호스트가 CPU 를 빼앗는지(steal) 디스크를 기다리는지(iowait) 숫자로 가려낼 수 있어요.'

INTRO = (f'`{V}` 에 VM 넷(`web1`·`web2`·`db1`·`cache1`)에서 몇십 초 간격으로 받은 `/proc/stat` 이 `VM이름.stat1`·`VM이름.stat2` 로 있습니다. '
         '`cpu` 로 시작하는 첫 줄은 모든 CPU 의 합, `cpu0`·`cpu1` … 은 CPU 별 값입니다. 숫자는 부팅 뒤 누적 시간(jiffies, 1/100초)이고 열 순서는 '
         '`user nice system idle iowait irq softirq steal guest guest_nice` 입니다. 어떤 상태의 비율은 **(두 장의 그 열 차이) ÷ (두 장의 열 합계 차이) × 100** 입니다. '
         'guest 와 guest_nice 는 user 에 이미 들어 있어 합계에서 빼는 것이 정확하지만, 여기서는 둘 다 0 이니 열 열 개를 모두 더해도 됩니다.\n\n')

# 1
b.nt('한 VM 의 steal',
     INTRO + '`web1` 의 **steal 비율(%)** 을 첫 줄(cpu)로 계산해 정수로 `/tmp/steal_web1.txt` 에 쓰세요(±1 까지 맞으면 됩니다).',
     'awk 로 두 파일의 첫 줄(FNR == 1)을 읽어, 열 합계와 steal 열($9)을 각각 기억한 뒤 차이로 나누세요.',
     f"awk 'FNR == 1 {{ t = 0; for (i = 2; i <= 11; i++) t += $i; if (NR == 1) {{ t1 = t; s1 = $9 }} else printf \"%d\\n\", ($9 - s1) * 100 / (t - t1) + 0.5 }}' {V}/web1.stat1 {V}/web1.stat2 > /tmp/steal_web1.txt\ncat /tmp/steal_web1.txt\n\n# steal 은 VM 이 CPU 를 쓰려 했는데 하이퍼바이저가 다른 VM 에 CPU 를 준 시간이다. 게스트 안에서는 고칠 수 없고 호스트의 오버커밋이나 시끄러운 이웃 VM 을 봐야 한다",
     SETUP,
     [chk('web1 의 steal 을 바르게 계산했다', near('/tmp/steal_web1.txt', pct('web1', STEAL)))])

# 2
b.nt('steal 이 큰 VM',
     INTRO + '네 VM 가운데 **steal 이 10% 이상**인 VM 의 이름을 이름순으로 한 줄에 하나씩 `/tmp/steal_high.txt` 에 쓰세요.',
     '1번 계산을 VM 마다 되풀이하고 10 이상인 것만 고르세요. 1번과 달리 정수로 반올림하지 말고 소수 그대로 10 과 비교하세요(9.7 은 10 미만).',
     f"for v in {VMS}; do\n  awk -v v=$v 'FNR == 1 {{ t = 0; for (i = 2; i <= 11; i++) t += $i; if (NR == 1) {{ t1 = t; s1 = $9 }} else if (($9 - s1) * 100 / (t - t1) >= 10) print v }}' {V}/$v.stat1 {V}/$v.stat2\ndone | sort > /tmp/steal_high.txt\ncat /tmp/steal_high.txt\n\n# 흔히 steal 이 꾸준히 5~10% 를 넘으면 문제로 본다. 클라우드에서는 같은 크기 인스턴스를 다른 호스트로 옮기거나(정지 후 시작) 전용 호스트를 쓰기도 한다",
     SETUP,
     [chk('steal 이 큰 VM 을 모두, 그것만 적었다', f'[ -s /tmp/steal_high.txt ] && [ "$(grep -v "^$" /tmp/steal_high.txt | sort)" = "$(for v in {VMS}; do awk -v v=$v \'FNR == 1 {{ t = 0; for (i = 2; i <= 11; i++) t += $i; if (NR == 1) {{ t1 = t; s1 = $9 }} else if (($9 - s1) * 100 / (t - t1) >= 10) print v }}\' {V}/$v.stat1 {V}/$v.stat2; done | sort)" ]')])

# 3
b.nt('iowait 가 큰 VM',
     INTRO + '네 VM 가운데 **iowait 비율이 가장 큰** VM 의 이름과 그 비율(정수 %)을 `VM이름 비율` 형식으로 `/tmp/iowait_top.txt` 에 쓰세요(비율은 ±1 까지).',
     'iowait 는 다섯 번째 숫자 열($6)입니다. VM 마다 계산해 sort -k2 -n 으로 정렬하고 마지막 줄을 고르세요.',
     f"for v in {VMS}; do\n  awk -v v=$v 'FNR == 1 {{ t = 0; for (i = 2; i <= 11; i++) t += $i; if (NR == 1) {{ t1 = t; w1 = $6 }} else printf \"%s %d\\n\", v, ($6 - w1) * 100 / (t - t1) + 0.5 }}' {V}/$v.stat1 {V}/$v.stat2\ndone | sort -k2 -n | tail -1 > /tmp/iowait_top.txt\ncat /tmp/iowait_top.txt\n\n# iowait 는 CPU 가 놀면서 디스크를 기다린 시간이다. VM 이라면 게스트 디스크 캐시 설정, 호스트 스토리지의 지연(iostat 의 await), 같은 디스크를 쓰는 이웃 VM 을 본다",
     SETUP,
     [chk('iowait 가 가장 큰 VM 을 골랐다', f'[ "$(awk \'{{print $1}}\' /tmp/iowait_top.txt 2>/dev/null)" = "$(for v in {VMS}; do echo "$v {pct("$v", IOW)}"; done | sort -k2 -n | tail -1 | cut -d" " -f1)" ]'),
      chk('그 비율을 바르게 계산했다', f't=$(awk \'{{print $1}}\' /tmp/iowait_top.txt 2>/dev/null); [ -f {V}/$t.stat1 ] || exit 1; awk \'{{print $2}}\' /tmp/iowait_top.txt > /tmp/.iow 2>/dev/null; {near("/tmp/.iow", pct("$t", IOW))}')])

# 4
b.nt('가장 바쁜 CPU',
     INTRO + '`db1` 은 CPU 가 넷입니다. CPU 별 줄(`cpu0`~`cpu3`)로 **바쁜 비율(100 − idle% − iowait%)이 가장 큰 CPU** 의 이름(예: `cpu2`)을 `/tmp/busy_cpu.txt` 에 쓰세요. 한 CPU 만 바쁘면 여러 스레드로 나누지 못하는 프로그램일 수 있습니다.',
     'CPU 별 줄은 $1 이 cpu0 처럼 숫자가 붙습니다. 첫 파일에서 줄마다 합계·idle·iowait 를 배열에 기억하고, 둘째 파일에서 같은 이름의 줄과 비교하세요.',
     f"awk '$1 ~ /^cpu[0-9]/ {{ t = 0; for (i = 2; i <= 11; i++) t += $i; if (NR == FNR) {{ T[$1] = t; I[$1] = $5 + $6 }} else print $1, 100 - ($5 + $6 - I[$1]) * 100 / (t - T[$1]) }}' {V}/db1.stat1 {V}/db1.stat2 | sort -k2 -n | tail -1 | awk '{{print $1}}' > /tmp/busy_cpu.txt\ncat /tmp/busy_cpu.txt\n\n# 합계 줄의 사용률이 낮아도 한 CPU 가 꽉 찰 수 있다. top 에서 1 을 누르거나 mpstat -P ALL 로 CPU 별로 본다",
     SETUP,
     [chk('가장 바쁜 CPU 를 골랐다', f'[ "$(tr -d " \\n" < /tmp/busy_cpu.txt 2>/dev/null)" = "$(awk \'$1 ~ /^cpu[0-9]/ {{ t = 0; for (i = 2; i <= 11; i++) t += $i; if (NR == FNR) {{ T[$1] = t; I[$1] = $5 + $6 }} else print $1, 100 - ($5 + $6 - I[$1]) * 100 / (t - T[$1]) }}\' {V}/db1.stat1 {V}/db1.stat2 | sort -k2 -n | tail -1 | cut -d" " -f1)" ]')])

# 5
b.nt('두 장의 간격',
     INTRO + '받은 사람이 간격을 적어 두지 않았습니다. `cache1` 의 두 장에서 **두 장 사이 간격(초)** 을 계산해 정수로 `/tmp/interval.txt` 에 쓰세요. 합계 줄의 차이는 모든 CPU 의 시간을 더한 것이고, jiffies 는 1/100초입니다.',
     'CPU 수는 cpu0, cpu1 … 줄의 개수입니다. 간격(초) = 합계 차이 ÷ CPU 수 ÷ 100.',
     f"n=$(grep -c '^cpu[0-9]' {V}/cache1.stat1)\nawk -v n=$n 'FNR == 1 {{ t = 0; for (i = 2; i <= 11; i++) t += $i; if (NR == 1) t1 = t; else printf \"%d\\n\", (t - t1) / n / 100 + 0.5 }}' {V}/cache1.stat1 {V}/cache1.stat2 > /tmp/interval.txt\ncat /tmp/interval.txt\n\n# USER_HZ 는 getconf CLK_TCK 로 확인한다(대부분 100). vmstat 1 의 각 줄도 1초 간격 두 장의 차이다. 그래서 vmstat 의 첫 줄은 부팅 뒤 평균이라 버린다",
     SETUP,
     [chk('간격을 바르게 계산했다', '[ -s /var/tmp/.lab_intv ] && [ "$(tr -d " \\n" < /tmp/interval.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_intv)" ]')])

# 6
b.nt('호스트의 vCPU 오버커밋',
     INTRO + '이 VM 들이 사는 호스트의 정보가 `/root/vmhost/` 에 있습니다. `vms.txt` 는 호스트의 모든 VM 과 vCPU 수, `host.txt` 는 물리 코어 수입니다. '
     '**vCPU 합 ÷ 물리 코어 수** 를 소수 첫째 자리까지 `/tmp/overcommit.txt` 에 쓰세요(예: `1.5`). 이 비율이 높을수록 steal 이 생기기 쉽습니다.',
     'awk 로 vms.txt 의 둘째 열을 더하고, host.txt 의 코어 수로 나눠 printf "%.1f" 로 쓰세요.',
     f"c=$(awk '$1 == \"cores\" {{print $2}}' /root/vmhost/host.txt)\nawk -v c=$c '{{ s += $2 }} END {{ printf \"%.1f\\n\", s / c }}' /root/vmhost/vms.txt > /tmp/overcommit.txt\ncat /tmp/overcommit.txt\n\n# vCPU 오버커밋 자체는 흔하다(일 안 하는 vCPU 는 CPU 를 쓰지 않는다). 모든 VM 이 동시에 바쁠 때 steal 로 드러난다. 지연에 민감한 VM 은 vcpupin 으로 코어를 나눠 주거나 오버커밋이 낮은 호스트로 옮긴다",
     SETUP,
     [chk('오버커밋 비율을 바르게 적었다', '[ "$(tr -d " \\n" < /tmp/overcommit.txt 2>/dev/null)" = "$(awk -v c=$(awk \'$1 == "cores" {print $2}\' /root/vmhost/host.txt) \'{s += $2} END {printf "%.1f", s / c}\' /root/vmhost/vms.txt)" ]')])

b.choice('게스트에서 st 가 30%',
         'VM 안에서 top 을 보니 %Cpu(s) 의 st 가 30% 입니다. 가장 알맞은 판단은?',
         'steal 이 누구의 시간인지 떠올려 보세요.',
         ['호스트가 CPU 를 다 못 주고 있다', '게스트 프로그램이 CPU 를 너무 쓴다', '디스크가 느려 CPU 가 기다린다', '게스트 커널 버그라 재부팅하면 된다'], 0,
         'steal 은 게스트가 실행하려 했지만 하이퍼바이저가 다른 일에 물리 CPU 를 쓰는 동안 기다린 시간입니다. 게스트 안의 프로그램을 줄여도 해결되지 않습니다. 호스트의 vCPU 오버커밋, 이웃 VM 의 부하, CPU 고정(vcpupin) 설정을 봅니다. 디스크 대기는 wa(iowait)입니다.')

b.fill('/proc/stat 의 steal 열',
       '/proc/stat 의 cpu 줄에서 steal 값을 꺼내려 합니다(awk 의 $1 은 "cpu"). 빈칸을 고르세요.',
       '열 순서는 user nice system idle iowait irq softirq steal 입니다.',
       "awk '$1 == \"cpu\" {print {0}}' /proc/stat",
       ['$9', '$8', '$6', '$5'], [0],
       '$1 이 "cpu" 이므로 user 가 $2 이고 steal 은 여덟 번째 값이라 $9 입니다. $6 은 iowait, $5 는 idle, $8 은 softirq 입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /root/vmstat

# 파일마다 첫 줄의 합계와 steal(아홉 번째 칸)을 뽑는다
awk 'FNR == 1 {print $2+$3+$4+$5+$6+$7+$8+$9+$10+$11, $9}' web1.stat1 web1.stat2

# steal 차이 ÷ 합계 차이 × 100. 10.4 이 나온다
python3 -c 'print((60124 - 59916) * 100 / (22670404 - 22668404))'
echo 10 > /tmp/steal_web1.txt

# steal 은 VM 이 CPU 를 쓰려 했는데 하이퍼바이저가 다른 VM 에 CPU 를 준 시간이다. 게스트 안에서는 고칠 수 없고 호스트의 오버커밋이나 시끄러운 이웃 VM 을 봐야 한다''',
    2: EX + '''cd /root/vmstat

# 파일마다 첫 줄의 합계와 steal(아홉 번째 칸)을 뽑는다
awk 'FNR == 1 {print FILENAME, $2+$3+$4+$5+$6+$7+$8+$9+$10+$11, $9}' *.stat1 *.stat2

# VM 마다 steal 차이 ÷ 합계 차이 × 100
python3 -c 'print("web1", (54204 - 53997) * 100 / (25586088 - 25584088))'
python3 -c 'print("web2", (61117 - 60839) * 100 / (25095237 - 25093237))'
python3 -c 'print("db1", (136338 - 135630) * 100 / (52502718 - 52498718))'
python3 -c 'print("cache1", (49344 - 49336) * 100 / (23508503 - 23506503))'

cat > /tmp/steal_high.txt <<'EOF'
db1
web1
web2
EOF

# 흔히 steal 이 꾸준히 5~10% 를 넘으면 문제로 본다. 클라우드에서는 같은 크기 인스턴스를 다른 호스트로 옮기거나(정지 후 시작) 전용 호스트를 쓰기도 한다''',
    3: EX + '''cd /root/vmstat

# 파일마다 첫 줄의 합계와 iowait(여섯 번째 칸)을 뽑는다
awk 'FNR == 1 {print FILENAME, $2+$3+$4+$5+$6+$7+$8+$9+$10+$11, $6}' *.stat1 *.stat2

# VM 마다 iowait 차이 ÷ 합계 차이 × 100
python3 -c 'print("web1", (98618 - 98480) * 100 / (26239063 - 26235063))'
python3 -c 'print("web2", (100026 - 99850) * 100 / (22670053 - 22666053))'
python3 -c 'print("db1", (207220 - 207190) * 100 / (48105368 - 48097368))'
python3 -c 'print("cache1", (90550 - 89786) * 100 / (23863927 - 23859927))'

cat > /tmp/iowait_top.txt <<'EOF'
cache1 19
EOF

# iowait 는 CPU 가 놀면서 디스크를 기다린 시간이다. VM 이라면 게스트 디스크 캐시 설정, 호스트 스토리지의 지연(iostat 의 await), 같은 디스크를 쓰는 이웃 VM 을 본다''',
    4: EX + '''cd /root/vmstat

# CPU 마다 합계와 쉰 시간(idle + iowait)을 뽑는다
awk '/^cpu[0-9]/ {print FILENAME, $1, $2+$3+$4+$5+$6+$7+$8+$9+$10+$11, $5+$6}' db1.stat1 db1.stat2

# 100 - 쉰 시간 차이 ÷ 합계 차이 × 100
echo cpu0 $((100 - (11122728 - 11121987) * 100 / (12890644 - 12889644)))
echo cpu1 $((100 - (9824751 - 9823989) * 100 / (11458405 - 11457405)))
echo cpu2 $((100 - (10645028 - 10644424) * 100 / (12786176 - 12785176)))
echo cpu3 $((100 - (10222657 - 10222429) * 100 / (12469915 - 12468915)))

echo cpu3 > /tmp/busy_cpu.txt

# 합계 줄의 사용률이 낮아도 한 CPU 가 꽉 찰 수 있다. top 에서 1 을 누르거나 mpstat -P ALL 로 CPU 별로 본다''',
    5: EX + '''cd /root/vmstat

# CPU 수와 두 장의 합계를 본다
grep -c '^cpu[0-9]' cache1.stat1
awk 'FNR == 1 {print $2+$3+$4+$5+$6+$7+$8+$9+$10+$11}' cache1.stat1 cache1.stat2

echo $(((25280663 - 25276663) / 2 / 100)) > /tmp/interval.txt

# USER_HZ 는 getconf CLK_TCK 로 확인한다(대부분 100). vmstat 1 의 각 줄도 1초 간격 두 장의 차이다. 그래서 vmstat 의 첫 줄은 부팅 뒤 평균이라 버린다''',
    6: '''cat /root/vmhost/host.txt

# vCPU 합계를 구해 물리 코어 수로 나눈다
awk '{s += $2} END {print s}' /root/vmhost/vms.txt
python3 -c 'print(24 / 8)'
echo 3.0 > /tmp/overcommit.txt

# vCPU 오버커밋 자체는 흔하다(일 안 하는 vCPU 는 CPU 를 쓰지 않는다). 모든 VM 이 동시에 바쁠 때 steal 로 드러난다. 지연에 민감한 VM 은 vcpupin 으로 코어를 나눠 주거나 오버커밋이 낮은 호스트로 옮긴다''',
})

if __name__ == '__main__':
    preview(b)
