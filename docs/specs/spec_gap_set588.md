# 명세 — 세트 588 nftables·firewalld·conntrack 읽기

> 상태: 작성 (2026-11-20). 카테고리 `네트워크`, 단원 47, display_order 848. 선행: 404, 571. 근거: `docs/research/content_gap_2026-11-19/gap_network.md` 백로그 N15·N16. nft·firewall-cmd·conntrack 이 없어 샘플 출력을 읽고 명령을 파일에 적는다.
> 갱신: 샌드박스를 `linux-net` 으로 바꿔(2026-12-17) 1·2·4·6번은 실제 nft 규칙·conntrack 을 읽는다. firewalld 가 없어 3·5번만 샘플 출력을 읽는다. 같은 단원 심화 840·841·843·1004 와 겹치지 않게 했다.

## 문제 구성

문제 내용·정답 확인은 세트 원본 `scripts/content-gen/new_sets/set588.py` 가 유일한 기준이다 (이 문서에는 표를 두지 않는다).

## 수용 조건

- [x] 실습은 `verify:quests --set 588` 통과 (정답 통과, 무행동 실패)
- [x] 객관식 정답 길이 ÷ 오답 평균 ≤ 1.5 (스크립트로 계산)
- [x] 힌트는 방향만, 현장 정보 없음
- [x] `check-content.sh` 통과 확인
