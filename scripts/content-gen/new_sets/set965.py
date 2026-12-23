import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 965: 저장 엔진 원리 실습, LSM 트리의 읽기·컴팩션·툼스톤 (단원 46 "SQL 4 · 테이블과 인덱스", 960 기본 키·클러스터드 인덱스 뒤).
# 책 기반 보강 백로그 4번(docs/research/db_book_backlog_2026-12-03.md). 사용자 방침: 깊은 주제는 실습으로.
# 근거(개념만, 문장은 옮기지 않음): Database Internals 1부(B-트리와 LSM, 쓰기·읽기·공간 증폭, 컴팩션, 블룸 필터, 툼스톤),
#   Cassandra: The Definitive Guide 6장(쓰기 경로, SSTable, 컴팩션, 툼스톤).
# 비교한 세트: 960(InnoDB 클러스터드 인덱스·무작위 키의 페이지 크기), 559·815(버퍼 풀 읽기 요청), 513·802(OPTIMIZE), 634(redo 내구성),
#   777(블룸 필터는 캐시 관통 해설에 한 줄). DB 검색: LSM·SSTable·memtable·컴팩션·툼스톤 0건(550 의 LSM 은 lsmod).
# 샌드박스에 LSM 엔진(MyRocks·RocksDB)이 없다(linux-db 이미지는 MariaDB 서버·클라이언트만). 그래서 SSTable 을 "정렬된 키 값 텍스트 파일" 로
#   흉내 내고, 엔진이 하는 일(최신부터 찾기, 합치기, 툼스톤 다루기)을 학습자가 셸로 직접 한다. 형식은 실제 파일 형식이 아니라고 문제에 밝힌다.
# 새 각도:
#  1 읽기 경로: 최신 파일부터 찾고, 처음 만난 값이 답이며, 툼스톤을 만나면 더 오래된 파일을 보지 않고 "없음" (채점은 다른 데이터·파일 4개로 다시 돌림)
#  2 전체 컴팩션: 모든 파일을 합칠 때는 키마다 최신 값만 남기고 툼스톤과 지워진 키를 버린다
#  3 일부 컴팩션: 가장 오래된 파일을 빼고 합칠 때 툼스톤을 버리면 지운 값이 되살아난다. 툼스톤을 남겨야 한다
# 기대값은 생성 때 같은 규칙으로 계산한다. 1번 채점은 채점용 데이터로 잠시 바꿨다가 학습자의 파일을 돌려 놓는다(grade 가 조건보다 먼저 돈다). 정렬 순서는 LC_ALL=C sort (바이트 순서).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

D = '/srv/lab/lsm'
CLEAN = f"rm -rf {D} /srv/.lsm_*; mkdir -p {D}"

def ckey(k):   # LC_ALL=C sort 순서
    return k.encode()
def sst(d):     # dict -> 정렬된 파일 내용
    return ''.join(f"{k} {d[k]}\n" for k in sorted(d, key=ckey))
def resolve(files, k):   # files: 오래된 것부터. 최신부터 찾아 처음 만난 값, 툼스톤이면 None
    for f in reversed(files):
        if k in f:
            return None if f[k] == '-' else f[k]
    return None

# ---------------------------------------------------------------- 기본 데이터 (과제 1·2·3 공통)
def base_files(seed):
    f1, f2, f3 = {}, {}, {}
    for n in range(1, 241):                       # 가장 오래된 파일: 회원 240명의 첫 값
        f1[f'user:{n}'] = f'v1-{n}'
    for n in range(1, 241):                       # 중간 파일: 일부 수정, 일부 삭제, 새 회원
        r = (n * 7 + seed) % 10
        if r < 2: f2[f'user:{n}'] = f'v2-{n}'
        elif r == 2: f2[f'user:{n}'] = '-'
    for n in range(241, 261): f2[f'user:{n}'] = f'v2-{n}'
    for n in range(1, 261):                       # 최신 파일: 다시 수정, 삭제, 삭제했던 키 다시 쓰기
        r = (n * 13 + seed) % 12
        if r == 0: f3[f'user:{n}'] = f'v3-{n}'
        elif r == 1: f3[f'user:{n}'] = '-'
        elif r == 2 and f2.get(f'user:{n}') == '-': f3[f'user:{n}'] = f'v3-{n}'
    for n in range(261, 271): f3[f'user:{n}'] = f'v3-{n}'
    return [f1, f2, f3]

FILES = base_files(3)
ALLK = sorted(set().union(*FILES), key=ckey)
SETUP = CLEAN + "; " + "; ".join(put(f"{D}/sst-{i+1}.sst", sst(f)) for i, f in enumerate(FILES))

def keys_where(pred):
    return [k for k in ALLK if pred(k)]
# 과제 1 확인용 키: 종류별로 하나씩
K_ONLY1 = keys_where(lambda k: k in FILES[0] and k not in FILES[1] and k not in FILES[2])[0]
K_NEW3 = keys_where(lambda k: FILES[2].get(k, '-') != '-' and k in FILES[1] and FILES[1][k] != '-')[0]
K_DEL3 = keys_where(lambda k: FILES[2].get(k) == '-' and FILES[1].get(k, 'x') != '-')[0]
K_DEL2 = keys_where(lambda k: FILES[1].get(k) == '-' and k not in FILES[2])[0]
K_REVIVE = keys_where(lambda k: FILES[1].get(k) == '-' and FILES[2].get(k, '-') != '-')[0]
K_V2 = keys_where(lambda k: FILES[1].get(k, '-') != '-' and k not in FILES[2] and k in FILES[0])[0]
assert all([K_ONLY1, K_NEW3, K_DEL3, K_DEL2, K_REVIVE, K_V2])

def show(v): return '없음' if v is None else v
def get_checks(files, keys):
    """get.sh 를 키마다 돌려 기대값과 비교하는 셸 한 줄. 결과가 하나라도 틀리면 실패."""
    pairs = ' '.join(f"'{k}={show(resolve(files, k))}'" for k in keys)
    return (f"cd /tmp && ok=1; for p in {pairs}; do k=${{p%%=*}}; e=${{p#*=}}; "
            f"a=\"$(timeout 5 bash {D}/get.sh \"$k\" 2>/dev/null | head -n 2)\"; [ \"$a\" = \"$e\" ] || ok=0; done; [ $ok = 1 ]")

# 채점용 다른 데이터: 파일 4개, 앞자리가 같은 키(user:7 과 user:70)
ALT = [{'user:7': 'a1', 'user:70': 'b1', 'user:700': 'c1', 'item:1': 'd1', 'item:2': 'e1'},
       {'user:7': '-', 'user:70': 'b2', 'item:9': 'f2'},
       {'user:700': '-', 'item:1': 'd3', 'item:2': '-'},
       {'user:70': '-', 'item:2': 'e4', 'zeta:1': 'g4'}]
ALT_KEYS = ['user:7', 'user:70', 'user:700', 'item:1', 'item:2', 'item:9', 'zeta:1', 'user:77', 'user:']
def with_data(files, test):
    """채점용 데이터로 잠시 바꿔 test 를 돌리고, 학습자의 sst 파일을 원래대로 돌려 놓는다(채점이 학습자 상태를 바꾸지 않게)."""
    return (f"rm -rf /srv/.lsm_bak; mkdir -p /srv/.lsm_bak; cp -p {D}/sst-*.sst /srv/.lsm_bak/ 2>/dev/null; rm -f {D}/sst-*.sst; "
            + "; ".join(put(f"{D}/sst-{i+1}.sst", sst(f)) for i, f in enumerate(files))
            + f"; ( {test} ); r=$?; rm -f {D}/sst-*.sst; cp -p /srv/.lsm_bak/sst-*.sst {D}/ 2>/dev/null; rm -rf /srv/.lsm_bak; [ $r = 0 ]")

b = SetBuilder(965, '저장 엔진 원리 실습: LSM 트리의 읽기, 컴팩션, 툼스톤',
               'Cassandra·RocksDB·MyRocks 같은 LSM 트리 저장 엔진은 B-트리처럼 제자리에서 고치지 않고, 바뀐 내용을 정렬된 새 파일로 계속 덧붙인 뒤 나중에 합칩니다(컴팩션). '
               '정렬된 텍스트 파일로 흉내 낸 SSTable 에서 최신 파일부터 값을 찾는 읽기 경로를 직접 만들고, 파일 전체를 합치는 컴팩션과 일부만 합치는 컴팩션을 해 보며 '
               '지운 값을 나타내는 툼스톤을 언제 버려도 되고 언제 남겨야 하는지 확인합니다.',
               'linux', '데이터베이스', 46, 128, '🧱',
               [{"title": "RocksDB 개요", "url": "https://github.com/facebook/rocksdb/wiki/RocksDB-Overview"},
                {"title": "RocksDB 컴팩션", "url": "https://github.com/facebook/rocksdb/wiki/Compaction"},
                {"title": "MariaDB MyRocks", "url": "https://mariadb.com/kb/en/myrocks/"}], 965)
b.use_case = 'Cassandra·RocksDB 계열 저장소에서 지운 데이터가 되살아나거나, 삭제가 많은데 디스크와 읽기가 오히려 무거워진 이유를 설명할 때'

FMT = (f'`{D}` 에 SSTable 을 흉내 낸 파일 `sst-1.sst`, `sst-2.sst`, `sst-3.sst` 가 있습니다. 번호가 클수록 나중에 만든(최신) 파일입니다. '
       '각 줄은 `키 값` 이고 파일 안의 줄은 키 순서(`LC_ALL=C sort` 순서)로 정렬되어 있으며, 한 파일에 같은 키는 한 번만 나옵니다. '
       '값 자리가 `-` 하나뿐인 줄은 **툼스톤**(그 키를 지웠다는 표시)입니다. 실제 SSTable 은 이진 파일이지만 여기서는 원리만 보려고 텍스트로 흉내 냈습니다.')

# ---------------------------------------------------------------- 1 읽기 경로
b.nt('키 하나 읽기: 최신 파일부터 찾고, 툼스톤이면 멈추기',
     FMT + '\n\n'
     f'키를 인자로 받아 그 키의 **현재 값**을 한 줄로 출력하는 스크립트 `{D}/get.sh` 를 만드세요. 키가 지워졌거나 어디에도 없으면 `없음` 을 출력합니다. '
     f'채점은 `bash {D}/get.sh 키` 로 실행하며, 파일 내용과 개수(`sst-1.sst` 부터 `sst-4.sst` 까지)를 바꿔서도 확인합니다. '
     '`user:7` 과 `user:70` 처럼 앞부분이 같은 키를 헷갈리지 않아야 합니다.',
     '최신 파일에서 그 키를 처음 만나면 그 줄이 답입니다. 그 줄이 툼스톤이면 더 오래된 파일에 값이 있어도 이미 지운 것입니다. 키는 첫 칸 전체가 같은지로 비교하세요(`awk` 의 `$1 == k`).',
     f"cat > {D}/get.sh <<'EOF'\n#!/bin/bash\n# 최신 파일(번호가 큰 것)부터 찾는다. 처음 만난 줄이 답이다\nfor f in $(ls {D}/sst-*.sst | sort -t- -k2 -n -r); do\n"
     "  v=$(awk -v k=\"$1\" '$1 == k { print $2; exit }' \"$f\")\n"
     "  if [ -n \"$v\" ]; then\n    [ \"$v\" = - ] && echo 없음 || echo \"$v\"   # 툼스톤이면 오래된 파일은 보지 않는다\n    exit 0\n  fi\ndone\necho 없음\nEOF\n"
     f"bash {D}/get.sh {K_DEL3}\nbash {D}/get.sh {K_REVIVE}\n\n"
     "# 쓰기는 덧붙이기만 하므로 같은 키가 여러 파일에 있을 수 있다. 읽기는 최신부터 보고 처음 만난 값에서 멈춘다.\n"
     "# 없는 키는 모든 파일을 다 봐야 하므로 비싸다. 실제 엔진은 파일마다 블룸 필터를 두어 '이 파일에는 확실히 없다' 를 디스크를 읽지 않고 안다",
     SETUP,
     [chk('get.sh 가 있다', f"[ -s {D}/get.sh ]"),
      chk('이 데이터에서 키마다 현재 값이 맞다',
          with_data(FILES, get_checks(FILES, [K_ONLY1, K_NEW3, K_DEL3, K_DEL2, K_REVIVE, K_V2, 'user:999']))),
      chk('파일을 바꿔도(4개, 앞부분이 같은 키) 현재 값이 맞다', with_data(ALT, get_checks(ALT, ALT_KEYS)))])

# ---------------------------------------------------------------- 2 전체 컴팩션
FULL = {k: resolve(FILES, k) for k in ALLK}
FULL_TXT = ''.join(f"{k} {v}\n" for k, v in sorted(FULL.items(), key=lambda x: ckey(x[0])) if v is not None)
import hashlib
SRC_MD5 = hashlib.md5(''.join(sst(f) for f in FILES).encode()).hexdigest()
SAME_SRC = chk('원래 sst 파일 세 개는 그대로다', f"[ \"$(cat {D}/sst-1.sst {D}/sst-2.sst {D}/sst-3.sst | md5sum | cut -c1-32)\" = '{SRC_MD5}' ]")
b.nt('파일 세 개를 하나로 합치기: 전체 컴팩션',
     FMT + '\n\n'
     f'파일이 쌓일수록 읽기마다 볼 파일이 늘고, 덮어쓴 옛 값과 지운 값이 디스크를 차지합니다. 세 파일을 **모두** 합쳐 `{D}/compacted.sst` 하나를 만드세요. '
     '합친 파일은 키마다 **현재 값 한 줄**만 담고, 지워진 키는 툼스톤도 남기지 않으며, 같은 형식(`키 값`, `LC_ALL=C sort` 순서)으로 정렬되어 있어야 합니다. 원래 파일 세 개는 그대로 두세요.',
     '모든 줄에 파일 번호를 붙여 키 순서, 같은 키 안에서는 최신 번호가 먼저 오게 정렬한 다음, 키마다 첫 줄만 남기세요. 남긴 줄이 툼스톤이면 버립니다.',
     f"cd {D}\nfor n in 1 2 3; do awk -v n=$n '{{ print $1, n, $2 }}' sst-$n.sst; done \\\n"
     "  | LC_ALL=C sort -k1,1 -k2,2nr \\\n"
     "  | awk '$1 != prev { prev = $1; if ($3 != \"-\") print $1, $3 }' > compacted.sst\n"
     f"wc -l sst-*.sst compacted.sst\n\n"
     "# 키마다 최신 값만 남기고 툼스톤을 버리니 파일이 작아지고, 읽기는 파일 하나만 보면 된다.\n"
     "# 가장 오래된 파일까지 모두 합쳤으므로 그보다 오래된 곳에 옛 값이 없다. 그래서 툼스톤을 버려도 된다",
     SETUP,
     [chk('compacted.sst 가 있다', f"[ -s {D}/compacted.sst ]"),
      chk('키마다 현재 값만 담겼고 지운 키는 없다', f"[ \"$(cat {D}/compacted.sst | sed 's/[[:space:]]*$//' | md5sum | cut -c1-32)\" = '{hashlib.md5(FULL_TXT.encode()).hexdigest()}' ]"),
      SAME_SRC])

# ---------------------------------------------------------------- 3 일부 컴팩션
EXP3 = {k: show(resolve(FILES, k)) for k in ALLK}
EXP3_TXT = ''.join(f"{k} {v}\n" for k, v in EXP3.items())
NEWK = sorted(set(FILES[1]) | set(FILES[2]), key=ckey)
TOMB_NEEDED = [k for k in NEWK if resolve(FILES[1:], k) is None and k in FILES[0]]
assert TOMB_NEEDED
b.nt('최신 파일 두 개만 합치기: 합친 뒤에도 모든 키의 값이 그대로여야 한다',
     FMT + '\n\n'
     f'`sst-1.sst` 는 너무 커서 이번에는 다시 쓰지 않고, 최신 파일 두 개 `sst-2.sst` 와 `sst-3.sst` 만 합쳐 `{D}/sst-23.sst` 를 만든 뒤 두 파일을 지우세요. '
     '그 뒤로는 `sst-23.sst`(최신)와 `sst-1.sst`(오래됨) 두 파일만 남습니다. 합친 뒤에도 **모든 키의 현재 값이 합치기 전과 같아야** 합니다. '
     '합친 파일은 같은 형식(`키 값`, `LC_ALL=C sort` 순서, 키마다 한 줄)이어야 하고 `sst-1.sst` 는 그대로 두세요.',
     '2번 과제처럼 합치되, 이번에는 더 오래된 `sst-1.sst` 가 남아 있습니다. 합친 뒤 1번 과제의 `get.sh` 로 `sst-2.sst`·`sst-3.sst` 에서 지웠던 키를 읽어 보세요.',
     f"cd {D}\nfor n in 2 3; do awk -v n=$n '{{ print $1, n, $2 }}' sst-$n.sst; done \\\n"
     "  | LC_ALL=C sort -k1,1 -k2,2nr \\\n"
     "  | awk '$1 != prev { prev = $1; print $1, $3 }' > sst-23.sst   # 툼스톤도 그대로 남긴다\n"
     "rm sst-2.sst sst-3.sst\nls\n\n"
     "# 일부 파일만 합칠 때 툼스톤을 버리면, 더 오래된 파일에 남은 옛 값이 다시 보인다(지운 데이터 되살아남).\n"
     "# 그래서 툼스톤은 그 키의 옛 값을 가진 가장 오래된 파일까지 합쳐질 때까지 남는다(sst-1 에 그 키가 아예 없으면 버려도 값은 같다). 삭제가 많은 표가 오히려 무거워지는 이유다.\n"
     "# Cassandra 는 여기에 복제본 사이의 삭제 전파까지 기다리려고 툼스톤을 일정 기간(gc_grace_seconds) 지우지 않는다",
     SETUP,
     [chk('sst-23.sst 가 있고 sst-2·sst-3 은 지웠다', f"[ -s {D}/sst-23.sst ] && [ ! -e {D}/sst-2.sst ] && [ ! -e {D}/sst-3.sst ]"),
      chk('합친 파일이 키 순서로 정렬되어 있고 키마다 한 줄이다',
          f"LC_ALL=C sort -c -k1,1 {D}/sst-23.sst 2>/dev/null && [ \"$(cut -d' ' -f1 {D}/sst-23.sst | LC_ALL=C sort | uniq -d | wc -l)\" = 0 ] "
          f"&& [ \"$(awk 'NF != 2' {D}/sst-23.sst | wc -l)\" = 0 ]"),
      chk('합친 파일에는 sst-2·sst-3 에 있던 키만 있다',
          put('/srv/.lsm_keys', ''.join(k + '\n' for k in NEWK)) + f"; [ \"$(cut -d' ' -f1 {D}/sst-23.sst | grep -vxF -f /srv/.lsm_keys | wc -l)\" = 0 ]; r=$?; rm -f /srv/.lsm_keys; [ $r = 0 ]"),
      chk('모든 키의 현재 값이 합치기 전과 같다(지운 회원이 되살아나지 않는다)',
          put('/srv/.lsm_exp', EXP3_TXT) + f"; awk 'FILENAME == ARGV[1] {{ e[$1] = $2; next }} FILENAME == ARGV[2] {{ m[$1] = $2; next }} {{ o[$1] = $2 }} "
          "END { for (k in e) { v = (k in m) ? m[k] : ((k in o) ? o[k] : \"-\"); if (v == \"-\") v = \"없음\"; if (v != e[k]) bad = 1 } exit bad }' "
          f"/srv/.lsm_exp {D}/sst-23.sst {D}/sst-1.sst; r=$?; rm -f /srv/.lsm_exp; [ $r = 0 ]"),
      chk('sst-1.sst 는 그대로다', f"[ \"$(md5sum {D}/sst-1.sst | cut -c1-32)\" = '{hashlib.md5(sst(FILES[0]).encode()).hexdigest()}' ]")])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('B-트리와 LSM 트리 고르기',
         '아래 네 저장소 중 **LSM 트리 엔진이 가장 잘 맞는 곳**은?',
         '각 엔진이 쓰기를 어떻게 처리하는지(제자리 수정 또는 덧붙인 뒤 나중에 합치기) 떠올려 보세요.',
         ['초마다 수만 건씩 들어오고 거의 고치지 않는 센서·로그 기록을 쌓는 저장소',
          '주문 한 건을 키로 자주 읽고 그 자리에서 상태만 바꾸며, 응답 시간이 고르게 짧아야 하는 저장소',
          '하루 한 번 적재하고 낮 동안 여러 조건으로 범위를 읽는, 쓰기가 거의 없는 보고용 저장소',
          '잔액을 고치는 짧은 트랜잭션이 많고 행 잠금으로 같은 행을 순서대로 고쳐야 하는 저장소'], 0,
         'LSM 트리는 쓰기를 메모리(memtable)와 로그에 모았다가 정렬된 파일로 한꺼번에 내려 쓰므로, 디스크에는 순차 쓰기만 생겨 쓰기량이 많을 때 강합니다. '
         '대신 한 키가 여러 파일에 흩어져 있을 수 있어 읽기는 여러 파일을 볼 수 있고(읽기 증폭), 컴팩션이 같은 데이터를 여러 번 다시 씁니다(쓰기 증폭). '
         'B-트리는 페이지를 제자리에서 고쳐 키 하나를 정해진 높이만큼만 읽으면 되므로 키 조회·제자리 수정·트랜잭션 잠금이 많은 업무와 읽기 위주 보고에 무난합니다.')
b.choice('블룸 필터가 줄여 주는 것',
         'LSM 엔진은 SSTable 마다 블룸 필터를 둡니다. 블룸 필터가 **확실히 알려 줄 수 있는 것**은?',
         '블룸 필터는 비트 몇 개로 "있다" 를 기록합니다. 다른 키가 같은 비트를 켜 놓을 수 있습니다.',
         ['어떤 키가 이 파일에 확실히 없다는 것, 그래서 이 파일을 읽지 않아도 된다는 것',
          '어떤 키가 이 파일에 확실히 있다는 것, 그래서 이 파일에서 값을 바로 꺼내면 된다는 것',
          '어떤 키가 이 파일에서 툼스톤인지 값인지, 그래서 더 오래된 파일을 볼지 말지',
          '어떤 키가 들어 있는 파일의 번호, 그래서 여러 파일 중 어디를 읽을지 바로 정할 수 있다는 것'], 0,
         '블룸 필터는 키를 몇 개의 해시 위치 비트로 기록합니다. 그 비트 중 하나라도 0 이면 그 키는 확실히 없고, 모두 1 이면 "있을 수도 있다"(다른 키가 켜 놓았을 수 있음)일 뿐입니다. '
         '그래서 없는 키를 찾을 때 대부분의 파일을 디스크에서 읽지 않고 건너뛰게 해 읽기 증폭을 줄입니다. 값이나 툼스톤 여부, 파일 위치는 담지 않습니다.')
b.fill('툼스톤을 버려도 되는 때',
       'LSM 엔진이 컴팩션할 때, 지운 키를 나타내는 툼스톤을 언제 버려도 되는지 완성하세요.',
       '3번 과제에서 툼스톤을 버리면 어느 파일의 값이 다시 보였는지 떠올려 보세요.',
       '툼스톤은 그 키의 옛 값이 남아 있을 수 있는 가장 {0} 파일까지 합쳐질 때 버릴 수 있다',
       ['오래된', '최신', '작은', '큰', '가까운'], [0],
       '읽기는 최신 파일부터 보고 처음 만난 줄에서 멈춥니다. 툼스톤이 그 키의 옛 값보다 앞에 있어야 옛 값을 가립니다. 그래서 툼스톤은 옛 값을 가질 수 있는 가장 오래된 파일까지 합쳐질 때(그 옛 값과 함께 버려질 때) 버릴 수 있습니다. 파일 크기나 최신 여부는 기준이 아닙니다.')
b.order('LSM 엔진에 값 하나를 쓸 때 일어나는 순서',
        '키 하나를 쓰면 LSM 엔진 안에서 일어나는 일을 일어나는 순서로 놓으세요.',
        '서버가 갑자기 꺼져도 잃지 않으려면 무엇을 가장 먼저 해야 할지, 정렬된 파일은 언제 생기는지 생각해 보세요.',
        ['메모리 표가 가득 차면 키 순서로 정렬된 새 SSTable 파일로 한꺼번에 내려 쓴다',
         '값을 memtable(메모리에 두는 정렬된 표)에 넣고 쓰기 완료를 알린다',
         '쓰기 내용을 커밋 로그(WAL, 디스크 끝에 덧붙이는 복구용 기록)에 남긴다',
         '쌓인 SSTable 들을 백그라운드 컴팩션으로 합쳐 옛 값과 툼스톤을 정리한다'], [2, 1, 0, 3],
        '쓰기는 먼저 커밋 로그에 덧붙여 꺼져도 다시 살릴 수 있게 하고, 메모리 표(memtable)에 넣으면 끝납니다. 디스크의 정렬된 파일은 메모리 표가 가득 찼을 때 한꺼번에 순차로 내려 쓰며, 이 파일은 다시 고치지 않습니다. '
        '파일이 쌓이면 백그라운드 컴팩션이 합쳐 옛 값과 툼스톤을 정리합니다. 디스크에는 덧붙이기와 순차 쓰기만 생기므로 쓰기가 빠르고, 그 값은 읽기와 컴팩션이 치릅니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 번호가 큰 파일부터 'grep "^키 "' 로 찾고, 찾으면 멈춘다. 키 뒤에 빈칸까지 적어야 user:7 이 user:70 과 섞이지 않는다
cat > /srv/lab/lsm/get.sh <<'EOF'
#!/bin/bash
for n in 4 3 2 1; do
  line=$(grep "^$1 " /srv/lab/lsm/sst-$n.sst 2>/dev/null)
  if [ -n "$line" ]; then break; fi
done
value=${line#* }
if [ -z "$line" ] || [ "$value" = "-" ]; then echo 없음; else echo "$value"; fi
EOF

# 지워진 키와 살아 있는 키를 하나씩 읽어 본다
bash /srv/lab/lsm/get.sh user:10
bash /srv/lab/lsm/get.sh user:107

# ${line#* } 는 첫 빈칸까지 떼고 남은 값이다. 쓰기는 덧붙이기만 하므로 같은 키가 여러 파일에 있을 수 있다. 읽기는 최신부터 보고 처음 만난 값에서 멈춘다.
# 없는 키는 모든 파일을 다 봐야 하므로 비싸다. 실제 엔진은 파일마다 블룸 필터를 두어 '이 파일에는 확실히 없다' 를 디스크를 읽지 않고 안다''',
    2: '''cd /srv/lab/lsm

# 최신 파일부터 이어 붙이고, 키마다 처음 나온 줄만 남긴다 (awk '!seen[$1]++' 는 첫 칸이 처음 나온 줄만 통과시키는 관용구다)
cat sst-3.sst sst-2.sst sst-1.sst | awk '!seen[$1]++' > /tmp/newest.txt

# 툼스톤(값이 - 인 줄)을 버리고 키 순서로 정렬한다
grep -v ' -$' /tmp/newest.txt | LC_ALL=C sort -k1,1 > compacted.sst
wc -l *.sst

# 키마다 최신 값만 남기고 툼스톤을 버리니 파일이 작아지고, 읽기는 파일 하나만 보면 된다.
# 가장 오래된 파일까지 모두 합쳤으므로 그보다 오래된 곳에 옛 값이 없다. 그래서 툼스톤을 버려도 된다''',
    3: '''cd /srv/lab/lsm

# 2번과 같지만 툼스톤을 버리지 않는다. 더 오래된 sst-1 에 그 키의 옛 값이 남아 있기 때문이다
cat sst-3.sst sst-2.sst | awk '!seen[$1]++' | LC_ALL=C sort -k1,1 > sst-23.sst
rm sst-2.sst sst-3.sst
ls

# 일부 파일만 합칠 때 툼스톤을 버리면, 더 오래된 파일에 남은 옛 값이 다시 보인다(지운 데이터 되살아남).
# 툼스톤은 그 키의 옛 값을 가진 가장 오래된 파일까지 합쳐질 때까지 남는다. 삭제가 많은 표가 오히려 무거워지는 이유다.
# Cassandra 는 여기에 복제본 사이의 삭제 전파까지 기다리려고 툼스톤을 일정 기간(gc_grace_seconds) 지우지 않는다''',
})

if __name__ == '__main__':
    preview(b)
