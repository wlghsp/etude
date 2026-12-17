// 샌드박스 컨테이너 자원 상한. 학습자 한 명의 폭주(포크 폭탄, 메모리 소진)가 서버 전체를 멈추지 못하게 한다.
// 서버는 4 vCPU / 23GB이고 DB, backend, k3d가 같은 호스트에서 돈다. 앱의 컨테이너 생성과 채점 검증 러너가 같은 값을 쓴다.
// 참고: 이 상한은 Privileged 컨테이너의 탈출을 막지 못한다 (그건 spec_privileged_sandbox_isolation.md의 별도 문제).

export type SandboxClass = 'default' | 'k8s' | 'dind' | 'systemd' | 'kafka' | 'nosql' | 'rabbitmq'

const MiB = 1024 ** 2

const LIMITS: Record<SandboxClass, { memoryMiB: number; cpus: number; pids: number }> = {
    default: { memoryMiB: 512, cpus: 1, pids: 512 },
    // kubectl과 helm. helm repo add bitnami(큰 차트 인덱스 파싱)가 512MiB에서 메모리 부족으로 죽는다 (검증 러너로 확인)
    k8s: { memoryMiB: 1024, cpus: 1, pids: 512 },
    // 중첩 도커: 이미지 pull, 빌드, 컨테이너 여러 개
    dind: { memoryMiB: 1536, cpus: 2, pids: 2048 },
    // systemd와 패키지 설치(dnf)
    systemd: { memoryMiB: 1024, cpus: 1, pids: 1024 },
    // Kafka 브로커 JVM(약 280MiB) 과 도구 JVM 이 함께 돈다. 도구를 몇 개 겹쳐 돌려도 남게 (docs/specs/spec_kafka_sandbox.md)
    kafka: { memoryMiB: 1024, cpus: 1, pids: 512 },
    // MongoDB 복제셋(mongod 3개)과 mongosh(Node), 또는 PostgreSQL+TimescaleDB 백그라운드 작업자 (docs/specs/spec_comm_nosql_sandbox.md)
    nosql: { memoryMiB: 1024, cpus: 1, pids: 1024 },
    // RabbitMQ 노드(Erlang VM, 빈 노드 약 140MiB, 메모리 알람 기준 약 307MB)와 rabbitmqctl·파이썬 클라이언트가 함께 돈다 (docs/specs/spec_rabbitmq_sandbox.md)
    rabbitmq: { memoryMiB: 1024, cpus: 1, pids: 512 },
}

export function sandboxLimits(kind: SandboxClass) {
    const l = LIMITS[kind]
    const Memory = l.memoryMiB * MiB
    // MemorySwap == Memory: 스왑을 쓰지 않는다
    return { Memory, MemorySwap: Memory, NanoCpus: l.cpus * 1e9, PidsLimit: l.pids }
}
