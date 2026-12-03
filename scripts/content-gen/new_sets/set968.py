import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 968: Redis Sentinel 장애 조치 실습 (단원 31 "Redis", 401 Sentinel·Cluster 퀴즈 뒤).
# DB 2차 빈틈 B(docs/research/db_book_backlog_2026-12-03.md "2차"). 401 은 퀴즈뿐이고 세트 원본에 sentinel 실습이 없다(검색 0건).
# 비교한 세트: 564(REPLICAOF 로 수동 승격), 400(복제 퀴즈), 401(quorum·과반수 개념 퀴즈), 794(복제 끊김).
# 샌드박스(etude-linux, Redis 6.0.16)에서 확인: 같은 redis-server 를 --sentinel 로 띄우면 Sentinel 이 된다. 한 컨테이너에서 주인 6379, 복제본 6380,
#   Sentinel 26379·26380·26381 을 띄워 down-after 1초로 주인을 내리면 약 2.5초 뒤 6380 이 주인이 된다.
# 새 각도:
#  1 Sentinel 세 개를 설정 파일로 띄우고 서로를 찾았는지(CKQUORUM) 확인
#  2 점검 전에 SENTINEL FAILOVER 로 미리 넘기기: 옛 주인은 살아 있는 채로 새 주인의 복제본이 된다
#  3 앱은 주인 주소를 고정하지 말고 Sentinel 에게 묻는다. Sentinel 하나가 죽어도 다른 Sentinel 에게 묻는 스크립트
#  4 Sentinel 셋 중 둘이 죽은 채로 주인이 죽으면 장애 조치가 안 된다(판단은 quorum, 실행 허가는 과반수). 죽은 Sentinel 을 살려 장애 조치를 끝낸다
# 채점은 기다림이 필요한 곳에서 최대 10초까지 다시 확인한다(채점 한도 15초).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

D = '/srv/lab'
SP = (26379, 26380, 26381)
LIVE = "ps -eo stat=,comm= | awk '$1 !~ /^Z/ && $2 == \"redis-server\"' | grep -q ."
def sconf(p, down=2000):
    return f"port {p}\ndaemonize yes\ndir {D}\nsentinel monitor shop 127.0.0.1 6379 2\nsentinel down-after-milliseconds shop {down}\nsentinel failover-timeout shop 10000\n"
KILL = "pkill -x redis-server >/dev/null 2>&1; for i in $(seq 1 30); do " + LIVE + " || break; sleep 0.2; done"
NODES = (f"mkdir -p {D}; redis-server --port 6379 --daemonize yes --save '' --appendonly no --dir {D} >/dev/null 2>&1; "
         f"redis-server --port 6380 --daemonize yes --save '' --appendonly no --dir {D} --replicaof 127.0.0.1 6379 >/dev/null 2>&1; "
         "for i in $(seq 1 40); do redis-cli -p 6380 info replication 2>/dev/null | grep -q 'master_link_status:up' && break; sleep 0.25; done")
def SENTINELS(down=2000):
    s = "; ".join(put(f"{D}/sentinel-{p}.conf", sconf(p, down)) + f"; redis-server {D}/sentinel-{p}.conf --sentinel >/dev/null 2>&1" for p in SP)
    return s + "; for i in $(seq 1 60); do redis-cli -p 26379 sentinel ckquorum shop 2>/dev/null | grep -q '^OK 3' && break; sleep 0.5; done"
BASE = KILL + f"; rm -rf {D}; " + NODES
def SPID(p):
    return f"$(redis-cli -p {p} info server 2>/dev/null | awk -F: '/^process_id/ {{ print $2 }}' | tr -d '\\r')"
def stop_sentinel(p):
    return f"kill {SPID(p)} >/dev/null 2>&1; for i in $(seq 1 20); do redis-cli -p {p} ping >/dev/null 2>&1 || break; sleep 0.2; done"

def master_is(port, label):   # 세 Sentinel 모두 주인을 port 로 알 때까지 최대 10초
    cond = " && ".join(f"[ \"$(redis-cli -p {p} sentinel get-master-addr-by-name shop 2>/dev/null | tail -1)\" = {port} ]" for p in SP)
    return chk(label, f"for i in $(seq 1 20); do if {cond}; then exit 0; fi; sleep 0.5; done; exit 1")
def replica_of(rport, mport, label):
    return chk(label, f"for i in $(seq 1 20); do r=$(redis-cli -p {rport} info replication 2>/dev/null | tr -d '\\r'); "
                      f"echo \"$r\" | grep -q '^role:slave' && echo \"$r\" | grep -q '^master_port:{mport}' && echo \"$r\" | grep -q '^master_link_status:up' && exit 0; sleep 0.5; done; exit 1")
def flows(mport, rport, label):
    return chk(label, f"v=chk$$; redis-cli -p {mport} set lab:probe $v >/dev/null && for i in $(seq 1 20); do "
                      f"[ \"$(redis-cli -p {rport} get lab:probe)\" = \"$v\" ] && {{ redis-cli -p {mport} del lab:probe >/dev/null; exit 0; }}; sleep 0.25; done; "
                      f"redis-cli -p {mport} del lab:probe >/dev/null; exit 1")
SEN_UP = chk('Sentinel 세 개(26379·26380·26381)가 모두 떠 있다', " && ".join(f"redis-cli -p {p} ping 2>/dev/null | grep -q PONG" for p in SP))

b = SetBuilder(968, 'Redis Sentinel 장애 조치 실습: 감시자 세 개 띄우기, 미리 넘기기, 주인 주소 묻기, 과반수가 모자랄 때',
               '주인 하나와 복제본 하나로 된 Redis 에 Sentinel 세 개를 붙여, 주인이 죽으면 복제본을 자동으로 주인으로 올리게 합니다. 점검 전에 장애 조치를 미리 해 두고, '
               '앱이 주인 주소를 고정하지 않고 Sentinel 에게 묻게 하며, Sentinel 이 모자라면 왜 장애 조치가 안 되는지 직접 겪고 고칩니다.',
               'linux', '데이터베이스', 31, 125, '🛡️',
               [{"title": "Redis Sentinel 고가용성", "url": "https://redis.io/docs/latest/operate/oss_and_stack/management/sentinel/"},
                {"title": "Sentinel 클라이언트 규칙", "url": "https://redis.io/docs/latest/develop/reference/sentinel-clients/"}], 968)
b.use_case = 'Redis 주인이 죽었을 때 사람 없이 복제본으로 넘어가게 하거나, 점검 전에 미리 넘기고, 장애 조치가 안 되는 이유를 찾을 때'

ENV = (f'이 컨테이너에 Redis 두 대가 떠 있습니다. **6379 가 주인(master)**, **6380 이 그 복제본(replica)** 입니다. Sentinel 은 같은 `redis-server` 를 `--sentinel` 로 띄운 감시자로, '
       '주인을 계속 확인하다가 죽었다고 합의하면 복제본을 새 주인으로 올립니다. 감시 대상의 이름은 `shop` 입니다.\n\n')

# ---------------------------------------------------------------- 1 Sentinel 세 개 띄우기
b.nt('Sentinel 세 개를 띄워 주인 감시하기',
     ENV +
     f'Sentinel 세 개를 포트 **26379, 26380, 26381** 로 띄우세요. 설정 파일은 `{D}/sentinel-포트.conf`(예: `{D}/sentinel-26379.conf`)로 만들고, 다음을 담습니다.\n'
     '- 감시 대상 이름 `shop`, 주인 `127.0.0.1 6379`, **quorum 2**(Sentinel 둘이 죽었다고 봐야 객관적으로 죽음)\n'
     '- 응답이 **2000ms** 없으면 죽은 것으로 본다\n- 백그라운드로 실행(`daemonize yes`)\n\n'
     '세 Sentinel 이 서로를 찾았는지까지 확인하세요.',
     '설정 줄은 `sentinel monitor 이름 주소 포트 quorum`, `sentinel down-after-milliseconds 이름 밀리초` 입니다. `redis-server 파일 --sentinel` 로 띄우고, `redis-cli -p 26379 sentinel ckquorum shop` 이 쓸 수 있는 Sentinel 수를 알려 줍니다. Sentinel 은 설정 파일을 스스로 고쳐 쓰므로 파일이 쓰기 가능해야 합니다.',
     f"cd {D}\nfor p in 26379 26380 26381; do\n  cat > sentinel-$p.conf <<EOF\nport $p\ndaemonize yes\nsentinel monitor shop 127.0.0.1 6379 2\nsentinel down-after-milliseconds shop 2000\nEOF\n"
     "  redis-server sentinel-$p.conf --sentinel\ndone\nsleep 3\nredis-cli -p 26379 sentinel ckquorum shop\nredis-cli -p 26379 sentinel get-master-addr-by-name shop\n\n"
     "# Sentinel 은 주인의 INFO 에서 복제본을, 주인에 올라오는 hello 메시지로 다른 Sentinel 을 스스로 찾는다. 그래서 설정에는 주인만 적는다.\n"
     "# ckquorum 이 'OK 3 usable Sentinels' 면 장애를 판단(quorum 2)하고 실행을 허가(과반수 2)할 수 있다",
     BASE + f"; rm -f {D}/sentinel-*.conf; " + CLEAN,
     [SEN_UP,
      chk('세 Sentinel 모두 shop 을 quorum 2, 2000ms 로 감시한다',
          " && ".join(f"redis-cli -p {p} sentinel master shop 2>/dev/null | tr -d '\\r' | paste - - | grep -qx \"$(printf 'quorum\\t2')\" && "
                      f"redis-cli -p {p} sentinel master shop 2>/dev/null | tr -d '\\r' | paste - - | grep -qx \"$(printf 'down-after-milliseconds\\t2000')\" && "
                      f"[ \"$(redis-cli -p {p} sentinel get-master-addr-by-name shop 2>/dev/null | tail -1)\" = 6379 ]" for p in SP)),
      chk('세 Sentinel 이 서로를 찾아 장애 조치를 할 수 있다',
          "for i in $(seq 1 20); do redis-cli -p 26379 sentinel ckquorum shop 2>/dev/null | grep -q '^OK 3' && exit 0; sleep 0.5; done; exit 1")])

# ---------------------------------------------------------------- 2 미리 넘기기
READY = BASE + "; " + SENTINELS() + "; " + CLEAN
b.nt('6379 점검 전에 주인 역할을 6380 으로 미리 넘기기',
     ENV + 'Sentinel 세 개(26379, 26380, 26381)가 이미 `shop` 을 감시하고 있습니다.\n\n'
     '오늘 밤 6379 서버를 점검합니다. 서버를 내려 쓰기가 몇 초 끊기기 전에, **6379 를 끄지 말고** Sentinel 에게 장애 조치를 시켜 **6380 을 주인**으로 만드세요. '
     '끝나면 6379 는 살아 있는 채로 **6380 의 복제본**이 되어 있어야 합니다(점검 뒤 다시 붙일 필요가 없도록).',
     '주인이 살아 있어도 Sentinel 에게 직접 장애 조치를 시키는 `sentinel` 하위 명령이 있습니다. Sentinel 하나에게만 시키면 됩니다. 몇 초 뒤 `sentinel get-master-addr-by-name shop` 과 각 서버의 `info replication` 을 보세요.',
     "redis-cli -p 26379 sentinel failover shop\nsleep 5\nredis-cli -p 26379 sentinel get-master-addr-by-name shop\nredis-cli -p 6379 info replication | head -4\n\n"
     "# SENTINEL FAILOVER 는 다른 Sentinel 의 동의 없이 바로 장애 조치를 한다(사람이 시킨 것이므로).\n"
     "# 6380 을 주인으로 올리고, 살아 있는 옛 주인 6379 에는 REPLICAOF 127.0.0.1 6380 을 보내 복제본으로 돌린다. 이제 6379 를 내려도 쓰기는 끊기지 않는다",
     READY,
     [master_is(6380, '세 Sentinel 모두 주인을 6380 으로 안다'),
      chk('6380 이 주인 역할을 한다', "for i in $(seq 1 20); do redis-cli -p 6380 info replication 2>/dev/null | tr -d '\\r' | grep -q '^role:master' && exit 0; sleep 0.5; done; exit 1"),
      replica_of(6379, 6380, '6379 는 살아 있고 6380 의 복제본으로 붙어 있다'),
      flows(6380, 6379, '새 주인에 쓴 값이 6379 로 복제된다')])

# ---------------------------------------------------------------- 3 주인 주소 묻기
AFTER_FO = (READY + "; redis-cli -p 26379 sentinel failover shop >/dev/null 2>&1; for i in $(seq 1 40); do "
            "[ \"$(redis-cli -p 26381 sentinel get-master-addr-by-name shop 2>/dev/null | tail -1)\" = 6380 ] && break; sleep 0.5; done")
# 채점이 주인을 한 번 더 바꾼다(주소를 고정한 스크립트를 가려낸다). 세 Sentinel 이 새 주인에 합의할 때까지 기다린다
FLIP = ("cur=$(redis-cli -p 26380 sentinel get-master-addr-by-name shop 2>/dev/null | tail -1); if [ \"$cur\" = 6380 ]; then want=6379; else want=6380; fi; "
        "for t in 1 2 3 4 5; do redis-cli -p 26379 sentinel failover shop 2>/dev/null | grep -q OK && break; sleep 1; done; "
        "for i in $(seq 1 20); do a=1; for p in 26379 26380 26381; do [ \"$(redis-cli -p $p sentinel get-master-addr-by-name shop 2>/dev/null | tail -1)\" = $want ] || a=0; done; [ $a = 1 ] && break; sleep 0.5; done; ")
def ask_ok(label, pre='', post=''):
    return chk(label, f"{pre}m=$(for p in 26380 26381 26379; do a=$(redis-cli -p $p sentinel get-master-addr-by-name shop 2>/dev/null | paste -sd' '); [ -n \"$a\" ] && {{ echo \"$a\"; break; }}; done); "
                      f"o=$(timeout 8 sh {D}/master.sh 2>/dev/null | head -n 2); {post}[ -n \"$m\" ] && [ \"$o\" = \"$m\" ]")
b.nt('앱이 쓸 주인 주소를 Sentinel 에게 묻는 스크립트',
     ENV + 'Sentinel 세 개(26379, 26380, 26381)가 감시 중이고, 지난주 장애 조치로 지금 주인이 바뀌어 있을 수 있습니다.\n\n'
     f'앱 시작 스크립트가 주인 주소를 `127.0.0.1 6379` 로 고정해 두어 장애 조치 뒤 쓰기가 실패했습니다. **지금 주인의 주소**를 Sentinel 에게 물어 `주소 포트` 한 줄(예: `127.0.0.1 6380`)로 출력하는 스크립트 `{D}/master.sh` 를 만드세요. '
     '**Sentinel 하나가 죽어 있어도** 나머지에게 물어 답해야 합니다. 채점은 `sh 스크립트` 로 실행하고, 주인을 한 번 더 바꾼 뒤와 Sentinel 26379 를 잠시 멈춘 상태에서도 확인합니다.',
     '주인 주소를 알려 주는 하위 명령은 1번 과제에서 썼습니다. 결과가 두 줄(주소, 포트)이니 한 줄로 합치세요(`paste -sd" "`). Sentinel 목록을 차례로 돌며 답이 나오면 멈추면 됩니다.',
     f"cat > {D}/master.sh <<'EOF'\n#!/bin/sh\n# Sentinel 을 차례로 물어 처음 답한 곳의 주인 주소를 쓴다\nfor p in 26379 26380 26381; do\n"
     "  a=$(redis-cli -p $p sentinel get-master-addr-by-name shop 2>/dev/null | paste -sd' ')\n  if [ -n \"$a\" ]; then echo \"$a\"; exit 0; fi\ndone\nexit 1\nEOF\n"
     f"sh {D}/master.sh\n\n"
     "# 앱은 주인 주소 대신 Sentinel 주소 목록을 갖고, 연결할 때마다(또는 연결이 끊기면) 주인을 다시 묻는다. Sentinel 지원 클라이언트 라이브러리가 하는 일이 이것이다",
     AFTER_FO + "; " + CLEAN,
     [chk('master.sh 가 있고 Sentinel 에게 주인 주소를 묻는다', f"[ -s {D}/master.sh ] && grep -q get-master-addr-by-name {D}/master.sh"),
      ask_ok('지금 주인 주소를 한 줄로 출력한다'),
      ask_ok('주인이 다시 바뀌어도 새 주인 주소를 출력한다', pre=FLIP),
      ask_ok('Sentinel 26379 가 멈춰 있어도 다른 Sentinel 에게 물어 답한다', pre=stop_sentinel(26379) + "; ",
             post=f"redis-server {D}/sentinel-26379.conf --sentinel >/dev/null 2>&1; ")])

# ---------------------------------------------------------------- 4 과반수가 모자랄 때
BROKEN = (BASE + "; " + SENTINELS() + "; " + stop_sentinel(26380) + "; " + stop_sentinel(26381) + "; redis-cli -p 6379 shutdown nosave >/dev/null 2>&1; " + CLEAN)
b.nt('주인이 죽었는데 장애 조치가 일어나지 않는다',
     ENV + '방금 주인 6379 가 죽었습니다. 그런데 몇 분이 지나도 6380 이 주인이 되지 않고 앱 쓰기가 계속 실패합니다. Sentinel 은 26379, 26380, 26381 세 개로 구성했고 '
     f'설정 파일은 `{D}/sentinel-포트.conf` 에 그대로 있습니다(quorum 2).\n\n'
     '원인을 찾아 고쳐서 **장애 조치가 끝나 6380 이 주인**이 되게 하세요. 죽은 6379 는 살리지 않아도 됩니다.',
     '살아 있는 Sentinel 에게 `sentinel ckquorum shop` 을 물어 보세요. 주인이 죽었다고 판단하는 데 필요한 수와, 장애 조치를 실행할 대표를 뽑는 데 필요한 수가 무엇인지 떠올려 보세요.',
     "redis-cli -p 26379 sentinel ckquorum shop      # NOQUORUM 1 usable Sentinels ...\nps -ef | grep [s]entinel                        # 26379 만 떠 있다\n"
     f"redis-server {D}/sentinel-26380.conf --sentinel\nredis-server {D}/sentinel-26381.conf --sentinel\nsleep 8\nredis-cli -p 26379 sentinel get-master-addr-by-name shop\n\n"
     "# Sentinel 하나만으로는 '주관적으로 죽음(sdown)' 까지만 판단한다. quorum(2) 이 동의해야 '객관적으로 죽음(odown)' 이 되고,\n"
     "# 장애 조치를 실행할 대표는 전체 Sentinel 의 과반수(3 중 2)가 뽑아야 한다. 그래서 Sentinel 은 서로 다른 장애 영역에 셋 이상 둔다",
     BROKEN,
     [SEN_UP,
      master_is(6380, '세 Sentinel 모두 주인을 6380 으로 안다'),
      chk('6380 이 주인 역할을 한다', "for i in $(seq 1 20); do redis-cli -p 6380 info replication 2>/dev/null | tr -d '\\r' | grep -q '^role:master' && exit 0; sleep 0.5; done; exit 1")])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('Sentinel 다섯 중 셋이 죽은 상태',
         'Sentinel 5개로 주인을 감시하고 quorum 은 2 입니다. 네트워크 장애로 Sentinel 3개가 죽어 2개만 남았는데, 이때 주인도 죽었습니다. 어떻게 될까요?',
         '"죽었다고 판단" 하는 데 필요한 수와 "장애 조치를 실행할 대표를 뽑는" 데 필요한 수를 나눠 보세요.',
         ['둘이 동의해 객관적 죽음으로는 보지만, 대표를 뽑을 과반수(3)가 없어 장애 조치는 일어나지 않는다',
          'quorum 2 를 채웠으므로 남은 둘 중 하나가 대표가 되어 장애 조치가 정상적으로 일어난다',
          '살아 있는 Sentinel 이 quorum 과 같으면 두 Sentinel 이 각자 다른 복제본을 주인으로 올린다',
          'Sentinel 이 절반 넘게 죽으면 남은 Sentinel 이 감시를 멈추므로 주인이 죽은 것도 알지 못한다'], 0,
         'quorum 은 주인을 **객관적으로 죽었다(odown)** 고 보는 데 필요한 Sentinel 수입니다. 실제로 장애 조치를 실행하려면 Sentinel 중 하나가 대표로 뽑혀야 하고, 이 투표에는 **전체 Sentinel 의 과반수**(5개면 3)가 필요합니다. '
         '남은 둘로는 과반수가 안 되므로 장애 조치가 일어나지 않습니다. 이렇게 해서 네트워크가 갈라졌을 때 양쪽이 각자 주인을 세우는 일을 막습니다. 남은 Sentinel 은 감시를 계속하고 sdown·odown 도 판단합니다.')
b.choice('Sentinel 을 두 개만 두면 안 되는 이유',
         '비용을 아끼려고 Sentinel 을 2개만 두고 quorum 을 1 로 하자는 의견이 나왔습니다. 가장 큰 문제는?',
         'Sentinel 하나가 있는 서버가 통째로 죽었을 때 남은 하나가 무엇을 할 수 있는지 생각해 보세요.',
         ['둘 중 하나가 죽으면 남은 하나로는 과반수(2)가 안 돼, 정작 필요할 때 장애 조치를 못 한다',
          'quorum 1 이면 Sentinel 하나의 판단만으로 객관적 죽음이 되어 장애 조치가 너무 늦어진다',
          'Sentinel 이 둘이면 서로를 찾지 못하므로 둘 다 주인의 복제본 목록을 알 수 없게 된다',
          'Sentinel 수가 짝수면 Redis 가 시작을 거부하므로, 설정 자체가 적용되지 않는다'], 0,
         'Sentinel 이 둘이면 과반수는 2 입니다. Sentinel 하나가 주인과 같은 서버에 있다가 함께 죽으면, 남은 하나는 quorum 1 로 죽음을 판단해도 대표 투표에서 과반수를 못 채워 장애 조치를 못 합니다. '
         '그래서 서로 다른 장애 영역(서버·랙)에 세 개 이상, 보통 홀수로 둡니다. quorum 1 은 판단을 빠르게 할 뿐이고, 짝수 개수 자체로 시작이 거부되지는 않습니다.')
b.fill('Sentinel 에게 지금 주인 묻기',
       '앱이 시작할 때 Sentinel 에게 `shop` 의 지금 주인 주소를 묻는 명령을 완성하세요.',
       '이름(name)으로 주인(master)의 주소(addr)를 얻는(get) 명령입니다.',
       'redis-cli -p 26379 sentinel {0} shop',
       ['get-master-addr-by-name', 'masters', 'failover', 'ckquorum', 'replicas'], [0],
       '`SENTINEL GET-MASTER-ADDR-BY-NAME 이름` 은 지금 주인의 주소와 포트를 두 줄로 돌려줍니다. 장애 조치 뒤에는 새 주인을 알려 주므로 앱은 이 답으로 접속합니다. '
       '`masters` 는 감시 대상 전체의 상태, `failover` 는 장애 조치 실행, `ckquorum` 은 장애 조치가 가능한 Sentinel 수 확인, `replicas` 는 복제본 목록입니다.')
b.order('주인이 죽었을 때 Sentinel 이 장애 조치를 하는 순서',
        '주인이 응답을 멈춘 뒤 새 주인이 정해지기까지 일어나는 일을 순서대로 놓으세요.',
        '판단은 하나에서 여럿으로 넓어지고, 실행은 대표 하나가 맡습니다.',
        ['뽑힌 대표가 복제본 하나를 골라 REPLICAOF NO ONE 으로 주인으로 올린다',
         'Sentinel 하나가 down-after-milliseconds 동안 응답이 없어 주관적으로 죽었다(sdown)고 본다',
         '나머지 복제본과 앱이 묻는 주소를 새 주인 쪽으로 바꾼다',
         '전체 Sentinel 의 과반수 투표로 장애 조치를 실행할 대표를 뽑는다',
         'quorum 만큼의 Sentinel 이 동의해 객관적으로 죽었다(odown)고 본다'], [1, 4, 3, 0, 2],
        'Sentinel 하나가 응답 없음을 보고 sdown 으로 표시하고, 다른 Sentinel 에게 물어 quorum 만큼 동의하면 odown 이 됩니다. 그다음 과반수 투표로 대표를 뽑고, 대표가 가장 알맞은 복제본을 주인으로 올린 뒤 '
        '나머지 복제본이 새 주인을 따르게 하고 get-master-addr-by-name 의 답도 바뀝니다. 옛 주인이 돌아오면 새 주인의 복제본으로 붙입니다.')

if __name__ == '__main__':
    preview(b)
