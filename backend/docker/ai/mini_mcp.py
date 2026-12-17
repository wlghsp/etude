"""실습용 작은 MCP 서버·클라이언트 (표준 라이브러리만). 명세: docs/specs/spec_ai_category.md
MCP 2026-07-28 개정판의 일부만 따른다: stdio(줄마다 JSON-RPC 2.0 한 개), 요청마다 _meta 에 protocolVersion·clientCapabilities,
server/discover, tools/list, tools/call. initialize 핸드셰이크는 이 개정판에서 없어졌으므로 받지 않는다(-32601).
리소스·프롬프트·구독·여러 번 주고받는 요청(MRTR)은 없다. 실습 서버 파일이 Server 에 도구를 달아 serve() 를 부른다.
"""
import json
import os
import subprocess
import sys
import time

PROTOCOL = '2026-07-28'
META_VERSION = 'io.modelcontextprotocol/protocolVersion'
META_CAPS = 'io.modelcontextprotocol/clientCapabilities'
META_CLIENT = 'io.modelcontextprotocol/clientInfo'
META_SERVER = 'io.modelcontextprotocol/serverInfo'
DEFAULT_LOG = '/var/log/etude-ai/mcp.jsonl'


class ToolError(Exception):
    """도구 실행 오류: 결과에 isError true 로 담겨 모델이 보고 고칠 수 있다(프로토콜 오류와 다르다)."""


class Server:
    def __init__(self, name, version='1.0.0', instructions=None, log=DEFAULT_LOG):
        self.info = {'name': name, 'version': version}
        self.instructions = instructions
        self.log_path = log
        self.tools = {}  # 이름 → (정의, 함수). 넣은 순서대로 늘 같은 순서로 돌려준다

    def tool(self, name, description, properties=None, required=()):
        def deco(fn):
            schema = {'type': 'object', 'properties': properties or {}, 'required': list(required)}
            if not properties:
                schema = {'type': 'object', 'additionalProperties': False}
            self.tools[name] = ({'name': name, 'description': description, 'inputSchema': schema}, fn)
            return fn
        return deco

    # ---- 메시지 하나 처리 (응답 dict, 알림이면 None)
    def handle(self, msg):
        rid = msg.get('id') if isinstance(msg, dict) else None
        if not isinstance(msg, dict) or msg.get('jsonrpc') != '2.0' or not isinstance(msg.get('method'), str):
            return self._error(rid, -32600, 'Invalid Request')
        method = msg['method']
        if 'id' not in msg:
            self._log({'method': method, 'notification': True})
            return None
        if rid is None:
            return self._error(None, -32600, 'Invalid Request: id must not be null')
        params = msg.get('params') or {}
        if not isinstance(params, dict):
            return self._error(rid, -32602, 'Invalid params: params must be an object')
        meta = params.get('_meta') or {}
        client = meta.get(META_CLIENT) if isinstance(meta, dict) else None
        rec = {'id': rid, 'method': method, 'client': client.get('name') if isinstance(client, dict) else None}
        missing = [k for k in (META_VERSION, META_CAPS) if not isinstance(meta, dict) or k not in meta]
        if missing:
            return self._error(rid, -32602, f'Invalid params: missing required _meta field(s): {", ".join(missing)}', rec=rec)
        if meta[META_VERSION] != PROTOCOL:
            return self._error(rid, -32022, 'Unsupported protocol version',
                               {'supported': [PROTOCOL], 'requested': meta[META_VERSION]}, rec=rec)
        if method == 'server/discover':
            res = {'supportedVersions': [PROTOCOL], 'capabilities': {'tools': {}}, 'ttlMs': 3600000, 'cacheScope': 'public'}
            if self.instructions:
                res['instructions'] = self.instructions
            return self._result(rid, res, rec)
        if method == 'tools/list':
            return self._result(rid, {'tools': [d for d, _ in self.tools.values()], 'ttlMs': 300000, 'cacheScope': 'public'}, rec)
        if method == 'tools/call':
            name, args = params.get('name'), params.get('arguments', {})
            rec.update(tool=name, args=args)
            if name not in self.tools:
                return self._error(rid, -32602, f'Unknown tool: {name}', rec=rec)
            if not isinstance(args, dict):
                return self._error(rid, -32602, 'Invalid params: arguments must be an object', rec=rec)
            definition, fn = self.tools[name]
            need = [k for k in definition['inputSchema'].get('required', []) if k not in args]
            if need:  # 입력 검사 실패는 도구 실행 오류(isError)로 돌려준다: 모델이 고쳐서 다시 부를 수 있게
                return self._result(rid, _text_result(f'missing argument(s): {", ".join(need)}', True), rec, is_error=True)
            try:
                out = fn(**args)
            except TypeError as e:
                return self._result(rid, _text_result(f'invalid arguments: {e}', True), rec, is_error=True)
            except Exception as e:  # ToolError 와 그 밖의 예외 모두 결과의 isError 로
                return self._result(rid, _text_result(str(e), True), rec, is_error=True)
            if isinstance(out, (dict, list)):
                res = _text_result(json.dumps(out, ensure_ascii=False), False)
                res['structuredContent'] = out
            else:
                res = _text_result(str(out), False)
            return self._result(rid, res, rec)
        return self._error(rid, -32601, f'Method not found: {method}', rec=rec)

    def _result(self, rid, res, rec, is_error=False):
        res = dict(resultType='complete', **res)
        res.setdefault('_meta', {})[META_SERVER] = self.info
        rec['ok'] = not is_error
        self._log(rec)
        return {'jsonrpc': '2.0', 'id': rid, 'result': res}

    def _error(self, rid, code, message, data=None, rec=None):
        err = {'code': code, 'message': message}
        if data is not None:
            err['data'] = data
        self._log(dict(rec or {'id': rid}, error=code))
        return {'jsonrpc': '2.0', 'id': rid, 'error': err}

    def _log(self, rec):
        if not self.log_path:
            return
        try:
            os.makedirs(os.path.dirname(self.log_path), exist_ok=True)
            with open(self.log_path, 'a') as f:
                f.write(json.dumps(dict(rec, server=self.info['name'], t=round(time.time(), 3)), ensure_ascii=False) + '\n')
        except OSError:
            pass

    # ---- stdio: 한 줄에 메시지 하나. 응답도 한 줄. 로그·디버그는 stderr 로만
    def serve(self, stdin=None, stdout=None):
        stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
        for line in stdin:
            line = line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except ValueError:
                resp = self._error(None, -32700, 'Parse error')
            else:
                try:
                    resp = self.handle(msg)
                except Exception as e:  # 이상한 요청 하나로 서버가 끝나지 않게 한다
                    rid = msg.get('id') if isinstance(msg, dict) else None
                    resp = self._error(rid, -32603, f'Internal error: {e}')
            if resp is not None:
                stdout.write(json.dumps(resp, ensure_ascii=False) + '\n')
                stdout.flush()


def _text_result(text, is_error):
    return {'content': [{'type': 'text', 'text': text}], 'isError': is_error}


class McpError(Exception):
    def __init__(self, error):
        super().__init__(f"{error.get('code')}: {error.get('message')}")
        self.error = error


class StdioClient:
    """MCP 서버 프로그램을 자식 프로세스로 띄우고 stdio 로 요청한다. 요청마다 _meta 를 붙인다."""

    def __init__(self, cmd, name='etude-lab-client'):
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        self.name, self.next_id = name, 1

    def request(self, method, params=None):
        params = dict(params or {})
        params['_meta'] = {META_VERSION: PROTOCOL, META_CAPS: {}, META_CLIENT: {'name': self.name, 'version': '1.0.0'}}
        rid, self.next_id = self.next_id, self.next_id + 1
        self.proc.stdin.write(json.dumps({'jsonrpc': '2.0', 'id': rid, 'method': method, 'params': params}, ensure_ascii=False) + '\n')
        self.proc.stdin.flush()
        line = self.proc.stdout.readline()
        if not line:
            raise McpError({'code': None, 'message': 'server closed the connection'})
        resp = json.loads(line)
        if 'error' in resp:
            raise McpError(resp['error'])
        return resp['result']

    def list_tools(self):
        return self.request('tools/list')['tools']

    def call_tool(self, name, arguments):
        return self.request('tools/call', {'name': name, 'arguments': arguments})

    def close(self):
        if self.proc.stdin:
            self.proc.stdin.close()
        self.proc.wait(timeout=5)
        if self.proc.stdout:
            self.proc.stdout.close()
