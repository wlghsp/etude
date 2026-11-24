# 점검 기록 — 세트 663 (Git: 이력 다듬기 심화 손연습)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: PASS (권고 8). 작성·반영은 서브에이전트(Sonnet). 실습 부족 점검(2026-11-24) 3회차.
- 근거: 단원 49(8세트 중 실습 2). 476(GIT_SEQUENCE_EDITOR·--onto·autosquash·-x 기록)·368·491·627 과 겹치지 않게. 로컬 경로 서브모듈은 git 2.34 에서 막혀 setup 이 protocol.file.allow=always 를 건다.

## 반영 결과

- 663:8: 빈 커밋에 출처 줄만 손으로 쓴 답이 통과해 트리 비교(`git diff --quiet main~1 release`) 추가.
- 663:2: reset 후 손으로 다시 쓴 답이 통과해 실제 rebase 결과(두 브랜치의 줄)를 확인.
- 663:4: 올바른 변형(detached worktree + branch -f)을 막던 main reflog 조건 삭제.
- 663:11·3 힌트 줄임, 663:10 칩 길이 맞춤.
- 미반영(수용): 663:1 은 `git diff` 로도 풀 수 있어 range-diff 가 꼭 필요하지 않다.
- 재검증: 실습 8/8 통과(무행동 실패), 우회 2건 실패 확인.
