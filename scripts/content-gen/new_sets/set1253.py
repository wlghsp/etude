import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1253: 시스템 설계 단원 77(비동기와 큐) 실습 4 — 1076 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자", "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 77 은 실습 27%(828·781·1076).
# 비교한 세트: 779·780(큐로 뺄 단계·접수 뒤의 약속·재시도·멱등 키·DLQ·소비 지연 퀴즈), 828(바로 응답·작업자 늘리기·실패 시 다시 넣기),
#   781(원장 두 번·죽었다 살아난 작업자·뒤를 막는 메시지), 1076(지터·배압·파티션·DLQ 되돌리기), 1053(Redis 작업 큐: 안전하게 꺼내기·
#   죽은 작업자의 작업 되살리기(reaper 쪽)·지연 재시도·밀린 큐), 1040(Stream 그룹·DLQ), 1110(아웃박스), 1203·1205(브로커 기초·prefetch),
#   638(SKIP LOCKED), 1112(nginx 요청 한도·백오프), 1128(접기·만료 인증 번호), 1074(좋아요 묶어 세기), 649·1101(TERM 배치).
#   겹치지 않게:
#   1 오래 걸리는 작업의 임대를 작업자가 스스로 늘리기(하트비트). 1053 은 죽은 작업자의 작업을 되살리는 쪽이고, 여기는 살아 있는
#     작업자가 빼앗기지 않게 하되 작업자가 죽으면 갱신도 함께 멈춰야 하는 함정(남는 백그라운드 루프)을 다룬다.
#   2 한 고객사가 몰아넣은 작업 뒤에 다른 고객사가 줄 서지 않게 고객사를 돌아가며 꺼내기(공정성). 우선순위(1112·1074)와 다르다.
#   3 건당 부르던 발송 API 를 50개까지 묶어 부르기(소비자 배치, 실패하면 그 묶음은 큐에 남김). 1074 의 "알림 묶어 세기" 와 다르다.
#   4 접수 번호를 돌려주고 queued → running → done/failed 상태를 조회하게 하기(비동기 요청의 결과 알려 주기). 828:1 은 바로 응답까지만.
# 샌드박스 linux(etude-linux, dash, GNU coreutils·stat·pkill). 큐는 디렉터리의 파일로 흉내 낸다. 데이터는 실행마다 무작위,
#   기대값과 원본 사본은 /var/tmp/.lab_* (위협 모델 안). pkill·pgrep 은 줄 맨 앞에 고정한 패턴(PAT)으로 써서 sh -c 자신을 죽이지 않게 한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

# 남은 작업자·처리 프로세스만 죽인다. 줄 맨 앞에 고정해서 이 명령을 돌리는 sh -c 자신은 걸리지 않게 한다
PAT = "'^(/bin/)?(ba)?sh (\\./|/srv/lab/)?(worker|handle)\\.sh'"
KILL = f'pkill -9 -f {PAT}'

def setup(body='', files=()):
    s = KILL + '; rm -rf /srv/lab /var/tmp/.lab_*; mkdir -p /srv/lab'
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    if body:
        s += '; ' + put('/var/tmp/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + "; sh /var/tmp/.lab_s.sh; rc=$?; rm -f /var/tmp/.lab_s.sh; [ $rc = 0 ]"
    return s

RND = "$(od -An -tu4 -N4 /dev/urandom | tr -d ' ')"

b = SetBuilder(1253, '오래 걸리는 작업과 여러 고객사의 큐 실습: 오래 걸리는 작업의 임대 늘리기, 고객사를 돌아가며 꺼내기, 50개씩 묶어 보내기, 접수 번호로 진행 상태 알려 주기',
               '큐를 쓰는 작업자를 셸로 직접 고칩니다. 오래 걸리는 작업을 처리하는 동안 임대를 스스로 늘리되 작업자가 죽으면 멈추게 하고, '
               '한 고객사가 몰아넣은 작업 뒤에 다른 고객사가 줄 서지 않게 돌아가며 꺼내고, 건마다 부르던 발송 API 를 50개씩 묶어 부르고, '
               '접수 번호를 돌려주어 요청한 사람이 진행 상태를 물어볼 수 있게 합니다.',
               'linux', '시스템 설계', 77, 0, '⏳',
               [{"title": "Amazon SQS: visibility timeout (ChangeMessageVisibility)", "url": "https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html"},
                {"title": "Amazon SQS: ReceiveMessage MaxNumberOfMessages / SendMessageBatch", "url": "https://docs.aws.amazon.com/AWSSimpleQueueService/latest/APIReference/API_ReceiveMessage.html"},
                {"title": "Microsoft Learn: Asynchronous Request-Reply pattern", "url": "https://learn.microsoft.com/en-us/azure/architecture/patterns/async-request-reply"}], 1253)
b.use_case = '오래 걸리는 작업이 두 번 처리되거나, 큰 고객 하나 때문에 모두가 기다리거나, API 호출 수가 너무 많거나, 요청한 결과를 알 길이 없는 큐를 운영에서 직접 고칠 수 있어요.'

# 1 임대(하트비트)
WORK1 = ("#!/bin/sh\n# 작업 하나를 가져가 처리한다. 사용: sh /srv/lab/worker.sh 작업파일이름\n# 가져간 작업은 work/ 에 두고, 그 파일의 수정 시각이 임대 시각이다\n"
         "cd /srv/lab\nmv queue/$1 work/$1 || exit 1\ntouch work/$1\nsh handle.sh work/$1\nrm -f work/$1\n")
HANDLE1 = ("#!/bin/sh\n# 작업 처리. 파일의 secs 초 동안 일하고 끝나면 sent.log 에 id 를 남긴다\n"
           "id=$(sed -n 's/^id=//p' $1); s=$(sed -n 's/^secs=//p' $1)\nsleep $s\necho $id >> /srv/lab/sent.log\n")
REAP1 = ("#!/bin/sh\n# 1초마다 돈다. work/ 의 작업 가운데 임대가 2초 넘게 갱신되지 않은 것은 작업자가 죽었다고 보고 큐로 되돌린다\n"
         "cd /srv/lab; now=$(date +%s)\nfor f in work/*.job; do\n  [ -e \"$f\" ] || continue\n  m=$(stat -c %Y \"$f\")\n"
         "  if [ $((now - m)) -gt 2 ]; then mv \"$f\" queue/ && echo \"reclaimed ${f#work/}\" >> reaper.log; fi\ndone\n")
S1 = setup('mkdir -p queue work\n: > sent.log; : > reaper.log\n'
           'for i in 1 2 3; do id=r$(od -An -tu4 -N4 /dev/urandom | tr -d " "); printf "id=%s\\nsecs=%s\\n" $id $((i + 3)) > queue/$id.job; done\n'
           'md5sum reaper.sh handle.sh > /var/tmp/.lab_md5\n',
           [('worker.sh', WORK1), ('handle.sh', HANDLE1), ('reaper.sh', REAP1)])
NEWJOB1 = 'cd /srv/lab; ' + KILL + '; mkdir -p queue work; id=c$(od -An -tu4 -N4 /dev/urandom | tr -d " "); printf "id=%s\\nsecs={s}\\n" $id > queue/$id.job; '
b.nt('오래 걸리는 작업은 처리하는 동안 임대를 늘리기',
     '작업자 `/srv/lab/worker.sh` 는 큐(`/srv/lab/queue`)에서 작업 파일 하나를 `work/` 로 옮기고 `touch` 해서 임대를 잡은 뒤 `handle.sh` 로 처리합니다. '
     '`reaper.sh` 는 1초마다 돌며 **임대(파일 수정 시각)가 2초 넘게 갱신되지 않은** 작업을 죽은 작업자의 것으로 보고 큐로 되돌립니다. '
     '그런데 처리에 3초 넘게 걸리는 작업은 작업자가 살아 있는데도 큐로 되돌아가, 다른 작업자가 가져가면 한 번 더 처리됩니다.\n\n'
     '`worker.sh` 를 고쳐서 다음을 지키게 하세요(검사는 `sh /srv/lab/worker.sh 파일이름` 으로 돌립니다).\n\n'
     '- 처리하는 동안 **1초마다** `work/` 의 작업 파일을 `touch` 해서 임대를 늘린다. 처리가 끝나면 갱신도 끝나야 한다(남아 도는 프로세스 없음)\n'
     '- `worker.sh` 프로세스가 `kill -9` 로 죽으면 갱신도 멈춰서, reaper 가 몇 초 안에 그 작업을 큐로 되돌릴 수 있어야 한다\n'
     '- `reaper.sh` 와 `handle.sh` 는 그대로 둔다(2초를 늘려서 피하면 죽은 작업자의 작업이 그만큼 늦게 돌아온다)',
     '`while [ -f work/$1 ]; do touch ...; sleep 1; done &` 처럼 백그라운드 루프만 두면, worker.sh 가 `kill -9` 로 죽어도 루프는 따로 살아남아 임대를 영원히 늘립니다. '
     '갱신 루프가 매번 `kill -0 $$` 로 부모(worker.sh)가 살아 있는지 확인하게 하세요. 서브셸 `( ... ) &` 안의 `$$` 는 부모 셸의 PID 입니다. 처리가 끝나면 `kill` 로 루프를 멈춥니다.',
     "cat > /srv/lab/worker.sh <<'EOF'\n#!/bin/sh\ncd /srv/lab\nmv queue/$1 work/$1 || exit 1\ntouch work/$1\n"
     "( while kill -0 $$ 2>/dev/null; do touch -c work/$1; sleep 1; done ) &\nhb=$!\nsh handle.sh work/$1\nkill $hb\nrm -f work/$1\nEOF\n"
     "cd /srv/lab; j=$(ls queue | head -1); sh worker.sh $j & for i in 1 2 3 4 5; do sleep 1; sh reaper.sh; done; wait; cat sent.log reaper.log\n\n"
     "# 임대(SQS 의 visibility timeout 같은 것)를 짧게 두면 죽은 작업자의 작업이 빨리 돌아오고, 오래 걸리는 작업은 작업자가 임대를 늘려 지킨다. "
     "갱신이 작업자와 따로 살면 죽은 작업자의 작업이 영영 돌아오지 않으니, 갱신은 작업자의 생존에 묶는다",
     S1,
     [chk('4초 걸리는 작업도 큐로 되돌아가지 않고 한 번만 처리된다, 끝나면 갱신도 멈춘다',
          NEWJOB1.format(s=4) + 'sh worker.sh $id.job >/dev/null 2>&1 & for i in 1 2 3 4 5; do sleep 1; sh reaper.sh; done; sleep 1.3; '
          '[ "$(grep -cx $id sent.log)" = 1 ] && ! grep -q "$id" reaper.log && [ ! -e work/$id.job ] && [ ! -e queue/$id.job ] && ! pgrep -f ' + PAT + ' >/dev/null'),
      chk('worker.sh 가 kill -9 로 죽으면 그 작업은 몇 초 안에 큐로 돌아온다',
          NEWJOB1.format(s=30) + 'sh worker.sh $id.job >/dev/null 2>&1 & w=$!; sleep 1; kill -9 $w; pkill -9 -f "^sh handle\\.sh"; '
          'i=0; while [ $i -lt 8 ] && [ ! -e queue/$id.job ]; do sleep 0.5; sh reaper.sh; i=$((i + 1)); done; '
          'r=1; [ -e queue/$id.job ] && grep -q "reclaimed $id.job" reaper.log && r=0; ' + KILL + '; rm -f queue/$id.job work/$id.job; exit $r'),
      chk('reaper.sh 와 handle.sh 는 그대로다', 'cd /srv/lab && md5sum -c --quiet /var/tmp/.lab_md5')])

# 2 고객사 돌아가며 꺼내기
NEXT2 = ("#!/bin/sh\n# 다음에 처리할 작업 파일의 경로를 하나 출력한다(없으면 아무것도 출력하지 않는다)\n"
         "# 작업 파일 이름: 번호-고객사.job (번호가 작을수록 먼저 들어온 것)\nls /srv/lab/queue | head -1 | sed 's#^#/srv/lab/queue/#'\n")
DRAIN2 = ("#!/bin/sh\n# 큐가 빌 때까지 next.sh 가 고른 작업을 처리한다. 처리한 순서는 order.log 에 남는다\n"
          "cd /srv/lab\nwhile j=$(sh next.sh) && [ -n \"$j\" ]; do\n  mv \"$j\" done/ && basename \"$j\" >> order.log\ndone\n")
# 기대 순서: 고객사 이름순으로 돌며 하나씩, 고객사 안에서는 번호순
REF2 = ("LC_ALL=C ls {d} | awk -F'[-.]' '{{t=$2; n[t]++; q[t, n[t]]=$0; if (!(t in s)) {{s[t]=1; T[++nt]=t}}}} "
        "END {{for (i=2; i<=nt; i++) {{v=T[i]; j=i-1; while (j>0 && T[j]>v) {{T[j+1]=T[j]; j--}} T[j+1]=v}} "
        "c=0; i=0; while (c<NR) {{i=i%nt+1; t=T[i]; if (p[t]<n[t]) {{p[t]++; print q[t, p[t]]; c++}}}}}}'")
GEN2 = (r"""awk -v s={rnd} -v big={big} 'BEGIN{{srand(s); split("{names}", N, " "); k=0
  for (i=1; i<=big; i++) printf "%05d-%s\n", ++k, N[1]
  for (i=1; i<=big/2; i++) {{ t=N[1+int(rand()*{nn})]; printf "%05d-%s\n", ++k, t }} }}' | while read f; do echo "$f" > {d}/$f.job; done""")
S2 = setup('mkdir -p queue done\n'
           + GEN2.format(rnd=RND, big='$(( $(od -An -tu2 -N2 /dev/urandom | tr -d " ") % 20 + 40 ))', names='megamart bookcafe dailyfarm petshop toyland', nn=5, d='queue') + '\n'
           'mkdir -p /var/tmp/.lab_q && cp queue/*.job /var/tmp/.lab_q/\n'
           + REF2.format(d='/var/tmp/.lab_q') + ' > /var/tmp/.lab_order\n'
           'md5sum drain.sh > /var/tmp/.lab_md5\n',
           [('next.sh', NEXT2), ('drain.sh', DRAIN2)])
RUN2 = 'cd /srv/lab && rm -rf queue done order.log .last_tenant && mkdir -p queue done && '
b.nt('한 고객사가 몰아넣은 작업 뒤에 줄 서지 않게, 고객사를 돌아가며 꺼내기',
     '여러 고객사(쇼핑몰)가 함께 쓰는 보고서 큐 `/srv/lab/queue` 에서 `megamart` 가 작업 수십 개를 한꺼번에 넣었습니다. 작업 파일 이름은 `번호-고객사.job` 이고 번호가 작을수록 먼저 들어온 것입니다. '
     '지금 `next.sh` 는 번호가 가장 작은 것을 고르므로 다른 고객사는 megamart 의 작업이 다 끝날 때까지 기다립니다. `drain.sh` 는 `next.sh` 가 고른 작업을 `done/` 으로 옮기며 순서를 `order.log` 에 남깁니다.\n\n'
     '`/srv/lab/next.sh` 를 고쳐서 **고객사를 이름순으로 돌아가며 하나씩** 고르게 하세요.\n\n'
     '- 바로 앞에 고른 고객사를 `/srv/lab/.last_tenant` 에 적어 두고, 다음에는 큐에 작업이 남은 고객사 가운데 그 이름보다 **뒤에 오는 첫 고객사**를 고른다. 없으면 이름이 가장 앞인 고객사로 돌아간다(처음에는 이름이 가장 앞인 고객사)\n'
     '- 한 고객사 안에서는 **번호가 가장 작은** 작업을 고른다\n'
     '- 큐가 비었으면 아무것도 출력하지 않고 끝난다\n'
     '- `drain.sh` 는 그대로 둔다\n\n'
     '고친 뒤 `cd /srv/lab && sh drain.sh && head order.log` 로 확인하세요(검사는 처음 큐로 되돌려 다시 돌립니다). `drain.sh` 는 큐를 비우니, 다 고치기 전에 돌렸다면 문제를 다시 여세요.',
     '작업이 남은 고객사 목록은 `ls /srv/lab/queue | sed -n \'s/^[0-9]*-\\(.*\\)\\.job$/\\1/p\' | LC_ALL=C sort -u` 로 얻습니다. '
     '그 가운데 앞 고객사보다 뒤인 첫 이름은 `awk -v l="$last" \'$0 > l {print; exit}\'` 로 고르고, 없으면 `head -1` 입니다. 고른 고객사의 첫 파일은 `ls | grep "^[0-9]*-$t\\.job$" | head -1` 입니다.',
     "cat > /srv/lab/next.sh <<'EOF'\n#!/bin/sh\ncd /srv/lab/queue\nlast=$(cat /srv/lab/.last_tenant 2>/dev/null)\n"
     "ts=$(ls | sed -n 's/^[0-9]*-\\(.*\\)\\.job$/\\1/p' | LC_ALL=C sort -u)\n[ -z \"$ts\" ] && exit 0\n"
     "t=$(echo \"$ts\" | awk -v l=\"$last\" '$0 > l {print; exit}')\n[ -z \"$t\" ] && t=$(echo \"$ts\" | head -1)\n"
     "echo \"$t\" > /srv/lab/.last_tenant\necho /srv/lab/queue/$(ls | grep \"^[0-9]*-$t\\.job$\" | head -1)\nEOF\n"
     "cd /srv/lab && sh drain.sh && head order.log\n\n"
     "# 한 큐를 여러 고객이 함께 쓰면 먼저 넣은 순서(FIFO)는 많이 넣은 고객에게 큐를 통째로 내준다. 고객마다 차례를 돌리면 작은 고객의 대기 시간이 큰 고객의 양과 상관없어진다. "
     "실제로는 고객사마다 큐를 따로 두고 돌아가며 꺼내거나, 고객사별 동시 처리 수에 한도를 둔다",
     S2,
     [chk('처음 큐를 고객사를 돌아가며, 고객사 안에서는 번호순으로 꺼낸다',
          RUN2 + 'cp /var/tmp/.lab_q/*.job queue/ && timeout 12 sh drain.sh && [ "$(cat order.log)" = "$(cat /var/tmp/.lab_order)" ]'),
      chk('다른 고객사 구성에서도 같은 규칙을 지킨다(끝에 한 고객사만 남는 경우 포함)',
          RUN2 + 'mkdir -p /var/tmp/.lab_q2 && rm -f /var/tmp/.lab_q2/* && '
          + GEN2.format(rnd=RND, big=12, names='zoo1 alpha kmart beta', nn=4, d='/var/tmp/.lab_q2')
          + ' && cp /var/tmp/.lab_q2/*.job queue/ && timeout 12 sh drain.sh && [ "$(cat order.log)" = "$(' + REF2.format(d='/var/tmp/.lab_q2') + ')" ]'),
      chk('큐가 비면 아무것도 출력하지 않는다', RUN2 + '[ -z "$(sh next.sh)" ]'),
      chk('drain.sh 는 그대로다', 'cd /srv/lab && md5sum -c --quiet /var/tmp/.lab_md5')])

# 3 묶어 보내기
SEND3 = ("#!/bin/sh\n# 메일 발송 API 를 한 번 부른다. 사용: sh send_bulk.sh 작업파일...  (한 번에 50개까지)\n"
         "[ -e /srv/lab/api_down ] && { echo '503 service unavailable' >&2; exit 1; }\n"
         "[ $# -gt 50 ] && { echo \"413 too many messages: $#\" >&2; exit 1; }\n[ $# -eq 0 ] && exit 0\n"
         "sleep 0.1   # 부를 때마다 드는 고정 비용(연결·인증)\necho \"call $#\" >> /srv/lab/calls.log\n"
         "for f; do sed -n 's/^to=//p' \"$f\" >> /srv/lab/sent.log; done\n")
WORK3 = ("#!/bin/sh\n# 큐의 메일 작업을 모두 보낸다\ncd /srv/lab\nfor f in queue/*.job; do\n  [ -e \"$f\" ] || continue\n"
         "  sh send_bulk.sh \"$f\" && rm \"$f\"\ndone\n")
MK3 = ('i=0; while [ $i -lt {n} ]; do i=$((i + 1)); printf "to=u%s-%s@example.com\\n" $i {r} > {d}/m$(printf %05d $i).job; done')
S3 = setup('mkdir -p queue\nn=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d " ") % 60 + 210 ))\n'
           + MK3.format(n='$n', r=RND, d='queue') + '\n'
           'mkdir -p /var/tmp/.lab_q && cp queue/*.job /var/tmp/.lab_q/\nmd5sum send_bulk.sh > /var/tmp/.lab_md5\n',
           [('send_bulk.sh', SEND3), ('worker.sh', WORK3)])
RUN3 = 'cd /srv/lab && rm -rf queue api_down calls.log sent.log && mkdir -p queue && : > calls.log && : > sent.log && '
b.nt('건마다 부르던 발송 API 를 50개씩 묶어 부르기',
     '메일 작업자 `/srv/lab/worker.sh` 는 큐(`/srv/lab/queue`)의 작업마다 발송 API(`send_bulk.sh`)를 **한 번씩** 부릅니다. 부를 때마다 0.1초의 고정 비용이 들어 작업 200여 개를 보내는 데 20초 넘게 걸리고, API 사용량도 호출 수로 매겨집니다. '
     '`send_bulk.sh` 는 한 번에 작업 파일을 **50개까지** 받을 수 있습니다(넘으면 413 오류).\n\n'
     '`worker.sh` 를 고쳐서 다음을 지키게 하세요.\n\n'
     '- 작업을 **최대 50개씩** 묶어 한 번에 보내고, 큐가 빌 때까지 되풀이한다(남은 것이 50개보다 적으면 그만큼만 묶어 바로 보낸다)\n'
     '- 보낸 묶음의 작업 파일만 지운다. API 가 실패하면(`/srv/lab/api_down` 이 있으면 503) 그 묶음은 **지우지 않고 큐에 남긴 채** 종료 코드 1 로 끝낸다\n'
     '- `send_bulk.sh` 는 그대로 둔다',
     '`set -- $(ls queue | head -50 | sed \'s#^#queue/#\')` 로 묶음을 위치 인자에 담으면 `$#` 가 개수, `"$@"` 가 파일 목록입니다. `sh send_bulk.sh "$@" || exit 1` 뒤에 `rm -f "$@"` 를 하고, `$#` 가 0 이면 끝냅니다.',
     "cat > /srv/lab/worker.sh <<'EOF'\n#!/bin/sh\ncd /srv/lab\nwhile :; do\n  set -- $(ls queue | grep '\\.job$' | head -50 | sed 's#^#queue/#')\n"
     "  [ $# -eq 0 ] && exit 0\n  sh send_bulk.sh \"$@\" || exit 1\n  rm -f \"$@\"\ndone\nEOF\n"
     "cd /srv/lab && sh worker.sh; cat calls.log; wc -l < sent.log\n\n"
     "# 호출마다 드는 고정 비용(연결·인증·왕복)은 묶음으로 나눠 낸다. SQS 의 ReceiveMessage·SendMessageBatch 도 한 번에 10개까지 묶는다. "
     "묶음을 다 보낸 뒤에만 지우므로, 실패하면 그 묶음 전체가 다시 보내질 수 있다(받는 쪽은 중복에 대비한다)",
     S3,
     [chk('처음 큐가 모두 한 번씩 나가고, 호출은 50개씩 최소 횟수다',
          RUN3 + 'cp /var/tmp/.lab_q/*.job queue/ && n=$(ls /var/tmp/.lab_q | wc -l) && timeout 10 sh worker.sh && '
          '[ -z "$(ls queue)" ] && [ "$(sort sent.log)" = "$(cat /var/tmp/.lab_q/*.job | sed \'s/^to=//\' | sort)" ] && '
          '[ $(wc -l < calls.log) = $(( (n + 49) / 50 )) ] && awk \'$2 > 50 || $2 < 1 {bad=1} END {exit bad}\' calls.log'),
      chk('7개뿐이면 기다리지 않고 한 번에 7개를 보낸다',
          RUN3 + MK3.format(n=7, r=RND, d='queue') + ' && timeout 10 sh worker.sh && [ "$(cat calls.log)" = "call 7" ] && [ $(wc -l < sent.log) = 7 ] && [ -z "$(ls queue)" ]'),
      chk('API 가 실패하면 작업을 지우지 않고 종료 코드 1 로 끝난다',
          RUN3 + MK3.format(n=30, r=RND, d='queue') + ' && touch api_down && { timeout 10 sh worker.sh >/dev/null 2>&1; r=$?; rm -f api_down; [ $r = 1 ] && [ $(ls queue | wc -l) = 30 ] && [ ! -s sent.log ]; }'),
      chk('send_bulk.sh 는 그대로다', 'cd /srv/lab && md5sum -c --quiet /var/tmp/.lab_md5')])

# 4 접수 번호와 상태
SUB4 = ("#!/bin/sh\n# 월간 보고서 만들기 요청을 접수한다. 사용: sh submit.sh 월(YYYY-MM)\n"
        "f=/srv/lab/queue/$(date +%s)-$$.job\necho \"$1\" > $f\necho \"접수되었습니다. 잠시 후 메일로 보내 드립니다\"\n")
MAKE4 = ("#!/bin/sh\n# 보고서를 만든다. 사용: sh make_report.sh 월(YYYY-MM). 성공하면 결과 파일 경로를 출력한다\n"
         "m=$1\necho \"$m\" | grep -qE '^20[0-9]{2}-(0[1-9]|1[0-2])$' || { echo \"bad month: $m\" >&2; exit 1; }\n"
         "sleep 1\nf=/srv/lab/out/report-$m-$(od -An -tu4 -N4 /dev/urandom | tr -d ' ').csv\n"
         "printf 'month,total\\n%s,%s\\n' \"$m\" $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') > $f\necho $f\n")
WORK4 = ("#!/bin/sh\n# 큐의 보고서 요청을 모두 처리한다\ncd /srv/lab\nfor f in queue/*.job; do\n  [ -e \"$f\" ] || continue\n"
         "  n=${f#queue/}; mv \"$f\" work/$n\n  sh make_report.sh \"$(cat work/$n)\" >/dev/null 2>>error.log\n  rm -f work/$n\ndone\n")
S4 = setup('mkdir -p queue work out status\n', [('submit.sh', SUB4), ('make_report.sh', MAKE4), ('worker.sh', WORK4)])
CLR4 = 'cd /srv/lab && mkdir -p queue work out status && rm -f queue/*.job && '
b.nt('접수 번호를 돌려주고 진행 상태를 물어볼 수 있게 하기',
     '월간 보고서는 만드는 데 시간이 걸려서 `/srv/lab/submit.sh 월` 이 요청을 큐(`/srv/lab/queue`)에 넣고 바로 "접수되었습니다" 라고만 답합니다. 작업자 `worker.sh` 가 나중에 `make_report.sh` 로 만듭니다. '
     '그런데 요청한 사람은 보고서가 언제 끝났는지, 실패했는지, 파일이 어디 있는지 알 길이 없어 같은 요청을 몇 번씩 다시 넣습니다.\n\n'
     '다음처럼 고치세요. 상태는 `/srv/lab/status/접수번호` 파일 한 줄로 둡니다.\n\n'
     '- `submit.sh` 는 표준 출력에 **접수 번호 한 줄만** 출력한다. 접수 번호는 `job-` 뒤에 영문·숫자가 오는 모양이고 부를 때마다 다르다. 작업 파일은 `queue/접수번호.job`, 상태는 `queued`\n'
     '- `worker.sh` 는 작업을 꺼내면 상태를 `running` 으로, 성공하면 `done 결과파일경로`(make_report.sh 가 출력한 경로), 실패하면 `failed` 로 바꾼다\n'
     '- 새 스크립트 `/srv/lab/status.sh 접수번호` 는 상태 줄을 출력하고 종료 코드 0, 없는 접수 번호면 `unknown` 을 출력하고 종료 코드 1',
     '접수 번호는 `job-$(od -An -tu4 -N4 /dev/urandom | tr -d " ")` 처럼 만듭니다. worker.sh 에서는 `n=${f#queue/}; id=${n%.job}` 로 번호를 꺼내고, '
     '`if out=$(sh make_report.sh "$(cat work/$n)" 2>>error.log); then echo "done $out" > status/$id; else echo failed > status/$id; fi` 처럼 나눕니다.',
     "cd /srv/lab\ncat > submit.sh <<'EOF'\n#!/bin/sh\nid=job-$(od -An -tu4 -N4 /dev/urandom | tr -d ' ')\n"
     "echo \"$1\" > /srv/lab/queue/$id.job\necho queued > /srv/lab/status/$id\necho $id\nEOF\n"
     "cat > worker.sh <<'EOF'\n#!/bin/sh\ncd /srv/lab\nfor f in queue/*.job; do\n  [ -e \"$f\" ] || continue\n  n=${f#queue/}; id=${n%.job}\n"
     "  mv \"$f\" work/$n || continue\n  echo running > status/$id\n"
     "  if out=$(sh make_report.sh \"$(cat work/$n)\" 2>>error.log); then echo \"done $out\" > status/$id; else echo failed > status/$id; fi\n"
     "  rm -f work/$n\ndone\nEOF\n"
     "cat > status.sh <<'EOF'\n#!/bin/sh\nif [ -f \"/srv/lab/status/$1\" ]; then cat \"/srv/lab/status/$1\"; else echo unknown; exit 1; fi\nEOF\n"
     "chmod +x status.sh\nid=$(sh submit.sh 2026-03); sh status.sh $id; sh worker.sh; sh status.sh $id\n\n"
     "# 오래 걸리는 요청은 접수 번호를 바로 돌려주고(HTTP 라면 202 Accepted 와 상태 주소), 요청한 쪽이 그 번호로 상태를 묻게 한다. "
     "결과를 알 수 있으면 같은 요청을 몇 번씩 다시 넣지 않는다. 상태 파일은 큐와 따로 두어 작업이 끝난 뒤에도 남는다",
     S4,
     [chk('submit.sh 는 매번 다른 접수 번호 한 줄만 출력하고 상태는 queued',
          CLR4 + 'a=$(sh submit.sh 2026-03); c=$(sh submit.sh 2026-04); '
          'r=1; echo "$a" | grep -qxE "job-[A-Za-z0-9]+" && echo "$c" | grep -qxE "job-[A-Za-z0-9]+" && [ "$a" != "$c" ] && '
          '[ -f "queue/$a.job" ] && [ "$(sh status.sh "$a")" = queued ] && [ "$(sh status.sh "$c")" = queued ] && r=0; '
          'rm -f "queue/$a.job" "queue/$c.job" "status/$a" "status/$c"; exit $r'),
      chk('처리 중에는 running, 성공하면 done 과 결과 파일, 실패하면 failed',
          CLR4 + 'a=$(sh submit.sh 2026-05); c=$(sh submit.sh 2026-13); sh worker.sh >/dev/null 2>&1 & w=$!; '
          'saw=0; i=0; while [ $i -lt 20 ]; do [ "$(sh status.sh "$a" 2>/dev/null)" = running ] && saw=1; i=$((i + 1)); sleep 0.1; done; wait $w; '
          'set -- $(sh status.sh "$a"); [ $saw = 1 ] && [ "$1" = done ] && [ -f "$2" ] && grep -qx "2026-05,[0-9]*" "$2" && [ "$(sh status.sh "$c")" = failed ]'),
      chk('없는 접수 번호는 unknown 과 종료 코드 1',
          'cd /srv/lab && o=$(sh status.sh job-nosuch$(od -An -tu4 -N4 /dev/urandom | tr -d " ")); r=$?; [ "$o" = unknown ] && [ $r = 1 ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 작업을 처리하는 동안 1초마다 임대 시각(work/ 파일의 수정 시각)을 새로 찍는 일을 뒤에서 돌리고, 끝나면 멈춘다. $$ 는 이 작업자의 번호라, 작업자가 죽으면 찍기도 멈춘다
```edit /srv/lab/worker.sh
 touch work/$1
+( while kill -0 $$ 2>/dev/null; do touch -c work/$1; sleep 1; done ) &
+hb=$!
 sh handle.sh work/$1
+kill $hb
 rm -f work/$1
```

cd /srv/lab; j=$(ls queue | head -1); sh worker.sh $j & for i in 1 2 3 4 5; do sleep 1; sh reaper.sh; done; wait; cat sent.log reaper.log

# 임대(SQS 의 visibility timeout 같은 것)를 짧게 두면 죽은 작업자의 작업이 빨리 돌아오고, 오래 걸리는 작업은 작업자가 임대를 늘려 지킨다. 갱신이 작업자와 따로 살면 죽은 작업자의 작업이 영영 돌아오지 않으니, 갱신은 작업자의 생존에 묶는다''',
    3: '''# 한 번에 파일 50개를 인자로 모아 send_bulk.sh 를 한 번 부르고, 성공하면 그 50개를 지운다. set -- 는 파일 이름을 $1 $2 ... 에 담고, "$@" 가 그 전부다
```edit /srv/lab/worker.sh
 cd /srv/lab
-for f in queue/*.job; do
-  [ -e "$f" ] || continue
-  sh send_bulk.sh "$f" && rm "$f"
+while :; do
+  set -- $(ls queue | grep '\\.job$' | head -50 | sed 's#^#queue/#')
+  [ $# -eq 0 ] && exit 0
+  sh send_bulk.sh "$@" || exit 1
+  rm -f "$@"
 done
```

cd /srv/lab && sh worker.sh; cat calls.log; wc -l < sent.log

# 호출마다 드는 고정 비용(연결·인증·왕복)은 묶음으로 나눠 낸다. SQS 의 ReceiveMessage·SendMessageBatch 도 한 번에 10개까지 묶는다. 묶음을 다 보낸 뒤에만 지우므로, 실패하면 그 묶음 전체가 다시 보내질 수 있다(받는 쪽은 중복에 대비한다)''',
    4: '''# 무작위 번호로 접수 번호를 만들어 작업 파일과 상태 파일(queued)의 이름으로 쓰고, 접수 번호를 돌려준다
```edit /srv/lab/submit.sh
 # 월간 보고서 만들기 요청을 접수한다. 사용: sh submit.sh 월(YYYY-MM)
-f=/srv/lab/queue/$(date +%s)-$$.job
-echo "$1" > $f
-echo "접수되었습니다. 잠시 후 메일로 보내 드립니다"
+id=job-$(od -An -tu4 -N4 /dev/urandom | tr -d ' ')
+echo "$1" > /srv/lab/queue/$id.job
+echo queued > /srv/lab/status/$id
+echo $id
```

# 처리 앞뒤로 상태 파일을 running, done 또는 failed 로 바꾼다
```edit /srv/lab/worker.sh
   [ -e "$f" ] || continue
-  n=${f#queue/}; mv "$f" work/$n
-  sh make_report.sh "$(cat work/$n)" >/dev/null 2>>error.log
+  n=${f#queue/}; id=${n%.job}
+  mv "$f" work/$n || continue
+  echo running > status/$id
+  if out=$(sh make_report.sh "$(cat work/$n)" 2>>error.log); then echo "done $out" > status/$id; else echo failed > status/$id; fi
   rm -f work/$n
```

# 상태 파일을 읽어 주는 스크립트를 새로 만든다
```edit /srv/lab/status.sh
+#!/bin/sh
+if [ -f "/srv/lab/status/$1" ]; then cat "/srv/lab/status/$1"; else echo unknown; exit 1; fi
```

cd /srv/lab && chmod +x status.sh
cd /srv/lab && id=$(sh submit.sh 2026-03); sh status.sh $id; sh worker.sh; sh status.sh $id

# 오래 걸리는 요청은 접수 번호를 바로 돌려주고(HTTP 라면 202 Accepted 와 상태 주소), 요청한 쪽이 그 번호로 상태를 묻게 한다. 결과를 알 수 있으면 같은 요청을 몇 번씩 다시 넣지 않는다. 상태 파일은 큐와 따로 두어 작업이 끝난 뒤에도 남는다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/lab/next.sh', runs=['cd /srv/lab && sh drain.sh && head order.log'], code=r'''
#!/bin/sh
# 다음에 처리할 작업 파일의 경로를 하나 출력한다(없으면 아무것도 출력하지 않는다)
# 작업 파일 이름: 번호-고객사.job (번호가 작을수록 먼저 들어온 것)
cd /srv/lab/queue
last=$(cat /srv/lab/.last_tenant 2>/dev/null)        # 바로 앞에 고른 고객사(처음에는 빈 값)

# 작업이 남은 고객사 이름을 이름순으로, 한 줄에 하나씩
ts=$(ls | sed -n 's/^[0-9]*-\(.*\)\.job$/\1/p' | LC_ALL=C sort -u)
[ -z "$ts" ] && exit 0

#[ ts 에서 last 보다 뒤에 오는 첫 이름을 t 에 담는다. 없으면 맨 앞 이름으로 돌아간다
#> awk 는 이름을 글자 순서로 비교한다. 처음 만난 것 하나만 찍고 exit 로 멈춘다
#| t=$(ls | head -1 | sed 's/^[0-9]*-\(.*\)\.job$/\1/')
t=$(echo "$ts" | awk -v l="$last" '$0 > l {print; exit}')
[ -n "$t" ] || t=$(echo "$ts" | head -1)
#]
#[ 고른 고객사 t 를 /srv/lab/.last_tenant 에 적어 다음 번에 읽게 한다
echo "$t" > /srv/lab/.last_tenant
#]
#[ 이름이 "번호-$t.job" 인 파일 중 번호가 가장 작은 것을 f 에 담는다
#| f=$(ls | head -1)
f=$(ls | grep "^[0-9]*-$t\.job$" | head -1)
#]
echo /srv/lab/queue/$f
'''),
})

if __name__ == '__main__':
    preview(b)
