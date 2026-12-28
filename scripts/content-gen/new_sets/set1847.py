import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1847: 코딩 인터뷰 단원 225. 진짜 스레드를 띄워 채점한다. 맞는 코드는 늘 통과하고, 틀린 코드는 처음 코드의 버그가 반드시 드러나게 틀(Solution)이 때를 맞춘다. docs/specs/spec_coding_interview.md
b = SetBuilder(1847, '여러 스레드가 함께 쓰는 코드: 한 번만 가져오기, 기다리는 통, 깨끗하게 끝내기',
               '혼자 돌리면 맞는데 여럿이 부르면 틀리는 클래스 세 개를 고칩니다. 채점은 스레드를 정말로 여러 개 띄워 봅니다. 잠금을 어디부터 어디까지 쥐는지, 깨어난 뒤에 무엇을 다시 봐야 하는지, 어떻게 드러내는지 다룹니다.',
               'linux', '코딩 인터뷰', 225, 1056, '🧵',
               [{"title": "Python 문서: threading", "url": "https://docs.python.org/ko/3/library/threading.html"}], 1847)
b.use_case = '가끔만 나는 오류를 보고 어느 틈에서 생겼는지 짚고, 그 틈을 테스트로 늘 드러나게 만들 수 있어요.'

b.choice('잠금 안의 20ms',
         '요청을 처리하는 스레드가 8개입니다. 처리 한 번은 이렇게 생겼습니다. 다른 서버를 부르는 `ask` 가 20ms, 나머지는 거의 0ms 입니다.\n\n```\nwith lock:\n    price = ask(item)  # 20ms\n    total[item] += price\n```\n\n초마다 **많아야** 몇 건을 처리하나요?',
         '잠금을 쥔 스레드가 답을 기다리는 동안 나머지 일곱은 무엇을 하고 있나요?',
         ['400건', '50건', '8건', '160건'], 1,
         '한 번에 하나만 들어가니 1초 ÷ 20ms = **50건**입니다. 스레드가 8개든 80개든 같습니다. `ask` 를 잠금 밖으로 빼면 8개가 함께 기다려 400건이 됩니다. 잠금은 **함께 쓰는 값을 만지는 동안만** 쥡니다. 면접에서 잠금을 쓴 코드를 보여 주면 "잠금 안에 기다리는 일이 있나" 부터 훑으세요.')

jfn(b, 'fetch_once', '같은 것은 한 번만, 다른 것은 함께', 'keys',
    r'''
`Cache` 는 값을 가져오는 느린 함수 `fetch(key)` 의 결과를 적어 둡니다. 여러 스레드가 함께 `get` 을 부르면 같은 것을 **두 번 가져옵니다.** 고치세요.

- 같은 `key` 를 여럿이 동시에 찾으면 `fetch` 는 **한 번만** 부르고, 모두 그 값을 받습니다.
- 서로 다른 `key` 는 서로 기다리지 않고 **함께** 가져옵니다.

`Solution` 은 `keys` 마다 스레드를 하나씩 띄워 동시에 `get` 을 부르고, `[fetch 를 부른 횟수, 동시에 돌던 fetch 의 최대 수]` 를 반환합니다. 1.5초 안에 값을 받지 못한 스레드가 있으면 그렇다고 적습니다. 그대로 두세요.
''', r'''
1 ≤ `keys` 의 길이 ≤ 12
`fetch` 는 실패하지 않음
''',
    [(['a', 'a', 'b', 'c'],), (['x', 'x', 'x'],)],
    ['a 는 둘이 찾아도 한 번만 가져옵니다. a, b, c 는 서로 기다리지 않으니 셋이 함께 돕니다.',
     '셋이 같은 것을 찾습니다. 한 번 가져와 셋이 나눠 씁니다.'],
    '잠금 하나로 `get` 전체를 감싸면 첫 번째 조건은 되지만 두 번째가 안 됩니다. 기다려야 하는 것은 같은 `key` 를 찾는 스레드끼리입니다. 잠금이 몇 개 있어야 할까요? 그 잠금을 꺼내는 순간은 누가 지켜 주나요?',
    r'''
import threading, time


class Cache:
    def __init__(self, fetch):
        self.fetch = fetch
        self.values = {}
        self.guard = threading.Lock()     # locks 를 지키는 잠금. 아주 잠깐만 쥔다
        self.locks = {}                   # key -> 그 key 만의 잠금

    def get(self, key):
        with self.guard:
            lock = self.locks.setdefault(key, threading.Lock())
        with lock:
            if key not in self.values:    # 기다리는 동안 앞사람이 채웠을 수 있다
                self.values[key] = self.fetch(key)
            return self.values[key]


def solution(keys):
    calls, inside, most = [], [0], [0]
    lock, full, start = threading.Lock(), threading.Event(), threading.Barrier(len(keys))

    def fetch(key):                       # 느린 가져오기. 서로 다른 key 가 모두 들어올 때까지(많아야 0.4초) 기다린다
        with lock:
            calls.append(key)
            inside[0] += 1
            most[0] = max(most[0], inside[0])
            if len(set(calls)) == len(set(keys)):
                full.set()
        full.wait(0.4)
        time.sleep(0.05)
        with lock:
            inside[0] -= 1
        return key * 2

    cache, got = Cache(fetch), []

    def work(key):
        start.wait()
        got.append(cache.get(key) == key * 2)

    threads = [threading.Thread(target=work, args=(key,), daemon=True) for key in keys]
    # 이제부터 잠금 만들기가 느리다. 만드는 틈의 실수도 드러난다
    make, remake = threading.Lock, threading.RLock
    threading.Lock = lambda: (time.sleep(0.01), make())[1]
    threading.RLock = lambda: (time.sleep(0.01), remake())[1]
    for t in threads:
        t.start()
    for t in threads:
        t.join(1.5)
    threading.Lock, threading.RLock = make, remake
    return [len(calls), most[0]] if got == [True] * len(keys) else ['받지 못한 스레드가 있다']
''', r'''
인터뷰에서라면
- 보고 나서 쓰는 사이의 틈을 먼저 짚는다: 둘 다 "없네" 를 보고 둘 다 가져온다. 딕셔너리가 스레드에 안전한지와는 상관없는 문제다
- 첫 답은 잠금 하나로 get 전체를 감싸기다. 맞지만 모든 key 가 한 줄로 선다. 이것을 말한 뒤에 key 마다 잠금을 둔다
- 잠금을 얻은 뒤 값이 있는지 다시 보는 줄이 핵심이다. 기다린 까닭이 바로 앞사람이 채우는 중이었기 때문이다
- 이어질 질문: "fetch 가 실패하면요?" 이 코드는 다음 사람이 다시 가져온다. 기다리던 백 명이 차례로 실패를 겪는 것이 괜찮은지 되묻는다
- 이어질 질문: "key 가 끝없이 늘면요?" locks 도 values 도 함께 는다. 버리는 규칙이 필요하다
''',
    r'''
def args(r): return [(['a'],), (['a', 'b'],), (list('aabbcc'),), (list('zzzzzzzz'),), ([r.choice('abcde') for _ in range(12)],)]
''', r'''
def slow(keys): return [len(set(keys)), len(set(keys))]
''', start=r'''
import threading, time


class Cache:
    def __init__(self, fetch):
        self.fetch = fetch
        self.values = {}

    def get(self, key):
        if key not in self.values:
            self.values[key] = self.fetch(key)
        return self.values[key]


def solution(keys):
    calls, inside, most = [], [0], [0]
    lock, full, start = threading.Lock(), threading.Event(), threading.Barrier(len(keys))

    def fetch(key):                       # 느린 가져오기. 서로 다른 key 가 모두 들어올 때까지(많아야 0.4초) 기다린다
        with lock:
            calls.append(key)
            inside[0] += 1
            most[0] = max(most[0], inside[0])
            if len(set(calls)) == len(set(keys)):
                full.set()
        full.wait(0.4)
        time.sleep(0.05)
        with lock:
            inside[0] -= 1
        return key * 2

    cache, got = Cache(fetch), []

    def work(key):
        start.wait()
        got.append(cache.get(key) == key * 2)

    threads = [threading.Thread(target=work, args=(key,), daemon=True) for key in keys]
    # 이제부터 잠금 만들기가 느리다. 만드는 틈의 실수도 드러난다
    make, remake = threading.Lock, threading.RLock
    threading.Lock = lambda: (time.sleep(0.01), make())[1]
    threading.RLock = lambda: (time.sleep(0.01), remake())[1]
    for t in threads:
        t.start()
    for t in threads:
        t.join(1.5)
    threading.Lock, threading.RLock = make, remake
    return [len(calls), most[0]] if got == [True] * len(keys) else ['받지 못한 스레드가 있다']
''', buggy=True)

b.choice('더하는 쪽만 잠갔다',
         '두 지갑 사이에 돈을 옮기는 코드는 잠갔습니다. 합계를 보는 코드는 "읽기만 하니까" 잠그지 않았습니다.\n\n```\ndef move(n):\n    with lock:\n        a.money -= n\n        b.money += n\n\ndef total():\n    return a.money + b.money\n```\n\n두 지갑의 합은 늘 10만 원입니다. 1만 원을 옮기는 동안 `total` 은 무엇을 돌려줄 수 있나요?',
         '`total` 이 `a` 를 읽은 순간과 `b` 를 읽은 순간 사이에 `move` 가 통째로 끝날 수도 있습니다.',
         ['늘 10만 원', '10만 원 아니면 9만 원', '10만 원 아니면 11만 원', '9만, 10만, 11만 원'], 3,
         '빼고 더하는 사이에 읽으면 **9만**, `a` 를 읽은 뒤 `move` 가 통째로 끝나고 `b` 를 읽으면 옮긴 돈을 두 번 세어 **11만** 입니다. 9만만 떠올리기 쉽습니다. 잠금은 쓰는 쪽끼리의 약속이 아니라 **그 값들을 만지는 모두의 약속**입니다. 여러 값이 함께 맞아야 뜻이 있다면 읽는 쪽도 같은 잠금을 쥡니다.')

BOX = r'''
import threading, time


class Shelf:
    # size 개까지만 놓을 수 있는 선반. 넘치게 놓거나 빈 선반에서 꺼내면 오류를 낸다
    def __init__(self, size):
        self.size, self.things = size, []

    def full(self):
        return len(self.things) >= self.size

    def empty(self):
        return not self.things

    def place(self, x):
        if self.full():
            raise RuntimeError('넘침')
        self.things.append(x)

    def pick(self):
        if self.empty():
            raise RuntimeError('비었음')
        return self.things.pop(0)


class Box:
    def __init__(self, size):
        self.shelf = Shelf(size)
        self.cond = threading.Condition()

    def put(self, x):
        with self.cond:
            %s self.shelf.full():
                self.cond.wait()
            self.shelf.place(x)
            self.cond.notify_all()

    def take(self):
        with self.cond:
            %s self.shelf.empty():
                self.cond.wait()
            x = self.shelf.pick()
            self.cond.notify_all()
            return x


def solution(size, givers, takers):
    box, got, bad = Box(size), [], []

    def give(xs):
        try:
            for x in xs:
                box.put(x)
        except RuntimeError as e:
            bad.append(str(e))

    def take(n):
        try:
            for _ in range(n):
                got.append(box.take())
        except RuntimeError as e:
            bad.append(str(e))

    first = [threading.Thread(target=take, args=(n,), daemon=True) for n in takers]
    then = [threading.Thread(target=give, args=(xs,), daemon=True) for xs in givers]
    for t in first:
        t.start()
    time.sleep(0.05)                      # 꺼내는 쪽이 모두 기다리게 한 뒤에 넣기 시작한다
    for t in then:
        t.start()
    end = time.monotonic() + 1
    for t in first + then:
        t.join(max(0, end - time.monotonic()))
    if bad:
        return ['오류: ' + bad[0]]
    if any(t.is_alive() for t in first + then):
        return ['멈춤']
    return sorted(got)
'''
jfn(b, 'waiting_box', '깨어났는데 내 것이 없다', 'size, givers, takers',
    r'''
`Box` 는 `size` 개까지 담는 통입니다. `put` 은 꽉 차 있으면 자리가 날 때까지, `take` 는 비어 있으면 물건이 올 때까지 기다립니다. 한 스레드가 넣고 한 스레드가 꺼낼 때는 잘 됩니다. 여럿이 꺼내면 **빈 선반에서 꺼내려다** 죽습니다. `Box` 를 고치세요.

`Solution` 은 `takers` 의 수만큼 꺼내는 스레드를 띄워 저마다 적힌 개수를 꺼내게 하고, 모두 기다리게 만든 뒤 `givers` 의 목록마다 넣는 스레드를 띄웁니다. 꺼낸 것을 모두 모아 작은 것부터 반환합니다. 도중에 죽거나 1초 안에 끝나지 않으면 그렇다고 적습니다. `Shelf` 와 `Solution` 은 그대로 두세요.
''', r'''
1 ≤ `size` ≤ 10, 1 ≤ 넣는 스레드, 꺼내는 스레드 ≤ 10
넣는 것의 수 = 꺼내는 수의 합 ≤ 300
''',
    [(1, [[5]], [1]), (2, [[1], [2]], [1, 1]), (1, [[3, 1, 2]], [1, 1, 1])],
    ['하나씩일 때는 처음 코드도 맞습니다.',
     '꺼내는 둘이 기다리는데 하나가 들어오면 둘 다 깨어납니다. 먼저 간 쪽이 가져가고, 늦은 쪽은 다시 기다려야 합니다.',
     '한 자리뿐인 통을 셋이 나눠 씁니다.'],
    '깨어난 스레드가 잠금을 다시 얻기까지 그사이 다른 스레드가 먼저 다녀갈 수 있습니다. 깨어난 뒤에 처음의 조건을 **다시** 보게 하려면 어느 낱말 하나를 바꾸면 될까요?',
    BOX % ('while', 'while'), r'''
인터뷰에서라면
- if 를 while 로 바꾸는 두 낱말이다. 깨우는 신호는 "네 차례다" 가 아니라 "무언가 바뀌었으니 다시 봐라" 다
- 조건 변수의 wait 는 늘 while 안에 둔다. 깨어난 때와 잠금을 다시 얻은 때 사이에 누가 다녀갔을지 모른다
- notify_all 을 notify 로 줄이면 어떨까? 넣는 쪽과 꺼내는 쪽이 한 줄에서 기다리니, 물건이 왔는데 꺼내는 쪽 대신 다른 넣는 쪽이 깨어나 모두 잠들 수 있다. 줄이려면 "비지 않았음" 과 "차지 않았음" 두 조건으로 나눈다
- 실무에서는 queue.Queue(size) 를 쓴다. 그렇게 말한 뒤 속을 만들어 보인다
''',
    r'''
def mk(r, size, g, t, n):
    xs = list(range(1, n + 1)); r.shuffle(xs)
    gs = [xs[i::g] for i in range(g)]; ts = [len(xs[i::t]) for i in range(t)]
    return (size, gs, ts)
def args(r): return [(1, [[1], [2], [3], [4]], [1, 1, 1, 1]), (3, [[9]], [1]), mk(r, 1, 3, 6, 60), mk(r, 2, 8, 2, 100), mk(r, 5, 4, 10, 200)]
''', r'''
def slow(size, givers, takers): return sorted(x for g in givers for x in g)
''', start=BOX % ('if', 'if'), buggy=True)

POOL = r'''
import threading, time


class Workers:
    def __init__(self, count, run):
        self.run = run
        self.jobs = deque()
        self.closed = False
        self.cond = threading.Condition()
        self.threads = [threading.Thread(target=self.loop, daemon=True) for _ in range(count)]
        for t in self.threads:
            t.start()

    def submit(self, job):
        with self.cond:
            self.jobs.append(job)
            self.cond.notify()

    def loop(self):
        while True:
%s
            self.run(job)                 # 일은 잠금 밖에서 한다

    def close(self):
%s


def solution(count, jobs):
    done = []

    def run(job):
        time.sleep(0.002)
        done.append(job * 10)

    workers = Workers(count, run)
    time.sleep(0.02)
    for job in jobs:
        workers.submit(job)
    workers.close()
    end = time.monotonic() + 0.8
    for t in workers.threads:
        t.join(max(0, end - time.monotonic()))
    left = sum(t.is_alive() for t in workers.threads)
    return [sorted(done), left]
'''
jfn(b, 'close_workers', '일을 다 하고 퇴근하기', 'count, jobs',
    r'''
`Workers` 는 스레드 `count` 개가 쌓인 일을 나눠 합니다. 일은 잘 하는데 `close` 를 불러도 **아무도 퇴근하지 않아** 프로그램이 끝나지 않습니다. `loop` 와 `close` 를 고쳐 이렇게 되게 하세요.

- `close` 를 부르기 전에 맡긴 일은 **하나도 버리지 않고** 모두 합니다.
- 일이 다 끝나면 스레드가 **모두** 끝납니다. 할 일이 없어 자고 있던 스레드도 끝나야 합니다.

`Solution` 은 `jobs` 를 맡긴 뒤 바로 `close` 를 부르고, `[한 일의 결과를 작은 것부터, 0.8초 뒤에도 남아 있는 스레드의 수]` 를 반환합니다. 그대로 두세요.
''', r'''
1 ≤ `count` ≤ 8, 0 ≤ `jobs` 의 길이 ≤ 100
`close` 뒤에 `submit` 을 부르는 일은 없음
''',
    [(2, [1, 2, 3]), (4, [])],
    ['셋을 모두 한 뒤 둘 다 퇴근해 남은 스레드가 0 입니다.',
     '맡은 일이 없어 넷 다 자고 있습니다. 그래도 닫으면 모두 깨어나 끝나야 합니다.'],
    '스레드가 끝나도 되는 때는 "닫혔다" 가 아니라 "닫혔고 **남은 일도 없다**" 입니다. 그리고 자고 있는 스레드는 `closed` 가 바뀐 것을 모릅니다. 누가 알려 주어야 할까요? 몇 명에게요?',
    POOL % (r'''            with self.cond:
                while not self.jobs and not self.closed:
                    self.cond.wait()
                if not self.jobs:         # 닫혔고 남은 일도 없다
                    return
                job = self.jobs.popleft()''', r'''        with self.cond:
            self.closed = True
            self.cond.notify_all()        # 자고 있는 모두에게 다시 보라고 알린다'''), r'''
인터뷰에서라면
- 끝내는 방법을 묻는 질문은 셋을 본다: 맡은 일을 버리지 않나, 자고 있는 스레드도 끝나나, 일하는 중인 스레드를 억지로 끊지 않나
- closed 를 보자마자 return 하면 쌓인 일이 버려진다. 일이 남았는지를 먼저 본다
- notify() 는 한 명만 깨운다. 넷이 자고 있으면 셋이 남는다
- 다른 방법: "그만" 이라는 특별한 일을 스레드 수만큼 넣는다. 짧지만 스레드 수를 정확히 알아야 한다
- 이어질 질문: "서버를 내릴 때 30초 안에 안 끝나면요?" 기다릴 시간을 정하고, 남은 일은 어딘가에 적어 두어 다음에 이어 한다. 배포할 때 서버가 요청을 마저 처리하고 내려가는 것이 바로 이 일이다
''',
    r'''
def args(r): return [(1, []), (8, []), (1, [5, 4, 3]), (8, [1]), (3, list(range(100))), (8, [r.randint(1, 99) for _ in range(40)])]
''', r'''
def slow(count, jobs): return [sorted(j * 10 for j in jobs), 0]
''', start=POOL % (r'''            with self.cond:
                while not self.jobs:
                    self.cond.wait()
                job = self.jobs.popleft()''', '''        self.closed = True'''), buggy=True)

b.choice('천 번 돌려도 안 나오는 버그',
         '이 세트의 첫 실습처럼, 둘이 함께 "없네" 를 보고 둘 다 가져오는 버그가 있습니다. 동료가 스레드 두 개로 천 번 돌려 봤는데 한 번도 안 나왔다고 합니다. 고친 것이 맞는지 **늘** 알려 주는 테스트는 어떻게 만들까요?',
         '버그가 나오는 순서는 하나뿐입니다. 둘 다 "없네" 를 본 다음에 가져오기가 끝나야 합니다. 그 순서를 운에 맡기지 않으려면요?',
         ['스레드를 200개로 늘리고 하룻밤 내내 돌린다', '스레드를 시작하는 사이에 `sleep` 을 조금씩 넣는다', '가짜 `fetch` 가 둘째를 기다리다 1초 뒤에야 돌아온다', '`get` 앞뒤에 기록을 남겨 운영에서 겹친 적이 있나 본다'], 2,
         '먼저 들어온 가져오기를 둘째가 들어올 때까지, 안 오면 1초까지 붙잡아 두면 버그가 있는 코드는 **반드시** 둘 다 안으로 들어오고, 맞는 코드는 하나만 들어왔다가 1초 뒤 끝납니다. 첫 실습의 `fetch` 도 바로 돌아오지 않고 머물러 겹칠 틈을 벌려 둡니다. 많이 돌리는 것은 확률을 올릴 뿐이고, 시작 사이의 `sleep` 은 오히려 둘을 떼어 놓아 버그를 숨깁니다. "운이 나쁠 때만" 나는 버그를 말할 때, **운을 없애는 방법**까지 말하면 면접관의 다음 질문이 달라집니다.')

if __name__ == '__main__':
    preview(b)
