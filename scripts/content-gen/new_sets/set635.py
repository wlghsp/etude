import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 635: Git 인증 오류 상황집. 근거: docs/research/content_gap_2026-11-19/gap_git.md 필수(인증 오류 상황집)
# 샌드박스 linux-ssh(etude-ssh: sshd·ssh 있음, git 없음). Git 의 ssh 주소는 ssh 접속을 그대로 쓰므로, 같은 컨테이너에 띄운 sshd(포트 2222, 계정 git)로
# 오류를 실제로 재현한다(2026-11-24 확인: publickey 거부, UNPROTECTED PRIVATE KEY, HOST IDENTIFICATION HAS CHANGED).
# git 이 필요한 자격 증명 도우미(https 토큰) 문제는 문제로 다룬다. 504(SSH 키 만들기·등록·권한·도우미 켜기)가 선행이다.

SSHD = """mkdir -p /run/sshd /root/.ssh && chmod 700 /root/.ssh
[ -f /etc/ssh/ssh_host_ed25519_key ] || ssh-keygen -A >/dev/null 2>&1
id git >/dev/null 2>&1 || useradd -m -s /bin/sh git
mkdir -p /home/git/.ssh && chmod 700 /home/git/.ssh && : > /home/git/.ssh/authorized_keys && chmod 600 /home/git/.ssh/authorized_keys && chown -R git:git /home/git/.ssh
pkill -x sshd >/dev/null 2>&1; sleep 0.5; /usr/sbin/sshd -p 2222 -o PasswordAuthentication=no -o KbdInteractiveAuthentication=no
rm -f /root/.ssh/id_* /root/.ssh/config /root/.ssh/known_hosts /tmp/*.log /tmp/*.txt
ssh-keygen -q -t ed25519 -N '' -C me@example.com -f /root/.ssh/id_ed25519
"""
REG = "cat /root/.ssh/id_ed25519.pub >> /home/git/.ssh/authorized_keys\n"
TRUST = "ssh-keyscan -p 2222 -t ed25519 localhost 2>/dev/null >> /root/.ssh/known_hosts\n"
TRY = lambda log, target='-p 2222 git@localhost': f"ssh -o BatchMode=yes {target} true > {log} 2>&1; true\n"

S1 = SSHD + TRUST + TRY('/tmp/err.log') + "true"
S2 = SSHD + REG + TRUST + "ssh-keygen -lf /root/.ssh/id_ed25519.pub | cut -d' ' -f2 > /var/tmp/.orig_fp && chmod 644 /root/.ssh/id_ed25519\n" + TRY('/tmp/err.log') + "true"
S3 = (SSHD + REG + TRUST +
      "printf '%s\\n' 'pub.example.com ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOfakeKeyForAnotherServerOnlyExample0000' >> /root/.ssh/known_hosts\n"
      "rm -f /etc/ssh/ssh_host_*; ssh-keygen -A >/dev/null 2>&1; pkill -x sshd; sleep 0.5; /usr/sbin/sshd -p 2222 -o PasswordAuthentication=no -o KbdInteractiveAuthentication=no\n"
      + TRY('/tmp/err.log') + "true")
S4 = (SSHD + REG + TRUST +
      "printf 'Host gitsrv\\n    HostName localhost\\n    Port 2222\\n    User root\\n' > /root/.ssh/config && chmod 600 /root/.ssh/config\n"
      + TRY('/tmp/err.log', 'gitsrv') + "true")
S5 = (SSHD + TRUST +
      "ssh-keygen -q -t ed25519 -N '' -C work@example.com -f /root/.ssh/id_work && cat /root/.ssh/id_work.pub >> /home/git/.ssh/authorized_keys\n"
      "printf 'Host gitsrv\\n    HostName localhost\\n    Port 2222\\n    User git\\n' > /root/.ssh/config && chmod 600 /root/.ssh/config\n"
      + TRY('/tmp/err.log', 'gitsrv') + "true")

OK = lambda target: f"ssh -o BatchMode=yes -o StrictHostKeyChecking=yes {target} true >/dev/null 2>&1"

b = SetBuilder(635, 'Git 인증 오류 상황집: Permission denied, 개인키 권한, 서버 키 변경, 잘못된 사용자, 엉뚱한 키, 만료된 토큰',
               '`git push` 가 인증에서 막힐 때 오류 메시지에 원인이 거의 다 적혀 있습니다. Git 의 ssh 주소(`git@서버:저장소`)는 ssh 접속을 그대로 쓰므로, 이 실습에서는 같은 컨테이너에 띄운 ssh 서버(포트 2222, 계정 `git`)에 **ssh 로 직접 접속**해 같은 오류를 재현하고 고칩니다. 공개키 미등록, 개인키 권한, 서버 키 변경 경고, 잘못된 사용자 이름, 엉뚱한 키를 내미는 경우를 차례로 겪고, https 토큰이 만료됐을 때의 대처는 문제로 익힙니다.',
               'linux-ssh', 'Git', 15, 994, '🔑',
               [{"title": "Pro Git: 서버에 SSH 공개키 만들기", "url": "https://git-scm.com/book/ko/v2/Git-%EC%84%9C%EB%B2%84-SSH-%EA%B3%B5%EA%B0%9C%ED%82%A4-%EB%A7%8C%EB%93%A4%EA%B8%B0"}, {"title": "ssh_config 매뉴얼", "url": "https://man.openbsd.org/ssh_config"}, {"title": "git-credential 문서", "url": "https://git-scm.com/docs/git-credential"}], 9)

b.nt('Permission denied (publickey)', '`ssh -p 2222 git@localhost` 로 접속하면 `/tmp/err.log` 처럼 `Permission denied (publickey)` 가 납니다(Git 이라면 push·clone 에서 같은 줄이 나옵니다). 서버가 내 공개키를 모르기 때문입니다. 이 서버의 계정 `git` 에 **내 공개키(`/root/.ssh/id_ed25519.pub`)를 등록**해 접속되게 하세요. (서버도 이 컨테이너 안에 있으니 파일로 직접 등록합니다)',
     '서버 계정의 홈 아래에 접속을 허락할 공개키를 모아 두는 파일이 있습니다. 덮어쓰지 말고 끝에 덧붙이세요.',
     "cat /tmp/err.log\ncat /root/.ssh/id_ed25519.pub >> /home/git/.ssh/authorized_keys\nssh -p 2222 git@localhost 'echo 접속됨: $(whoami)'\n\n# 실제 서비스(GitHub·GitLab)에서는 웹 화면의 SSH Keys 에 공개키를 붙여 넣는 것이 같은 일이다. 개인키(.pub 이 없는 파일)는 절대 올리지 않는다",
     S1, [chk('공개키로 접속된다', OK('-p 2222 git@localhost')),
          chk('서버의 키 파일 권한이 안전하다', '[ "$(stat -c %a /home/git/.ssh/authorized_keys)" = 600 ] || [ "$(stat -c %a /home/git/.ssh/authorized_keys)" = 644 ]')])

b.nt('개인키 권한 경고', '공개키는 등록돼 있는데도 접속이 거부됩니다. `/tmp/err.log` 의 경고를 읽고 원인을 고쳐 `ssh -p 2222 git@localhost` 가 되게 하세요. (키를 새로 만들지 말고 지금 키를 씁니다)',
     '경고 상자에 어떤 파일이 어떤 권한이라 거부됐는지 적혀 있습니다. ssh 는 남이 읽을 수 있는 개인키를 쓰지 않습니다.',
     "cat /tmp/err.log\nls -l /root/.ssh/id_ed25519\nchmod 600 /root/.ssh/id_ed25519\nssh -p 2222 git@localhost true && echo 접속됨\n\n# 다른 PC 에서 키를 복사해 오거나 압축을 풀면 권한이 644 로 바뀌기 쉽다. 400(읽기 전용)도 된다",
     S2, [chk('접속된다', OK('-p 2222 git@localhost')),
          chk('개인키 파일 상태가 올바르다', 'p=$(stat -c %a /root/.ssh/id_ed25519); [ "$p" = 600 ] || [ "$p" = 400 ]'),
          chk('키를 새로 만들지 않았다', '[ "$(ssh-keygen -lf /root/.ssh/id_ed25519.pub 2>/dev/null | cut -d" " -f2)" = "$(cat /var/tmp/.orig_fp)" ]')])

b.nt('서버 키가 바뀌었다는 경고', 'Git 서버를 다시 설치한 뒤로 접속하면 `/tmp/err.log` 처럼 `REMOTE HOST IDENTIFICATION HAS CHANGED` 경고와 함께 막힙니다. 관리자에게 서버를 새로 설치한 것이 맞다고 확인받았습니다. `known_hosts` 에서 **이 서버(`[localhost]:2222`)의 옛 기록만** 지우고, 새 서버 키를 받아들여 접속되게 하세요. (다른 서버의 기록은 남겨 둡니다)',
     '경고에 문제가 된 줄 번호가 나옵니다. 그 줄을 손으로 지워도 되지만, 호스트 이름으로 기록을 지우는 ssh-keygen 옵션이 있습니다. 포트가 22 가 아니면 이름이 `[호스트]:포트` 형태로 저장됩니다.',
     "cat /tmp/err.log\nssh-keygen -R '[localhost]:2222'\nssh -p 2222 -o StrictHostKeyChecking=accept-new git@localhost true && echo 접속됨\n\n# 서버를 다시 설치하지 않았는데 이 경고가 나오면 중간에서 가로채는 공격일 수 있다. 지우기 전에 관리자에게 새 키의 지문(fingerprint)을 확인받는다",
     S3, [chk('새 서버 키로 접속된다', OK('-p 2222 git@localhost')),
          chk('다른 서버의 기록은 남아 있다', 'grep -q "^pub.example.com " /root/.ssh/known_hosts')])

b.nt('잘못된 사용자 이름', '팀원이 만들어 준 `~/.ssh/config` 의 `gitsrv` 별칭으로 접속하면 거부됩니다(`/tmp/err.log`). 이 서버에서 내 키는 계정 `git` 에 등록돼 있습니다. 설정 파일의 잘못된 항목만 고쳐 `ssh gitsrv` 로 접속되게 하세요.',
     '`ssh -G gitsrv` 로 실제 적용되는 값을 보고, 어느 계정으로 접속하려 하는지 확인하세요. Git 주소의 `git@` 부분도 같은 뜻입니다.',
     "cat /tmp/err.log\nssh -G gitsrv | grep -E '^(user|hostname|port) '\nsed -i 's/^\\( *User \\)root$/\\1git/' /root/.ssh/config\nssh gitsrv true && echo 접속됨\n\n# Git 주소 git@github.com:org/repo.git 의 git 이 접속 계정이다. 내 이름으로 바꾸면 publickey 오류가 난다",
     S4, [chk('별칭으로 접속된다', OK('gitsrv')),
          chk('접속 계정이 올바르다', '[ "$(ssh -G gitsrv | awk \'$1=="user" {print $2}\')" = git ]'),
          chk('주소와 포트는 그대로다', '[ "$(ssh -G gitsrv | awk \'$1=="hostname" {print $2}\')" = localhost ] && [ "$(ssh -G gitsrv | awk \'$1=="port" {print $2}\')" = 2222 ]')])

b.nt('엉뚱한 키를 내밀 때', '회사 서버에는 회사용 키 `/root/.ssh/id_work` 만 등록돼 있는데, `ssh gitsrv` 는 기본 키(`id_ed25519`)를 내밀어 거부됩니다(`/tmp/err.log`). `~/.ssh/config` 의 `gitsrv` 항목에 **회사용 키를 쓰도록** 지정하고, 다른 키는 내밀지 않게 해서 `ssh gitsrv` 로 접속되게 하세요.',
     '`ssh -v gitsrv` 로 어떤 키를 내미는지(Offering) 보세요. 호스트별로 쓸 키 파일을 지정하는 항목과, 지정한 키만 쓰게 하는 항목이 있습니다.',
     "cat /tmp/err.log\nprintf '    IdentityFile ~/.ssh/id_work\\n    IdentitiesOnly yes\\n' >> /root/.ssh/config\ncat /root/.ssh/config\nssh gitsrv true && echo 접속됨\n\n# 504 의 core.sshCommand 는 저장소 하나에만 거는 방법이고, ~/.ssh/config 는 그 서버로 가는 모든 접속에 건다",
     S5, [chk('별칭으로 접속된다', OK('gitsrv')),
          chk('회사용 키를 쓴다', 'ssh -G gitsrv | awk \'$1=="identityfile" {print $2}\' | grep -q "id_work$"'),
          chk('지정한 키만 쓴다', '[ "$(ssh -G gitsrv | awk \'$1=="identitiesonly" {print $2}\')" = yes ]')])

b.choice('https 토큰이 만료됐을 때', 'https 주소로 쓰던 저장소에서 어느 날부터 `git push` 가 `Authentication failed` 로 막힙니다. 토큰(비밀번호 대신 쓰는 열쇠)의 유효 기간이 지났습니다. 자격 증명 도우미가 옛 토큰을 계속 보내고 있을 때 알맞은 대처는?', '도우미가 값을 어디에 기억해 두는지, 인증이 막혔을 때 그 값이 어떻게 되는지 생각해 보세요.',
         ['저장된 옛 자격 증명을 지우고 새 토큰으로 다시 입력한다', '원격 주소를 지웠다가 같은 주소로 다시 추가한다', '저장소를 지우고 처음부터 다시 복제한다', 'push 에 --force 를 붙여 인증을 건너뛴다'], 0,
         '도우미(store·keychain·manager)에 저장된 옛 값을 지워야 다음 push 때 새 토큰을 묻습니다. `git credential reject` 에 protocol·host 를 주거나, OS 의 키체인·자격 증명 관리자에서 지웁니다. 원격 주소나 복제를 다시 해도 도우미의 저장값은 그대로입니다. Git 은 401 거절 때 저장값을 지우려 하지만, 도우미나 키체인에 따라 남는 경우가 있습니다.')

b.choice('서버 키 변경 경고를 만났을 때', '서버를 다시 설치했다는 공지가 없는데 `REMOTE HOST IDENTIFICATION HAS CHANGED` 경고가 났습니다. 먼저 할 일로 알맞은 것은?', '공지 없이 바뀐 서버 키가 무엇을 뜻할 수 있는지 생각해 보세요.',
         ['접속을 멈추고 관리자에게 서버 키 지문을 확인받는다', 'known_hosts 의 그 줄을 바로 지우고 다시 접속한다', 'StrictHostKeyChecking 을 꺼서 경고가 안 나게 한다', '다른 키를 새로 만들어 서버에 다시 등록한다'], 0,
         '공지 없이 서버 키가 바뀌었다면 중간자 공격일 수 있습니다. 관리자에게 새 키의 지문을 확인받은 뒤에만 옛 기록을 지웁니다. 확인을 끄면 위험을 그대로 받아들이는 것이고, 내 키를 바꾸는 것은 이 경고와 상관없습니다.')

b.choice('Permission denied 와 Host key verification failed', '`Permission denied (publickey)` 와 `Host key verification failed` 의 차이로 알맞은 것은?', '두 오류는 서로 다른 쪽을 의심합니다. 누가 누구를 믿지 못하는지 생각해 보세요.',
         ['앞은 서버가 내 키를, 뒤는 내가 서버의 키를 믿지 못한 것이다', '앞은 내가 서버의 키를, 뒤는 서버가 내 키를 믿지 못한 것이다', '둘 다 서버가 내 키를 믿지 못했다는 같은 뜻이다', '둘 다 네트워크가 끊겨 접속하지 못했다는 같은 뜻이다'], 0,
         'Permission denied (publickey)는 서버가 내가 내민 키를 받아들이지 않은 것(미등록·권한·잘못된 계정·엉뚱한 키)입니다. Host key verification failed 는 내 known_hosts 의 기록과 서버 키가 다르거나, 처음 보는 서버 키를 확인 없이 받아들이지 않도록 설정돼 있어서 내가 서버를 믿지 못한 것입니다.')

b.fill('known_hosts 에서 서버 기록 지우기', '포트 2222 로 접속하는 서버 `localhost` 의 옛 기록을 known_hosts 에서 지우려 합니다. 빈칸을 채우세요.', '3번 실습에서 쓴 ssh-keygen 옵션입니다.',
       "ssh-keygen -{0} '[localhost]:2222'", ['R', 'F', 'l', 't'], [0],
       '`-R` 은 known_hosts 에서 그 호스트의 기록을 지웁니다(remove). `-F` 는 기록을 찾아 보여 주고, `-l` 은 키의 지문을 보여 주고, `-t` 는 새 키의 종류를 정합니다.')

b.order('push 가 인증에서 막혔을 때', '`git push` 가 ssh 인증 오류로 막혔습니다. **메시지 확인 → Git 을 빼고 접속만 시험 → 원인별 확인 → 다시 push** 흐름으로 올바른 순서로 놓으세요.', '각 단계가 앞 단계의 결과를 쓰는지 따져 보세요.',
        ['내 키가 서버 계정에 등록됐는지, 개인키 권한이 맞는지 본다', '오류 메시지가 publickey 인지 host key 인지 읽는다', '고친 뒤 git push 를 다시 해 본다', 'ssh -T 나 ssh -v 로 Git 없이 서버 접속만 시험한다'], [1, 3, 0, 2],
        '메시지로 어느 쪽 문제인지 가르고, Git 을 빼고 ssh 접속만 시험해(-v 로 내미는 키 확인) 원인을 좁힌 뒤, 등록·권한·계정·키를 고치고 다시 push 합니다.')

if __name__ == '__main__':
    preview(b)
