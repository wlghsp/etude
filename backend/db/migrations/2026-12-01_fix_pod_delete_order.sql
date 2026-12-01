-- 세트 128 #17 "Pod 를 지웠을 때 일어나는 순서" 문구 고침 (2026-12-01 학습자 화면 검토).
-- 문항이 "지웠을 때 벌어지는 일"이라 지운 뒤를 묻는데, 첫 카드가 "지운다"여서 어긋났다. 문항을 "지우면 … 순서로"로 바꿔 지우는 카드를 살린다.
-- 개수를 맞추는 주체는 정확히는 ReplicaSet 이라 해설에 한 줄 채운다(이 세트는 입문이라 카드는 Deployment 로 둔다). 카드·정답 순서는 그대로.
-- 같은 SQL 을 다시 실행해도 결과가 같다.
UPDATE quest
SET title = 'Pod 를 지우면 일어나는 순서',
    description = 'Deployment(`replicas: 3`)가 관리하는 Pod 하나를 지우면 어떤 일이 어떤 순서로 일어날까요? **앞에서 뒤**로 놓으세요.',
    explanation = '**Pod 삭제 → Deployment 가 개수 부족을 알아챔 → 새 Pod 생성 → 새 Pod 실행 → get pods 로 확인** 순서입니다. Deployment 가 원하는 개수를 유지하므로 사람이 다시 만들지 않아도 됩니다.\n\n정확히는 Deployment 가 만들어 둔 **ReplicaSet**(Pod 개수를 맞추는 관리자)이 개수를 세고 새 Pod 를 만듭니다.'
WHERE quest_set_id = 128 AND order_index = 17 AND kind = 'order';
