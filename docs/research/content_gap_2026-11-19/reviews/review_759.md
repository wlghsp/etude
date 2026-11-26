# 점검 기록 — 세트 759 (네트워크: ip·ss·tc 출력 읽기 실전)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: CHANGES_REQUIRED(차단 3) → 반영. 작성은 서브에이전트(Sonnet). 네트워크 공개 전 보강(2026-11-26), 단원 68(터미널 23/137) 짝 실습.
- 근거: 117·419·437·565~576·587~590·615~617 과 대조. 우선 사용 시간이 끝난 IPv4 주소, UP 인데 LOWER_UP 이 없는 인터페이스, 모든 주소로 열린 LISTEN 포트, 같은 서버 연결로 두 배가 되는 ss -s estab, 데이터를 읽지 않아 Recv-Q 가 쌓이는 클라이언트, 누계 재전송이 가장 많은 연결, u32 필터 16진 매치로 포트의 클래스 속도 찾기가 새롭다. 권한이 필요한 출력은 실행마다 값이 바뀌는 샘플로 읽는다.
- 차단: 759:2 샘플에 iproute2 가 내지 않는 형태(UP 없는 NO-CARRIER)와 틀린 풀이 주석, 759:1 의 "deprecated 주소는 새 연결에 안 쓰인다"는 IPv4 에서 사실과 다름(실측), 759:7 dport 필터가 늘 먼저 나와 마스크를 안 읽는 지름길이 통과.
- 권고: 759:8 은 437 빈칸·759:11 과 같은 netem 명령, 759:8 채점이 주석·handle 1: 변형을 거부, 759:6 retrans:X/Y 뜻을 가르치지 않음, 759:1 접두어 검사 느슨.
- 사실 확인(NET_ADMIN 컨테이너, iproute2 5.15): 관리자가 내린 장치는 <BROADCAST,MULTICAST,M-DOWN> state DOWN, 링크 없는 켜진 장치는 NO-CARRIER·UP·LOWERLAYERDOWN, deprecated IPv4 주소도 src 로 선택됨, u32 dport 는 0000ffff·sport 는 ffff0000 at 20, ip -j 지원.

## 반영 결과

- 759:2 링크 샘플을 실제 iproute2 형태로(관리자가 내린 장치는 M-DOWN·state DOWN, 링크 없는 켜진 장치는 NO-CARRIER·UP, vlan 은 LOWERLAYERDOWN) 고치고 풀이 주석 정정. 이제 NO-CARRIER 는 UP 과만 나와 grep NO-CARRIER 도 유효한 변형.
- 759:1 설명을 "갱신이 멈춘 신호, IPv6 는 출발 주소로 피하나 IPv4 는 그대로 쓰일 수 있음"으로 바꾸고 접두어까지 비교.
- 759:7 필터 pref 를 섞어 대상 포트의 sport 필터가 먼저 나오게 해 지름길 실패(3회), 정답 통과(3회).
- 759:8 을 "이미 붙은 netem 값을 change·replace 로 바꾸기"로 교체(add·이전 값 거부, 주석·handle 1: 허용), 759:6 힌트에 retrans 앞 숫자 뜻.
- 재점검은 생략하고 구현자가 재검증: 실습 8/8 통과 3회 연속(무행동 실패).
