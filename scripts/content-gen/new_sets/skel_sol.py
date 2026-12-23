# 프로그램을 통째로 짜게 하던 실습을 "동작하는 뼈대에서 핵심 줄만 채우기" 로 바꾼다 (docs/specs/spec_file_editor_quests.md).
# skel(b, {문제 번호: dict(file=경로, code=완성된 파일, runs=[확인 명령], end='끝 설명')}) (end 가 없으면 원래 풀이의 끝 설명을 쓴다. also=[(경로, 코드)] 로 파일을 더 줄 수 있다. show=글 은 풀이에서 runs 대신 보일 확인 순서다. buttons=[명령] 은 편집기의 실행 버튼에 runs 대신 놓을 명령이다(runs 에 답을 뽑아 적는 명령이 있을 때). run=True 면 실행해서 결과 파일을 만들라는 말을 문제 글에 붙인다. mark='//' 나 '--' 는 셸 말고 다른 언어의 주석 기호다) — 뼈대·풀이·검증용 정답이 모두 code 하나에서 나온다.
#
# code 안에서 비울 곳은 이렇게 적는다 (들여쓰기는 자유, 표시 줄은 파일에 남지 않는다):
#   #[ 뼈대의 TODO 에 적을 할 일. 쓸 명령·함수 이름을 알려 준다
#   #> 풀이에 보일 이유 (없으면 할 일을 그대로 쓴다)
#   #| 채우기 전 임시 줄 (없으면 TODO 줄만 남는다)
#   정답 줄
#   #]
import re


def _parse(code, mark='#'):
    skel, full, holes, hole = [], [], [], None
    for line in code.strip('\n').split('\n'):
        t = line.strip()
        if t.startswith('#[ '):
            assert hole is None, line
            ind = line[:len(line) - len(line.lstrip())]
            hole = dict(todo=t[3:], why='', old=[f'{ind}{mark} TODO {len(holes) + 1}: {t[3:]}'], new=[], at=len(full), sk=len(skel))
        elif t.startswith('#> '):
            hole['why'] = (hole['why'] + ' ' + t[3:]).strip()
        elif t.startswith('#| '):
            hole['old'].append(ind + t[3:])
        elif t == '#]':
            skel += hole['old']; full += hole['new']; holes.append(hole); hole = None
        elif hole is not None:
            hole['new'].append(line)
        else:
            skel.append(line); full.append(line)
    assert hole is None and holes, '빈칸이 없다'
    return skel, full, holes


def _steps(path, full, holes):
    parts = []
    for h in holes:
        before = full[h['at'] - 1:h['at']] if h['at'] else []
        nxt = h['at'] + len(h['new'])
        after = [] if any(x['at'] == nxt for x in holes) else full[nxt:nxt + 1]  # 바로 다음이 또 빈칸이면 아직 채워지지 않은 줄이다
        parts.append('# ' + (h['why'] or h['todo']) + f'\n```edit {path}\n' + '\n'.join(
            [' ' + x for x in before] + ['-' + x for x in h['old']] + ['+' + x for x in h['new']] + [' ' + x for x in after]) + '\n```')
    return parts


def skel(b, items):
    for n, it in items.items():
        q = b.Q[n - 1]
        assert q['kind'] == 'terminal' and q['n'] == n, f'세트 {b.sid}: {n}번은 실습이 아니다'
        runs, parts, answer, todos = it.get('runs', []), [], '', []
        sources = [(it['file'], it['code']), *it.get('also', [])]
        # 준비가 exit 로 끝나면 그 뒤에 붙인 뼈대가 만들어지지 않는다. 실패했을 때만 끝나게 한다
        q['setup'] = re.sub(r'exit \$rc\s*$', '[ $rc -eq 0 ] || exit $rc', q['setup'])
        assert not re.search(r'(^|[;&|\n]) *exit\b[^\n;|]*\s*$', q['setup'].replace('|| exit $rc', '')), f'세트 {b.sid}: {n}번 준비가 exit 로 끝난다'
        for path, code in sources:
            sk, full, holes = _parse(code, it.get('mark', '#'))
            assert 'SKELETON' not in code
            folder = path.rsplit('/', 1)[0]
            q['setup'] = q['setup'].rstrip('\n') + f"\nmkdir -p {folder}; cat > {path} <<'SKELETON'\n" + '\n'.join(sk) + f'\nSKELETON\nchmod +x {path}'
            answer += f"cat > {path} <<'SKELETON'\n" + '\n'.join(full) + '\nSKELETON\n'
            parts += _steps(path, full, holes)
            todos.append(len(holes))
        for old, new in it.get('desc', []):
            assert old in q['desc'], (b.sid, n, old)
            q['desc'] = q['desc'].replace(old, new)
        count = {1: '한', 2: '두', 3: '세', 4: '네', 5: '다섯'}[sum(todos)]
        q['desc'] = q['desc'].rstrip('\n') + '\n\n' + '와 '.join(f'`{p}`' for p, _ in sources) + f' 에 뼈대가 있습니다. `TODO` 라고 적힌 {count} 곳만 채우면 됩니다.'
        if it.get('run'):  # 스크립트가 아니라 만들어진 파일을 채점하는 문제
            q['desc'] += f' 채운 뒤 `{runs[0]}` 로 실행해 결과 파일을 만드세요.'
        if it.get('hint'):
            q['hint'] = it['hint']
        tail = re.search(r'\n\n((?:#[^\n]*\n?)+)$', q['sol'])
        end = it.get('end', re.sub(r'(?m)^#+ ?', '', tail[1]) if tail else '')
        q['sol'] = '\n\n'.join(parts) + ('\n\n' + it.get('show', '\n'.join(runs)) if runs else '') + ('\n\n' + '\n'.join('# ' + x for x in end.strip().split('\n')) if end else '')
        q['verify'] = answer + '\n'.join(runs)
        q['editor'] = dict(kind='file', files=[p for p, _ in sources], runs=[r for r in it.get('buttons', runs) if '\n' not in r][:5])
