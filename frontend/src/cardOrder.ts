// 순서 맞추기 카드 묶음을 보여 줄 순서. 저장된 카드 순서가 정답 순서와 같은 문제가 많아서(2026-11-24 점검),
// 화면에서만 섞는다. 채점은 원래 카드 번호로 하므로 서버·DB 는 그대로다.
// 문제 id 를 씨앗으로 써서 같은 문제는 열 때마다 같은 순서이고, 카드가 둘 이상이면 저장 순서 그대로 나오지 않는다.

/** 0..n-1 을 씨앗으로 정해지는 순서로 섞어 돌려준다. */
export function cardOrder(n: number, seed: number): number[] {
    const order = Array.from({ length: n }, (_, i) => i)
    if (n < 2) return order
    let s = (seed * 2654435761) >>> 0 || 1
    const next = () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s }
    for (let i = n - 1; i > 0; i--) {
        const j = next() % (i + 1)
        ;[order[i], order[j]] = [order[j]!, order[i]!]
    }
    // 섞은 결과가 우연히 저장 순서 그대로면 한 칸 돌린다 (정답이 그대로 보이지 않게)
    if (order.every((v, i) => v === i)) order.push(order.shift()!)
    return order
}
