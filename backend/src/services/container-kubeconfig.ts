import type Docker from 'dockerode'

// 컨테이너 안에서 명령을 실행하고 끝날 때까지 기다려 종료 코드를 돌려준다. 제한 시간 안에 끝나지 않으면 null.
export async function execAndWait(container: Docker.Container, cmd: string[], opts: { timeoutMs?: number; env?: string[] } = {}): Promise<number | null> {
    const exec = await container.exec({ Cmd: cmd, Env: opts.env, AttachStdout: false, AttachStderr: false })
    await exec.start({})
    const startedAt = Date.now()
    while (Date.now() - startedAt < (opts.timeoutMs ?? 15000)) {
        const info = await exec.inspect()
        // 시작 직후에는 Running=false 이면서 종료 코드가 아직 없을 수 있다. 종료 코드가 나와야 끝난 것으로 본다
        if (!info.Running && info.ExitCode != null) return info.ExitCode
        await new Promise((r) => setTimeout(r, 100))
    }
    return null
}

// 제한 kubeconfig를 컨테이너의 /root/.kube/config에 쓴다. 값은 실행 환경 변수(base64)로 넘긴다 (셸 인용 문제를 피한다).
// 앱의 k8s 세션과 채점 검증 러너가 같이 쓴다.
export async function installKubeconfig(container: Docker.Container, kubeconfig: string): Promise<void> {
    const code = await execAndWait(
        container,
        ['sh', '-c', 'mkdir -p /root/.kube && printf %s "$KUBECONFIG_B64" | base64 -d > /root/.kube/config && chmod 600 /root/.kube/config'],
        { env: [`KUBECONFIG_B64=${Buffer.from(kubeconfig).toString('base64')}`] },
    )
    if (code !== 0) throw new Error(`kubeconfig를 컨테이너에 쓰지 못했습니다 (종료 코드 ${code})`)
}

// 컨테이너 안에서 kubeconfig 의 API 서버가 응답할 때까지 기다린다 (최대 seconds 초). vcluster 를 막 만든 직후에는
// NodePort 가 잠깐 연결을 거부해 setup 명령이 조용히 실패한다(2026-11-24 확인). 응답하면 true, 끝내 없으면 false.
export async function waitForKubeApi(container: Docker.Container, seconds = 60): Promise<boolean> {
    // 시도 횟수가 아니라 마감 시각 하나로 끝낸다. 요청마다 남은 시간(최대 3초)만 주고, 남은 시간이 없으면 더 묻지 않는다
    const script = `end=$(( $(date +%s) + ${seconds} )); while :; do left=$(( end - $(date +%s) )); [ "$left" -gt 0 ] || exit 1; t=$(( left < 3 ? left : 3 )); timeout "$t" kubectl get --raw=/readyz --request-timeout="$t"s >/dev/null 2>&1 && exit 0; sleep 1; done`
    // 마감은 함수에 들어온 때부터 seconds 초 하나다. Docker 요청(exec 만들기·시작·조회) 자체가 멈춰도 그때 false 로 끝낸다.
    // 앱은 로그 후 setup 으로, 검증 도구는 실패로 넘어간다
    let timer: NodeJS.Timeout
    const deadline = new Promise<null>((resolve) => { timer = setTimeout(() => resolve(null), seconds * 1000) })
    const code = await Promise.race([
        execAndWait(container, ['sh', '-c', script], { timeoutMs: (seconds + 5) * 1000 }).catch(() => null),
        deadline,
    ]).finally(() => clearTimeout(timer))
    return code === 0
}
