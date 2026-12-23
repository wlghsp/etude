import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from set1216 import YAML_PY
# 세트 1517: 배포 파이프라인 단원 155 — 첫 워크플로와 배포 전략. 64(도구 입문) 바로 뒤, 1220(손으로 파이프라인) 앞에 둔다.
# 근거: 2026-12-23 학습자 눈 점검. GitHub Actions 문법(on·jobs·steps·needs·secrets)이 소개 없이 1478·1494·1514·1495 의 문항에 나왔고,
#   롤링·블루그린·카나리의 뜻은 1223 실습 안에서야 나왔다.
# 샌드박스 linux: GitHub 은 없다. 학습자가 고친 워크플로 파일을 읽어 작업을 정말로 돌리는 작은 실행기 runflow 를 넣는다.
#   아는 것만 흉내 낸다: on(push·pull_request·branches), jobs, runs-on, needs, if(github.ref·github.event_name 의 == 비교와 &&), steps(name·run·uses: actions/checkout), env, ${{ secrets.X }}.
#   작업마다 새 폴더에서 시작하고 checkout 을 해야 저장소 파일이 있다(진짜와 같다). 모르는 키는 오류로 알린다. YAML 읽개는 1216 의 것에 여러 줄 run(|)만 더했다.
# 비교한 세트: 64(Jenkinsfile 구조·when·post), 1220(sh 로 파이프라인), 1478·1494·1514(캐시 키·매트릭스·if always·수동 실행 입력), 1495(시크릿 가리기 러너 만들기), 1223(HAProxy 로 전략 실행).


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


RUNFLOW = '#!/usr/bin/env python3\n# runflow: 워크플로 파일을 읽어 GitHub Actions 처럼 작업을 돌려 보는 연습용 실행기 (학습용 흉내)\n' + YAML_PY + r'''
import json, os, shutil, subprocess, sys, tempfile
class WErr(Exception): pass
def pre(text):
    """run: | 여러 줄을 큰따옴표 문자열 한 줄로 바꾼다"""
    out, L, i = [], text.split('\n'), 0
    while i < len(L):
        m = re.match(r'^(\s*(?:- )?)([A-Za-z_-]+):\s*\|-?\s*$', L[i])
        if not m: out.append(L[i]); i += 1; continue
        ind = len(m.group(1)); body = []; i += 1
        while i < len(L) and (not L[i].strip() or len(L[i]) - len(L[i].lstrip(' ')) > ind): body.append(L[i]); i += 1
        while body and not body[-1].strip(): body.pop()
        if not body: raise WErr(m.group(2) + ': | 아래에 내용이 없습니다')
        w = min(len(x) - len(x.lstrip(' ')) for x in body if x.strip())
        out.append('%s%s: %s' % (m.group(1), m.group(2), json.dumps('\n'.join(x[w:] for x in body), ensure_ascii=False)))
    return '\n'.join(out)
def need(c, msg):
    if not c: raise WErr(msg)
def lst(v): return v if isinstance(v, list) else [v]
def keys(d, ok, where):
    need(isinstance(d, dict), where + ' 가 비었거나 "키: 값" 모양이 아닙니다')
    bad = sorted(set(map(str, d)) - set(ok))
    need(not bad, '%s 에 모르는 키 %s (이 실행기가 아는 키: %s)' % (where, ', '.join(bad), ', '.join(ok)))
def parse(text):
    w = load(pre(text)); keys(w, ['name', 'on', 'env', 'jobs'], '워크플로 맨 위')
    need('on' in w, 'on 이 없습니다. 언제 돌릴지 정해야 합니다'); need(isinstance(w.get('jobs'), dict) and w['jobs'], 'jobs 가 없습니다')
    on = w['on']; on = {k: (v or {}) for k, v in on.items()} if isinstance(on, dict) else {k: {} for k in lst(on)}
    for k, v in on.items():
        need(k in ('push', 'pull_request'), 'on 에 모르는 이벤트 %s (이 실행기는 push 와 pull_request 만 압니다)' % k); keys(v, ['branches'], 'on.' + k)
    for n, j in w['jobs'].items():
        keys(j, ['name', 'runs-on', 'needs', 'if', 'env', 'steps'], 'jobs.' + n)
        need(j.get('runs-on'), 'jobs.%s 에 runs-on 이 없습니다' % n); need(isinstance(j.get('steps'), list) and j['steps'], 'jobs.%s 에 steps 목록이 없습니다' % n)
        for d in lst(j['needs']) if j.get('needs') else []: need(d in w['jobs'], 'jobs.%s 의 needs 에 적은 작업 %s 가 없습니다' % (n, d))
        for s in j['steps']:
            keys(s, ['name', 'run', 'uses', 'env', 'if'], 'jobs.%s 의 step' % n); need(('run' in s) != ('uses' in s), 'step 하나에는 run 이나 uses 중 하나만 적습니다')
            if 'uses' in s: need(str(s['uses']).startswith('actions/checkout@v'), '이 실행기는 uses 로 actions/checkout@v4 같은 checkout 만 압니다')
    w['on'] = on; return w
def glob_ok(name, pats):
    """GitHub 의 브랜치 글롭: * 는 / 를 뺀 아무 글자, ** 는 모든 글자, ! 는 앞에서 고른 것을 뺀다"""
    ok = False
    for g in map(str, pats):
        neg = g.startswith('!'); g = g[1:] if neg else g
        need(not re.search(r'[?+\[\]]', g), 'branches 의 %s: 이 실행기는 브랜치 이름과 *, **, ! 만 압니다' % g)
        rx = ''.join('.*' if x == '**' else '[^/]*' if x == '*' else re.escape(x) for x in re.split(r'(\*\*|\*)', g))
        if re.fullmatch(rx, name): ok = not neg
    return ok
def cond(e, gh):
    e = str(e).strip(); m = re.fullmatch(r'\$\{\{(.*)\}\}', e); e = m.group(1).strip() if m else e
    for p in e.split('&&'):
        m = re.fullmatch(r"\s*github\.(ref|ref_name|event_name)\s*(==|!=)\s*'([^']*)'\s*", p)
        need(m, "if 의 조건을 읽지 못했습니다: %s (이 실행기는 github.ref == 'refs/heads/main' 같은 비교와 && 만 압니다)" % p.strip())
        if (gh[m.group(1)] == m.group(3)) != (m.group(2) == '=='): return False
    return True
def subst(v, sec, gh, used):
    def f(m):
        k = m.group(1).strip()
        if k.startswith('secrets.'):
            x = sec.get(k[8:], '')
            if x: used.add(x)
            return x
        need(k.startswith('github.') and k[7:] in gh, '${{ %s }} 는 이 실행기가 모르는 값입니다' % k); return gh[k[7:]]
    return re.sub(r'\$\{\{(.*?)\}\}', f, str(v))
def run(text, event, branch, repo, sec, target='main', echo=True):
    """(작업: success|failure|skipped) 와 출력을 돌려준다. 돌 조건이 아니면 None"""
    out = []
    def p(s):
        for x in sorted(used, key=len, reverse=True): s = s.replace(x, '***')
        out.append(s)
        if echo: print(s, flush=True)
    used = set(); w = parse(text)
    gh = {'event_name': event, 'ref': 'refs/heads/' + branch if event == 'push' else 'refs/pull/7/merge', 'ref_name': branch if event == 'push' else '7/merge', 'sha': 'c0ffee1'}
    b = w['on'].get(event, {}).get('branches')
    if event not in w['on'] or (b and not glob_ok(branch if event == 'push' else target, lst(b))):
        p('이 이벤트(%s, 브랜치 %s)에는 돌지 않는 워크플로입니다.' % (event, branch)); return None, out
    res, todo = {}, list(w['jobs'])
    while todo:
        rd = [n for n in todo if all(d in res for d in (lst(w['jobs'][n]['needs']) if w['jobs'][n].get('needs') else []))]
        need(rd, 'needs 가 서로 물려 있습니다: ' + ', '.join(todo)); n = rd[0]; todo.remove(n); j = w['jobs'][n]
        if any(res[d] != 'success' for d in (lst(j['needs']) if j.get('needs') else [])) or ('if' in j and not cond(j['if'], gh)):
            res[n] = 'skipped'; p('- %s: 건너뜀' % n); continue
        d = tempfile.mkdtemp(prefix='runner-'); p('- %s: 새 러너에서 시작' % n); st = 'success'
        try:
            for s in j['steps']:
                if 'if' in s and not cond(s['if'], gh): continue
                if 'uses' in s: shutil.copytree(repo, d, dirs_exist_ok=True, ignore=shutil.ignore_patterns('.git')); p('    [checkout] 저장소를 받았습니다'); continue
                env = dict(PATH=os.environ.get('PATH', '/usr/bin:/bin'), HOME=d, CI='true', GITHUB_REF=gh['ref'], GITHUB_SHA=gh['sha'])
                for e in (w.get('env'), j.get('env'), s.get('env')):
                    if e: env.update({k: subst(v, sec, gh, used) for k, v in e.items()})
                c = subst(s['run'], sec, gh, used); p('    [run] ' + str(s.get('name') or c.split('\n')[0]))
                r = subprocess.run(['bash', '-e', '-c', c], cwd=d, env=env, capture_output=True, text=True, timeout=10)
                for x in (r.stdout + r.stderr).splitlines(): p('      ' + x)
                if r.returncode: st = 'failure'; p('    실패 (종료 코드 %d)' % r.returncode); break
        finally: shutil.rmtree(d, ignore_errors=True)
        res[n] = st; p('  %s: %s' % (n, '성공' if st == 'success' else '실패'))
    return res, out
if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ('push', 'pull_request'):
        sys.exit('쓰는 법: runflow push main      (main 에 push 했을 때)\n          runflow pull_request feature   (feature 에서 main 으로 PR 을 냈을 때)')
    repo = '/srv/repo'; sec = json.load(open('/srv/github/secrets.json')) if os.path.exists('/srv/github/secrets.json') else {}
    try: r, _ = run(open(repo + '/.github/workflows/ci.yml').read(), a[0], a[1], repo, sec)
    except (WErr, YErr) as e: sys.exit('워크플로 파일 오류: %s' % e)
    sys.exit(1 if r and 'failure' in r.values() else 0)
'''

# 채점: 학습자의 워크플로를 임시 저장소 사본에서 돌려 본다. T(이벤트, 브랜치, 테스트 통과?) → (결과, 출력, 배포 기록)
CHK = r'''
import json, os, shutil, sys, tempfile
src = open('/var/tmp/.lab_runflow.py').read(); m = {'__name__': 'rf'}; exec(compile(src, 'rf', 'exec'), m)
Y = open('/srv/repo/.github/workflows/ci.yml').read()
def T(ev, br, good=True, sec=None):
    d = tempfile.mkdtemp(prefix='chk-'); shutil.copytree('/var/tmp/.lab_repo', d, dirs_exist_ok=True)
    log = d + '.log'
    open(d + '/test.sh', 'w').write('echo tested >> %s\n%s\n' % (log, 'echo ok' if good else 'echo "1 failed"; exit 1'))
    if os.path.exists(d + '/deploy.sh'): open(d + '/deploy.sh', 'w').write('echo "deployed $DEPLOY_TOKEN" >> %s\n' % log)
    try: r, o = m['run'](Y, ev, br, d, sec or {}, echo=False)
    except Exception: r, o = 'error', []
    L = open(log).read().split('\n') if os.path.exists(log) else []
    shutil.rmtree(d, ignore_errors=True); os.path.exists(log) and os.remove(log)
    return r, o, L
'''


def ck(code):
    return "echo " + base64.b64encode((CHK + code).encode()).decode() + " | base64 -d | python3 - >/dev/null 2>&1"


def setup(files, secrets=None):
    s = "cd /; rm -rf /srv/repo /srv/github /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/repo/.github/workflows /srv/github; "
    s += put('/usr/local/bin/runflow', RUNFLOW) + "; chmod +x /usr/local/bin/runflow; cp /usr/local/bin/runflow /var/tmp/.lab_runflow.py; "
    s += "; ".join(put('/srv/repo/' + k, v) for k, v in files.items()) + "; cp -r /srv/repo /var/tmp/.lab_repo; "
    if secrets:
        s += f"T=$(od -An -N8 -tx1 /dev/urandom | tr -d ' \\n'); printf '{{\"DEPLOY_TOKEN\": \"dt_%s\"}}\\n' $T > /srv/github/secrets.json; sed -i \"s/__TOKEN__/dt_$T/\" /srv/repo/.github/workflows/ci.yml; "
    return s + "true"


TEST = '# 장바구니 계산이 맞는지 보는 테스트\n[ $((3 * 1200)) -eq 3600 ] && echo "3 passed"\n'
DEPLOY = '# 새 버전을 서버로 보낸다 (연습용: 보냈다고 적기만 한다)\necho "운영 서버에 배포했습니다"\n'
DEPLOY_T = '# 새 버전을 서버로 보낸다 (연습용)\n[ -n "$DEPLOY_TOKEN" ] || { echo "DEPLOY_TOKEN 이 없습니다"; exit 1; }\necho "토큰으로 로그인했습니다: $DEPLOY_TOKEN"\necho "운영 서버에 배포했습니다"\n'
RF = ('이 터미널에는 GitHub 이 없어서, 워크플로 파일을 읽어 작업을 정말로 돌려 보는 연습용 실행기 `runflow` 를 넣어 두었습니다.\n\n'
      '```\nrunflow push main                # main 에 push 했을 때\nrunflow push feature             # feature 브랜치에 push 했을 때\nrunflow pull_request feature     # feature 에서 main 으로 PR 을 냈을 때\n```\n\n')

b = SetBuilder(1517, '첫 워크플로와 배포 전략: push 하면 테스트 돌리기, 통과해야 배포하기, 토큰을 시크릿으로, 롤링·블루그린·카나리',
               'GitHub Actions 워크플로 파일을 처음부터 읽고 씁니다. 언제(on), 어떤 작업을(jobs), 무슨 순서로(needs) 돌릴지 적고, 테스트를 통과한 main 만 배포되게 하고, 파일에 적힌 토큰을 시크릿으로 옮깁니다. 새 버전을 내보내는 세 가지 방식(롤링·블루그린·카나리)의 차이도 정리합니다. 이 실습에는 GitHub 이 없어서 연습용 실행기로 워크플로를 돌립니다.',
               'linux', '배포 파이프라인', 155, 132, '🌱',
               [{"title": "GitHub Actions: Workflow syntax", "url": "https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions"},
                {"title": "GitHub Actions: Using secrets", "url": "https://docs.github.com/en/actions/security-for-github-actions/security-guides/using-secrets-in-github-actions"},
                {"title": "Kubernetes: Rolling update", "url": "https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#rolling-update-deployment"}], 1517)
b.use_case = '팀 저장소에 테스트·배포 워크플로를 처음 붙이고, 새 버전을 어떤 방식으로 내보낼지 근거를 대고 고를 수 있어요.'

b.order('push 한 뒤 벌어지는 일',
        '저장소에 `.github/workflows/ci.yml` 이 있습니다. 개발자가 `git push` 를 한 뒤 벌어지는 일을 순서대로 놓으세요.',
        '무엇을 돌릴지 먼저 고르고, 빈 컴퓨터를 하나 받고, 그 컴퓨터에 코드를 가져옵니다.',
        ['작업(job)마다 깨끗한 러너(가상 머신)가 하나씩 배정된다',
         '모든 step 의 종료 코드로 성공·실패가 정해져 커밋 옆에 표시된다',
         'GitHub 이 `on` 조건에 맞는 워크플로를 찾는다',
         '`run` 에 적은 명령을 위에서부터 차례로 실행한다',
         '`actions/checkout` 이 러너에 저장소 코드를 받아 온다'], [2, 0, 4, 3, 1],
        '워크플로 파일은 `on`(언제) → `jobs`(무슨 작업) → `steps`(차례로 할 일)로 되어 있습니다. 러너는 **빈 상태**로 시작하므로 코드가 필요하면 `actions/checkout` 부터 합니다. 명령 하나라도 0 이 아닌 코드로 끝나면 그 자리에서 작업이 실패로 멈춥니다.')

b.nt('push 와 PR 마다 테스트 돌리기',
     '`/srv/repo` 는 테스트 `test.sh` 가 있는 저장소입니다. 워크플로 파일 `/srv/repo/.github/workflows/ci.yml` 은 뼈대만 있어 아직 테스트를 돌리지 않습니다.\n\n'
     '이 파일을 채워 다음을 만족하게 하세요.\n- 어느 브랜치에 **push** 하든, 그리고 **pull_request** 를 내도 돈다\n- 작업 `test` 가 저장소를 받은(`uses: actions/checkout@v4`) 뒤 `sh test.sh` 를 실행한다\n\n'
     + RF + '먼저 지금 파일로 돌려 보고, 고친 뒤 세 경우를 모두 돌려 보세요.',
     '이벤트가 여러 개면 `on: [push, pull_request]` 처럼 목록으로 적습니다. `steps` 의 항목은 `- uses: ...` 나 `- run: ...` 으로 시작합니다. checkout 없이 돌리면 왜 실패하는지도 확인해 보세요.',
     "cat > /srv/repo/.github/workflows/ci.yml <<'EOF'\nname: ci\non: [push, pull_request]\n\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - run: sh test.sh\nEOF\n"
     "runflow push feature\nrunflow pull_request feature\n\n"
     '# checkout 을 빼면 러너에 파일이 하나도 없어 "test.sh 를 찾을 수 없다" 로 실패한다. on 에 pull_request 를 넣어야 합치기 전에 결과를 볼 수 있다',
     setup({'test.sh': TEST, '.github/workflows/ci.yml': 'name: ci\n# 언제 돌릴지\non:\n  push:\n    branches: [main]\n\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - run: echo "여기에서 테스트를 돌려야 합니다"\n'}),
     [chk('main·다른 브랜치의 push 와 PR 에서 모두 test 작업이 테스트를 돌린다', ck("for ev, br in (('push', 'main'), ('push', 'feature-x'), ('push', 'feature/login'), ('pull_request', 'feature-x')):\n    r, o, L = T(ev, br)\n    if not isinstance(r, dict) or r.get('test') != 'success' or 'tested' not in L: sys.exit(1)\n")),
      chk('테스트가 실패하면 test 작업도 실패한다', ck("r, o, L = T('push', 'main', good=False)\nif not isinstance(r, dict) or r.get('test') != 'failure' or 'tested' not in L: sys.exit(1)\n"))])

b.nt('테스트를 통과한 main 만 배포하기',
     '`/srv/repo/.github/workflows/ci.yml` 에는 작업이 두 개 있습니다. `test` 는 테스트를 돌리고 `deploy` 는 운영 서버에 배포합니다. 그런데 테스트가 깨져도 배포되고, PR 만 내도 배포됩니다. 작업들은 따로 적지 않으면 **서로 기다리지 않고 동시에** 돌기 때문입니다.\n\n'
     '이 파일을 고쳐 `deploy` 가 다음일 때만 돌게 하세요.\n- `test` 작업이 **성공한 뒤**에만\n- **main 브랜치에 push** 했을 때만(PR 이나 다른 브랜치에서는 건너뜀)\n\n`test` 는 지금처럼 모든 push 와 PR 에서 돌아야 합니다.\n\n'
     + RF + '테스트가 깨진 경우는 `test.sh` 끝에 `exit 1` 을 잠깐 넣어 보면 됩니다.',
     "먼저 끝나야 할 작업은 `needs`, 돌 조건은 작업의 `if` 에 적습니다. main 에 push 한 것인지는 `github.ref == 'refs/heads/main'` 으로 알 수 있습니다.",
     "sed -i \"s#^  deploy:#  deploy:\\n    needs: test\\n    if: github.ref == 'refs/heads/main'#\" /srv/repo/.github/workflows/ci.yml\ncat /srv/repo/.github/workflows/ci.yml\n"
     "runflow push main\nrunflow push feature\nrunflow pull_request feature\n\n"
     "# needs 로 이은 작업은 앞 작업이 실패하면 건너뛴다. PR 에서는 github.ref 가 refs/pull/번호/merge 라 main 과 같지 않다",
     setup({'test.sh': TEST, 'deploy.sh': DEPLOY, '.github/workflows/ci.yml': 'name: ci\non: [push, pull_request]\n\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - run: sh test.sh\n\n  deploy:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - run: sh deploy.sh\n'}),
     [chk('main 에 push 하면 테스트를 한 뒤 배포한다', ck("r, o, L = T('push', 'main')\nif not isinstance(r, dict) or r.get('test') != 'success' or r.get('deploy') != 'success' or [x.split()[0] for x in L if x][:2] != ['tested', 'deployed']: sys.exit(1)\n")),
      chk('테스트가 실패하면 배포하지 않는다', ck("r, o, L = T('push', 'main', good=False)\nif not isinstance(r, dict) or r.get('test') != 'failure' or any(x.startswith('deployed') for x in L): sys.exit(1)\n")),
      chk('다른 브랜치와 PR 에서는 테스트만 돌린다', ck("for ev, br in (('push', 'feature-x'), ('pull_request', 'feature-x')):\n    r, o, L = T(ev, br)\n    if not isinstance(r, dict) or r.get('test') != 'success' or any(x.startswith('deployed') for x in L): sys.exit(1)\n"))])

b.nt('파일에 적힌 배포 토큰을 시크릿으로 옮기기',
     '`/srv/repo/.github/workflows/ci.yml` 에 배포 토큰이 그대로 적혀 있습니다. 저장소를 볼 수 있는 사람이면 누구나 이 토큰으로 배포할 수 있습니다.\n\n'
     '토큰은 이미 저장소 설정의 시크릿 `DEPLOY_TOKEN` 으로 등록해 두었습니다(이 실습에서는 `/srv/github/secrets.json` 이 그 역할을 합니다). 워크플로가 **시크릿에서 토큰을 읽어** `deploy.sh` 에 환경 변수 `DEPLOY_TOKEN` 으로 넘기게 고치고, 파일에서 토큰 값을 없애세요.\n\n'
     + RF + '고치기 전과 뒤에 `runflow push main` 의 출력에서 토큰이 어떻게 보이는지 비교해 보세요.',
     '시크릿은 `${{ secrets.이름 }}` 으로 읽습니다. 지금 토큰 값이 적힌 `env` 의 그 자리에 넣으면 됩니다.',
     "sed -i 's/DEPLOY_TOKEN: .*/DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}/' /srv/repo/.github/workflows/ci.yml\ncat /srv/repo/.github/workflows/ci.yml\nrunflow push main\n\n"
     '# 시크릿에서 읽은 값은 로그에 *** 로 가려진다. 이미 커밋한 토큰은 파일에서 지워도 git 기록에 남으므로, 실제로는 새 토큰으로 바꾸고 옛 토큰은 못 쓰게 한다',
     setup({'deploy.sh': DEPLOY_T, 'test.sh': TEST, '.github/workflows/ci.yml': 'name: deploy\non:\n  push:\n    branches: [main]\n\njobs:\n  deploy:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@v4\n      - run: sh deploy.sh\n        env:\n          DEPLOY_TOKEN: __TOKEN__\n'}, secrets=True),
     [chk('워크플로 파일에 토큰 값이 없다', "t=$(sed 's/.*: \"\\(.*\\)\".*/\\1/' /srv/github/secrets.json); [ -n \"$t\" ] && [ -s /srv/repo/.github/workflows/ci.yml ] && ! grep -qF -- \"${t#dt_}\" /srv/repo/.github/workflows/ci.yml"),
      chk('main 에 push 하면 deploy.sh 가 시크릿의 토큰을 받아 배포한다', ck("for v in ('dt_aaaa1111', 'dt_bbbb2222'):\n    r, o, L = T('push', 'main', sec={'DEPLOY_TOKEN': v})\n    if not isinstance(r, dict) or 'failure' in r.values() or ('deployed ' + v) not in L: sys.exit(1)\n"))])

b.choice('앞 작업에서 만든 파일이 없다',
         '`build` 작업이 `dist/app.zip` 을 만들고, `needs: build` 인 `deploy` 작업이 그 파일을 올리려 합니다. 그런데 `deploy` 에서 "dist/app.zip: No such file" 오류가 납니다. 왜 그럴까요?',
         '두 작업이 같은 컴퓨터에서 도는지 떠올려 보세요.',
         ['작업마다 새 러너라 파일이 이어지지 않는다. 아티팩트로 올리고 받는다',
          '`needs` 는 순서만 뒤집는다. `deploy` 를 `build` 보다 위에 적어야 한다',
          '`dist` 는 예약된 이름이다. 결과물 폴더의 이름을 `build` 로 바꿔야 한다',
          'zip 은 러너가 끝날 때 지운다. 압축하지 않은 폴더째로 두어야 한다'], 0,
         '작업(job)마다 깨끗한 러너가 따로 배정되므로 파일·설치한 도구·환경 변수가 이어지지 않습니다. `build` 에서 `actions/upload-artifact` 로 올리고 `deploy` 에서 `actions/download-artifact` 로 받습니다. 같은 작업 안의 step 끼리는 같은 폴더를 쓰므로 그대로 이어집니다.')

b.fill('새 버전을 내보내는 방식의 이름',
       '세 가지 배포 방식의 설명입니다. 빈칸에 알맞은 이름을 고르세요.',
       '하나는 "차례로 굴러가듯", 하나는 "두 벌의 색깔", 하나는 "탄광에 먼저 데려간 새" 에서 온 이름입니다.',
       '{0}: 서버를 한두 대씩 차례로 새 버전으로 바꾼다\n{1}: 새 버전을 한 벌 더 띄워 두고 트래픽을 한 번에 옮긴다\n{2}: 사용자 5% 에게만 먼저 보내 보고 괜찮으면 늘린다', ['롤링', '블루그린', '카나리', '재생성', '핫픽스', '스냅샷'], [0, 1, 2],
       '**롤링**은 서버를 더 쓰지 않지만 바꾸는 동안 두 버전이 섞입니다. **블루그린**은 서버가 두 배로 들지만 전환과 되돌리기가 빠릅니다. **카나리**는 문제를 일부 사용자에서 멈추지만 두 버전을 비교할 지표가 있어야 합니다. 재생성(recreate)은 다 내리고 새로 띄우는 방식이라 그동안 서비스가 멈춥니다.')

b.choice('방식 고르기',
         '결제 서비스의 새 버전을 냅니다. 테스트 환경에서는 재현되지 않는 오류가 걱정되어, 문제가 있더라도 **영향받는 사용자를 최소로** 하고 싶습니다. 버전별 오류율을 볼 수 있는 대시보드가 있습니다. 가장 알맞은 방식은?',
         '문제가 생겼을 때 몇 퍼센트의 사용자가 겪는지를 방식마다 비교해 보세요.',
         ['카나리: 1% 만 새 버전으로 보내고 오류율을 비교하며 늘린다',
          '블루그린: 새 버전을 한 벌 띄워 두고 모든 트래픽을 한 번에 옮긴다',
          '롤링: 서버를 한 대씩 바꾸고, 끝나면 대시보드를 확인한다',
          '재생성: 새벽에 모두 내린 뒤 새 버전만 띄워 확인한다'], 0,
         '실제 트래픽에서만 드러나는 문제라면 **적은 비율에 먼저** 보내 보는 카나리가 맞습니다. 블루그린은 되돌리기는 빠르지만 전환한 순간 모든 사용자가 겪습니다. 롤링은 지표를 보고 멈추는 단계가 없으면 끝까지 퍼집니다. 재생성은 서비스가 멈추고, 역시 모두가 겪습니다. 세 방식을 직접 해 보는 실습은 이 단원 뒤쪽에 있습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# on 은 언제 돌지다. 목록으로 적으면 어느 브랜치에 push 하든, PR 을 내든 돈다
```edit /srv/repo/.github/workflows/ci.yml
 # 언제 돌릴지
-on:
-  push:
-    branches: [main]
+on: [push, pull_request]
 
```

# 러너는 빈 폴더에서 시작한다. 저장소를 받는 단계가 테스트보다 먼저 와야 한다
```edit /srv/repo/.github/workflows/ci.yml
     steps:
-      - run: echo "여기에서 테스트를 돌려야 합니다"
+      - uses: actions/checkout@v4
+      - run: sh test.sh
```

runflow push main
runflow push feature
runflow pull_request feature

# checkout 을 빼면 러너에 파일이 하나도 없어 "test.sh 를 찾을 수 없다" 로 실패한다. on 에 pull_request 를 넣어야 합치기 전에 결과를 볼 수 있다''',
    3: '''# needs 는 "이 작업이 성공한 뒤에", if 는 "이 조건일 때만" 이다.
# PR 의 github.ref 는 refs/heads/main 이 아니어서 이 조건 하나로 함께 걸러진다
```edit /srv/repo/.github/workflows/ci.yml
   deploy:
+    needs: test
+    if: github.ref == 'refs/heads/main'
     runs-on: ubuntu-latest
```

runflow push main
runflow push feature
runflow pull_request feature

# needs 로 이은 작업은 앞 작업이 실패하면 건너뛴다. PR 에서는 github.ref 가 refs/pull/번호/merge 라 main 과 같지 않다''',
    4: EX + '''# 고치기 전에는 로그에 토큰이 그대로 보인다
runflow push main

# 토큰 값 자리에 시크릿 이름을 적는다
```edit /srv/repo/.github/workflows/ci.yml
         env:
-          DEPLOY_TOKEN: dt_a7fbd2dc1f112de7
+          DEPLOY_TOKEN: ${{ secrets.DEPLOY_TOKEN }}
```

runflow push main

# 시크릿에서 읽은 값은 로그에 *** 로 가려진다. 이미 커밋한 토큰은 파일에서 지워도 git 기록에 남으므로, 실제로는 새 토큰으로 바꾸고 옛 토큰은 못 쓰게 한다''',
})

if __name__ == '__main__':
    preview(b)
