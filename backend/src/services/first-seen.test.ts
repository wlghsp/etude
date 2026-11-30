// 처음 나오는 명령 안내 (docs/specs/spec_first_seen_terms.md) 의 판정 테스트
import { describe, it, expect } from 'vitest'
import { extractTerms, firstSeenForSet, untaughtForSet, type PathQuest } from './first-seen.js'

const none = () => false

describe('extractTerms: 풀이에서 명령과 옵션 뽑기', () => {
  it('주석·따옴표 안·heredoc 본문의 낱말은 뽑지 않는다', () => {
    const sol = [
      "awk 'NR>1 {print $1; next}' /tmp/a.txt # sed 는 안 씀",
      "cat > /tmp/x.yaml <<'EOF'",
      'kind: Deployment',
      'grep inside heredoc',
      'EOF',
      'echo "tail 은 글자일 뿐"',
    ].join('\n')
    expect(extractTerms(sol, none)).toEqual(['awk', 'cat', 'echo'])
  })

  it('큰따옴표 안의 $( ) 는 명령으로 본다', () => {
    expect(extractTerms('dirname "$(head -n 1 /srv/lab/paths.txt)" > /tmp/a', none)).toEqual(['dirname', 'head', 'head -n'])
  })

  it('옵션 값은 떼고, 붙여 쓴 짧은 옵션은 나눈다', () => {
    expect(extractTerms('sort -k2 -rn a | ls -lt | cut -c1-10 b', none)).toEqual(['sort', 'sort -k', 'sort -r', 'sort -n', 'ls', 'ls -l', 'ls -t', 'cut', 'cut -c'])
    expect(extractTerms('kubectl wait --for=condition=ready pod/x --timeout=60s', none)).toEqual(['kubectl wait', 'kubectl wait --for', 'kubectl wait --timeout'])
  })

  it('사전에 통째로 있는 옵션과 find 처럼 긴 한 글자 대시 옵션은 그대로 둔다', () => {
    expect(extractTerms('ps -eo pid,cmd', (k) => k === 'ps -eo')).toEqual(['ps', 'ps -eo'])
    expect(extractTerms("find /srv -type f -iname '*.jpg'", none)).toEqual(['find', 'find -type', 'find -iname'])
  })

  it('하위 명령을 붙이고, kubectl exec -- 뒤·xargs 뒤·find -exec 뒤도 명령으로 본다', () => {
    expect(extractTerms('kubectl exec notes -- cat /data/t.txt | sed s/a/b/', none)).toEqual(['kubectl exec', 'cat', 'sed'])
    expect(extractTerms('ls | xargs -n 1 basename', none)).toEqual(['ls', 'xargs', 'xargs -n', 'basename'])
    expect(extractTerms("find . -name x -exec rm -f {} \\;", none)).toEqual(['find', 'find -name', 'find -exec', 'rm', 'rm -f'])
  })

  it('2단 하위 명령, 하위 명령 앞 옵션, 컨테이너 안 명령, 신호 이름, 숫자가 붙은 긴 옵션을 바르게 다룬다', () => {
    expect(extractTerms('docker image prune -a -f', none)).toEqual(['docker image prune', 'docker image prune -a', 'docker image prune -f'])
    expect(extractTerms('kubectl rollout status deploy/web --timeout=60s', none)).toEqual(['kubectl rollout status', 'kubectl rollout status --timeout'])
    expect(extractTerms('git -C /srv/repo log --oneline', none)).toEqual(['git log', 'git log --oneline'])
    expect(extractTerms('kubectl -n "$NS" get pods', none)).toEqual(['kubectl get'])
    expect(extractTerms('docker run --rm --name t alpine ping -c 1 x', none)).toEqual(['docker run', 'docker run --rm', 'docker run --name'])
    expect(extractTerms('kill -TERM 12 ; kill -9 13', none)).toEqual(['kill'])
    expect(extractTerms('rpm -qf /etc/x ; rpm -Va', none)).toEqual(['rpm', 'rpm -qf', 'rpm -Va'])
    expect(extractTerms('openssl req -x509 -sha256 -nodes', none)).toEqual(['openssl', 'openssl -x509', 'openssl -sha256', 'openssl -nodes'])
  })

  it('주석·따옴표 안의 << 는 heredoc 으로 보지 않는다 (리뷰 차단 1)', () => {
    expect(extractTerms("echo '<<EOF'\ndirname /a/b", none)).toEqual(['echo', 'dirname'])
    expect(extractTerms('ls # 예: <<EOF\ndirname /a/b', none)).toEqual(['ls', 'dirname'])
    expect(extractTerms("cat <<'EOF' > f\nsort x\nEOF\nwc -l f", none)).toEqual(['cat', 'wc', 'wc -l'])
  })

  it('값을 받는 옵션의 값은 옵션이나 명령으로 보지 않는다 (리뷰 차단 2)', () => {
    expect(extractTerms('xargs -a /tmp/future.txt touch', none)).toEqual(['xargs', 'xargs -a', 'touch'])
    expect(extractTerms('grep -e -v file', none)).toEqual(['grep', 'grep -e'])
  })

  it('여러 줄에 걸친 따옴표 안은 명령으로 보지 않는다 (재검토 차단 2)', () => {
    expect(extractTerms("printf '%s\\n' 'a\ngrep -n text\nb' > f\nwc -l f", none)).toEqual(['printf', 'wc', 'wc -l'])
  })

  it('docker 의 값 받는 옵션을 건너 이미지 뒤에서 멈추고, compose 하위 명령 앞 옵션도 건너뛴다 (재검토 차단 3)', () => {
    expect(extractTerms('docker run --rm alpine -e hello', none)).toEqual(['docker run', 'docker run --rm'])
    expect(extractTerms('docker run -e A=1 -v /d:/d --name t alpine ls -l', none)).toEqual(['docker run', 'docker run -e', 'docker run -v', 'docker run --name'])
    expect(extractTerms('docker compose -f compose.yaml config --services', none)).toEqual(['docker compose config', 'docker compose config --services'])
  })

  it('여러 줄 따옴표 안의 << 와 긴 heredoc 구분자, -print0·-0, docker --ip 를 바르게 다룬다 (재검토 2 차단)', () => {
    expect(extractTerms("printf 'a\n<<EOF\nb' > f\nwc -l f", none)).toEqual(['printf', 'wc', 'wc -l'])
    expect(extractTerms('cat <<EOF2 > f\nsort x\nEOF2\nwc -l f', none)).toEqual(['cat', 'wc', 'wc -l'])
    expect(extractTerms('find . -print0 | xargs -0 rm', none)).toEqual(['find', 'find -print0', 'xargs', 'xargs -0', 'rm'])
    expect(extractTerms('docker run --network lab --ip 192.0.2.10 --name demo alpine', none)).toEqual(['docker run', 'docker run --network', 'docker run --ip', 'docker run --name'])
  })

  it('nohup·setsid·runuser·timeout·nice 같은 감싸는 명령 뒤의 명령도 명령으로 본다 (2026-11-30)', () => {
    expect(extractTerms('nohup nc -l -p 9090 >/dev/null 2>&1 &', none)).toEqual(['nohup', 'nc', 'nc -l', 'nc -p'])
    expect(extractTerms('nohup mysqld_safe --skip-grant-tables &', none)).toEqual(['nohup', 'mysqld_safe', 'mysqld_safe --skip-grant-tables'])
    expect(extractTerms('setsid setpriv --reuid=svc --clear-groups sh /srv/w.sh', none)).toEqual(['setsid', 'setpriv', 'setpriv --reuid', 'setpriv --clear-groups', 'sh'])
    expect(extractTerms('runuser -u kim -- rm -f x', none)).toEqual(['runuser', 'runuser -u', 'rm', 'rm -f'])
    expect(extractTerms('timeout -s KILL 5 sleep 10 ; nice -n 10 tar -czf a b', none)).toEqual(['timeout', 'timeout -s', 'sleep', 'nice', 'nice -n', 'tar', 'tar -c', 'tar -z', 'tar -f'])
  })

  it('붙여 쓴 옵션 값은 글자로 나누지 않고, 스크립트 뒤 인자는 옵션으로 보지 않는다 (2026-11-30)', () => {
    expect(extractTerms('mariadb -uappuser -pAppPass1 -N -e x', none)).toEqual(['mariadb', 'mariadb -u', 'mariadb -p', 'mariadb -N', 'mariadb -e'])
    expect(extractTerms('git merge -Xignore-space-change feature --no-edit', none)).toEqual(['git merge', 'git merge -X', 'git merge --no-edit'])
    expect(extractTerms('bash /srv/lab/count.sh --force /srv/a.log ; bash -ic x', none)).toEqual(['bash', 'bash -i', 'bash -c'])
    expect(extractTerms('docker compose exec -w /app web sh -c x', none)).toEqual(['docker compose exec', 'docker compose exec -w'])
    expect(extractTerms('docker context inspect -f x remote', none)).toEqual(['docker context inspect', 'docker context inspect -f'])
  })

  it('변수 대입·sudo·셸 문법은 건너뛴다', () => {
    expect(extractTerms('p=$(kubectl get pods -o name | head -1)\nfor i in 1 2; do sudo tail -n 3 f; done\nif [ -s f ]; then wc -l f; fi', none))
      .toEqual(['kubectl get', 'kubectl get -o', 'head', 'tail', 'tail -n', 'wc', 'wc -l'])
  })
})

const g: Record<string, string> = { cut: '줄을 잘라요', 'cut -d': '나눌 글자', 'cut -f': '몇 번째 칸', grep: '줄을 골라요', ls: '목록', 'ls -t': '최근 것부터', sort: '정렬', 'sort -k': '기준 칸', 'sort -n': '숫자로', 'sort -r': '거꾸로', wc: '세요', 'wc -l': '줄 수', awk: '칸 처리' }
const q = (setId: number, questId: number, solution: string, text = '', kind = 'terminal', isPublic = true): PathQuest => ({ setId, questId, kind, solution, text, isPublic })

describe('firstSeenForSet: 학습 순서에서 처음 나오는 것', () => {
  it('앞 문제의 풀이·설명 백틱에 나온 것은 빼고, 사전에 있는 것만 보여 준다', () => {
    const path = [
      q(1, 11, 'ls /srv'),
      q(1, 12, '', '`grep -v` 로 거르세요', 'choice'),
      q(2, 21, 'ls -t /srv | grep x | cut -d, -f2 | nosuchcmd'),
    ]
    expect(firstSeenForSet(path, 2, g).get(21)).toEqual([
      { term: 'ls -t', text: '최근 것부터' }, { term: 'cut', text: '줄을 잘라요' }, { term: 'cut -d', text: '나눌 글자' }, { term: 'cut -f', text: '몇 번째 칸' },
    ])
  })

  it('최대 5개이고, 실습이 아닌 문제에는 붙이지 않는다', () => {
    const path = [q(3, 31, 'sort -k2 -nr a | cut -d, -f1 | wc -l'), q(3, 32, 'awk x', '', 'choice')]
    const r = firstSeenForSet(path, 3, g)
    expect(r.get(31)).toHaveLength(5)
    expect(r.has(32)).toBe(false)
  })

  it('같은 세트 안 앞 문제에 나온 것도 뺀다', () => {
    const r = firstSeenForSet([q(4, 41, 'cut -d, -f1 a'), q(4, 42, 'cut -d: -f2 b | wc -l')], 4, g)
    expect(r.get(42)).toEqual([{ term: 'wc', text: '세요' }, { term: 'wc -l', text: '줄 수' }])
  })

  it('공개되지 않은 앞 세트는 배운 것으로 치지 않는다', () => {
    const r = firstSeenForSet([q(5, 51, 'wc -l a', '', 'terminal', false), q(6, 61, 'wc -l b')], 6, g)
    expect(r.get(61)).toEqual([{ term: 'wc', text: '세요' }, { term: 'wc -l', text: '줄 수' }])
  })
})

describe('untaughtForSet: 점검 명령', () => {
  it('명령은 낱말 경계로, 옵션은 같은 명령과 함께 쓴 문장에서만 소개로 친다 (리뷰 차단 3)', () => {
    const path = [q(9, 91, 'grep -z a f | foo x', '`sed -z` 는 한 덩어리로 읽어요. foobar 도 있어요')]
    expect(untaughtForSet(path, 9, {})).toEqual([{ questId: 91, terms: ['grep', 'grep -z', 'foo'] }])
    const other = [q(9, 93, 'grep -z a f', '`grep`으로 찾고 `sed -z`로 편집하세요')]
    expect(untaughtForSet(other, 9, {})).toEqual([{ questId: 93, terms: ['grep -z'] }])
    const ok = [q(9, 92, 'grep -z a f | foo x', 'grep 의 -z 는 한 덩어리로 읽어요. foo 는 예시 명령이에요')]
    expect(untaughtForSet(ok, 9, {})).toEqual([])
  })

  it('사전에도 없고 그 문제의 설명·힌트에도 없는 처음 나오는 명령만 알려 준다', () => {
    const path = [q(7, 71, 'ls /srv'), q(8, 81, 'nosuchcmd a | grep b | dirname c', 'dirname 은 폴더 부분을 돌려줘요')]
    expect(untaughtForSet(path, 8, g)).toEqual([{ questId: 81, terms: ['nosuchcmd'] }])
  })
})
