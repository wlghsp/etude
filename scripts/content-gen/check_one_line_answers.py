#!/usr/bin/env python3
"""한 줄 명령을 적는 실습 문제가 틀린 답을 통과시키는지 시험한다 (2026-11-22).

풀이 첫 줄이 `echo '명령' > /tmp/파일` 인 문제마다, 정답 줄을 주석 처리한 답과 단어 사이에서 두 줄로 쪼갠 답을 만들어
그 파일을 보는 체크를 etude-linux 컨테이너에서 돌린다. 이런 답이 모든 체크를 통과하면 체크가 줄을 가로질러 판정하는 것이다.
반대로 줄 끝 역슬래시로 이어 쓴 답(올바른 한 줄 명령)은 통과해야 한다.
사용: python3 scripts/content-gen/check_one_line_answers.py   (통과한 틀린 답이 있으면 목록을 보이고 종료 코드 1)
"""
import glob, importlib.util, os, re, shlex, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'new_sets'))
import review_fixes

script = ['#!/bin/sh']
n_q = 0
for f in sorted(glob.glob(os.path.join(HERE, 'new_sets', 'set*.py'))):
    n = os.path.basename(f)[3:-3]
    spec = importlib.util.spec_from_file_location(f'one{n}', f)
    m = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(m)
    except SystemExit:
        pass
    b = getattr(m, 'b', None)
    if b is None:
        continue
    review_fixes.apply(b)
    for q in b.Q:
        if q['kind'] != 'terminal':
            continue
        mm = re.search(r"""^echo (['"])(.*)\1 > (/tmp/[\w./-]+)\s*$""", q['sol'].split('\n')[0])
        if not mm:
            continue
        line, path = mm.group(2), mm.group(3)
        checks = [c for c in q['checks'] if path in c['cmd']]
        if not checks:
            continue
        n_q += 1
        cond = ' && '.join('( ' + c['cmd'] + ' )' for c in checks)
        words = line.split(' ')
        variants = [('주석 처리', '# ' + line)] + [(f'{k}단어 뒤에서 쪼갬', ' '.join(words[:k]) + '\n' + ' '.join(words[k:])) for k in range(1, len(words))]
        for name, content in variants:
            script.append(f"printf '%s\\n' {shlex.quote(content)} > {path}; if sh -c {shlex.quote(cond)} >/dev/null 2>&1; then echo {shlex.quote(f'세트 {n} 문제 {q[chr(110)]}: {name}')}; fi")
        # 줄 끝 역슬래시로 이어 쓴 답은 올바른 한 줄 명령이므로 통과해야 한다 (따옴표 안에서는 쪼개지 않는다)
        for k in range(1, len(words)):
            head = ' '.join(words[:k])
            if head.count("'") % 2 or head.count('"') % 2:
                continue
            content = head + ' \\\n  ' + ' '.join(words[k:])
            script.append(f"printf '%s\\n' {shlex.quote(content)} > {path}; if ! sh -c {shlex.quote(cond)} >/dev/null 2>&1; then echo {shlex.quote(f'거부된 정답 세트 {n} 문제 {q[chr(110)]}: {k}단어 뒤 줄 잇기')}; fi")
r = subprocess.run(['docker', 'run', '--rm', '-i', 'etude-linux', 'sh'], input='\n'.join(script) + '\n', text=True, capture_output=True)
bad = sorted(set(r.stdout.split('\n')) - {''})
wrong = [x for x in bad if not x.startswith('거부된 정답')]
rejected = [x for x in bad if x.startswith('거부된 정답')]
for line in wrong:
    print('통과한 틀린 답:', line)
for line in rejected:
    print(line)
print(f'한 줄 명령 문제 {n_q}개 점검: 통과한 틀린 답 {len(wrong)}개, 거부된 줄 잇기 정답 {len(rejected)}개')
sys.exit(1 if bad else 0)
