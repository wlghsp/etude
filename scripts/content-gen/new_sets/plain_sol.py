# 화면 풀이를 사람이 하는 순서로 따로 적는다 (docs/research/content_gap_2026-11-19/lessons.md "화면 풀이와 검증용 정답").
# 세트의 nt(...) 에 적은 정답은 값이 매번 바뀌는 실습도 자동으로 맞히는 검증용 스크립트라, 그대로 보이면 학습자가 따라 할 수 없다.
# plain(b, {문제 번호: 화면 풀이}) 는 원래 정답을 검증용(backend/verify)으로 남기고 화면 풀이만 바꾼다.
# 화면 풀이에 매번 바뀌는 값이 나오면 예시 값을 쓰고, 첫 줄에 EX 를 붙여 내 화면의 값으로 바꿔 치라고 알린다.

EX = '# 아래의 숫자와 이름은 예시다. 내 화면에 나온 값으로 바꿔서 친다\n'


def plain(b, sols):
    for n, sol in sols.items():
        q = b.Q[n - 1]
        assert q['kind'] == 'terminal' and q['n'] == n, f'세트 {b.sid}: {n}번은 실습이 아니다'
        q['verify'] = q.get('verify', q['sol'])
        q['sol'] = sol
