import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 874: 검색 첫 실습 (시스템 설계 새 단원 90, 2026-12-02 사용자 요청 "가장 자주 부딪히는 문제 순서로", "쉬운거부터 해도 좋습니다").
# 범위: docs/specs/spec_system_design_category.md "단원 추가 (2026-12-02)" 5번 행("실습은 grep·sort 로 역색인 흉내 정도"). 쉬운 실습 규칙(26회차): 과제 하나에 개념 하나, 첫 문장이 할 일, 힌트가 명령을 짚음, 풀이 1~3줄.
# 소재(상품 설명 파일)는 사용자가 정하지 않아 추정으로 골랐다.
# 비교한 세트:
#  - 872·873(검색 판단 퀴즈): 역색인·AND 검색·색인 동기화를 셸로 직접 만든다. 퀴즈 문항은 다시 묻지 않는다.
#  - 리눅스 분야의 grep·sort·comm·uniq 세트: 명령 자체가 아니라 "미리 만든 단어 → 문서 목록" 을 쓰는 검색 구조가 목표다.
# 새 각도: 1 문서를 훑지 말고 색인에서 찾기 2 두 단어 모두 든 문서(목록의 교집합) 3 문서를 고치면 그 문서의 색인도 고치기
# 단어는 띄어쓰기로만 나눈다(한국어 단어 나누기는 872:5 에서 다룸). 학습자는 root (etude-linux). 경로는 모두 절대 경로.
# 1번이 색인을 쓰는지는 채점이 docs 폴더를 잠시 치운 채 검색해 본다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

DOCS = {
    'p1': '빨간 운동화 가볍고 편한 러닝용',
    'p2': '검정 운동화 방수 등산용',
    'p3': '빨간 우산 가볍고 튼튼한',
    'p4': '검정 가방 방수 노트북용',
    'p5': '하얀 운동화 가볍고 통기성 좋은',
}

def up(t, files):
    D = f'/srv/lab/{t}'
    return (f"rm -rf {D}; mkdir -p {D}/docs; "
            + '; '.join(put(f'{D}/docs/{k}.txt', v + '\n') for k, v in DOCS.items()) + '; '
            + '; '.join(put(f'{D}/{n}', x) for n, x in files)
            + '; chmod +x ' + ' '.join(f'{D}/{n}' for n, _ in files))

BUILD = ("#!/bin/sh\n# 색인 만들기: 문서마다 단어를 뽑아 '단어 문서' 줄로 index.txt 에 정렬해 둔다. 사용: build.sh\n"
         "D=$(dirname \"$0\")\n"
         "for f in $D/docs/*.txt; do\n"
         "  id=$(basename $f .txt)\n"
         "  tr ' ' '\\n' < $f | grep -v '^$' | sort -u | sed \"s/$/ $id/\"\n"
         "done | sort > $D/index.txt\n")

b = SetBuilder(874, '검색 첫 실습: 문서를 훑지 말고 색인에서, 두 단어 모두 든 문서, 고친 문서의 색인',
               '상품 설명 파일 몇 개로 검색 엔진의 뼈대인 역색인(단어 → 그 단어가 든 문서 목록)을 직접 씁니다. 검색할 때 문서를 모두 훑던 스크립트를 색인에서 찾게 고치고, '
               '두 단어가 모두 든 문서를 목록의 교집합으로 찾고, 문서를 고칠 때 색인도 함께 고칩니다. `awk`·`sort`·`uniq` 같은 기본 명령만 씁니다.',
               'linux', '시스템 설계', 90, 838, '🔎',
               [{"title": "Inverted index (Wikipedia)", "url": "https://en.wikipedia.org/wiki/Inverted_index"},
                {"title": "GNU coreutils: uniq", "url": "https://www.gnu.org/software/coreutils/manual/html_node/uniq-invocation.html"}], 874)
b.use_case = '검색 엔진이 단어로 문서를 빨리 찾는 원리(역색인)와, 문서를 고칠 때 색인도 맞춰야 하는 까닭을 손으로 확인할 수 있어요.'

# ---------------------------------------------------------------- 1 색인에서 찾기
SEARCH1 = ("#!/bin/sh\n# 한 단어 검색: 그 단어가 든 문서 이름을 한 줄씩 출력한다. 사용: search.sh 단어\n"
           "D=/srv/lab/s1\n"
           "grep -lw \"$1\" $D/docs/*.txt | xargs -n1 basename | sed 's/\\.txt$//' | sort\n")
S1 = up('s1', [('build.sh', BUILD), ('search.sh', SEARCH1)]) + '; /srv/lab/s1/build.sh'
HIDE = 'mv /srv/lab/s1/docs /srv/lab/s1/.docs_off; '
BACK = 'mv /srv/lab/s1/.docs_off /srv/lab/s1/docs; '
b.nt('검색할 때마다 모든 문서를 처음부터 훑는다',
     '`/srv/lab/s1/search.sh` 를 고쳐서 **문서 파일을 열지 말고 이미 만들어 둔 색인 `/srv/lab/s1/index.txt` 에서** 그 단어가 든 문서 이름을 찾게 하세요. 출력은 지금처럼 문서 이름(`p1` 등)을 한 줄에 하나씩 정렬해서 냅니다.\n\n'
     '- 색인은 `build.sh` 가 만들었고, 한 줄이 `단어 문서` 입니다: `head /srv/lab/s1/index.txt`\n'
     '- 지금 상태 확인: `/srv/lab/s1/search.sh 운동화` 가 `p1 p2 p5` 를 줄마다 냅니다. 고친 뒤에도 같아야 합니다.\n'
     '- 채점은 `docs` 폴더를 잠시 치운 채 검색해 봅니다. 문서가 수백만 개라고 생각하세요.',
     '`awk -v w="$1" \'$1 == w {print $2}\' 파일` 은 첫 칸이 단어와 같은 줄의 둘째 칸을 출력합니다. `grep` 줄을 이것으로 바꿔 보세요.',
     "sed -i 's#^grep .*#awk -v w=\"$1\" '\"'\"'$1 == w {print $2}'\"'\"' $D/index.txt | sort#' /srv/lab/s1/search.sh\n"
     "head /srv/lab/s1/index.txt; /srv/lab/s1/search.sh 운동화\n\n"
     "# 색인은 단어마다 문서 목록을 미리 모아 둔 것이라, 검색이 문서 수가 아니라 그 단어의 목록 길이만큼만 일한다. 검색 엔진은 이 목록을 정렬해 두고 바로 찾아간다",
     S1, [chk('docs 를 치워도 색인으로 같은 결과를 낸다', HIDE + 'out=$(/srv/lab/s1/search.sh 운동화 2>/dev/null | tr "\\n" " "); out2=$(/srv/lab/s1/search.sh 방수 2>/dev/null | tr "\\n" " "); ' + BACK + '[ "$out" = "p1 p2 p5 " ] && [ "$out2" = "p2 p4 " ]'),
          chk('색인에 없는 단어는 아무것도 내지 않는다', HIDE + 'out=$(/srv/lab/s1/search.sh 자전거 2>/dev/null); r=$?; ' + BACK + '[ -z "$out" ] && grep -q . /srv/lab/s1/index.txt')])

# ---------------------------------------------------------------- 2 AND 검색
AND2 = ("#!/bin/sh\n# 두 단어 검색: 두 단어가 모두 든 문서 이름을 한 줄씩 정렬해 출력한다. 사용: and.sh 단어1 단어2\n"
        "D=/srv/lab/s2\n"
        "ids() { awk -v w=\"$1\" '$1 == w {print $2}' $D/index.txt; }\n"
        "{ ids \"$1\"; ids \"$2\"; } | sort -u\n")
S2 = up('s2', [('build.sh', BUILD), ('and.sh', AND2)]) + '; /srv/lab/s2/build.sh'
b.nt('"빨간 운동화" 를 찾았는데 빨간 우산까지 나온다',
     '`/srv/lab/s2/and.sh` 를 고쳐서 **두 단어가 모두 든 문서만** 출력하게 하세요. 지금은 어느 한 단어라도 든 문서를 모두 냅니다.\n\n'
     '- `ids 단어` 는 색인에서 그 단어가 든 문서 목록을 냅니다. 한 문서는 한 단어의 목록에 한 번만 나옵니다.\n'
     '- 지금 상태 확인: `/srv/lab/s2/and.sh 빨간 운동화` 가 `p1 p2 p3 p5` 를 냅니다. 고친 뒤에는 `p1` 만 나와야 합니다.',
     '두 목록을 이어 붙여 정렬하면 두 목록에 모두 있는 문서는 두 번 나옵니다. `uniq -d` 는 두 번 이상 나온 줄만 한 번 출력합니다. 마지막 줄의 `sort -u` 를 `sort | uniq -d` 로 바꿔 보세요.',
     "sed -i 's#| sort -u$#| sort | uniq -d#' /srv/lab/s2/and.sh\n"
     "/srv/lab/s2/and.sh 빨간 운동화; /srv/lab/s2/and.sh 검정 방수\n\n"
     "# 검색 엔진도 단어마다 정렬된 문서 목록을 꺼내 교집합을 구한다. 목록이 정렬돼 있으면 두 목록을 한 번씩만 훑어 교집합을 낼 수 있다",
     S2, [chk('두 단어가 모두 든 문서만 나온다', 'out=$(/srv/lab/s2/and.sh 빨간 운동화 | tr "\\n" " "); [ "$out" = "p1 " ]'),
          chk('다른 두 단어로도 교집합이 맞다', 'out=$(/srv/lab/s2/and.sh 가볍고 운동화 | tr "\\n" " "); out2=$(/srv/lab/s2/and.sh 검정 방수 | tr "\\n" " "); [ "$out" = "p1 p5 " ] && [ "$out2" = "p2 p4 " ]')])

# ---------------------------------------------------------------- 3 색인 동기화
SEARCH3 = SEARCH1.replace('/srv/lab/s1', '/srv/lab/s3').replace(
    "grep -lw \"$1\" $D/docs/*.txt | xargs -n1 basename | sed 's/\\.txt$//' | sort\n",
    "awk -v w=\"$1\" '$1 == w {print $2}' $D/index.txt | sort\n")
EDIT3 = ("#!/bin/sh\n# 상품 설명 고치기. 사용: edit.sh 문서 \"새 설명\"\n"
         "D=/srv/lab/s3\n"
         "echo \"$2\" > $D/docs/$1.txt\n")
S3 = up('s3', [('build.sh', BUILD), ('search.sh', SEARCH3), ('edit.sh', EDIT3)]) + '; /srv/lab/s3/build.sh'
RESET3 = put('/srv/lab/s3/search.sh', SEARCH3) + '; ' + put('/srv/lab/s3/build.sh', BUILD) + '; chmod +x /srv/lab/s3/search.sh /srv/lab/s3/build.sh; '
# 처음 색인을 만든 뒤 build.sh 를 "부르면 실패하는" 것으로 바꿔, 전부 다시 만들기로는 통과하지 못하게 한다
NOBUILD = put('/srv/lab/s3/build.sh', '#!/bin/sh\necho "전체 재생성은 막혀 있습니다" >&2\nexit 1\n') + '; '
EDITED = (RESET3 + 'n=q$(date +%N); echo "파란 운동화 가볍고" > /srv/lab/s3/docs/$n.txt; /srv/lab/s3/build.sh; ' + NOBUILD +
          'echo "센티넬 zz9" >> /srv/lab/s3/index.txt; /srv/lab/s3/edit.sh $n "파란 슬리퍼 시원한"; ')
b.nt('설명을 "슬리퍼" 로 고쳤는데 "운동화" 로 찾으면 아직 나온다',
     '`/srv/lab/s3/edit.sh` 를 고쳐서 **문서를 고친 뒤 그 문서의 색인 줄도 새 설명에 맞게 바꾸게** 하세요. 고친 뒤에는 새 단어로 찾으면 나오고, 빠진 옛 단어로 찾으면 나오지 않아야 합니다. 다른 문서의 색인은 그대로여야 합니다.\n\n'
     '- 검색(`search.sh`)은 색인만 봅니다. `search.sh`·`build.sh` 는 고칠 필요가 없습니다(채점이 다시 놓습니다).\n'
     '- 지금 상태 확인: `/srv/lab/s3/edit.sh p2 "검정 슬리퍼 시원한"; /srv/lab/s3/search.sh 슬리퍼; /srv/lab/s3/search.sh 운동화`\n'
     '- 문서가 수백만 개라고 생각하고, `build.sh` 로 전부 다시 만들지 말고 고친 문서의 줄만 바꾸세요(채점 중에는 `build.sh` 가 막혀 있습니다).',
     '그 문서의 옛 줄을 지우고 새 줄을 넣은 뒤 다시 정렬하면 됩니다. `echo` 줄 뒤에 '
     '`{ grep -v " $1$" $D/index.txt; tr \' \' \'\\n\' < $D/docs/$1.txt | grep -v \'^$\' | sort -u | sed "s/$/ $1/"; } | sort > $D/index.new && mv $D/index.new $D/index.txt` 를 넣어 보세요.',
     "cat >> /srv/lab/s3/edit.sh <<'EOF'\n"
     "{ grep -v \" $1$\" $D/index.txt; tr ' ' '\\n' < $D/docs/$1.txt | grep -v '^$' | sort -u | sed \"s/$/ $1/\"; } | sort > $D/index.new && mv $D/index.new $D/index.txt\n"
     "EOF\n"
     "/srv/lab/s3/edit.sh p2 \"검정 슬리퍼 시원한\"; /srv/lab/s3/search.sh 슬리퍼; /srv/lab/s3/search.sh 운동화\n\n"
     "# 문서를 고치면 그 문서의 색인만 바꾼다. 새 파일에 쓴 뒤 mv 로 바꿔 넣으면 검색이 반쯤 쓴 색인을 보는 일이 없다. 검색 엔진도 문서 단위로 지우고 다시 넣는다",
     S3, [chk('새 설명의 단어로 찾으면 나온다', EDITED + '/srv/lab/s3/search.sh 슬리퍼 | grep -qx "$n"'),
          chk('빠진 옛 단어로 찾으면 나오지 않는다', EDITED + '! /srv/lab/s3/search.sh 운동화 | grep -qx "$n"'),
          chk('고친 문서 말고 다른 색인 줄은 그대로 남는다', EDITED + 'out=$(/srv/lab/s3/search.sh 가볍고 | grep -v "^q" | tr "\\n" " "); [ "$out" = "p1 p3 p5 " ] && grep -qx "센티넬 zz9" /srv/lab/s3/index.txt')])

# 4
b.choice('색인을 고치는 대신 밤마다 전부 다시 만들면', '3번 실습에서 문서를 고칠 때마다 색인을 바꾸는 대신, "밤마다 build.sh 로 전부 다시 만들자" 는 의견이 나왔습니다. 상품 설명은 낮에 수시로 바뀝니다. 어떻게 판단할까요?', '그 사이의 검색 결과를 생각해 보세요.',
         ['고칠 때 그 문서만 바로 반영하고, 전체 재생성은 어긋남을 바로잡는 보조로 둔다',
          '전부 다시 만드는 쪽이 늘 정확하니 문서별 반영은 없애고 밤마다 재생성만 한다',
          '색인을 아예 두지 않고 1번 실습 전처럼 문서를 매번 훑는 방식으로 돌아간다',
          '설명을 고치는 기능을 낮에는 막고, 밤에 재생성하기 직전에만 고칠 수 있게 한다'], 0,
         '밤에만 다시 만들면 고친 내용이 최대 하루 늦게 검색에 보이고, 지운 상품이 하루 동안 검색됩니다. 고칠 때 그 문서만 반영하면 몇 초 안에 맞춰지고, 가끔 하는 전체 재생성은 반영 중 실패로 어긋난 것을 바로잡는 안전망이 됩니다. '
         '재생성만 하면 하루 늦음이 그대로입니다. 문서를 매번 훑으면 문서가 많을 때 느려 색인을 둔 까닭이 사라집니다. 낮에 고치기를 막는 것은 업무를 멈춥니다.')
# 5
b.fill('두 번 이상 나온 줄만 남기기', '2번 실습처럼 두 단어의 문서 목록을 이어 붙여 정렬했습니다. 두 목록에 모두 있는 문서만 남기려면 빈칸에 무엇을 넣을까요?', '두 번 나온 줄이 교집합입니다.',
       '{ ids 빨간; ids 운동화; } | sort | {0}', ['uniq -d', 'uniq -u', 'sort -u', 'uniq -c'], [0],
       '`uniq -d` 는 연달아 두 번 이상 나온 줄만 한 번씩 출력하니, 정렬된 두 목록을 합친 데서 교집합이 됩니다. `uniq -u` 는 한 번만 나온 줄(한쪽에만 있는 문서), `sort -u` 는 합집합, `uniq -c` 는 줄마다 나온 횟수를 붙여 모두 출력합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 문서를 모두 훑지 말고, 미리 만들어 둔 index.txt(한 줄에 "단어 문서")에서 단어가 같은 줄만 고른다
```edit /srv/lab/s1/search.sh
 D=/srv/lab/s1
-grep -lw "$1" $D/docs/*.txt | xargs -n1 basename | sed 's/\\.txt$//' | sort
+awk -v w="$1" '$1 == w {print $2}' $D/index.txt | sort
```

head /srv/lab/s1/index.txt; /srv/lab/s1/search.sh 운동화

# 색인은 단어마다 문서 목록을 미리 모아 둔 것이라, 검색이 문서 수가 아니라 그 단어의 목록 길이만큼만 일한다. 검색 엔진은 이 목록을 정렬해 두고 바로 찾아간다''',
    2: '''# 합치는 sort -u 대신, 두 번 나온 문서만 고른다(uniq -d). 두 단어가 모두 든 문서다
```edit /srv/lab/s2/and.sh
 ids() { awk -v w="$1" '$1 == w {print $2}' $D/index.txt; }
-{ ids "$1"; ids "$2"; } | sort -u
+{ ids "$1"; ids "$2"; } | sort | uniq -d
```

/srv/lab/s2/and.sh 빨간 운동화; /srv/lab/s2/and.sh 검정 방수

# 검색 엔진도 단어마다 정렬된 문서 목록을 꺼내 교집합을 구한다. 목록이 정렬돼 있으면 두 목록을 한 번씩만 훑어 교집합을 낼 수 있다''',
    3: '''# 문서를 고친 뒤, 색인에서 이 문서의 줄을 모두 빼고 새 내용의 단어로 다시 넣는다. 새 파일에 만들어 mv 로 바꾼다
```edit /srv/lab/s3/edit.sh
 echo "$2" > $D/docs/$1.txt
+{ grep -v " $1$" $D/index.txt; tr ' ' '\\n' < $D/docs/$1.txt | grep -v '^$' | sort -u | sed "s/$/ $1/"; } | sort > $D/index.new && mv $D/index.new $D/index.txt
```

/srv/lab/s3/edit.sh p2 "검정 슬리퍼 시원한"; /srv/lab/s3/search.sh 슬리퍼; /srv/lab/s3/search.sh 운동화

# 문서를 고치면 그 문서의 색인만 바꾼다. 새 파일에 쓴 뒤 mv 로 바꿔 넣으면 검색이 반쯤 쓴 색인을 보는 일이 없다. 검색 엔진도 문서 단위로 지우고 다시 넣는다'''
})

if __name__ == '__main__':
    preview(b)
