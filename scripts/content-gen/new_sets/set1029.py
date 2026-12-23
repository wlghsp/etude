import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1029: 스토리지 단원 21 실습 — iostat·vmstat·fio 출력 읽기 582 바로 뒤에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 공개 기준(실습 문항 29%)까지 스토리지 실습이 모자란다.
# 샌드박스 linux 에는 iostat(sysstat)이 없고, 컨테이너의 /proc/diskstats 는 호스트 디스크라 값이 환경마다 다르다. 그래서 10초 간격으로 뜬
#   /proc/diskstats 두 장(무작위 값, 커널 문서의 열 순서 그대로)을 주고 iostat -x 의 숫자를 awk 로 직접 계산한다. iostat 이 내부에서 하는 계산이다.
# 비교한 세트: 582(iostat 결과를 읽기만 함), 593(IOPS·처리량·지연 용어), 610(VM 의 steal·iowait).
# 새 각도: 누적 카운터의 차이를 시간으로 나눠 r/s·wkB/s·r_await·w_await·%util·aqu-sz 를 만든다. NVMe 는 %util 이 100 이어도 지연이 낮다.

D = "/srv/io"
# 디스크 세 개(sda: 바쁜 HDD, sdb: 한가함, nvme0n1: 요청이 많지만 빠름)의 누적 카운터 두 장. 열: major minor name 다음 17개
GEN = r"""rm -rf /srv/io /tmp/*.txt /var/tmp/.lab_answer; mkdir -p /srv/io
awk -v s=$(( $(od -An -N2 -tu2 /dev/urandom) )) 'BEGIN{srand(s);
 n=split("sda sdb nvme0n1", nm, " "); mj["sda"]=8; mn["sda"]=0; mj["sdb"]=8; mn["sdb"]=16; mj["nvme0n1"]=259; mn["nvme0n1"]=0;
 # 차이(10초 동안)
 R["sda"]=300+int(rand()*200); RD["sda"]=R["sda"]*8*(1+int(rand()*4)); RM["sda"]=R["sda"]*(15+int(rand()*15));
 W["sda"]=1500+int(rand()*500); WS["sda"]=W["sda"]*16; WM["sda"]=W["sda"]*(20+int(rand()*20)); T["sda"]=9500+int(rand()*400);
 R["sdb"]=10+int(rand()*30); RD["sdb"]=R["sdb"]*8; RM["sdb"]=R["sdb"]*(1+int(rand()*3));
 W["sdb"]=20+int(rand()*40); WS["sdb"]=W["sdb"]*8; WM["sdb"]=W["sdb"]*(1+int(rand()*2)); T["sdb"]=80+int(rand()*200);
 R["nvme0n1"]=80000+int(rand()*20000); RD["nvme0n1"]=R["nvme0n1"]*8; RM["nvme0n1"]=int(R["nvme0n1"]/(5+int(rand()*5)));
 W["nvme0n1"]=20000+int(rand()*5000); WS["nvme0n1"]=W["nvme0n1"]*16; WM["nvme0n1"]=int(W["nvme0n1"]/(4+int(rand()*4))); T["nvme0n1"]=9980+int(rand()*20);
 for (i=1;i<=n;i++){ d=nm[i];
   b1=int(rand()*9000000); b3=int(rand()*90000000); b4=int(rand()*9000000); b5=int(rand()*9000000); b7=int(rand()*90000000); b8=int(rand()*9000000); b10=int(rand()*9000000);
   b2=int(rand()*90000); b6=int(rand()*90000);
   printf "%4d %7d %s %d %d %d %d %d %d %d %d %d %d %d 0 0 0 0 0 0\n", mj[d], mn[d], d, b1, b2, b3, b4, b5, b6, b7, b8, 0, b10, b4+b8 >> "/srv/io/diskstats.0";
   printf "%4d %7d %s %d %d %d %d %d %d %d %d %d %d %d 0 0 0 0 0 0\n", mj[d], mn[d], d, b1+R[d], b2, b3+RD[d], b4+RM[d], b5+W[d], b6, b7+WS[d], b8+WM[d], (d=="sdb"?0:4), b10+T[d], b4+b8+RM[d]+WM[d] >> "/srv/io/diskstats.1";
 }}'
"""

# 정답은 같은 공식으로 setup 이 계산해 둔다: 이름 r/s w/s wkB/s r_await w_await %util aqu-sz (소수점 버림)
CALC = r"""awk 'NR==FNR{for(i=1;i<=NF;i++) a[$3,i]=$i; next} {d=$3; r=$4-a[d,4]; w=$8-a[d,8];
 printf "%s %d %d %d %d %d %d %d\n", d, r/10, w/10, ($10-a[d,10])/2/10, (r?($7-a[d,7])/r:0), (w?($11-a[d,11])/w:0), ($13-a[d,13])/10000*100, ($14-a[d,14])/10000}' /srv/io/diskstats.0 /srv/io/diskstats.1 > /var/tmp/.lab_answer"""

S = GEN + CALC
def near(file_expr, col, dev):
    # 학습자 값이 정답과 1 이하로 차이 나면 통과(반올림·버림 차이 허용)
    return f'v=$({file_expr}); a=$(awk \'$1=="{dev}"{{print ${col}}}\' /var/tmp/.lab_answer); [ -n "$v" ] && [ "$v" -eq "$v" ] 2>/dev/null && [ $(( v - a )) -le 1 ] && [ $(( a - v )) -le 1 ]'

INTRO = (f'`{D}/diskstats.0` 과 `{D}/diskstats.1` 은 한 서버의 `/proc/diskstats` 를 **10초 간격**으로 두 번 뜬 것입니다. 한 줄이 디스크 하나이고, '
         '앞의 세 칸(major minor 이름) 다음 열은 커널 문서 순서대로 ① 읽기 완료 수 ② 합쳐진 읽기 ③ 읽은 섹터 ④ 읽기에 쓴 ms ⑤ 쓰기 완료 수 ⑥ 합쳐진 쓰기 ⑦ 쓴 섹터 ⑧ 쓰기에 쓴 ms ⑨ 진행 중인 I/O ⑩ I/O 하는 데 쓴 ms ⑪ 가중 ms 입니다(그 뒤는 0). '
         '값은 부팅 뒤로 계속 늘어나는 누적값이라, **두 장의 차이**를 써야 그 10초 동안의 숫자가 나옵니다. 섹터는 512바이트입니다. 답은 소수점 아래를 버린 정수로 씁니다.\n\n')

b = SetBuilder(1029, 'iostat 숫자를 직접 계산해 보기: /proc/diskstats 두 장으로 r/s·wkB/s·await·%util·aqu-sz 구하기',
               'iostat -x 가 보여 주는 숫자는 /proc/diskstats 의 누적 카운터를 두 번 읽어 차이를 낸 값입니다. 10초 간격으로 뜬 두 장으로 그 계산을 awk 로 직접 해 보고, 바쁜 디스크와 느린 디스크를 가립니다. 샌드박스에는 iostat 이 없고 실제 디스크 값은 환경마다 달라서 떠 둔 파일을 씁니다.',
               'linux', '스토리지', 21, 0, '📈',
               [{"title": "Linux 커널 문서: I/O statistics fields", "url": "https://www.kernel.org/doc/html/latest/admin-guide/iostats.html"}, {"title": "iostat(1)", "url": "https://man7.org/linux/man-pages/man1/iostat.1.html"}], 1029)
b.use_case = 'iostat 이 없는 서버에서 디스크가 병목인지 볼 때, /proc/diskstats 로 초당 요청 수·처리량·대기 시간·사용률을 직접 구할 수 있어요.'

# 1
b.nt('초당 읽기·쓰기 횟수(r/s·w/s)',
     INTRO + '`sda` 의 초당 읽기 완료 수(r/s)를 첫 줄에, 초당 쓰기 완료 수(w/s)를 둘째 줄에 `/tmp/sda_iops.txt` 로 쓰세요.',
     '같은 디스크 줄에서 ①(넷째 칸)과 ⑤(여덟째 칸)의 차이를 간격 10초로 나눕니다. awk 로 두 파일을 함께 읽으려면 NR==FNR 일 때 첫 파일 값을 배열에 담아 두면 됩니다.',
     f"grep -w sda {D}/diskstats.0 {D}/diskstats.1\nawk 'NR==FNR {{r[$3]=$4; w[$3]=$8; next}} $3==\"sda\" {{print int(($4-r[$3])/10); print int(($8-w[$3])/10)}}' {D}/diskstats.0 {D}/diskstats.1 > /tmp/sda_iops.txt\ncat /tmp/sda_iops.txt\n\n# r/s + w/s 가 그 디스크의 IOPS 다. HDD 는 수백 IOPS 가 한계라 이 정도면 꽉 찬 편이다",
     S,
     [chk('r/s 가 맞다', near('sed -n 1p /tmp/sda_iops.txt 2>/dev/null | tr -d " "', 2, 'sda')),
      chk('w/s 가 맞다', near('sed -n 2p /tmp/sda_iops.txt 2>/dev/null | tr -d " "', 3, 'sda'))])

# 2
b.nt('초당 쓰기량(wkB/s)',
     INTRO + '`sda` 가 1초에 쓴 양을 KB(1024바이트) 단위로 구해 숫자만 `/tmp/sda_wkb.txt` 에 쓰세요.',
     '⑦(열째 칸) 쓴 섹터 수의 차이에 512 를 곱하면 바이트, 1024 로 나누면 KB 입니다. 그리고 10초로 나눕니다.',
     f"awk 'NR==FNR {{s[$3]=$10; next}} $3==\"sda\" {{print int(($10-s[$3])*512/1024/10)}}' {D}/diskstats.0 {D}/diskstats.1 > /tmp/sda_wkb.txt\ncat /tmp/sda_wkb.txt\n\n# 섹터 수 / 2 = KB. 처리량(kB/s)과 IOPS 를 함께 보면 요청 하나의 평균 크기(wareq-sz)도 나온다",
     S,
     [chk('wkB/s 가 맞다', near('tr -d " \\n" < /tmp/sda_wkb.txt 2>/dev/null', 4, 'sda'))])

# 3
b.nt('요청 하나가 걸린 시간(r_await·w_await)',
     INTRO + '`sda` 에서 읽기 요청 하나가 평균 몇 ms 걸렸는지(r_await)를 첫 줄에, 쓰기 요청 하나(w_await)를 둘째 줄에 `/tmp/sda_await.txt` 로 쓰세요. 여기서는 시간으로 나누지 않습니다.',
     '④ 읽기에 쓴 ms 의 차이를 ① 읽기 완료 수의 차이로 나눕니다. 쓰기는 ⑧ 을 ⑤ 로 나눕니다. 이 시간은 큐에서 기다린 시간까지 포함합니다.',
     f"awk 'NR==FNR {{r[$3]=$4; rm[$3]=$7; w[$3]=$8; wm[$3]=$11; next}} $3==\"sda\" {{print int(($7-rm[$3])/($4-r[$3])); print int(($11-wm[$3])/($8-w[$3]))}}' {D}/diskstats.0 {D}/diskstats.1 > /tmp/sda_await.txt\ncat /tmp/sda_await.txt\n\n# await 는 디스크가 처리한 시간 + 큐에서 기다린 시간이다. HDD 에서 수십 ms 면 이미 줄이 길게 서 있다는 뜻이다",
     S,
     [chk('r_await 가 맞다', near('sed -n 1p /tmp/sda_await.txt 2>/dev/null | tr -d " "', 5, 'sda')),
      chk('w_await 가 맞다', near('sed -n 2p /tmp/sda_await.txt 2>/dev/null | tr -d " "', 6, 'sda'))])

# 4
b.nt('사용률(%util)과 큐 길이(aqu-sz)로 디스크 가리기',
     INTRO + '세 디스크 각각의 %util(10초 가운데 I/O 가 하나라도 진행 중이던 시간의 비율)과 aqu-sz(평균으로 몇 개의 요청이 동시에 걸려 있었나)를 구해, `이름 %util aqu-sz` 형식으로 한 줄에 하나씩 `/tmp/util.txt` 에 쓰세요.',
     '%util 은 ⑩ I/O 하는 데 쓴 ms 의 차이를 10000ms 로 나눠 100 을 곱합니다. aqu-sz 는 ⑪ 가중 ms 의 차이를 10000ms 로 나눕니다.',
     f"awk 'NR==FNR {{t[$3]=$13; q[$3]=$14; next}} {{print $3, int(($13-t[$3])/10000*100), int(($14-q[$3])/10000)}}' {D}/diskstats.0 {D}/diskstats.1 > /tmp/util.txt\ncat /tmp/util.txt\n\n# nvme0n1 도 %util 이 100 에 가깝지만 await·aqu-sz 를 보면 여유가 있다. 요청을 동시에 여러 개 처리하는 NVMe·RAID 에서는 %util 100 이 포화를 뜻하지 않는다. sda 는 %util 도 높고 큐도 길어 진짜 병목이다",
     S,
     [chk('세 디스크의 %util 이 맞다', ' && '.join('(' + near(f'awk \'$1=="{d}"{{print $2}}\' /tmp/util.txt 2>/dev/null', 7, d) + ')' for d in ['sda', 'sdb', 'nvme0n1'])),
      chk('세 디스크의 aqu-sz 가 맞다', ' && '.join('(' + near(f'awk \'$1=="{d}"{{print $3}}\' /tmp/util.txt 2>/dev/null', 8, d) + ')' for d in ['sda', 'sdb', 'nvme0n1']))])

b.choice('%util 이 100 에 가까운 NVMe',
         'iostat 에서 NVMe 디스크의 %util 이 99.9 인데 r_await 는 0.2ms, aqu-sz 는 15 입니다. 어떻게 보는 게 맞을까요?',
         '%util 이 무엇을 재는지 떠올려 보세요. 동시에 몇 개를 처리하는지는 재지 않습니다.',
         ['요청이 끊임없이 있었다는 뜻일 뿐, 지연이 낮으니 아직 포화라고 단정할 수 없다', '디스크가 한계에 닿았으니 바로 교체해야 한다', '%util 이 100 이면 큐가 생겨 지연이 반드시 높다', 'NVMe 는 %util 을 재지 못해 값이 틀렸다'], 0,
         '%util 은 I/O 가 하나라도 진행 중이던 시간의 비율입니다. 요청을 하나씩 처리하는 HDD 에서는 100% 가 곧 포화지만, 큐가 여럿이고 동시에 많은 요청을 처리하는 NVMe·RAID 에서는 100% 여도 더 받을 여유가 있을 수 있습니다. 지연(await)과 큐 길이, 요구 IOPS 를 함께 봐야 합니다.')

b.fill('요청 하나의 평균 읽기 시간',
       'r_await(ms) 를 /proc/diskstats 두 장의 차이로 구하는 식입니다. 빈칸을 고르세요.',
       '읽기에 쓴 시간을 읽기 횟수로 나눕니다.',
       'r_await = Δ({0}) / Δ({1})',
       ['읽기에 쓴 ms', '읽기 완료 수', 'I/O 하는 데 쓴 ms', '읽은 섹터'], [0, 1],
       '읽기에 쓴 ms(④)의 차이를 읽기 완료 수(①)의 차이로 나누면 요청 하나의 평균 시간입니다. I/O 하는 데 쓴 ms(⑩)는 %util 계산에, 섹터는 처리량 계산에 씁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 이름 다음 칸이 ① 이다. 두 파일의 sda 줄을 위아래로 놓고 본다
grep -hw sda /srv/io/diskstats.0 /srv/io/diskstats.1

# ① 읽기 완료 수와 ⑤ 쓰기 완료 수의 차이를 10초로 나눈다
echo $(( (6361146 - 6360808) / 10 ))
echo $(( (7917750 - 7916101) / 10 ))

cat > /tmp/sda_iops.txt <<'EOF'
33
164
EOF

# r/s + w/s 가 그 디스크의 IOPS 다. HDD 는 수백 IOPS 가 한계라 이 정도면 꽉 찬 편이다''',
    2: EX + '''# 이름 다음 칸이 ① 이다. 두 파일의 sda 줄을 위아래로 놓고 본다
grep -hw sda /srv/io/diskstats.0 /srv/io/diskstats.1

# ⑦ 쓴 섹터의 차이 × 512 바이트 ÷ 1024 ÷ 10초
echo $(( (36869916 - 36843532) * 512 / 1024 / 10 ))

echo 1319 > /tmp/sda_wkb.txt

# 섹터 수 / 2 = KB. 처리량(kB/s)과 IOPS 를 함께 보면 요청 하나의 평균 크기(wareq-sz)도 나온다''',
    3: EX + '''# 이름 다음 칸이 ① 이다. 두 파일의 sda 줄을 위아래로 놓고 본다
grep -hw sda /srv/io/diskstats.0 /srv/io/diskstats.1

# 읽기: ④ 의 차이 ÷ ① 의 차이, 쓰기: ⑧ 의 차이 ÷ ⑤ 의 차이
echo $(( (6453724 - 6446288) / (6361146 - 6360808) ))
echo $(( (7441139 - 7385073) / (7917750 - 7916101) ))

cat > /tmp/sda_await.txt <<'EOF'
22
34
EOF

# await 는 디스크가 처리한 시간 + 큐에서 기다린 시간이다. HDD 에서 수십 ms 면 이미 줄이 길게 서 있다는 뜻이다''',
    4: EX + '''# 세 디스크의 두 표본을 위아래로 놓고 본다. 뒤쪽의 0 앞 두 칸이 ⑩ I/O 하는 데 쓴 ms, ⑪ 가중 ms 다
for d in sda sdb nvme0n1; do grep -hw $d /srv/io/diskstats.0 /srv/io/diskstats.1; done

# sda 를 예로: %util = ⑩ 의 차이 ÷ 10000 × 100, aqu-sz = ⑪ 의 차이 ÷ 10000
echo $(( (3395159 - 3385318) * 100 / 10000 ))
echo $(( (13894863 - 13831361) / 10000 ))

# 나머지 두 디스크도 같은 식으로 계산해 적는다
cat > /tmp/util.txt <<'EOF'
sda 98 6
sdb 1 0
nvme0n1 99 1
EOF

# nvme0n1 도 %util 이 100 에 가깝지만 await·aqu-sz 를 보면 여유가 있다. 요청을 동시에 여러 개 처리하는 NVMe·RAID 에서는 %util 100 이 포화를 뜻하지 않는다. sda 는 %util 도 높고 큐도 길어 진짜 병목이다''',
})

if __name__ == '__main__':
    preview(b)
