# 점검 기록 — 세트 704 (Git: 이력 다듬기 심화 손연습 3)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: CHANGES_REQUIRED (차단 1, 권고 6). 작성·반영은 서브에이전트(Sonnet). 실습 부족 점검(2026-11-24) 7회차.
- 근거: 단원 49(10세트 중 실습 4) 짝 실습. 95·476·627·663·674 와 대조. worktree repair, push --recurse-submodules, submodule set-branch, filter-branch 로 파일·폴더 이력 정리, 깨진 중간 커밋 fixup, git cherry, absorbgitdirs 가 새롭다.

## 반영 결과

- 704:2(차단): 설명의 원격 경로가 setup 과 달라(/tmp/app.git) /srv/lab/app.git 으로 고침.
- 704:4·5·11: 권장 도구는 git filter-repo 지만 이 환경에 없어 filter-branch 로 연습한다고 명시, 시작 경고 10초 대기와 FILTER_BRANCH_SQUELCH_WARNING 안내, 순서 해설에 reflog expire·gc 추가.
- 704:6: rebase -i 가 vim 을 띄우며 GIT_SEQUENCE_EDITOR 로 sed 를 줘도 된다고 안내. 704:7 제목을 내용(cherry-pick 된 커밋)에 맞춤. 704:9 보기 길이·힌트 조정.
- 재검증: 실습 8/8 통과(무행동 실패).
