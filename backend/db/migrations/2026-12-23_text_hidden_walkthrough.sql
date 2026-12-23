-- 세트 원본(.py)이 없는 옛 문항의 설명을 바로잡는다 (2026-12-23 점검). 정답 위치는 그대로다. 여러 번 실행해도 결과가 같다.
-- 84: Tq·Tt 는 HAProxy 1.x 의 이름이다. 지금 HTTP 로그의 칸(TR/Tw/Tc/Tr/Ta)과 1484 의 실제 로그에 맞춘다.
UPDATE quest SET
  description = 'HAProxy 로그의 타이밍 필드(`TR/Tw/Tc/Tr/Ta`)에서 **`Tw`(큐 대기 시간)가 길게** 나옵니다. 가장 가능성 높은 원인은 무엇일까요? (TR 요청 수신, Tw 큐 대기, Tc 서버 연결, Tr 서버 응답, Ta 요청 하나의 전체 시간입니다. 오래된 1.x 버전의 문서에는 TR 과 Ta 자리가 `Tq` 와 `Tt` 로 나옵니다. `maxconn` 은 서버가 동시에 받는 연결 수 상한입니다.)',
  explanation = '`Tw` 가 크면 서버가 이미 최대 연결로 차 있다는 신호라 `maxconn` 조정이나 서버 증설을 봅니다. 기다리는 시간의 상한은 `timeout queue` 이고, 넘기면 503 으로 답합니다.'
  WHERE quest_set_id = 84 AND title = '로그 타이밍으로 병목 찾기 (큐 대기)';
-- 70: Istio 를 처음 만나는 문항이라 무엇인지 한 줄로 먼저 알려 준다.
UPDATE quest SET
  description = 'Istio 는 쿠버네티스에서 서비스마다 작은 프록시(Envoy)를 붙여 트래픽 규칙을 한곳에서 정하는 **서비스 메시**입니다. 바깥에서 들어오는 문은 `Gateway`, 어느 서비스로 보낼지는 `VirtualService` 라는 설정으로 적습니다.\n\n외부 클라이언트의 HTTPS 요청이 서비스 Pod 에 도달하는 흐름을 **앞에서 뒤**로 놓으세요.'
  WHERE quest_set_id = 70 AND title = 'L4 로드밸런서 뒤의 Istio 게이트웨이 트래픽 흐름 놓기';
-- 76: 순차 재시작의 공식 절차는 none 이 아니라 primaries 다(새 인덱스의 primary 는 배치된다).
UPDATE quest SET
  choices = '["샤드 수를 0 으로 만든다", "`cluster.routing.allocation.enable` 을 `primaries` 로 두고 작업한 뒤 되돌린다", "인덱스를 모두 삭제한다", "마스터 노드를 영구 제거한다"]',
  explanation = '재시작 중 불필요한 샤드 이동(네트워크·I/O 부하)을 막기 위해 replica 할당을 잠시 멈춥니다. 공식 절차는 `primaries` 입니다. primary 는 배치되므로 작업 중에 새 인덱스가 만들어져도 쓸 수 있습니다. 노드가 돌아오면 반드시 되돌려야 하고(`null` 로 지우면 기본값 `all`), 되돌리지 않으면 이후 장애에도 replica 가 복구되지 않습니다.'
  WHERE quest_set_id = 76 AND title = '노드를 순차 재시작할 때 설정';
UPDATE quest SET
  title = '샤드 배치를 모두 멈추는 값',
  description = '`cluster.routing.allocation.enable` 은 어떤 샤드를 노드에 배치해도 되는지 정합니다. 기본값은 `all` 이고, 순차 재시작 때는 primary 만 배치하는 `primaries` 를 씁니다. **어떤 샤드도** 배치하지 않게 하는 값은 무엇일까요? 빈칸을 채우세요.',
  explanation = '`none` 은 primary 까지 배치하지 않습니다. 그동안 새 인덱스를 만들면 primary 가 배치되지 않아 쓸 수 없으므로, 노드를 하나씩 재시작할 때는 `primaries` 를 씁니다. 어느 쪽이든 작업이 끝나면 되돌립니다. 되돌리지 않으면 이후 장애에도 샤드가 복구되지 않습니다.'
  WHERE quest_set_id = 76 AND title IN ('재시작 전에 샤드 재배치 멈추기', '샤드 배치를 모두 멈추는 값');
