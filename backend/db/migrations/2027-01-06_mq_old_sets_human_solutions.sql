-- 메시지 큐 분야의 옛 세트 89 실습의 화면 풀이를 사람이 하는 순서로 바꾸고, 고칠 파일이 있는 문제에 파일 편집기를 붙인다.
-- 검증용 정답은 backend/verify/set89.json 에 따로 있다.

UPDATE quest SET solution = '# 여섯째 칸(LAG)의 수를 더한다
cat /tmp/lab/lag.txt
echo $((20 + 0 + 40)) > /tmp/lab/total_lag.txt

# lag 은 소비가 얼마나 밀렸는가. 합계가 계속 늘면 소비가 생산을 못 따라가는 것'
WHERE quest_set_id = 89 AND order_index = 7;

UPDATE quest SET solution = '# Isr 의 브로커 수가 Replicas(3개)보다 적은 줄을 찾는다. 파티션 1은 둘, 2는 하나뿐이다
cat /tmp/lab/describe.txt

cat > /tmp/lab/under.txt <<''EOF''
1
2
EOF

# Isr 이 Replicas 보다 적으면 동기화에서 빠진 복제본이 있다'
WHERE quest_set_id = 89 AND order_index = 8;

UPDATE quest SET solution = '```edit /tmp/lab/connector.json
-    "snapshot.mode": "inital",
+    "snapshot.mode": "initial",
```

cat /tmp/lab/connector.json

# 값 오타는 커넥터 상태(FAILED)와 로그의 오류 메시지에서 찾는다',
  code_editor = '{"kind": "file", "files": ["/tmp/lab/connector.json"], "runs": []}'
WHERE quest_set_id = 89 AND order_index = 9;

UPDATE quest SET hint = 'LAG 은 여섯째 칸입니다. 세 파티션의 수를 `echo $((수 + 수 + 수))` 로 더해 파일에 씁니다.' WHERE quest_set_id = 89 AND order_index = 7;

UPDATE quest SET hint = '`Replicas:` 뒤에는 세 브로커가 있습니다. `Isr:` 뒤의 브로커 수가 그보다 적은 줄의 `Partition:` 번호를 적습니다.' WHERE quest_set_id = 89 AND order_index = 8;

UPDATE quest SET hint = '`snapshot.mode` 의 값에 글자가 하나 빠져 있습니다. 편집기에서 그 값만 고칩니다.' WHERE quest_set_id = 89 AND order_index = 9;

UPDATE quest_set SET description = REPLACE(description, 'awk 로 직접 계산해', '직접 읽고 계산해') WHERE id = 89;
