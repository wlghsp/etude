import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1028: 스토리지 단원 70 실습 — umount 퀴즈 449(busy, -l, -f) 바로 뒤, 실습 577 앞에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 공개 기준(실습 문항 29%)까지 스토리지 실습이 모자란다. 진짜 명령 실습 우선.
# 샌드박스 linux 에는 마운트 권한도 fuser·lsof 도 없다. 대신 "target is busy" 의 원인인 프로세스(작업 디렉터리·열린 파일·실행 파일)를
#   /proc 에서 직접 찾는다. fuser -vm 과 lsof +D 가 하는 일이 바로 이것이다. 2026-12-04 컨테이너에서 확인: setup 이 setsid 로 띄운
#   프로세스는 docker exec 가 끝나도 남고, /proc/PID/cwd·fd·exe 가 readlink 로 보인다.
# 비교한 세트: 449(umount 옵션 퀴즈), 577(지웠는데 공간이 안 돌아오는 파일: /proc/PID/fd 의 deleted 파일 비우기).
# 새 각도: 디렉터리를 잡고 있는 세 가지 방식(cwd·열린 파일·실행 파일)을 나눠 찾고, 이름이 같은 다른 프로세스와 경로 앞부분이 같은
#   다른 디렉터리(/srv/data2, /srv/database.log)를 가려 필요한 프로세스만 정리한다.

M = "/srv/data"
# 이전 시도에서 남은 프로세스는 기록해 둔 PID 로 끝낸다(pkill -f 는 setup 셸 자신의 명령줄에 걸린다)
CLEAN = (f"[ -f /var/tmp/.lab_answer ] && kill $(awk '{{print $2}}' /var/tmp/.lab_answer) 2>/dev/null; sleep 0.3; "
         f"rm -rf {M} /srv/data2 /srv/database.log /tmp/*.txt /var/tmp/.lab_answer; mkdir -p {M}/logs {M}/db {M}/bin /srv/data2/logs")
# 디렉터리를 붙잡는 프로세스 셋 + 헷갈리게 하는 프로세스 셋. 띄우는 순서를 섞어 PID 순서로 답을 맞히지 못하게 한다.
S_ALL = (CLEAN + "; : > /var/tmp/.lab_answer; "
         f"cp /bin/sleep {M}/bin/agent; cp /bin/sleep /srv/data2/agent; "
         # 한 줄에 '종류 명령' 을 적고 무작위 순서로 띄운다
         "printf '%s\\n' "
         f"'cwd cd {M}/logs && exec sleep 86411' "
         f"'fd exec 3>>{M}/db/app.log; exec sleep 86412' "
         f"'exe exec {M}/bin/agent 86413' "
         "'x cd /srv/data2/logs && exec sleep 86421' "
         "'x exec 3>>/srv/database.log; exec sleep 86422' "
         "'x exec /srv/data2/agent 86423' "
         "| awk -v s=$(( $(od -An -N2 -tu2 /dev/urandom) )) 'BEGIN{srand(s)} {print rand() \"\\t\" $0}' | sort | cut -f2- > /var/tmp/.lab_plan; "
         "while read kind cmd; do setsid sh -c \"$cmd\" >/dev/null 2>&1 </dev/null & echo \"$kind $!\" >> /var/tmp/.lab_answer; done < /var/tmp/.lab_plan; "
         "rm -f /var/tmp/.lab_plan; sleep 0.3")
ANS = "/var/tmp/.lab_answer"
def pids(kinds):
    sel = '|'.join(kinds)
    return f"$(awk '$1 ~ /^({sel})$/ {{print $2}}' {ANS} | sort -n)"

b = SetBuilder(1028, '"target is busy" 원인 찾기: 디렉터리를 붙잡은 프로세스를 /proc 에서 찾고 필요한 것만 정리하기',
               '디스크를 빼려는데 umount 가 target is busy 로 거부할 때, 무엇이 그 디렉터리를 붙잡고 있는지 /proc 에서 직접 찾습니다. 작업 디렉터리·열린 파일·실행 파일로 붙잡은 프로세스를 나눠 찾고, 이름이 같은 다른 프로세스는 건드리지 않고 정리합니다. 샌드박스에는 마운트 권한과 fuser·lsof 가 없어, 그 도구들이 내부에서 하는 방식대로 /proc 를 읽습니다.',
               'linux', '스토리지', 70, 0, '🔒',
               [{"title": "umount(8)", "url": "https://man7.org/linux/man-pages/man8/umount.8.html"}, {"title": "proc_pid_cwd(5)", "url": "https://man7.org/linux/man-pages/man5/proc_pid_cwd.5.html"}, {"title": "proc_pid_fd(5)", "url": "https://man7.org/linux/man-pages/man5/proc_pid_fd.5.html"}, {"title": "proc_pid_exe(5)", "url": "https://man7.org/linux/man-pages/man5/proc_pid_exe.5.html"}], 1028)
b.use_case = '디스크를 빼거나 교체하려는데 umount 가 target is busy 로 막힐 때, 붙잡은 프로세스를 찾아 그것만 정리할 수 있어요.'

# 1
b.nt('작업 디렉터리로 붙잡은 프로세스',
     f'`{M}` 에 붙은 디스크를 빼려 하는데 `umount {M}` 가 `target is busy` 로 거부됩니다. 이 서버에는 fuser·lsof 가 없습니다.\n\n먼저 **작업 디렉터리(cwd)가 `{M}` 이나 그 아래**인 프로세스를 찾아, PID 를 작은 수부터 한 줄에 하나씩 `/tmp/cwd.txt` 에 쓰세요. `/srv/data2` 처럼 이름 앞부분만 같은 다른 디렉터리는 해당하지 않습니다. 프로세스는 아직 끝내지 마세요.',
     '프로세스마다 `/proc/PID/cwd` 는 작업 디렉터리를 가리키는 링크입니다. `readlink` 로 경로를 읽어, 경로가 `/srv/data` 와 같거나 `/srv/data/` 로 시작하는 것만 고르세요.',
     f"for p in /proc/[0-9]*; do\n  d=$(readlink $p/cwd 2>/dev/null) || continue\n  case \"$d\" in {M}|{M}/*) echo ${{p#/proc/}} ;; esac\ndone | sort -n > /tmp/cwd.txt\ncat /tmp/cwd.txt\nps -o pid,args -p \"$(paste -sd, /tmp/cwd.txt)\"\n\n# 셸에서 cd 한 채로 둔 터미널이 가장 흔한 원인이다. grep /srv/data 로 고르면 /srv/data2 도 걸리니 경로 끝을 / 까지 맞춘다. fuser -vm 은 이것과 열린 파일·실행 파일을 한 번에 보여 준다",
     S_ALL,
     [chk('작업 디렉터리로 붙잡은 프로세스를 모두, 그것만 적었다', f'[ -s /tmp/cwd.txt ] && [ "$(tr -d " " < /tmp/cwd.txt | grep -v "^$")" = "{pids(["cwd"])}" ]'),
      chk('프로세스는 그대로 살아 있다', f'for p in $(awk \'{{print $2}}\' {ANS}); do kill -0 $p 2>/dev/null || exit 1; done')])

# 2
b.nt('파일을 열어 둔 프로세스',
     f'작업 디렉터리가 아니라 **`{M}` 아래 파일을 열어 둔** 프로세스도 umount 를 막습니다. 그런 프로세스를 찾아 `PID 열린파일경로` 형식으로 한 줄씩 `/tmp/openfiles.txt` 에 쓰세요(예: `1234 {M}/db/x.log`). `/srv/database.log` 처럼 앞부분만 같은 경로는 해당하지 않습니다. 프로세스는 아직 끝내지 마세요.',
     '`/proc/PID/fd/` 안의 숫자 링크 하나하나가 그 프로세스가 연 파일입니다. 링크가 가리키는 경로를 readlink 로 읽어 고르세요.',
     f"for p in /proc/[0-9]*; do\n  for f in $p/fd/*; do\n    t=$(readlink $f 2>/dev/null) || continue\n    case \"$t\" in {M}/*) echo \"${{p#/proc/}} $t\" ;; esac\n  done\ndone | sort -u > /tmp/openfiles.txt\ncat /tmp/openfiles.txt\n\n# 로그를 계속 쓰는 데몬, 파일을 열어 둔 채 멈춘 백업 작업이 흔하다. lsof +D {M} 이 하는 일이 이것이다",
     S_ALL,
     [chk('파일을 연 프로세스와 그 파일을 적었다', f'[ "$(awk \'{{print $1, $2}}\' /tmp/openfiles.txt 2>/dev/null | sort -u)" = "{pids(["fd"])} {M}/db/app.log" ]'),
      chk('프로세스는 그대로 살아 있다', f'for p in $(awk \'{{print $2}}\' {ANS}); do kill -0 $p 2>/dev/null || exit 1; done')])

# 3
b.nt('실행 파일이 그 안에 있는 프로세스',
     f'작업 디렉터리도 아니고 연 파일도 없는데 umount 를 막는 경우가 하나 더 있습니다. **실행 중인 프로그램 파일 자체가 `{M}` 아래에 있는** 프로세스입니다. 그런 프로세스의 PID 를 `/tmp/exe.txt` 에 쓰세요. 같은 이름의 프로그램을 다른 디렉터리에서 실행한 프로세스는 해당하지 않습니다.',
     '`/proc/PID/exe` 는 그 프로세스가 실행 중인 프로그램 파일을 가리킵니다. ps 의 이름(comm)은 같을 수 있으니 경로로 가려야 합니다.',
     f"ps -eo pid,comm,args | grep agent\nfor p in /proc/[0-9]*; do\n  e=$(readlink $p/exe 2>/dev/null) || continue\n  case \"$e\" in {M}/*) echo ${{p#/proc/}} ;; esac\ndone | sort -n > /tmp/exe.txt\ncat /tmp/exe.txt\n\n# 디스크에 둔 에이전트·스크립트 인터프리터가 이렇게 붙잡는다. 프로그램 파일을 지워도 실행 중이면 공간도 umount 도 풀리지 않는다",
     S_ALL,
     [chk('실행 파일로 붙잡은 프로세스를 적었다', f'[ "$(tr -d " " < /tmp/exe.txt 2>/dev/null | grep -v "^$")" = "{pids(["exe"])}" ]')])

# 4
b.nt('붙잡은 프로세스만 정리하기',
     f'이제 `{M}` 를 붙잡은 프로세스(작업 디렉터리·열린 파일·실행 파일 무엇이든)를 **모두** 끝내 디스크를 뺄 수 있게 하세요. 이름이 `sleep`·`agent` 로 같더라도 `{M}` 와 상관없는 프로세스(`/srv/data2`, `/srv/database.log` 를 쓰는 것)는 다른 서비스이니 **끝내면 안 됩니다**.',
     '앞에서 찾은 세 가지 방식을 한 번에 검사해 PID 를 모은 뒤 그 PID 에만 kill 을 보내세요. pkill sleep 처럼 이름으로 끝내면 다른 서비스까지 죽습니다.',
     f"hold() {{\n  for p in /proc/[0-9]*; do\n    for l in $p/cwd $p/exe $p/fd/*; do\n      t=$(readlink $l 2>/dev/null) || continue\n      case \"$t\" in {M}|{M}/*) echo ${{p#/proc/}}; break ;; esac\n    done\n  done | sort -u\n}}\nhold\nkill $(hold)\nsleep 1\nhold   # 아무것도 안 나오면 umount 할 수 있다\n\n# 정리할 수 없는 프로세스라면 umount -l 로 이름만 먼저 떼고 실제 분리는 마지막 사용자가 놓을 때 일어나게 할 수 있지만, 디스크를 물리적으로 빼기 전에는 반드시 붙잡은 프로세스가 없어야 한다",
     S_ALL,
     [chk(f'{M} 를 붙잡은 프로세스가 남지 않았다', f'for p in $(awk \'$1 != "x" {{print $2}}\' {ANS}); do kill -0 $p 2>/dev/null && exit 1; done; true'),
      chk('상관없는 프로세스는 살아 있다', f'for p in $(awk \'$1 == "x" {{print $2}}\' {ANS}); do kill -0 $p 2>/dev/null || exit 1; done')])

b.choice('umount -l 을 쓴 뒤',
         f'`umount -l {M}` 은 성공했고 `{M}` 에 더는 그 디스크가 보이지 않습니다. 이때 디스크를 바로 서버에서 빼도 될까요?',
         '지연 언마운트가 무엇을 미루는지 떠올려 보세요.',
         ['아직 안 된다. 이름만 떼어 냈을 뿐, 붙잡은 프로세스가 놓을 때까지 파일시스템은 살아 있고 쓰기가 남았을 수 있다', '된다. 이미 분리되었다', '된다. -l 은 강제로 모든 프로세스를 끝낸다', 'sync 만 한 번 하면 된다'], 0,
         '-l(lazy)은 디렉터리 트리에서 마운트를 먼저 떼고, 실제 정리는 그 파일시스템을 쓰는 프로세스가 모두 놓을 때로 미룹니다. 그동안 프로세스는 계속 읽고 쓸 수 있어서, 디스크를 빼면 데이터가 깨질 수 있습니다. 디스크를 물리적으로 빼기 전에는 붙잡은 프로세스를 정리하고 정상 umount 가 되는지 확인합니다.')

b.fill('프로세스가 연 파일 보기',
       '프로세스 1234 가 연 파일들의 실제 경로를 보려 합니다. 빈칸을 고르세요.',
       'proc 아래 프로세스 디렉터리에서 열린 파일 서술자가 모인 곳입니다.',
       'ls -l /proc/1234/{0}',
       ['fd', 'cwd', 'exe', 'maps'], [0],
       '`/proc/PID/fd/` 의 숫자 링크가 열린 파일 서술자이고, ls -l 이나 readlink 로 가리키는 경로가 보입니다. `cwd` 는 작업 디렉터리, `exe` 는 실행 파일 링크입니다.')

if __name__ == '__main__':
    preview(b)
