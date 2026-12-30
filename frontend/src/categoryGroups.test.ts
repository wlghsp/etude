// groupCategories 테스트:
//   backend/node_modules/.bin/tsx --test frontend/src/categoryGroups.test.ts   (docs/specs/spec_category_groups.md)
import test from 'node:test'
import assert from 'node:assert/strict'
import { groupCategories } from './categoryGroups.ts'

test('받은 분야만 묶고, 보일 분야가 없는 묶음은 만들지 않는다', () => {
    const g = groupCategories(['코딩 인터뷰', '리눅스', '데이터베이스'])
    assert.deepEqual(g, [
        { name: '서버·인프라', categories: ['리눅스'] },
        { name: '데이터', categories: ['데이터베이스'] },
        { name: '알고리즘·면접', categories: ['코딩 인터뷰'] },
    ])
})

test('묶음 안의 순서는 받은 순서와 상관없이 정해 둔 순서다', () => {
    assert.deepEqual(groupCategories(['스토리지', '네트워크', '리눅스'])[0].categories, ['리눅스', '네트워크', '스토리지'])
})

test('묶음을 정하지 않은 새 분야도 빠지지 않고 맨 뒤 기타에 받은 순서로 나온다', () => {
    const g = groupCategories(['새 분야 2', '리눅스', '새 분야 1'])
    assert.deepEqual(g.at(-1), { name: '기타', categories: ['새 분야 2', '새 분야 1'] })
})

test('지금 있는 21개 분야는 모두 한 번씩만 나오고 기타로 가지 않는다', () => {
    const all = ['리눅스', 'NoSQL·시계열', '알고리즘', 'AI', 'SQL 튜닝', '서비스 간 통신', 'k8s', 'Git', '도커', '로드밸런서', '데이터베이스', '네트워크', '관측', '메시지 큐', 'Elasticsearch', '배포 파이프라인', '가상화', '스토리지', 'OpenStack', '시스템 설계', '코딩 인터뷰']
    const g = groupCategories(all)
    assert.deepEqual(g.flatMap((x) => x.categories).sort(), [...all].sort())
    assert.ok(g.every((x) => x.name !== '기타'))
})

test('분야가 없으면 묶음도 없다', () => {
    assert.deepEqual(groupCategories([]), [])
})
