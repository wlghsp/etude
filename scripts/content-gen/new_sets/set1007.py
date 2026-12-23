import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1007: 미들웨어 단원 24(사내 장애 사례) 쉬운 실습 — 퀴즈 69(연쇄 장애 읽기)·73(장애 복구 절차: Galera 와 Kafka) 뒤에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 미들웨어 분야는 실습 비율 19%이고, 단원 24 는 퀴즈 둘뿐 실습이 없었다. 번호 1000~1019 는 실습 비중 보강 세트용.
# 샌드박스 linux: Galera·Kafka 는 없다. 현장에서 모은 파일(grastate.dat, SHOW STATUS 결과, mysqld 오류 로그, kafka-topics --describe 결과,
#   서비스 로그)을 읽는 방식이다(미들웨어 실습 89·113·115 와 같은 방식). 값은 실행마다 awk 로 무작위로 만든다.
# 비교한 세트: 89:8(ISR 이 모자란 파티션 찾기), 113(Elasticsearch 상황집), 115(동시성 상황집), 69·73(퀴즈).
# 새 각도(73 의 복구 절차를 손으로): 전체 정지 뒤 먼저 띄울 노드 고르기(seqno·safe_to_bootstrap), Primary 에서 떨어진 노드,
#   다시 붙은 노드가 IST 인지 SST 인지, 리더 없는 파티션, 되살아난 브로커가 아직 ISR 에 못 들어간 파티션, 여러 서비스 로그에서 처음 난 오류(69).
# 정답은 setup 이 /var/tmp/.lab_answer 에 남긴다. 학습자가 root 라 읽을 수 있지만 위협 모델(사내 구성원) 안이다.

L = "/srv/incident"
PREP = f"rm -rf {L} /tmp/*.txt /var/tmp/.lab_answer; mkdir -p {L}"

def same(f):
    return '[ -s /var/tmp/.lab_answer ] && [ "$(tr -s " \\t\\n" " " < ' + f + ' | sed "s/^ //; s/ $//")" = "$(tr -s " \\t\\n" " " < /var/tmp/.lab_answer | sed "s/^ //; s/ $//")" ]'

def same_sorted(f):
    return '[ -s /var/tmp/.lab_answer ] && [ "$(tr -s " \\t\\n" "\\n" < ' + f + ' | grep . | sort | tr "\\n" " ")" = "$(tr -s " \\t\\n" "\\n" < /var/tmp/.lab_answer | grep . | sort | tr "\\n" " ")" ]'

def awk(prog):
    return PREP + "; awk '" + prog + "'"

# 1: 세 노드의 grastate.dat. 모두 safe_to_bootstrap 0, seqno 가 가장 큰 노드가 답이다(서로 다르게)
S1 = awk(r'''BEGIN{srand(); base=int(rand()*90000)+10000; split("db1 db2 db3",n," "); w=int(rand()*3)+1;
  for(i=1;i<=3;i++){ s=(i==w)? base+int(rand()*50)+60 : base+int(rand()*50); d="/srv/incident/" n[i]; system("mkdir -p " d);
    printf "# GALERA saved state\nversion: 2.1\nuuid:    6b7e1a52-0f3c-11ef-9a1b-2b3c4d5e6f70\nseqno:   %d\nsafe_to_bootstrap: 0\n", s > d "/grastate.dat" }
  print n[w] > "/var/tmp/.lab_answer" }''')

# 2: 세 노드의 SHOW GLOBAL STATUS LIKE 'wsrep_%' 일부. 하나만 non-Primary
S2 = awk(r'''BEGIN{srand(); split("db1 db2 db3",n," "); w=int(rand()*3)+1;
  for(i=1;i<=3;i++){ f="/srv/incident/" n[i] ".status";
    if(i==w){ cs="non-Primary"; sz=1; st="Initialized"; rd="OFF" } else { cs="Primary"; sz=2; st="Synced"; rd="ON" }
    printf "Variable_name\tValue\nwsrep_cluster_size\t%d\nwsrep_cluster_status\t%s\nwsrep_connected\tON\nwsrep_local_state_comment\t%s\nwsrep_ready\t%s\n", sz, cs, st, rd > f }
  print n[w] > "/var/tmp/.lab_answer" }''')

# 3: 다시 붙은 노드의 오류 로그. 무작위로 IST 또는 SST 로 따라잡았다
S3 = awk(r'''BEGIN{srand(); ist=int(rand()*2); f="/srv/incident/db3.err"; t="2026-12-04  9:1";
  printf "%s0:02 0 [Note] WSREP: Shifting OPEN -> PRIMARY (TO: 120345)\n", t > f;
  printf "%s0:02 0 [Note] WSREP: State transfer required:\n", t > f;
  printf "%s0:02 0 [Note] WSREP:  Group state: 6b7e1a52-0f3c-11ef-9a1b-2b3c4d5e6f70:120345\n", t > f;
  printf "%s0:02 0 [Note] WSREP:  Local state: 6b7e1a52-0f3c-11ef-9a1b-2b3c4d5e6f70:%d\n", t, (ist? 120101 : -1) > f;
  if(ist){ printf "%s0:03 0 [Note] WSREP: IST receiver addr using tcp://10.0.3.13:4568\n", t > f;
           printf "%s0:05 0 [Note] WSREP: Receiving IST: 244 writesets, seqnos 120102-120345\n", t > f;
           printf "%s0:07 0 [Note] WSREP: IST received: 6b7e1a52-0f3c-11ef-9a1b-2b3c4d5e6f70:120345\n", t > f }
  else { printf "%s0:03 0 [Note] WSREP: Running: '"'"'wsrep_sst_mariabackup --role '"'"'joiner'"'"' --address '"'"'10.0.3.13'"'"'\n", t > f;
         printf "%s3:41 0 [Note] WSREP: SST received: 6b7e1a52-0f3c-11ef-9a1b-2b3c4d5e6f70:120345\n", t > f }
  e=(ist? "0:08" : "3:42");
  printf "%s%s 0 [Note] WSREP: Shifting JOINER -> JOINED (TO: 120345)\n", t, e > f;
  printf "%s%s 0 [Note] WSREP: Shifting JOINED -> SYNCED (TO: 120345)\n", t, e > f;
  print (ist? "IST" : "SST") > "/var/tmp/.lab_answer" }''')

# 4: 브로커 둘이 내려간 뒤의 describe. 복제본이 모두 내려간 브로커에만 있던 파티션은 Leader: none
S4 = awk(r'''BEGIN{srand(); split("orders payments audit",tp," "); d1=int(rand()*2)+2; d2=d1+1; n=0;
  for(t=1;t<=3;t++) for(p=0;p<4;p++){ r1=int(rand()*4)+1; r2=r1%4+1;
    isr=""; if(r1!=d1 && r1!=d2) isr=r1; if(r2!=d1 && r2!=d2) isr=(isr=="")? r2 : isr "," r2;
    ld=(isr=="")? "none" : substr(isr,1,1);
    printf "Topic: %s\tPartition: %d\tLeader: %s\tReplicas: %d,%d\tIsr: %s\n", tp[t], p, ld, r1, r2, (isr==""? "" : isr) > "/srv/incident/describe.txt";
    if(isr==""){ n++; ans=ans tp[t] ":" p "\n" } }
  if(n==0) ans="NONE\n"; printf "%s", ans > "/var/tmp/.lab_answer" }''')

# 5: 브로커 2 를 되살려 ISR 은 모두 돌아왔다. 선호 리더(Replicas 첫 번째)가 2 인데 리더가 아직 다른 브로커인 파티션이 있다
S5 = awk(r'''BEGIN{srand(); split("orders payments",tp," "); n=0;
  for(t=1;t<=2;t++) for(p=0;p<6;p++){ a=(p+t)%3+1; b=a%3+1; c=b%3+1; rep=a "," b "," c;
    ld=a; if(a==2 && rand()<0.6) ld=b;
    printf "Topic: %s\tPartition: %d\tLeader: %d\tReplicas: %s\tIsr: %s\n", tp[t], p, ld, rep, ld "," (ld==a? b "," c : (ld==b? a "," c : a "," b)) > "/srv/incident/after.txt";
    if(a==2 && ld!=2){ n++; ans=ans tp[t] ":" p "\n" } }
  if(n==0) ans="NONE\n"; printf "%s", ans > "/var/tmp/.lab_answer" }''')

# 6: 서비스 셋의 로그. 장애가 번진 순서와 달리 파일마다 따로 쌓였다. 가장 먼저 난 ERROR 의 서비스가 답이다
S6 = awk(r'''BEGIN{srand(); split("gateway order-api payment-db",sv," "); first=int(rand()*3)+1; t0=36000+int(rand()*600);
  for(i=1;i<=3;i++){ f="/srv/incident/" sv[i] ".log"; e=(i==first)? t0 : t0+30+int(rand()*120);
    for(s=t0-300; s<t0+400; s+=37+int(rand()*20)){ if(s>=e && !done[i]){ ts=e; done[i]=1; lv="ERROR" } else { ts=s; lv=(s>e)? "ERROR" : "INFO" }
      printf "2026-12-04T%02d:%02d:%02d+09:00 %s %s %s\n", int(ts/3600), int(ts/60)%60, ts%60, lv, sv[i], (lv=="ERROR")? "request failed" : "ok" > f } }
  print sv[first] > "/var/tmp/.lab_answer" }''')

b = SetBuilder(1007, '장애 기록 읽고 복구 판단하기: 먼저 띄울 Galera 노드, Primary 에서 떨어진 노드, IST 와 SST, 리더 없는 파티션, ISR 복귀 확인, 처음 난 오류',
               '앞 퀴즈에서 본 Galera·Kafka 장애 복구 절차를 현장에서 모은 파일로 직접 판단해 봅니다. 전체 정지 뒤 어느 노드를 먼저 띄울지, 어떤 노드가 클러스터에서 떨어졌는지, 다시 붙을 때 어떻게 따라잡았는지, 어떤 파티션이 멈췄고 아직 덜 복구됐는지, 여러 서비스 로그 중 어디서 먼저 오류가 났는지 찾습니다.',
               'linux', '메시지 큐', 151, 0, '🚒',
               [{"title": "Galera 클러스터 재시작", "url": "https://galeracluster.com/library/training/tutorials/restarting-cluster.html"}, {"title": "Kafka 운영 문서", "url": "https://kafka.apache.org/documentation/#operations"}], 1007)
b.use_case = 'DB 클러스터가 전부 내려간 뒤 다시 올리거나, Kafka 브로커를 되살린 뒤 복구가 끝났는지 확인하거나, 장애 원인 서비스를 찾을 때 써요.'

# 1
b.nt('전체 정지 뒤 먼저 띄울 노드',
     f'전산실 전원 작업 때문에 Galera 노드 셋(db1·db2·db3)을 거의 동시에 내렸습니다. 각 노드의 상태 파일이 `{L}/<노드>/grastate.dat` 에 있습니다. 셋 다 `safe_to_bootstrap: 0` 입니다. 데이터를 잃지 않으려면 어느 노드로 클러스터를 새로 시작(bootstrap)해야 하는지 노드 이름을 `/tmp/bootstrap.txt` 에 쓰세요.',
     'seqno 는 그 노드가 마지막으로 반영한 쓰기 번호입니다. 가장 많이 반영한 노드로 시작해야 다른 노드가 그 노드를 따라갑니다.',
     f"grep -H seqno {L}/*/grastate.dat\ngrep -H seqno {L}/*/grastate.dat | sort -t: -k3 -n | tail -1 | cut -d/ -f4 > /tmp/bootstrap.txt\ncat /tmp/bootstrap.txt\n\n# 고른 노드의 safe_to_bootstrap 을 1 로 바꾸고 galera_new_cluster 로 띄운 뒤 나머지를 차례로 붙인다. seqno 가 -1 이면 mysqld --wsrep-recover 로 먼저 알아낸다",
     S1,
     [chk('/tmp/bootstrap.txt 에 노드 이름을 썼다', 'grep -Eq "^db[123]$" /tmp/bootstrap.txt'),
      chk('가장 앞선 노드를 골랐다', same('/tmp/bootstrap.txt'))])

# 2
b.nt('Primary 에서 떨어진 노드',
     f'세 노드의 `SHOW GLOBAL STATUS LIKE \'wsrep_%\'` 결과가 `{L}/<노드>.status` 에 있습니다. 쓰기를 받을 수 없는, 클러스터의 Primary 구성에서 떨어진 노드 이름을 `/tmp/nonprimary.txt` 에 쓰세요.',
     'wsrep_cluster_status 가 무엇인지 보세요. 같이 보이는 cluster_size·ready 값도 이유를 알려 줍니다.',
     f"grep -H cluster_status {L}/*.status\ngrep -l 'cluster_status.*non-Primary' {L}/*.status | xargs -n1 basename | sed 's/\\.status$//' > /tmp/nonprimary.txt\ncat /tmp/nonprimary.txt\n\n# non-Primary 노드는 쿼럼을 잃어 읽기·쓰기를 거부한다(wsrep_ready OFF). 네트워크가 돌아오면 저절로 다시 붙는지 먼저 본다",
     S2,
     [chk('/tmp/nonprimary.txt 에 노드 이름을 썼다', 'grep -Eq "^db[123]$" /tmp/nonprimary.txt'),
      chk('Primary 에서 떨어진 노드를 골랐다', same('/tmp/nonprimary.txt'))])

# 3
b.nt('다시 붙은 노드가 따라잡은 방법',
     f'잠깐 내려갔던 db3 가 다시 클러스터에 붙었습니다. `{L}/db3.err` 를 보고 db3 가 빠진 쓰기만 받아 따라잡았는지(IST), 데이터 전체를 다시 받았는지(SST) 골라 `IST` 나 `SST` 를 `/tmp/transfer.txt` 에 쓰세요.',
     'State transfer required 다음 줄들에 어떤 전송이 시작되고 끝났는지 나옵니다. 걸린 시간도 단서입니다.',
     f"grep -E 'State transfer|Local state|IST|SST' {L}/db3.err\ngrep -qE 'IST received' {L}/db3.err && echo IST > /tmp/transfer.txt || echo SST > /tmp/transfer.txt\ncat /tmp/transfer.txt\n\n# 빠진 쓰기가 다른 노드의 gcache 에 남아 있으면 IST(빠르다), 없거나 로컬 상태가 -1 이면 SST(전체 복사, 오래 걸리고 donor 에 부하)",
     S3,
     [chk('/tmp/transfer.txt 에 IST 나 SST 를 썼다', 'grep -Eqx "[[:space:]]*(IST|SST)[[:space:]]*" /tmp/transfer.txt'),
      chk('따라잡은 방법이 맞다', same('/tmp/transfer.txt'))])

# 4
b.nt('리더 없는 파티션 찾기',
     f'Kafka 브로커 둘이 내려간 뒤의 `kafka-topics --describe` 결과가 `{L}/describe.txt` 에 있습니다. 리더가 없어 읽기·쓰기가 멈춘 파티션을 `토픽:파티션` 꼴로 한 줄에 하나씩 `/tmp/offline.txt` 에 쓰세요. 하나도 없으면 `NONE` 을 쓰세요.',
     '리더가 없는 파티션은 Leader 칸이 숫자가 아닙니다. awk 로 칸을 골라 토픽과 파티션 번호를 이어 쓰세요.',
     f"grep -v 'Leader: [0-9]' {L}/describe.txt\nawk '$6==\"none\" {{print $2\":\"$4}}' {L}/describe.txt > /tmp/offline.txt\n[ -s /tmp/offline.txt ] || echo NONE > /tmp/offline.txt\ncat /tmp/offline.txt\n\n# 복제본이 모두 내려간 브로커에만 있던 파티션이다. 그 브로커를 살리는 것이 먼저이고, unclean 리더 선출은 데이터를 잃을 수 있어 마지막 수단이다",
     S4,
     [chk('/tmp/offline.txt 를 썼다', '[ -s /tmp/offline.txt ]'),
      chk('리더 없는 파티션을 모두 골랐다', same_sorted('/tmp/offline.txt'))])

# 5
b.nt('되살린 브로커로 돌아오지 않은 리더',
     f'내려갔던 브로커 2 를 되살렸고 ISR 은 모두 돌아왔습니다. 그런데 브로커 2 는 리더를 거의 맡지 않아 다른 브로커에 부하가 몰립니다. `{L}/after.txt` 의 describe 결과에서, 선호 리더(Replicas 의 첫 번째)가 2 인데 리더가 아직 다른 브로커인 파티션을 `토픽:파티션` 꼴로 한 줄에 하나씩 `/tmp/notpreferred.txt` 에 쓰세요. 없으면 `NONE` 입니다.',
     'Replicas 칸의 첫 번호와 Leader 칸을 비교하세요. awk 의 split 으로 Replicas 를 쉼표로 나눌 수 있습니다.',
     f"cat {L}/after.txt\nawk '{{split($8,r,\",\")}} r[1]==2 && $6!=2 {{print $2\":\"$4}}' {L}/after.txt > /tmp/notpreferred.txt\n[ -s /tmp/notpreferred.txt ] || echo NONE > /tmp/notpreferred.txt\ncat /tmp/notpreferred.txt\n\n# 브로커가 돌아와도 리더는 저절로 옮겨지지 않을 수 있다. auto.leader.rebalance.enable 이나 kafka-leader-election --election-type preferred 로 선호 리더에게 되돌린다",
     S5,
     [chk('/tmp/notpreferred.txt 를 썼다', '[ -s /tmp/notpreferred.txt ]'),
      chk('선호 리더로 돌아오지 않은 파티션을 모두 골랐다', same_sorted('/tmp/notpreferred.txt'))])

# 6
b.nt('어디서 먼저 오류가 났나',
     f'장애 동안 세 서비스(gateway·order-api·payment-db)가 모두 오류를 냈습니다. 로그는 `{L}/<서비스>.log` 에 따로 있습니다. 가장 먼저 ERROR 를 낸 서비스 이름을 `/tmp/first.txt` 에 쓰세요. 증상은 앞단에서 보이지만 원인은 뒤에 있을 수 있습니다.',
     '각 파일에서 첫 ERROR 줄만 뽑아 한데 모은 뒤 시각으로 정렬하세요. 시각이 맨 앞에 같은 형식으로 있어 문자열 정렬로 됩니다.',
     f"for f in {L}/*.log; do grep -m1 ERROR $f; done\nfor f in {L}/*.log; do grep -m1 ERROR $f; done | sort | head -1 | awk '{{print $3}}' > /tmp/first.txt\ncat /tmp/first.txt\n\n# 여러 로그를 시각으로 합쳐 보면(sort -m 이나 시각 정렬) 오류가 번진 순서가 보인다. 서버 시계가 맞아야(NTP) 이 방법이 통한다",
     S6,
     [chk('/tmp/first.txt 에 서비스 이름을 썼다', 'grep -Eq "^(gateway|order-api|payment-db)$" /tmp/first.txt'),
      chk('가장 먼저 오류가 난 서비스를 골랐다', same('/tmp/first.txt'))])

b.choice('safe_to_bootstrap 이 1 인 노드',
         'Galera 노드를 정상 종료 순서대로 모두 내렸습니다. 마지막으로 내린 노드의 grastate.dat 에 `safe_to_bootstrap: 1` 이 있습니다. 다시 올릴 때는?',
         '마지막까지 살아 있던 노드가 가장 최신입니다.',
         ['그 노드로 galera_new_cluster 를 실행하고, 나머지를 붙인다', '아무 노드나 먼저 띄운다', '세 노드를 동시에 띄운다', 'seqno 가 가장 작은 노드로 시작한다'], 0,
         '정상 종료 때는 마지막 노드에 safe_to_bootstrap: 1 이 남습니다. 그 노드로 새 클러스터를 시작하면 나머지가 IST 나 SST 로 따라옵니다. 거의 동시에 내려 모두 0 이면 seqno 가 가장 큰 노드를 고르고, 정전처럼 갑자기 멈춰 seqno 가 -1 이면 mysqld --wsrep-recover 로 먼저 알아냅니다.')

b.fill('ISR 이 모자란 파티션만 보기',
       'Kafka 에서 ISR 이 복제 수보다 적은 파티션만 보려고 합니다. 빈칸을 고르세요.',
       '복제가 덜 된 파티션을 뜻하는 옵션입니다.',
       'kafka-topics.sh --bootstrap-server kafka:9092 --describe {0}',
       ['--under-replicated-partitions', '--unavailable-partitions', '--topics-with-overrides', '--exclude-internal'], [0],
       '`--under-replicated-partitions` 는 ISR 이 모자란 파티션만, `--unavailable-partitions` 는 리더가 없는 파티션만 보여 줍니다. 브로커를 되살린 뒤 앞의 것이 비어야 복구가 끝난 것입니다.')

b.order('Galera 를 모두 내린 뒤 다시 올리는 순서',
        'Galera 노드 셋을 모두 내렸다가 다시 올립니다. 데이터를 잃지 않는 순서로 카드를 놓으세요.',
        '새 클러스터는 한 노드로만 시작합니다.',
        ['그 노드에서 galera_new_cluster 로 새 클러스터를 시작한다', '나머지 노드를 하나씩 평소처럼 띄운다', '각 노드의 grastate.dat 에서 seqno 를 비교해 가장 앞선 노드를 고른다', 'wsrep_cluster_size 가 3 이고 모두 Synced 인지 확인한다'], [2, 0, 1, 3],
        '가장 앞선 노드를 고르고(필요하면 safe_to_bootstrap 을 1 로), 그 노드 하나로 새 클러스터를 시작한 뒤 나머지를 붙이고, 크기와 상태로 확인합니다. 두 노드에서 새 클러스터를 시작하면 클러스터가 둘로 갈라집니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# seqno 가 가장 큰 노드가 마지막 쓰기까지 갖고 있다. 다른 노드로 시작하면 그 차이만큼 잃는다
grep -H seqno /srv/incident/*/grastate.dat

echo 'db3' > /tmp/bootstrap.txt

# 고른 노드의 safe_to_bootstrap 을 1 로 바꾸고 galera_new_cluster 로 띄운 뒤 나머지를 차례로 붙인다. seqno 가 -1 이면 mysqld --wsrep-recover 로 먼저 알아낸다''',
    2: EX + '''# non-Primary 라고 나온 노드를 찾는다
grep -H cluster_status /srv/incident/*.status

echo 'db1' > /tmp/nonprimary.txt

# non-Primary 노드는 쿼럼을 잃어 읽기·쓰기를 거부한다(wsrep_ready OFF). 네트워크가 돌아오면 저절로 다시 붙는지 먼저 본다''',
    3: EX + '''# "IST received" 나 "SST received" 라고 적힌 줄을 찾는다
grep -E 'IST|SST' /srv/incident/db3.err

echo 'SST' > /tmp/transfer.txt

# 빠진 쓰기가 다른 노드의 gcache 에 남아 있으면 IST(빠르다), 없거나 로컬 상태가 -1 이면 SST(전체 복사, 오래 걸리고 donor 에 부하)''',
    4: EX + '''# Leader 가 none 인 줄이 리더 없는 파티션이다. 하나도 안 나오면 NONE 이다
grep 'Leader: none' /srv/incident/describe.txt

cat > /tmp/offline.txt <<'EOF'
audit:0
audit:2
EOF

# 복제본이 모두 내려간 브로커에만 있던 파티션이다. 그 브로커를 살리는 것이 먼저이고, unclean 리더 선출은 데이터를 잃을 수 있어 마지막 수단이다''',
    5: EX + '''# Replicas 가 2 로 시작하는 줄만 본다. 그 가운데 Leader 가 2 가 아닌 것이 답이다(없으면 NONE)
grep 'Replicas: 2' /srv/incident/after.txt

cat > /tmp/notpreferred.txt <<'EOF'
orders:0
payments:2
payments:5
EOF

# 브로커가 돌아와도 리더는 저절로 옮겨지지 않을 수 있다. auto.leader.rebalance.enable 이나 kafka-leader-election --election-type preferred 로 선호 리더에게 되돌린다''',
    6: EX + '''# 로그마다 처음 나온 ERROR 한 줄씩 본다. 시각이 가장 이른 서비스를 고른다
for f in /srv/incident/*.log; do grep -m1 ERROR $f; done

echo 'gateway' > /tmp/first.txt

# 여러 로그를 시각으로 합쳐 보면(sort -m 이나 시각 정렬) 오류가 번진 순서가 보인다. 서버 시계가 맞아야(NTP) 이 방법이 통한다''',
})

if __name__ == '__main__':
    preview(b)
