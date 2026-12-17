import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 639: Helm 릴리스 운영 — 이력·되돌리기·실제 값과 매니페스트·실패한 업그레이드·--atomic·upgrade --install.
# 근거: docs/specs/spec_unit_split_round5.md (Helm 단원 1개 → 채우기). 앞 세트: 14(저장소·설치·업그레이드), 383(차트 만들기·template·rollback 기본).
# 차트는 setup 에서 helm create 로 만든다(외부 저장소 불필요). 이미지 받기는 기다리지 않는다(--wait 는 실패를 만들 때만 쓴다).
# 학습자 셸의 기본 네임스페이스는 세션 네임스페이스($NS)다. 체크는 -n "$NS" 를 붙여 확실히 본다.

H = 'helm -n "$NS"'
CLEAN = ("rm -rf /tmp/lab /tmp/*.txt /tmp/*.sh /tmp/*.yaml; " + H + " uninstall shop --wait --timeout 60s >/dev/null 2>&1; "
         "mkdir -p /tmp/lab && cd /tmp/lab && helm create web >/dev/null")
INSTALL = H + " install shop /tmp/lab/web >/dev/null"
# 이력: 1 기본, 2 replicaCount=3, 3 replicaCount=2, 4 service.port=8080 (값을 이어받지 않으므로 replicaCount 는 기본값으로 돌아간다)
HIST = (CLEAN + "\n" + INSTALL + " && " + H + " upgrade shop /tmp/lab/web --set replicaCount=3 >/dev/null && "
        + H + " upgrade shop /tmp/lab/web --set replicaCount=2 >/dev/null && " + H + " upgrade shop /tmp/lab/web --set service.port=8080 >/dev/null")
BAD = H + " upgrade shop /tmp/lab/web --set image.tag=no-such-tag --wait --timeout 20s >/dev/null 2>&1"
FAILED = CLEAN + "\n" + INSTALL + " && { " + BAD + "; true; }"
# k8s 이미지에는 python3·jq 가 없다. helm 의 yaml·표 출력을 awk 로 읽는다
LAST = lambda field: H + f" history shop --max 1 -o yaml | awk -F': ' '/^ *{field}:/{{print $2}}'"
STATUS = H + " status shop | awk '/^STATUS:/{print $2}'"
VALS = H + " get values shop -o json"
# 스크립트에서 실제로 실행되는 줄만 (주석 줄·줄 끝 주석·echo 줄 제외)
BODY = lambda f: f"grep -v '^[[:space:]]*#' {f} | sed 's/[[:space:]]#.*$//' | grep -v '^[[:space:]]*echo'"

b = SetBuilder(639, 'Helm 릴리스 운영: 이력 읽고 되돌리기, 실제 들어간 값과 리소스, 실패한 업그레이드 복구, --atomic, upgrade --install',
               '설치한 다음이 진짜 운영입니다. 릴리스 이력에서 원하는 리비전 찾기와 그 리비전으로 되돌리기, 사람이 준 값과 실제로 만든 리소스 확인, 이미지 태그 실수로 실패한 업그레이드를 알아채고 되살리기, 실패하면 알아서 되돌리는 --atomic, 있으면 업그레이드·없으면 설치하는 upgrade --install 을 직접 해 봅니다.',
               'k8s', 'k8s', 11, 325, '⎈',
               [{"title": "helm history", "url": "https://helm.sh/docs/helm/helm_history/"}, {"title": "helm rollback", "url": "https://helm.sh/docs/helm/helm_rollback/"}, {"title": "helm upgrade", "url": "https://helm.sh/docs/helm/helm_upgrade/"}, {"title": "helm get", "url": "https://helm.sh/docs/helm/helm_get/"}], 3)

# 1
b.nt('이력에서 리비전 찾기',
     '릴리스 `shop` 은 지금까지 여러 번 업그레이드됐습니다. 이 중 **`replicaCount` 를 2 로 준 리비전**이 몇 번인지 찾아 `/tmp/rev.txt` 에 저장하세요. (번호만)\n\n차트는 `/tmp/lab/web` 에 있습니다.',
     '`helm history 릴리스` 로 리비전 목록을 보고, 리비전마다 그때 준 값은 `helm get values` 에 리비전을 지정하는 옵션으로 볼 수 있습니다.',
     "helm history shop\nfor r in 1 2 3 4; do echo \"== $r\"; helm get values shop --revision $r; done\necho 3 > /tmp/rev.txt\n\n# history 는 언제·무엇이 바뀌었는지(설명)를, get values --revision N 은 그때 사람이 준 값을 보여 준다",
     HIST, [chk('리비전 번호를 저장했다', '[ -s /tmp/rev.txt ]'),
            chk('그 리비전에서 replicaCount 가 2 였다', 'r=$(tr -dc 0-9 < /tmp/rev.txt); [ -n "$r" ] && ' + H + ' get values shop --revision "$r" -o json | grep -q \'"replicaCount":2\'')])
# 2
b.nt('그 리비전으로 되돌리기',
     '마지막 업그레이드(포트 변경) 뒤로 문제가 생겼다고 합니다. 릴리스 `shop` 을 **`replicaCount` 가 2 였던 리비전**의 상태로 되돌리세요. 되돌리기도 새 리비전으로 기록됩니다.',
     '되돌리는 명령에 릴리스 이름과 돌아갈 리비전 번호를 줍니다. 1번에서 찾은 번호를 쓰세요.',
     "helm history shop\nhelm rollback shop 3\nhelm history shop\nhelm get values shop\n\n# 되돌리기는 이력을 지우지 않고 새 리비전(5)을 만든다. 설명에 'Rollback to 3' 이 남는다",
     HIST, [chk('지금 값의 replicaCount 가 2 다', VALS + " | grep -q '\"replicaCount\":2'"),
            chk('되돌리기로 만든 새 리비전이다', '[ "$(' + LAST('description') + ')" = "Rollback to 3" ]')])
# 3
b.nt('사람이 준 값만 보기',
     '릴리스 `shop` 의 **지금 리비전에서 사람이 직접 준 값만**(차트 기본값은 빼고) `/tmp/vals.yaml` 에 저장하세요. 어떤 설정을 바꿔 두었는지 동료에게 넘길 때 쓰는 값입니다.',
     '`helm get` 의 하위 명령 중 값을 보는 것을 씁니다. 기본값까지 모두 보는 옵션과 헷갈리지 마세요.',
     "helm get values shop > /tmp/vals.yaml\ncat /tmp/vals.yaml\n\n# USER-SUPPLIED VALUES 만 나온다(service.port 8080). --all 을 붙이면 차트 기본값(image, resources …)까지 모두 나온다",
     HIST, [chk('값 파일이 있다', '[ -s /tmp/vals.yaml ]'),
            chk('바꾼 값이 들어 있다', 'grep -q "port: 8080" /tmp/vals.yaml'),
            chk('차트 기본값은 섞이지 않았다', '! grep -q "repository:" /tmp/vals.yaml')])
# 4
b.nt('실제로 만든 리소스 확인',
     '값만으로는 클러스터에 무엇이 만들어졌는지 알기 어렵습니다. 릴리스 `shop` 이 **실제로 적용한 매니페스트**에서 리소스 종류(`kind`)를 **중복 없이** 뽑아 `/tmp/kinds.txt` 에 한 줄에 하나씩 저장하세요.',
     '`helm get` 하위 명령 중 렌더링되어 적용된 YAML 을 보여 주는 것이 있습니다. 거기서 종류만 추려 보세요.',
     "helm get manifest shop | grep '^kind:' | awk '{print $2}' | sort -u > /tmp/kinds.txt\ncat /tmp/kinds.txt\n\n# Deployment, Service, ServiceAccount. 차트를 고쳤는데 클러스터가 다르게 보이면 manifest 로 실제 적용분을 먼저 본다",
     HIST, [chk('종류 목록이 있다', '[ -s /tmp/kinds.txt ]'),
            chk('매니페스트의 종류와 같다', '[ "$(' + H + ' get manifest shop | grep "^kind:" | awk \'{print $2}\' | sort -u)" = "$(sort -u /tmp/kinds.txt | sed \'/^$/d\')" ]')])
# 5
b.nt('실패한 업그레이드 알아채기',
     '동료가 이미지 태그를 잘못 적어 업그레이드했습니다. 직접 재현해 봅니다.\n\n`helm upgrade shop /tmp/lab/web --set image.tag=no-such-tag --wait --timeout 20s`\n\n`--wait` 는 Pod 가 준비될 때까지 기다립니다(최대 20초). 명령이 끝나면 릴리스 `shop` 의 **지금 상태**를 확인해 `/tmp/status.txt` 에 저장하세요. (상태 단어만)',
     '릴리스의 상태는 `helm status` 나 `helm history` 의 STATUS 열에 나옵니다. 출력에서 상태 단어만 골라 저장하세요.',
     "helm upgrade shop /tmp/lab/web --set image.tag=no-such-tag --wait --timeout 20s\nhelm history shop\nhelm status shop | awk '/^STATUS:/{print $2}' > /tmp/status.txt\ncat /tmp/status.txt\n\n# failed. 없는 이미지라 Pod 가 준비되지 않아 기다리다 실패했다. --wait 없이 올렸다면 helm 은 deployed 라고 하고 Pod 만 ImagePullBackOff 로 남는다. 그래서 운영 배포는 --wait 로 결과를 확인한다",
     CLEAN + "\n" + INSTALL, [chk('업그레이드가 실패로 기록됐다', '[ "$(' + STATUS + ')" = failed ]'),
                               chk('지금 상태를 저장했다', 'grep -qx failed /tmp/status.txt')])
# 6
b.nt('실패한 릴리스 되살리기',
     '릴리스 `shop` 의 마지막 업그레이드가 실패(`failed`)한 상태입니다. 서비스는 마지막으로 성공했던 리비전으로 돌아가야 합니다. **성공했던 리비전으로 되돌려** 상태를 `deployed` 로 만드세요.',
     '`helm history` 에서 마지막으로 `deployed`(또는 `superseded`) 였던 리비전을 찾으세요. 2번 문제와 같은 명령입니다.',
     "helm history shop\nhelm rollback shop 1\nhelm status shop | grep STATUS\nhelm get values shop\n\n# 실패한 리비전 2 를 두고 리비전 1 의 내용으로 새 리비전 3 을 만든다. 실패한 이미지 태그 값도 사라진다",
     FAILED, [chk('상태가 deployed 로 돌아왔다', '[ "$(' + STATUS + ')" = deployed ]'),
              chk('잘못된 이미지 태그가 남지 않았다', '! ' + VALS + ' | grep -q no-such-tag'),
              chk('되돌리기로 살렸다', LAST('description') + ' | grep -q "^Rollback to"')])
# 7
b.nt('실패하면 알아서 되돌리기: --atomic',
     '6번처럼 사람이 매번 되돌리지 않도록, 업그레이드가 실패하면 **알아서 앞 리비전으로 되돌리는** 배포 명령을 만듭니다.\n\n`/tmp/safe_upgrade.sh 태그` 를 만드세요. 릴리스 `shop` 을 차트 `/tmp/lab/web` 으로 `image.tag=태그` 로 업그레이드하되, 실패하면 자동으로 되돌리고 **0 이 아닌 종료 코드**로 끝나야 합니다. 오래 기다리지 않게 `--timeout 20s` 를 넣으세요.\n\n다 만들었으면 **없는 태그로 직접 실행**해 보세요: `bash /tmp/safe_upgrade.sh no-such-tag` (약 20초). 채점은 그 뒤의 이력을 봅니다.',
     '`helm upgrade` 에 실패 시 되돌리기를 켜는 옵션이 있습니다(참고 문서). 이 옵션은 Pod 가 준비될 때까지 기다리는 동작도 함께 켭니다.',
     "cat > /tmp/safe_upgrade.sh <<'EOF'\nhelm upgrade shop /tmp/lab/web --set image.tag=\"$1\" --atomic --timeout 20s\nEOF\nbash /tmp/safe_upgrade.sh no-such-tag; echo \"exit=$?\"\nhelm history shop\n\n# 처음 실행하면 실패한 리비전 2 다음에 'Rollback to 1' 리비전 3 이 자동으로 생기고 상태는 deployed(먼저 다른 태그로 시험했다면 번호는 달라진다). 실패는 종료 코드로 CI 에 알려진다",
     CLEAN + "\n" + INSTALL, [chk('스크립트가 있다', '[ -s /tmp/safe_upgrade.sh ]'),
                               *joined('/tmp/safe_upgrade.sh', [
                                   chk('받은 태그로 shop 을 업그레이드하고 실패하면 되돌리는 명령이다', BODY('/tmp/safe_upgrade.sh') + ' | grep helm | grep upgrade | grep -w shop | grep /tmp/lab/web | grep "image.tag=" | grep -E "[$][{]?1" | grep -e "--timeout" | grep -Eq -- "--atomic|--rollback-on-failure"'),
                                   chk('실패를 숨기지 않는다', '! grep -Eq "[|][|][[:space:]]*true|exit 0|;[[:space:]]*true" /tmp/safe_upgrade.sh')]),
                               chk('없는 태그로 실행한 업그레이드가 실패로 남았다', H + ' history shop -o yaml | grep -q "status: failed"'),
                               chk('저절로 되돌아가 지금은 정상이다', '[ "$(' + STATUS + ')" = deployed ] && ' + LAST('description') + ' | grep -q "^Rollback to" && ! ' + VALS + ' | grep -q no-such-tag')])
# 8
b.nt('있으면 업그레이드, 없으면 설치',
     '배포 스크립트가 처음 배포할 때는 `install`, 그다음부터는 `upgrade` 를 따로 부르다 보니 자꾸 틀립니다. `/tmp/deploy.sh` 를 만드세요. 릴리스 `shop` 이 **없으면 설치하고, 있으면 업그레이드**하는 명령 **하나**로, 차트는 `/tmp/lab/web` 입니다.\n\n채점은 릴리스를 지운 뒤 이 스크립트를 두 번 실행해, 두 번 모두 성공하고 리비전이 1 → 2 가 되는지 봅니다.',
     '`helm upgrade` 에 릴리스가 없을 때 설치로 바꿔 주는 옵션이 있습니다.',
     "cat > /tmp/deploy.sh <<'EOF'\nhelm upgrade --install shop /tmp/lab/web\nEOF\nhelm uninstall shop\nbash /tmp/deploy.sh && bash /tmp/deploy.sh\nhelm history shop\n\n# upgrade --install 은 몇 번 실행해도 같은 결과로 수렴한다(멱등 배포). CI 배포 스크립트의 기본형",
     CLEAN, [chk('스크립트가 있다', '[ -s /tmp/deploy.sh ]'),
             *joined('/tmp/deploy.sh', [chk('명령 하나로 설치와 업그레이드를 함께 한다', BODY('/tmp/deploy.sh') + ' | grep helm | grep upgrade | grep -Eq -- "--install|[[:space:]]-i([[:space:]]|$)"')]),
             # 릴리스 기록은 --wait 없이도 바로 지워진다(체크 하나는 15초 제한). 두 체크 모두 지운 상태에서 시작한다
             chk('릴리스가 없을 때 설치된다', H + ' uninstall shop >/dev/null 2>&1; bash /tmp/deploy.sh >/dev/null 2>&1 && [ "$(' + LAST('revision') + ')" = 1 ]'),
             chk('있을 때는 업그레이드된다', H + ' uninstall shop >/dev/null 2>&1; bash /tmp/deploy.sh >/dev/null 2>&1 && bash /tmp/deploy.sh >/dev/null 2>&1 && [ "$(' + LAST('revision') + ')" = 2 ]')])
# 9
b.choice('이름이 이미 쓰이고 있다는 오류', '배포 중 `Error: INSTALLATION FAILED: cannot re-use a name that is still in use` 가 났습니다. 가장 알맞은 대응은?', 'install 과 upgrade 가 각각 어떤 상황에서 쓰는 명령인지 떠올려 보세요.',
         ["이미 있는 릴리스이므로 helm upgrade(또는 upgrade --install)로 바꾼다", "네임스페이스를 지워 남은 리소스를 정리한 뒤 helm install 을 다시 실행한다", "릴리스 이름 뒤에 날짜를 붙여 겹치지 않는 이름으로 새로 install 한다", "helm repo update 로 차트 저장소를 갱신한 뒤 같은 이름으로 다시 install 한다"], 0,
         '`install` 은 새 릴리스만 만들 수 있습니다. 이미 있는 릴리스는 `upgrade` 로 바꾸고, 배포 스크립트에서는 있든 없든 되는 `upgrade --install` 을 씁니다. 네임스페이스를 지우면 다른 리소스까지 사라지고, 이름을 바꾸면 같은 앱이 두 벌 떠서 포트·리소스가 겹칩니다. 저장소 갱신은 이 오류와 상관없습니다.')
# 10
b.choice('get values 와 get values --all', '`helm get values shop` 과 `helm get values shop --all` 의 차이로 맞는 것은?', '3번 실습에서 파일에 무엇이 들어갔는지 떠올려 보세요.',
         ['앞은 사람이 준 값만, 뒤는 차트 기본값까지 합친 최종 값을 보여 준다', '앞은 지금 리비전, 뒤는 모든 리비전의 값을 보여 준다', '앞은 values.yaml 파일, 뒤는 클러스터에 적용된 매니페스트를 보여 준다', '둘은 같고 --all 은 출력 형식만 바꾼다'], 0,
         '`get values` 는 install·upgrade 때 `--set`·`-f` 로 준 값(USER-SUPPLIED VALUES)만, `--all` 은 차트 기본값과 합친 계산된 값(COMPUTED VALUES)을 보여 줍니다. 리비전을 고르는 것은 `--revision`, 실제 적용된 YAML 은 `helm get manifest` 입니다.')
# 11
b.order('실패한 업그레이드 대응 순서', '배포 직후 helm 이 업그레이드 실패를 알렸습니다. 서비스를 먼저 살리고 원인을 고치는 순서로 놓으세요.', '원인을 고치기 전에 무엇을 먼저 해야 사용자가 덜 기다릴지 생각해 보세요.',
         ['고친 값으로 --atomic 을 붙여 다시 업그레이드한다', 'helm history 로 실패한 리비전과 마지막 성공 리비전을 확인한다', 'helm rollback 으로 마지막 성공 리비전으로 되돌린다', 'kubectl get pods·describe 로 실패한 이유(이미지, 설정 등)를 찾는다'], [1, 2, 3, 0],
         '먼저 이력으로 상태를 파악하고, 서비스부터 마지막 성공 리비전으로 되돌립니다. 그다음 Pod 이벤트로 원인을 찾아 값을 고치고, 다시 실패해도 저절로 되돌아가게 `--atomic` 을 붙여 업그레이드합니다.')
# 12
b.fill('안전한 배포 한 줄', '릴리스가 없으면 설치하고, 실패하면 저절로 되돌아가는 배포 명령을 완성하세요. 빈칸에는 옵션 묶음 하나가 들어갑니다.', '이 단원의 7·8번 실습에서 쓴 두 옵션을 떠올려 보세요.',
       'helm upgrade shop ./web -f prod.yaml {0} --timeout 2m', ['--install --atomic', '--install --dry-run', '--atomic --reuse-values', '--force --install', '--wait'], [0],
       '`--install` 은 릴리스가 없으면 설치로, `--atomic` 은 실패하면 앞 리비전으로 되돌리고(기다리기 포함) 실패 종료 코드를 냅니다. `--dry-run` 은 실제로 적용하지 않고, `--force` 는 리소스를 교체(replace)로 강제 갱신하고 충돌하면 다시 만들어 서비스가 끊길 수 있고, `--reuse-values` 는 지난 값을 이어받는 옵션이라 실패 처리와 상관없습니다.')

if __name__ == '__main__':
    preview(b)
