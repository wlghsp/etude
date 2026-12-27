"""글쓰기 실습의 공통 도구 (세트 1823, 1836). 학습자는 /root/interview 의 글을 파일 편집기로 채운다.

기계는 글이 좋은지 모른다. 셀 수 있는 것(칸이 찼는지, 길이, 숫자)만 채점하고 문제 글에도 그렇게 적는다.
count.py 는 학습자가 길이를 보는 도구, 채점은 같은 셈법을 채점 명령 안에 따로 둔다(학습자가 도구를 고쳐도 채점은 그대로).
"""
import textwrap
from capture_kit import setup
from gen_pilot_sets import chk

# 글자 수는 빈칸과 줄바꿈을 빼고 센다
COUNT = r'''
import re, sys
def body(p):
    return re.sub(r'<!--.*?-->', '', open(p, encoding='utf-8').read(), flags=re.S)
def size(t): return len(re.sub(r'\s', '', t))
def parts(t):
    # '## 제목' 아래의 글
    x = re.split(r'(?m)^##[ \t]+(.+?)[ \t]*$', t)
    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))
'''
TOOL = COUNT + r'''
t = body(sys.argv[1])
for name, text in parts(t) or [('글 전체', t)]:
    print(f'{name}: {size(text)}글자, 숫자 {len(re.findall("[0-9]+", text))}개, "저는/제가" {len(re.findall("(?<![가-힣])(?:저는|제가)", text))}번')
print(f'모두 {size("".join(x for _, x in parts(t)) or t)}글자 (빈칸은 세지 않음)')
'''


def start(name, text):
    return setup(f'fresh("/root/interview")\nput("/root/interview/count.py", {TOOL.lstrip()!r})\nput("/root/interview/{name}", {textwrap.dedent(text).lstrip()!r})')


def grade(name, *checks):
    out = []
    for label, src in checks:
        out.append(chk(label, "python3 -B - <<'PY'\n" + COUNT + f"\ntry: t = body('/root/interview/{name}')\nexcept Exception: sys.exit(1)\np = dict(parts(t))\n" + textwrap.dedent(src).strip() + '\nPY\n'))
    return out


def write(name, text):
    return f"cat > /root/interview/{name} <<'EOF'\n{textwrap.dedent(text).strip()}\nEOF"
