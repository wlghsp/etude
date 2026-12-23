-- Elasticsearch 분야의 옛 세트 112, 113 실습의 화면 풀이를 사람이 하는 순서로 바꾸고, 고칠 파일이 있는 문제에 파일 편집기를 붙인다.
-- 검증용 정답은 backend/verify/set112.json, set113.json 에 따로 있다.

UPDATE quest SET solution = '# status 열의 값을 읽는다
cat /tmp/health.txt

echo yellow > /tmp/status.txt

# yellow 는 배치되지 않은 replica 가 있다는 뜻이다. primary 가 빠지면 red 다'
WHERE quest_set_id = 112 AND order_index = 8;

UPDATE quest SET solution = '# docs.count 열에서 가장 큰 수를 찾고, 그 줄의 index 열을 읽는다
cat /tmp/indices.txt

echo logs-2026.10.29 > /tmp/biggest.txt

# 줄이 많으면 sort -k7 -nr /tmp/indices.txt 로 일곱째 열이 큰 것부터 늘어놓는다'
WHERE quest_set_id = 112 AND order_index = 9;

UPDATE quest SET solution = '# 글자 값은 큰따옴표로 감싼다
```edit /tmp/query.json
-{ "query": { "match": { "message": error } } }
+{ "query": { "match": { "message": "error" } } }
```

# JSON 이 올바르면 보기 좋게 펼쳐 준다. 틀리면 어디가 잘못됐는지 알려 준다
python3 -m json.tool /tmp/query.json',
  code_editor = '{"kind": "file", "files": ["/tmp/query.json"], "runs": []}'
WHERE quest_set_id = 112 AND order_index = 10;

UPDATE quest SET solution = '# 첫 "type" 의 값이 원인 종류다
cat /tmp/resp.txt

echo index_not_found_exception > /tmp/type.txt

# 404 + index_not_found_exception: 인덱스 이름이 없거나 틀림'
WHERE quest_set_id = 112 AND order_index = 11;

UPDATE quest SET solution = 'cat /tmp/docs.txt

# 이름마다 동작 줄 하나, 문서 줄 하나를 쓴다
cat > /tmp/bulk.ndjson <<''EOF''
{"index":{"_index":"shop"}}
{"name":"pen"}
{"index":{"_index":"shop"}}
{"name":"book"}
EOF

# _bulk 은 줄마다 JSON 한 개 (NDJSON). 동작 줄 + 문서 줄이 한 쌍'
WHERE quest_set_id = 112 AND order_index = 12;

UPDATE quest SET solution = '# unassigned_shards 의 값을 읽는다
cat /tmp/health.json

echo 5 > /tmp/n.txt

# unassigned_shards 가 0 이 아니면 yellow/red 의 원인이 있다'
WHERE quest_set_id = 113 AND order_index = 8;

UPDATE quest SET solution = '# UNASSIGNED 인 줄의 첫 열이 인덱스 이름이다. 같은 이름은 한 번만 적는다
grep UNASSIGNED /tmp/shards.txt

cat > /tmp/un.txt <<''EOF''
logs-1
shop
EOF

# 빠진 것은 모두 replica(r)다. 노드가 하나라 복사본을 둘 다른 노드가 없다'
WHERE quest_set_id = 113 AND order_index = 9;

UPDATE quest SET solution = '# deciders 안의 "decider" 값을 읽는다
cat /tmp/explain.json

echo disk_threshold > /tmp/decider.txt

# disk_threshold : 디스크 사용률 때문에 배치가 거부됨'
WHERE quest_set_id = 113 AND order_index = 10;

UPDATE quest SET solution = '# 10월보다 앞선 것은 08, 09 두 개다. shop 은 로그가 아니니 넣지 않는다
cat /tmp/indices.txt

cat > /tmp/delete.sh <<''EOF''
curl -X DELETE localhost:9200/logs-2026.08.15
curl -X DELETE localhost:9200/logs-2026.09.20
EOF
cat /tmp/delete.sh

# 삭제 명령은 만든 뒤 눈으로 확인하고 실행한다 (인덱스 삭제는 되돌릴 수 없다)'
WHERE quest_set_id = 113 AND order_index = 12;

UPDATE quest SET hint = '첫 줄은 제목, 둘째 줄이 값이에요. `status` 열의 값을 `echo` 로 파일에 적으세요.

확인: `cat /tmp/health.txt`' WHERE quest_set_id = 112 AND order_index = 8;

UPDATE quest SET hint = '`docs.count` 열이 가장 큰 줄을 찾아 그 줄의 `index` 열을 적으세요. 옆의 `docs.deleted` 나 `store.size` 와 헷갈리지 않게 제목 줄을 보세요.

확인: `cat /tmp/indices.txt`' WHERE quest_set_id = 112 AND order_index = 9;

UPDATE quest SET hint = '첫 번째 `"type":"…"` 의 값이 원인 종류예요. 읽은 값을 `echo` 로 파일에 적으세요.

확인: `cat /tmp/resp.txt`' WHERE quest_set_id = 112 AND order_index = 11;

UPDATE quest SET hint = '이름이 둘이니 모두 네 줄이에요. 이름마다 동작 줄을 먼저, 문서 줄을 그다음에 쓰세요.

확인: `cat /tmp/bulk.ndjson`' WHERE quest_set_id = 112 AND order_index = 12;

UPDATE quest SET hint = '`cat` 으로 열어 `unassigned_shards` 의 값을 찾고, 숫자만 `echo` 로 적으세요.

확인: `cat /tmp/health.json`' WHERE quest_set_id = 113 AND order_index = 8;

UPDATE quest SET hint = '`grep UNASSIGNED` 로 줄을 고르면 첫 열이 인덱스 이름이에요. 같은 이름은 한 번만, 이름순으로 적으세요.

확인: `cat /tmp/shards.txt`' WHERE quest_set_id = 113 AND order_index = 9;

UPDATE quest SET hint = '`deciders` 안의 `"decider" : "…"` 에 있는 값이 판정자 이름이에요. 그 값만 적으세요.

확인: `cat /tmp/explain.json`' WHERE quest_set_id = 113 AND order_index = 10;

UPDATE quest SET hint = '`logs-2026.08`, `logs-2026.09` 로 시작하는 이름만 대상이에요. `shop` 은 대상이 아니에요. 대상마다 명령을 한 줄씩 쓰세요.

확인: `cat /tmp/indices.txt`' WHERE quest_set_id = 113 AND order_index = 12;
