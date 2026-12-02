-- 네트워크 실전 실습용 샌드박스 타입 linux-net. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 명세: docs/specs/spec_linux_net_sandbox.md 세트 840~844(2026-11-19_gap_set84x.sql)보다 먼저 돌도록 이름을 앞에 둔다(외래 키).
-- 컨테이너 권한(NET_ADMIN)과 네트워크(none)는 앱의 netLabHost() 가 정한다. 이 행은 이미지만 정한다.
INSERT INTO sandbox (type, image, binds, persistent, description)
SELECT 'linux-net', 'etude-linux-net', NULL, FALSE, '네트워크 실전 실습 환경. NET_ADMIN 으로 iptables·nft·tc·ip route 를 직접 바꾼다. 네트워크는 없음(루프백만)이라 바깥과 다른 실습에 닿지 않는다.'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM sandbox WHERE type = 'linux-net');
