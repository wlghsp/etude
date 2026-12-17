# 명세 — 세트 574 tcpdump 출력 읽기

> 상태: 작성 (2026-11-20). 샌드박스 `linux`(비특권), 카테고리 `네트워크`, 단원 68, display_order 834. 선행: 565, 429. 근거: `docs/research/content_gap_2026-11-19/gap_network.md` 백로그 N11(tcpdump). 생성: `scripts/content-gen/new_sets/set574.py`. 캡처 도구·권한이 없어 tcpdump -nn 샘플 출력을 읽고, 캡처 명령을 파일에 적는다.
> 갱신: 샌드박스를 `linux-net` 으로 바꿔(2026-12-17) setup 이 만든 실제 캡처 파일을 읽고 6번에서 직접 캡처한다. 같은 단원 심화 840·841·843·1004 와 겹치지 않게 했다.

## 문제 구성

문제 내용·정답 확인은 세트 원본 `scripts/content-gen/new_sets/set574.py` 가 유일한 기준이다 (이 문서에는 표를 두지 않는다).

## 수용 조건

- [x] `verify:quests --set 574` 실습 통과 (정답 통과, 무행동 실패)
- [x] 형식 4종, 10문제
- [x] 힌트는 방향만, 현장 정보 없음
- [x] `check-content.sh` 통과 확인
