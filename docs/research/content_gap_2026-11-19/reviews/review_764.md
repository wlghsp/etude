# 점검 기록 — 세트 764 (k8s: 인그레스 HTTPS·스토리지·서비스 연결 손연습)

- 점검자: 독립 서브에이전트(Sonnet, 읽기 전용). 판정: CHANGES_REQUIRED(차단 1) → 반영. 작성은 서브에이전트(Sonnet). 17회차(우선순위 재정리 뒤 k8s 운영 보강). 단원 8 짝 실습.
- 근거: 13·25·489·494·496·512·630·682·714 와 대조. TLS Secret 과 Ingress tls, 인증서가 안 붙는 원인 두 겹, 없는 ingressClassName, ReadWriteOncePod 로 멈춘 롤링 업데이트, subPathExpr, 데이터가 든 기존 PVC 에 다시 붙이기, 127.0.0.1 에만 묶인 앱이 새롭다. 과제 4 는 496 과 고치는 손동작(Recreate)이 같으나 RWOP 진단이 새로워 수용.
- 운영 일치: 학습자 이미지(Dockerfile.k8s)에 helm·curl 이 있어 setup 이 학습자마다 전용 인증서를 만든다. 운영은 옵션 없는 k3d 클러스터라 traefik·local-path·단일 노드 k3d-etude-server-0 이 로컬과 같다. 호스트(shop-$NS.example.com)와 인증서가 네임스페이스마다 달라 학습자끼리 겹치지 않는다.
- 차단: 순서 문제에서 Secret 과 Ingress 의 선후가 고정되지 않음(선택형 해설과도 모순).
- 권고: 과제 1 Opaque Secret 거부가 설명에 없음, 체크 이름이 원인·해법을 드러냄, 힌트가 정답에 가까움, 선택형 정답 보기가 가장 김, 과제 1 정답 예시에 대기 없음.
- 사실 확인(k3d v1.35 실측): 다른 네임스페이스의 TLS Secret 은 쓰이지 않아 기본 인증서가 나감, 없는 클래스를 적은 Ingress 는 ADDRESS 가 비고 404, RWOP PVC 를 쓴 새 Pod 는 Pending.

## 반영 결과

- 순서 문제: 설명과 카드에 "tls 항목에 이미 만들어 둔 Secret 의 이름을 적은 Ingress"를 넣어 파일 확인 → Secret → Ingress → ADDRESS → curl 한 가지로 고정했다. 선택형 해설에서 "Secret 이 없어도 Ingress 는 만들어진다" 문장을 뺐다.
- 과제 1·2 설명에 TLS 형식(kubernetes.io/tls) Secret 을 명시하고 두 과제가 같은 기준으로 type 을 본다. 과제 1 은 모든 규칙의 호스트를 본다.
- 체크 이름에서 원인·해법을 드러내는 표현을 뺐고(7·4·3·2·5번), 선택형·과제 2·5 힌트를 kubectl explain·describe 를 가리키는 수준으로 줄였다.
- 선택형 보기 길이를 맞췄다(정답 37자, 나머지 36·38·40자). 과제 1 정답 예시에 curl 전 대기를 넣었다.
- 검증: verify 3회 연속 통과 7·실패 0, check_check_labels 0건.
