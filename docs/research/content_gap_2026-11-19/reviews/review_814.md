독립 리뷰(Sonnet, 읽기 전용) 판정: PASS

차단: 없음.

권고: 814:3 required 를 preferred 로 낮추고 maxUnavailable 을 올리는 흔한 경로에서 새 Pod 가 5분 넘게 Pending(지우면 바로 뜸, 안내 없음), 814:4·6·7 풀이 끝의 로그 확인이 옛 Pod 의 오류를 보여 줄 수 있음, 814:1 setup 이 여러 개 동시에 돌 때 80~90초.

참고: 7개 풀이 모두 통과·무행동 실패, 치트(814:2 Pod 미삭제, 814:3 옛 Pod 삭제·scale, 814:4 optional 유지, 814:5 undo 만, 814:6 손 patch·해시 끄기, 814:7 ConfigMap 재생성) 모두 실패, 정상 변형 통과, kustomize 동작 확인, 기존 실습과 원인·해결 겹침 없음.

## 반영 결과
- 권고: 814:3 힌트와 풀이에 고친 뒤에도 Pending 이면 그 Pod 를 지우라는 안내, 814:4·6·7 은 rollout status 뒤에 로그를 보고 옛 Pod 는 곧 사라진다는 주석, 814:1 setup 의 대기 폴링 간격을 늘림(앱은 setup 에 제한 시간이 없어 느려도 실패하지 않음).
- 검증: verify 3회 연속 통과 7, 실패 0.
