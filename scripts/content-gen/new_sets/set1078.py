import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1078: 시스템 설계 단원 90(검색) 실습 2 — 작은 검색 엔진의 순위·자동 완성·동의어·권한을 셸로 직접 만든다. 874 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 90 은 17%(퀴즈 872·873, 실습 874).
# 비교한 세트: 872(따로 둘까·늦은 반영·자동 완성·한국어 단어 나누기 퀴즈), 873(엉뚱한 순서·오타와 다른 말·볼 수 없는 문서·엔진이 멈출 때 퀴즈),
#   874(색인에서 찾기·두 단어 모두 든 문서·고친 문서의 색인), 1019(미들웨어: ES ILM).
#   겹치지 않게: 873 이 퀴즈로 다룬 "엉뚱한 순서", "다른 말", "볼 수 없는 문서" 를 실습으로 만든다(TF-IDF 순위, 동의어 확장, 권한을 먼저 거른 뒤 상위 N),
#   872 의 자동 완성을 검색 기록의 인기순·금칙어 제외로 만든다. 874 의 색인 만들기·AND 검색은 다시 하지 않는다.
# 샌드박스 linux(etude-linux, mawk). 문서는 영어 소문자 단어로 만든다(mawk 는 바이트 단위라 한글 단어 나누기는 다루지 않는다).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(body='', files=()):
    s = "rm -rf /srv/lab /srv/.lab* /tmp/*.txt; mkdir -p /srv/lab"
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    if body:
        s += '; ' + put('/srv/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + "; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]"
    return s

RND = "$(od -An -tu4 -N4 /dev/urandom | tr -d ' ')"
VOCAB = "server cache queue disk memory network latency deploy config backup index shard replica log metric alert user login token session error retry pool thread lock"

b = SetBuilder(1078, '검색 실습 2: 단어의 무게로 순위 매기기, 인기순 자동 완성, 동의어로 넓히기, 볼 수 있는 문서만 상위 10개',
               '작은 검색 엔진을 셸로 직접 만들며 검색 품질 문제를 고칩니다. 흔한 단어와 드문 단어의 무게(TF-IDF)로 순위를 매기고, 검색 기록으로 인기순 자동 완성을 만들고, '
               '동의어 사전으로 "k8s" 를 찾아도 "kubernetes" 문서가 나오게 하고, 권한을 먼저 걸러야 상위 10개가 비지 않는다는 것을 확인합니다.',
               'linux', '시스템 설계', 90, 0, '🔎',
               [{"title": "tf–idf", "url": "https://en.wikipedia.org/wiki/Tf%E2%80%93idf"},
                {"title": "Elasticsearch: Synonym token filter", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/analysis-synonym-tokenfilter.html"},
                {"title": "Elasticsearch: Filter search results", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/filter-search-results.html"}], 1078)
b.use_case = '검색 결과 순서가 이상하거나, 자동 완성이 엉뚱하거나, 다른 말로 찾으면 안 나오거나, 결과가 3개만 보일 때 원인을 짚고 고칠 수 있어요.'

# 1 TF-IDF
S1 = setup(r'''awk -v s=''' + RND + r''' -v V="''' + VOCAB + r'''" 'BEGIN{srand(s); n=split(V, w, " ")
  for(d=1; d<=300; d++){ line=d; k=8+int(rand()*13)
    for(i=0;i<k;i++){ r=rand(); t=(r<0.25)?"redis":(r<0.27)?"timeout":w[1+int(rand()*n)]; line=line " " t }
    print line } }' > docs.txt
awk -v q="redis timeout" 'BEGIN{nq=split(q, Q, " ")} {N++; delete seen; for(i=2;i<=NF;i++){ tf[$1, $i]++; if(!($i in seen)){ seen[$i]=1; df[$i]++ } } ids[N]=$1}
  END{ for(j=1;j<=N;j++){ d=ids[j]; s=0; for(k=1;k<=nq;k++) if(df[Q[k]]>0) s+=tf[d, Q[k]]*log(N/df[Q[k]]); if(s>0) printf "%s %.10f\n", d, s } }' docs.txt | sort -k2,2gr -k1,1n | head -3 | cut -d" " -f1 > /srv/.lab_ans
''')
b.nt('흔한 단어와 드문 단어의 무게를 달리해 순위 매기기(TF-IDF)',
     '`/srv/lab/docs.txt` 는 문서 300개입니다(한 줄에 `문서번호 단어 단어 ...`). 지금 검색은 `redis timeout` 을 찾으면 두 단어가 **몇 번 나왔는지 합**으로 순위를 매겨서, 거의 모든 문서에 나오는 `redis` 를 많이 쓴 문서만 위로 올라옵니다. 정작 드문 `timeout` 이 든 문서는 묻힙니다.\n\n'
     '단어마다 무게를 주는 TF-IDF 로 순위를 매기세요. 문서 d 의 점수 = Σ(질의 단어 t) tf(t,d) × ln(N / df(t)). tf 는 그 문서에서 t 가 나온 횟수, N 은 전체 문서 수, df 는 t 가 한 번이라도 나온 문서 수입니다. '
     '`redis timeout` 의 **상위 3개 문서 번호**를 점수 높은 순으로 한 줄에 하나씩 `/tmp/top3.txt` 에 쓰세요. 점수가 같으면 문서 번호가 작은 쪽이 먼저입니다.',
     '`awk` 로 한 번 읽으며 `tf[문서, 단어]++` 와 문서마다 처음 본 단어의 `df[단어]++` 를 셉니다(`delete seen` 으로 문서마다 초기화). `END` 에서 문서마다 점수를 내고 `sort -k2,2gr -k1,1n | head -3` 합니다. awk 의 `log` 는 자연로그입니다.',
     "awk -v q='redis timeout' 'BEGIN {nq = split(q, Q, \" \")}\n"
     "  {N++; ids[N] = $1; delete seen; for (i = 2; i <= NF; i++) {tf[$1, $i]++; if (!($i in seen)) {seen[$i] = 1; df[$i]++}}}\n"
     "  END {for (j = 1; j <= N; j++) {d = ids[j]; s = 0; for (k = 1; k <= nq; k++) if (df[Q[k]] > 0) s += tf[d, Q[k]] * log(N / df[Q[k]]); if (s > 0) print d, s}}' /srv/lab/docs.txt \\\n"
     "  | sort -k2,2gr -k1,1n | head -3 | cut -d' ' -f1 > /tmp/top3.txt; cat /tmp/top3.txt\n\n"
     "# 거의 모든 문서에 나오는 단어는 ln(N/df) 가 0 에 가까워 순위에 힘을 못 쓰고, 드문 단어가 순위를 정한다. 실제 검색 엔진은 문서 길이까지 고려한 BM25 를 쓴다",
     S1, [chk('상위 3개 문서가 맞다', '[ "$(grep . /tmp/top3.txt 2>/dev/null | tr -d " " | paste -sd,)" = "$(paste -sd, /srv/.lab_ans)" ]')])

# 2 자동 완성
SUG2 = "#!/bin/sh\n# 자동 완성. 사용: suggest.sh 앞글자 → 후보를 한 줄에 하나씩\ngrep \"^$1\" /srv/lab/queries.log | sort -u | head -5\n"
S2 = setup(r'''awk -v s=''' + RND + r''' 'BEGIN{srand(s); split("redis redis cluster redis timeout redshift red hat reddit redux react recipe reset password rest api retry policy region list kill process kubectl logs kafka lag kernel panic", T, " ")
  n=split("redis|redis cluster|redis timeout|redshift|red hat|reddit|redux|react|recipe|reset password|rest api|retry policy|region list|kill process|kubectl logs|kafka lag|kernel panic|kill bill|redline|kafka|kubectl", U, "|")
  for(i=1;i<=n;i++) wt[i]=1+int(rand()*60)
  for(k=0;k<4000;k++){ i=1+int(rand()*n); if(rand()*60 < wt[i]) print U[i] } }' > queries.log
printf 'reddit\nkill bill\n' > blocked.txt
''', [('suggest.sh', SUG2)])
EXP2 = ("e=$(grep \"^$p\" /srv/lab/queries.log | grep -vxF -f /srv/lab/blocked.txt | sort | uniq -c | awk '{c=$1; $1=\"\"; sub(/^ /, \"\"); print c \"\\t\" $0}' | sort -t\"$(printf '\\t')\" -k1,1nr -k2,2 | head -5 | cut -f2); "
        "g=$(/srv/lab/suggest.sh \"$p\" 2>/dev/null); [ -n \"$e\" ] && [ \"$g\" = \"$e\" ]")
b.nt('검색 기록으로 인기순 자동 완성, 금칙어는 빼고',
     '`/srv/lab/suggest.sh 앞글자` 가 자동 완성 후보를 내는데, 지금은 가나다순 5개라 많이 찾는 말이 안 보입니다. 검색 기록 `/srv/lab/queries.log` 에는 검색어가 한 줄에 하나씩(찾을 때마다 한 줄) 있습니다.\n\n'
     '`suggest.sh` 를 고쳐서 앞글자로 **시작하는** 검색어를 **많이 찾은 순**으로 최대 5개, 검색어만 한 줄에 하나씩 출력하세요. 횟수가 같으면 가나다순(`sort` 기본 순서)입니다. `/srv/lab/blocked.txt` 에 있는 검색어(한 줄에 하나, 줄 전체가 같을 때)는 빼야 합니다. 검색어에는 띄어쓰기가 들어 있을 수 있습니다.',
     '`grep "^$1"` 로 고르고, `grep -vxF -f blocked.txt` 로 금칙어 줄을 뺀 뒤, `sort | uniq -c` 로 셉니다. 띄어쓰기 때문에 `uniq -c` 결과를 `횟수<탭>검색어` 로 바꿔 두면 `sort -t"<탭>" -k1,1nr -k2,2` 로 정렬하기 쉽습니다.',
     "cat > /srv/lab/suggest.sh <<'EOF'\n#!/bin/sh\nT=$(printf '\\t')\ngrep \"^$1\" /srv/lab/queries.log | grep -vxF -f /srv/lab/blocked.txt | sort | uniq -c \\\n"
     "  | awk '{c = $1; $1 = \"\"; sub(/^ /, \"\"); print c \"\\t\" $0}' | sort -t\"$T\" -k1,1nr -k2,2 | head -5 | cut -f2\nEOF\n"
     "/srv/lab/suggest.sh red; /srv/lab/suggest.sh k\n\n"
     "# 자동 완성은 '입력한 사람들이 실제로 많이 찾은 것' 을 보여 줄 때 쓸모가 있다. 금칙어·개인정보가 섞인 검색어는 빼고, 실제 서비스에서는 미리 집계한 결과를 캐시해 둔다",
     S2,
     [chk("'red' 로 시작하는 인기 검색어 5개가 맞다", 'p=red; ' + EXP2),
      chk("'k' 로 시작하는 인기 검색어(금칙어 제외)가 맞다", 'p=k; ' + EXP2),
      chk('금칙어는 나오지 않는다', '! /srv/lab/suggest.sh redd 2>/dev/null | grep -qx reddit && ! /srv/lab/suggest.sh kill 2>/dev/null | grep -qx "kill bill" && /srv/lab/suggest.sh kill 2>/dev/null | grep -qx "kill process"')])

# 3 동의어
SEARCH3 = "#!/bin/sh\n# 단어 하나로 찾아 문서 번호를 작은 순으로. 사용: search.sh 단어\nawk -v w=\"$1\" '{for(i=2;i<=NF;i++) if($i==w){print $1; next}}' /srv/lab/docs.txt\n"
S3 = setup(r'''awk -v s=''' + RND + r''' 'BEGIN{srand(s); split("k8s kubernetes kube db database pg postgres postgresql mq queue broker vm instance server log metric alert disk", w, " ")
  for(d=1; d<=200; d++){ line=d; k=3+int(rand()*4); for(i=0;i<k;i++) line=line " " w[1+int(rand()*18)]; print line } }' > docs.txt
printf 'k8s kubernetes kube\ndb database\npg postgres postgresql\nmq queue broker\n' > synonyms.txt
''', [('search.sh', SEARCH3)])
def exp3(word, group):
    pat = '||'.join(f'$i=="{g}"' for g in group)
    return (f'e=$(awk \'{{for(i=2;i<=NF;i++) if({pat}){{print $1; next}}}}\' /srv/lab/docs.txt | sort -n | paste -sd,); '
            f'g=$(/srv/lab/search.sh {word} 2>/dev/null | sort -n | uniq | paste -sd,); [ -n "$e" ] && [ "$g" = "$e" ] && '
            f'[ "$(/srv/lab/search.sh {word} 2>/dev/null | wc -l)" = "$(echo "$e" | tr , "\\n" | wc -l)" ]')
b.nt('동의어 사전으로 검색 넓히기: k8s 로 찾아도 kubernetes 문서까지',
     '`/srv/lab/search.sh 단어` 는 그 단어가 든 문서 번호를 냅니다. 사용자가 `k8s` 로 찾으면 `kubernetes` 라고 쓴 문서가 안 나온다는 불만이 많습니다. 동의어 사전 `/srv/lab/synonyms.txt` 는 한 줄이 한 묶음입니다(같은 줄의 단어는 같은 뜻).\n\n'
     '`search.sh` 를 고쳐서 찾는 단어가 사전의 어느 묶음에 있으면 **그 묶음의 단어 중 하나라도 든 문서**를 모두 내게 하세요. 사전에 없는 단어는 지금처럼 그 단어만 찾습니다. 문서 번호는 **겹치지 않게** 한 줄에 하나씩 냅니다.',
     '`grep -w 단어 사전파일` 이 그 단어가 든 묶음 한 줄을 줍니다. 없으면 그 단어 하나만 씁니다. `grep -wE "k8s|kubernetes|kube" 파일` 은 셋 가운데 하나라도 든 줄을 찾으니, 묶음의 공백을 `tr` 로 `|` 로 바꿔 넣으면 됩니다. 문서 번호는 줄의 첫 칸이라 `cut -d" " -f1` 로 뽑습니다.',
     "cat > /srv/lab/search.sh <<'EOF'\n#!/bin/sh\nawk -v w=\"$1\" 'NR == FNR {for (i = 1; i <= NF; i++) if ($i == w) for (j = 1; j <= NF; j++) want[$j] = 1; next}\n"
     "  FNR == 1 {want[w] = 1}\n  {for (i = 2; i <= NF; i++) if ($i in want) {print $1; next}}' /srv/lab/synonyms.txt /srv/lab/docs.txt\nEOF\n"
     "/srv/lab/search.sh k8s | wc -l; /srv/lab/search.sh kubernetes | wc -l; /srv/lab/search.sh disk | wc -l\n\n"
     "# 검색 엔진은 색인할 때나 찾을 때 동의어를 펼친다. 찾을 때 펼치면 사전을 바꿔도 다시 색인할 필요가 없다. 묶음이 너무 넓으면(예: 'server' 와 'instance') 엉뚱한 문서가 섞이니 사전을 좁게 관리한다",
     S3,
     [chk('k8s 로 찾으면 kubernetes·kube 문서까지 나온다', exp3('k8s', ['k8s', 'kubernetes', 'kube'])),
      chk('postgresql 로 찾아도 pg·postgres 문서가 나온다', exp3('postgresql', ['pg', 'postgres', 'postgresql'])),
      chk('사전에 없는 단어는 그 단어만 찾는다', exp3('disk', ['disk']))])

# 4 권한
SEARCH4 = ("#!/bin/sh\n# 사용: search.sh 사용자 단어 → 상위 10개 문서 번호(그 단어가 많이 나온 순, 같으면 번호 작은 순)\n"
           "awk -v w=\"$2\" '{c=0; for(i=3;i<=NF;i++) if($i==w) c++; if(c>0) print $1, c}' /srv/lab/docs.txt | sort -k2,2nr -k1,1n | head -10 | cut -d' ' -f1 > /tmp/.top\n"
           "teams=$(grep \"^$1 \" /srv/lab/members.txt | cut -d' ' -f2-)\n"
           "for d in $(cat /tmp/.top); do t=$(awk -v d=$d '$1==d {print $2}' /srv/lab/docs.txt); for x in $teams; do [ \"$x\" = \"$t\" ] && echo $d; done; done\n")
S4 = setup(r'''awk -v s=''' + RND + r''' 'BEGIN{srand(s); split("pay ops data hr", T, " "); split("incident deploy report budget salary cache", w, " ")
  for(d=1; d<=400; d++){ t=T[1+int(rand()*4)]; line=d " " t; k=4+int(rand()*8); for(i=0;i<k;i++) line=line " " w[1+int(rand()*6)]; print line } }' > docs.txt
printf 'mina ops\njun pay data\nsora hr\n' > members.txt
''', [('search.sh', SEARCH4)])
def exp4(user, word):
    return (f'teams=" $(grep "^{user} " /srv/lab/members.txt | cut -d" " -f2-) "; '
            f'e=$(awk -v w={word} -v T="$teams" \'index(T, " " $2 " ") {{c=0; for(i=3;i<=NF;i++) if($i==w) c++; if(c>0) print $1, c}}\' /srv/lab/docs.txt | sort -k2,2nr -k1,1n | head -10 | cut -d" " -f1 | paste -sd,); '
            f'g=$(/srv/lab/search.sh {user} {word} 2>/dev/null | paste -sd,); [ -n "$e" ] && [ "$g" = "$e" ]')
b.nt('볼 수 있는 문서만으로 상위 10개 채우기',
     '`/srv/lab/docs.txt` 의 문서는 팀마다 따로 있습니다(`문서번호 팀 단어 ...`). 사용자가 속한 팀은 `/srv/lab/members.txt`(`사용자 팀 팀 ...`)에 있고, 사용자는 자기 팀 문서만 볼 수 있습니다. `/srv/lab/search.sh 사용자 단어` 는 상위 10개를 보여 줘야 하는데, 결과가 2~3개뿐이라는 불만이 들어왔습니다.\n\n'
     '`search.sh` 를 고쳐서 **그 사용자가 볼 수 있는 문서 가운데** 단어가 많이 나온 순(같으면 번호 작은 순)으로 **10개를 채워** 내게 하세요(볼 수 있는 문서가 10개보다 적으면 있는 만큼). 볼 수 없는 문서는 하나도 나오면 안 됩니다.',
     '지금은 전체에서 상위 10개를 먼저 자르고 나서 권한으로 거르기 때문에 대부분이 빠집니다. 순서를 바꿔 **먼저 권한으로 거르고** 그다음 정렬해 10개를 자르세요. `awk -v T=" ops data "` 처럼 팀 목록을 넘기고 `index(T, " " $2 " ")` 로 확인할 수 있습니다.',
     "cat > /srv/lab/search.sh <<'EOF'\n#!/bin/sh\nteams=\" $(grep \"^$1 \" /srv/lab/members.txt | cut -d' ' -f2-) \"\n"
     "awk -v w=\"$2\" -v T=\"$teams\" 'index(T, \" \" $2 \" \") {c = 0; for (i = 3; i <= NF; i++) if ($i == w) c++; if (c > 0) print $1, c}' /srv/lab/docs.txt \\\n"
     "  | sort -k2,2nr -k1,1n | head -10 | cut -d' ' -f1\nEOF\n/srv/lab/search.sh mina incident; /srv/lab/search.sh jun salary | wc -l\n\n"
     "# 권한 필터를 상위 N 뒤에 걸면 결과가 비고, 페이지마다 개수가 들쭉날쭉하며, 개수로 남의 문서 존재를 짐작할 수도 있다. 검색 엔진에서는 권한 조건을 질의의 filter 로 넣어 순위 계산 전에 거른다",
     S4,
     [chk('mina 의 incident 검색이 볼 수 있는 상위 10개다', exp4('mina', 'incident')),
      chk('두 팀에 속한 jun 의 salary 검색도 맞다', exp4('jun', 'salary')),
      chk('볼 수 없는 문서는 나오지 않는다', 'for d in $(/srv/lab/search.sh sora budget 2>/dev/null); do [ "$(awk -v d=$d \'$1==d {print $2}\' /srv/lab/docs.txt)" = hr ] || exit 1; done; [ "$(/srv/lab/search.sh sora budget 2>/dev/null | wc -l)" = 10 ]')])

b.choice('IDF 가 거의 0 인 단어',
         '문서 10만 개 가운데 9만 9천 개에 `the` 가 들어 있습니다. TF-IDF 에서 `the` 의 무게 ln(N/df) 는 얼마쯤이고, 순위에 어떤 영향을 줄까요?',
         'ln(100000/99000) 을 어림해 보세요.',
         ['약 0.01 이라 순위에 거의 영향이 없다', '약 10 이라 순위를 크게 좌우한다', '정확히 1 이라 횟수만큼 점수를 더한다', '음수라 점수를 깎는다'], 0,
         'ln(100000/99000) ≈ 0.01 입니다. 거의 모든 문서에 나오는 단어는 문서를 구별하지 못하므로 무게가 0 에 가깝고, 드문 단어가 순위를 정합니다. 그래서 불용어를 따로 빼지 않아도 순위가 크게 흔들리지 않습니다.')

b.fill('권한은 순위 전에',
       'Elasticsearch 에서 사용자 팀으로 문서를 거르면서 점수 계산에는 영향을 주지 않으려 합니다. bool 질의의 어느 절에 팀 조건을 넣어야 할까요?',
       '점수를 매기지 않고 걸러내기만 하는 절입니다(결과가 캐시되기도 합니다).',
       '{"query": {"bool": {"must": {"match": {"body": "incident"}}, "{0}": {"terms": {"team": ["ops", "data"]}}}}}',
       ['filter', 'should', 'must_not', 'boost'], [0],
       '`filter` 절은 조건에 맞지 않는 문서를 빼되 점수에는 관여하지 않습니다. 권한 조건을 여기에 두면 순위 계산 전에 걸러져 상위 N 이 볼 수 있는 문서로 채워집니다. `should` 는 점수를 올릴 뿐 거르지 않고, `must_not` 은 반대로 그 팀을 뺍니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 금칙어를 빼고(grep -vxF -f), 검색어마다 횟수를 세어(uniq -c) 많은 순으로 앞 5개를 준다. 가운데 awk 는 "횟수<탭>검색어" 로 모양만 바꾼다
```edit /srv/lab/suggest.sh
 # 자동 완성. 사용: suggest.sh 앞글자 → 후보를 한 줄에 하나씩
-grep "^$1" /srv/lab/queries.log | sort -u | head -5
+T=$(printf '\\t')
+grep "^$1" /srv/lab/queries.log | grep -vxF -f /srv/lab/blocked.txt | sort | uniq -c \\
+  | awk '{c = $1; $1 = ""; sub(/^ /, ""); print c "\\t" $0}' | sort -t"$T" -k1,1nr -k2,2 | head -5 | cut -f2
```

/srv/lab/suggest.sh red; /srv/lab/suggest.sh k

# 자동 완성은 '입력한 사람들이 실제로 많이 찾은 것' 을 보여 줄 때 쓸모가 있다. 금칙어·개인정보가 섞인 검색어는 빼고, 실제 서비스에서는 미리 집계한 결과를 캐시해 둔다''',
    3: '''# 사전에서 찾는 단어가 든 줄(같은 뜻 묶음)을 꺼낸다. 없으면 그 단어 하나만 쓴다. 단어 사이를 | 로 바꾸면 "이 가운데 아무거나" 를 찾는 grep 이 된다
```edit /srv/lab/search.sh
 # 단어 하나로 찾아 문서 번호를 작은 순으로. 사용: search.sh 단어
-awk -v w="$1" '{for(i=2;i<=NF;i++) if($i==w){print $1; next}}' /srv/lab/docs.txt
+words=$(grep -w -- "$1" /srv/lab/synonyms.txt || echo "$1")
+grep -wE -- "$(echo "$words" | tr ' ' '|')" /srv/lab/docs.txt | cut -d' ' -f1
```

/srv/lab/search.sh k8s | wc -l; /srv/lab/search.sh kubernetes | wc -l; /srv/lab/search.sh disk | wc -l

# 검색 엔진은 색인할 때나 찾을 때 동의어를 펼친다. 찾을 때 펼치면 사전을 바꿔도 다시 색인할 필요가 없다. 묶음이 너무 넓으면(예: 'server' 와 'instance') 엉뚱한 문서가 섞이니 사전을 좁게 관리한다''',
    4: '''# 상위 10개를 뽑은 뒤 거르지 말고, 이 사용자의 팀이 볼 수 있는 문서만 센 다음에 상위 10개를 뽑는다
```edit /srv/lab/search.sh
 # 사용: search.sh 사용자 단어 → 상위 10개 문서 번호(그 단어가 많이 나온 순, 같으면 번호 작은 순)
-awk -v w="$2" '{c=0; for(i=3;i<=NF;i++) if($i==w) c++; if(c>0) print $1, c}' /srv/lab/docs.txt | sort -k2,2nr -k1,1n | head -10 | cut -d' ' -f1 > /tmp/.top
-teams=$(grep "^$1 " /srv/lab/members.txt | cut -d' ' -f2-)
-for d in $(cat /tmp/.top); do t=$(awk -v d=$d '$1==d {print $2}' /srv/lab/docs.txt); for x in $teams; do [ "$x" = "$t" ] && echo $d; done; done
+teams=" $(grep "^$1 " /srv/lab/members.txt | cut -d' ' -f2-) "
+awk -v w="$2" -v T="$teams" 'index(T, " " $2 " ") {c = 0; for (i = 3; i <= NF; i++) if ($i == w) c++; if (c > 0) print $1, c}' /srv/lab/docs.txt \\
+  | sort -k2,2nr -k1,1n | head -10 | cut -d' ' -f1
```

/srv/lab/search.sh mina incident; /srv/lab/search.sh jun salary | wc -l

# 권한 필터를 상위 N 뒤에 걸면 결과가 비고, 페이지마다 개수가 들쭉날쭉하며, 개수로 남의 문서 존재를 짐작할 수도 있다. 검색 엔진에서는 권한 조건을 질의의 filter 로 넣어 순위 계산 전에 거른다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/lab/tfidf.sh', runs=['sh /srv/lab/tfidf.sh redis timeout > /tmp/top3.txt; cat /tmp/top3.txt'], run=True, hint='awk 의 배열은 `배열[이름]++` 으로 1씩 셉니다. `이름 in 배열` 은 그 칸이 있는지 보고, 앞에 `!` 를 붙이면 반대입니다. awk 의 `log` 는 자연로그입니다.', code=r'''
#!/bin/sh
# TF-IDF 로 순위를 매겨 상위 3개 문서 번호를 찍는다. 사용: sh tfidf.sh 단어 단어 ...
awk -v q="$*" '
  BEGIN { nq = split(q, Q, " ") }          # 질의 단어 Q[1], Q[2], ...
  {
    N++; ids[N] = $1                       # 문서 수 N 과 문서 번호
    delete seen                            # 이 문서에서 이미 본 단어(문서마다 비운다)
    for (i = 2; i <= NF; i++) {            # 둘째 칸부터 단어
      #[ 이 문서($1)에서 단어 $i 가 나온 횟수 tf[$1, $i] 를 1 올린다
      tf[$1, $i]++
      #]
      #[ 이 문서에서 처음 본 단어면(seen 에 없으면) seen 에 적고 df[$i] 를 1 올린다
      #> df 는 나온 횟수가 아니라 단어가 든 문서의 수라, 문서마다 한 번만 센다
      if (!($i in seen)) { seen[$i] = 1; df[$i]++ }
      #]
    }
  }
  END {
    for (j = 1; j <= N; j++) {
      s = 0                                # 문서 ids[j] 의 점수
      for (k = 1; k <= nq; k++) {
        w = Q[k]
        #[ df[w] 가 0 보다 크면 s 에 tf[ids[j], w] x ln(N / df[w]) 를 더한다. awk 의 자연로그는 log()
        #> 거의 모든 문서에 있는 단어는 N / df 가 1 에 가까워 log 가 0 에 가깝다
        if (df[w] > 0) s += tf[ids[j], w] * log(N / df[w])
        #]
      }
      if (s > 0) print ids[j], s
    }
  }' /srv/lab/docs.txt | sort -k2,2gr -k1,1n | head -3 | cut -d' ' -f1
'''),
})

if __name__ == '__main__':
    preview(b)
