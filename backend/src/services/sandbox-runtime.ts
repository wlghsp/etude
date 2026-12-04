// docker·systemd 샌드박스의 격리 방식. 앱의 컨테이너 생성과 검증 러너가 같은 값을 쓴다.
// SANDBOX_RUNTIME(예: sysbox-runc)이 없으면 지금처럼 Privileged로 만든다. 있으면 Privileged 없이 그 런타임으로 만든다
// (spec_privileged_sandbox_isolation.md 조각 A). 호스트에 런타임을 설치한 뒤에만 설정한다.

export function privilegedSandboxHost(kind: 'dind' | 'systemd') {
    const runtime = process.env.SANDBOX_RUNTIME
    if (runtime) return { Runtime: runtime, binds: [] as string[] }
    return kind === 'systemd'
        ? { Privileged: true, CgroupnsMode: 'host', binds: ['/sys/fs/cgroup:/sys/fs/cgroup:rw'] }
        : { Privileged: true, binds: [] as string[] }
}

// linux·docker·systemd 실습 컨테이너가 붙을 네트워크. 환경변수 SANDBOX_NETWORK (운영: etude-sandbox, 컨테이너 간 통신을 끈 bridge).
// 없으면 아무것도 정하지 않아 도커 기본 bridge 에 붙는다. k8s 계열은 k3d 네트워크를 따로 정한다. 명세: docs/specs/spec_sandbox_network_isolation.md
export function sandboxNetworkHost(): { NetworkMode?: string } {
    const network = process.env.SANDBOX_NETWORK
    return network ? { NetworkMode: network } : {}
}

// linux-net(네트워크 실전 실습): 자기 네트워크 네임스페이스 안에서 iptables·tc·ip route 를 바꾸도록 NET_ADMIN 만 더하고,
// 실습 네트워크·인터넷에 닿지 않게 네트워크는 none(루프백만)으로 둔다. 앱과 검증 러너가 같은 값을 쓴다. 명세: docs/specs/spec_linux_net_sandbox.md
export function netLabHost(): { CapAdd: string[]; NetworkMode: string } {
    return { CapAdd: ['NET_ADMIN'], NetworkMode: 'none' }
}

// dind 컨테이너 안쪽 도커(dockerd)가 Docker Hub 대신 쓸 미러. 환경변수 DOCKER_REGISTRY_MIRROR (예: http://172.17.0.1:5000).
// Docker Hub 는 같은 IP 에서 익명으로 받는 횟수를 제한(429)해서, 세션마다 이미지를 받는 실습이 한도에 걸린다. 미러는 한 번 받아 두고 나눠 준다.
// 없으면 빈 배열(= Hub 를 직접 쓴다). docker:dind 는 '-' 로 시작하는 인자를 dockerd 에 그대로 넘긴다. 명세: docs/specs/spec_registry_mirror.md
export function dindMirrorCmd(): string[] {
    const url = process.env.DOCKER_REGISTRY_MIRROR
    if (!url) return []
    const cmd = [`--registry-mirror=${url}`]
    // http 미러는 TLS 가 없으므로 안전하지 않은 레지스트리로도 허용해야 dockerd 가 붙는다.
    // --insecure-registry 를 주면 dockerd 가 기본값(루프백)을 빼므로 다시 넣는다. 빼면 실습의 localhost:5000 레지스트리 push·pull 이 https 로 가 실패한다
    if (url.startsWith('http://')) cmd.push(`--insecure-registry=${url.replace(/^http:\/\//, '').replace(/\/.*$/, '')}`, '--insecure-registry=127.0.0.0/8', '--insecure-registry=::1/128')
    return cmd
}
