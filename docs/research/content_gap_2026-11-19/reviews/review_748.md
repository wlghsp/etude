# 점검 기록 — 세트 748 (도커: 볼륨·네트워크 실전)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: CHANGES_REQUIRED(차단 1) → 반영. 작성은 서브에이전트(Sonnet). 실습 부족 점검(2026-11-24) 15회차.
- 근거: 단원 34 짝 실습. 179·228·246·340·352·488·498·519·520·532·533·551·552·556 과 743~745 대조. 크기 제한 tmpfs 캐시 폴더, 같은 별칭 두 대로 번갈아 응답, 일반 네트워크를 --internal 로, local 드라이버로 호스트 폴더를 가리키는 볼륨, volume-subpath 로 하위 폴더만 공개, 파일 하나 바인드 마운트와 sed -i 의 inode 함정, enable_icc=false 가 새롭다.
- 차단: 748:5 볼륨 전체를 붙이고 컨테이너 안에서 blog 를 복사·shop 삭제하는 우회가 통과.
- 권고: 748:5·7 이름 확인이 grep -w 라 guest-net·sites-old 도 통과, 748:8 보기 길이, 748:5 옵션 이름 단서 부족, 운영 docker:dind 태그 미고정.
- 운영 확인: 운영 docker:dind 는 Docker 29.6.1 이라 volume-subpath(26+) 동작. 운영 백엔드에서 sysbox 런타임 설정은 찾지 못함(privileged 로 보이나 미확정).
- 사실 확인(docker 29.9.3): tmpfs 볼륨은 o=size 만 동작, 없는 폴더 bind 볼륨은 create 성공·run 실패, 짧은 -v 의 subpath 는 invalid mode, internal 네트워크는 바깥만 막음, 파일 하나 마운트는 sed -i 가 반영 안 됨.

## 반영 결과

- 748:5 볼륨의 blog/index.html·shop 파일이 그대로인지, 웹 루트 마운트의 VolumeOptions.Subpath 가 blog 인지 체크 추가. 우회는 실패, 정답은 통과.
- 748:5·7 이름 비교를 정확 비교로, 748:8 보기 길이 조정, 748:5 힌트에 subpath 와 문서 위치 안내.
- 재점검은 생략하고 구현자가 재검증: 실습 7/7 통과 3회 연속(무행동 실패). Docker Hub 429 때문에 로컬 미러로 검증.
