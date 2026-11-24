import { describe, it, expect, vi } from 'vitest'
import { createSessionAccess, destroySessionAccess, LEARNER_CLUSTER_ROLE, type Kubectl } from './k8s-session.js'

const NS = 'quest-abcdef12'
const API = 'https://k3d-etude-server-0:6443'

// kubectl 호출을 기록하고, 명령별로 응답을 정해 둔 가짜. 응답이 없으면 빈 문자열.
function fakeKubectl(responses: Record<string, string | Error> = {}) {
    const calls: string[][] = []
    const inputs: Array<{ args: string[]; input: string }> = []
    const kubectl: Kubectl = async (args, input) => {
        calls.push(args)
        if (input !== undefined) inputs.push({ args, input })
        const key = args.slice(0, 2).join(' ')
        const r = responses[key]
        if (r instanceof Error) throw r
        return r ?? ''
    }
    return { kubectl, calls, inputs }
}

const defaults = { 'create token': 'TOKEN-123\n', 'config view': 'Q0EtREFUQQ==' }

describe('createSessionAccess', () => {
    it('네임스페이스를 만들고 etude=session, Pod Security baseline 강제 라벨을 붙인다', async () => {
        const { kubectl, calls } = fakeKubectl(defaults)

        await createSessionAccess(NS, { kubectl, apiServer: API })

        expect(calls).toContainEqual(['create', 'namespace', NS])
        expect(calls).toContainEqual(['label', 'namespace', NS, 'etude=session', 'pod-security.kubernetes.io/enforce=baseline', '--overwrite'])
    })

    it('ServiceAccount와, 네임스페이스에 한정된 edit RoleBinding을 만든다 (ClusterRoleBinding으로 edit를 주지 않는다)', async () => {
        const { kubectl, calls } = fakeKubectl(defaults)

        await createSessionAccess(NS, { kubectl, apiServer: API })

        expect(calls).toContainEqual(['create', 'serviceaccount', 'learner', '-n', NS])
        expect(calls).toContainEqual(['create', 'rolebinding', 'learner-edit', '-n', NS, '--clusterrole=edit', `--serviceaccount=${NS}:learner`])
        const clusterBindings = calls.filter((c) => c[1] === 'clusterrolebinding')
        expect(clusterBindings.every((c) => !c.includes('--clusterrole=edit'))).toBe(true)
    })

    it('노드·네임스페이스 읽기 전용 ClusterRole만 클러스터 범위로 바인딩하고, 바인딩에 etude=session 라벨을 붙인다', async () => {
        const { kubectl, calls } = fakeKubectl(defaults)

        await createSessionAccess(NS, { kubectl, apiServer: API })

        const binding = `etude-learner-${NS}`
        expect(calls).toContainEqual(['create', 'clusterrolebinding', binding, `--clusterrole=${LEARNER_CLUSTER_ROLE}`, `--serviceaccount=${NS}:learner`])
        expect(calls).toContainEqual(['label', 'clusterrolebinding', binding, 'etude=session'])
    })

    it('읽기 전용 ClusterRole이 없으면 만들고(nodes, namespaces의 get/list/watch만), 있으면 만들지 않는다', async () => {
        const missing = fakeKubectl({ ...defaults, 'get clusterrole': new Error('NotFound') })
        await createSessionAccess(NS, { kubectl: missing.kubectl, apiServer: API })
        expect(missing.calls).toContainEqual(['create', 'clusterrole', LEARNER_CLUSTER_ROLE, '--verb=get,list,watch', '--resource=nodes,namespaces'])

        const present = fakeKubectl(defaults)
        await createSessionAccess(NS, { kubectl: present.kubectl, apiServer: API })
        expect(present.calls.some((c) => c[1] === 'clusterrole' && c[0] === 'create')).toBe(false)
    })

    it('자원 상한(ResourceQuota)을 만든다: 파드 수, CPU·메모리 요청/제한, PVC·저장 용량', async () => {
        const { kubectl, calls } = fakeKubectl(defaults)

        await createSessionAccess(NS, { kubectl, apiServer: API })

        const quota = calls.find((c) => c[0] === 'create' && c[1] === 'quota')
        expect(quota).toBeDefined()
        expect(quota!.slice(0, 5)).toEqual(['create', 'quota', 'etude-quota', '-n', NS])
        const hard = quota!.find((a) => a.startsWith('--hard='))!
        for (const key of ['pods=', 'requests.cpu=', 'requests.memory=', 'limits.cpu=', 'limits.memory=', 'persistentvolumeclaims=', 'requests.storage=']) {
            expect(hard).toContain(key)
        }
    })

    it('요청/제한을 쓰지 않은 파드에 기본값을 채우는 LimitRange를 표준입력으로 적용한다 (없으면 쿼터 때문에 모든 파드가 거부된다)', async () => {
        const { kubectl, inputs } = fakeKubectl(defaults)

        await createSessionAccess(NS, { kubectl, apiServer: API })

        const limitRange = inputs.find((i) => i.input.includes('kind: LimitRange'))
        expect(limitRange).toBeDefined()
        expect(limitRange!.args).toEqual(['apply', '-n', NS, '-f', '-'])
        expect(limitRange!.input).toContain('defaultRequest')
        expect(limitRange!.input).toContain('default:')
        expect(limitRange!.input).toContain('type: Container')
    })

    it('쿼터와 LimitRange는 학습자 토큰을 만들기 전에 준비한다 (권한을 주기 전에 상한부터)', async () => {
        const { kubectl, calls } = fakeKubectl(defaults)

        await createSessionAccess(NS, { kubectl, apiServer: API })

        const idx = (pred: (c: string[]) => boolean) => calls.findIndex(pred)
        const quota = idx((c) => c[1] === 'quota')
        const limitRange = idx((c) => c[0] === 'apply')
        const token = idx((c) => c[1] === 'token')
        expect(quota).toBeGreaterThanOrEqual(0) // 없으면 -1 < token 이 참이 되어 검사가 무의미해진다
        expect(limitRange).toBeGreaterThanOrEqual(0)
        expect(token).toBeGreaterThan(Math.max(quota, limitRange))
    })

    it('토큰을 8시간 유효기간으로 발급한다', async () => {
        const { kubectl, calls } = fakeKubectl(defaults)

        await createSessionAccess(NS, { kubectl, apiServer: API })

        expect(calls).toContainEqual(['create', 'token', 'learner', '-n', NS, '--duration=8h'])
    })

    it('제한 kubeconfig를 돌려준다: 서버 주소, CA, 토큰, 기본 네임스페이스. 관리자 인증서는 없다', async () => {
        const { kubectl } = fakeKubectl(defaults)

        const kubeconfig = await createSessionAccess(NS, { kubectl, apiServer: API })

        expect(kubeconfig).toContain(`server: ${API}`)
        expect(kubeconfig).toContain('certificate-authority-data: Q0EtREFUQQ==')
        expect(kubeconfig).toContain('token: TOKEN-123')
        expect(kubeconfig).toContain(`namespace: ${NS}`)
        expect(kubeconfig).not.toContain('client-certificate')
        expect(kubeconfig).not.toContain('client-key')
    })

    it('CA 데이터를 읽지 못하면 실패한다 (인증서 파일 경로 방식 kubeconfig 등)', async () => {
        const { kubectl } = fakeKubectl({ ...defaults, 'config view': '' })

        await expect(createSessionAccess(NS, { kubectl, apiServer: API })).rejects.toThrow(/CA/)
    })

    it('토큰 발급이 실패하면 실패한다', async () => {
        const { kubectl } = fakeKubectl({ ...defaults, 'create token': new Error('forbidden') })

        await expect(createSessionAccess(NS, { kubectl, apiServer: API })).rejects.toThrow()
    })

    it('네임스페이스 이름에 허용되지 않은 문자가 있으면 어떤 명령도 실행하지 않고 거부한다', async () => {
        const { kubectl, calls } = fakeKubectl(defaults)

        await expect(createSessionAccess('x; rm -rf /', { kubectl, apiServer: API })).rejects.toThrow()
        await expect(createSessionAccess('Quest_Upper', { kubectl, apiServer: API })).rejects.toThrow()
        expect(calls).toHaveLength(0)
    })
})

describe('destroySessionAccess', () => {
    it('ClusterRoleBinding을 지운 뒤 네임스페이스를 지운다 (종료를 기다리지 않음)', async () => {
        const { kubectl, calls } = fakeKubectl()

        await destroySessionAccess(NS, { kubectl })

        expect(calls.slice(0, 2)).toEqual([
            ['delete', 'clusterrolebinding', `etude-learner-${NS}`, '--ignore-not-found'],
            ['delete', 'namespace', NS, '--ignore-not-found', '--wait=false'],
        ])
    })

    // 목록 조회(get <종류들>)는 finalizer 가 있는 객체 이름만, 객체 조회(get kind/name)는 최신 resourceVersion 과 finalizer 를 돌려준다
    const RESOURCE_KIND: Record<string, string> = {
        configmaps: 'configmap', secrets: 'secret', serviceaccounts: 'serviceaccount', persistentvolumeclaims: 'persistentvolumeclaim',
        services: 'service', endpoints: 'endpoints', pods: 'pod', 'horizontalpodautoscalers.autoscaling': 'horizontalpodautoscaler',
        'poddisruptionbudgets.policy': 'poddisruptionbudget', 'deployments.apps': 'deployment', 'replicasets.apps': 'replicaset',
        'statefulsets.apps': 'statefulset', 'daemonsets.apps': 'daemonset', 'jobs.batch': 'job', 'cronjobs.batch': 'cronjob',
        'ingresses.networking.k8s.io': 'ingress', 'networkpolicies.networking.k8s.io': 'networkpolicy',
    }
    function clusterFake(objects: Record<string, string[]>, opts: { failPatch?: (ref: string, n: number) => boolean; deleteFails?: boolean; failListOf?: string } = {}) {
        const calls: string[][] = []
        const patchCount: Record<string, number> = {}
        const rv: Record<string, number> = {}
        const kubectl: Kubectl = async (args) => {
            calls.push(args)
            if (args[0] === 'delete' && args[1] === 'namespace' && opts.deleteFails) throw new Error('forbidden')
            // 목록 조회는 요청한 종류의 객체만 돌려준다 (조회 목록에서 빠진 종류를 테스트가 잡도록). 조회 이름 → 응답 Kind 를 명시한다
            if (args[0] === 'get' && args[2] === '-n' && args[4] === '-o' && args[5].startsWith('jsonpath={range')) {
                if (opts.failListOf && args[1].split(',').includes(opts.failListOf)) throw new Error('the server could not find the requested resource')
                const kinds = new Set(args[1].split(',').map((k) => RESOURCE_KIND[k]).filter(Boolean))
                return Object.keys(objects).filter((r) => kinds.has(r.split('/')[0])).map((r) => `${r}\n`).join('')
            }
            if (args[0] === 'get') { const r = args[1]; rv[r] = (rv[r] ?? 100) + 1; return `${rv[r]}\t${JSON.stringify(objects[r] ?? [])}` }
            if (args[0] === 'patch') {
                const r = args[1]; patchCount[r] = (patchCount[r] ?? 0) + 1
                if (opts.failPatch?.(r, patchCount[r])) throw new Error('Conflict')
                return ''
            }
            return ''
        }
        return { kubectl, calls }
    }
    const patchesOf = (calls: string[][]) => calls.filter((c) => c[0] === 'patch').map((c) => [c[1], JSON.parse(c[6])])

    it('학습자가 남긴 finalizer 만 비우고 쿠버네티스 시스템 finalizer 는 남긴다 (세트 492:9 처럼 남은 경우)', async () => {
        const { kubectl, calls } = clusterFake({
            'configmap/stuck': ['example.com/hold'],
            'persistentvolumeclaim/data': ['kubernetes.io/pvc-protection'],
            'secret/mixed': ['kubernetes.io/foo', 'example.com/a'],
        })

        await destroySessionAccess(NS, { kubectl })

        expect(patchesOf(calls)).toEqual([
            ['configmap/stuck', { metadata: { resourceVersion: '101', finalizers: [] } }],
            ['secret/mixed', { metadata: { resourceVersion: '101', finalizers: ['kubernetes.io/foo'] } }],
        ])
        expect(calls.find((c) => c[0] === 'patch')!.slice(2, 5)).toEqual(['-n', NS, '--type=merge'])
    })

    it('실습에서 만든 ServiceAccount 도 정리하고, kubernetes.io 를 흉내 낸 다른 도메인은 학습자 것으로 본다', async () => {
        const { kubectl, calls } = clusterFake({
            'serviceaccount/robot': ['example.com/hold'],
            'configmap/lookalike': ['example-kubernetes.io/hold', 'apps.kubernetes.io/real'],
        })

        await destroySessionAccess(NS, { kubectl })

        expect(patchesOf(calls)).toEqual([
            ['serviceaccount/robot', { metadata: { resourceVersion: '101', finalizers: [] } }],
            ['configmap/lookalike', { metadata: { resourceVersion: '101', finalizers: ['apps.kubernetes.io/real'] } }],
        ])
    })

    it('정리 대상 종류마다 학습자 finalizer 를 지운다 (조회 목록에 빠진 종류가 없다)', async () => {
        const objects = Object.fromEntries(Object.values(RESOURCE_KIND).map((k) => [`${k}/x`, ['example.com/hold']]))
        const { kubectl, calls } = clusterFake(objects)

        await destroySessionAccess(NS, { kubectl })

        expect(patchesOf(calls).map(([r]) => r).sort()).toEqual(Object.keys(objects).sort())
    })

    it('어떤 종류의 조회가 실패해도 나머지 종류는 정리한다 (세트 492:9 의 ConfigMap)', async () => {
        const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => {})
        const { kubectl, calls } = clusterFake({ 'configmap/stuck': ['example.com/hold'] }, { failListOf: 'poddisruptionbudgets.policy' })

        await destroySessionAccess(NS, { kubectl })

        expect(patchesOf(calls)).toEqual([['configmap/stuck', { metadata: { resourceVersion: '101', finalizers: [] } }]])
        errorSpy.mockRestore()
    })

    it('finalizer 가 남은 객체가 없으면 아무것도 고치지 않는다', async () => {
        const { kubectl, calls } = clusterFake({})

        await destroySessionAccess(NS, { kubectl })

        expect(calls.some((c) => c[0] === 'patch')).toBe(false)
    })

    it('네임스페이스 삭제 요청이 실패하면 finalizer 를 건드리지 않는다', async () => {
        const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => {})
        const { kubectl, calls } = clusterFake({ 'configmap/stuck': ['example.com/hold'] }, { deleteFails: true })

        await expect(destroySessionAccess(NS, { kubectl })).resolves.toBeUndefined()

        expect(calls.some((c) => c[0] === 'get' || c[0] === 'patch')).toBe(false)
        errorSpy.mockRestore()
    })

    it('patch 가 충돌하면 최신 상태를 다시 읽어 재시도한다 (그 사이 컨트롤러가 시스템 finalizer 를 지운 경우)', async () => {
        const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => {})
        const objects: Record<string, string[]> = { 'persistentvolumeclaim/data': ['kubernetes.io/pvc-protection', 'example.com/hold'] }
        const { kubectl, calls } = clusterFake(objects, {
            // 첫 patch 직전에 컨트롤러가 pvc-protection 을 지워 resourceVersion 이 바뀌었다고 가정한다
            failPatch: (r, n) => { if (n === 1) { objects[r] = ['example.com/hold']; return true } return false },
        })

        await destroySessionAccess(NS, { kubectl })

        expect(patchesOf(calls)).toEqual([
            ['persistentvolumeclaim/data', { metadata: { resourceVersion: '101', finalizers: ['kubernetes.io/pvc-protection'] } }],
            ['persistentvolumeclaim/data', { metadata: { resourceVersion: '102', finalizers: [] } }],
        ])
        errorSpy.mockRestore()
    })

    it('객체 하나가 끝내 실패해도 다음 객체를 계속 시도하고, 재시도는 3번까지만 한다', async () => {
        const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => {})
        const { kubectl, calls } = clusterFake(
            { 'configmap/gone': ['example.com/a'], 'configmap/stuck': ['example.com/b'] },
            { failPatch: (r) => r === 'configmap/gone' },
        )

        await destroySessionAccess(NS, { kubectl })

        const refs = calls.filter((c) => c[0] === 'patch').map((c) => c[1])
        expect(refs.filter((r) => r === 'configmap/gone')).toHaveLength(3)
        expect(refs).toContain('configmap/stuck')
        errorSpy.mockRestore()
    })

    it('앞 단계가 실패해도 네임스페이스 삭제는 시도하고, 예외를 던지지 않는다', async () => {
        const errorSpy = vi.spyOn(console, 'error').mockImplementation(() => {})
        const { kubectl, calls } = fakeKubectl({ 'delete clusterrolebinding': new Error('unreachable') })

        await expect(destroySessionAccess(NS, { kubectl })).resolves.toBeUndefined()

        expect(calls.some((c) => c[1] === 'namespace')).toBe(true)
        expect(errorSpy).toHaveBeenCalled()
        errorSpy.mockRestore()
    })

    it('이름이 올바르지 않으면 거부한다', async () => {
        const { kubectl, calls } = fakeKubectl()

        await expect(destroySessionAccess('bad name', { kubectl })).rejects.toThrow()
        expect(calls).toHaveLength(0)
    })
})
