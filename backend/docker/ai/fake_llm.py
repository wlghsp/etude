#!/usr/bin/env python3
# 실습용 가짜 LLM 서버 (docs/specs/spec_ai_category.md). OpenAI Chat Completions API 의 일부를 흉내 낸다.
# 진짜 모델이 아니다: 답은 설정 파일의 규칙(rules)으로 정해져 늘 같고, 그래서 채점이 흔들리지 않는다.
# 표준 라이브러리만 쓴다. 실행: python3 fake_llm.py --config /srv/lab/llm.json [--port 8080] [--log 파일]
import argparse, hashlib, json, math, os, random, re, threading, time, uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# 토큰 규칙(이 실습 서버만의 단순한 규칙): 영어 단어 하나, 한글 글자 하나, 숫자 한 자리, 그 밖의 기호 하나가 각각 토큰 하나
_TOKEN = re.compile(r'[A-Za-z]+|[0-9]|[가-힣]|[^\sA-Za-z0-9가-힣]')
EMBED_DIM = 128    # 임베딩 길이
_FEAT = re.compile(r'[a-z]+|[0-9]+|[가-힣]+')
MSG_OVERHEAD = 3    # 메시지마다 붙는 토큰(역할 표시 등)
REPLY_OVERHEAD = 3  # 답을 시작하는 표시
DEFAULT_CONF = {
    'keys': ['sk-etude-local'],
    'models': {'etude-mini': {'context': 2048}, 'etude-large': {'context': 8192}},
    'embed_models': ['etude-embed'],
    'synonyms': [],   # [['휴가', '연차'], ...] 같은 무리의 낱말은 첫 낱말로 바꿔 센다(임베딩·rag 규칙)
    'rules': [],
    'fallback': '죄송합니다. 그 질문에는 답할 수 없습니다.',
}


def count_tokens(text):
    return len(_TOKEN.findall(text or ''))


def features(text, synonyms=()):
    """임베딩·rag 규칙이 쓰는 특징: 영어 낱말(소문자), 숫자 묶음, 한글은 두 글자씩(한 글자면 그대로)."""
    text = (text or '').lower()
    for group in synonyms:
        for w in group[1:]:
            text = text.replace(w.lower(), group[0].lower())
    out = []
    for m in _FEAT.findall(text):
        if '가' <= m[0] <= '힣':
            out += [m] if len(m) == 1 else [m[i:i + 2] for i in range(len(m) - 1)]
        else:
            out.append(m)
    return out


def embed(text, synonyms=()):
    """특징마다 해시로 칸을 골라 더하고 길이 1 로 맞춘다. 같은 글은 늘 같은 벡터, 특징이 많이 겹칠수록 코사인 유사도가 크다."""
    v = [0.0] * EMBED_DIM
    for f in features(text, synonyms):
        h = hashlib.sha256(f.encode()).digest()
        v[int.from_bytes(h[:4], 'big') % EMBED_DIM] += 1.0 if h[4] & 1 else -1.0
    n = math.sqrt(sum(x * x for x in v))
    return [round(x / n, 6) for x in v] if n else v


def cut_tokens(text, n):
    """앞에서 n 토큰까지만 남긴다 (토큰 사이의 공백은 그대로)."""
    ms = list(_TOKEN.finditer(text))
    return text if len(ms) <= n else text[:ms[n - 1].end()] if n > 0 else ''


def split_tokens(text):
    """스트리밍 조각: 토큰마다 앞의 공백을 붙여 자른다. 이어 붙이면 원문과 같다."""
    out, last = [], 0
    for m in _TOKEN.finditer(text):
        out.append(text[last:m.end()]); last = m.end()
    if last < len(text):
        if out: out[-1] += text[last:]
        else: out.append(text[last:])
    return out


class ApiError(Exception):
    def __init__(self, status, code, message, etype='invalid_request_error', headers=None):
        super().__init__(message)
        self.status, self.code, self.message, self.etype, self.headers = status, code, message, etype, headers or {}


def _text(content):
    if content is None:
        return ''
    if isinstance(content, str):
        return content
    if isinstance(content, list):  # [{type: text, text: ...}]
        return ''.join(p.get('text', '') for p in content if isinstance(p, dict))
    raise ApiError(400, 'invalid_value', 'message content must be a string or an array of text parts')


def _tool_names(tools):
    if tools is None:
        return []
    if not isinstance(tools, list):
        raise ApiError(400, 'invalid_value', "'tools' must be an array")
    names = []
    for i, t in enumerate(tools):
        f = t.get('function') if isinstance(t, dict) else None
        if not isinstance(t, dict) or t.get('type') != 'function' or not isinstance(f, dict):
            raise ApiError(400, 'invalid_value', f"tools[{i}] must be {{'type': 'function', 'function': {{...}}}}")
        name = f.get('name')
        if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', name):
            raise ApiError(400, 'invalid_value', f"tools[{i}].function.name must match ^[a-zA-Z0-9_-]{{1,64}}$")
        if 'parameters' in f and not (isinstance(f['parameters'], dict) and f['parameters'].get('type') == 'object'):
            raise ApiError(400, 'invalid_value', f"tools[{i}].function.parameters must be a JSON Schema object with type 'object'")
        names.append(name)
    return names


def _check_messages(msgs):
    """대화 기록의 모양을 진짜 API 처럼 검사한다: 도구 호출에는 그 id 마다 tool 답이 바로 뒤따라야 한다."""
    if not isinstance(msgs, list) or not msgs:
        raise ApiError(400, 'invalid_value', "'messages' must be a non-empty array")
    pending = []
    for i, m in enumerate(msgs):
        if not isinstance(m, dict) or m.get('role') not in ('system', 'developer', 'user', 'assistant', 'tool'):
            raise ApiError(400, 'invalid_value', f"messages[{i}].role must be one of system, developer, user, assistant, tool")
        role = m['role']
        _text(m.get('content'))
        if role == 'tool':
            tid = m.get('tool_call_id')
            if tid not in pending:
                raise ApiError(400, 'invalid_value', f"messages[{i}]: tool message with tool_call_id '{tid}' must be a response to a preceding assistant message with 'tool_calls'")
            pending.remove(tid)
            continue
        if pending:
            raise ApiError(400, 'invalid_value', f"An assistant message with 'tool_calls' must be followed by tool messages responding to each 'tool_call_id'. Missing: {', '.join(pending)}")
        if role == 'assistant' and m.get('tool_calls'):
            for c in m['tool_calls']:
                f = c.get('function') if isinstance(c, dict) else None
                if not c.get('id') if isinstance(c, dict) else True:
                    raise ApiError(400, 'invalid_value', f"messages[{i}].tool_calls items need 'id' and 'function'")
                if not isinstance(f, dict) or not isinstance(f.get('name'), str) or not isinstance(f.get('arguments'), str):
                    raise ApiError(400, 'invalid_value', f"messages[{i}].tool_calls[].function needs string 'name' and string 'arguments' (JSON text)")
                pending.append(c['id'])
    if pending:
        raise ApiError(400, 'invalid_value', f"An assistant message with 'tool_calls' must be followed by tool messages responding to each 'tool_call_id'. Missing: {', '.join(pending)}")


def _fill(tpl, groups, tools):
    """규칙 글의 자리 채우기: {1} 정규식 묶음, {tool} 마지막 tool 답 전체, {tool.키} 그 JSON 의 값,
    {toolN.키} 대화 끝에 이어진 tool 답들 가운데 N 번째(1부터)의 값. tools: 대화 끝에 이어진 tool 답 글 목록."""
    def rep(m):
        k = m.group(1)
        if k.isdigit():
            i = int(k)
            return groups[i - 1] if 0 < i <= len(groups) and groups[i - 1] is not None else ''
        head, *path = k.split('.')
        n = int(head[4:]) if head[4:] else len(tools)
        if not 0 < n <= len(tools):
            return ''
        text = tools[n - 1]
        if not path:
            return text
        try:
            v = json.loads(text)
            for part in path:
                v = v[part] if isinstance(v, dict) else v[int(part)]
            return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
        except Exception:
            return ''
    if isinstance(tpl, str):
        return re.sub(r'\{(\d+|tool\d*(?:\.[A-Za-z0-9_]+)*)\}', rep, tpl)
    if isinstance(tpl, dict):
        return {k: _fill(v, groups, tools) for k, v in tpl.items()}
    if isinstance(tpl, list):
        return [_fill(v, groups, tools) for v in tpl]
    return tpl


class Brain:
    def __init__(self, conf_path, log_path):
        conf = dict(DEFAULT_CONF)
        if conf_path and os.path.exists(conf_path):
            with open(conf_path) as f:
                conf.update(json.load(f))
        self.conf, self.log_path = conf, log_path
        self.lock = threading.Lock()
        self.hits = {}       # 키 → 최근 요청 시각들 (요청 한도)
        self.served = 0      # fail_first 를 센다

    # ---- 규칙 고르기
    def decide(self, msgs, tools, tool_choice, json_mode):
        last = msgs[-1]
        system = '\n'.join(_text(m.get('content')) for m in msgs if m['role'] in ('system', 'developer'))
        last_text = _text(last.get('content'))
        tool_texts = []  # 대화 끝에 이어진 tool 답들 (병렬 호출이면 여러 개)
        for m in reversed(msgs):
            if m['role'] != 'tool':
                break
            tool_texts.insert(0, _text(m.get('content')))
        use_tools = bool(tools) and tool_choice != 'none'
        for rule in self.conf.get('rules', []):
            cond, groups = rule.get('if', {}), ()
            if 'last' in cond and cond['last'] != last['role']:
                continue
            if cond.get('json') is not None and bool(cond['json']) != json_mode:
                continue
            if 'system' in cond and not re.search(cond['system'], system):
                continue
            if 'match' in cond:
                mm = re.search(cond['match'], last_text)
                if not mm:
                    continue
                groups = mm.groups()
            if 'rag' in rule:
                return self.ground(msgs, rule['rag']), None
            if 'call' in rule:
                need = cond.get('tools') or [c['name'] for c in rule['call']]
                if not use_tools or any(n not in tools for n in need):
                    continue
                return None, [_fill(c, groups, tool_texts) for c in rule['call']]
            if cond.get('tools') and (not use_tools or any(n not in tools for n in cond['tools'])):
                continue
            return _fill(rule.get('say', ''), groups, tool_texts), None
        return self.conf.get('fallback', DEFAULT_CONF['fallback']), None

    def ground(self, msgs, opt):
        """자료 근거 답: 메시지 안의 "[출처] 문장" 줄 가운데 질문과 특징이 가장 많이 겹치는 문장을 출처와 함께 답한다.
        가장 많이 겹친 수가 min_overlap 보다 작으면 none 글로 답한다(자료에 없으면 지어내지 않는 모델 흉내)."""
        syn = self.conf.get('synonyms', [])
        line_re = re.compile(r'^\s*\[([^\]\s]+)\]\s*(.+?)\s*$')
        ctx = []
        for m in msgs:
            if m['role'] in ('system', 'developer', 'user'):
                ctx += [x.groups() for x in map(line_re.match, _text(m.get('content')).split('\n')) if x]
        q = '\n'.join(x for x in _text(msgs[-1].get('content')).split('\n') if not line_re.match(x))
        qf = set(features(q, syn))
        best, score = None, 0
        for src, sent in ctx:
            n = len(qf & set(features(sent, syn)))
            if n > score:
                best, score = (src, sent), n
        if best is None or score < int(opt.get('min_overlap', 2)):
            return opt.get('none', '자료에서 찾을 수 없습니다.')
        return f'{best[1]} [{best[0]}]'

    def embeddings(self, body):
        if not isinstance(body, dict):
            raise ApiError(400, 'invalid_json', 'request body must be a JSON object')
        model = body.get('model')
        if model not in self.conf.get('embed_models', []):
            raise ApiError(400, 'invalid_model', f"'{model}' is not an embedding model. Use one of: {', '.join(self.conf.get('embed_models', []))}")
        inp = body.get('input')
        items = [inp] if isinstance(inp, str) else inp
        if not isinstance(items, list) or not items or not all(isinstance(x, str) and x for x in items):
            raise ApiError(400, 'invalid_value', "'input' must be a non-empty string or a non-empty array of non-empty strings")
        if len(items) > 256:
            raise ApiError(400, 'invalid_value', "'input' can hold at most 256 items")
        syn = self.conf.get('synonyms', [])
        toks = sum(count_tokens(x) for x in items)
        return {'object': 'list', 'model': model, 'usage': {'prompt_tokens': toks, 'total_tokens': toks},
                'data': [{'object': 'embedding', 'index': i, 'embedding': embed(x, syn)} for i, x in enumerate(items)]}

    def check_rate(self, key):
        rate = self.conf.get('rate')
        if not rate:
            return
        n, per = int(rate['requests']), float(rate['per_s'])
        now = time.time()
        with self.lock:
            q = [t for t in self.hits.get(key, []) if now - t < per]
            if len(q) >= n:
                wait = max(1, math.ceil(per - (now - q[0])))
                self.hits[key] = q
                raise ApiError(429, 'rate_limit_exceeded', f'Rate limit reached: {n} requests per {per:g}s. Please try again in {wait}s.',
                               'rate_limit_error', {'Retry-After': str(wait), 'x-ratelimit-remaining-requests': '0'})
            q.append(now)
            self.hits[key] = q

    def check_fault(self):
        with self.lock:
            self.served += 1
            if self.served <= int(self.conf.get('fail_first', 0)):
                raise ApiError(503, 'overloaded', 'The server is overloaded. Please retry.', 'server_error')

    # ---- 요청 처리 (status, headers, body 또는 스트림 조각 목록, 기록용 정보)
    def chat(self, body):
        if not isinstance(body, dict):
            raise ApiError(400, 'invalid_json', 'request body must be a JSON object')
        model = body.get('model')
        models = self.conf['models']
        if not model:
            raise ApiError(400, 'missing_required_parameter', "you must provide a 'model' parameter")
        if model not in models:
            raise ApiError(404, 'model_not_found', f"The model '{model}' does not exist", 'invalid_request_error')
        msgs = body.get('messages')
        _check_messages(msgs)
        tools = _tool_names(body.get('tools'))
        rf = body.get('response_format') or {}
        json_mode = isinstance(rf, dict) and rf.get('type') in ('json_object', 'json_schema')
        max_tokens = body.get('max_completion_tokens', body.get('max_tokens'))
        if max_tokens is not None and (not isinstance(max_tokens, int) or max_tokens < 1):
            raise ApiError(400, 'invalid_value', "'max_tokens' must be a positive integer")
        temp = body.get('temperature', 1)
        if not isinstance(temp, (int, float)) or not 0 <= temp <= 2:
            raise ApiError(400, 'invalid_value', "'temperature' must be between 0 and 2")
        prompt = REPLY_OVERHEAD + sum(MSG_OVERHEAD + count_tokens(_text(m.get('content'))) +
                                      sum(count_tokens(c['function'].get('name', '') + c['function'].get('arguments', '')) for c in m.get('tool_calls') or [])
                                      for m in msgs)
        if body.get('tools'):
            prompt += count_tokens(json.dumps(body['tools'], ensure_ascii=False))
        ctx = int(models[model].get('context', 2048))
        if prompt + (max_tokens or 0) > ctx:
            raise ApiError(400, 'context_length_exceeded',
                           f"This model's maximum context length is {ctx} tokens. However, you requested {prompt + (max_tokens or 0)} tokens "
                           f"({prompt} in the messages, {max_tokens or 0} in the completion). Please reduce the length of the messages or completion.")
        say, calls = self.decide(msgs, tools, body.get('tool_choice', 'auto'), json_mode)
        finish = 'stop'
        tool_calls = None
        if calls is not None:
            tool_calls = [{'id': 'call_' + uuid.uuid4().hex[:24], 'type': 'function',
                           'function': {'name': c['name'], 'arguments': json.dumps(c.get('arguments', {}), ensure_ascii=False)}} for c in calls]
            completion = sum(count_tokens(c['function']['name'] + c['function']['arguments']) for c in tool_calls)
            content, finish = None, 'tool_calls'
        else:
            if isinstance(say, list):  # 후보 여러 개: temperature 0 이면 늘 첫째, 아니면 무작위(seed 를 주면 그 값으로 고정)
                rng = random.Random(body['seed']) if 'seed' in body else random
                say = say[0] if temp == 0 else rng.choice(say)
            content = say
            if max_tokens is not None and count_tokens(content) > max_tokens:
                content, finish = cut_tokens(content, max_tokens), 'length'
            completion = count_tokens(content)
        usage = {'prompt_tokens': prompt, 'completion_tokens': completion, 'total_tokens': prompt + completion}
        msg = {'role': 'assistant', 'content': content}
        if tool_calls:
            msg['tool_calls'] = tool_calls
        m = models[model]
        return dict(id='chatcmpl-' + uuid.uuid4().hex[:24], created=int(time.time()), model=model, msg=msg, finish=finish, usage=usage,
                    ttft=m.get('ttft_ms', 0) / 1000, tok=m.get('tok_ms', 0) / 1000, json_mode=json_mode, max_tokens=max_tokens, temperature=temp)

    def log(self, rec):
        if not self.log_path:
            return
        with self.lock, open(self.log_path, 'a') as f:
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    brain: Brain = None

    def log_message(self, *a):
        pass

    def _send(self, status, obj, headers=None):
        data = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(data)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def _read_raw(self):
        # 오류로 일찍 답하더라도 본문은 먼저 다 읽는다. 남은 본문이 같은 연결의 다음 요청으로 읽히지 않게(SDK 는 연결을 다시 쓴다)
        n = int(self.headers.get('Content-Length') or 0)
        self._raw = self.rfile.read(n) if n > 0 else b''

    def _body(self):
        try:
            return json.loads(self._raw or b'null')
        except ValueError:
            raise ApiError(400, 'invalid_json', 'We could not parse the JSON body of your request.')

    def _key(self):
        auth = self.headers.get('Authorization', '')
        key = auth[7:].strip() if auth.startswith('Bearer ') else ''
        keys = self.brain.conf.get('keys') or []
        if keys and key not in keys:
            raise ApiError(401, 'invalid_api_key', 'Incorrect API key provided.' if key else 'You did not provide an API key.', 'authentication_error')
        return key

    def do_GET(self):
        path = self.path.split('?')[0]
        if path == '/health':
            return self._send(200, {'status': 'ok'})
        if path == '/v1/models':
            try:
                self._key()
            except ApiError as e:
                return self._send(e.status, {'error': {'message': e.message, 'type': e.etype, 'code': e.code}}, e.headers)
            return self._send(200, {'object': 'list', 'data': [{'id': k, 'object': 'model', 'owned_by': 'etude', 'context_window': v.get('context', 2048)}
                                                              for k, v in self.brain.conf['models'].items()]})
        self._send(404, {'error': {'message': f'Unknown path {path}', 'type': 'invalid_request_error', 'code': 'not_found'}})

    def do_POST(self):
        path = self.path.split('?')[0]
        t0 = time.time()
        rec = {'t': round(t0, 3), 'path': path}
        logged = []

        def write_log():
            # 응답을 다 보내기 전에 남긴다: 학습자·채점이 응답을 받자마자 기록을 읽어도 그 줄이 있게
            if path in ('/v1/chat/completions', '/v1/embeddings') and not logged:
                rec['ms'] = round((time.time() - t0) * 1000)
                self.brain.log(rec)
                logged.append(1)
        self._read_raw()
        try:
            if path == '/tokenize':
                body = self._body() or {}
                text = body.get('text', '') if isinstance(body, dict) else ''
                return self._send(200, {'count': count_tokens(text), 'tokens': _TOKEN.findall(text)})
            if path == '/v1/embeddings':
                key = self._key()
                rec['key'] = ('…' + key[-4:]) if key else ''
                body = self._body()
                if isinstance(body, dict):
                    rec['model'] = body.get('model')
                    inp = body.get('input')
                    if isinstance(inp, (str, list)):
                        rec['inputs'] = 1 if isinstance(inp, str) else len(inp)
                self.brain.check_rate(key)
                out = self.brain.embeddings(body)
                rec.update(status=200, prompt_tokens=out['usage']['prompt_tokens'])
                write_log()
                return self._send(200, out)
            if path != '/v1/chat/completions':
                raise ApiError(404, 'not_found', f'Unknown path {path}')
            key = self._key()
            rec['key'] = ('…' + key[-4:]) if key else ''
            body = self._body()
            if isinstance(body, dict):
                rec.update({k: body.get(k) for k in ('model', 'temperature', 'max_tokens', 'stream', 'seed') if k in body})
                if 'max_completion_tokens' in body:  # 새 이름도 같은 칸에 남긴다(서버는 둘을 같게 다룬다)
                    rec['max_tokens'] = body['max_completion_tokens']
                rec['messages'] = body.get('messages')
                rf = body.get('response_format')
                if isinstance(rf, dict) and rf.get('type'):
                    rec['response_format'] = rf['type']
                if body.get('tools'):
                    rec['tools'] = [t.get('function', {}).get('name') for t in body['tools'] if isinstance(t, dict)]
            self.brain.check_rate(key)
            self.brain.check_fault()
            r = self.brain.chat(body)
            rec.update(status=200, prompt_tokens=r['usage']['prompt_tokens'], completion_tokens=r['usage']['completion_tokens'], finish_reason=r['finish'])
            if body.get('stream'):
                self._stream(r, (body.get('stream_options') or {}).get('include_usage'), write_log)
            else:
                time.sleep(r['ttft'] + r['tok'] * r['usage']['completion_tokens'])
                write_log()
                self._send(200, {'id': r['id'], 'object': 'chat.completion', 'created': r['created'], 'model': r['model'],
                                 'choices': [{'index': 0, 'message': r['msg'], 'logprobs': None, 'finish_reason': r['finish']}], 'usage': r['usage']})
        except ApiError as e:
            rec['status'] = e.status
            rec['error'] = e.code
            write_log()
            self._send(e.status, {'error': {'message': e.message, 'type': e.etype, 'param': None, 'code': e.code}}, e.headers)
        except (BrokenPipeError, ConnectionResetError):
            rec['status'] = 499
        finally:
            write_log()

    def _stream(self, r, include_usage, before_done):
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream; charset=utf-8')
        self.send_header('Cache-Control', 'no-cache')
        self.send_header('Connection', 'close')
        self.end_headers()
        self.close_connection = True

        def chunk(delta, finish=None, usage=None, empty=False):
            c = {'id': r['id'], 'object': 'chat.completion.chunk', 'created': r['created'], 'model': r['model'],
                 'choices': [] if empty else [{'index': 0, 'delta': delta, 'logprobs': None, 'finish_reason': finish}]}
            if usage is not None:
                c['usage'] = usage
            self.wfile.write(('data: ' + json.dumps(c, ensure_ascii=False) + '\n\n').encode())
            self.wfile.flush()

        chunk({'role': 'assistant', 'content': ''})
        time.sleep(r['ttft'])
        msg = r['msg']
        if msg.get('tool_calls'):
            chunk({'tool_calls': [dict(c, index=i) for i, c in enumerate(msg['tool_calls'])]})
        else:
            for i, piece in enumerate(split_tokens(msg['content'])):
                if i:
                    time.sleep(r['tok'])
                chunk({'content': piece})
        chunk({}, r['finish'])
        if include_usage:
            chunk(None, usage=r['usage'], empty=True)
        before_done()
        self.wfile.write(b'data: [DONE]\n\n')
        self.wfile.flush()


def make_server(host, port, conf_path, log_path):
    brain = Brain(conf_path, log_path)
    handler = type('H', (Handler,), {'brain': brain})
    return ThreadingHTTPServer((host, port), handler)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='실습용 가짜 LLM 서버')
    ap.add_argument('--config', default='/srv/lab/llm.json')
    ap.add_argument('--host', default='127.0.0.1')
    ap.add_argument('--port', type=int, default=8080)
    ap.add_argument('--log', default='/var/log/etude-ai/requests.jsonl')
    a = ap.parse_args()
    os.makedirs(os.path.dirname(a.log), exist_ok=True)
    srv = make_server(a.host, a.port, a.config, a.log)
    srv.daemon_threads = True
    srv.serve_forever()
