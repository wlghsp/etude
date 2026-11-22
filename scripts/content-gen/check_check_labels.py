#!/usr/bin/env python3
"""완료 조건 이름이 정답을 드러내는지 찾는다 (2026-11-22).

실습 문제의 체크 이름(label)은 채점하기 전부터 화면의 "완료 조건" 상자에 보인다(spec_grade_checks.md).
채점 명령이 결과를 정해진 값과 비교하는데(`"$(명령)" = 값`, awk `v==값`, `grep -q "^값$"`, `grep -qx 값`)
그 값이 과제 문장에는 없고 이름에만 있으면 풀지 않아도 답이 보인다. 그런 체크를 목록으로 보이고 종료 코드 1 로 끝난다.
사용: python3 scripts/content-gen/check_check_labels.py [세트번호 ...]   (없으면 new_sets 전체)
"""
import glob, importlib.util, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'new_sets'))
import review_fixes

# 과제가 요구하는 결과 상태(유지·목표 상태)를 확인하는 조건이라 이름에 값이 있어도 정답 누설이 아닌 것 (세트, 문제, 이름)
ALLOW = {
    ('507', 3, '데이터는 그대로 5행이다'), ('512', 5, 'PVC 가 Bound 다'), ('524', 11, 'readme.txt 는 그대로 644 이다'),
    ('543', 7, '폴더 모드가 2770 이다'),
    ('557', 7, '전역 값이 READ-COMMITTED 다'), ('561', 3, 'amount 가 bigint 다'), ('562', 2, 'IO 스레드가 Yes 다'),
    ('562', 2, 'SQL 스레드가 Yes 다'), ('563', 6, '비밀번호로 PONG 이다'), ('578', 3, '여전히 ext4 다'),
    ('589', 1, '개인키 권한이 600 이다'), ('557', 7, '새 접속의 값이 READ-COMMITTED 다'), ('577', 5, '삭제된 파일의 크기가 0 이다'),
    ('505', 3, 'id 77 을 찾는다'), ('542', 2, '파일 권한이 0440 이다'), ('542', 3, '파일 권한이 0440 이고 문법이 맞다'),
    ('542', 4, '파일 권한이 0440 이고 문법이 맞다'), ('544', 8, '최소 사용일은 그대로다 (0)'), ('576', 3, '502 개수가 맞다'), ('558', 4, '15 삽입 결과가 맞다'),
}
want = set(sys.argv[1:])
bad = []
for f in sorted(glob.glob(os.path.join(HERE, 'new_sets', 'set*.py'))):
    n = os.path.basename(f)[3:-3]
    if want and n not in want:
        continue
    spec = importlib.util.spec_from_file_location(f'chk{n}', f)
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
        for c in q['checks']:
            cmd = c['cmd']
            lits = (re.findall(r'\)" *= *"?([^" \]]+)"?', cmd)            # "$(명령)" = 값
                    + re.findall(r'v==([0-9.]+)', cmd)                     # awk 숫자 비교
                    + re.findall(r'grep -[a-zA-Z]*q[a-zA-Z]* +"\^?([^"$]+)\$?"', cmd)   # grep -q "^값$"
                    + re.findall(r'grep -[a-zA-Z]*x[a-zA-Z]* +"?([^" ]+)"?', cmd))         # grep -qx 값
            lits = [re.sub(r'\\(.)', r'\1', x) for x in lits]              # 정규식 이스케이프(\.)를 푼다
            lits = [x for x in lits if x and not x.startswith('$') and len(x) > 1 or x.isdigit()]
            lits = [x for x in lits if not re.search(r'(?<![0-9A-Za-z.])' + re.escape(x) + r'(?![0-9A-Za-z])', q['desc'])]  # 과제 문장이 요구하는 값은 이름에 있어도 된다 (짧은 숫자가 다른 숫자에 섞여 빠지지 않게 경계로 비교)
            if (n, q['n'], c['label']) in ALLOW:
                continue
            if any(x in c['label'] or x.rstrip('0').rstrip('.') in c['label'].split() for x in lits):
                bad.append(f"세트 {n} 문제 {q['n']}: '{c['label']}'")
for line in bad:
    print(line)
print(f'완료 조건 이름 점검: 정답을 드러내는 이름 {len(bad)}개')
sys.exit(1 if bad else 0)
