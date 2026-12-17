# 명세 — 세트 571 iptables 규칙 읽고 쓰기

> 상태: 작성 (2026-11-20). 샌드박스 `linux`(비특권), 카테고리 `네트워크`, 단원 47, display_order 831. 선행: 404. 근거: `docs/research/content_gap_2026-11-19/gap_network.md` 백로그 N8(iptables 규칙). 생성: `scripts/content-gen/new_sets/set571.py`. 샌드박스에 iptables·NET_ADMIN 이 없어 -S, -L -n -v 샘플 출력을 읽고, 넣을 명령을 파일에 적는다.
> 갱신: 샌드박스를 `linux-net` 으로 바꿔(2026-12-17) 7문제 모두 실제 iptables 규칙·카운터를 읽고, 7번은 허용 규칙을 직접 넣는다. 같은 단원 심화 840·841·843·1004 와 겹치지 않게 했다.

## 문제 구성

문제 내용·정답 확인은 세트 원본 `scripts/content-gen/new_sets/set571.py` 가 유일한 기준이다 (이 문서에는 표를 두지 않는다).

## 수용 조건

- [x] `verify:quests --set 571` 실습 통과 (정답 통과, 무행동 실패)
- [x] 형식 4종, 10문제
- [x] 힌트는 방향만, 현장 정보 없음
- [x] `check-content.sh` 통과 확인
