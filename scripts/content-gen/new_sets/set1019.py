import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1019: 미들웨어 단원 22 쉬운 실습 — 퀴즈 71(Elasticsearch ILM 운영) 뒤, 퀴즈 76 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 미들웨어 분야 실습 비율 23%. 번호 1000~1059 는 실습 비중 보강 세트용.
# 샌드박스 linux: Elasticsearch 는 없다. ILM explain 응답·정책 JSON·_cat/shards 출력을 읽고 고치는 방식이다(실습 112·113 과 같은 방식).
#   값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 112(health·docs.count·검색 JSON·_bulk), 113(미할당 샤드·allocation explain·읽기 전용 블록·오래된 인덱스 삭제 명령). ILM 실습은 없었다.
# 새 각도(71 의 내용): ILM 이 ERROR 단계에서 멈춘 인덱스, 보관 기간 바꾸기(delete 단계 min_age), 복제까지 넣은 디스크 계산, 너무 큰 primary 샤드.

E = "/srv/es"
PREP = f"rm -rf {E} /tmp/*.txt /var/tmp/.lab_answer; mkdir -p {E}"

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def same_lines(f):
    return '[ -s /var/tmp/.lab_answer ] && [ "$(tr -s " \\t" "\\n" < ' + f + ' | grep . | sort | tr "\\n" " ")" = "$(grep . /var/tmp/.lab_answer | sort | tr "\\n" " ")" ]'

def first_line(f, n=1):
    return f'[ -s /var/tmp/.lab_answer ] && [ "$(grep . {f} | sed -n {n}p | tr -d " \\t")" = "$(sed -n {n}p /var/tmp/.lab_answer)" ] && [ "$(grep -c . {f})" = 1 ]'

# 1: GET logs-*/_ilm/explain 응답. ERROR 단계인 인덱스가 무작위다
EXPLAIN = PREP + "; awk '" + r'''
BEGIN{ srand(); n=6; k=int(rand()*n)+1; ans=""; f="/srv/es/ilm-explain.json";
  split("warm warm warm hot hot hot", PH, " "); split("complete complete forcemerge complete complete rollover", AC, " "); split("complete complete segment-count complete complete check-rollover-ready", ST, " ");
  printf "{\n  \"indices\" : {\n" > f;
  for(i=1;i<=n;i++){ name=sprintf("logs-app-2026.11.%02d-%06d", 20+i, i); err=(i==k || rand()<0.25);
    if(err){ ph="hot"; ac="rollover"; st="ERROR"; fs=(rand()<0.5)? "check-rollover-ready" : "attempt-rollover" } else { ph=PH[i]; ac=AC[i]; st=ST[i]; fs="" }
    printf "    \"%s\" : {\n      \"index\" : \"%s\",\n      \"managed\" : true,\n      \"policy\" : \"logs-default\",\n      \"phase\" : \"%s\",\n      \"action\" : \"%s\",\n      \"step\" : \"%s\"", name, name, ph, ac, st > f;
    if(err) printf ",\n      \"failed_step\" : \"%s\",\n      \"step_info\" : {\n        \"type\" : \"illegal_argument_exception\",\n        \"reason\" : \"setting [index.lifecycle.rollover_alias] for index [%s] is empty or not defined\"\n      }", fs, name > f;
    printf "\n    }%s\n", (i<n)? "," : "" > f;
    if(err) ans=ans name "\n" }
  printf "  }\n}\n" > f; printf "%s", ans > "/var/tmp/.lab_answer" }' '''

POLICY = """{
  "policy": {
    "phases": {
      "hot": {
        "min_age": "0ms",
        "actions": {
          "rollover": { "max_age": "1d", "max_primary_shard_size": "50gb" }
        }
      },
      "warm": {
        "min_age": "7d",
        "actions": {
          "forcemerge": { "max_num_segments": 1 }
        }
      },
      "delete": {
        "min_age": "90d",
        "actions": {
          "delete": {}
        }
      }
    }
  }
}
"""
S2 = PREP + "; " + put(f"{E}/logs-policy.json", POLICY)
PL = 'perl -MJSON::PP -e \'local $/; open F, "<", "' + E + '/logs-policy.json" or die; my $d = decode_json(<F>); my $p = $d->{policy}{phases}; '

# 3: 디스크 계산
CAP = PREP + "; awk '" + r'''
BEGIN{ srand(); g=40+int(rand()*160); d=(rand()<0.5)? 14 : 30; r=1+int(rand()*2);
  printf "하루 색인량(primary 기준): %d GB\n보관 기간: %d 일\nreplica 수: %d\n", g, d, r > "/srv/es/plan.txt";
  print g*d*(1+r) > "/var/tmp/.lab_answer" }' '''

# 4: _cat/shards 출력. primary 가 50gb 를 넘는 인덱스
SHARDS = PREP + "; awk '" + r'''
BEGIN{ srand(); k=int(rand()*5)+1; ans=""; f="/srv/es/cat-shards.txt";
  printf "%-28s %-5s %-7s %-7s %-10s %-8s %-14s %s\n", "index", "shard", "prirep", "state", "docs", "store", "ip", "node" > f;
  for(i=1;i<=5;i++){ name=sprintf("metrics-2026.11.%02d", 24+i); big=(i==k || rand()<0.2);
    for(s=0;s<2;s++){ sz=big? 55+rand()*40 : 8+rand()*35; if(big && s==1) sz=20+rand()*20;
      for(r=0;r<2;r++) printf "%-28s %-5d %-7s %-7s %-10d %-8s %-14s %s\n", name, s, (r==0)? "p" : "r", "STARTED", int(sz*1800000), sprintf("%.1fgb", sz), "10.0.4." (11+(s+r+i)%3), "es-data-" ((s+r+i)%3+1) > f }
    if(big) ans=ans name "\n" }
  printf "%s", ans > "/var/tmp/.lab_answer" }' '''

b = SetBuilder(1019, 'Elasticsearch ILM 운영 손연습: ERROR 에서 멈춘 인덱스, 보관 기간 바꾸기, 복제까지 넣은 디스크 계산, 너무 큰 샤드',
               '앞 퀴즈에서 본 ILM(인덱스 수명 관리)과 샤드 운영을 실제 응답과 정책 파일로 다뤄 봅니다. 이 실습 환경에는 Elasticsearch 가 없어서, API 응답과 같은 꼴의 파일을 읽고 고칩니다.',
               'linux', 'Elasticsearch', 153, 0, '🗂️',
               [{"title": "Elasticsearch ILM", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/index-lifecycle-management.html"}, {"title": "샤드 크기 정하기", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/size-your-shards.html"}], 1019)
b.use_case = '로그 인덱스가 지워지지 않고 쌓일 때, 보관 기간을 바꿀 때, 로그 클러스터의 디스크를 정할 때, 샤드가 너무 커서 복구가 느릴 때 써요.'

# 1
b.nt('ILM 이 멈춘 인덱스 찾기',
     f'로그 인덱스가 넘어가지(rollover) 않고 한 인덱스에 계속 쌓입니다. ILM 이 인덱스마다 어디까지 진행했는지 묻는 API 의 응답이 `{E}/ilm-explain.json` 에 있습니다. ILM 이 오류로 멈춘 인덱스 이름을 한 줄에 하나씩 `/tmp/ilm_error.txt` 에 쓰세요.',
     '인덱스마다 phase·action·step 이 있습니다. 오류로 멈추면 step 이 특별한 값이 되고 failed_step 과 step_info 가 붙습니다.',
     f"grep -E '\"index\"|\"step\"' {E}/ilm-explain.json\nawk -F'\"' '/\"index\" :/ {{i=$4}} /\"step\" : \"ERROR\"/ {{print i}}' {E}/ilm-explain.json > /tmp/ilm_error.txt\ncat /tmp/ilm_error.txt\n\n# step_info 의 원인(rollover_alias 가 없음)을 고친 뒤 POST 인덱스/_ilm/retry 로 다시 돌린다. 요즘은 데이터 스트림을 쓰면 rollover_alias 가 필요 없다",
     EXPLAIN,
     [chk('/tmp/ilm_error.txt 를 썼다', '[ -s /tmp/ilm_error.txt ]'),
      chk('멈춘 인덱스를 모두, 그것만 골랐다', same_lines('/tmp/ilm_error.txt'))])

# 2
b.nt('보관 기간을 30일로 줄이기',
     f'디스크가 모자라 로그 보관 기간을 줄이기로 했습니다. ILM 정책 `{E}/logs-policy.json` 을 고쳐, 인덱스가 넘어간 뒤 30일이 지나면 지워지게 하세요. 다른 단계와 동작은 그대로 둡니다. JSON 형식이 깨지면 안 됩니다.',
     '지우는 시점은 delete 단계의 min_age 로 정합니다. 시간 단위는 d(일)입니다.',
     f"grep -n min_age {E}/logs-policy.json\nsed -i 's/\"min_age\": \"90d\"/\"min_age\": \"30d\"/' {E}/logs-policy.json\ngrep -n min_age {E}/logs-policy.json\n\n# 실제로는 PUT _ilm/policy/logs-default 에 이 JSON 을 보낸다. min_age 는 rollover 된 때부터 센다. 바뀐 정책은 이미 그 단계에 들어간 인덱스에도 다음 단계부터 적용된다",
     S2,
     [chk('JSON 형식이 맞다', PL + "exit 0' 2>/dev/null"),
      chk('넘어간 뒤 30일에 지운다', PL + "exit((($p->{delete}{min_age} // \"\") =~ /\\A(30d|720h)\\z/ && exists $p->{delete}{actions}{delete}) ? 0 : 1)'"),
      chk('hot·warm 단계는 그대로다', PL + "my $r = $p->{hot}{actions}{rollover}; exit((join(\",\", sort keys %$p) eq \"delete,hot,warm\" && $p->{hot}{min_age} eq \"0ms\" && $r->{max_age} eq \"1d\" && $r->{max_primary_shard_size} eq \"50gb\" && $p->{warm}{min_age} eq \"7d\" && $p->{warm}{actions}{forcemerge}{max_num_segments} == 1) ? 0 : 1)'")])

# 3
b.nt('로그 클러스터에 필요한 디스크',
     f'새 로그 클러스터의 디스크를 정하려 합니다. 계획이 `{E}/plan.txt` 에 있습니다. 보관 기간 동안 primary 와 replica 를 모두 담는 데 필요한 데이터 크기(GB)를 `/tmp/disk.txt` 에 숫자 하나로 쓰세요(여유 공간은 빼고 계산합니다).',
     'replica 는 primary 를 통째로 한 벌 더 두는 것입니다. replica 가 1 이면 두 벌, 2 이면 세 벌입니다.',
     f"cat {E}/plan.txt\nawk -F': ' '/색인량/ {{g=$2+0}} /보관/ {{d=$2+0}} /replica/ {{r=$2+0}} END {{print g*d*(1+r)}}' {E}/plan.txt > /tmp/disk.txt\ncat /tmp/disk.txt\n\n# 실제로는 디스크 워터마크(85%)와 merge·rollover 여유까지 생각해 이 값보다 30~40% 더 잡는다",
     CAP,
     [chk('/tmp/disk.txt 를 썼다', '[ -s /tmp/disk.txt ]'),
      chk('필요한 크기가 맞다', first_line('/tmp/disk.txt'))])

# 4
b.nt('너무 큰 샤드가 있는 인덱스',
     f'노드가 재시작한 뒤 샤드 복구가 몇 시간씩 걸립니다. 팀 기준은 "primary 샤드 하나가 50gb 를 넘지 않게"입니다. `GET _cat/shards/metrics-*?v` 출력이 `{E}/cat-shards.txt` 에 있습니다. 기준을 넘는 primary 샤드가 있는 인덱스 이름을 한 줄에 하나씩 `/tmp/bigshard.txt` 에 쓰세요.',
     'prirep 칸이 p 인 줄만 보세요. store 칸의 gb 를 숫자로 바꿔 50 과 비교합니다.',
     f"awk 'NR>1 && $3==\"p\" && $6+0 > 50 {{print $1}}' {E}/cat-shards.txt | sort -u > /tmp/bigshard.txt\ncat /tmp/bigshard.txt\n\n# 샤드가 크면 복구·재배치가 오래 걸린다. 다음 인덱스부터 rollover 의 max_primary_shard_size 를 낮추거나 primary 수를 늘린다. 이미 만든 인덱스는 _split 으로 나눌 수 있다",
     SHARDS,
     [chk('/tmp/bigshard.txt 를 썼다', '[ -s /tmp/bigshard.txt ]'),
      chk('기준을 넘는 인덱스를 모두, 그것만 골랐다', '[ -s /var/tmp/.lab_answer ] && [ "$(tr -s " \\t" "\\n" < /tmp/bigshard.txt | grep . | sort -u | tr "\\n" " ")" = "$(sort /var/tmp/.lab_answer | tr "\\n" " ")" ]')])

b.choice('min_age 를 세는 기준',
         'ILM 정책에 rollover 를 쓰고 delete 단계 min_age 를 30d 로 두었습니다. 인덱스는 언제 지워질까요?',
         'rollover 를 쓰는 정책에서는 기준 시각이 인덱스를 만든 때가 아닙니다.',
         ['rollover 로 넘어간 때부터 30일 뒤', '인덱스를 만든 때부터 30일 뒤', '마지막 문서를 넣은 때부터 30일 뒤', '정책을 붙인 때부터 30일 뒤'], 0,
         'rollover 를 쓰면 min_age 는 그 인덱스가 넘어간(더 이상 쓰지 않게 된) 때부터 셉니다. 그래서 한 인덱스에 하루치를 쓰고 30d 로 두면 데이터는 약 31일 동안 남습니다. rollover 를 쓰지 않으면 인덱스를 만든 때부터 셉니다.')

b.fill('ILM 진행 상태 보기',
       '로그 인덱스들이 지금 어느 ILM 단계에 있고 오류가 있는지 보려 합니다. 빈칸을 고르세요.',
       '상태 한 줄이 아니라 인덱스마다 단계와 오류 원인을 보여 주는 API 입니다.',
       'GET logs-*/_ilm/{0}',
       ['explain', 'status', 'policy', 'retry'], [0],
       '`GET 인덱스/_ilm/explain` 은 인덱스마다 phase·action·step 과 오류(step_info)를 보여 줍니다. `_ilm/status` 는 ILM 전체가 돌고 있는지, `_ilm/policy` 는 정책 내용, `POST 인덱스/_ilm/retry` 는 ERROR 에서 다시 시도입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 인덱스마다 어디서 멈췄는지만 추려 본다
grep -E '"index"|"step"|"reason"' /srv/es/ilm-explain.json

# "step" 이 ERROR 인 것 바로 위의 "index" 값을 적는다

cat > /tmp/ilm_error.txt <<'EOF'
logs-app-2026.11.23-000003
logs-app-2026.11.26-000006
EOF

# step_info 의 원인(rollover_alias 가 없음)을 고친 뒤 POST 인덱스/_ilm/retry 로 다시 돌린다. 요즘은 데이터 스트림을 쓰면 rollover_alias 가 필요 없다''',
    2: '''grep -n min_age /srv/es/logs-policy.json

# 넘어간(rollover) 뒤 지우기까지의 기간은 delete 단계의 min_age 다
```edit /srv/es/logs-policy.json
       "delete": {
-        "min_age": "90d",
+        "min_age": "30d",
         "actions": {
```

grep -n min_age /srv/es/logs-policy.json

# 실제로는 PUT _ilm/policy/logs-default 에 이 JSON 을 보낸다. min_age 는 rollover 된 때부터 센다. 바뀐 정책은 이미 그 단계에 들어간 인덱스에도 다음 단계부터 적용된다''',
    3: EX + '''cat /srv/es/plan.txt

# 하루 양 x 보관 일수 x 복사본 수(primary 1개 + replica 수. 여기서는 1 + 1 = 2)
echo $((114 * 30 * 2))

echo 6840 > /tmp/disk.txt

# 실제로는 디스크 워터마크(85%)와 merge·rollover 여유까지 생각해 이 값보다 30~40% 더 잡는다''',
    4: EX + '''# primary(p) 샤드만 본다. store 열이 크기다
grep ' p ' /srv/es/cat-shards.txt

# 50gb 를 넘는 줄의 인덱스 이름을 적는다

cat > /tmp/bigshard.txt <<'EOF'
metrics-2026.11.27
metrics-2026.11.29
EOF

# 샤드가 크면 복구·재배치가 오래 걸린다. 다음 인덱스부터 rollover 의 max_primary_shard_size 를 낮추거나 primary 수를 늘린다. 이미 만든 인덱스는 _split 으로 나눌 수 있다''',
})

if __name__ == '__main__':
    preview(b)
