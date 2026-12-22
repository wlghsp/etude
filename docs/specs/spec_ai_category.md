# 명세: AI 분야 (비공개로 시작)

## 배경·범위·제약

- 배경: 사용자 2026-12-17 "AI 분야를 빼놓고 갈수는 없을듯". 같은 날 구성원 의견: "RAG, Agent, 지식그래프 이런 거 만드는 커리큘럼이랑 실습", "펑셔널 콜링", "그런 거랑 성능테스트 하는 거". 제안(단원 10개·가짜 LLM 서버·자원)에 사용자 "진행".
- 범위: 새 분야 `AI`(비공개), 단원 10개, 새 샌드박스 종류 `linux-ai`, 그 안의 실습용 가짜 LLM 서버. 이번 조각은 시범 단원 2개(LLM API 기초, 함수 호출)까지.
- 범위 밖: GPU, 진짜 모델 서빙(작은 CPU 모델 체험은 따로 정한다), 외부 유료 API·키, k8s 위 모델 서빙 실습(퀴즈로만), Neo4j 같은 무거운 그래프 DB.
- 제약: 운영 서버는 ARM64 4 OCPU / 24GB, 학습자 컨테이너는 인터넷에 닿지 않는다. 학습자 권한은 늘리지 않는다(Privileged·NET_ADMIN 없음, 기본 실습 네트워크).
- 번호: 세트 1550~1599, 단원 160~169. 이 분야의 순서·동기화 마이그레이션은 2026-12-17 이후 날짜로 둔다(다른 스레드의 `2026-12-16_unit_gap_order_*` 보다 뒤).

## 결정

1. **분야** `AI`, `category_setting` 비공개 행. 공개는 사용자가 운영에서 정한다. 단원(순서):
   | id | 단원 | id | 단원 |
   |---|---|---|---|
   | 160 | LLM API 기초 | 165 | 에이전트 만들기 |
   | 161 | 프롬프트와 구조화 출력 | 166 | MCP 와 도구 권한 |
   | 162 | 함수 호출 | 167 | 지식 그래프 만들기 |
   | 163 | 임베딩과 벡터 검색 | 168 | GraphRAG |
   | 164 | RAG 만들기 | 169 | 성능 테스트와 평가 |
   단원 행은 `2026-11-19_gap_set000_ai_units.sql`(세트 마이그레이션보다 먼저 정렬, 알고리즘 분야와 같은 방식).
2. **샌드박스 `linux-ai`**: 이미지 `etude-linux-ai`(`backend/docker/Dockerfile.linux-ai`) = `etude-linux` + `jq` + OpenAI 파이썬 SDK(버전 고정, pip) + 가짜 LLM 서버(`/opt/etude-ai/fake_llm.py`) + 시작 스크립트 `llm-lab-start`. 이미지 ENV `OPENAI_BASE_URL=http://127.0.0.1:8080/v1`, `OPENAI_API_KEY=sk-etude-local` 이라 SDK·curl 예제가 설정 없이 같은 컨테이너의 서버로 간다. 자원은 기본 등급(512MiB·CPU 1·pids 512), 네트워크·권한도 기본(앱은 기본 핸들러, 검증 러너는 `linux` 와 같은 빈 프로필). 진짜 모델을 넣을 때 등급을 따로 정한다.
3. **가짜 LLM 서버**(표준 라이브러리만): OpenAI Chat Completions 의 일부를 흉내 낸다. 답은 진짜 모델이 아니라 설정 파일 규칙으로 정해진다. 그래서 채점이 흔들리지 않고, 프로토콜(요청·응답 모양, 오류, 도구 호출 순서)은 진짜와 같게 익힌다.
   - 경로: `POST /v1/chat/completions`, `POST /v1/embeddings`(단원 163~), `GET /v1/models`, `POST /tokenize`(이 서버의 토큰 수), `GET /health`.
   - 임베딩(모델 `etude-embed`, 128차원, 길이 1): 글의 특징(영어 낱말·숫자 묶음·한글 두 글자씩)을 해시로 칸에 더한다. 같은 글은 늘 같은 벡터이고 특징이 많이 겹칠수록 코사인 유사도가 크다. 뜻이 같은 다른 낱말은 설정 `synonyms`(예 `[["휴가", "연차"]]`)로만 가깝게 만든다. 진짜 임베딩처럼 뜻을 이해하지 않으므로 문제는 "겹치는 말로 찾는 검색" 의 한계를 숨기지 않는다.
   - 토큰 규칙(이 서버만의 단순 규칙, 문제에 밝힌다): 영어 단어 하나·한글 글자 하나·숫자 한 자리·기호 하나가 각각 1토큰. 메시지마다 3, 답 시작 3 을 더한다. `tools` 는 JSON 글자 그대로 센다.
   - 진짜 API 와 같게: 키 검사(401 `invalid_api_key`), 없는 모델(404 `model_not_found`), 컨텍스트 초과(400 `context_length_exceeded`, 메시지에 한도·요청 수), 요청 한도(429 `rate_limit_exceeded` + `Retry-After`), `max_tokens`/`max_completion_tokens` 로 잘림(`finish_reason: length`), `temperature` 0 이면 늘 같은 답·그 밖은 후보 중 무작위(`seed` 로 고정), `response_format` JSON 모드, `stream`(SSE 조각, `stream_options.include_usage`), 도구 호출(`tool_calls`, 인자는 JSON 문자열, 여러 개 동시), 도구 순서 검사(400: 답 없는 `tool_call_id`, 호출 없이 온 tool 메시지), 잘못된 도구 스키마(400).
   - 실습용 장치: 처음 N 번 503(`fail_first`), 모델별 지연(`ttft_ms` 첫 토큰, `tok_ms` 토큰당).
   - 설정 파일(퀘스트 setup 이 쓴다, 기본 `/srv/lab/llm.json`): `keys`, `models{이름: {context, ttft_ms, tok_ms}}`, `rate{requests, per_s}`, `fail_first`, `rules[{if: {last, match, system, tools, json}, say | call | rag}]`, `synonyms`, `fallback`. 규칙은 위에서부터 처음 맞는 것. `say` 가 목록이면 후보. 자리 채우기 `{1}`(정규식 묶음), `{tool}`, `{tool.키}`(마지막 tool 답의 JSON 값), `{toolN.키}`(대화 끝에 이어진 tool 답들 가운데 N 번째, 병렬 호출용). 도구를 주지 않았거나 `tool_choice: none` 이면 `call` 규칙은 건너뛴다. `rag` 규칙(자료 근거 답): system·user 메시지 안의 `[출처] 문장` 줄 가운데 질문과 특징이 가장 많이 겹치는 문장을 `문장 [출처]` 로 답하고, 겹침이 `min_overlap` 보다 적으면 `none` 글("자료에서 찾을 수 없습니다.")로 답한다.
   - 요청 기록 `/var/log/etude-ai/requests.jsonl`(시작할 때 비움): 시각, 경로, 상태, 모델, 키 끝 4자리, temperature·max_tokens·stream·seed, response_format 종류(JSON 모드 여부), 메시지, 도구 이름, 토큰 수, finish_reason, 걸린 ms. 채점은 학습자 결과 파일과 이 기록을 함께 본다(학습자가 root 라 기록을 고칠 수 있지만 다른 실습과 같은 위협 모델 안이다).
   - `llm-lab-start [설정]`: PID 파일로 이전 서버를 끄고 새로 띄워 "llm ready" 를 찍는다. 설정이 JSON 이 아니면 1 로 끝난다.
3-1. **실습용 MCP 서버 라이브러리**(단원 166~, 표준 라이브러리만): `/opt/etude-ai/mini_mcp.py`. MCP 2026-07-28 규격의 일부를 stdio(줄마다 JSON-RPC 하나)로 흉내 낸다. 세트가 이 라이브러리로 작은 서버(`@srv.tool`)를 만들어 학습자에게 준다.
   - 상태 없는 방식: `initialize` 없음(-32601). 요청마다 `params._meta` 에 `io.modelcontextprotocol/protocolVersion`·`clientCapabilities` 가 있어야 한다(없으면 -32602, 모르는 버전은 -32022 와 `supported`). 결과에 `resultType: "complete"`.
   - 메서드: `server/discover`(지원 버전·capabilities·serverInfo), `tools/list`(`ttlMs`·`cacheScope` 포함), `tools/call`. 도구 실행 오류는 `isError: true` 결과로, 없는 도구·잘못된 요청은 JSON-RPC 오류로 돌려준다.
   - 기록 `/var/log/etude-ai/mcp.jsonl`(메서드·클라이언트 이름·도구·인자·성공 여부). 채점은 LLM 요청 기록과 함께 본다. 클라이언트 `StdioClient` 도 같은 파일에 있어 에이전트 실습이 쓴다.
   - 테스트 `python3 -m unittest backend/docker/ai/test_mini_mcp.py`.
4. **실습 방식**: curl·jq 로 API 를 직접 부르는 실습과, 뼈대 파이썬 파일에서 몇 줄을 채우는 SDK 실습. 파이썬은 이 분야에서 처음 쓰는 문법을 문제 설명에서 한 줄로 소개한다(점검 기준 6). 비용 계산은 문제에 준 가격표로 한다(실제 회사 가격은 바뀌므로 쓰지 않는다).
5. **목표 비율**: 분야 실습 문항 45% 이상. 퀴즈는 공급자 중립(특정 회사 모델 이름·가격에 기대지 않는다).
6. **배포**: `deploy.yml` 이 다른 실습 이미지처럼 매번 빌드한다. 캐시 없는 첫 빌드는 pip 다운로드로 1~2분. `scripts/clean-test-containers.sh` 대상에도 넣는다.

## 수용 조건

1. `python3 -m unittest backend/docker/ai/test_fake_llm.py backend/docker/ai/test_mini_mcp.py` 가 통과한다(위 3·3-1 의 동작 각각).
2. `etude-linux-ai` 컨테이너에서 `llm-lab-start` 뒤 OpenAI SDK(`client.chat.completions.create`, 도구·스트림 포함)와 curl 호출이 성공한다.
3. 앱에서 `linux-ai` 터미널은 `etude-linux-ai` 이미지, 기본 상한, 기본 실습 네트워크로 만들어진다(권한 추가 없음). 검증 러너도 `linux-ai` 세트를 돌린다.
4. 마이그레이션은 여러 번 돌려도 `sandbox` 행·단원·비공개 행이 하나다.
5. 시범 세트는 verify 3회 연속 통과(정답 통과·무행동 실패).

## 남은 일

- 클라우드에서는 프록시 때문에 Dockerfile 을 바꾼 변형으로 빌드했다. 원본 그대로의 빌드는 Mac Studio 나 운영 배포 때 처음 확인된다(`미검증`).
- 10단원(세트 1550~1569) 모두 만들었다(2026-12-17). 단원마다 세트 2개를 더해 4개씩으로 늘렸다(세트 1570~1589, 2026-12-22). 임베딩은 단원 163, 실습용 MCP 서버는 단원 166 에서 더했다.
- 작은 진짜 모델(CPU, 약 0.5B) 체험 실습은 운영 메모리·CPU 를 보고 따로 정한다.
- 공개 전에 프런트 분야 아이콘·색, 스냅샷 재생성, 사용자 승인.
