# 화면 풀이를 사람이 하는 순서로 따로 적는다 (docs/research/content_gap_2026-11-19/lessons.md "화면 풀이와 검증용 정답").
# 세트의 nt(...) 에 적은 정답은 값이 매번 바뀌는 실습도 자동으로 맞히는 검증용 스크립트라, 그대로 보이면 학습자가 따라 할 수 없다.
# plain(b, {문제 번호: 화면 풀이}) 는 원래 정답을 검증용(backend/verify)으로 남기고 화면 풀이만 바꾼다.
# 있는 파일을 고치는 단계는 ```edit <경로> 블록(' ' 그대로, '-' 지울 줄, '+' 넣을 줄)으로 적고, 그런 문제는 화면에 파일 편집기가 열린다 (docs/specs/spec_file_editor_quests.md).
# 파일 이름이 매번 바뀌는 문제는 편집기에 미리 열 수 없다. 번호를 vi 에 적으면 편집기 없이 풀이만 전후 줄로 보인다(학습자는 터미널의 vi 로 고친다).
# 마지막 고침 뒤의 명령은 편집기 아래 "실행" 버튼이 된다. 고치기 전에 누르면 되돌릴 수 없는 문제(한 번만 보내기 등)는 번호를 no_run 에 적어 버튼을 빼고 터미널에서 치게 한다.
# 화면 풀이에 매번 바뀌는 값이 나오면 예시 값을 쓰고, 첫 줄에 EX 를 붙여 내 화면의 값으로 바꿔 치라고 알린다.

import re

EX = '# 아래의 숫자와 이름은 예시다. 내 화면에 나온 값으로 바꿔서 친다\n'


def plain(b, sols, vi=(), no_run=()):
    for n, sol in sols.items():
        q = b.Q[n - 1]
        assert q['kind'] == 'terminal' and q['n'] == n, f'세트 {b.sid}: {n}번은 실습이 아니다'
        q['verify'] = q.get('verify', q['sol'])
        q['sol'] = sol
        files = list(dict.fromkeys(re.findall(r'(?m)^```edit (\S+)$', sol)))
        if files and n not in vi:
            tail = sol[sol.rindex('\n```') + 4:]
            runs = [] if n in no_run else [x for x in tail.split('\n') if x.strip() and x[0] != '#'][:5]
            q['editor'] = dict(kind='file', files=files, runs=runs)
