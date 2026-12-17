"""mini_mcp.py 테스트: python3 -m unittest backend/docker/ai/test_mini_mcp.py"""
import io
import json
import os
import sys
import tempfile
import textwrap
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mini_mcp  # noqa: E402

META = {'_meta': {mini_mcp.META_VERSION: mini_mcp.PROTOCOL, mini_mcp.META_CAPS: {}}}


def make(log=None):
    s = mini_mcp.Server('lab', instructions='실습 서버', log=log)

    @s.tool('add', '두 수를 더한다', {'a': {'type': 'number'}, 'b': {'type': 'number'}}, ['a', 'b'])
    def add(a, b):
        return {'sum': a + b}

    @s.tool('hello', '인사', {'name': {'type': 'string'}}, ['name'])
    def hello(name):
        if name == 'x':
            raise mini_mcp.ToolError('name x is not allowed')
        return f'hello {name}'

    @s.tool('now', '시각')
    def now():
        return '12:00'
    return s


def req(method, params=None, rid=1, meta=True):
    p = dict(params or {})
    if meta:
        p.update(META)
    return {'jsonrpc': '2.0', 'id': rid, 'method': method, 'params': p}


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.s = make()

    def test_discover(self):
        r = self.s.handle(req('server/discover'))['result']
        self.assertEqual(r['resultType'], 'complete')
        self.assertEqual(r['supportedVersions'], ['2026-07-28'])
        self.assertIn('tools', r['capabilities'])
        self.assertEqual(r['_meta'][mini_mcp.META_SERVER]['name'], 'lab')
        self.assertIn('ttlMs', r)
        self.assertIn(r['cacheScope'], ('public', 'private'))

    def test_list_in_order(self):
        r = self.s.handle(req('tools/list'))['result']
        self.assertEqual([t['name'] for t in r['tools']], ['add', 'hello', 'now'])
        self.assertEqual(r['tools'][0]['inputSchema']['required'], ['a', 'b'])
        self.assertEqual(r['tools'][2]['inputSchema'], {'type': 'object', 'additionalProperties': False})
        self.assertEqual(r['resultType'], 'complete')

    def test_call_structured_and_text(self):
        r = self.s.handle(req('tools/call', {'name': 'add', 'arguments': {'a': 2, 'b': 3}}))['result']
        self.assertFalse(r['isError'])
        self.assertEqual(r['structuredContent'], {'sum': 5})
        self.assertEqual(json.loads(r['content'][0]['text']), {'sum': 5})
        r = self.s.handle(req('tools/call', {'name': 'hello', 'arguments': {'name': 'kim'}}))['result']
        self.assertEqual(r['content'], [{'type': 'text', 'text': 'hello kim'}])
        self.assertNotIn('structuredContent', r)

    def test_tool_errors_are_results(self):
        r = self.s.handle(req('tools/call', {'name': 'hello', 'arguments': {'name': 'x'}}))['result']
        self.assertTrue(r['isError'])
        self.assertIn('not allowed', r['content'][0]['text'])
        r = self.s.handle(req('tools/call', {'name': 'add', 'arguments': {'a': 1}}))['result']
        self.assertTrue(r['isError'])
        self.assertIn('b', r['content'][0]['text'])
        r = self.s.handle(req('tools/call', {'name': 'now', 'arguments': {'zzz': 1}}))['result']
        self.assertTrue(r['isError'])

    def test_protocol_errors(self):
        self.assertEqual(self.s.handle(req('tools/call', {'name': 'nope', 'arguments': {}}))['error']['code'], -32602)
        self.assertEqual(self.s.handle(req('tools/list', meta=False))['error']['code'], -32602)
        e = self.s.handle(req('tools/list', {'_meta': {mini_mcp.META_VERSION: '2025-11-25', mini_mcp.META_CAPS: {}}}, meta=False))['error']
        self.assertEqual(e['code'], -32022)
        self.assertEqual(e['data'], {'supported': ['2026-07-28'], 'requested': '2025-11-25'})
        # 이 개정판에는 initialize 가 없다
        self.assertEqual(self.s.handle(req('initialize'))['error']['code'], -32601)
        self.assertEqual(self.s.handle({'id': 3, 'method': 'tools/list'})['error']['code'], -32600)
        self.assertEqual(self.s.handle(req('tools/call', {'name': 'add', 'arguments': [1]}))['error']['code'], -32602)

    def test_odd_meta_does_not_crash(self):
        # clientInfo 가 객체가 아니어도 서버는 죽지 않고 답한다
        r = self.s.handle(req('tools/list', {'_meta': {**META['_meta'], mini_mcp.META_CLIENT: 'me'}}, meta=False))
        self.assertIn('result', r)
        inp = io.StringIO(json.dumps([1, 2]) + '\n' + json.dumps(req('tools/list', rid=2)) + '\n')
        out = io.StringIO()
        self.s.serve(inp, out)
        lines = [json.loads(x) for x in out.getvalue().splitlines()]
        self.assertEqual(lines[0]['error']['code'], -32600)
        self.assertEqual(lines[1]['id'], 2)

    def test_notification_no_reply(self):
        self.assertIsNone(self.s.handle({'jsonrpc': '2.0', 'method': 'notifications/cancelled', 'params': {}}))

    def test_stdio_lines(self):
        inp = io.StringIO('\n'.join([json.dumps(req('tools/list', rid=1)), 'not json', '',
                                     json.dumps({'jsonrpc': '2.0', 'method': 'notifications/cancelled'}),
                                     json.dumps(req('tools/call', {'name': 'add', 'arguments': {'a': 1, 'b': 1}}, rid='b'))]) + '\n')
        out = io.StringIO()
        self.s.serve(inp, out)
        lines = out.getvalue().splitlines()
        self.assertEqual(len(lines), 3)  # 알림과 빈 줄에는 답하지 않는다
        self.assertEqual(json.loads(lines[0])['id'], 1)
        self.assertEqual(json.loads(lines[1])['error']['code'], -32700)
        self.assertEqual(json.loads(lines[2])['result']['structuredContent'], {'sum': 2})

    def test_log(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'sub', 'mcp.jsonl')
            s = make(log=p)
            s.handle(req('tools/call', {'name': 'hello', 'arguments': {'name': 'x'}}))
            s.handle(req('tools/list', meta=False))
            recs = [json.loads(l) for l in open(p)]
            self.assertEqual(recs[0]['tool'], 'hello')
            self.assertEqual(recs[0]['args'], {'name': 'x'})
            self.assertFalse(recs[0]['ok'])
            self.assertEqual(recs[1]['error'], -32602)


class ClientTest(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            srv = os.path.join(d, 'srv.py')
            open(srv, 'w').write(textwrap.dedent(f'''
                import sys
                sys.path.insert(0, {os.path.dirname(os.path.abspath(__file__))!r})
                import mini_mcp
                s = mini_mcp.Server('t', log=None)
                @s.tool('echo', '그대로', {{'v': {{'type': 'string'}}}}, ['v'])
                def echo(v):
                    return v
                s.serve()
            '''))
            c = mini_mcp.StdioClient([sys.executable, srv])
            try:
                self.assertEqual([t['name'] for t in c.list_tools()], ['echo'])
                self.assertEqual(c.call_tool('echo', {'v': '안녕'})['content'][0]['text'], '안녕')
                with self.assertRaises(mini_mcp.McpError) as cm:
                    c.call_tool('nope', {})
                self.assertEqual(cm.exception.error['code'], -32602)
            finally:
                c.close()


if __name__ == '__main__':
    unittest.main()
