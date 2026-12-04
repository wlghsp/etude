"""gunicorn 이 부르는 WSGI 진입점. WSGI_MOD 환경 변수의 모듈에서 application 을 가져온다.

oslo.config 는 sys.argv 를 자기 명령줄 인자로 읽어 gunicorn 인자 때문에 실패한다. 그래서 불러오기 전에 비운다.
"""
import importlib
import os
import sys

sys.argv = sys.argv[:1]
application = importlib.import_module(os.environ['WSGI_MOD']).application
