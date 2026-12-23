import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1232: 배포 파이프라인 단원 158(장애 대응) 실습 — 1221(배포 장애 손연습) 뒤에 둔다.
# 근거: gap_middleware.md D16 "GitOps·Argo CD" 가 82 의 개념 퀴즈뿐(얕음)이다. 드리프트·sync 실패를 손으로 다루는 실습이 없다.
# 샌드박스 linux: GitOps 저장소는 진짜 git 저장소로 만들고, Argo CD·kubectl 이 없으니 그 출력(app list, app diff, app sync, get -o yaml, custom-columns)은
#   실제 형식을 흉내 낸 파일로 준다. 값은 실행마다 무작위, 정답·기대 해시는 /var/tmp/.lab_* 에 둔다(위협 모델 안).
# 비교한 세트: 82(GitOps 개념·selfHeal 퀴즈), 763:2(scale 해도 HPA 가 줄이는 Deployment, kubectl 로 HPA 범위 고침), 639(Helm 릴리스 이력·get values),
#   383(helm create·show values), 1220:1(바뀐 경로로 빌드할 서비스 고르기), 1221(릴리스 링크 롤백), 626·640(git 되돌리기).
#   겹치지 않게: Synced 인데 Degraded 인 앱 고르기, 커밋된 원하는 상태와 실제 상태 비교(HPA 가 맡은 replicas 제외, 커밋 안 된 수정 무시),
#   HPA 가 있는 앱에서 replicas 를 저장소에서 빼 끝없는 OutOfSync 없애기, 손으로 넣은 핫픽스를 selfHeal 을 켜기 전에 저장소에 남기기,
#   sync 실패 메시지로 깨진 매니페스트를 찾아 저장소에서 고치기만 다룬다. Helm values 우선순위와 ignoreDifferences 는 퀴즈로.


def py(src, args=''):
    return 'python3 -c "$(echo ' + base64.b64encode(src.encode()).decode() + ' | base64 -d)"' + (' ' + args if args else '')


R = "/srv/gitops"
PREP = ("rm -rf /srv/gitops /srv/live /root/*.txt /var/tmp/.lab*; mkdir -p /srv/live; "
        "git config --global user.name 'ops' && git config --global user.email 'ops@example.com' && git config --global init.defaultBranch main")

LIB = r'''
import random, subprocess, os, hashlib
r = random.SystemRandom()
R = '/srv/gitops'
NAMES = ['web', 'api', 'cart', 'search', 'auth', 'billing', 'worker', 'notify']
def git(*a):
    return subprocess.run(('git', '-C', R) + a, check=True, capture_output=True, text=True).stdout.strip()
def dep(a, rep, tag, port, sidecar=False):
    s = ('apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  name: %s\n  namespace: shop\nspec:\n' % a)
    if rep is not None: s += '  replicas: %d\n' % rep
    s += ('  selector:\n    matchLabels:\n      app: %s\n  template:\n    metadata:\n      labels:\n        app: %s\n    spec:\n      containers:\n'
          '        - name: %s\n          image: registry.example.com/shop/%s:%s\n          ports:\n            - containerPort: %d\n' % (a, a, a, a, tag, port))
    if sidecar:
        s += '        - name: log-agent\n          image: registry.example.com/ops/log-agent:2.4.1\n'
    return s
def svc(a, port):
    return ('apiVersion: v1\nkind: Service\nmetadata:\n  name: %s\n  namespace: shop\nspec:\n  selector:\n    app: %s\n  ports:\n    - port: 80\n      targetPort: %d\n' % (a, a, port))
def hpa(a):
    return ('apiVersion: autoscaling/v2\nkind: HorizontalPodAutoscaler\nmetadata:\n  name: %s\n  namespace: shop\nspec:\n  scaleTargetRef:\n    apiVersion: apps/v1\n    kind: Deployment\n'
            '    name: %s\n  minReplicas: 2\n  maxReplicas: 10\n  metrics:\n    - type: Resource\n      resource:\n        name: cpu\n        target:\n          type: Utilization\n          averageUtilization: 70\n' % (a, a))
def tag():
    return '1.%d.%d' % (r.randint(2, 9), r.randint(0, 12))
def w(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True); open(path, 'w').write(text)
def repo(apps):
    os.makedirs(R); git('init', '-q', '-b', 'main')
    open(R + '/README.md', 'w').write('# shop GitOps 저장소\nArgo CD 앱 shop 이 apps/ 아래 매니페스트를 클러스터의 shop 네임스페이스에 맞춘다.\n')
    for a, x in apps.items():
        w('%s/apps/%s/deployment.yaml' % (R, a), dep(a, x['rep'], x['tag'], x['port'], x.get('sidecar', False)))
        w('%s/apps/%s/service.yaml' % (R, a), svc(a, x['port']))
        if x.get('hpa'): w('%s/apps/%s/hpa.yaml' % (R, a), hpa(a))
    git('add', '-A'); git('commit', '-q', '-m', 'shop: 첫 구성')
def table(rows):
    wd = [max(len(r_[i]) for r_ in rows) for i in range(len(rows[0]))]
    return ''.join('  '.join(c.ljust(wd[i]) for i, c in enumerate(r_[:-1])) + '  ' + r_[-1] + '\n' for r_ in rows)
def sha(t):
    return hashlib.sha256(t.encode()).hexdigest()
'''

# ---------------------------------------------------------------- 1. Synced 인데 Degraded
GEN1 = LIB + r'''
names = ['shop-' + n for n in r.sample(NAMES, 8)]
combos = [('Synced', 'Degraded'), ('Synced', 'Degraded'), ('OutOfSync', 'Degraded'), ('Synced', 'Progressing'), ('OutOfSync', 'Healthy'), ('Synced', 'Healthy'), ('OutOfSync', 'Missing')]
combos += [r.choice([('Synced', 'Healthy'), ('Synced', 'Degraded'), ('OutOfSync', 'Healthy'), ('Synced', 'Suspended')])]
r.shuffle(combos)
rows = [['NAME', 'CLUSTER', 'NAMESPACE', 'PROJECT', 'STATUS', 'HEALTH', 'SYNCPOLICY', 'CONDITIONS', 'REPO', 'PATH', 'TARGET']]
ans = []
for n, (st, he) in zip(names, combos):
    pol = r.choice(['Auto-Prune', 'Auto', '<none>'])
    cond = 'SyncError' if (st == 'OutOfSync' and he == 'Degraded' and r.random() < 0.5) else '<none>'
    rows.append(['argocd/' + n, 'https://kubernetes.default.svc', 'shop', 'default', st, he, pol, cond,
                 'https://git.example.com/ops/shop-gitops.git', 'apps/' + n[5:], 'main'])
    if st == 'Synced' and he == 'Degraded': ans.append(n)
open('/srv/live/app-list.txt', 'w').write(table(rows))
open('/var/tmp/.lab_answer', 'w').write(''.join(x + '\n' for x in sorted(ans)))
'''
S1 = PREP + "; " + py(GEN1)

# ---------------------------------------------------------------- 2. 원하는 상태와 실제 상태 비교
GEN2 = LIB + r'''
names = r.sample(NAMES, 7)
apps = {a: dict(rep=r.randint(2, 5), tag=tag(), port=r.choice([8080, 8000, 9000, 3000]), hpa=False) for a in names}
roles = names[:]; r.shuffle(roles)
img_drift, wt_hide, wt_fake, rep_drift, hpa_ok, hpa_img = roles[0], roles[1], roles[2], roles[3], roles[4], roles[5]
for a in (hpa_ok, hpa_img): apps[a]['hpa'] = True
repo(apps)
live = {a: dict(tag=x['tag'], rep=x['rep']) for a, x in apps.items()}
newtag = lambda t: t.rsplit('.', 1)[0] + '.' + str(int(t.rsplit('.', 1)[1]) + r.randint(1, 3))
live[img_drift]['tag'] = newtag(apps[img_drift]['tag'])
live[wt_hide]['tag'] = newtag(apps[wt_hide]['tag'])
live[rep_drift]['rep'] = apps[rep_drift]['rep'] + r.choice([-1, 1, 2])
live[hpa_ok]['rep'] = apps[hpa_ok]['rep'] + r.randint(2, 5)
live[hpa_img]['rep'] = apps[hpa_img]['rep'] + r.randint(2, 5); live[hpa_img]['tag'] = newtag(apps[hpa_img]['tag'])
# 작업 폴더의 커밋 안 된 수정: 하나는 실제와 같게(진짜 드리프트를 가린다), 하나는 실제와 다르게(없는 드리프트를 만든다)
x = apps[wt_hide]; w('%s/apps/%s/deployment.yaml' % (R, wt_hide), dep(wt_hide, x['rep'], live[wt_hide]['tag'], x['port']))
x = apps[wt_fake]; w('%s/apps/%s/deployment.yaml' % (R, wt_fake), dep(wt_fake, x['rep'], newtag(x['tag']), x['port']))
rows = [['NAME', 'IMAGE', 'REPLICAS']] + [[a, 'registry.example.com/shop/%s:%s' % (a, live[a]['tag']), str(live[a]['rep'])] for a in sorted(names)]
wd = [max(len(r_[i]) for r_ in rows) for i in range(3)]
open('/srv/live/deployments.txt', 'w').write(''.join('   '.join(c.ljust(wd[i]) for i, c in enumerate(r_)).rstrip() + '\n' for r_ in rows))
ans = [a for a in names if live[a]['tag'] != apps[a]['tag'] or (not apps[a]['hpa'] and live[a]['rep'] != apps[a]['rep'])]
open('/var/tmp/.lab_answer', 'w').write(''.join(x + '\n' for x in sorted(ans)))
'''
S2 = PREP + "; " + py(GEN2)

# ---------------------------------------------------------------- 3. HPA 가 맡은 replicas 를 저장소에서 빼기
GEN3 = LIB + r'''
names = r.sample(NAMES, 6)
apps = {a: dict(rep=r.randint(2, 4), tag=tag(), port=r.choice([8080, 8000, 9000]), hpa=False) for a in names}
for a in r.sample(names, r.randint(2, 3)): apps[a]['hpa'] = True
repo(apps)
diff = ''
for a in sorted(names):
    if apps[a]['hpa']:
        ln = r.randint(150, 190)
        diff += '===== apps/Deployment shop/%s ======\n%dc%d\n<   replicas: %d\n---\n>   replicas: %d\n' % (a, ln, ln, apps[a]['rep'] + r.randint(2, 6), apps[a]['rep'])
open('/srv/live/app-diff.txt', 'w').write(diff)
exp = ''.join('%s %s\n' % (a, sha(dep(a, None if x['hpa'] else x['rep'], x['tag'], x['port']))) for a, x in sorted(apps.items()))
open('/var/tmp/.lab_exp', 'w').write(exp)
open('/var/tmp/.lab_files', 'w').write(''.join('apps/%s/deployment.yaml\n' % a for a in sorted(names) if apps[a]['hpa']))
open('/var/tmp/.lab_orig', 'w').write(git('rev-parse', 'HEAD') + '\n')
'''
S3 = PREP + "; " + py(GEN3)

# 커밋 문제 공통 체크: 작업 폴더가 깨끗하고, 원래 커밋 위에 새 커밋을 쌓았고(이력 고쳐 쓰기 없음), 바뀐 파일이 정해진 것뿐이다
COMMITTED = (f"[ -s /var/tmp/.lab_orig ] && o=$(cat /var/tmp/.lab_orig) && [ -z \"$(git -C {R} status --porcelain)\" ] && "
             f"[ \"$(git -C {R} rev-parse HEAD)\" != \"$o\" ] && git -C {R} merge-base --is-ancestor $o HEAD && "
             f"[ \"$(git -C {R} diff --name-only $o HEAD | sort | tr '\\n' ' ')\" = \"$(sort /var/tmp/.lab_files | tr '\\n' ' ')\" ]")
C3 = (f"[ -s /var/tmp/.lab_exp ] && while read -r a h; do [ \"$(git -C {R} show HEAD:apps/$a/deployment.yaml 2>/dev/null | sha256sum | cut -d' ' -f1)\" = \"$h\" ] || exit 1; done < /var/tmp/.lab_exp")

# ---------------------------------------------------------------- 4. 손으로 넣은 핫픽스를 저장소에 남기기
GEN4 = LIB + r'''
names = r.sample(NAMES, 5)
apps = {a: dict(rep=r.randint(2, 4), tag=tag(), port=r.choice([8080, 8000, 9000]), sidecar=(r.random() < 0.5)) for a in names}
hot = r.choice(names); apps[hot]['sidecar'] = True
repo(apps)
x = apps[hot]; ht = x['tag'] + '-hotfix' + str(r.randint(1, 3))
img = 'registry.example.com/shop/%s:%s' % (hot, ht)
live = ('apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  annotations:\n    deployment.kubernetes.io/revision: "%d"\n'
        '  creationTimestamp: "2026-11-02T04:12:09Z"\n  generation: %d\n  labels:\n    app.kubernetes.io/instance: shop\n  name: %s\n  namespace: shop\n'
        '  resourceVersion: "%d"\n  uid: 5b1f0c2e-%04x-4c1d-9a7e-%012x\nspec:\n  progressDeadlineSeconds: 600\n  replicas: %d\n  revisionHistoryLimit: 10\n'
        '  selector:\n    matchLabels:\n      app: %s\n  strategy:\n    rollingUpdate:\n      maxSurge: 25%%\n      maxUnavailable: 25%%\n    type: RollingUpdate\n'
        '  template:\n    metadata:\n      annotations:\n        kubectl.kubernetes.io/restartedAt: "2026-12-14T22:41:37Z"\n      labels:\n        app: %s\n    spec:\n      containers:\n'
        '      - image: %s\n        imagePullPolicy: IfNotPresent\n        name: %s\n        ports:\n        - containerPort: %d\n          protocol: TCP\n'
        '        resources: {}\n        terminationMessagePath: /dev/termination-log\n        terminationMessagePolicy: File\n'
        '      - image: registry.example.com/ops/log-agent:2.4.1\n        imagePullPolicy: IfNotPresent\n        name: log-agent\n        resources: {}\n'
        '        terminationMessagePath: /dev/termination-log\n        terminationMessagePolicy: File\n'
        '      dnsPolicy: ClusterFirst\n      restartPolicy: Always\n      schedulerName: default-scheduler\n      securityContext: {}\n      terminationGracePeriodSeconds: 30\n'
        'status:\n  availableReplicas: %d\n  observedGeneration: %d\n  readyReplicas: %d\n  replicas: %d\n  updatedReplicas: %d\n'
        % (r.randint(12, 30), r.randint(12, 30), hot, r.randint(100000, 999999), r.randint(0, 65535), r.getrandbits(48), x['rep'], hot, hot, img, hot, x['port'],
           x['rep'], r.randint(12, 30), x['rep'], x['rep'], x['rep']))
open('/srv/live/%s.yaml' % hot, 'w').write(live)
open('/srv/live/incident.txt', 'w').write(
    '[장애 기록] 어젯밤 %s 의 메모리 누수로 Pod 가 계속 재시작했습니다.\n'
    '- 급해서 저장소를 거치지 않고 kubectl set image 로 핫픽스 이미지를 바로 넣었습니다(그때 Argo CD 앱 shop 의 selfHeal 은 꺼 두었습니다).\n'
    '- 지금 클러스터의 실제 상태는 /srv/live/%s.yaml 에 받아 두었습니다(kubectl get deploy %s -n shop -o yaml).\n'
    '- 오늘 selfHeal 을 다시 켤 예정입니다.\n' % (hot, hot, hot))
open('/var/tmp/.lab_exp', 'w').write('%s %s\n' % (hot, sha(dep(hot, x['rep'], ht, x['port'], True))))
open('/var/tmp/.lab_files', 'w').write('apps/%s/deployment.yaml\n' % hot)
open('/var/tmp/.lab_orig', 'w').write(git('rev-parse', 'HEAD') + '\n')
'''
S4 = PREP + "; " + py(GEN4)

# ---------------------------------------------------------------- 5. sync 실패 메시지로 깨진 매니페스트 고치기
GEN5 = LIB + r'''
names = r.sample(NAMES, 6)
apps = {a: dict(rep=r.randint(2, 4), tag=tag(), port=r.choice([8080, 8081, 8000, 9000, 3000, 5000])) for a in names}
repo(apps)
bad = r.choice(names); x = apps[bad]
wrong = 70000 + r.randint(0, 999)   # 늘 65535 를 넘는 값(메시지가 거짓이 되지 않게)
w('%s/apps/%s/deployment.yaml' % (R, bad), dep(bad, x['rep'], x['tag'], wrong))
git('commit', '-q', '-am', '%s: 포트 설정 정리' % bad)
rev = git('rev-parse', 'HEAD')
open('/var/tmp/.lab_orig', 'w').write(rev + '\n')
open('/var/tmp/.lab_exp', 'w').write('%s %s\n' % (bad, sha(dep(bad, x['rep'], x['tag'], x['port']))))
open('/var/tmp/.lab_files', 'w').write('apps/%s/deployment.yaml\n' % bad)
rows = [['TIMESTAMP', 'GROUP', 'KIND', 'NAMESPACE', 'NAME', 'STATUS', 'HEALTH', 'HOOK', 'MESSAGE']]
t = '2026-12-15T09:%02d:%02d+09:00' % (r.randint(10, 50), r.randint(0, 59))
for a in sorted(names):
    rows.append([t, '', 'Service', 'shop', a, 'Synced', 'Healthy', '', 'service/%s unchanged' % a])
for a in sorted(names):
    if a == bad:
        rows.append([t, 'apps', 'Deployment', 'shop', a, 'SyncFailed', 'Healthy', '',
                     'Deployment.apps "%s" is invalid: spec.template.spec.containers[0].ports[0].containerPort: Invalid value: %d: must be between 1 and 65535, inclusive' % (a, wrong)])
    else:
        rows.append([t, 'apps', 'Deployment', 'shop', a, 'Synced', 'Healthy', '', 'deployment.apps/%s unchanged' % a])
out = table(rows) + ('\nName:               argocd/shop\nProject:            default\nServer:             https://kubernetes.default.svc\nNamespace:          shop\n'
       'Repo:               https://git.example.com/ops/shop-gitops.git\nTarget:             main\nPath:               apps\nSyncWindow:         Sync Allowed\n'
       'Sync Policy:        Manual\nSync Status:        OutOfSync from main (%s)\nHealth Status:      Healthy\n\n'
       'Operation:          Sync\nSync Revision:      %s\nPhase:              Failed\nStart:              %s\nFinished:           %s\nDuration:           2s\n'
       'Message:            one or more objects failed to apply, reason: Deployment.apps "%s" is invalid: spec.template.spec.containers[0].ports[0].containerPort: Invalid value: %d: must be between 1 and 65535, inclusive\n'
       % (rev[:7], rev, t, t, bad, wrong))
open('/srv/live/sync-result.txt', 'w').write(out)
'''
S5 = PREP + "; " + py(GEN5)


def same_list(path):
    return (f"[ -s /var/tmp/.lab_answer ] && [ -s {path} ] && "
            f"[ \"$(sed 's/[[:space:]]*$//; s|^argocd/||' {path} | grep -v '^$' | sort -u | tr '\\n' ' ')\" = \"$(sort /var/tmp/.lab_answer | tr '\\n' ' ')\" ]")


b = SetBuilder(1232, 'GitOps 드리프트 다루기: Synced 인데 망가진 앱, 저장소와 실제 비교, HPA 와 싸우는 replicas, 저장소에 남기는 핫픽스, sync 실패 고치기',
               '진짜 git 으로 만든 GitOps 저장소와 Argo CD·kubectl 출력을 보고, 원하는 상태(저장소)와 실제 상태(클러스터)가 어긋난 일을 다룹니다. '
               'Synced 인데 망가진 앱을 골라내고, 커밋된 값과 실제 값을 비교하고, HPA 가 맡은 replicas 를 저장소에서 빼고, 손으로 넣은 핫픽스를 저장소에 남기고, sync 실패 메시지로 깨진 매니페스트를 고칩니다.',
               'linux', '배포 파이프라인', 158, 141, '🧭',
               [{"title": "Argo CD: Sync 상태와 Health 상태", "url": "https://argo-cd.readthedocs.io/en/stable/operator-manual/health/"},
                {"title": "Argo CD: Automated Sync Policy(selfHeal)", "url": "https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/"},
                {"title": "Argo CD: Diffing Customization(ignoreDifferences)", "url": "https://argo-cd.readthedocs.io/en/stable/user-guide/diffing/"},
                {"title": "Kubernetes: HPA 와 Deployment 의 replicas", "url": "https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/#migrating-deployments-and-statefulsets-to-horizontal-autoscaling"},
                {"title": "Helm: values 파일 우선순위", "url": "https://helm.sh/docs/chart_template_guide/values_files/"}], 1232)
b.use_case = 'GitOps 로 배포하는 팀에서 저장소와 클러스터가 어긋났을 때 어느 쪽을 고칠지 정하고, 고칠 것은 저장소에 커밋으로 남길 수 있어요.'

NOTE = '이 연습 서버에는 Argo CD 와 kubectl 이 없어서, 그 출력은 `/srv/live/` 에 파일로 받아 두었습니다.'

# 1
b.nt('Synced 인데 망가진 앱 고르기',
     f'`/srv/live/app-list.txt` 는 `argocd app list` 출력입니다. {NOTE}\n\n'
     '`STATUS` 는 클러스터가 저장소와 같은지(`Synced`/`OutOfSync`), `HEALTH` 는 실제로 잘 도는지(`Healthy`/`Progressing`/`Degraded`/`Missing`/`Suspended`)를 뜻합니다. '
     '이번에는 "저장소대로 다 맞춰졌는데도 망가진" 앱, 곧 다시 sync 해 봐야 소용없을 가능성이 커서 **먼저 저장소 쪽 원인을 의심할 앱**을 찾으려 합니다.\n\n'
     '그런 앱의 이름(`argocd/` 뒤의 `shop-...`)을 한 줄에 하나씩 `/root/fix-in-git.txt` 에 적으세요.',
     '두 칸을 함께 봐야 합니다. 칸이 공백으로 나뉘어 있으니 `awk` 로 몇 번째 칸인지 세어 조건을 겁니다.',
     "head -3 /srv/live/app-list.txt\n"
     "awk 'NR > 1 && $5 == \"Synced\" && $6 == \"Degraded\" {sub(\"^argocd/\", \"\", $1); print $1}' /srv/live/app-list.txt > /root/fix-in-git.txt\ncat /root/fix-in-git.txt\n\n"
     "# Synced 는 '저장소에 적힌 대로 되어 있다' 일 뿐 '잘 돈다' 가 아니다. 저장소에 틀린 이미지·설정이 커밋됐다면 Synced + Degraded 가 된다\n"
     "# OutOfSync + Degraded 는 먼저 sync(또는 무엇이 다른지 확인)부터 한다. 저장소가 맞다면 sync 로 나을 수 있다",
     S1,
     [chk('적은 목록이 맞다', same_list('/root/fix-in-git.txt'))])

# 2
b.nt('저장소의 원하는 상태와 클러스터의 실제 상태 비교하기',
     f'GitOps 저장소 `{R}` 의 `apps/<앱>/deployment.yaml` 이 원하는 상태이고, `/srv/live/deployments.txt` 는 클러스터의 실제 상태입니다'
     '(`kubectl get deploy -n shop -o custom-columns=NAME:.metadata.name,IMAGE:.spec.template.spec.containers[0].image,REPLICAS:.spec.replicas`). ' + NOTE + '\n\n'
     '**드리프트**(실제가 원하는 상태와 다른 것)가 있는 앱 이름을 한 줄에 하나씩 `/root/drift.txt` 에 적으세요. 기준은 이렇습니다.\n\n'
     '- Argo CD 는 `main` 에 **커밋된** 내용을 봅니다. 이 폴더에는 누군가 아직 커밋하지 않은 수정이 있을 수 있습니다\n'
     '- 이미지가 다르면 드리프트다\n- `replicas` 가 달라도 드리프트다. 다만 그 앱 폴더에 `hpa.yaml` 이 있으면 HPA 가 `replicas` 를 바꾸므로 `replicas` 차이는 드리프트로 보지 않는다\n\n'
     '커밋된 파일 내용은 `git show HEAD:경로` 로, 커밋된 파일이 있는지는 `git cat-file -e HEAD:경로` 의 종료 코드로 봅니다.',
     '이 폴더에 보이는 파일이 Argo CD 가 보는 것과 같은지부터 의심해 보세요. 그다음 기준의 조건을 앱마다 하나씩 따라가면 됩니다.',
     f"cd {R}; git status --short; cat /srv/live/deployments.txt\n"
     "for a in $(ls apps); do\n  f=apps/$a/deployment.yaml\n"
     "  img=$(git show HEAD:$f | awk '$1 == \"image:\" {print $2}'); rep=$(git show HEAD:$f | awk '$1 == \"replicas:\" {print $2}')\n"
     "  limg=$(awk -v a=$a '$1 == a {print $2}' /srv/live/deployments.txt); lrep=$(awk -v a=$a '$1 == a {print $3}' /srv/live/deployments.txt)\n"
     "  if [ \"$img\" != \"$limg\" ]; then echo $a\n  elif ! git cat-file -e HEAD:apps/$a/hpa.yaml 2>/dev/null && [ \"$rep\" != \"$lrep\" ]; then echo $a; fi\n"
     "done > /root/drift.txt\ncat /root/drift.txt\n\n"
     "# 작업 폴더의 파일과 비교하면, 커밋 안 된 수정 때문에 진짜 드리프트를 놓치거나 없는 드리프트를 만든다. Argo CD 가 보는 것은 원격 main 의 커밋이다\n"
     "# HPA 가 있는 Deployment 의 replicas 는 HPA 가 주인이다. 그 차이까지 드리프트로 치면 늘 OutOfSync 로 보인다(실습 3)",
     S2,
     [chk('적은 목록이 맞다', same_list('/root/drift.txt'))])

# 3
b.nt('HPA 와 싸우는 replicas 를 저장소에서 빼기',
     f'Argo CD 앱 `shop` 이 늘 `OutOfSync` 입니다. `/srv/live/app-diff.txt`(`argocd app diff shop` 출력, `<` 가 실제, `>` 가 저장소)를 보면 `replicas` 만 다릅니다. '
     'HPA 가 부하에 따라 `replicas` 를 바꾸는데, 저장소의 Deployment 에도 `replicas` 가 적혀 있어서 sync 할 때마다 HPA 가 늘려 둔 수를 되돌립니다.\n\n'
     f'저장소 `{R}` 에서 **`hpa.yaml` 이 있는 앱**의 `deployment.yaml` 에서만 `replicas:` 줄을 지우고 커밋하세요.\n\n'
     '- HPA 가 없는 앱의 `replicas` 는 그대로 둔다\n- 다른 줄과 다른 파일은 바꾸지 않는다\n- 이미 있는 커밋을 고쳐 쓰지 말고 새 커밋을 더한다. 커밋하지 않은 변경이 남지 않게 한다\n\n'
     '패턴에 맞는 줄을 지우는 것은 `sed -i \'/^  replicas:/d\' 파일` 처럼 합니다(`d` 는 그 줄을 지운다).',
     '먼저 대상 앱을 고르고, 그 앱 파일에서만 한 줄을 지웁니다. 커밋 전에 바뀐 것이 그 줄들뿐인지 확인해 보세요.',
     f"cd {R}; cat /srv/live/app-diff.txt; ls apps/*/hpa.yaml\n"
     "for h in apps/*/hpa.yaml; do sed -i '/^  replicas:/d' $(dirname $h)/deployment.yaml; done\n"
     "git diff --stat\ngit commit -am 'HPA 가 있는 앱은 replicas 를 HPA 에 맡긴다'\ngit status --short\n\n"
     "# Deployment 에 replicas 를 적지 않으면 처음 만들 때만 기본값 1 로 생기고, 그 뒤로는 HPA 가 정한다\n"
     "# 이미 돌고 있는 Deployment 에서 replicas 를 빼고 apply 하면 잠깐 1 로 줄 수 있다(kubectl apply 의 마지막 적용 기록 때문). k8s 문서의 'HPA 로 옮기기' 절차를 함께 본다",
     S3,
     [chk('HPA 가 있는 앱만 replicas 가 빠졌고 나머지는 그대로다', C3),
      chk('새 커밋으로 남겼고 바뀐 파일이 알맞다', COMMITTED)])

# 4
b.nt('손으로 넣은 핫픽스를 selfHeal 을 켜기 전에 저장소에 남기기',
     f'`/srv/live/incident.txt` 를 읽어 보세요. 장애 때 저장소를 거치지 않고 클러스터에 핫픽스 이미지를 바로 넣었고, 오늘 Argo CD 의 selfHeal 을 다시 켭니다. '
     'selfHeal 을 켜면 Argo CD 가 클러스터를 저장소의 옛 이미지로 되돌려 장애가 다시 납니다.\n\n'
     f'selfHeal 을 켜기 전에, 저장소 `{R}` 의 그 앱 `deployment.yaml` 이 **지금 클러스터에서 돌고 있는 앱 이미지**를 가리키게 고쳐 커밋하세요.\n\n'
     '- 앱 컨테이너의 이미지만 바꾼다(같은 Pod 의 다른 컨테이너 이미지는 그대로)\n- 다른 줄과 다른 파일은 바꾸지 않는다\n- 이미 있는 커밋을 고쳐 쓰지 말고 새 커밋을 더한다. 커밋하지 않은 변경이 남지 않게 한다',
     '실제 상태 파일에서 컨테이너는 `- image:` 다음 줄들의 `name:` 으로 구분됩니다. 저장소 파일과 실제 파일의 들여쓰기·순서가 다르니 값만 옮기세요.',
     f"cat /srv/live/incident.txt\nf=$(ls /srv/live/*.yaml); a=$(basename $f .yaml); grep -n 'image:' $f\n"
     "img=$(grep 'image: registry.example.com/shop/' $f | awk '{print $NF}'); echo $img\n"
     f"cd {R}\nsed -i \"s|image: registry.example.com/shop/$a:.*|image: $img|\" apps/$a/deployment.yaml\n"
     "git diff\ngit commit -am \"$a: 장애 때 넣은 핫픽스 이미지를 저장소에 반영\"\ngit status --short\n\n"
     "# GitOps 에서 클러스터를 손으로 고쳤다면, 그 변경을 저장소에 남기거나 되돌리거나 둘 중 하나를 꼭 한다. 남기지 않으면 다음 sync 나 selfHeal 이 지운다\n"
     "# 급한 변경도 원래는 저장소에 커밋해 sync 하는 것이 가장 빠른 길이 되도록 파이프라인을 짧게 유지한다",
     S4,
     [chk('앱 컨테이너 이미지만 실제와 같게 바뀌었다', C3),
      chk('새 커밋으로 남겼고 바뀐 파일이 알맞다', COMMITTED)])

# 5
b.nt('sync 실패 메시지로 깨진 매니페스트 고치기',
     f'방금 저장소 `{R}` 에 커밋된 변경을 sync 했더니 실패했습니다. `/srv/live/sync-result.txt` 는 `argocd app sync shop` 출력입니다. ' + NOTE + '\n\n'
     '실패한 리소스를 찾아 저장소의 매니페스트를 고치고 커밋하세요. 그 앱 컨테이너가 받는 포트는 같은 앱의 `service.yaml` 의 `targetPort` 와 같아야 합니다.\n\n'
     '- 고칠 줄만 바꾼다(다른 줄과 다른 파일은 그대로)\n- 이미 있는 커밋을 고쳐 쓰지 말고 새 커밋을 더한다. 커밋하지 않은 변경이 남지 않게 한다',
     '표에서 `STATUS` 가 `Synced` 가 아닌 줄과, 맨 아래 `Message:` 줄을 보세요. 메시지가 어느 리소스의 어느 필드가 왜 틀렸는지 알려 줍니다.',
     "grep -v ' Synced ' /srv/live/sync-result.txt | head; grep '^Message:' /srv/live/sync-result.txt\n"
     "a=$(sed -n 's/.*Deployment.apps \"\\([^\"]*\\)\" is invalid.*/\\1/p' /srv/live/sync-result.txt | head -1); echo $a\n"
     f"cd {R}; p=$(awk '$1 == \"targetPort:\" {{print $2}}' apps/$a/service.yaml); echo $p\n"
     "sed -i \"s/containerPort: .*/containerPort: $p/\" apps/$a/deployment.yaml\ngit diff\ngit commit -am \"$a: containerPort 를 Service targetPort 와 맞춤\"\ngit status --short\n\n"
     "# GitOps 에서 sync 가 실패하면 클러스터를 손으로 고치지 않고 저장소를 고쳐 다시 sync 한다\n"
     "# 이런 오류는 커밋 전에 잡을 수 있다: CI 에서 kubectl apply --dry-run=server 나 kubeconform 같은 스키마 검사를 돌린다",
     S5,
     [chk('고친 매니페스트가 알맞다', C3),
      chk('새 커밋으로 남겼고 바뀐 파일이 알맞다', COMMITTED)])

b.choice('Helm values 파일이 여럿일 때 이기는 값',
         '차트 `web` 의 기본 `values.yaml` 에는 `replicaCount: 2` 가 있습니다. `common.yaml` 에는 `replicaCount: 3`, `prod.yaml` 에는 `replicaCount: 5` 가 있습니다. '
         '아래 명령으로 설치하면 `replicaCount` 는 얼마가 될까요?\n\n```\nhelm upgrade --install web ./web -f prod.yaml -f common.yaml\n```',
         '`-f` 를 여러 번 주면 어느 쪽이 덮어쓰는지 생각해 보세요.',
         ['3', '5', '2', '같은 키가 두 파일에 있어 오류로 멈춘다'], 0,
         'Helm 은 차트의 기본 `values.yaml` 을 먼저 깔고, `-f` 로 준 파일을 **적힌 순서대로** 덮어씁니다. 그래서 나중에 준 `common.yaml` 의 3 이 이깁니다. `--set` 으로 준 값은 모든 파일보다 나중에 덮어씁니다. '
         '운영 값이 이기게 하려면 `-f common.yaml -f prod.yaml` 처럼 공통 파일을 먼저, 환경 파일을 나중에 둡니다. 렌더 결과는 `helm template` 이나 `helm get values --all` 로 확인합니다.')

b.fill('비교에서 replicas 만 빼기',
       'HPA 가 있는 Deployment 에서 저장소의 `replicas` 를 지우지 않고, Argo CD 가 `replicas` 차이를 보지 않게 하려 합니다. Argo CD Application 의 `ignoreDifferences` 빈칸에 들어갈 값은?',
       'JSON Pointer 는 `/` 로 시작해 필드 이름을 `/` 로 이어 적습니다. Deployment 매니페스트에서 replicas 가 어디 아래에 있는지 떠올려 보세요.',
       'spec:\n  ignoreDifferences:\n    - group: apps\n      kind: Deployment\n      jsonPointers:\n        - {0}', ['/spec/replicas', '/status/replicas', '/spec/template/spec/replicas', '.spec.replicas'], [0],
       '`replicas` 는 Deployment 의 `spec` 바로 아래 있으니 JSON Pointer 로 `/spec/replicas` 입니다. `/status/replicas` 는 지금 떠 있는 수를 보여 주는 상태 값으로 원래 비교하지 않고, '
       '`/spec/template/spec` 은 Pod 의 스펙이라 replicas 가 없습니다. `.spec.replicas` 는 jq 경로 표기라 `jsonPointers` 가 아니라 `jqPathExpressions` 에 쓰는 꼴입니다. '
       'ignoreDifferences 는 비교에서만 빼므로 sync 때 저장소 값으로 다시 쓰일 수 있어, sync 옵션 `RespectIgnoreDifferences=true` 도 함께 켭니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# STATUS 가 Synced 이고 HEALTH 가 Degraded 인 줄을 찾는다
cat /srv/live/app-list.txt
grep ' Synced ' /srv/live/app-list.txt | grep Degraded

cat > /root/fix-in-git.txt <<'EOF'
shop-worker
shop-search
shop-billing
EOF

# Synced 는 '저장소에 적힌 대로 되어 있다' 일 뿐 '잘 돈다' 가 아니다. 저장소에 틀린 이미지·설정이 커밋됐다면 Synced + Degraded 가 된다
# OutOfSync + Degraded 는 먼저 sync(또는 무엇이 다른지 확인)부터 한다. 저장소가 맞다면 sync 로 나을 수 있다''',
    2: EX + '''cat /srv/live/deployments.txt

# 커밋된 이미지와 replicas 를 앱마다 본다
cd /srv/gitops
for a in $(ls apps); do echo "== $a"; git show HEAD:apps/$a/deployment.yaml | grep -E 'image:|replicas:'; done

# 커밋된 파일 가운데 hpa.yaml 이 있는 앱은 replicas 가 달라도 괜찮다
git ls-tree -r --name-only HEAD | grep hpa.yaml

# 이미지가 다른 앱과, HPA 가 없는데 replicas 가 다른 앱을 적는다
cat > /root/drift.txt <<'EOF'
api
auth
notify
worker
EOF

# 작업 폴더의 파일과 비교하면, 커밋 안 된 수정 때문에 진짜 드리프트를 놓치거나 없는 드리프트를 만든다. Argo CD 가 보는 것은 원격 main 의 커밋이다
# HPA 가 있는 Deployment 의 replicas 는 HPA 가 주인이다. 그 차이까지 드리프트로 치면 늘 OutOfSync 로 보인다(실습 3)''',
    3: EX + '''# hpa.yaml 이 있는 앱을 찾는다
cd /srv/gitops; ls apps/*/hpa.yaml

# 그 앱들의 replicas 줄만 지운다
sed -i '/^  replicas:/d' apps/api/deployment.yaml
sed -i '/^  replicas:/d' apps/auth/deployment.yaml
sed -i '/^  replicas:/d' apps/search/deployment.yaml
git diff
git commit -am 'HPA 가 있는 앱은 replicas 를 HPA 에 맡긴다'
git status --short

# Deployment 에 replicas 를 적지 않으면 처음 만들 때만 기본값 1 로 생기고, 그 뒤로는 HPA 가 정한다
# 이미 돌고 있는 Deployment 에서 replicas 를 빼고 apply 하면 잠깐 1 로 줄 수 있다(kubectl apply 의 마지막 적용 기록 때문). k8s 문서의 'HPA 로 옮기기' 절차를 함께 본다''',
    4: EX + '''# 핫픽스를 넣은 앱은 search 다. 지금 클러스터에서 도는 이미지를 본다
cat /srv/live/incident.txt
grep image: /srv/live/search.yaml

```edit /srv/gitops/apps/search/deployment.yaml
-          image: registry.example.com/shop/search:1.6.4
+          image: registry.example.com/shop/search:1.6.4-hotfix2
```

cd /srv/gitops && git diff
cd /srv/gitops && git commit -am 'search: 장애 때 넣은 핫픽스 이미지를 저장소에 반영' && git status --short

# GitOps 에서 클러스터를 손으로 고쳤다면, 그 변경을 저장소에 남기거나 되돌리거나 둘 중 하나를 꼭 한다. 남기지 않으면 다음 sync 나 selfHeal 이 지운다
# 급한 변경도 원래는 저장소에 커밋해 sync 하는 것이 가장 빠른 길이 되도록 파이프라인을 짧게 유지한다''',
    5: EX + '''# 실패한 것은 web 의 Deployment 이고, 까닭은 containerPort 값이다
grep -E 'SyncFailed|^Message' /srv/live/sync-result.txt

# 맞춰야 할 포트를 본다
grep targetPort /srv/gitops/apps/web/service.yaml

```edit /srv/gitops/apps/web/deployment.yaml
-            - containerPort: 70711
+            - containerPort: 8000
```

cd /srv/gitops && git diff
cd /srv/gitops && git commit -am 'web: containerPort 를 Service targetPort 와 맞춤' && git status --short

# GitOps 에서 sync 가 실패하면 클러스터를 손으로 고치지 않고 저장소를 고쳐 다시 sync 한다
# 이런 오류는 커밋 전에 잡을 수 있다: CI 에서 kubectl apply --dry-run=server 나 kubeconform 같은 스키마 검사를 돌린다'''
}, vi=[4, 5])

if __name__ == '__main__':
    preview(b)
