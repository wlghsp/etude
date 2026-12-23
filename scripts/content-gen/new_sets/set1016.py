import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1016: 스토리지 단원 21 쉬운 실습 — 퀴즈 393(Ceph 운영) 뒤, 실습 594(Ceph 상태 읽기) 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 스토리지 분야 실습 비율이 가장 낮다(17%). 번호 1000~1059 는 실습 비중 보강 세트용.
# 샌드박스 linux: Ceph 는 없다. ceph 명령의 출력(osd tree·pool ls detail·osd df·crush rule dump·pg ls)을 읽는 방식이다.
#   값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 594(ceph -s 의 health·up/in·degraded 비율·정상 PG 수·풀 사용량·nearfull 기준), 623(복제·EC 용량 계산).
# 새 각도(393 의 내용): 호스트 하나가 통째로 내려간 것 찾기, size·min_size 가 위험한 풀, nearfull 을 넘은 OSD,
#   장애 도메인이 osd 인 규칙을 쓰는 풀, degraded 와 달리 I/O 가 멈춘(active 가 아닌) PG.

C = "/srv/ceph"
PREP = f"rm -rf {C} /tmp/*.txt /var/tmp/.lab_answer; mkdir -p {C}"

def same_lines(f):
    return '[ -s /var/tmp/.lab_answer ] && [ "$(tr -s " \\t" "\\n" < ' + f + ' | grep . | sort | tr "\\n" " ")" = "$(grep . /var/tmp/.lab_answer | sort | tr "\\n" " ")" ]'

# 1: ceph osd tree. 호스트 4대에 OSD 3개씩. 한 호스트는 OSD 가 모두 down, 다른 호스트에 down 이 하나 있다
TREE = PREP + "; awk '" + r'''
BEGIN{ srand(); h=int(rand()*4)+1; do { o=int(rand()*4)+1 } while(o==h); od=int(rand()*3);
  f="/srv/ceph/osd-tree.txt";
  printf "ID   CLASS  WEIGHT    TYPE NAME          STATUS  REWEIGHT  PRI-AFF\n -1         43.66406  root default\n" > f;
  for(i=1;i<=4;i++){ printf "%3d         10.91602      host stor0%d\n", -1-2*i, i > f;
    for(j=0;j<3;j++){ id=(i-1)*3+j; st=(i==h || (i==o && j==od))? "down" : "up"; rw=(i==o && j==od)? "0" : "1.00000";
      printf "%3d    hdd   3.63869          osd.%-2d        %-6s  %-8s  1.00000\n", id, id, st, rw > f } }
  print "stor0" h > "/var/tmp/.lab_answer" }' '''

# 2: ceph osd pool ls detail. size·min_size 가 무작위
POOLS = PREP + "; awk '" + r'''
BEGIN{ srand(); split("rbd volumes images backups cephfs_data cephfs_metadata", n, " "); ans=""; k=int(rand()*6)+1;
  f="/srv/ceph/pool-ls-detail.txt";
  for(i=1;i<=6;i++){ r=rand(); s=3; m=2; if(r<0.12){ s=2; m=1 } else if(r<0.2){ s=3; m=1 } else if(r<0.27){ s=2; m=2 }
    if(i==k && s==3 && m==2){ s=2; m=1 }
    printf "pool %d '\''%s'\'' replicated size %d min_size %d crush_rule 0 object_hash rjenkins pg_num 128 pgp_num 128 autoscale_mode on last_change %d flags hashpspool stripe_width 0 application %s\n\n", i, n[i], s, m, 100+int(rand()*900), (n[i] ~ /cephfs/)? "cephfs" : "rbd" > f;
    if(s<3 || m<2) ans=ans n[i] "\n" }
  printf "%s", ans > "/var/tmp/.lab_answer" }' '''

# 3: ceph osd df 와 nearfull 기준
DF = PREP + "; awk '" + r'''
BEGIN{ srand(); nf=(rand()<0.5)? 0.85 : 0.80; a=int(rand()*12); ans="";
  printf "full_ratio 0.95\nbackfillfull_ratio 0.9\nnearfull_ratio %s\n", nf > "/srv/ceph/osd-dump-ratio.txt";
  f="/srv/ceph/osd-df.txt";
  printf "ID  CLASS  WEIGHT   REWEIGHT  SIZE     RAW USE  DATA     OMAP     META     AVAIL    %%USE   VAR   PGS  STATUS\n" > f;
  for(i=0;i<12;i++){ u=55+rand()*24; if(i==a) u=nf*100+1+rand()*4; if(i!=a && rand()<0.15) u=nf*100+0.5+rand()*5;
    printf "%2d    hdd  3.63869   1.00000  3.6 TiB  %.1f TiB  %.1f TiB  1.2 GiB  4.5 GiB  %.1f TiB  %5.2f  %.2f  %3d      up\n", i, 3.6*u/100, 3.6*u/100-0.01, 3.6*(100-u)/100, u, u/68, 80+int(rand()*30) > f;
    if(sprintf("%.2f", u)+0 >= nf*100) ans=ans "osd." i "\n" }
  printf "%s", ans > "/var/tmp/.lab_answer" }' '''

# 4: crush rule dump 와 풀이 쓰는 규칙
RULES = """[
    {
        "rule_id": 0,
        "rule_name": "replicated_rule",
        "type": 1,
        "steps": [
            { "op": "take", "item": -1, "item_name": "default" },
            { "op": "chooseleaf_firstn", "num": 0, "type": "host" },
            { "op": "emit" }
        ]
    },
    {
        "rule_id": 1,
        "rule_name": "fast_osd",
        "type": 1,
        "steps": [
            { "op": "take", "item": -1, "item_name": "default" },
            { "op": "chooseleaf_firstn", "num": 0, "type": "osd" },
            { "op": "emit" }
        ]
    },
    {
        "rule_id": 2,
        "rule_name": "ssd_host",
        "type": 1,
        "steps": [
            { "op": "take", "item": -12, "item_name": "default~ssd" },
            { "op": "chooseleaf_firstn", "num": 0, "type": "host" },
            { "op": "emit" }
        ]
    }
]
"""

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

CRUSH = PREP + "; " + put(f"{C}/crush-rule-dump.json", RULES) + "; awk '" + r'''
BEGIN{ srand(); split("rbd volumes images backups metrics", n, " "); ans=""; k=int(rand()*5)+1;
  f="/srv/ceph/pool-ls-detail.txt";
  for(i=1;i<=5;i++){ r=int(rand()*3); if(i==k) r=1;
    printf "pool %d '\''%s'\'' replicated size 3 min_size 2 crush_rule %d object_hash rjenkins pg_num 64 pgp_num 64 autoscale_mode on flags hashpspool stripe_width 0 application rbd\n\n", i, n[i], r > f;
    if(r==1) ans=ans n[i] "\n" }
  printf "%s", ans > "/var/tmp/.lab_answer" }' '''

# 5: ceph pg ls 일부. active 가 아닌 PG 는 I/O 가 멈춘다
PGS = PREP + "; awk '" + r'''
BEGIN{ srand(); split("active+clean active+clean active+clean active+undersized+degraded active+recovering+degraded active+remapped+backfilling peering down incomplete active+clean+scrubbing undersized+degraded+peered active+clean+scrubbing+deep", S, " ");
  f="/srv/ceph/pg-ls.txt"; ans="";
  printf "%-8s %-8s %-38s %-12s %-12s\n", "PG", "OBJECTS", "STATE", "UP", "ACTING" > f;
  for(i=0;i<12;i++){ pg=sprintf("2.%x", i*3+int(rand()*3)); st=S[int(rand()*12)+1]; if(i==3) st="peering"; if(i==8) st="undersized+degraded+peered";
    a=int(rand()*12); do { b=int(rand()*12) } while(b==a); do { c=int(rand()*12) } while(c==a || c==b);
    if(st ~ /peered/) printf "%-8s %-8d %-38s [%d]p%d  [%d]p%d\n", pg, 900+int(rand()*400), st, a, a, a, a > f;
    else if(st ~ /undersized/) printf "%-8s %-8d %-38s [%d,%d]p%d  [%d,%d]p%d\n", pg, 900+int(rand()*400), st, a, b, a, a, b, a > f;
    else printf "%-8s %-8d %-38s [%d,%d,%d]p%d  [%d,%d,%d]p%d\n", pg, 900+int(rand()*400), st, a, b, c, a, a, b, c, a > f;
    if(st !~ /(^|\+)active(\+|$)/) ans=ans pg "\n" }
  printf "%s", ans > "/var/tmp/.lab_answer" }' '''

b = SetBuilder(1016, 'Ceph 운영 출력 읽기: 통째로 내려간 호스트, 위험한 size·min_size, nearfull 을 넘은 OSD, osd 단위 장애 도메인, I/O 가 멈춘 PG',
               '앞 퀴즈에서 본 OSD 상태·풀의 size 와 min_size·장애 도메인·PG 상태를 ceph 명령의 출력으로 직접 읽어 봅니다. 이 실습 환경에는 Ceph 가 없어서 실제 출력과 같은 꼴의 파일을 읽습니다.',
               'linux', '스토리지', 21, 0, '🐙',
               [{"title": "Ceph 운영: OSD 와 PG 상태", "url": "https://docs.ceph.com/en/latest/rados/operations/monitoring-osd-pg/"}, {"title": "Ceph 풀", "url": "https://docs.ceph.com/en/latest/rados/operations/pools/"}], 1016)
b.use_case = 'Ceph 경고가 떴을 때 원인 호스트와 OSD 를 찾고, 데이터를 잃을 위험이 있는 풀 설정을 미리 찾고, 어떤 PG 때문에 VM 디스크가 멈췄는지 볼 때 써요.'

# 1
b.nt('통째로 내려간 호스트 찾기',
     f'`ceph osd tree` 출력이 `{C}/osd-tree.txt` 에 있습니다. OSD 가 하나도 빠짐없이 모두 down 인 호스트가 하나 있습니다(전원이나 네트워크 문제일 가능성이 큽니다). 그 호스트 이름을 `/tmp/host.txt` 에 쓰세요.',
     'host 줄 아래에 그 호스트의 osd 줄이 이어집니다. 다른 호스트에도 down 인 OSD 가 하나 있을 수 있으니 호스트 단위로 세어 보세요.',
     f"cat {C}/osd-tree.txt\nawk '$NF ~ /^stor/ && $(NF-1)==\"host\" {{h=$NF}} /osd\\./ {{t[h]++; if($0 ~ / down /) d[h]++}} END {{for(x in t) if(t[x]==d[x]) print x}}' {C}/osd-tree.txt > /tmp/host.txt\ncat /tmp/host.txt\n\n# 한 호스트의 OSD 가 모두 내려가면 디스크보다 그 서버(전원·네트워크·커널)를 먼저 본다. 금방 돌아올 것 같으면 ceph osd set noout 으로 데이터 이동을 막는다",
     TREE,
     [chk('/tmp/host.txt 를 썼다', '[ -s /tmp/host.txt ]'),
      chk('모든 OSD 가 내려간 호스트다', same_lines('/tmp/host.txt'))])

# 2
b.nt('데이터를 잃을 위험이 있는 풀',
     f'`ceph osd pool ls detail` 출력이 `{C}/pool-ls-detail.txt` 에 있습니다. 운영 기준은 "복제 3개(size 3), 최소 2개가 살아 있어야 쓰기(min_size 2)"입니다. 이 기준보다 약한(size 가 3 미만이거나 min_size 가 2 미만인) 풀, 즉 디스크를 잃었을 때 데이터를 잃거나 쓰기가 멈출 위험이 큰 풀 이름을 한 줄에 하나씩 `/tmp/risky.txt` 에 쓰세요.',
     '풀 줄마다 size 와 min_size 값이 있습니다. 풀 이름은 작은따옴표 안에 있습니다.',
     f"cat {C}/pool-ls-detail.txt\nawk '/^pool/ {{for(i=1;i<=NF;i++){{if($i==\"size\") s=$(i+1); if($i==\"min_size\") m=$(i+1)}} if(s<3 || m<2) {{gsub(\"\\047\",\"\",$3); print $3}}}}' {C}/pool-ls-detail.txt > /tmp/risky.txt\ncat /tmp/risky.txt\n\n# min_size 1 이면 복제 하나만 남아도 쓰기를 받는다. 그 하나마저 잃으면 그 사이에 쓴 데이터는 어디에도 없다. ceph osd pool set 이름 size 3 / min_size 2 로 고친다",
     POOLS,
     [chk('/tmp/risky.txt 를 썼다', '[ -s /tmp/risky.txt ]'),
      chk('기준보다 약한 풀을 모두, 그것만 골랐다', same_lines('/tmp/risky.txt'))])

# 3
b.nt('nearfull 을 넘은 OSD',
     f'HEALTH_WARN 에 OSD_NEARFULL 이 떴습니다. 클러스터의 기준 비율은 `{C}/osd-dump-ratio.txt`(`ceph osd dump | grep ratio`), OSD 별 사용률은 `{C}/osd-df.txt`(`ceph osd df`)에 있습니다. nearfull 기준 이상으로 찬 OSD 를 `osd.번호` 꼴로 한 줄에 하나씩 `/tmp/nearfull.txt` 에 쓰세요.',
     '기준은 0~1 사이 비율이고 %USE 는 백분율입니다. 단위를 맞춰 비교하세요.',
     f"cat {C}/osd-dump-ratio.txt\nnf=$(awk '/^nearfull_ratio/ {{print $2*100}}' {C}/osd-dump-ratio.txt)\nawk -v nf=$nf 'NR>1 && $(NF-3)+0 >= nf {{print \"osd.\" $1}}' {C}/osd-df.txt > /tmp/nearfull.txt\ncat /tmp/nearfull.txt\n\n# nearfull 은 경고일 뿐이지만 full(0.95)에 닿으면 쓰기가 멈춘다. 한 OSD 만 차면 ceph osd reweight 로 데이터를 덜 받게 하거나 balancer 를 켜고, 전체가 차면 디스크를 더한다",
     DF,
     [chk('/tmp/nearfull.txt 를 썼다', '[ -s /tmp/nearfull.txt ]'),
      chk('기준 이상인 OSD 를 모두, 그것만 골랐다', same_lines('/tmp/nearfull.txt'))])

# 4
b.nt('호스트 하나에 복제가 몰릴 수 있는 풀',
     f'풀마다 쓰는 CRUSH 규칙 번호가 `{C}/pool-ls-detail.txt` 의 crush_rule 에, 규칙 내용은 `{C}/crush-rule-dump.json`(`ceph osd crush rule dump`)에 있습니다. 복제본을 호스트가 아니라 OSD 단위로만 나눠서, 서버 한 대가 죽으면 복제 셋이 함께 사라질 수 있는 풀 이름을 한 줄에 하나씩 `/tmp/osd_domain.txt` 에 쓰세요.',
     '규칙의 chooseleaf 단계에 있는 type 이 장애 도메인입니다. 그 규칙의 rule_id 를 쓰는 풀을 찾으세요.',
     f"grep -E 'rule_id|rule_name|chooseleaf' {C}/crush-rule-dump.json\nid=$(awk '/rule_id/ {{gsub(\",\",\"\"); r=$2}} /chooseleaf/ && /\"type\": \"osd\"/ {{print r}}' {C}/crush-rule-dump.json)\nawk -v id=$id '/^pool/ {{for(i=1;i<=NF;i++) if($i==\"crush_rule\" && $(i+1)==id) {{gsub(\"\\047\",\"\",$3); print $3}}}}' {C}/pool-ls-detail.txt > /tmp/osd_domain.txt\ncat /tmp/osd_domain.txt\n\n# 장애 도메인이 osd 면 같은 서버의 디스크 셋에 복제가 모두 놓일 수 있다. 서버가 여러 대면 host 규칙으로 바꾼다(ceph osd pool set 이름 crush_rule replicated_rule). 바꾸면 데이터가 크게 움직인다",
     CRUSH,
     [chk('/tmp/osd_domain.txt 를 썼다', '[ -s /tmp/osd_domain.txt ]'),
      chk('그 규칙을 쓰는 풀을 모두, 그것만 골랐다', same_lines('/tmp/osd_domain.txt'))])

# 5
b.nt('I/O 가 멈춘 PG 찾기',
     f'VM 몇 대의 디스크 쓰기가 멈췄습니다. `ceph pg ls` 출력 일부가 `{C}/pg-ls.txt` 에 있습니다. 복제가 모자라도(degraded) 읽기·쓰기는 되는 PG 가 있는 반면, 아예 I/O 를 받지 못하는 PG 가 있습니다. I/O 를 받지 못하는 PG 의 번호를 한 줄에 하나씩 `/tmp/inactive.txt` 에 쓰세요.',
     'PG 가 요청을 처리하려면 STATE 에 active 가 있어야 합니다. degraded·recovering·backfilling 은 active 와 함께 나타날 수 있습니다.',
     f"cat {C}/pg-ls.txt\nawk 'NR>1 && $3 !~ /(^|\\+)active(\\+|$)/ {{print $1}}' {C}/pg-ls.txt > /tmp/inactive.txt\ncat /tmp/inactive.txt\n\n# peering·down·incomplete·peered(min_size 보다 복제가 적음)는 active 가 아니라 I/O 가 멈춘다. ceph pg 번호 query 로 어느 OSD 를 기다리는지 본다",
     PGS,
     [chk('/tmp/inactive.txt 를 썼다', '[ -s /tmp/inactive.txt ]'),
      chk('I/O 를 받지 못하는 PG 를 모두, 그것만 골랐다', same_lines('/tmp/inactive.txt'))])

b.choice('min_size 1 의 위험',
         '풀이 size 2, min_size 1 입니다. OSD 하나가 죽은 동안 쓰기가 계속 들어오다가, 남은 OSD 마저 죽었습니다. 어떻게 될까요?',
         '그동안 쓴 데이터의 복제가 몇 개였는지 생각해 보세요.',
         ['그동안 쓴 데이터는 복제가 하나뿐이라 잃을 수 있다', '먼저 죽은 OSD 가 돌아오면 모두 복구된다', 'min_size 1 이라 쓰기가 멈춰 있었으므로 잃는 것이 없다', 'MON 이 복제본을 따로 보관해 두었다'], 0,
         'min_size 1 이면 복제가 하나만 남아도 쓰기를 받습니다. 그 사이에 쓴 데이터는 남은 OSD 에만 있으므로, 그 OSD 까지 죽으면 먼저 죽은 OSD 가 돌아와도 최신 데이터가 없습니다. 그래서 운영 풀은 size 3, min_size 2 를 씁니다.')

b.order('고장 난 OSD 디스크 바꾸기',
        'OSD 하나의 디스크가 고장 나 바꾸려 합니다. 알맞은 순서로 카드를 놓으세요.',
        '데이터가 다른 OSD 로 다 옮겨진 것을 확인한 뒤에 지웁니다.',
        ['ceph osd purge 로 그 OSD 를 클러스터에서 지운다', 'ceph osd out 으로 그 OSD 의 데이터를 다른 곳으로 옮기게 한다', '새 디스크를 끼우고 OSD 를 다시 만든다', 'ceph -s 로 모든 PG 가 active+clean 이 될 때까지 기다린다'], [1, 3, 0, 2],
        'out 으로 데이터를 다른 OSD 로 옮기게 하고, 모든 PG 가 active+clean 이 되어 복제가 다 채워진 것을 확인합니다. 그다음 purge 로 OSD 를 지우고, 새 디스크로 OSD 를 다시 만들면 데이터가 다시 고르게 나뉩니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# host 줄 아래의 osd 가 모두 down 인 호스트를 찾는다
grep -E 'host|osd[.]' /srv/ceph/osd-tree.txt

echo stor01 > /tmp/host.txt

# 한 호스트의 OSD 가 모두 내려가면 디스크보다 그 서버(전원·네트워크·커널)를 먼저 본다. 금방 돌아올 것 같으면 ceph osd set noout 으로 데이터 이동을 막는다''',
    2: EX + '''# 풀마다 size 와 min_size 만 본다
grep -o "'.*' replicated size [0-9] min_size [0-9]" /srv/ceph/pool-ls-detail.txt

# size 가 3 보다 작거나 min_size 가 2 보다 작은 풀을 적는다
printf '%s\\n' rbd volumes backups > /tmp/risky.txt

# min_size 1 이면 복제 하나만 남아도 쓰기를 받는다. 그 하나마저 잃으면 그 사이에 쓴 데이터는 어디에도 없다. ceph osd pool set 이름 size 3 / min_size 2 로 고친다''',
    3: EX + '''# nearfull_ratio 를 본다. 0.85 라면 85% 다
cat /srv/ceph/osd-dump-ratio.txt

# %USE 가 그 비율 이상인 OSD 를 찾는다
cat /srv/ceph/osd-df.txt

printf '%s\\n' osd.0 osd.1 osd.7 osd.11 > /tmp/nearfull.txt

# nearfull 은 경고일 뿐이지만 full(0.95)에 닿으면 쓰기가 멈춘다. 한 OSD 만 차면 ceph osd reweight 로 데이터를 덜 받게 하거나 balancer 를 켜고, 전체가 차면 디스크를 더한다''',
    4: EX + '''# 규칙마다 chooseleaf 의 type 을 본다. osd 인 규칙의 rule_id 를 찾는다
grep -E 'rule_id|chooseleaf' /srv/ceph/crush-rule-dump.json

# 그 규칙(1번)을 쓰는 풀을 찾는다
grep 'crush_rule 1 ' /srv/ceph/pool-ls-detail.txt

printf '%s\\n' rbd volumes backups > /tmp/osd_domain.txt

# 장애 도메인이 osd 면 같은 서버의 디스크 셋에 복제가 모두 놓일 수 있다. 서버가 여러 대면 host 규칙으로 바꾼다(ceph osd pool set 이름 crush_rule replicated_rule). 바꾸면 데이터가 크게 움직인다''',
    5: EX + '''# STATE 에 active 가 있는 줄을 빼고 본다. -w 는 낱말이 통째로 맞는 것만 찾는다
grep -vw active /srv/ceph/pg-ls.txt

printf '%s\\n' 2.8 2.b 2.11 2.1a > /tmp/inactive.txt

# peering·down·incomplete·peered(min_size 보다 복제가 적음)는 active 가 아니라 I/O 가 멈춘다. ceph pg 번호 query 로 어느 OSD 를 기다리는지 본다''',
})

if __name__ == '__main__':
    preview(b)
