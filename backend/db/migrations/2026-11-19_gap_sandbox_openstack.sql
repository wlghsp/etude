-- OpenStack 실습용 샌드박스 타입 openstack. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 명세: docs/specs/spec_openstack_lab.md 4절
-- 이름: 세트 마이그레이션(2026-11-19_gap_setNNN.sql)이 이 행을 외래 키로 참조하므로 그보다 앞에 오게 지었다 (배포 전 2026-12-04_a_sandbox_openstack.sql 에서 바꿈. 이미 적용한 개발 DB 는 NOT EXISTS 가드로 다시 돌아도 같다).
-- 세션(프로젝트·사용자)과 자격 파일, 실습망·자원 상한은 앱의 handleOpenstackTerminal 이 정한다. 이 행은 이미지만 정한다.
INSERT INTO sandbox (type, image, binds, persistent, description)
SELECT 'openstack', 'etude-openstack-client', NULL, FALSE, 'OpenStack CLI 실습 환경. 학습자마다 자기 프로젝트 하나를 받아 openstack 명령으로 네트워크·서버·이미지를 다룬다. 서버는 가짜 드라이버라 실제로 부팅하지 않는다.'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM sandbox WHERE type = 'openstack');
