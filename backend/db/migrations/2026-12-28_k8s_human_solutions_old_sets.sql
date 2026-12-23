-- 세트 37 의 2번(Pod 를 다시 만들면 IP 가 바뀐다)과 세트 351 의 9번(ResourceQuota 읽기) 화면 풀이를 사람이 하는 순서로 바꾼다. 검증용 정답은 backend/verify/set37.json, set351.json 에 그대로 있다. 여러 번 실행해도 안전하다.
UPDATE quest SET solution = '# 1) 지우기 전 IP 를 저장한다
kubectl get pod -l app=web -n $NS -o jsonpath=''{.items[0].status.podIP}'' > /tmp/ip_before.txt

# 2) Pod 를 지우고, Deployment 가 만든 새 Pod 가 준비될 때까지 기다린다
kubectl delete pod -l app=web -n $NS
kubectl rollout status deployment/web -n $NS

# 3) Pod 가 하나만 남았는지 보고, 새 Pod 의 IP 를 저장한다
kubectl get pods -n $NS -l app=web -o wide
kubectl get pod -l app=web -n $NS -o jsonpath=''{.items[0].status.podIP}'' > /tmp/ip_after.txt

# 두 주소가 다르다
cat /tmp/ip_before.txt; echo; cat /tmp/ip_after.txt'
WHERE quest_set_id = 37 AND order_index = 2;

UPDATE quest SET solution = '# Used 칸이 지금 쓰는 개수, Hard 칸이 한도다. pods 줄을 본다
kubectl describe quota -n $NS

# 아래의 숫자와 이름은 예시다. 내 화면에 나온 값으로 바꿔서 친다
echo 2/10 > /tmp/pods.txt

# Used 는 쿼터가 세고 있는 현재 사용량, Hard 는 넘을 수 없는 한도'
WHERE quest_set_id = 351 AND order_index = 9;
