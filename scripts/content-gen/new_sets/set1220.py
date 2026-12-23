import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1220: 배포 파이프라인 단원 155(CI/CD 기초) 실습 — 퀴즈 64(CI/CD 도구 입문)·82(GitOps) 와 실습 93(Jenkins PVC) 뒤에 둔다.
# 근거: 2026-12-15 미들웨어 나누기(docs/specs/spec_middleware_split.md) 뒤 배포 파이프라인 분야 실습 비율이 31% 다.
#   백로그 gap_middleware.md J1("Jenkinsfile 작성·빌드 실패 디버깅: 파이프라인 실습 없음").
# 샌드박스 linux: 진짜 git 저장소와 셸 스크립트로 파이프라인 단계를 직접 만든다. Jenkins 는 없으니 Jenkinsfile 은 파일을 고치고,
#   채점은 중괄호 구조를 읽는 작은 파서(JF)로 "어느 블록 안에 어떤 단계가 있는지" 를 본다(문자열·주석 안의 괄호는 건너뛴다).
# 비교한 세트: 64(Jenkinsfile 구조·post·when 퀴즈), 82(GitOps 퀴즈), 93(PVC 결과물·도구 컨테이너 git), 1041(이미지 커밋 해시 태그·승격·digest),
#   1109:2(테스트 통과해야 push 하는 docker CI), 116:4(빌드 로그 읽기), 723:6(set -e 단계 실패), 691:1(재현 가능한 tar), 684:3(git archive 제외 규칙),
#   1050:3·491:8(pre-commit 훅), 715:2(push 훅 배포), 686:2(갈라진 뒤 바뀐 파일). 겹치지 않게:
#   바뀐 서비스만 빌드할 목록(공용 폴더면 전부), 병렬 단계의 실패를 놓치는 맨몸 wait, 결과물 이름의 커밋 해시와 "커밋 안 된 변경이면 빌드 거부",
#   post always/success 로 보고서·결과물 남기기, 크리덴셜을 credentials() 와 작은따옴표로, 저장소의 실제 기본 브랜치에 맞춘 when 만 다룬다.
# make 는 이미지에 없다. 하네스는 dash 로 돈다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# Jenkinsfile 블록 경로 파서: 줄마다 "블록/경로<TAB>문장" 을 찍는다. 괄호가 맞지 않으면 UNBALANCED 로 끝난다
JF_SRC = r'''
import sys
s = open(sys.argv[1]).read(); n = len(s); i = 0; st = []; cur = ''; out = []
def flush():
    global cur
    t = ' '.join(cur.split())
    if t: out.append('/'.join(st) + '\t' + t)
    cur = ''
while i < n:
    if s.startswith('//', i):
        j = s.find('\n', i); i = n if j < 0 else j; continue
    if s.startswith('/*', i):
        j = s.find('*/', i + 2); i = n if j < 0 else j + 2; continue
    q = next((x for x in ("'" * 3, '"' * 3, "'", '"') if s.startswith(x, i)), None)
    if q:
        j = i + len(q)
        while j < n and not s.startswith(q, j):
            j += 2 if s[j] == '\\' else 1
        cur += s[i:j + len(q)]; i = j + len(q); continue
    c = s[i]
    if c == '{':
        st.append(' '.join(cur.split())); cur = ''
    elif c == '}':
        flush()
        if not st: print('UNBALANCED'); sys.exit(1)
        st.pop()
    elif c in '\n;':
        flush()
    else:
        cur += c
    i += 1
flush()
if st: print('UNBALANCED'); sys.exit(1)
print('\n'.join(out))
'''
JF = 'python3 -c "$(echo ' + base64.b64encode(JF_SRC.encode()).decode() + ' | base64 -d)"'
JFILE = '/srv/ci/Jenkinsfile'
GITID = "git -c user.name=ci -c user.email=ci@example.com"

# ---------------------------------------------------------------- 1. 바뀐 서비스만 빌드
MONO = "/srv/ci/mono"
S1 = ("rm -rf /srv/ci /tmp/*.txt /var/tmp/.lab*; mkdir -p " + MONO + " && cd " + MONO + " && git init -q -b main . && "
      "for s in api web worker billing; do mkdir -p services/$s/src; echo \"$s v1\" > services/$s/src/main.txt; echo \"# $s\" > services/$s/README.md; done; "
      "mkdir -p shared docs; echo 'lib v1' > shared/lib.txt; echo '# docs' > docs/guide.md; "
      + GITID + " add -A && " + GITID + " commit -qm 'init' && git tag base && "
      "echo 'api v2' > services/api/src/main.txt && " + GITID + " commit -qam 'api: fix' && "
      "echo 'more' >> docs/guide.md && " + GITID + " commit -qam 'docs' && "
      "echo 'billing v2' > services/billing/src/main.txt && " + GITID + " commit -qam 'billing: fix' && git tag head1")

CH_RUN = 'cd ' + MONO + ' && '
def ch_case(edit, expect):
    # 채점용 커밋을 하나 만들고 그 앞뒤로 스크립트를 돌린다. 끝나면 지운다(다시 채점해도 같다)
    return ('cd ' + MONO + ' && a=$(git rev-parse HEAD) && ' + edit + ' && ' + GITID + ' add -A && ' + GITID + ' commit -qm probe && b=$(git rev-parse HEAD) && '
            'out=$(cd / && ' + '/srv/ci/changed.sh "$a" "$b" 2>/dev/null | tr "\\n" " "); git reset -q --hard "$a"; [ "$out" = "' + expect + '" ]')

# ---------------------------------------------------------------- 2. 병렬 단계
STAGE = '''#!/bin/sh
# 단계 흉내: 잠깐 일하고, /srv/ci/fail_at 에 자기 이름이 있으면 실패한다
name=$(basename "$0" .sh)
echo "$name: start"
sleep @T@
if grep -qx "$name" /srv/ci/fail_at 2>/dev/null; then echo "$name: FAILED"; exit 1; fi
echo "$name: done"
'''
PIPE = '''#!/bin/sh
# 린트·단위 테스트·통합 테스트를 동시에 돌린다
mkdir -p /srv/ci/logs
cd /srv/ci/stages
./lint.sh > /srv/ci/logs/lint.log 2>&1 &
./unit.sh > /srv/ci/logs/unit.log 2>&1 &
./integration.sh > /srv/ci/logs/integration.log 2>&1 &
wait
echo "all stages passed"
'''
S2 = ("rm -rf /srv/ci /tmp/*.txt /var/tmp/.lab*; mkdir -p /srv/ci/stages /srv/ci/logs /var/tmp/.lab_stages; "
      + "; ".join(put(f"/var/tmp/.lab_stages/{n}.sh", STAGE.replace('@T@', t)) for n, t in (('lint', '1'), ('unit', '1'), ('integration', '1.5')))
      + "; cp /var/tmp/.lab_stages/*.sh /srv/ci/stages/; chmod +x /srv/ci/stages/*.sh; " + put('/srv/ci/pipeline.sh', PIPE) + "; chmod +x /srv/ci/pipeline.sh; echo unit > /srv/ci/fail_at")
P2 = "cp /var/tmp/.lab_stages/*.sh /srv/ci/stages/ && chmod +x /srv/ci/stages/*.sh && rm -f /srv/ci/logs/*.log && "
def p2_run(fail):
    return P2 + "printf '" + fail + "' > /srv/ci/fail_at && out=$(sh /srv/ci/pipeline.sh 2>&1); rc=$?; "

# ---------------------------------------------------------------- 3. 결과물 이름
APP = "/srv/ci/app"
BUILD3 = '''#!/bin/sh
# 저장소를 배포 묶음으로 만든다
cd /srv/ci/app || exit 1
mkdir -p /srv/ci/dist
tar -czf /srv/ci/dist/app.tar.gz --exclude=.git .
echo "built /srv/ci/dist/app.tar.gz"
'''
S3 = ("rm -rf /srv/ci /tmp/*.txt /var/tmp/.lab*; mkdir -p " + APP + "/src /srv/ci/dist && cd " + APP + " && git init -q -b main . && "
      "echo 'v1' > src/app.txt && echo 'port=8080' > app.conf && " + GITID + " add -A && " + GITID + " commit -qm init && "
      "echo 'v2' > src/app.txt && " + GITID + " commit -qam 'v2' && echo 'port=9090  # 내 PC 에서만 시험' > app.conf && echo 'todo' > notes.local && "
      + put('/srv/ci/build.sh', BUILD3) + " && chmod +x /srv/ci/build.sh && /srv/ci/build.sh >/dev/null")
# 깨끗한 커밋에서 빌드: 새 커밋을 만들고 추적하지 않는 파일을 하나 둔다
C3_CLEAN = ("cd " + APP + " && v=c$(date +%N) && echo $v > src/app.txt && " + GITID + " commit -qm probe -- src/app.txt && echo scratch > scratch.tmp && "
            "h=$(git rev-parse HEAD | cut -c1-7) && f=/srv/ci/dist/app-$h.tar.gz && rm -f $f && (cd / && /srv/ci/build.sh >/dev/null 2>&1) && [ -s $f ] && ")
C3_LIST = ("[ \"$(tar -tzf $f | sed 's#^\\./##' | grep -v '/$' | grep . | sort | tr '\\n' ' ')\" = \"$(git ls-files | sort | tr '\\n' ' ')\" ] && "
           "[ \"$(tar -xzOf $f src/app.txt 2>/dev/null || tar -xzOf $f ./src/app.txt)\" = $v ]")
# 되돌릴 때 src/app.txt 만 원래대로 한다(학습자가 남긴 app.conf 상태를 채점이 바꾸지 않게)
C3_END = "; rc=$?; rm -f scratch.tmp; git reset -q HEAD~1; git checkout -q -- src/app.txt; exit $rc"

# ---------------------------------------------------------------- 4. post 블록
JF4 = '''pipeline {
    agent { label 'linux' }
    stages {
        stage('Build') {
            steps {
                sh './gradlew assemble'
            }
        }
        stage('Test') {
            steps {
                sh './gradlew test'
                junit 'build/test-results/test/*.xml'
            }
        }
        stage('Package') {
            steps {
                sh './gradlew bootJar'
            }
        }
    }
    post {
        always {
            archiveArtifacts artifacts: 'build/libs/*.jar'
        }
    }
}
'''
LOG4 = '''[Pipeline] stage
[Pipeline] { (Test)
[Pipeline] sh
+ ./gradlew test
> Task :test FAILED
OrderServiceTest > refundTwice() FAILED
    java.lang.AssertionError at OrderServiceTest.java:88
42 tests completed, 1 failed
FAILURE: Build failed with an exception.
[Pipeline] }
[Pipeline] // stage
[Pipeline] stage
[Pipeline] { (Package)
Stage "Package" skipped due to earlier failure(s)
[Pipeline] }
[Pipeline] // stage
[Pipeline] stage
[Pipeline] { (Declarative: Post Actions)
[Pipeline] archiveArtifacts
Archiving artifacts
[Pipeline] }
[Pipeline] // stage
ERROR: script returned exit code 1
Finished: FAILURE
'''
S4 = "rm -rf /srv/ci /tmp/*.txt /var/tmp/.lab*; mkdir -p /srv/ci && " + put(JFILE, JF4) + " && " + put('/srv/ci/build-57.log', LOG4)
STAGEP = r"pipeline/stages/stage\(.Test.\)"

# ---------------------------------------------------------------- 5. 크리덴셜
JF5 = '''pipeline {
    agent any
    environment {
        REG_USER = 'ci-bot'
        REG_PASS = '@PW@'
        IMAGE = "registry.example.com/shop/api:${env.BUILD_NUMBER}"
    }
    stages {
        stage('Build') {
            steps {
                sh "docker build -t ${IMAGE} ."
            }
        }
        stage('Push') {
            steps {
                sh "docker login -u ${REG_USER} -p ${REG_PASS} registry.example.com"
                sh "docker push ${IMAGE}"
            }
        }
    }
}
'''
S5 = ("rm -rf /srv/ci /tmp/*.txt /var/tmp/.lab*; mkdir -p /srv/ci && pw=$(head -c 12 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | cut -c1-14) && "
      + put(JFILE, JF5) + " && sed -i \"s/@PW@/$pw/\" " + JFILE + " && echo \"$pw\" > /var/tmp/.lab_answer")
LOGIN = JF + " " + JFILE + " | grep 'docker login'"

# ---------------------------------------------------------------- 6. when 과 실제 기본 브랜치
JF6 = '''pipeline {
    agent any
    stages {
        stage('Test') {
            steps {
                sh './run-tests.sh'
            }
        }
        stage('Deploy') {
            when { branch 'master' }
            steps {
                sh './deploy.sh production'
            }
        }
    }
}
'''
S6 = ("rm -rf /srv/ci /tmp/*.txt /var/tmp/.lab*; mkdir -p /srv/ci/repo.git /srv/ci/work && b=$(echo 'main trunk mainline' | tr ' ' '\\n' | shuf -n 1) && "
      "git init -q --bare -b $b /srv/ci/repo.git && cd /srv/ci/work && git init -q -b $b . && " + put('Jenkinsfile', JF6) + " && echo ok > run-tests.sh && "
      + GITID + " add -A && " + GITID + " commit -qm init && git remote add origin /srv/ci/repo.git && git push -q origin $b 2>/dev/null && "
      "git checkout -q -b feature/login && echo x > login.txt && " + GITID + " add -A && " + GITID + " commit -qm login && git push -q origin feature/login 2>/dev/null && "
      "git checkout -q $b && cp Jenkinsfile " + JFILE + " && echo $b > /var/tmp/.lab_answer && "
      + put('/srv/ci/build-log.txt', '[Pipeline] { (Deploy)\nStage "Deploy" skipped due to when conditional\n[Pipeline] }\nFinished: SUCCESS\n'))
DEPLOYW = r"pipeline/stages/stage\(.Deploy.\)/when"

b = SetBuilder(1220, '파이프라인 손으로 만들기: 바뀐 서비스만 빌드, 병렬 단계의 실패, 커밋 해시 결과물, Jenkinsfile 의 post·크리덴셜·when',
               '진짜 git 저장소와 셸 스크립트로 파이프라인 단계를 직접 만들고, Jenkinsfile 을 읽고 고칩니다. 바뀐 서비스만 골라 빌드하고, 동시에 돌린 단계의 실패를 놓치지 않고, '
               '결과물에 커밋 해시를 붙이고, 테스트가 실패해도 보고서가 남게 하고, 비밀번호를 코드에서 빼고, 배포 단계가 실제 기본 브랜치에서 돌게 합니다.',
               'linux', '배포 파이프라인', 155, 133, '🛠',
               [{"title": "Jenkins: Pipeline Syntax (post, when, environment)", "url": "https://www.jenkins.io/doc/book/pipeline/syntax/"},
                {"title": "Jenkins: Using credentials (credentials(), 문자열 보간 주의)", "url": "https://www.jenkins.io/doc/book/pipeline/jenkinsfile/#handling-credentials"},
                {"title": "git diff --name-only", "url": "https://git-scm.com/docs/git-diff"},
                {"title": "git archive", "url": "https://git-scm.com/docs/git-archive"}], 1220)
b.use_case = 'CI 서버가 하는 일(바뀐 것만 빌드, 병렬 단계, 결과물 이름, 실패해도 남길 것, 비밀번호 다루기, 브랜치별 배포)을 스크립트와 Jenkinsfile 로 직접 만들고 고칠 수 있어요.'

# 1
b.nt('바뀐 서비스만 빌드할 목록 만들기',
     f'`{MONO}` 은 서비스 넷(`services/api`·`web`·`worker`·`billing`)이 든 저장소입니다. 커밋마다 모든 서비스를 빌드하니 너무 오래 걸립니다. '
     '두 커밋을 받아 **그 사이에 바뀐 서비스 이름**을 한 줄에 하나씩, 이름순으로 출력하는 `/srv/ci/changed.sh 이전커밋 지금커밋` 을 만드세요(실행 권한도 주세요).\n\n'
     '- `services/<이름>/` 아래 파일이 바뀌면 그 서비스\n- 모든 서비스가 함께 쓰는 `shared/` 아래가 바뀌면 **모든 서비스**\n- `docs/` 처럼 서비스와 상관없는 파일만 바뀌었으면 아무것도 출력하지 않는다\n'
     '- 어느 폴더에서 실행해도 같은 결과\n\n'
     '예: `/srv/ci/changed.sh base head1` 은 `api` 와 `billing` 두 줄입니다(채점은 새 커밋을 만들어 여러 경우로 돌려 봅니다).',
     '두 커밋 사이에 바뀐 파일 이름만 보는 것은 `git diff --name-only 이전 지금` 입니다. 경로의 둘째 칸이 서비스 이름이고, 서비스 목록은 `git ls-tree --name-only 커밋 services/` 로 볼 수 있습니다.',
     "cat > /srv/ci/changed.sh <<'EOF'\n#!/bin/sh\ncd /srv/ci/mono || exit 1\nfiles=$(git diff --name-only \"$1\" \"$2\") || exit 1\n"
     "if echo \"$files\" | grep -q '^shared/'; then\n  git ls-tree --name-only \"$2\" services/ | sed 's#^services/##'\nelse\n"
     "  echo \"$files\" | sed -n 's#^services/\\([^/]*\\)/.*#\\1#p'\nfi | sort -u\nEOF\nchmod +x /srv/ci/changed.sh\n/srv/ci/changed.sh base head1\n\n"
     "# 모노레포 CI(GitHub Actions 의 paths, Jenkins 의 changeset 조건)도 같은 일을 한다. 공용 코드가 바뀌면 그것을 쓰는 모든 서비스를 다시 빌드해야 한다\n"
     "# 비교 기준(이전 커밋)은 보통 main 과 갈라진 지점(git merge-base)이나 마지막으로 성공한 빌드의 커밋이다",
     S1,
     [chk('예시 두 커밋 사이의 목록이 맞다', 'cd / && [ "$(/srv/ci/changed.sh base head1 2>/dev/null | tr "\\n" " ")" = "api billing " ]'),
      chk('서비스 두 곳이 바뀐 커밋에서 그 둘만 나온다', ch_case('echo $(date +%N) >> services/worker/src/main.txt && echo y >> services/web/README.md', 'web worker ')),
      chk('공용 폴더가 바뀌면 모든 서비스가 나온다', ch_case('echo $(date +%N) >> shared/lib.txt', 'api billing web worker ')),
      chk('서비스와 상관없는 변경이면 아무것도 나오지 않는다', '[ -x /srv/ci/changed.sh ] && ' + ch_case('echo $(date +%N) >> docs/guide.md', ''))])

# 2
b.nt('동시에 돌린 단계의 실패를 놓치는 파이프라인',
     '`/srv/ci/pipeline.sh` 는 린트·단위 테스트·통합 테스트(`/srv/ci/stages/*.sh`)를 동시에 돌려 시간을 아낍니다. 그런데 지금 단위 테스트가 실패하는데도(`/srv/ci/fail_at` 에 `unit`) '
     '`all stages passed` 를 찍고 0 으로 끝나서 배포가 이어집니다. 스크립트를 고치세요.\n\n'
     '- 세 단계는 **계속 동시에** 돈다(차례로 돌리면 안 된다)\n- 하나라도 실패하면 실패한 단계마다 `failed: 단계이름` 을 찍고 **0 이 아닌 값**으로 끝난다. 이때 `all stages passed` 는 찍지 않는다\n'
     '- 먼저 실패한 단계가 있어도 나머지 단계가 끝날 때까지 기다린다(로그가 끝까지 남아야 한다)\n- 모두 성공하면 지금처럼 `all stages passed` 를 찍고 0 으로 끝난다\n\n'
     '단계 스크립트는 고치지 마세요(채점 때 원래대로 되돌립니다). `/srv/ci/fail_at` 에 실패시킬 단계 이름을 한 줄에 하나씩 적어 시험해 볼 수 있습니다.',
     '인자 없는 `wait` 는 모든 백그라운드 작업을 기다리지만 종료 코드를 알려 주지 않습니다(늘 0). 작업마다 따로 기다리면 그 작업의 종료 코드를 받을 수 있습니다. `help wait` 를 보세요.',
     "cat > /srv/ci/pipeline.sh <<'EOF'\n#!/bin/sh\nmkdir -p /srv/ci/logs\ncd /srv/ci/stages\n"
     "./lint.sh > /srv/ci/logs/lint.log 2>&1 & p1=$!\n./unit.sh > /srv/ci/logs/unit.log 2>&1 & p2=$!\n./integration.sh > /srv/ci/logs/integration.log 2>&1 & p3=$!\nrc=0\n"
     "wait $p1 || { echo 'failed: lint'; rc=1; }\nwait $p2 || { echo 'failed: unit'; rc=1; }\nwait $p3 || { echo 'failed: integration'; rc=1; }\n"
     "[ $rc = 0 ] && echo 'all stages passed'\nexit $rc\nEOF\nsh /srv/ci/pipeline.sh; echo rc=$?\n: > /srv/ci/fail_at; sh /srv/ci/pipeline.sh; echo rc=$?\n\n"
     "# Jenkins 의 parallel 블록도 가지 하나가 실패하면 전체를 실패로 만든다(failFast true 면 나머지 가지를 바로 멈춘다)\n"
     "# $! 는 방금 띄운 백그라운드 작업의 PID 이고, wait PID 는 그 작업의 종료 코드를 돌려준다. 맨몸 wait 의 0 은 '다 끝났다' 는 뜻일 뿐이다",
     S2,
     [chk('모두 성공하면 0 으로 끝나고, 동시에 돈다',
          P2 + ": > /srv/ci/fail_at && t0=$(date +%s%N) && out=$(sh /srv/ci/pipeline.sh 2>&1) && t1=$(date +%s%N) && echo \"$out\" | grep -q 'all stages passed' && "
          "! echo \"$out\" | grep -q '^failed' && [ $(( (t1 - t0) / 1000000 )) -lt 3000 ]"),
      chk('한 단계가 실패하면 그 단계를 알리고 실패로 끝난다',
          p2_run('unit\\n') + "[ $rc -ne 0 ] && echo \"$out\" | grep -qx 'failed: unit' && ! echo \"$out\" | grep -q 'failed: lint\\|failed: integration\\|all stages passed'"),
      chk('두 단계가 실패해도 둘 다 알리고, 모든 단계가 끝까지 돈다',
          p2_run('lint\\nintegration\\n') + "[ $rc -ne 0 ] && echo \"$out\" | grep -qx 'failed: lint' && echo \"$out\" | grep -qx 'failed: integration' && "
          "! echo \"$out\" | grep -q 'all stages passed' && grep -q 'unit: done' /srv/ci/logs/unit.log && grep -q 'integration: FAILED' /srv/ci/logs/integration.log")])

# 3
b.nt('결과물 이름에 커밋 해시 붙이고, 커밋 안 된 변경이면 빌드 거부하기',
     f'`/srv/ci/build.sh` 는 `{APP}` 저장소를 `/srv/ci/dist/app.tar.gz` 로 묶습니다. 문제가 둘 있습니다. 빌드할 때마다 같은 이름을 덮어써서 어느 커밋의 결과물인지 모르고, '
     '누가 서버에서 고쳐 둔 파일(지금 `app.conf`)이나 개인 메모(`notes.local`)까지 그대로 묶입니다. 스크립트를 고치세요.\n\n'
     '- 결과물 이름은 `/srv/ci/dist/app-<커밋 해시 앞 7자리>.tar.gz`\n- 묶음에는 **그 커밋에 들어 있는 파일만** 들어간다(경로는 `src/app.txt` 처럼 저장소 안 경로. 맨 앞 `./` 는 있어도 된다)\n'
     '- 추적 중인 파일에 커밋하지 않은 변경이 있으면(스테이징 여부와 상관없이) 결과물을 만들지 않고 0 이 아닌 값으로 끝난다\n'
     '- 추적하지 않는 파일만 있을 때는 빌드가 되어야 한다(그 파일은 묶음에 들어가지 않는다)\n\n'
     '채점은 새 커밋을 만들어 어느 폴더에서든 `/srv/ci/build.sh` 를 실행해 봅니다. 저장소의 `app.conf` 변경은 시험할 때 걸릴 수 있으니 확인하고 되돌려 두세요.',
     '커밋 해시는 `git rev-parse HEAD`. 추적 중인 파일의 변경만 보려면 `git diff --quiet HEAD`(변경이 있으면 1) 나 `git status --porcelain --untracked-files=no` 를 씁니다. '
     '`git archive --format=tar.gz -o 파일 HEAD` 는 커밋에 든 파일만 묶습니다.',
     "cd /srv/ci/app && git status --short && git diff app.conf\ngit checkout -- app.conf     # 서버에서만 고친 값은 되돌린다\n"
     "cat > /srv/ci/build.sh <<'EOF'\n#!/bin/sh\ncd /srv/ci/app || exit 1\n"
     "if ! git diff --quiet HEAD; then echo 'uncommitted changes: refuse to build' >&2; exit 1; fi\n"
     "h=$(git rev-parse HEAD | cut -c1-7)\nmkdir -p /srv/ci/dist\ngit archive --format=tar.gz -o /srv/ci/dist/app-$h.tar.gz HEAD || exit 1\necho \"built /srv/ci/dist/app-$h.tar.gz\"\nEOF\n"
     "/srv/ci/build.sh && tar -tzf /srv/ci/dist/app-*.tar.gz\n\n"
     "# 이름에 커밋이 있으면 '운영에 나간 것이 어느 코드인지' 를 바로 되짚을 수 있고, 같은 이름을 덮어쓰지 않으니 되돌릴 결과물도 남는다\n"
     "# 작업 폴더를 그대로 묶으면 커밋에 없는 변경이 몰래 배포된다. 커밋에서 묶으면(git archive) 같은 커밋은 늘 같은 내용이다",
     S3,
     [chk('저장소의 app.conf 를 커밋된 내용으로 되돌렸다', "cd " + APP + " && git diff --quiet HEAD -- app.conf"),
      chk('새 커밋에서 해시 이름의 결과물을 만들고, 그 커밋의 파일만 담는다', C3_CLEAN + C3_LIST + C3_END),
      chk('추적 중인 파일에 커밋 안 된 변경이 있으면 결과물 없이 실패한다',
          "cd " + APP + " && echo dirty$(date +%N) >> src/app.txt && n=$(ls /srv/ci/dist | wc -l) && ! (cd / && /srv/ci/build.sh >/dev/null 2>&1) && "
          "[ $(ls /srv/ci/dist | wc -l) = $n ] && git add src/app.txt && ! (cd / && /srv/ci/build.sh >/dev/null 2>&1) && [ $(ls /srv/ci/dist | wc -l) = $n ]; rc=$?; git reset -q HEAD -- src/app.txt; git checkout -q -- src/app.txt; exit $rc")])

# 4
b.nt('테스트가 실패해도 보고서는 남기고, 결과물은 성공했을 때만',
     f'`{JFILE}` 로 돈 빌드 57 이 실패했습니다(`/srv/ci/build-57.log`). 그런데 Jenkins 화면에 **어떤 테스트가 실패했는지 보고서가 없고**, 실패한 빌드인데도 jar 가 결과물로 보관됐습니다. Jenkinsfile 을 고치세요.\n\n'
     '- 테스트 보고서 수집(`junit ...` 단계)은 테스트가 실패해도 **늘** 돈다\n- 결과물 보관(`archiveArtifacts ...`)은 빌드가 **성공했을 때만** 돈다. `post` 블록의 `success` 조건을 쓴다\n- 빌드·테스트·패키지의 `sh` 단계는 그대로 둔다\n\n'
     'Jenkins 는 `post { 조건 { 단계 } }` 블록을 stage 안이나 pipeline 맨 끝에 둘 수 있고, 조건에는 `always`(늘)·`success`(성공했을 때)·`failure`(실패했을 때) 등이 있습니다.',
     'steps 안에서 앞 단계(`sh`)가 실패하면 그 뒤 단계는 돌지 않습니다. 보고서 수집을 steps 밖, 실패해도 도는 자리로 옮기세요. 보관은 지금 어느 조건 아래 있는지 보세요.',
     "cat > /srv/ci/Jenkinsfile <<'EOF'\npipeline {\n    agent { label 'linux' }\n    stages {\n        stage('Build') {\n            steps {\n                sh './gradlew assemble'\n            }\n        }\n"
     "        stage('Test') {\n            steps {\n                sh './gradlew test'\n            }\n            post {\n                always {\n                    junit 'build/test-results/test/*.xml'\n                }\n            }\n        }\n"
     "        stage('Package') {\n            steps {\n                sh './gradlew bootJar'\n            }\n        }\n    }\n    post {\n        success {\n            archiveArtifacts artifacts: 'build/libs/*.jar'\n        }\n    }\n}\nEOF\n\n"
     "# stage 의 post 는 그 stage 가 끝날 때, pipeline 의 post 는 모든 stage 가 끝난 뒤 돈다. junit 을 pipeline 의 post always 에 두어도 된다\n"
     "# 테스트 실패를 '불안정(UNSTABLE)' 으로 두고 다음 단계를 이어 가려면 sh 의 종료 코드를 무시하고(returnStatus: true) junit 이 판정하게 한다",
     S4,
     [chk('Jenkinsfile 의 괄호가 맞다', JF + " " + JFILE + " >/dev/null"),
      chk('테스트 보고서 수집이 늘 도는 자리에 하나만 있다',
          "o=$(" + JF + " " + JFILE + ") && [ \"$(echo \"$o\" | grep -c '	junit ')\" = 1 ] && echo \"$o\" | grep -Eq '^pipeline/(stages/stage\\(.Test.\\)/)?post/always	junit '"),
      chk('결과물 보관은 성공했을 때만 돈다',
          "o=$(" + JF + " " + JFILE + ") && [ \"$(echo \"$o\" | grep -c '	archiveArtifacts ')\" = 1 ] && echo \"$o\" | grep -Eq '^pipeline/(stages/stage\\(.Package.\\)/)?post/success	archiveArtifacts '"),
      chk('빌드·테스트·패키지의 sh 단계는 그대로다',
          "o=$(" + JF + " " + JFILE + ") && echo \"$o\" | grep -qx \"pipeline/stages/stage('Build')/steps	sh './gradlew assemble'\" && "
          "echo \"$o\" | grep -qx \"pipeline/stages/stage('Test')/steps	sh './gradlew test'\" && echo \"$o\" | grep -qx \"pipeline/stages/stage('Package')/steps	sh './gradlew bootJar'\"")])

# 5
b.nt('레지스트리 비밀번호를 Jenkinsfile 에서 빼기',
     f'`{JFILE}` 에 레지스트리 비밀번호가 그대로 적혀 있고, 그 값이 `docker login -p` 의 인자로 넘어가 빌드 로그와 프로세스 목록에도 보입니다. 같은 계정은 이미 Jenkins 에 '
     '아이디 `registry-ci` 인 "사용자 이름과 비밀번호" 크리덴셜로 등록돼 있습니다. 다음을 만족하게 고치세요.\n\n'
     '- 비밀번호 글자가 Jenkinsfile 어디에도 남지 않는다\n- 크리덴셜 `registry-ci` 를 가져다 쓴다. `environment` 에 `REG = credentials(\'registry-ci\')` 처럼 적으면 `REG_USR`·`REG_PSW` 환경 변수가 생긴다\n'
     '- `docker login` 은 비밀번호를 표준 입력으로 받는다(`--password-stdin`)\n- 비밀이 든 `sh` 문자열은 **작은따옴표**로 감싸 Groovy 가 미리 값을 채워 넣지 않고 셸이 환경 변수로 읽게 한다\n'
     '- 이미지 빌드·push 단계는 그대로 둔다',
     '큰따옴표 문자열 안의 `${...}` 는 Groovy 가 먼저 값으로 바꿔 명령줄에 박아 넣습니다(Jenkins 가 "insecure interpolation" 경고를 냅니다). 작은따옴표 안의 `$REG_PSW` 는 셸이 실행할 때 환경 변수에서 읽습니다.',
     "cd /srv/ci\ngrep -n REG Jenkinsfile\nsed -i \"/REG_USER = /d; s/REG_PASS = .*/REG = credentials('registry-ci')/\" Jenkinsfile\n"
     "sed -i \"s#sh \\\"docker login.*#sh 'echo \\\"\\$REG_PSW\\\" | docker login -u \\\"\\$REG_USR\\\" --password-stdin registry.example.com'#\" Jenkinsfile\ncat Jenkinsfile\n\n"
     "# credentials() 로 가져온 값은 Jenkins 가 로그에서 **** 로 가려 준다. 그래도 명령줄 인자(-p)는 ps 로 보이므로 표준 입력으로 넘긴다\n"
     "# withCredentials([usernamePassword(credentialsId: 'registry-ci', usernameVariable: 'U', passwordVariable: 'P')]) { ... } 블록으로 써도 된다",
     S5,
     [chk('비밀번호 글자가 남아 있지 않다', "[ -s /var/tmp/.lab_answer ] && ! grep -qF \"$(cat /var/tmp/.lab_answer)\" " + JFILE + " && " + JF + " " + JFILE + " >/dev/null"),
      chk('크리덴셜 registry-ci 를 가져다 쓴다',
          JF + " " + JFILE + " | grep -Eq \"(^pipeline/environment	[A-Za-z_]+ = credentials\\(['\\\"]registry-ci['\\\"]\\))|usernamePassword\\(.*credentialsId: *['\\\"]registry-ci['\\\"]\""),
      chk('docker login 은 작은따옴표 문자열에서 표준 입력으로 비밀번호를 받는다',
          "[ \"$(" + LOGIN + " | wc -l)\" = 1 ] && " + LOGIN + " | grep -q \"	sh '\" && " + LOGIN + " | grep -q -- '--password-stdin' && "
          "! " + LOGIN + " | grep -Eq -- ' -p | --password[ =]' && " + LOGIN + " | grep -q '\\$'"),
      chk('이미지 빌드와 push 단계는 그대로다',
          "o=$(" + JF + " " + JFILE + ") && echo \"$o\" | grep -q 'stage(.Build.)/steps	sh \"docker build -t ${IMAGE} .\"' && echo \"$o\" | grep -q 'stage(.Push.)/steps	sh \"docker push ${IMAGE}\"' && "
          "echo \"$o\" | grep -q '^pipeline/environment	IMAGE = '")])

# 6
b.nt('배포 단계가 한 번도 돌지 않는 파이프라인',
     '멀티브랜치 파이프라인에서 기본 브랜치에 머지해도 배포가 되지 않습니다. 빌드 로그(`/srv/ci/build-log.txt`)에는 `Stage "Deploy" skipped due to when conditional` 만 남습니다. '
     '저장소 작업본은 `/srv/ci/work`(원격 `origin` 은 `/srv/ci/repo.git`)이고, Jenkinsfile 사본은 `/srv/ci/Jenkinsfile` 입니다.\n\n'
     '`/srv/ci/Jenkinsfile` 의 Deploy 단계가 **이 저장소의 실제 기본 브랜치**에서만 돌도록 조건을 고치세요. 다른 브랜치(예: `feature/login`)에서는 계속 돌지 않아야 하고, Test 단계에는 조건을 걸지 않습니다.',
     '`when { branch \'이름\' }` 은 지금 빌드하는 브랜치 이름이 같을 때만 그 stage 를 돌립니다. 원격의 기본 브랜치는 `git remote show origin` 의 `HEAD branch` 나 `git ls-remote --symref origin HEAD` 로 알 수 있습니다.',
     "cd /srv/ci/work && git remote show origin | grep 'HEAD branch'\nb=$(git remote show origin | sed -n 's/.*HEAD branch: //p')\n"
     "sed -i \"s/branch 'master'/branch '$b'/\" /srv/ci/Jenkinsfile\ngrep -n when /srv/ci/Jenkinsfile\n\n"
     "# 기본 브랜치 이름은 저장소마다 다르다(master, main, trunk ...). 남의 Jenkinsfile 을 복사해 올 때 가장 자주 틀리는 곳이다\n"
     "# when 에 걸리지 않은 stage 는 실패가 아니라 'skipped' 로 끝나서 빌드는 SUCCESS 로 보인다. 그래서 오래 모르고 지나가기 쉽다",
     S6,
     [chk('Deploy 단계가 실제 기본 브랜치에서만 돈다',
          "[ -s /var/tmp/.lab_answer ] && b=$(cat /var/tmp/.lab_answer) && o=$(" + JF + " " + JFILE + ") && [ \"$(echo \"$o\" | grep -E '^" + DEPLOYW + "' | wc -l)\" = 1 ] && "
          "echo \"$o\" | grep -E '^" + DEPLOYW + "	' | grep -Eq \"	branch ['\\\"]$b['\\\"]$\""),
      chk('Test 단계에는 조건이 없고 배포 명령은 그대로다',
          "o=$(" + JF + " " + JFILE + ") && ! echo \"$o\" | grep -q \"stage('Test')/when\" && echo \"$o\" | grep -qx \"pipeline/stages/stage('Deploy')/steps	sh './deploy.sh production'\"")])

b.choice('얕은 복제에서 바뀐 파일 목록이 실패할 때',
         'CI 러너가 시간을 줄이려고 저장소를 `git clone --depth 1` 로 받게 바꾼 뒤부터, 실습 1 의 `git diff --name-only <이전 빌드 커밋> HEAD` 가 `fatal: bad object` 로 실패합니다. 원인으로 가장 알맞은 것은?',
         '`--depth 1` 이 무엇을 받아 오지 않는지 생각해 보세요.',
         ['마지막 커밋 하나만 받아 와서 비교할 이전 커밋 객체가 없다',
          'diff 는 원격 저장소에 접속해야 해서, 러너에서 원격 인증이 실패한다',
          '얕은 복제에서는 git diff 명령 자체가 막혀 있다',
          '이전 커밋이 다른 브랜치에 있어서 diff 할 수 없다'], 0,
         '`--depth 1` 은 마지막 커밋 하나와 그 파일만 받습니다. 이전 커밋 객체가 없으니 `bad object` 가 납니다. 비교에 필요한 만큼 이력을 더 받거나(`git fetch --deepen=N`, `--shallow-since`, 그 커밋을 직접 `git fetch origin <커밋>`), '
         'CI 의 복제 깊이 설정을 늘려야 합니다. diff 는 로컬 객체만 봐서 원격 인증과 상관없고, 얕은 복제에서도 있는 커밋끼리는 diff 가 됩니다. 브랜치가 달라도 객체만 있으면 diff 할 수 있습니다.')

b.order('테스트가 실패한 빌드에서 일이 일어나는 순서',
        '아래 Jenkinsfile 에서 Test 단계의 `sh` 가 실패했습니다. 실제로 실행되는 것을 **일어나는 순서대로** 놓으세요. (Package 단계는 건너뜁니다)\n\n'
        '```\npipeline {\n  stages {\n    stage(\'Test\') {\n      steps { sh \'./gradlew test\' }\n      post { always { junit \'**/TEST-*.xml\' } }\n    }\n    stage(\'Package\') { steps { sh \'./gradlew bootJar\' } }\n  }\n'
        '  post {\n    failure { mail to: \'team@example.com\', subject: \'failed\' }\n    always  { echo \'done\' }\n    cleanup { cleanWs() }\n  }\n}\n```',
        'stage 의 post 와 pipeline 의 post 중 무엇이 먼저 끝나는지, 그리고 pipeline 의 post 안에서는 적힌 순서가 아니라 Jenkins 가 정한 조건 순서로 돈다는 점을 떠올리세요.',
        ['pipeline post 의 failure: 메일 보내기', 'Test stage 의 post always: junit 보고서 수집', 'pipeline post 의 cleanup: 작업 공간 지우기',
         'Test stage 의 sh: 테스트 실패', 'pipeline post 의 always: done 출력'],
        [3, 1, 4, 0, 2],
        'stage 안의 `post` 는 그 stage 가 끝나는 즉시 돌고, pipeline 의 `post` 는 모든 stage 가 끝난 뒤 돕니다. pipeline `post` 안에서는 파일에 적힌 순서와 상관없이 '
        '`always → changed → fixed → regression → aborted → failure → success → unstable → unsuccessful → cleanup` 순서로 조건을 확인합니다. 그래서 `always` 가 `failure` 보다 먼저, `cleanup` 이 맨 마지막입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# 인자 없는 wait 는 모두 끝나기를 기다리기만 하고 실패를 알려 주지 않는다.
# 띄울 때마다 $! 로 번호를 적어 두고, wait 번호 로 하나씩 기다리면 그 단계의 종료 코드를 얻는다
```edit /srv/ci/pipeline.sh
-./lint.sh > /srv/ci/logs/lint.log 2>&1 &
-./unit.sh > /srv/ci/logs/unit.log 2>&1 &
-./integration.sh > /srv/ci/logs/integration.log 2>&1 &
-wait
-echo "all stages passed"
+./lint.sh > /srv/ci/logs/lint.log 2>&1 & p1=$!
+./unit.sh > /srv/ci/logs/unit.log 2>&1 & p2=$!
+./integration.sh > /srv/ci/logs/integration.log 2>&1 & p3=$!
+rc=0
+wait $p1 || { echo "failed: lint"; rc=1; }
+wait $p2 || { echo "failed: unit"; rc=1; }
+wait $p3 || { echo "failed: integration"; rc=1; }
+[ $rc = 0 ] && echo "all stages passed"
+exit $rc
```

sh /srv/ci/pipeline.sh; echo "rc=$?"

# Jenkins 의 parallel 블록도 가지 하나가 실패하면 전체를 실패로 만든다(failFast true 면 나머지 가지를 바로 멈춘다)
# $! 는 방금 띄운 백그라운드 작업의 PID 이고, wait PID 는 그 작업의 종료 코드를 돌려준다. 맨몸 wait 의 0 은 '다 끝났다' 는 뜻일 뿐이다''',
    3: '''# 서버에서만 고친 값이 있는지 보고 되돌린다
cd /srv/ci/app && git status --short && git diff app.conf
git checkout -- app.conf

# 작업 폴더가 아니라 커밋(HEAD)에서 묶는다. git archive 는 커밋에 든 파일만 묶는다
```edit /srv/ci/build.sh
 cd /srv/ci/app || exit 1
+git diff --quiet HEAD || { echo "커밋하지 않은 변경이 있습니다" >&2; exit 1; }
+h=$(git rev-parse HEAD | cut -c1-7)
 mkdir -p /srv/ci/dist
-tar -czf /srv/ci/dist/app.tar.gz --exclude=.git .
-echo "built /srv/ci/dist/app.tar.gz"
+git archive --format=tar.gz -o /srv/ci/dist/app-$h.tar.gz HEAD || exit 1
+echo "built /srv/ci/dist/app-$h.tar.gz"
```

/srv/ci/build.sh && tar -tzf /srv/ci/dist/app-*.tar.gz

# 이름에 커밋이 있으면 '운영에 나간 것이 어느 코드인지' 를 바로 되짚을 수 있고, 같은 이름을 덮어쓰지 않으니 되돌릴 결과물도 남는다
# 작업 폴더를 그대로 묶으면 커밋에 없는 변경이 몰래 배포된다. 커밋에서 묶으면(git archive) 같은 커밋은 늘 같은 내용이다''',
    4: '''# 단계가 하나 실패하면 그 아래 단계는 돌지 않는다. 늘 돌아야 하는 junit 은 post 의 always 로 옮긴다
```edit /srv/ci/Jenkinsfile
                 sh './gradlew test'
-                junit 'build/test-results/test/*.xml'
+            }
+            post {
+                always {
+                    junit 'build/test-results/test/*.xml'
+                }
             }
```

# 결과물은 성공했을 때만 보관한다
```edit /srv/ci/Jenkinsfile
     post {
-        always {
+        success {
             archiveArtifacts artifacts: 'build/libs/*.jar'
```

cat /srv/ci/Jenkinsfile

# stage 의 post 는 그 stage 가 끝날 때, pipeline 의 post 는 모든 stage 가 끝난 뒤 돈다. junit 을 pipeline 의 post always 에 두어도 된다
# 테스트 실패를 '불안정(UNSTABLE)' 으로 두고 다음 단계를 이어 가려면 sh 의 종료 코드를 무시하고(returnStatus: true) junit 이 판정하게 한다''',
    5: EX + '''# 값 두 줄을 크리덴셜 한 줄로 바꾼다. REG_USR 와 REG_PSW 가 저절로 생긴다
```edit /srv/ci/Jenkinsfile
     environment {
-        REG_USER = 'ci-bot'
-        REG_PASS = 'TgxOHvdFVzA7ER'
+        REG = credentials('registry-ci')
```

# 바깥 따옴표를 작은따옴표로 바꾸면 Groovy 가 값을 채우지 않고, 셸이 환경 변수로 읽는다
```edit /srv/ci/Jenkinsfile
-                sh "docker login -u ${REG_USER} -p ${REG_PASS} registry.example.com"
+                sh 'echo "$REG_PSW" | docker login -u "$REG_USR" --password-stdin registry.example.com'
```

grep -n REG /srv/ci/Jenkinsfile

# credentials() 로 가져온 값은 Jenkins 가 로그에서 **** 로 가려 준다. 그래도 명령줄 인자(-p)는 ps 로 보이므로 표준 입력으로 넘긴다
# withCredentials([usernamePassword(credentialsId: 'registry-ci', usernameVariable: 'U', passwordVariable: 'P')]) { ... } 블록으로 써도 된다''',
    6: EX + '''# 이 저장소의 기본 브랜치 이름을 확인한다. HEAD branch 줄에 나온다
git -C /srv/ci/work remote show origin

```edit /srv/ci/Jenkinsfile
         stage('Deploy') {
-            when { branch 'master' }
+            when { branch 'mainline' }
             steps {
```

grep -n when /srv/ci/Jenkinsfile

# 기본 브랜치 이름은 저장소마다 다르다(master, main, trunk ...). 남의 Jenkinsfile 을 복사해 올 때 가장 자주 틀리는 곳이다
# when 에 걸리지 않은 stage 는 실패가 아니라 'skipped' 로 끝나서 빌드는 SUCCESS 로 보인다. 그래서 오래 모르고 지나가기 쉽다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/ci/changed.sh', runs=['/srv/ci/changed.sh base head1'], code=r'''
#!/bin/sh
# 사용: changed.sh 이전커밋 지금커밋  ->  그 사이에 바뀐 서비스 이름
cd /srv/ci/mono || exit 1

files=""
#[ 두 커밋($1, $2) 사이에 바뀐 파일의 이름만 files 에 담는다 (git diff 의 옵션)
#> --name-only 는 바뀐 내용 대신 파일 이름만 한 줄에 하나씩 찍는다
files=$(git diff --name-only "$1" "$2")
#]

if echo "$files" | grep -q '^shared/'; then
  ls services                # 함께 쓰는 코드가 바뀌었다: 모든 서비스
else
  #[ files 에서 services/ 로 시작하는 줄만 골라 둘째 칸(서비스 이름)을 찍고, 겹치는 이름은 하나로 줄인다
  #> cut -d/ -f2 는 / 로 나눈 둘째 칸이다. 한 서비스에서 여러 파일이 바뀌어도 이름은 한 번만 나와야 한다
  #| :
  echo "$files" | grep '^services/' | cut -d/ -f2 | sort -u
  #]
fi
'''),
})

if __name__ == '__main__':
    preview(b)
