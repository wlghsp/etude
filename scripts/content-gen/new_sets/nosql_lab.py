# NoSQL·시계열 분야 실습 공통 도구 (docs/specs/spec_comm_nosql_sandbox.md). 세트 원본(setNNNN.py)이 import 한다.
# 샌드박스 linux-nosql: setup 이 서버를 새로 띄운다. 시계열은 tsdb-lab-start(PostgreSQL 17 + TimescaleDB, DB lab, psql 이 바로 붙는다),
#   MongoDB 는 mongo-lab-start [--replset N]. 한 문제에서 둘을 함께 띄우지 않는다(nosql 등급 1GiB, 명세 3절).
import base64

L = '/srv/lab'
TS_DOCS = [{"title": "TimescaleDB 문서: Hypertables", "url": "https://docs.timescale.com/use-timescale/latest/hypertables/"},
           {"title": "TimescaleDB 문서: time_bucket", "url": "https://docs.timescale.com/api/latest/hyperfunctions/time_bucket/"}]
MONGO_DOCS = [{"title": "MongoDB 매뉴얼", "url": "https://www.mongodb.com/docs/manual/"}]
TS_NOTE = ('이 터미널에는 PostgreSQL 17 + TimescaleDB 실습 서버가 떠 있습니다. `psql` 만 치면 DB `lab` 에 붙습니다(사용자 postgres, 암호 없음). '
           '한 줄 실행은 `psql -c "SQL"`, 값만 받으려면 `psql -At -c "SQL"` 입니다. 시간대는 UTC 입니다.')


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# 공통: 앞 문제의 MongoDB 를 끄고(PID 파일) 실습 파일을 지운다. 서버는 문제마다 새로 띄운다
COMMON = r'''set -e
cd /
for f in /run/mongolab/*.pid; do [ -f "$f" ] || continue; p=$(cat "$f"); if kill -0 "$p" 2>/dev/null && grep -q mongod /proc/$p/cmdline 2>/dev/null; then kill -9 "$p" 2>/dev/null || true; fi; rm -f "$f"; done
rm -rf /srv/lab /var/tmp/.lab_* /tmp/*.txt /tmp/*.csv; mkdir -p /srv/lab
'''


def ts_setup(sql='', body='', after='', files=None, vars=None):
    """TimescaleDB 를 새로 띄우고(DB 시간대 UTC), sql 을 psql 로 넣은 뒤 after 셸을 돈다. body 는 띄우기 전 셸.
    sql 안에서는 :seed (0~1 사이 난수, setseed 용) 를 쓸 수 있다. vars: {이름: bash 식} 은 psql -v 이름=값 으로 넘긴다.
    난수는 반드시 여기(bash)서 만든다. psql 의 백틱은 /bin/sh(dash)로 돌아 $RANDOM 이 비어 늘 0 이 된다."""
    s = COMMON
    for p, t in (files or {}).items():
        s += put(p, t) + '\n'
    s += body + '\ntsdb-lab-start >/dev/null\npsql -qAt -c "ALTER DATABASE lab SET timezone = \'UTC\'" >/dev/null\n'
    if sql:
        s += put('/var/tmp/.s.sql', sql) + '\nSEED=0.$(( RANDOM % 9000 + 1000 ))\npsql -q -v ON_ERROR_STOP=1 -v seed=$SEED' + ''.join(f' -v {k}={v}' for k, v in (vars or {}).items()) + ' -f /var/tmp/.s.sql >/dev/null\nrm -f /var/tmp/.s.sql\n'
    s += after
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def q(sql):
    """채점·setup 에서 값 하나 받기"""
    return f'psql -At -c "{sql}"'


MONGO_NOTE = ('이 터미널에는 MongoDB 8.0 실습 서버가 떠 있습니다. `mongosh lab` 으로 DB `lab` 에 붙고(인증 없음), '
              '한 줄 실행은 `mongosh --quiet lab --eval \'식\'` 입니다.')
RS_URI = 'mongodb://127.0.0.1:27017,127.0.0.1:27018,127.0.0.1:27019/lab?replicaSet=rs0'


def mongo_setup(js='', body='', after='', files=None, replset=0):
    """MongoDB 를 새로 띄우고(replset 이 1~3 이면 복제셋 rs0) js 를 mongosh 로 돌린 뒤 after 셸을 돈다.
    js 안에서는 Math.random 으로 무작위 데이터를 만들고, 기대값은 require('fs').writeFileSync('/var/tmp/.lab_...') 로 남긴다."""
    s = COMMON
    for p, t in (files or {}).items():
        s += put(p, t) + '\n'
    s += body + '\nmongo-lab-start' + (f' --replset {replset}' if replset else '') + ' >/dev/null\n'
    if js:
        uri = RS_URI if replset else 'mongodb://127.0.0.1:27017/lab'
        s += put('/var/tmp/.s.js', js) + f'\nmongosh --quiet "{uri}" /var/tmp/.s.js >/dev/null\nrm -f /var/tmp/.s.js\n'
    s += after
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def mq(js, uri='lab'):
    """채점용: mongosh 로 식 하나를 돌려 결과를 찍는다(JS 는 base64 로 넘겨 셸 따옴표 문제를 피한다)"""
    return f'mongosh --quiet "{uri}" --eval "$(echo {base64.b64encode(js.encode()).decode()} | base64 -d)"'
