// 홈의 분야 목록을 묶는 규칙 (docs/specs/spec_category_groups.md). 묶음과 그 안의 순서는 여기 적은 순서대로 보인다
const GROUPS: Array<{ name: string; categories: string[] }> = [
    { name: '서버·인프라', categories: ['리눅스', '네트워크', '스토리지', '가상화', 'OpenStack'] },
    { name: '컨테이너·배포', categories: ['도커', 'k8s', 'Git', '배포 파이프라인', '관측'] },
    { name: '데이터', categories: ['데이터베이스', 'SQL 튜닝', 'NoSQL·시계열', 'Elasticsearch'] },
    { name: '서비스·AI', categories: ['로드밸런서', '메시지 큐', '서비스 간 통신', 'AI'] },
    { name: '알고리즘·면접', categories: ['알고리즘', '시스템 설계', '코딩 인터뷰'] },
]

/** 볼 수 있는 분야만 묶는다. 묶음을 정하지 않은 분야는 맨 뒤 "기타"에 넣어 빠지지 않게 한다. */
export function groupCategories(available: string[]): Array<{ name: string; categories: string[] }> {
    const known = new Set(GROUPS.flatMap((g) => g.categories))
    return [
        ...GROUPS.map((g) => ({ name: g.name, categories: g.categories.filter((c) => available.includes(c)) })),
        { name: '기타', categories: available.filter((c) => !known.has(c)) },
    ].filter((g) => g.categories.length > 0)
}
