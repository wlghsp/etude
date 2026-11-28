// 실습 환경을 기다리는 동안 보여 줄 문구. 멈춘 것으로 오해하고 떠나지 않게 예상 시간과 지난 시간을 알려 준다.
// 시간은 운영 측정값을 바탕으로 한 어림이다 (k8s 첫 응답 95% 약 9초, vcluster 는 더 걸림).
export function waitHint(sandboxType: string): string {
    if (sandboxType === 'k8s-isolated') return '나만의 클러스터를 새로 만들어서 보통 30초~1분 걸려요'
    if (sandboxType === 'k8s') return '실습 클러스터에 자리를 마련해서 보통 10~30초 걸려요'
    if (sandboxType.startsWith('docker') || sandboxType === 'linux-db' || sandboxType === 'linux-systemd') return '실습 서버를 띄워서 보통 10~20초 걸려요'
    return '보통 몇 초면 준비돼요'
}

export function elapsedLabel(seconds: number): string {
    if (seconds < 5) return ''
    if (seconds >= 40) return `${seconds}초째 준비하고 있어요. 조금 더 걸리고 있어요, 잠시만 기다려 주세요`
    return `${seconds}초째 준비하고 있어요`
}
