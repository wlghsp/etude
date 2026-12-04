import 'dotenv/config'
import { buildApp } from './app.js'
import { cleanupOrphanContainers, cleanupRunningContainers } from './plugins/docker.js'
import { cleanupOrphanVclusters, fillPool, stopPool } from './services/vcluster-pool.js'
import { cleanupOrphanQuestNamespaces } from './plugins/k8s-namespace.js'
import { assertPortFree } from './services/port-guard.js'
import { startAttachmentPurge } from './services/feedback-attachments.js'
import { scheduleXpFill } from './services/xp-backfill.js'
import { startOsSweep } from './services/openstack-session.js'

const PORT = 3001
const HOST = '0.0.0.0'

// 이미 실행 중인 backend가 있으면 아래 정리가 그 프로세스의 컨테이너·vcluster를 지우므로 먼저 확인한다.
try {
    await assertPortFree(PORT, HOST)
} catch (err) {
    console.error(`포트 ${PORT}이 이미 사용 중이라 기동을 중단합니다. 정리 작업은 실행하지 않았습니다.`, err)
    process.exit(1)
}

await cleanupOrphanContainers()
await cleanupOrphanQuestNamespaces()
// 고아 vcluster 정리는 서버를 열기 전에 끝낸다. pool 채우기는 오래 걸려(1~2분) 서버를 연 뒤 뒤에서 한다 (아래 listen 다음).
await cleanupOrphanVclusters()

const fastify = await buildApp({ logger: true })

let stopOsSweep: () => void = () => {}
fastify.addHook('onClose', async () => {
    stopOsSweep()
    await stopPool() // 뒤에서 도는 pool 채우기를 멈추고 만드는 중인 것을 잠깐 기다린다
    await cleanupRunningContainers()
    await cleanupOrphanVclusters() // pool + 배정 중이던 vcluster 모두 정리
})

const shutdown = async () => {
    await fastify.close()
    process.exit()
}
process.on('SIGTERM', shutdown)
process.on('SIGINT', shutdown)

await fastify.listen({ port: PORT, host: HOST })
// 배포 중 옛 백엔드가 남긴 빈 XP 저장값을 채운다. 실패하면 다시 시도한다 (docs/specs/spec_xp_rules_v2.md). 그동안은 읽을 때 같은 방법으로 계산하므로 서버를 연 뒤에 한다
void scheduleXpFill().catch((err) => console.error('[xp] 빈 XP 저장값 채우기 예약 실패:', err))
void fillPool().catch((err) => console.error('[vcluster] pool 채우기 실패. 요청 시 생성으로 대체됩니다:', err))
startAttachmentPurge(fastify.log)
// OpenStack 실습 세션 중 컨테이너가 없는 것을 기동 때 한 번, 그 뒤 10분마다 지운다. OpenStack 이 꺼져 있으면 경고만 남긴다 (docs/specs/spec_openstack_lab.md 4절)
stopOsSweep = startOsSweep()
