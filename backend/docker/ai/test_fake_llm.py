# 실습용 가짜 LLM 서버(fake_llm.py)의 수용 조건 테스트 (docs/specs/spec_ai_category.md).
# 실행: python3 -m unittest backend/docker/ai/test_fake_llm.py   (표준 라이브러리만 쓴다)
import json, os, sys, tempfile, threading, time, unittest, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fake_llm  # noqa: E402

KEY = 'sk-test-key'


class Server:
    def __init__(self, conf):
        self.dir = tempfile.mkdtemp()
        self.log = os.path.join(self.dir, 'requests.jsonl')
        path = os.path.join(self.dir, 'llm.json')
        with open(path, 'w') as f:
            json.dump(conf, f)
        self.httpd = fake_llm.make_server('127.0.0.1', 0, path, self.log)
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown(); self.httpd.server_close()

    def call(self, path, body=None, key=KEY, method=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(f'http://127.0.0.1:{self.port}{path}', data=data, method=method or ('POST' if data else 'GET'))
        req.add_header('Content-Type', 'application/json')
        if key:
            req.add_header('Authorization', f'Bearer {key}')
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, dict(r.headers), r.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read().decode()

    def chat(self, **body):
        body.setdefault('model', 'etude-mini')
        st, h, text = self.call('/v1/chat/completions', body)
        return st, h, (json.loads(text) if text and not body.get('stream') else text)

    def logs(self):
        with open(self.log) as f:
            return [json.loads(x) for x in f if x.strip()]


BASE = {
    'keys': [KEY],
    'models': {'etude-mini': {'context': 200}, 'etude-slow': {'context': 4000, 'ttft_ms': 300, 'tok_ms': 20}},
    'rules': [
        {'if': {'last': 'user', 'match': '(서울|부산).*날씨', 'tools': ['get_weather']}, 'call': [{'name': 'get_weather', 'arguments': {'city': '{1}'}}]},
        {'if': {'last': 'tool'}, 'say': '조회 결과: {tool.temp}도입니다.'},
        {'if': {'last': 'user', 'match': '인사'}, 'say': ['안녕하세요 반갑습니다', '반가워요 좋은 하루', '안녕 친구']},
        {'if': {'last': 'user', 'match': '두 도시'}, 'call': [{'name': 'get_weather', 'arguments': {'city': '서울'}}, {'name': 'get_weather', 'arguments': {'city': '부산'}}]},
    ],
    'fallback': '모르겠습니다.',
}
WEATHER = [{'type': 'function', 'function': {'name': 'get_weather', 'description': '도시의 현재 기온', 'parameters': {'type': 'object', 'properties': {'city': {'type': 'string'}}, 'required': ['city']}}}]


class TokenizerTest(unittest.TestCase):
    def test_rules(self):
        # 영어 단어 하나, 한글 글자 하나, 숫자 한 자리, 기호 하나가 각각 토큰 하나
        self.assertEqual(fake_llm.count_tokens('hello world'), 2)
        self.assertEqual(fake_llm.count_tokens('안녕하세요'), 5)
        self.assertEqual(fake_llm.count_tokens('2026!'), 5)
        self.assertEqual(fake_llm.count_tokens(''), 0)

    def test_tokenize_endpoint(self):
        s = Server(BASE)
        try:
            st, _, text = s.call('/tokenize', {'text': 'hi 서울'})
            self.assertEqual(st, 200)
            self.assertEqual(json.loads(text)['count'], 3)
        finally:
            s.close()


class ChatTest(unittest.TestCase):
    def setUp(self):
        self.s = Server(BASE)

    def tearDown(self):
        self.s.close()

    def test_auth(self):
        st, _, text = self.s.call('/v1/chat/completions', {'model': 'etude-mini', 'messages': [{'role': 'user', 'content': 'x'}]}, key=None)
        self.assertEqual(st, 401)
        st, _, text = self.s.call('/v1/chat/completions', {'model': 'etude-mini', 'messages': [{'role': 'user', 'content': 'x'}]}, key='sk-wrong')
        self.assertEqual(st, 401)
        self.assertEqual(json.loads(text)['error']['code'], 'invalid_api_key')

    def test_reply_shape_and_usage(self):
        st, _, r = self.s.chat(messages=[{'role': 'user', 'content': '인사'}], temperature=0)
        self.assertEqual(st, 200)
        self.assertEqual(r['object'], 'chat.completion')
        m = r['choices'][0]
        self.assertEqual(m['message']['role'], 'assistant')
        self.assertEqual(m['message']['content'], '안녕하세요 반갑습니다')
        self.assertEqual(m['finish_reason'], 'stop')
        u = r['usage']
        self.assertEqual(u['completion_tokens'], fake_llm.count_tokens('안녕하세요 반갑습니다'))
        self.assertEqual(u['prompt_tokens'], fake_llm.count_tokens('인사') + fake_llm.MSG_OVERHEAD + fake_llm.REPLY_OVERHEAD)
        self.assertEqual(u['total_tokens'], u['prompt_tokens'] + u['completion_tokens'])

    def test_temperature_zero_is_repeatable_and_high_varies(self):
        outs = {self.s.chat(messages=[{'role': 'user', 'content': '인사'}], temperature=0)[2]['choices'][0]['message']['content'] for _ in range(5)}
        self.assertEqual(outs, {'안녕하세요 반갑습니다'})
        outs = {self.s.chat(messages=[{'role': 'user', 'content': '인사'}], temperature=1.5)[2]['choices'][0]['message']['content'] for _ in range(30)}
        self.assertGreater(len(outs), 1)

    def test_seed_makes_high_temperature_repeatable(self):
        outs = {self.s.chat(messages=[{'role': 'user', 'content': '인사'}], temperature=1.5, seed=7)[2]['choices'][0]['message']['content'] for _ in range(10)}
        self.assertEqual(len(outs), 1)

    def test_fallback(self):
        st, _, r = self.s.chat(messages=[{'role': 'user', 'content': '아무 말'}])
        self.assertEqual(r['choices'][0]['message']['content'], '모르겠습니다.')

    def test_max_tokens_truncates(self):
        st, _, r = self.s.chat(messages=[{'role': 'user', 'content': '인사'}], temperature=0, max_tokens=3)
        self.assertEqual(r['choices'][0]['finish_reason'], 'length')
        self.assertEqual(r['choices'][0]['message']['content'], '안녕하')
        self.assertEqual(r['usage']['completion_tokens'], 3)

    def test_context_length(self):
        long = '가' * 195
        st, _, r = self.s.chat(messages=[{'role': 'user', 'content': long}])
        self.assertEqual(st, 400)
        self.assertEqual(r['error']['code'], 'context_length_exceeded')
        self.assertIn('200', r['error']['message'])
        # 프롬프트만으로는 들어가도 max_tokens 를 더하면 넘친다
        st, _, r = self.s.chat(messages=[{'role': 'user', 'content': '가' * 150}], max_tokens=100)
        self.assertEqual(st, 400)

    def test_unknown_model(self):
        st, _, r = self.s.chat(model='gpt-x', messages=[{'role': 'user', 'content': 'x'}])
        self.assertEqual(st, 404)
        self.assertEqual(r['error']['code'], 'model_not_found')

    def test_bad_request(self):
        self.assertEqual(self.s.chat(messages='hi')[0], 400)
        self.assertEqual(self.s.chat(messages=[{'role': 'robot', 'content': 'x'}])[0], 400)
        st, _, text = self.s.call('/v1/chat/completions', None, method='POST')
        self.assertEqual(st, 400)

    def test_models(self):
        st, _, text = self.s.call('/v1/models')
        self.assertEqual(st, 200)
        ids = [m['id'] for m in json.loads(text)['data']]
        self.assertEqual(sorted(ids), ['etude-mini', 'etude-slow'])

    def test_json_mode(self):
        s2 = Server(dict(BASE, rules=[{'if': {'last': 'user', 'json': True}, 'say': '{"ok": true}'}, {'if': {'last': 'user'}, 'say': '그냥 글'}]))
        try:
            r = s2.chat(messages=[{'role': 'user', 'content': 'x'}], response_format={'type': 'json_object'})[2]
            self.assertEqual(json.loads(r['choices'][0]['message']['content']), {'ok': True})
            r = s2.chat(messages=[{'role': 'user', 'content': 'x'}])[2]
            self.assertEqual(r['choices'][0]['message']['content'], '그냥 글')
            logs = s2.logs()
            self.assertEqual(logs[-2].get('response_format'), 'json_object')  # 채점이 JSON 모드를 켰는지 본다
            self.assertNotIn('response_format', logs[-1])
        finally:
            s2.close()

    def test_system_match(self):
        s2 = Server(dict(BASE, rules=[{'if': {'system': '존댓말'}, 'say': '네 알겠습니다'}, {'if': {}, 'say': '응'}]))
        try:
            r = s2.chat(messages=[{'role': 'system', 'content': '존댓말로 답하라'}, {'role': 'user', 'content': 'x'}])[2]
            self.assertEqual(r['choices'][0]['message']['content'], '네 알겠습니다')
            r = s2.chat(messages=[{'role': 'user', 'content': 'x'}])[2]
            self.assertEqual(r['choices'][0]['message']['content'], '응')
        finally:
            s2.close()


class KeepAliveTest(unittest.TestCase):
    # SDK 는 연결을 다시 쓴다. 오류 응답 뒤에도 같은 연결의 다음 요청이 바르게 읽혀야 한다
    def test_error_then_ok_on_same_connection(self):
        import http.client
        s = Server(BASE)
        try:
            c = http.client.HTTPConnection('127.0.0.1', s.port, timeout=5)
            body = json.dumps({'model': 'etude-mini', 'messages': [{'role': 'user', 'content': '인사 하자'}]})
            for path, key, want in [('/v1/chat/completions', 'sk-wrong', 401), ('/v1/chat/completions', KEY, 200),
                                    ('/v1/embeddingz', KEY, 404), ('/v1/chat/completions', KEY, 200)]:
                c.request('POST', path, body, {'Content-Type': 'application/json', 'Authorization': f'Bearer {key}'})
                r = c.getresponse(); r.read()
                self.assertEqual(r.status, want, path)
            c.close()
        finally:
            s.close()

    def test_non_string_arguments_is_400(self):
        s = Server(BASE)
        try:
            st, _, e = s.chat(messages=[{'role': 'user', 'content': 'x'},
                                        {'role': 'assistant', 'content': None, 'tool_calls': [{'id': 'c1', 'type': 'function', 'function': {'name': 'f', 'arguments': {'a': 1}}}]},
                                        {'role': 'tool', 'tool_call_id': 'c1', 'content': '1'}])
            self.assertEqual(st, 400)
        finally:
            s.close()


class ToolTest(unittest.TestCase):
    def setUp(self):
        self.s = Server(BASE)

    def tearDown(self):
        self.s.close()

    def test_tool_call_and_round_trip(self):
        msgs = [{'role': 'user', 'content': '부산 날씨 어때?'}]
        st, _, r = self.s.chat(messages=msgs, tools=WEATHER)
        self.assertEqual(st, 200)
        c = r['choices'][0]
        self.assertEqual(c['finish_reason'], 'tool_calls')
        self.assertIsNone(c['message']['content'])
        tc = c['message']['tool_calls'][0]
        self.assertEqual(tc['type'], 'function')
        self.assertEqual(tc['function']['name'], 'get_weather')
        self.assertIsInstance(tc['function']['arguments'], str)  # 인자는 JSON 문자열
        self.assertEqual(json.loads(tc['function']['arguments']), {'city': '부산'})
        msgs += [c['message'], {'role': 'tool', 'tool_call_id': tc['id'], 'content': json.dumps({'temp': 21})}]
        st, _, r = self.s.chat(messages=msgs, tools=WEATHER)
        self.assertEqual(st, 200)
        self.assertEqual(r['choices'][0]['message']['content'], '조회 결과: 21도입니다.')

    def test_no_tools_no_call(self):
        # 도구를 주지 않으면 도구 규칙은 맞지 않는다
        r = self.s.chat(messages=[{'role': 'user', 'content': '서울 날씨'}])[2]
        self.assertEqual(r['choices'][0]['message']['content'], '모르겠습니다.')
        r = self.s.chat(messages=[{'role': 'user', 'content': '서울 날씨'}], tools=WEATHER, tool_choice='none')[2]
        self.assertEqual(r['choices'][0]['message']['content'], '모르겠습니다.')

    def test_parallel_calls_need_every_answer(self):
        r = self.s.chat(messages=[{'role': 'user', 'content': '두 도시'}], tools=WEATHER)[2]
        calls = r['choices'][0]['message']['tool_calls']
        self.assertEqual(len(calls), 2)
        self.assertNotEqual(calls[0]['id'], calls[1]['id'])
        base = [{'role': 'user', 'content': '두 도시'}, r['choices'][0]['message']]
        one = base + [{'role': 'tool', 'tool_call_id': calls[0]['id'], 'content': '{"temp": 1}'}]
        st, _, e = self.s.chat(messages=one, tools=WEATHER)
        self.assertEqual(st, 400)
        self.assertIn(calls[1]['id'], e['error']['message'])
        both = one + [{'role': 'tool', 'tool_call_id': calls[1]['id'], 'content': '{"temp": 2}'}]
        self.assertEqual(self.s.chat(messages=both, tools=WEATHER)[0], 200)

    def test_numbered_tool_results(self):
        # {tool1.키}, {tool2.키}: 마지막에 이어진 tool 답들 가운데 N 번째
        s2 = Server(dict(BASE, rules=[BASE['rules'][3], {'if': {'last': 'tool'}, 'say': '{tool1.temp}/{tool2.temp}/{tool.temp}/{tool3.temp}'}]))
        try:
            r = s2.chat(messages=[{'role': 'user', 'content': '두 도시'}], tools=WEATHER)[2]
            calls = r['choices'][0]['message']['tool_calls']
            msgs = [{'role': 'user', 'content': '두 도시'}, r['choices'][0]['message'],
                    {'role': 'tool', 'tool_call_id': calls[0]['id'], 'content': '{"temp": 1}'},
                    {'role': 'tool', 'tool_call_id': calls[1]['id'], 'content': '{"temp": 2}'}]
            self.assertEqual(s2.chat(messages=msgs, tools=WEATHER)[2]['choices'][0]['message']['content'], '1/2/2/')
        finally:
            s2.close()

    def test_tool_message_without_call(self):
        st, _, e = self.s.chat(messages=[{'role': 'user', 'content': 'x'}, {'role': 'tool', 'tool_call_id': 'call_nope', 'content': '1'}], tools=WEATHER)
        self.assertEqual(st, 400)
        self.assertIn('call_nope', e['error']['message'])

    def test_bad_tool_schema(self):
        st, _, e = self.s.chat(messages=[{'role': 'user', 'content': 'x'}], tools=[{'type': 'function', 'function': {'description': '이름 없음'}}])
        self.assertEqual(st, 400)
        st, _, e = self.s.chat(messages=[{'role': 'user', 'content': 'x'}], tools=[{'type': 'function', 'function': {'name': 'a b'}}])
        self.assertEqual(st, 400)

    def test_tools_count_as_prompt_tokens(self):
        a = self.s.chat(messages=[{'role': 'user', 'content': 'x'}])[2]['usage']['prompt_tokens']
        b = self.s.chat(messages=[{'role': 'user', 'content': 'x'}], tools=WEATHER)[2]['usage']['prompt_tokens']
        self.assertEqual(b - a, fake_llm.count_tokens(json.dumps(WEATHER, ensure_ascii=False)))


class LimitsTest(unittest.TestCase):
    def test_rate_limit(self):
        s = Server(dict(BASE, rate={'requests': 2, 'per_s': 2}))
        try:
            codes = [s.chat(messages=[{'role': 'user', 'content': 'x'}])[0] for _ in range(3)]
            self.assertEqual(codes, [200, 200, 429])
            st, h, e = s.chat(messages=[{'role': 'user', 'content': 'x'}])
            self.assertEqual(e['error']['code'], 'rate_limit_exceeded')
            self.assertTrue(1 <= int(h['Retry-After']) <= 2)
            time.sleep(int(h['Retry-After']) + 0.1)
            self.assertEqual(s.chat(messages=[{'role': 'user', 'content': 'x'}])[0], 200)
        finally:
            s.close()

    def test_fail_first(self):
        s = Server(dict(BASE, fail_first=2))
        try:
            codes = [s.chat(messages=[{'role': 'user', 'content': 'x'}])[0] for _ in range(3)]
            self.assertEqual(codes, [503, 503, 200])
        finally:
            s.close()

    def test_latency(self):
        s = Server(BASE)
        try:
            t = time.time(); s.chat(model='etude-slow', messages=[{'role': 'user', 'content': 'x'}]); d = time.time() - t
            # 첫 토큰 300ms + 토큰당 20ms * '모르겠습니다.'(6토큰)
            self.assertGreaterEqual(d, 0.40)
            self.assertLess(d, 1.5)
        finally:
            s.close()


class StreamTest(unittest.TestCase):
    def test_sse(self):
        s = Server(BASE)
        try:
            st, h, text = s.chat(messages=[{'role': 'user', 'content': '인사'}], temperature=0, stream=True, stream_options={'include_usage': True})
            self.assertEqual(st, 200)
            self.assertTrue(h['Content-Type'].startswith('text/event-stream'))
            lines = [x[6:] for x in text.split('\n') if x.startswith('data: ')]
            self.assertEqual(lines[-1], '[DONE]')
            chunks = [json.loads(x) for x in lines[:-1]]
            self.assertTrue(all(c['object'] == 'chat.completion.chunk' for c in chunks))
            content = ''.join(c['choices'][0]['delta'].get('content') or '' for c in chunks if c['choices'])
            self.assertEqual(content, '안녕하세요 반갑습니다')
            self.assertEqual([c for c in chunks if c['choices']][-1]['choices'][0]['finish_reason'], 'stop')
            self.assertEqual(chunks[-1]['choices'], [])
            self.assertEqual(chunks[-1]['usage']['completion_tokens'], fake_llm.count_tokens('안녕하세요 반갑습니다'))
        finally:
            s.close()


class LogTest(unittest.TestCase):
    def test_request_log(self):
        s = Server(BASE)
        try:
            s.chat(messages=[{'role': 'user', 'content': '인사'}], temperature=0, max_tokens=50)
            s.call('/v1/chat/completions', {'model': 'etude-mini', 'messages': []}, key='sk-wrong')
            logs = s.logs()
            self.assertEqual(len(logs), 2)
            a, b = logs
            self.assertEqual(a['status'], 200)
            self.assertEqual(a['model'], 'etude-mini')
            self.assertEqual(a['max_tokens'], 50)
            s.chat(messages=[{'role': 'user', 'content': '인사'}], max_completion_tokens=40)
            self.assertEqual(s.logs()[-1]['max_tokens'], 40)  # 새 이름도 같은 칸에 남긴다
            self.assertEqual(a['temperature'], 0)
            self.assertEqual(a['messages'][0]['content'], '인사')
            self.assertGreater(a['prompt_tokens'], 0)
            self.assertIn('ms', a)
            self.assertEqual(b['status'], 401)
            self.assertNotIn('sk-wrong', json.dumps(b))  # 키 전체는 남기지 않는다
        finally:
            s.close()


def cos(a, b):
    return sum(x * y for x, y in zip(a, b))


class EmbeddingTest(unittest.TestCase):
    def setUp(self):
        self.s = Server(dict(BASE, synonyms=[['휴가', '연차']]))

    def tearDown(self):
        self.s.close()

    def emb(self, inp, **kw):
        st, _, text = self.s.call('/v1/embeddings', dict({'model': 'etude-embed', 'input': inp}, **kw))
        return st, json.loads(text)

    def test_shape_and_norm(self):
        st, r = self.emb(['휴가 신청 방법', 'disk full'])
        self.assertEqual(st, 200)
        self.assertEqual(r['object'], 'list')
        self.assertEqual([d['index'] for d in r['data']], [0, 1])
        v = r['data'][0]['embedding']
        self.assertEqual(len(v), fake_llm.EMBED_DIM)
        self.assertAlmostEqual(cos(v, v), 1.0, places=5)
        self.assertEqual(r['usage']['prompt_tokens'], fake_llm.count_tokens('휴가 신청 방법') + fake_llm.count_tokens('disk full'))

    def test_single_string_and_repeatable(self):
        a = self.emb('휴가 신청')[1]['data'][0]['embedding']
        b = self.emb('휴가 신청')[1]['data'][0]['embedding']
        self.assertEqual(a, b)

    def test_similar_texts_are_closer(self):
        q, near, far = [d['embedding'] for d in self.emb(['휴가는 언제 신청하나요', '휴가 신청은 일주일 전까지', '디스크 사용량 알림 설정'])[1]['data']]
        self.assertGreater(cos(q, near), cos(q, far))

    def test_synonyms(self):
        a, b, c = [d['embedding'] for d in self.emb(['연차', '휴가', '출장'])[1]['data']]
        self.assertGreater(cos(a, b), 0.99)
        self.assertLess(cos(a, c), 0.5)

    def test_errors(self):
        self.assertEqual(self.emb('x', model='etude-mini')[0], 400)
        self.assertEqual(self.emb([])[0], 400)
        self.assertEqual(self.emb(5)[0], 400)            # 문자열도 배열도 아닌 input 도 연결을 끊지 않고 400
        self.assertEqual(self.emb([1, 2])[0], 400)
        self.assertEqual(self.emb(['a'] * 257)[0], 400)  # 한 요청 256 개 한도
        st, _, _ = self.s.call('/v1/embeddings', {'model': 'etude-embed', 'input': 'x'}, key='bad')
        self.assertEqual(st, 401)

    def test_logged(self):
        self.emb(['a', 'b'])
        rec = self.s.logs()[-1]
        self.assertEqual(rec['path'], '/v1/embeddings')
        self.assertEqual(rec['inputs'], 2)


class RagRuleTest(unittest.TestCase):
    CONF = dict(BASE, rules=[{'if': {'last': 'user'}, 'rag': {'min_overlap': 2, 'none': '자료에서 찾을 수 없습니다.'}}])

    def ask(self, s, ctx, q, where='system'):
        msgs = [{'role': 'system', 'content': '자료만 보고 답한다.\n' + ctx}, {'role': 'user', 'content': q}] if where == 'system' \
            else [{'role': 'user', 'content': ctx + '\n질문: ' + q}]
        return s.chat(messages=msgs, temperature=0)[2]['choices'][0]['message']['content']

    def test_picks_best_line_with_citation(self):
        s = Server(self.CONF)
        try:
            ctx = '[hr-1] 연차 휴가는 입사일 기준으로 매년 15일을 준다.\n[it-7] 비밀번호는 90일마다 바꾼다.'
            self.assertEqual(self.ask(s, ctx, '비밀번호는 며칠마다 바꾸나요?'), '비밀번호는 90일마다 바꾼다. [it-7]')
            self.assertEqual(self.ask(s, ctx, '비밀번호는 며칠마다 바꾸나요?', where='user'), '비밀번호는 90일마다 바꾼다. [it-7]')
        finally:
            s.close()

    def test_no_match(self):
        s = Server(self.CONF)
        try:
            self.assertEqual(self.ask(s, '[hr-1] 연차 휴가는 매년 15일을 준다.', '서버 디스크 증설 절차는?'), '자료에서 찾을 수 없습니다.')
            self.assertEqual(self.ask(s, '', '서버 디스크 증설 절차는?'), '자료에서 찾을 수 없습니다.')
        finally:
            s.close()


if __name__ == '__main__':
    unittest.main()
