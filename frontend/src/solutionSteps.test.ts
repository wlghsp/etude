// 풀이를 따라 칠 단계로 나누는 규칙 테스트. node 내장 테스트 실행기로 돌린다:
//   backend/node_modules/.bin/tsx --tsconfig frontend/tsconfig.app.json --test frontend/src/solutionSteps.test.ts
import test from 'node:test'
import assert from 'node:assert/strict'
import { editInsertText, solutionSteps } from './solutionSteps.ts'

test('주석 줄은 바로 다음 명령의 설명이 되고, 명령은 한 줄씩 단계가 된다', () => {
    assert.deepEqual(solutionSteps('# 목록 보기\nls -l\n\n# 지우기\nrm a.txt'), [
        { note: '목록 보기', command: 'ls -l' },
        { note: '지우기', command: 'rm a.txt' },
    ])
})

test('여러 줄 주석은 합치고, 설명 없는 명령은 note 가 비어 있다', () => {
    assert.deepEqual(solutionSteps('# 첫째\n# 둘째\necho hi\necho bye'), [
        { note: '첫째 둘째', command: 'echo hi' },
        { note: '', command: 'echo bye' },
    ])
})

test('줄 끝 역슬래시로 이어진 명령은 한 단계다', () => {
    assert.deepEqual(solutionSteps('kubectl get pods \\\n  -o wide'), [{ note: '', command: 'kubectl get pods \\\n  -o wide' }])
})

test('heredoc 은 끝 표시 줄까지 한 단계다 (따옴표 형태)', () => {
    const sol = "# 적용\nkubectl apply -f - <<'EOF'\napiVersion: v1\n# 이건 YAML 주석\nkind: Pod\nEOF\necho done"
    assert.deepEqual(solutionSteps(sol), [
        { note: '적용', command: "kubectl apply -f - <<'EOF'\napiVersion: v1\n# 이건 YAML 주석\nkind: Pod\nEOF" },
        { note: '', command: 'echo done' },
    ])
})

test('명령 없이 끝나는 주석은 설명만 있는 단계로 남긴다', () => {
    assert.deepEqual(solutionSteps('echo a\n# 끝나면 채점하기를 누르세요'), [
        { note: '', command: 'echo a' },
        { note: '끝나면 채점하기를 누르세요', command: '' },
    ])
})

test('<<- 형태와, 역슬래시로 이어진 다음 줄에서 시작하는 heredoc 도 한 단계다', () => {
    const sol = "cat <<-END > /tmp/a\n\tline\n\tEND\nkubectl apply \\\n  -f - <<EOF\nkind: Pod\nEOF"
    assert.deepEqual(solutionSteps(sol).map((s) => s.command), [
        "cat <<-END > /tmp/a\n\tline\n\tEND",
        "kubectl apply \\\n  -f - <<EOF\nkind: Pod\nEOF",
    ])
})

test('여러 줄 while … done 과 if … fi 블록은 한 단계로 묶고, 한 줄짜리 블록은 그대로 한 단계다 (세트 769 4번 같은 풀이)', () => {
    const sol = 'cat /srv/lab/scan-report.txt\nwhile read p c; do\n  rpm -q --changelog "$p" | grep -qw "$c" || echo "$p $c"\ndone < /srv/lab/scan-report.txt > /tmp/q4.txt\nif [ -s /tmp/q4.txt ]; then\n  cat /tmp/q4.txt\nfi\nfor f in a b; do echo $f; done'
    assert.deepEqual(solutionSteps(sol).map((s) => s.command), [
        'cat /srv/lab/scan-report.txt',
        'while read p c; do\n  rpm -q --changelog "$p" | grep -qw "$c" || echo "$p $c"\ndone < /srv/lab/scan-report.txt > /tmp/q4.txt',
        'if [ -s /tmp/q4.txt ]; then\n  cat /tmp/q4.txt\nfi',
        'for f in a b; do echo $f; done',
    ])
})

test('<< heredoc 은 들여쓴 같은 글자를 끝 표시로 보지 않는다 (줄 전체가 같아야 끝)', () => {
    const sol = "cat <<EOF > /tmp/x\nline\n  EOF\nEOF\necho ok"
    assert.deepEqual(solutionSteps(sol).map((s) => s.command), ["cat <<EOF > /tmp/x\nline\n  EOF\nEOF", 'echo ok'])
})

test("여러 줄에 걸친 작은따옴표 인자(세트 735 2번의 kubectl patch)는 닫힐 때까지 한 단계다", () => {
    const sol = "kubectl patch deploy orders -n $NS --type=json -p '[\n  {\"op\":\"replace\"},\n  {\"op\":\"replace\"}]'\nkubectl rollout status deploy/orders -n $NS --timeout=90s"
    assert.deepEqual(solutionSteps(sol).map((s) => s.command), [
        "kubectl patch deploy orders -n $NS --type=json -p '[\n  {\"op\":\"replace\"},\n  {\"op\":\"replace\"}]'",
        'kubectl rollout status deploy/orders -n $NS --timeout=90s',
    ])
})

test("하이픈이 든 heredoc 끝 표시(<<'END-SQL')도 끝까지 한 단계다", () => {
    const sol = "mariadb <<'END-SQL'\nSELECT 1;\nEND-SQL\necho ok"
    assert.deepEqual(solutionSteps(sol).map((s) => s.command), ["mariadb <<'END-SQL'\nSELECT 1;\nEND-SQL", 'echo ok'])
})

test('```edit 블록은 고칠 파일과 전후 줄을 담은 한 단계고, 앞의 주석이 이유가 된다', () => {
    const steps = solutionSteps('# 3개까지 넣는다\n```edit /srv/lab/rag.py\n \n x = 1  # 주석\n-TOP_K = 1\n+if a:\n+    TOP_K = 3\n+\n```\npython3 /srv/lab/rag.py "a"\n\n# 정리')
    assert.deepEqual(steps[0], { note: '3개까지 넣는다', command: '', edit: { file: '/srv/lab/rag.py', lines: [
        { op: ' ', text: '' }, { op: ' ', text: 'x = 1  # 주석' }, { op: '-', text: 'TOP_K = 1' },
        { op: '+', text: 'if a:' }, { op: '+', text: '    TOP_K = 3' }, { op: '+', text: '' },
    ] } })
    assert.deepEqual(steps.slice(1), [{ note: '', command: 'python3 /srv/lab/rag.py "a"' }, { note: '정리', command: '' }])
    assert.equal(editInsertText(steps[0]!.edit!.lines), 'if a:\n    TOP_K = 3\n')
})
