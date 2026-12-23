import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1030: 스토리지 단원 21 실습 — 복제·이레이저 코딩 용량 비교 623 바로 뒤, Ceph 운영 퀴즈 393 앞에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 공개 기준(실습 문항 29%)까지 스토리지 실습이 모자란다.
# 샌드박스 linux 에는 Ceph 가 없어 운영 출력(무작위 값)을 주고 awk 로 용량 계획 계산을 한다.
# 비교한 세트: 594(ceph -s·df 읽기), 1016(내려간 호스트·size/min_size·nearfull OSD·장애 도메인·멈춘 PG 찾기), 623(복제·EC 사용 가능 용량).
# 새 각도: 상태 판정이 아니라 "앞으로" 의 계산. 살아 있는 OSD 로 PG 수 정하기, 호스트 하나가 죽어도 남은 곳에 다시 담을 수 있나,
#   증가 추세로 nearfull 까지 남은 날, 평균보다 많이 찬 OSD 고르기.

D = "/srv/ceph"
PREP = f"rm -rf {D} /tmp/*.txt /var/tmp/.lab_answer; mkdir -p {D}"
SEED = "awk -v s=$(( $(od -An -N2 -tu2 /dev/urandom) )) "

# 1: osd tree. 호스트 h 개, 호스트마다 OSD 4개, 그중 몇 개는 down 이거나 out(REWEIGHT 0)
S1 = PREP + "; " + SEED + r"""'BEGIN{srand(s); h=3+int(rand()*6); id=0; up=0;
 print "ID   CLASS  WEIGHT    TYPE NAME          STATUS  REWEIGHT  PRI-AFF" > "/srv/ceph/osd_tree.txt";
 printf "-1         %8.5f  root default\n", h*4*3.63869 >> "/srv/ceph/osd_tree.txt";
 for (i=1;i<=h;i++){ printf "-%d         %8.5f      host ceph%02d\n", i+1, 4*3.63869, i >> "/srv/ceph/osd_tree.txt";
   for (k=0;k<4;k++){ r=rand(); st="up"; rw="1.00000"; if (r<0.12) st="down"; else if (r<0.22) rw="0"; if (st=="up" && rw!="0") up++;
     printf " %2d    hdd   3.63869          osd.%-2d          %4s   %7s  1.00000\n", id, id, st, rw >> "/srv/ceph/osd_tree.txt"; id++ } }
 if (up==0) up=1; t=up*100/3; p=1; while (p<t) p*=2; print up > "/var/tmp/.lab_answer"; print p >> "/var/tmp/.lab_answer" }'"""

# 2: 호스트별 크기·사용량(TiB). 한 호스트를 잃으면 그 데이터를 남은 호스트에 다시 복제한다
S2 = PREP + "; " + SEED + r"""'BEGIN{srand(s); h=4+int(rand()*4); T=0; U=0; M=0;
 print "HOST     SIZE_TiB  RAW_USE_TiB" > "/srv/ceph/hosts.txt";
 for (i=1;i<=h;i++){ sz=(2+int(rand()*3))*14.55; u=sz*(0.45+rand()*0.30); T+=sz; U+=u; if (sz>M) M=sz;
   printf "ceph%02d  %8.2f  %8.2f\n", i, sz, u >> "/srv/ceph/hosts.txt" }
 close("/srv/ceph/hosts.txt"); }'
awk 'NR>1{T+=$2; U+=$3; if ($2>M) M=$2} END{r=U/(T-M)*100; print int(r) > "/var/tmp/.lab_answer"; print (r<=85?"yes":"no") >> "/var/tmp/.lab_answer"}' /srv/ceph/hosts.txt"""

# 3: 8일 동안 매일 같은 시각의 RAW USED(TiB)와 전체 크기
S3 = PREP + "; " + SEED + r"""'BEGIN{srand(s); T=(200+int(rand()*200))*1.0; u=T*(0.55+rand()*0.15); g=T*(0.004+rand()*0.006);
 print "# TOTAL_TiB " T > "/srv/ceph/usage_daily.txt";
 for (d=1;d<=8;d++){ printf "2026-11-%02d  %.2f\n", 20+d, u >> "/srv/ceph/usage_daily.txt"; u+=g*(0.7+rand()*0.6) } }'
awk '/^# TOTAL_TiB/{T=$3; next} {n++; if (n==1) f=$2; l=$2} END{g=(l-f)/(n-1); print int((T*0.85-l)/g) > "/var/tmp/.lab_answer"}' /srv/ceph/usage_daily.txt"""

# 4: OSD 별 사용률. 평균보다 10%p 넘게 찬 OSD 가 하나 이상 있게 만든다
S4 = PREP + "; " + SEED + r"""'BEGIN{srand(s); n=12+int(rand()*12); hot1=int(rand()*n); hot2=int(rand()*n);
 print "ID  CLASS  WEIGHT   REWEIGHT  SIZE     %USE   VAR   PGS  STATUS" > "/srv/ceph/osd_df.txt";
 for (i=0;i<n;i++){ p=55+rand()*10; if (i==hot1) p=78+rand()*6; if (i==hot2 && hot2!=hot1) p=74+rand()*4;
   printf "%2d  hdd    3.63869  1.00000   3.6 TiB  %5.2f  %4.2f  %3d  up\n", i, p, 1.00, 90+int(rand()*30) >> "/srv/ceph/osd_df.txt" } }'
awk 'NR>1{u[$1]=$7; s+=$7; n++} END{a=s/n; for (i in u) if (u[i]>a+10) print i}' /srv/ceph/osd_df.txt | sort -n > /var/tmp/.lab_answer"""

b = SetBuilder(1030, 'Ceph 용량 계획 손계산: 살아 있는 OSD 로 PG 수 정하기, 호스트 하나를 잃어도 담을 수 있나, nearfull 까지 남은 날, 많이 찬 OSD 고르기',
               'Ceph 운영 출력(osd tree·호스트별 사용량·날마다의 사용량·osd df)을 awk 로 계산해 앞으로를 판단합니다. 경고가 뜬 뒤가 아니라 뜨기 전에 증설과 재배치를 정하는 계산입니다. 샌드박스에는 Ceph 가 없어 떠 둔 출력을 씁니다.',
               'linux', '스토리지', 21, 0, '📐',
               [{"title": "Ceph: Placement Groups", "url": "https://docs.ceph.com/en/latest/rados/operations/placement-groups/"}, {"title": "Ceph: 저장 공간 확인(ceph df, osd df)", "url": "https://docs.ceph.com/en/latest/rados/operations/monitoring/"}, {"title": "Ceph: OSD full·nearfull 비율", "url": "https://docs.ceph.com/en/latest/rados/configuration/mon-config-ref/"}], 1030)
b.use_case = 'Ceph 증설 시점을 정하거나 호스트 점검 전에, 남은 공간·남은 날짜·PG 수·치우친 OSD 를 직접 계산해 미리 대비할 수 있어요.'

# 1
b.nt('살아 있는 OSD 로 PG 수 정하기',
     f'새 복제 풀(size 3) 하나에 이 클러스터를 모두 쓰려 합니다. `{D}/osd_tree.txt` 는 `ceph osd tree` 출력입니다. PG 수는 "OSD 하나당 PG 100개" 를 목표로 **(데이터를 받을 수 있는 OSD 수 × 100) ÷ size** 를 구한 뒤, 그 이상인 **가장 작은 2의 거듭제곱**으로 정합니다. 데이터를 받을 수 있는 OSD 는 STATUS 가 up 이고 REWEIGHT 가 0 이 아닌 것입니다.\n\n첫 줄에 데이터를 받을 수 있는 OSD 수, 둘째 줄에 정한 PG 수를 `/tmp/pg.txt` 에 쓰세요.',
     'osd. 로 시작하는 줄에서 STATUS 와 REWEIGHT 칸을 골라 세세요. 2의 거듭제곱은 1 에서 시작해 목표 이상이 될 때까지 2 를 곱하면 됩니다.',
     f"cat {D}/osd_tree.txt\nawk '$4 ~ /^osd\\./ && $5 == \"up\" && $6 != \"0\" {{n++}} END{{t=n*100/3; p=1; while (p<t) p*=2; print n; print p}}' {D}/osd_tree.txt > /tmp/pg.txt\ncat /tmp/pg.txt\n\n# down 이나 out(REWEIGHT 0) 인 OSD 는 PG 를 받지 않는다. 요즘 Ceph 는 pg_autoscaler 가 이 계산을 대신하지만, 너무 적으면 데이터가 고르게 퍼지지 않고 너무 많으면 OSD 메모리·CPU 를 더 쓴다",
     S1,
     [chk('데이터를 받을 수 있는 OSD 수가 맞다', '[ "$(sed -n 1p /tmp/pg.txt 2>/dev/null | tr -d " ")" = "$(sed -n 1p /var/tmp/.lab_answer)" ]'),
      chk('PG 수가 맞다', '[ "$(sed -n 2p /tmp/pg.txt 2>/dev/null | tr -d " ")" = "$(sed -n 2p /var/tmp/.lab_answer)" ]')])

# 2
b.nt('호스트 하나를 잃어도 담을 수 있나',
     f'장애 도메인이 host 인 3복제 클러스터입니다. 호스트 하나가 통째로 죽으면 그 호스트에 있던 복제본을 남은 호스트에 다시 만듭니다. `{D}/hosts.txt` 는 호스트별 원시 크기와 원시 사용량(TiB)입니다.\n\n**가장 큰 호스트**가 죽었다고 할 때, 지금의 원시 사용량 전체가 남은 호스트 크기 합에서 차지할 비율(%)을 구해 소수점 아래를 버린 정수를 첫 줄에, 그 비율이 nearfull 기준인 85% 이하이면 `yes`, 넘으면 `no` 를 둘째 줄에 `/tmp/headroom.txt` 로 쓰세요.',
     '원시 사용량 합 ÷ (전체 크기 합 − 가장 큰 호스트 크기) × 100 입니다. awk 로 합과 최댓값을 한 번에 구할 수 있습니다.',
     f"cat {D}/hosts.txt\nawk 'NR>1 {{T+=$2; U+=$3; if ($2>M) M=$2}} END{{r=U/(T-M)*100; print int(r); print (r<=85 ? \"yes\" : \"no\")}}' {D}/hosts.txt > /tmp/headroom.txt\ncat /tmp/headroom.txt\n\n# 이 값이 nearfull 을 넘으면 호스트 하나가 죽는 순간 복구가 클러스터를 가득 채운다. 호스트 크기가 들쭉날쭉하면 가장 큰 호스트가 기준이 되므로, 고르게 맞추는 것이 좋다",
     S2,
     [chk('비율이 맞다', '[ "$(sed -n 1p /tmp/headroom.txt 2>/dev/null | tr -d " ")" = "$(sed -n 1p /var/tmp/.lab_answer)" ]'),
      chk('판단이 맞다', '[ "$(sed -n 2p /tmp/headroom.txt 2>/dev/null | tr -d " ")" = "$(sed -n 2p /var/tmp/.lab_answer)" ]')])

# 3
b.nt('nearfull 까지 남은 날',
     f'`{D}/usage_daily.txt` 는 8일 동안 매일 같은 시각에 본 클러스터 원시 사용량(TiB)이고, 첫 줄에 전체 원시 크기가 있습니다. 첫날부터 마지막 날까지의 **하루 평균 증가량**으로 계속 늘어난다고 할 때, 마지막 날부터 며칠 뒤에 nearfull(전체의 85%)에 닿는지 구해 소수점 아래를 버린 정수만 `/tmp/days.txt` 에 쓰세요.',
     '첫날과 마지막 날 값의 차이를 그 사이 날 수(8일치면 7일)로 나누면 하루 증가량입니다. nearfull 까지 남은 양을 그 증가량으로 나누세요.',
     f"cat {D}/usage_daily.txt\nawk '/^# TOTAL_TiB/ {{T=$3; next}} {{n++; if (n==1) f=$2; l=$2}} END{{g=(l-f)/(n-1); print int((T*0.85-l)/g)}}' {D}/usage_daily.txt > /tmp/days.txt\ncat /tmp/days.txt\n\n# 증설 장비가 도착하고 데이터가 재배치되는 데 걸리는 시간보다 이 값이 짧으면 이미 늦다. 디스크를 넣은 뒤 재배치(backfill)에도 여유 공간이 필요하다",
     S3,
     [chk('남은 날이 맞다', '[ "$(tr -d " \\n" < /tmp/days.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_answer)" ]')])

# 4
b.nt('평균보다 많이 찬 OSD 고르기',
     f'`{D}/osd_df.txt` 는 `ceph osd df` 출력입니다. 클러스터 전체는 여유가 있는데 OSD 몇 개만 유난히 차 있으면, 그 OSD 가 먼저 nearfull 이 되어 경고와 쓰기 제한이 걸립니다. 모든 OSD 의 `%USE` 평균을 구하고, **평균보다 10%p 넘게** 찬 OSD 의 ID 를 작은 수부터 한 줄에 하나씩 `/tmp/hot_osds.txt` 에 쓰세요.',
     '첫 번째 줄(머리글)을 빼고 %USE 칸의 평균을 먼저 구한 뒤, 같은 파일을 다시 읽거나 배열에 담아 두고 비교하세요.',
     f"cat {D}/osd_df.txt\nawk 'NR>1 {{u[$1]=$7; s+=$7; n++}} END{{a=s/n; for (i in u) if (u[i] > a+10) print i}}' {D}/osd_df.txt | sort -n > /tmp/hot_osds.txt\ncat /tmp/hot_osds.txt\n\n# 이런 OSD 는 ceph osd reweight(또는 balancer 모듈)로 PG 를 조금 덜어 낸다. 클러스터 전체 사용률만 보면 놓치는 문제다",
     S4,
     [chk('많이 찬 OSD 를 모두, 그것만 적었다', '[ -s /tmp/hot_osds.txt ] && [ "$(tr -d " " < /tmp/hot_osds.txt | grep -v "^$")" = "$(cat /var/tmp/.lab_answer)" ]')])

b.choice('클러스터 사용률 60% 인데 쓰기가 막힐 때',
         '`ceph df` 의 전체 사용률은 60% 인데 한 OSD 가 full_ratio(95%)에 닿았습니다. 무슨 일이 생길까요?',
         'Ceph 는 데이터를 OSD 단위로 나눠 둡니다.',
         ['전체 여유와 상관없이 클러스터 쓰기가 막힌다', '전체 사용률이 60% 라 쓰기는 계속된다', '그 OSD 만 자동으로 out 되고 쓰기는 계속된다', '남은 OSD 로 바로 분산되어 곧 풀린다'], 0,
         'Ceph 는 OSD 하나라도 full 에 닿으면 클러스터를 full 로 보고 쓰기를 막습니다. 그래서 전체 사용률보다 가장 많이 찬 OSD 가 먼저 한계를 정합니다. ceph df 의 MAX AVAIL 이 전체 여유보다 작게 나오는 이유이기도 합니다. 치우침은 reweight 나 balancer 로 미리 고릅니다.')

b.fill('PG 수 계산',
       'OSD 30개, size 3 인 풀 하나에 OSD 당 PG 100개를 목표로 PG 수를 정합니다. 빈칸을 고르세요.',
       '(OSD 수 × 100) ÷ size 를 구한 뒤 그 이상인 가장 작은 2의 거듭제곱입니다.',
       '30 × 100 ÷ 3 = {0} → pg_num = {1}',
       ['1000', '1024', '512', '3000'], [0, 1],
       '30 × 100 ÷ 3 = 1000 이고, 그 이상인 가장 작은 2의 거듭제곱은 1024 입니다. PG 수가 2의 거듭제곱이 아니면 PG 마다 담기는 데이터 양이 고르지 않게 나뉩니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# STATUS 가 up 이고 REWEIGHT 가 0 이 아닌 OSD 를 센다
cat /srv/ceph/osd_tree.txt
grep 'osd[.]' /srv/ceph/osd_tree.txt | grep -c ' up  *[01][.]'

# 23 × 100 ÷ 3 = 766. 그 이상인 가장 작은 2의 거듭제곱은 512 다음인 1024 다
echo $((23 * 100 / 3))
cat > /tmp/pg.txt <<'EOF'
23
1024
EOF

# down 이나 out(REWEIGHT 0) 인 OSD 는 PG 를 받지 않는다. 요즘 Ceph 는 pg_autoscaler 가 이 계산을 대신하지만, 너무 적으면 데이터가 고르게 퍼지지 않고 너무 많으면 OSD 메모리·CPU 를 더 쓴다''',
    2: EX + '''cat /srv/ceph/hosts.txt

# 사용량의 합 ÷ (크기의 합 - 가장 큰 호스트) × 100
awk 'BEGIN {print (39.32 + 30.37 + 17.01 + 13.22 + 15.27 + 33.99) / (58.2 * 3 + 29.1 * 3 - 58.2) * 100}'

# 소수점 아래를 버리고, 85 이하면 yes 다
cat > /tmp/headroom.txt <<'EOF'
73
yes
EOF

# 이 값이 nearfull 을 넘으면 호스트 하나가 죽는 순간 복구가 클러스터를 가득 채운다. 호스트 크기가 들쭉날쭉하면 가장 큰 호스트가 기준이 되므로, 고르게 맞추는 것이 좋다''',
    3: EX + '''cat /srv/ceph/usage_daily.txt

# 하루 증가량 = (마지막 날 - 첫날) ÷ 7
awk 'BEGIN {print (235.32 - 223.28) / 7}'

# 남은 양(전체의 85% - 마지막 날) ÷ 하루 증가량
awk 'BEGIN {print (380 * 0.85 - 235.32) / 1.72}'

echo 50 > /tmp/days.txt

# 증설 장비가 도착하고 데이터가 재배치되는 데 걸리는 시간보다 이 값이 짧으면 이미 늦다. 디스크를 넣은 뒤 재배치(backfill)에도 여유 공간이 필요하다''',
    4: EX + '''# %USE 의 평균을 구한다. SIZE 가 3.6 TiB 처럼 두 칸이라 %USE 는 일곱째 칸이다
sed 1d /srv/ceph/osd_df.txt | awk '{s += $7} END {print s / NR}'

# %USE 가 큰 순서로 보고, 평균 + 10 을 넘는 OSD 의 번호를 적는다
sed 1d /srv/ceph/osd_df.txt | sort -k7 -rn | head

printf '%s\\n' 6 12 > /tmp/hot_osds.txt

# 이런 OSD 는 ceph osd reweight(또는 balancer 모듈)로 PG 를 조금 덜어 낸다. 클러스터 전체 사용률만 보면 놓치는 문제다''',
})

if __name__ == '__main__':
    preview(b)
