import { about, big, block, choice, fmt, growthChoice, int, josa, number, pick, shuffle, step, GROWTH, type Growth, type Rng, type Skill } from './types.js'

// 복잡도 갈래의 유형과 문제 생성기. docs/specs/spec_drill.md
// 코드는 python3 이고 n 은 늘 목록의 길이(또는 함수에 준 수)다.

interface Snippet { code: string; answer: Growth; wrong: Growth[]; why: string }
type Template = (rng: Rng) => Snippet

const LISTS = [['logs', 'line'], ['orders', 'order'], ['hosts', 'host'], ['users', 'user'], ['events', 'event']] as const
const names = (rng: Rng) => { const [list, item] = pick(rng, LISTS); return { list, item } }

export const LOOPS: Template[] = [
    (rng) => { const { list, item } = names(rng); return {
        code: `count = 0\nfor ${item} in ${list}:\n    count += 1`,
        answer: 'O(n)', wrong: ['O(1)', 'O(log n)', 'O(n²)'], why: '하나마다 한 번씩, 모두 n번입니다.' } },
    (rng) => { const { list, item } = names(rng); return {
        code: `total = 0\nfor ${item} in ${list}:\n    total += 1\nfor ${item} in ${list}:\n    total += 1`,
        answer: 'O(n)', wrong: ['O(log n)', 'O(n log n)', 'O(n²)'], why: '이어진 반복은 더합니다. n + n = 2n 이고, 앞의 2 는 버리니 O(n) 입니다.' } },
    (rng) => { const { list } = names(rng); return {
        code: `pairs = 0\nfor a in ${list}:\n    for b in ${list}:\n        pairs += 1`,
        answer: 'O(n²)', wrong: ['O(n)', 'O(n log n)', 'O(n³)'], why: '겹친 반복은 곱합니다. n × n 번입니다.' } },
    (rng) => { const { list } = names(rng); return {
        code: `n = len(${list})\npairs = 0\nfor i in range(n):\n    for j in range(i + 1, n):\n        pairs += 1`,
        answer: 'O(n²)', wrong: ['O(n)', 'O(n log n)', 'O(n³)'], why: '안쪽은 n-1, n-2, …, 0번 돕니다. 모두 더하면 n(n-1)/2 이고, 절반이어도 n 이 두 배면 네 배가 되니 O(n²) 입니다.' } },
    (rng) => { const { list } = names(rng); const k = pick(rng, [2, 3, 10]); return {
        code: `n = len(${list})\nsteps = 0\nwhile n > 1:\n    n = n // ${k}\n    steps += 1`,
        answer: 'O(log n)', wrong: ['O(1)', 'O(√n)', 'O(n)'], why: `한 바퀴마다 n 이 ${k}분의 1 로 줄어드니 log n 번이면 끝납니다. 몇으로 나누든 모양은 같습니다.` } },
    (rng) => { const { list, item } = names(rng); return {
        code: `n = len(${list})\ntotal = 0\nfor ${item} in ${list}:\n    step = 1\n    while step < n:\n        step = step * 2\n        total += 1`,
        answer: 'O(n log n)', wrong: ['O(n)', 'O(log n)', 'O(n²)'], why: '안쪽은 step 이 두 배씩 커져 log n 번입니다. 그것을 n번 하니 곱해서 O(n log n) 입니다.' } },
    (rng) => { const { list, item } = names(rng); const k = pick(rng, [5, 24, 100]); return {
        code: `total = 0\nfor ${item} in ${list}:\n    for k in range(${k}):\n        total += 1`,
        answer: 'O(n)', wrong: ['O(log n)', 'O(n log n)', 'O(n²)'], why: `안쪽은 n 과 상관없이 늘 ${k}번입니다. ${k}n 이니 O(n) 입니다. 겹쳤다고 늘 O(n²) 은 아닙니다.` } },
    (rng) => { const { list } = names(rng); return {
        code: `n = len(${list})\ni = 1\nsteps = 0\nwhile i * i <= n:\n    i += 1\n    steps += 1`,
        answer: 'O(√n)', wrong: ['O(log n)', 'O(n)', 'O(n²)'], why: 'i × i 가 n 을 넘으면 멈추니 i 는 √n 까지만 갑니다. n 이 100만이면 1,000번입니다.' } },
    (rng) => { const { list } = names(rng); return {
        code: `total = 0\nfor a in ${list}:\n    for b in ${list}:\n        for c in ${list}:\n            total += 1`,
        answer: 'O(n³)', wrong: ['O(n)', 'O(n²)', 'O(2ⁿ)'], why: '세 겹이니 n × n × n 번입니다. n 이 두 배면 여덟 배가 됩니다.' } },
    (rng) => { const { list } = names(rng); return {
        code: `first = ${list}[0]\nlast = ${list}[-1]\nanswer = (first, last)`,
        answer: 'O(1)', wrong: ['O(log n)', 'O(n)', 'O(n²)'], why: '목록이 아무리 길어도 두 자리만 봅니다. 자리 번호로 꺼내는 것은 길이와 상관없습니다.' } },
    (rng) => { const { list } = names(rng); const k = pick(rng, [2, 10, 50]); return {
        code: `total = 0\nfor i in range(0, len(${list}), ${k}):\n    total += 1`,
        answer: 'O(n)', wrong: ['O(1)', 'O(log n)', 'O(n²)'], why: `${k}칸씩 건너뛰어도 n/${k} 번입니다. n 이 두 배면 일도 두 배이니 O(n) 입니다. log n 은 더하기가 아니라 곱하기로 건너뛸 때 나옵니다.` } },
    (rng) => { const { list } = names(rng); return {
        code: `n = len(${list})\ntotal = 0\nwhile n > 0:\n    for i in range(n):\n        total += 1\n    n = n // 2`,
        answer: 'O(n)', wrong: ['O(log n)', 'O(n log n)', 'O(n²)'], why: '바깥은 log n 바퀴지만 안쪽 일이 매번 절반이 됩니다. n + n/2 + n/4 + … 는 아무리 더해도 2n 을 넘지 않습니다.' } },
    (rng) => { const { list, item } = names(rng); return {
        code: `total = 0\nfor ${item} in ${list}:\n    total += 1\nfor a in ${list}:\n    for b in ${list}:\n        total += 1`,
        answer: 'O(n²)', wrong: ['O(n)', 'O(n log n)', 'O(n³)'], why: 'n + n² 번입니다. 더할 때는 가장 큰 항만 남기니 O(n²) 입니다.' } },
]

export const HIDDEN: Template[] = [
    (rng) => { const { list, item } = names(rng); return {
        code: `seen = []\nfor ${item} in ${list}:\n    if ${item} not in seen:\n        seen.append(${item})`,
        answer: 'O(n²)', wrong: ['O(n)', 'O(n log n)', 'O(1)'], why: '`seen` 이 리스트라 `in` 이 앞에서부터 하나씩 견줍니다. 값이 모두 다르면 0 + 1 + … + (n-1) 번이라 O(n²) 입니다. `set` 으로 바꾸면 O(n) 입니다.' } },
    (rng) => { const { list, item } = names(rng); return {
        code: `seen = set()\nfor ${item} in ${list}:\n    if ${item} not in seen:\n        seen.add(${item})`,
        answer: 'O(n)', wrong: ['O(log n)', 'O(n log n)', 'O(n²)'], why: '`set` 의 `in` 과 `add` 는 평균 O(1) 이라 n번 해도 O(n) 입니다.' } },
    (rng) => { const { list } = names(rng); return {
        code: `while ${list}:\n    job = ${list}.pop(0)\n    print(job)`,
        answer: 'O(n²)', wrong: ['O(n)', 'O(log n)', 'O(n log n)'], why: '리스트의 맨 앞을 빼면 뒤의 값이 모두 한 칸씩 당겨집니다. `pop(0)` 한 번이 O(n) 이고 n번 하니 O(n²) 입니다. `deque` 의 `popleft()` 는 O(1) 입니다.' } },
    (rng) => { const { list } = names(rng); return {
        code: `from collections import deque\nqueue = deque(${list})\nwhile queue:\n    job = queue.popleft()\n    print(job)`,
        answer: 'O(n)', wrong: ['O(log n)', 'O(n log n)', 'O(n²)'], why: '`deque` 는 양 끝에서 빼는 것이 O(1) 입니다. 옮겨 담기 n번, 빼기 n번이니 O(n) 입니다.' } },
    (rng) => { const { list, item } = names(rng); return {
        code: `for ${item} in ${list}:\n    top = sorted(${list})[-1]\n    print(${item}, top)`,
        answer: 'O(n² log n)', wrong: ['O(n)', 'O(n log n)', 'O(n²)'], why: '정렬 한 번이 O(n log n) 인데 반복 안에서 n번 합니다. 정렬을 반복 밖으로 한 번만 빼면 전체가 O(n log n), `max` 로 한 번만 구하면 O(n) 입니다.' } },
    (rng) => { const { list, item } = names(rng); return {
        code: `ordered = sorted(${list})\nfor ${item} in ordered:\n    print(${item})`,
        answer: 'O(n log n)', wrong: ['O(n)', 'O(n²)', 'O(n² log n)'], why: '정렬 O(n log n) 뒤에 훑기 O(n) 이 이어집니다. 더하면 큰 쪽인 O(n log n) 만 남습니다.' } },
    (rng) => { const { list, item } = names(rng); return {
        code: `import heapq\nheap = []\nfor ${item} in ${list}:\n    heapq.heappush(heap, ${item})`,
        answer: 'O(n log n)', wrong: ['O(log n)', 'O(n)', 'O(n²)'], why: '힙에 하나 넣는 것이 많아야 O(log n) 이고 n번 넣으니 최악의 경우 O(n log n) 입니다.' } },
    (rng) => { const { list, item } = names(rng); return {
        code: `for ${item} in ${list}:\n    if ${list}.count(${item}) > 1:\n        print(${item})`,
        answer: 'O(n²)', wrong: ['O(n)', 'O(n log n)', 'O(n³)'], why: '`count` 는 한 줄이지만 목록 전체를 훑습니다. n번 부르니 O(n²) 입니다. `Counter` 로 먼저 한 번 세어 두면 O(n) 입니다.' } },
    () => { const list = 'sizes'; return {
        code: `for i in range(len(${list})):\n    print(i, sum(${list}[:i]))`,
        answer: 'O(n²)', wrong: ['O(n)', 'O(n log n)', 'O(n³)'], why: '`[:i]` 는 i개를 복사하고 `sum` 은 i개를 더합니다. 이어서 하는 일이라 2i 이고, i 가 0 부터 n-1 까지 가는 동안 모으면 O(n²) 입니다. 합을 변수에 이어 더하면 O(n) 입니다.' } },
    () => { const list = 'sizes', item = 'size'; return {
        code: `running = 0\nfor i, ${item} in enumerate(${list}):\n    running += ${item}\n    print(i, running)`,
        answer: 'O(n)', wrong: ['O(log n)', 'O(n log n)', 'O(n²)'], why: '앞까지의 합을 들고 다니니 한 바퀴에 더하기 한 번입니다. 매번 `sum` 을 다시 부르는 것과 결과는 같지만 O(n) 입니다.' } },
    (rng) => { const { list, item } = names(rng); return {
        code: `latest_first = []\nfor ${item} in ${list}:\n    latest_first.insert(0, ${item})`,
        answer: 'O(n²)', wrong: ['O(1)', 'O(n)', 'O(n log n)'], why: '맨 앞에 끼우면 이미 있던 값이 모두 한 칸씩 밀립니다. 뒤에 `append` 로 붙이고 마지막에 한 번 뒤집으면 O(n) 입니다.' } },
    (rng) => { const { list } = names(rng); return {
        code: `while ${list}:\n    biggest = max(${list})\n    ${list}.remove(biggest)\n    print(biggest)`,
        answer: 'O(n²)', wrong: ['O(n)', 'O(n log n)', 'O(n³)'], why: '`max` 도 `remove` 도 목록을 훑습니다. 이어진 일이라 한 바퀴에 많아야 남은 개수의 두 배이고, 남은 개수가 n, n-1, …, 1 로 줄어드는 동안 모두 더하면 O(n²) 입니다. 정렬해 두고 꺼내면 O(n log n) 입니다.' } },
]

export const SPACE: Template[] = [
    (rng) => { const { list, item } = names(rng); return {
        code: `biggest = ${list}[0]\nfor ${item} in ${list}:\n    if ${item} > biggest:\n        biggest = ${item}`,
        answer: 'O(1)', wrong: ['O(log n)', 'O(n)', 'O(n²)'], why: '시간은 O(n) 이지만 새로 쓰는 것은 변수 하나뿐입니다.' } },
    (rng) => { const { list, item } = names(rng); return {
        code: `seen = set()\nfor ${item} in ${list}:\n    seen.add(${item})\nprint(len(seen))`,
        answer: 'O(n)', wrong: ['O(1)', 'O(log n)', 'O(n²)'], why: '값이 모두 다르면 `seen` 에 n개가 다 들어갑니다. 빠른 확인을 얻고 메모리를 내주는 흔한 맞바꿈입니다.' } },
    (rng) => { const { list } = names(rng); return {
        code: `left, right = 0, len(${list}) - 1\nwhile left < right:\n    ${list}[left], ${list}[right] = ${list}[right], ${list}[left]\n    left += 1\n    right -= 1`,
        answer: 'O(1)', wrong: ['O(log n)', 'O(n)', 'O(n²)'], why: '받은 목록 안에서 자리만 바꿉니다. 새로 만든 것은 번호 두 개뿐입니다.' } },
    (rng) => { const { list } = names(rng); return {
        code: `backwards = ${list}[::-1]\nprint(backwards[0])`,
        answer: 'O(n)', wrong: ['O(1)', 'O(log n)', 'O(n²)'], why: '슬라이스는 새 목록을 만듭니다. 첫 값 하나만 쓰더라도 n개를 복사했습니다.' } },
    (rng) => { const { list } = names(rng); return {
        code: `n = len(${list})\ntable = [[0] * n for _ in range(n)]`,
        answer: 'O(n²)', wrong: ['O(1)', 'O(n)', 'O(n log n)'], why: 'n칸짜리 줄이 n개입니다. n 이 1만이면 칸이 1억 개입니다.' } },
    () => ({
        code: `# n = 파일의 줄 수, 한 줄의 길이는 비슷하다\nerrors = 0\nwith open("app.log") as f:\n    for line in f:\n        if "ERROR" in line:\n            errors += 1`,
        answer: 'O(1)', wrong: ['O(log n)', 'O(n)', 'O(n²)'], why: '한 줄씩 읽고 버립니다. 파일이 100GB 여도 한 번에 들고 있는 것은 한 줄 남짓입니다.' }),
    () => ({
        code: `# n = 파일의 줄 수, 한 줄의 길이는 비슷하다\nwith open("app.log") as f:\n    lines = f.readlines()\nerrors = sum("ERROR" in line for line in lines)`,
        answer: 'O(n)', wrong: ['O(1)', 'O(log n)', 'O(n²)'], why: '`readlines()` 는 모든 줄을 목록에 담습니다. 큰 로그에서 메모리가 터지는 흔한 까닭입니다. `for line in f` 로 바꾸면 O(1) 입니다.' }),
    (rng) => { const { list } = names(rng); return {
        code: `pairs = 0\nfor a in ${list}:\n    for b in ${list}:\n        if a == b:\n            pairs += 1`,
        answer: 'O(1)', wrong: ['O(n)', 'O(n log n)', 'O(n²)'], why: '시간은 O(n²) 이지만 메모리는 `pairs` 하나뿐입니다. 시간과 공간은 따로 셉니다.' } },
    () => ({
        code: `# requests 는 요청 n개, 상태 코드는 200, 404 처럼 많아야 수십 가지\ncount = {}\nfor r in requests:\n    count[r.status] = count.get(r.status, 0) + 1`,
        answer: 'O(1)', wrong: ['O(log n)', 'O(n)', 'O(n²)'], why: '사전의 크기는 요청 수가 아니라 **키의 가짓수**로 정해집니다. 가짓수가 수십으로 묶여 있으니 요청이 늘어도 커지지 않습니다. 키가 사용자 번호였다면 사용자 수만큼 커집니다.' }),
    (rng) => { const { list, item } = names(rng); const k = pick(rng, [10, 100]); return {
        code: `import heapq\ntop = []\nfor ${item} in ${list}:\n    heapq.heappush(top, ${item})\n    if len(top) > ${k}:\n        heapq.heappop(top)`,
        answer: 'O(1)', wrong: ['O(log n)', 'O(n)', 'O(n²)'], why: `힙에는 많아야 ${k + 1}개만 남습니다. n 이 얼마든 그대로입니다. 전체를 정렬해 앞의 ${k}개를 뽑으면 O(n) 메모리가 듭니다.` } },
    (rng) => { const { list, item } = names(rng); return {
        code: `groups = {}\nfor ${item} in ${list}:\n    groups.setdefault(${item}[0], []).append(${item})`,
        answer: 'O(n)', wrong: ['O(1)', 'O(log n)', 'O(n²)'], why: '묶음이 몇 개든 그 안에 담긴 값을 모두 합치면 n개입니다. 목록 안의 목록이라고 n² 은 아닙니다.' } },
    () => ({
        code: `# grid 는 n × n 표, 앞 줄만 보고 다음 줄을 구한다\nprev = grid[0][:]\nfor r in range(1, n):\n    cur = [0] * n\n    for c in range(n):\n        cur[c] = grid[r][c] + prev[c]\n    prev = cur`,
        answer: 'O(n)', wrong: ['O(1)', 'O(n log n)', 'O(n²)'], why: '한 번에 두 줄만 들고 있으니 2n칸입니다. 표 전체를 새로 만들면 O(n²) 인데, 앞 줄만 필요하면 이렇게 줄일 수 있습니다.' }),
]

interface Recursion { code: string; time: Growth; space: Growth; timeWhy: string; spaceWhy: string }
export const RECURSION: Recursion[] = [
    { code: 'def f(n):\n    if n == 0:\n        return 0\n    return 1 + f(n - 1)', time: 'O(n)', space: 'O(n)', timeWhy: '하나씩 줄어드니 n번 부릅니다.', spaceWhy: 'f(0) 에 닿을 때까지 아무도 끝나지 않아 호출이 n겹 쌓입니다. 파이썬은 기본으로 1,000겹쯤에서 멈춥니다.' },
    { code: 'def f(n):\n    if n <= 1:\n        return 0\n    return 1 + f(n // 2)', time: 'O(log n)', space: 'O(log n)', timeWhy: '부를 때마다 절반이 되니 log n 번입니다.', spaceWhy: '깊이가 log n 이라 쌓이는 호출도 log n 겹입니다.' },
    { code: 'def f(n):\n    if n <= 1:\n        return n\n    return f(n - 1) + f(n - 2)', time: 'O(2ⁿ)', space: 'O(n)', timeWhy: '한 번이 두 번을 부르고, 그 각각이 또 두 번을 부릅니다. 정확히는 1.6ⁿ 쯤이지만 보기 가운데 이 모양은 O(2ⁿ) 뿐입니다.', spaceWhy: '부르는 횟수는 엄청나도 한순간에 쌓여 있는 것은 한 갈래뿐입니다. 가장 깊은 갈래가 n겹입니다.' },
    { code: 'memo = {}\ndef f(n):\n    if n <= 1:\n        return n\n    if n not in memo:\n        memo[n] = f(n - 1) + f(n - 2)\n    return memo[n]', time: 'O(n)', space: 'O(n)', timeWhy: '같은 n 은 한 번만 계산합니다. 서로 다른 값이 n개이니 O(n) 입니다.', spaceWhy: '`memo` 에 n개가 남고 호출도 n겹까지 쌓입니다. 시간을 줄이려고 메모리를 썼습니다.' },
    { code: 'def f(n):\n    if n <= 1:\n        return 1\n    return f(n // 2) + f(n // 2)', time: 'O(n)', space: 'O(log n)', timeWhy: '층마다 호출이 1, 2, 4, …, n 으로 늘고 모두 더하면 2n 쯤입니다. 절반씩 줄어도 두 번 부르면 O(log n) 이 아닙니다.', spaceWhy: '한순간에는 한 갈래만 쌓이고, 그 깊이는 log n 입니다.' },
    { code: 'def f(n):\n    if n <= 1:\n        return 0\n    work = 0\n    for i in range(n):\n        work += 1\n    return work + f(n // 2) + f(n // 2)', time: 'O(n log n)', space: 'O(log n)', timeWhy: '층마다 일을 모두 더하면 n 이고, 층이 log n 개입니다. 병합 정렬과 같은 모양입니다.', spaceWhy: '새 목록을 만들지 않으니 쌓인 호출만 셉니다. 깊이가 log n 입니다.' },
    { code: 'def f(n):\n    if n <= 1:\n        return 0\n    work = 0\n    for i in range(n):\n        work += 1\n    return work + f(n // 2)', time: 'O(n)', space: 'O(log n)', timeWhy: 'n + n/2 + n/4 + … 는 2n 을 넘지 않습니다. 첫 층이 하는 n 이 전체의 절반쯤을 차지합니다.', spaceWhy: '깊이가 log n 이라 쌓이는 호출도 log n 겹입니다.' },
    { code: 'def f(n):\n    if n == 0:\n        return 0\n    work = 0\n    for i in range(n):\n        work += 1\n    return work + f(n - 1)', time: 'O(n²)', space: 'O(n)', timeWhy: 'n + (n-1) + … + 1 = n(n+1)/2 번입니다.', spaceWhy: '하나씩 줄어드니 호출이 n겹 쌓입니다.' },
]
/** 정답과 다른 보기 3개. 가까운 것부터 고른다 */
function near(answer: Growth): Growth[] {
    const pool: Growth[] = GROWTH.filter((g) => g !== 'O(√n)' && g !== 'O(n² log n)')
    const at = pool.indexOf(answer)
    return pool.filter((g) => g !== answer).sort((a, b) => Math.abs(pool.indexOf(a) - at) - Math.abs(pool.indexOf(b) - at)).slice(0, 3)
}

interface TwoVars { text: string; answer: string; wrong: string[]; why: string }
const TWO: TwoVars[] = [
    { text: '`A` 는 n개, `B` 는 m개입니다.' + block('for a in A:\n    for b in B:\n        if a == b:\n            print(a)'), answer: 'O(n × m)', wrong: ['O(n + m)', 'O(n²)', 'O(n log m)'], why: '겹친 반복이라 곱합니다. n 과 m 은 다른 크기라 n² 으로 합쳐 쓰지 않습니다.' },
    { text: '`A` 는 n개, `B` 는 m개입니다.' + block('for a in A:\n    print(a)\nfor b in B:\n    print(b)'), answer: 'O(n + m)', wrong: ['O(n × m)', 'O(n)', 'O(n²)'], why: '이어진 반복이라 더합니다. 어느 쪽이 클지 모르니 둘 다 남깁니다.' },
    { text: '`A` 는 n개, `B` 는 m개입니다.' + block('known = set(B)\nfor a in A:\n    if a in known:\n        print(a)'), answer: 'O(n + m)', wrong: ['O(n × m)', 'O(n)', 'O(n log m)'], why: '`set` 만들기에 m, 확인에 평균 1씩 n번입니다. 만드는 비용도 세야 하니 O(n) 이 아닙니다.' },
    { text: '`A` 는 n개, `B` 는 m개이고 둘 다 리스트입니다.' + block('for a in A:\n    if a in B:\n        print(a)'), answer: 'O(n × m)', wrong: ['O(n + m)', 'O(n)', 'O(n log m)'], why: '리스트의 `in` 이 m개를 훑습니다. 반복문은 하나로 보여도 겹쳐 있습니다.' },
    { text: '`A` 는 n개, `B` 는 m개이고 `B` 는 이미 정렬돼 있습니다.' + block('from bisect import bisect_left\nfor a in A:\n    print(bisect_left(B, a))'), answer: 'O(n log m)', wrong: ['O(n + m)', 'O(m log n)', 'O(n × m)'], why: '찾는 쪽 B 의 크기가 m 이라 한 번에 log m 이고, 그것을 n번 합니다.' },
    { text: '서버 n대와 연결 m개를 인접 목록으로 두고, 한 서버에서 시작해 BFS 로 닿는 곳을 모두 방문합니다. 최악의 경우는?', answer: 'O(n + m)', wrong: ['O(n × m)', 'O(n²)', 'O(m log n)'], why: '서버는 한 번씩 꺼내고, 연결은 양 끝에서 한 번씩 봅니다. 서버마다 모든 연결을 보는 것이 아니라 자기 연결만 봅니다.' },
    { text: '서버 n대의 연결을 **n × n 표**(인접 행렬)로 두고 BFS 를 합니다. 연결은 m개입니다. 최악의 경우는?', answer: 'O(n²)', wrong: ['O(n + m)', 'O(n × m)', 'O(m log n)'], why: '이웃을 찾으려면 연결이 몇 개든 표의 한 줄(n칸)을 다 봐야 합니다. n대가 한 줄씩 보니 n² 입니다. 연결이 적으면 인접 목록이 유리합니다.' },
    { text: '정렬된 목록 n개짜리와 m개짜리를, 앞에서부터 작은 쪽을 하나씩 꺼내 정렬된 하나로 합칩니다.', answer: 'O(n + m)', wrong: ['O(n × m)', 'O(n log m)', 'O(n²)'], why: '한 번 견줄 때마다 하나가 빠져나가니 모두 합쳐 많아야 n + m 번입니다.' },
    { text: '파일 n개를 내용으로 비교해 같은 것을 찾습니다. 파일 하나의 크기는 m바이트입니다. 모든 파일을 한 번 읽어 해시를 구하고 사전에 넣습니다.', answer: 'O(n × m)', wrong: ['O(n)', 'O(n + m)', 'O(n²)'], why: '파일이 n개여도 해시를 구하려면 m바이트를 다 읽어야 합니다. 원소 하나의 크기가 클 때는 그 크기도 셉니다. 모든 쌍을 직접 비교하는 것(n² × m)보다는 훨씬 적습니다.' },
]

// n 과 1초 한도(1천만 번)에 맞는 가장 무거운 복잡도. 다음으로 무거운 것은 한도를 5배 넘게 넘는 크기만 쓴다
const COST: Partial<Record<Growth, (n: number) => number>> = {
    'O(log n)': (n) => Math.log2(n), 'O(√n)': (n) => Math.sqrt(n), 'O(n)': (n) => n, 'O(n log n)': (n) => n * Math.log2(n), 'O(n²)': (n) => n * n, 'O(n³)': (n) => n ** 3, 'O(2ⁿ)': (n) => 2 ** n,
}
const LIMIT = 1e7
export const LIMIT_CASES: { n: number; answer: Growth; wrong: Growth[] }[] = [
    { n: 100, answer: 'O(n³)', wrong: ['O(n)', 'O(n²)', 'O(2ⁿ)'] },
    { n: 200, answer: 'O(n³)', wrong: ['O(n log n)', 'O(n²)', 'O(2ⁿ)'] },
    { n: 1_000, answer: 'O(n²)', wrong: ['O(n)', 'O(n log n)', 'O(n³)'] },
    { n: 3_000, answer: 'O(n²)', wrong: ['O(n)', 'O(n log n)', 'O(n³)'] },
    { n: 50_000, answer: 'O(n log n)', wrong: ['O(log n)', 'O(n)', 'O(n²)'] },
    { n: 100_000, answer: 'O(n log n)', wrong: ['O(n)', 'O(n²)', 'O(n³)'] },
    { n: 300_000, answer: 'O(n log n)', wrong: ['O(n)', 'O(n²)', 'O(n³)'] },
    { n: 5_000_000, answer: 'O(n)', wrong: ['O(log n)', 'O(n log n)', 'O(n²)'] },
    { n: 8_000_000, answer: 'O(n)', wrong: ['O(log n)', 'O(n log n)', 'O(n²)'] },
    { n: 1_000_000_000_000, answer: 'O(√n)', wrong: ['O(log n)', 'O(n)', 'O(n log n)'] },
    { n: 1_000_000_000_000_000_000, answer: 'O(log n)', wrong: ['O(√n)', 'O(n)', 'O(n log n)'] },
]
export const costOf = (g: Growth, n: number) => COST[g]!(n)
const times = (x: number) => x >= 1e20 ? '1해 번 이상' : x >= 1e16 ? `약 ${fmt(x / 1e16, 0)}경 번` : x >= 1e12 ? `약 ${fmt(x / 1e12, 0)}조 번` : x >= 1e8 ? `약 ${fmt(x / 1e8, 0)}억 번` : x >= 1e4 ? `약 ${fmt(x / 1e4, 0)}만 번` : `약 ${fmt(x, 0)}번`

const STRUCTURES: { op: string; answer: Growth; wrong: Growth[]; why: string }[] = [
    { op: '사용자 번호를 키로 둔 사전(dict)에서 한 사람을 꺼내기 (평균)', answer: 'O(1)', wrong: ['O(log n)', 'O(n)', 'O(n log n)'], why: '키를 해시해 자리를 바로 찾습니다.' },
    { op: '정렬되지 않은 리스트에 어떤 값이 있는지 `in` 으로 확인하기', answer: 'O(n)', wrong: ['O(1)', 'O(log n)', 'O(n²)'], why: '없는 값이면 끝까지 봐야 합니다.' },
    { op: '정렬된 배열에서 이진 탐색으로 값의 자리 찾기', answer: 'O(log n)', wrong: ['O(1)', 'O(n)', 'O(n log n)'], why: '볼 때마다 남은 범위가 절반이 됩니다.' },
    { op: '정렬된 배열의 가운데에 새 값을 끼워 넣기 (자리는 이미 안다)', answer: 'O(n)', wrong: ['O(1)', 'O(log n)', 'O(n log n)'], why: '자리는 알아도 뒤의 값을 모두 한 칸씩 밀어야 합니다.' },
    { op: '최소 힙에서 가장 작은 값을 보기만 하기', answer: 'O(1)', wrong: ['O(log n)', 'O(n)', 'O(n log n)'], why: '가장 작은 값은 늘 맨 위에 있습니다. 빼내면 자리를 다시 맞추느라 O(log n) 입니다.' },
    { op: '최소 힙에서 가장 작은 값을 빼내기', answer: 'O(log n)', wrong: ['O(1)', 'O(n)', 'O(n log n)'], why: '맨 아래 값을 위로 올린 뒤 나무 높이(log n)만큼 내려보내며 자리를 맞춥니다.' },
    { op: '최소 힙에서 **가장 큰** 값 찾기', answer: 'O(n)', wrong: ['O(1)', 'O(log n)', 'O(n log n)'], why: '최소 힙은 가장 작은 값의 자리만 알려 줍니다. 가장 큰 값은 자식이 없는 자리(잎) 가운데 하나에 있고, 잎이 전체의 절반쯤이라 다 봐야 합니다.' },
    { op: '균형 잡힌 이진 탐색 트리에 값 하나 넣기', answer: 'O(log n)', wrong: ['O(1)', 'O(n)', 'O(n log n)'], why: '높이가 log n 이라 그만큼만 내려갑니다. 균형이 깨져 한 줄이 되면 O(n) 까지 나빠집니다.' },
    { op: '연결 리스트에서 k번째(가운데쯤) 값 읽기', answer: 'O(n)', wrong: ['O(1)', 'O(log n)', 'O(n log n)'], why: '자리 번호로 바로 갈 수 없어 앞에서부터 따라가야 합니다.' },
    { op: '배열에서 자리 번호로 k번째 값 읽기', answer: 'O(1)', wrong: ['O(log n)', 'O(n)', 'O(n log n)'], why: '시작 주소에 k칸을 더하면 바로 그 자리입니다.' },
    { op: '이중 연결 리스트에서 노드를 이미 쥐고 있을 때 그 노드 지우기', answer: 'O(1)', wrong: ['O(log n)', 'O(n)', 'O(n²)'], why: '앞뒤 노드의 연결만 바꾸면 됩니다. LRU 캐시가 사전과 함께 이 구조를 쓰는 까닭입니다.' },
    { op: '사전(dict)에서 **값**이 가장 큰 항목 찾기', answer: 'O(n)', wrong: ['O(1)', 'O(log n)', 'O(n log n)'], why: '해시는 키로 찾을 때만 빠릅니다. 값으로 찾으려면 모두 훑어야 합니다.' },
]

const MEASURED: { answer: Growth; f: (n: number) => number; why: (k: number) => string }[] = [
    { answer: 'O(1)', f: () => 1, why: () => 'n 이 커져도 시간이 그대로입니다.' },
    { answer: 'O(log n)', f: (n) => Math.log2(n) / 10, why: (k) => `n 이 ${k}배가 될 때마다 시간이 **같은 만큼 더해집니다**. 곱해지지 않고 더해지면 O(log n) 입니다.` },
    { answer: 'O(n)', f: (n) => n / 1000, why: (k) => `n 이 ${k}배면 시간도 ${k}배쯤입니다.` },
    { answer: 'O(n²)', f: (n) => (n / 1000) ** 2, why: (k) => `n 이 ${k}배일 때 시간은 ${k * k}배(${k}²)쯤입니다.` },
    { answer: 'O(n³)', f: (n) => (n / 1000) ** 3, why: (k) => `n 이 ${k}배일 때 시간은 ${k ** 3}배(${k}³)쯤입니다.` },
]

export const COMPLEXITY: Skill[] = [
    { key: 'loops', title: '반복문 읽기', tip: '이어진 반복은 **더하고** 겹친 반복은 **곱합니다**. 변수가 매번 절반이나 두 배가 되면 log n 이고, 늘 같은 횟수만 도는 안쪽 반복은 세지 않습니다. 마지막에 가장 큰 항만 남기고 앞의 숫자는 버립니다.',
        make: (rng) => { const s = pick(rng, LOOPS)(rng); return growthChoice(`이 코드의 **시간 복잡도**는 무엇인가요? 목록의 길이가 n 입니다.${block(s.code)}`, s.answer, s.wrong, s.why) } },
    { key: 'count', title: '정확히 몇 번 도나', tip: '작은 n 을 넣어 **횟수를 정확히** 세어 보면 식이 보입니다. 겹친 반복은 안쪽 횟수를 바깥 한 바퀴마다 더합니다. 0 + 1 + … + (n-1) 은 n × (n-1) ÷ 2 입니다.',
        make: (rng) => {
            const n = pick(rng, [10, 20, 40, 100]), k = int(rng, 3, 9), kind = int(rng, 0, 3)
            const ask = (code: string) => `이 코드가 끝나면 \`count\` 는 정확히 얼마인가요?${block(`n = ${n}\ncount = 0\n${code}`)}`
            if (kind === 0) return number(ask('for i in range(n):\n    for j in range(i + 1, n):\n        count += 1'), [
                step('i 가 0 일 때 안쪽은 몇 번 도나요?', '번', n - 1, `j 는 1부터 ${n - 1} 까지라 ${n - 1}번`),
                step('안쪽 횟수는 하나씩 줄어 마지막에 0 이 됩니다. n × (n-1) 은 얼마인가요?', '', n * (n - 1), `${n} × ${n - 1} = ${fmt(n * (n - 1))}`),
                step('그 절반이 전체 횟수입니다. 얼마인가요?', '번', n * (n - 1) / 2, `${fmt(n * (n - 1))} ÷ 2 = ${fmt(n * (n - 1) / 2)}`),
            ], 'n(n-1)/2 는 "서로 다른 둘을 고르는 방법의 수"입니다. 절반이어도 n 이 두 배면 네 배쯤 되니 O(n²) 입니다.')
            if (kind === 1) return number(ask(`for i in range(n):\n    for j in range(${k}):\n        count += 1`), [
                step('안쪽은 한 바퀴에 몇 번 도나요?', '번', k, `늘 ${k}번`),
                step('바깥까지 하면 모두 몇 번인가요?', '번', n * k, `${n} × ${k} = ${fmt(n * k)}`),
            ], '안쪽 횟수가 n 과 상관없으니 겹쳐 있어도 O(n) 입니다.')
            if (kind === 2) return number(ask(`for i in range(n):\n    count += 1\nfor i in range(n):\n    for j in range(n):\n        count += 1`), [
                step('첫 반복은 몇 번 더하나요?', '번', n, `${n}번`),
                step('겹친 반복은 몇 번 더하나요?', '번', n * n, `${n} × ${n} = ${fmt(n * n)}`),
                step('모두 더하면 얼마인가요?', '번', n + n * n, `${n} + ${fmt(n * n)} = ${fmt(n + n * n)}`),
            ], `전체에서 첫 반복이 차지하는 것은 ${about(100 * n / (n + n * n), 1)}% 뿐입니다. n 이 커질수록 더 작아져 O(n²) 만 남깁니다.`)
            const e = pick(rng, [5, 6, 8, 10]), m = 2 ** e
            return number(`이 코드가 끝나면 \`count\` 는 정확히 얼마인가요?${block(`n = ${m}\ncount = 0\nwhile n > 1:\n    n = n // 2\n    count += 1`)}`, [
                step('한 바퀴 돈 뒤 n 은 얼마인가요?', '', m / 2, `${m} ÷ 2 = ${m / 2}`),
                step('n 이 1 이 될 때까지 모두 몇 바퀴인가요?', '번', e, `${Array.from({ length: e + 1 }, (_, i) => m / 2 ** i).join(' → ')} 이라 ${e}번`),
            ], `2 를 ${e}번 곱하면 ${m} 이니 log₂(${m}) = ${e} 입니다. log n 은 "몇 번 반으로 나눌 수 있나"입니다.`)
        } },
    { key: 'hidden', title: '한 줄에 숨은 반복', tip: '한 줄이어도 안에서 전체를 도는 것이 있습니다. 리스트의 `in`·`count`·`remove`·`pop(0)`·`insert(0, x)`, 슬라이스, `sum`·`max` 는 O(n), `sorted` 는 O(n log n) 입니다. `set`·`dict` 의 `in` 은 평균 O(1), 힙에 넣고 빼기는 O(log n) 입니다.',
        make: (rng) => { const s = pick(rng, HIDDEN)(rng); return growthChoice(`이 코드의 **시간 복잡도**는 무엇인가요? 목록의 길이가 n 이고 값은 모두 다릅니다. **최악의 순서**로 들어온다고 보되, set·dict 한 번은 평균인 O(1) 로 셉니다.${block(s.code)}`, s.answer, s.wrong, s.why) } },
    { key: 'space', title: '공간 복잡도', tip: '받은 입력은 빼고 **새로 만든 것**이 n 에 따라 얼마나 커지는지 봅니다. 변수 몇 개는 O(1), 복사본·집합·사전은 담긴 개수만큼, n × n 표는 O(n²) 입니다. 시간이 오래 걸린다고 메모리도 많이 쓰는 것은 아닙니다.',
        make: (rng) => { const s = pick(rng, SPACE)(rng); return growthChoice(`이 코드가 **추가로 쓰는 메모리**(공간 복잡도)는 얼마인가요? ${s.code.startsWith('#') ? '' : '입력은 n개이고 값은 모두 다릅니다.'}${block(s.code)}`, s.answer, s.wrong, s.why) } },
    { key: 'recursion', title: '재귀의 시간과 스택', tip: '시간은 **부르는 횟수 × 한 번에 하는 일**, 메모리는 **한순간에 쌓인 호출의 깊이**입니다. 두 갈래로 부르면 횟수는 갑절씩 늘지만 깊이는 한 갈래만큼입니다.',
        make: (rng) => {
            const r = pick(rng, RECURSION), time = rng() < 0.5
            const answer = time ? r.time : r.space
            return growthChoice(`\`f(n)\` 을 부를 때 **${time ? '시간 복잡도' : '추가로 쓰는 메모리(호출 스택 포함)'}**는 무엇인가요?${r.code.startsWith('memo') ? ' `memo` 가 비어 있을 때 처음 부르는 것이고, dict 한 번은 평균인 O(1) 로 셉니다.' : ''}${block(r.code)}`, answer, near(answer), time ? r.timeWhy : r.spaceWhy)
        } },
    { key: 'twovars', title: 'n 과 m 이 따로일 때', tip: '크기가 다른 입력은 글자를 따로 씁니다. 이어지면 n + m, 겹치면 n × m 입니다. 어느 쪽을 훑고 어느 쪽에서 찾는지를 먼저 가립니다.',
        make: (rng) => { const q = pick(rng, TWO); return choice(rng, `**시간 복잡도**는 무엇인가요? set·dict 한 번은 평균인 O(1) 로 셉니다. ${q.text}`, q.answer, q.wrong, q.why) } },
    { key: 'structure', title: '자료구조의 한 번 비용', tip: '해시(set·dict)는 키로 찾기가 평균 O(1), 힙은 맨 위 보기 O(1)·빼기 O(log n), 정렬된 배열은 찾기 O(log n)·끼우기 O(n), 연결 리스트는 끼우기 O(1)·찾아가기 O(n) 입니다.',
        make: (rng) => { const s = pick(rng, STRUCTURES); return growthChoice(`n개가 들어 있을 때, 이 일 **한 번**에 드는 시간은 얼마인가요?\n\n${s.op}`, s.answer, s.wrong, s.why) } },
    { key: 'limit', title: '이 크기에 되는 방법', tip: '파이썬은 단순한 연산을 1초에 1천만(10⁷) 번쯤 한다고 어림합니다. n 을 식에 넣어 10⁷ 과 견줍니다. n 이 수백이면 O(n³), 수천이면 O(n²), 수십만이면 O(n log n), 수백만이면 O(n) 까지입니다.',
        make: (rng) => {
            const c = pick(rng, LIMIT_CASES)
            const lines = GROWTH.filter((g) => g === c.answer || c.wrong.includes(g)).map((g) => `${g}: ${times(costOf(g, c.n))}`).join('\n')
            return growthChoice(`n = **${big(c.n)}** 입니다. 연산은 O( ) 안의 식 그대로 하고(앞에 붙는 수는 1, log 는 log₂) 1초에 1천만 번 한다면, 1초 안에 끝나는 것 가운데 **가장 무거운** 것은 무엇인가요?`, c.answer, c.wrong,
                `n = ${josa(big(c.n), '을/를')} 넣어 보면 다음과 같습니다.${block(lines)}\n1천만 번 아래에서 가장 무거운 것은 ${c.answer} 입니다.`)
        } },
    { key: 'ops', title: '연산 횟수와 걸리는 시간', tip: 'n 을 식에 넣어 **연산 횟수**를 구하고, 1초에 하는 횟수로 나눕니다. 1초에 1천만 번이면 9백만 번은 0.9초, 9억 번은 90초입니다. log₂ 는 1,024 가 10, 그 두 배마다 1씩 늘어납니다.',
        make: (rng) => {
            const kind = pick(rng, ['O(n)', 'O(n²)', 'O(n²)', 'O(n log n)'] as const)
            if (kind === 'O(n log n)') {
                const e = pick(rng, [10, 13, 16, 20]), n = 2 ** e, ops = n * e
                return number(`n 이 **${fmt(n)}** 입니다. n × log₂n 번 연산하는 정렬은 모두 몇 번 연산하나요?`, [
                    step(`${josa(fmt(n), '은/는')} 2 의 몇 제곱인가요?`, '제곱', e, `2 를 ${e}번 곱하면 ${fmt(n)}`),
                    step('n × log₂n 은 얼마인가요?', '번', ops, `${fmt(n)} × ${e} = ${fmt(ops)}`),
                ], `같은 n 에 O(n²) 이면 ${fmt(n * n)}번입니다. log₂n 은 ${e} 밖에 안 되니 O(n log n) 은 O(n) 에 훨씬 가깝습니다.`)
            }
            const n = kind === 'O(n)' ? pick(rng, [2e6, 5e6, 2e7, 3e7, 5e7, 1e8]) : pick(rng, [2000, 3000, 5000, 20_000, 30_000, 50_000, 100_000])
            const ops = kind === 'O(n)' ? n : n * n
            const last = step('1초에 1천만 번씩 하면 몇 초인가요?', '초', ops / 1e7, `${fmt(ops)} ÷ 10,000,000 = ${fmt(ops / 1e7)}`)
            return number(`n 이 **${big(n)}** 이고, 단순한 연산을 정확히 ${kind === 'O(n)' ? 'n' : 'n × n'}번 하는 코드가 있습니다. 1초에 **1천만 번** 한다면 몇 초 걸리나요?`,
                kind === 'O(n)' ? [last] : [step(`${big(n)} × ${big(n)} 은 얼마인가요?`, '번', ops, `${fmt(n)} × ${fmt(n)} = ${fmt(ops)}`), last],
                kind === 'O(n)' ? 'n 이 천만 단위여도 O(n) 이면 몇 초 안에 끝납니다.' : `제곱할 때는 앞자리끼리 곱하고 0 의 개수를 두 배로 합니다. ${big(ops)} 번입니다.`)
        } },
    { key: 'scale', title: '커지면 몇 초', tip: 'n 이 k배가 되면 O(n) 은 k배, O(n²) 은 k²배, O(n³) 은 k³배입니다. **몇 배가 됐는지**를 먼저 구하고, 지금 걸리는 시간에 곱합니다.',
        make: (rng) => {
            if (rng() < 0.15) {
                const t = int(rng, 2, 9) * 10
                return number(`시간이 log n 에 비례하는 조회가 데이터 1,000건에서 **${t}마이크로초** 걸립니다. 데이터가 **100만 건**이면 몇 마이크로초인가요?`, [
                    step('100만은 1,000을 몇 번 곱한 수인가요?', '번', 2, '1,000 × 1,000 = 1,000,000 이라 2번'),
                    step('그래서 log 도 2배가 됩니다. 걸리는 시간은 얼마인가요?', '마이크로초', t * 2, `${t} × 2 = ${t * 2}`),
                ], '데이터가 1,000배인데 시간은 2배뿐입니다. log(1,000²) = 2 × log(1,000) 이기 때문입니다.')
            }
            const e = pick(rng, [1, 2, 2, 3]), k = pick(rng, e === 3 ? [2, 3, 10] : [2, 3, 5, 10]), t = int(rng, 2, 9)
            const n0 = pick(rng, [1, 2, 5]) * 1000, name = ['', 'n', 'n²', 'n³'][e]!, m = k ** e
            const steps = [step('데이터는 몇 배가 됐나요?', '배', k, `${fmt(n0 * k)} ÷ ${fmt(n0)} = ${k}`)]
            if (e > 1) steps.push(step(`시간은 ${name} 에 비례합니다. 몇 배가 되나요?`, '배', m, `${Array(e).fill(k).join(' × ')} = ${fmt(m)}`))
            steps.push(step('걸리는 시간은 몇 초인가요?', '초', t * m, `${t} × ${fmt(m)} = ${fmt(t * m)}`))
            return number(`걸리는 시간이 **${name}** 에 비례하는 스크립트가 데이터 ${fmt(n0)}건에 **${t}초** 걸립니다. **${fmt(n0 * k)}건**이면 몇 초인가요?`, steps,
                e === 1 ? 'O(n) 은 데이터가 늘어난 만큼만 늘어납니다.' : `데이터는 ${k}배인데 시간은 ${fmt(m)}배입니다. 지금 괜찮은 스크립트가 데이터가 늘면 갑자기 느려지는 까닭입니다.`)
        } },
    { key: 'measure', title: '재 본 시간으로 알아내기', tip: 'n 을 일정한 배수로 늘리며 시간이 **몇 배**가 되는지 봅니다. n 이 2배일 때 시간이 2배면 O(n), 4배면 O(n²), 8배면 O(n³) 입니다. 곱해지지 않고 같은 만큼 더해지면 O(log n) 입니다.',
        make: (rng) => {
            const m = pick(rng, MEASURED), k = pick(rng, m.answer === 'O(n³)' ? [2, 3] : [2, 4]), base = int(rng, 20, 90)
            const rows = [0, 1, 2, 3].map((i) => {
                const n = 1000 * k ** i, noise = 1 + (m.answer === 'O(log n)' ? 0 : (rng() - 0.5) * 0.04)
                return `n = ${fmt(n).padStart(6)}   ${fmt(base * m.f(n) * noise, 0).padStart(9)} ms`
            })
            return growthChoice(`같은 프로그램에 데이터를 늘려 가며 걸린 시간을 쟀습니다. 복잡도로 가장 그럴듯한 것은 무엇인가요?${block(rows.join('\n'))}`, m.answer, shuffle(rng, MEASURED.map((x) => x.answer).filter((g) => g !== m.answer)).slice(0, 3), m.why(k))
        } },
    { key: 'halving', title: '절반씩 줄이면 몇 번', tip: '몇 번 곱해야 n 을 덮는지 거꾸로 셉니다. 2 를 k번 곱한 수가 n 이상이 되는 **가장 작은 k** 가 답입니다. 2¹⁰ = 1,024, 2²⁰ = 1,048,576 입니다. 그 근처는 2 를 곱하거나 나눠서 구합니다.',
        make: (rng) => {
            const n = pick(rng, [100, 500, 1000, 2000, 3000, 8000, 60_000, 500_000, 1_000_000, 2_000_000]), a = Math.ceil(Math.log2(n))
            const contexts = [`정렬된 로그 **${big(n)} 줄**에서 한 줄을 찾습니다.`]
            if (n <= 60_000) contexts.push(`커밋 **${big(n)} 개** 가운데 처음 깨진 커밋을 \`git bisect\` 처럼 찾습니다.`)
            if (n <= 8000) contexts.push(`서버 **${big(n)} 대** 가운데 문제 있는 한 대를 찾습니다.`)
            return number(`${pick(rng, contexts)} 한 번 확인할 때마다 후보가 절반이 됩니다(홀수면 큰 쪽이 남는다고 봅니다). 후보가 **하나만** 남을 때까지 몇 번 확인하나요?`, [
                step(`2 를 ${a - 1}번 곱한 수는 얼마인가요? (${josa(big(n), '을/를')} 덮는지 보려고 합니다)`, '', 2 ** (a - 1), `2 를 ${a - 1}번 곱하면 ${josa(fmt(2 ** (a - 1)), '이라/라')} ${fmt(n)}보다 작다`),
                step(`그러면 ${big(n)} 이상이 되려면 2 를 적어도 몇 번 곱해야 하나요?`, '번', a, `2 를 ${a}번 곱하면 ${josa(fmt(2 ** a), '이라/라')} ${josa(fmt(n), '을/를')} 덮는다`),
            ], `log₂(${fmt(n)}) 를 올림한 값입니다. 데이터가 두 배가 되어도 한 번만 더 보면 됩니다.`)
        } },
    { key: 'memory', title: '메모리 계산하기', tip: '개수 × 하나의 크기입니다. 1MB 를 100만 바이트로 치면, **몇 백만 개인지**에 바이트 수를 곱해 바로 MB 가 나옵니다. 1,000MB 는 1GB 입니다.',
        make: (rng) => {
            if (rng() < 0.3) {
                const n = pick(rng, [2000, 5000, 10_000, 20_000]), b = pick(rng, [4, 8]), mb = n * n * b / 1e6
                return number(`한 칸이 ${b}바이트인 **${fmt(n)} × ${fmt(n)}** 표를 메모리에 만듭니다. 몇 MB 인가요? (1MB = 100만 바이트)`, [
                    step('칸은 모두 몇 개인가요?', '개', n * n, `${fmt(n)} × ${fmt(n)} = ${fmt(n * n)}`),
                    step('모두 몇 바이트인가요?', '바이트', n * n * b, `${fmt(n * n)} × ${b} = ${fmt(n * n * b)}`),
                    step('MB 로 바꾸면 얼마인가요?', 'MB', mb, `${fmt(n * n * b)} ÷ 1,000,000 = ${fmt(mb)}`),
                ], '한 변이 두 배면 메모리는 네 배입니다. O(n²) 메모리가 위험한 까닭입니다.')
            }
            const m = pick(rng, [2, 3, 5, 10, 20, 50]), b = pick(rng, [8, 16, 50, 100, 200, 500])
            const thing = pick(rng, ['세션 정보', '캐시 항목', '주문 기록', '접속 로그'])
            return number(`${thing} **${fmt(m * 100)}만 개**를 메모리에 올립니다. 하나가 **${b}바이트**라면 몇 MB 인가요? (1MB = 100만 바이트)`, [
                step(`${fmt(m * 100)}만은 100만의 몇 배인가요?`, '배', m, `${fmt(m * 100)}만 ÷ 100만 = ${m}`),
                step('100만 개가 1바이트씩이면 1MB 입니다. 모두 몇 MB 인가요?', 'MB', m * b, `${m} × ${b} = ${fmt(m * b)}`),
            ], `${m * b >= 1000 ? `${fmt(m * b / 1000)}GB 입니다. ` : ''}파이썬의 객체나 사전은 덧붙는 것이 많아 실제로는 이보다 몇 배 클 수 있습니다.`)
        } },
    { key: 'combos', title: '경우의 수 세기', tip: '**둘씩 짝**은 n × (n-1) ÷ 2, **켜고 끄기**는 2ⁿ, **줄 세우기**는 n × (n-1) × … × 1 입니다. 서로 다른 것을 하나씩 고르면 가짓수를 곱합니다. 차례로 O(n²), O(2ⁿ), O(n!) 이 나오는 자리입니다.',
        make: (rng) => {
            const kind = int(rng, 0, 3)
            if (kind === 0) {
                const n = pick(rng, [5, 6, 8, 10, 12, 20, 30, 50, 100])
                return number(`서버 **${n}대**가 저마다 다른 모든 서버와 연결됩니다. 두 대 사이의 연결은 하나로 셉니다. 연결은 모두 몇 개인가요?`, [
                    step('한 대는 몇 대와 연결되나요?', '대', n - 1, `${n} - 1 = ${n - 1}`),
                    step(`${n}대가 모두 그만큼이면 몇 개인가요?`, '개', n * (n - 1), `${n} × ${n - 1} = ${fmt(n * (n - 1))}`),
                    step('연결마다 양쪽에서 두 번 셌습니다. 실제로는 몇 개인가요?', '개', n * (n - 1) / 2, `${fmt(n * (n - 1))} ÷ 2 = ${fmt(n * (n - 1) / 2)}`),
                ], `서버가 두 배인 ${n * 2}대면 ${fmt(n * (2 * n - 1))}개로 네 배쯤 됩니다. 모두가 모두와 이어지는 구조가 O(n²) 인 까닭입니다.`)
            }
            if (kind === 1) {
                const n = int(rng, 3, 12)
                return number(`켜고 끄는 설정이 **${n}개** 있습니다. 모든 조합을 시험하려면 몇 가지인가요?`, [
                    step('설정 하나를 더하면 가짓수는 몇 배가 되나요?', '배', 2, '켤 때와 끌 때가 있어 2배'),
                    step(`${n}개면 모두 몇 가지인가요?`, '가지', 2 ** n, `${Array(n).fill(2).join(' × ')} = ${fmt(2 ** n)}`),
                ], `설정이 하나 늘 때마다 두 배입니다. 20개면 ${fmt(2 ** 20)}가지라 하나에 1초만 걸려도 12일이 넘습니다. O(2ⁿ) 이 이런 모양입니다.`)
            }
            if (kind === 2) {
                const n = int(rng, 4, 7), all = Array.from({ length: n }, (_, i) => n - i), total = all.reduce((x, y) => x * y, 1)
                return number(`작업 **${n}개**를 한 줄로 세우는 순서는 모두 몇 가지인가요?`, [
                    step('첫 자리에 올 수 있는 것은 몇 개인가요?', '개', n, `아무거나 되니 ${n}개`),
                    step('둘째 자리까지 정하는 방법은 몇 가지인가요?', '가지', n * (n - 1), `${n} × ${n - 1} = ${n * (n - 1)}`),
                    step('끝까지 정하면 몇 가지인가요?', '가지', total, `${all.join(' × ')} = ${fmt(total)}`),
                ], `하나만 늘어 ${n + 1}개가 되면 ${n + 1}배인 ${fmt(total * (n + 1))}가지입니다. O(n!) 은 O(2ⁿ) 보다도 빨리 커집니다.`)
            }
            const a = int(rng, 2, 6), b = int(rng, 2, 6), c = int(rng, 2, 9)
            return number(`운영체제 **${a}종**, 파이썬 버전 **${b}개**, DB **${c}종**에서 하나씩 골라 모든 조합을 시험합니다. 몇 번 돌려야 하나요?`, [
                step('운영체제와 파이썬 버전의 조합은 몇 가지인가요?', '가지', a * b, `${a} × ${b} = ${a * b}`),
                step('DB 까지 더하면 모두 몇 번인가요?', '번', a * b * c, `${a * b} × ${c} = ${a * b * c}`),
            ], `더하는 것이 아니라 곱합니다. 겹친 반복문 세 개가 ${a} × ${b} × ${c}번 도는 것과 같습니다.`)
        } },
    { key: 'crossover', title: '어디서부터 더 빠른가', tip: '두 방법의 식이 **같아지는 자리**를 찾습니다. n × n 과 100 × n 은 n = 100 에서 같고, 그보다 크면 100 × n 이 이깁니다. 준비가 필요한 방법은 준비 시간 ÷ 한 번에 아끼는 시간만큼 써야 본전입니다.',
        make: (rng) => {
            if (rng() < 0.5) {
                const c = pick(rng, [10, 20, 50, 100, 200]), k = pick(rng, [2, 5, 10, 50, 100]), n = c * k
                return number(`방법 A 는 정확히 **n × n번**, 방법 B 는 정확히 **${c} × n번** 연산합니다. n = **${fmt(n)}** 이면 A 는 B 의 몇 배를 연산하나요?`, [
                    step('A 는 몇 번 연산하나요?', '번', n * n, `${fmt(n)} × ${fmt(n)} = ${fmt(n * n)}`),
                    step('B 는 몇 번 연산하나요?', '번', c * n, `${c} × ${fmt(n)} = ${fmt(c * n)}`),
                    step('A 는 B 의 몇 배인가요?', '배', k, `${fmt(n * n)} ÷ ${fmt(c * n)} = ${k}`),
                ], `n = ${c} 일 때 둘이 같습니다. 그보다 작으면 O(n²) 인 A 가 오히려 적게 합니다. 복잡도는 n 이 충분히 클 때의 이야기입니다.`)
            }
            const b = int(rng, 1, 5), save = pick(rng, [5, 10, 20, 50]), k = pick(rng, [20, 40, 50, 100, 200, 300]), a = b + save, prep = save * k
            return number(`그냥 찾으면 한 번에 **${a}ms** 걸립니다. **${fmt(prep)}ms** 를 들여 인덱스를 한 번 만들어 두면 그 뒤로는 한 번에 **${b}ms** 입니다. 몇 번 찾으면 두 방법의 전체 시간이 같아지나요?`, [
                step('인덱스가 있으면 한 번에 몇 ms 를 아끼나요?', 'ms', save, `${a} - ${b} = ${save}`),
                step('만드는 데 든 시간을 몇 번이면 되찾나요?', '번', k, `${fmt(prep)} ÷ ${save} = ${k}`),
            ], `${k}번보다 적게 찾을 것이면 만들지 않는 편이 빠르고, 더 많이 찾을 것이면 만드는 편이 빠릅니다. 먼저 정렬해 두고 이진 탐색을 할지도 같은 셈으로 정합니다.`)
        } },
    { key: 'doubling', title: '배열을 늘리는 비용', tip: '꽉 찬 배열을 늘리면 들어 있던 것을 **모두 옮깁니다**. 두 배씩 늘리면 옮긴 수를 다 더해도 2n 보다 작아 하나 넣기가 평균 O(1) 입니다. 같은 칸수씩 늘리면 1 + 2 + 3 + … 꼴이라 O(n²) 입니다.',
        make: (rng) => {
            if (rng() < 0.5) {
                const e = int(rng, 3, 9), n = 2 ** e, moves = Array.from({ length: e }, (_, i) => 2 ** i)
                return number(`**1칸**짜리 빈 배열에 하나씩 넣습니다. 꽉 찬 배열에 또 넣을 때는 **두 배** 크기로 새로 만들어 들어 있던 것을 모두 옮깁니다. **${n}개**를 넣는 동안 옮긴 것은 모두 몇 개인가요?`, [
                    step('마지막으로 늘릴 때 몇 개를 옮기나요?', '개', n / 2, `${n}칸이 되기 전에는 ${n / 2}칸이 꽉 차 있어 ${n / 2}개`),
                    step('1개부터 두 배씩 옮긴 것을 모두 더하면 몇 개인가요?', '개', n - 1, `${moves.join(' + ')} = ${n - 1}`),
                ], `1 + 2 + 4 + … 는 늘 다음 수보다 1 작습니다. ${n}개를 넣는 데 옮기기가 ${n - 1}번이니 하나에 한 번이 안 됩니다. 파이썬의 \`append\` 가 평균 O(1) 인 까닭도 이렇게 **배수로** 늘리기 때문입니다.`)
            }
            const s = pick(rng, [10, 20, 100]), m = pick(rng, [4, 5, 6, 10, 11, 20, 21]), n = s * m, t = m * (m - 1) / 2
            return number(`**${s}칸**짜리 빈 배열에 하나씩 넣습니다. 꽉 찬 배열에 또 넣을 때는 **${s}칸 더 큰** 배열을 새로 만들어 들어 있던 것을 모두 옮깁니다. **${fmt(n)}개**를 넣는 동안 옮긴 것은 모두 몇 개인가요?`, [
                step('배열을 몇 번 늘리나요?', '번', m - 1, `${fmt(n)} ÷ ${s} - 1 = ${m - 1}`),
                step(`옮긴 것은 ${s}개, ${s * 2}개, … 로 늘어납니다. 1부터 ${m - 1} 까지 더하면 얼마인가요?`, '', t, `${m - 1} × ${m} ÷ 2 = ${t}`),
                step(`거기에 ${josa(String(s), '을/를')} 곱하면 모두 몇 개인가요?`, '개', s * t, `${t} × ${s} = ${fmt(s * t)}`),
            ], '넣는 개수가 두 배면 옮긴 수는 네 배쯤 됩니다. 그래서 같은 칸수씩 늘리면 O(n²) 이고, 두 배씩 늘리면 O(n) 입니다.')
        } },
    { key: 'btree', title: '인덱스는 몇 층일까', tip: '한 층 내려갈 때마다 가리킬 수 있는 행이 **갈래 수만큼 곱해집니다**. 100갈래면 2층에 1만, 3층에 100만, 4층에 1억입니다. 행이 몇 배로 늘어도 층은 거의 늘지 않습니다.',
        make: (rng) => {
            const [f, h] = pick(rng, [[100, 2], [100, 3], [100, 4], [200, 2], [200, 3], [500, 2], [500, 3], [1000, 2], [1000, 3]] as const), max = f ** h
            const rule = `인덱스의 한 페이지가 아래로 **${fmt(f)}갈래**로 나뉩니다. 맨 아래층에서는 한 갈래가 행 하나입니다.`
            if (rng() < 0.4) return number(`${rule} **${h}층**이면 행을 몇 개까지 담나요?`,
                Array.from({ length: h - 1 }, (_, i) => step(`${i + 2}층이면 몇 개인가요?`, '개', f ** (i + 2), `${fmt(f ** (i + 1))} × ${fmt(f)} = ${fmt(f ** (i + 2))}`)),
                `${big(max)} 개입니다. 한 행을 찾을 때 읽는 페이지는 층수인 ${h}개뿐입니다.`)
            const n = max / pick(rng, [1, 2, 4, 5]), low = f ** (h - 1)
            return number(`${rule} 행이 **${big(n)} 개**면 적어도 몇 층이 필요한가요?`, [
                step(`${h - 1}층이면 몇 개까지 담나요?`, '개', low, h === 2 ? `갈래마다 행 하나라 ${fmt(f)}개` : `${Array(h - 1).fill(fmt(f)).join(' × ')} = ${fmt(low)}`),
                step(`${josa(fmt(n), '은/는')} 그보다 많습니다. 한 층 더하면 몇 개까지 담나요?`, '개', max, `${fmt(low)} × ${fmt(f)} = ${fmt(max)}`),
                step('그러면 몇 층이 필요한가요?', '층', h, `${h - 1} + 1 = ${h}`),
            ], `절반씩 나누는 이진 탐색이라면 ${Math.ceil(Math.log2(n))}번 봐야 합니다. 갈래가 많을수록 log 의 밑이 커져 층이 낮아집니다.`)
        } },
]
