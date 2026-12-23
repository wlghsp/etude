import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from capture_kit import setup, check, same_lines
from algo_fn import steps
# 세트 1851: 스토리지 단원 21, Ceph 묶음 뒤·백업 앞. 오브젝트 스토리지(S3 호환) 운영.
# 까닭: 2026-12-22 점검에서 376:3(정의 한 문제)·1262(ETag)·596(RGW 이름) 말고는 오브젝트 스토리지를 쓰는 법이 없었다.
# 겹침: 1262:4 는 ETag 로 받은 파일 검증, 알고리즘 1311:3 은 접두어 목록 코딩. 버전 관리·수명 주기·미완료 업로드·서명된 URL·공개 정책은 처음이다.
# 샌드박스에 S3 서버가 없어 API 응답(JSON) 사본을 읽고 설정 JSON 을 쓴다. 형식 근거: Amazon S3 API(ListObjectVersions, ListMultipartUploads, PutBucketLifecycleConfiguration),
#   SigV4 쿼리 인증(X-Amz-Date + X-Amz-Expires), 버킷 정책. 실제 S3 에 적용해 보지는 않았다.
b = SetBuilder(1851, '오브젝트 스토리지 운영하기: 버전 관리, 수명 주기, 끝나지 않은 업로드, 서명된 URL, 공개된 버킷',
               'S3 와 그 호환 저장소(Ceph RGW, MinIO)를 운영할 때 만나는 일을 다룹니다. 지운 객체를 버전으로 되살리고, 오래된 것을 저절로 지우는 수명 주기 규칙을 쓰고, 끝나지 않은 멀티파트 업로드가 먹는 공간을 찾고, 서명된 URL 의 유효 시간을 계산하고, 누구나 읽을 수 있는 버킷을 가려냅니다. 실습 환경에는 S3 서버가 없어 API 응답 사본(JSON)을 읽습니다.',
               'linux', '스토리지', 21, 21, '🪣',
               [{"title": "Amazon S3: 버전 관리", "url": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/Versioning.html"},
                {"title": "Amazon S3: 수명 주기 규칙", "url": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html"},
                {"title": "Amazon S3: 서명된 URL", "url": "https://docs.aws.amazon.com/AmazonS3/latest/userguide/using-presigned-url.html"},
                {"title": "Ceph: Bucket Policies", "url": "https://docs.ceph.com/en/latest/radosgw/bucketpolicy/"}], 1851)
b.use_case = '실수로 지운 파일을 되살리고, 아무도 모르게 늘어나는 저장 비용의 원인을 찾고, 버킷이 인터넷에 공개되는 사고를 막을 수 있어요.'

b.choice('100GB 객체의 한 글자 고치기',
         '오브젝트 스토리지에 있는 100GB 객체의 가운데 한 글자를 고치려 합니다. 어떻게 되나요?',
         '객체는 이름으로 통째로 올리고 통째로 바꿉니다.',
         ['객체 전체를 새로 써야 한다', '그 자리의 1바이트만 덮어쓴다', '그 자리의 4KiB 블록만 바뀐다', '고칠 수 없고 지울 수만 있다'], 0,
         '객체는 만들어지면 내용이 바뀌지 않고, 같은 이름(키)으로 다시 올리면 **통째로 교체**됩니다. 그래서 데이터베이스 파일이나 VM 디스크처럼 가운데를 계속 고치는 일에는 블록 스토리지가 맞고, 백업·이미지·로그처럼 한 번 쓰고 여러 번 읽는 것에 오브젝트 스토리지가 맞습니다. 읽을 때는 범위를 정해 일부만 받을 수 있습니다.')
b.choice('버전 관리를 켠 버킷에서 지우면',
         '버전 관리를 켠 버킷에서 버전을 지정하지 않고 `report.pdf` 를 지웠습니다. 목록에서 사라졌습니다. 실제로 일어난 일은 무엇인가요?',
         '저장 용량은 줄지 않습니다.',
         ['맨 위에 삭제 마커가 얹히고 예전 버전은 남는다', '모든 버전이 지워지고 이름만 휴지통에 남는다', '최신 버전만 지워지고 바로 앞 버전이 나타난다', '30일 동안 숨겨졌다가 저절로 모두 지워진다'], 0,
         '**삭제 마커(delete marker)** 라는 빈 버전이 가장 최신이 되어 "없음" 으로 보일 뿐, 데이터는 그대로입니다. 삭제 마커를 지우면 되살아납니다. 용량도 그대로 차지하므로, 버전 관리를 켤 때는 예전 버전을 언제 지울지도 함께 정해야 합니다. 특정 버전을 지정해서 지우면 그때는 정말 없어집니다.')

b.nt('지운 객체 되살리기',
     '누군가 버전 관리가 켜진 `docs` 버킷에서 `reports/` 아래의 객체 몇 개를 지웠습니다. `/srv/s3/versions.json` 은 버킷 전체의 `list-object-versions` 응답입니다. `Versions` 에는 내용이 있는 버전이, `DeleteMarkers` 에는 삭제 마커가 들어 있습니다.\n\n'
     '지금 **지워진 상태인** `reports/` 객체마다, 되살리려면 지워야 할 삭제 마커를 찾아 `/tmp/undelete.txt` 에 한 줄에 하나씩 `키 버전ID` 로 쓰세요. 지웠다가 이미 다시 올린 객체와 다른 폴더의 객체는 건드리지 않습니다.',
     '지금 지워진 상태라는 것은 삭제 마커가 **가장 최신**(`IsLatest` 가 `true`)이라는 뜻입니다. 예전에 지웠다가 다시 올린 객체에도 삭제 마커가 남아 있지만 최신이 아닙니다. python3 의 `json` 으로 읽으면 편합니다.',
     "python3 - <<'EOF' > /tmp/undelete.txt\nimport json\nfor m in json.load(open('/srv/s3/versions.json'))['DeleteMarkers']:\n    if m['IsLatest'] and m['Key'].startswith('reports/'):\n        print(m['Key'], m['VersionId'])\nEOF\ncat /tmp/undelete.txt\n\n"
     "# 실제로는 aws s3api delete-object --bucket docs --key 키 --version-id 버전ID 로 마커를 지운다. 버전을 빼먹으면 삭제 마커가 하나 더 쌓인다\n# 예전 버전을 같은 이름으로 복사해 올려도 되살아난다. 그때는 새 버전이 하나 더 생긴다",
     setup(r'''
         fresh('/srv/s3', '/tmp/undelete.txt')
         ab = 'abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ0123456789._'
         vid = lambda: ''.join(r.choice(ab) for _ in range(32))
         keys = ['reports/2026-%02d.pdf' % m for m in range(1, 9)] + ['images/logo.png', 'images/banner.png', 'reports-old/2019.pdf', 'tmp/reports/x.csv']
         kind = {}
         rep = keys[:8]; r.shuffle(rep)
         for k in rep[:3]: kind[k] = 'gone'
         for k in rep[3:5]: kind[k] = 'back'
         kind['images/banner.png'] = kind['reports-old/2019.pdf'] = kind['tmp/reports/x.csv'] = 'gone'
         V, D, out = [], [], []
         for k in sorted(keys):
             day = r.randint(1, 9); ev = [('v', day)]
             if r.random() < .5: ev.append(('v', day + 2))
             if kind.get(k) in ('gone', 'back'): ev.append(('d', day + 5))
             if kind.get(k) == 'back': ev.append(('v', day + 8))
             for i, (t, dd) in reversed(list(enumerate(ev))):
                 o = dict(Key=k, VersionId=vid(), IsLatest=i == len(ev) - 1, LastModified='2026-12-%02dT%02d:%02d:%02d+00:00' % (dd, r.randint(0, 23), r.randint(0, 59), r.randint(0, 59)))
                 if t == 'v': V.append(dict(ETag='"%032x"' % r.getrandbits(128), Size=r.randint(20000, 9000000), StorageClass='STANDARD', **o))
                 else:
                     D.append(o)
                     if o['IsLatest'] and k.startswith('reports/'): out.append(f"{k} {o['VersionId']}")
         put('/srv/s3/versions.json', json.dumps(dict(Versions=V, DeleteMarkers=D), indent=4) + '\n')
         ans('undel', out)
     '''),
     [chk('지워진 reports/ 객체의 삭제 마커만 모두 적었다', same_lines('/tmp/undelete.txt', 'undel'))])

b.nt('수명 주기 규칙 쓰기',
     '`logs` 버킷은 버전 관리가 켜져 있고 용량이 계속 늘어납니다. `aws s3api put-bucket-lifecycle-configuration` 에 넘길 설정을 `/srv/s3/lifecycle.json` 으로 만드세요. 조건은 `/srv/s3/ticket.txt` 에 있습니다. 규칙은 여러 개로 나눠도, 하나로 합쳐도 됩니다.\n\n모양은 이렇습니다.\n\n```\n{"Rules": [\n  {"ID": "이름", "Status": "Enabled",\n   "Filter": {"Prefix": "폴더/"},\n   "Expiration": {"Days": 숫자}}\n]}\n```\n\n예전 버전은 `"NoncurrentVersionExpiration": {"NoncurrentDays": 숫자}`, 끝나지 않은 멀티파트 업로드는 `"AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 숫자}` 로 적습니다. 버킷 전체에 거는 규칙은 `"Prefix": ""` 입니다.',
     '`Expiration` 만으로는 용량이 줄지 않습니다. 버전 관리가 켜져 있으면 만료된 객체에 삭제 마커가 얹히고 데이터는 예전 버전으로 남습니다. 그래서 예전 버전을 지우는 규칙이 함께 필요합니다. 접두어는 `/` 로 시작하지 않습니다.',
     "cat /srv/s3/ticket.txt\nset -- $(grep -o '[0-9]\\+일' /srv/s3/ticket.txt | tr -d '일'); P=$(sed -n 's/^- `\\([^`]*\\)`.*/\\1/p' /srv/s3/ticket.txt | head -1)\ncat > /srv/s3/lifecycle.json <<EOF\n{\"Rules\": [\n  {\"ID\": \"expire-logs\", \"Status\": \"Enabled\", \"Filter\": {\"Prefix\": \"$P\"},\n   \"Expiration\": {\"Days\": $1}, \"NoncurrentVersionExpiration\": {\"NoncurrentDays\": $2}},\n  {\"ID\": \"abort-uploads\", \"Status\": \"Enabled\", \"Filter\": {\"Prefix\": \"\"},\n   \"AbortIncompleteMultipartUpload\": {\"DaysAfterInitiation\": $3}}\n]}\nEOF\npython3 -m json.tool /srv/s3/lifecycle.json\n\n"
     "# 이 명령은 버킷의 규칙을 통째로 바꾼다. 이미 있는 규칙은 get-bucket-lifecycle-configuration 으로 받아 합쳐서 올린다\n# 규칙은 하루 한 번쯤 돌아, 넣자마자 지워지지는 않는다. Status 가 Disabled 면 아무 일도 하지 않는다",
     setup(r'''
         fresh('/srv/s3')
         p = r.choice(['app/', 'access/', 'audit/', 'nginx/']); a, n, m = r.choice([60, 90, 120]), r.choice([7, 14, 30]), r.choice([2, 3, 5])
         put('/srv/s3/ticket.txt', f"logs 버킷 수명 주기 요청\n- `{p}` 아래의 객체는 만든 지 {a}일 뒤에 만료시킨다\n- 같은 폴더에서 최신이 아니게 된 버전은 {n}일 뒤에 완전히 지운다\n- 버킷 전체에서, 시작한 지 {m}일이 지나도 끝나지 않은 멀티파트 업로드는 정리한다\n- 다른 폴더의 객체가 만료되면 안 된다\n")
         ans('lc', dict(p=p, a=a, n=n, m=m))
     '''),
     [chk('요청한 만료 규칙이 켜져 있다', check(r"""
          w = want('lc')
          try: R = [x for x in json.load(open('/srv/s3/lifecycle.json'))['Rules'] if x['Status'] == 'Enabled']
          except Exception: ok(False)
          def px(x): return x.get('Filter', {}).get('Prefix', x.get('Prefix', ''))
          e = {(px(x), x['Expiration'].get('Days')) for x in R if 'Expiration' in x}
          n = {(px(x), x['NoncurrentVersionExpiration'].get('NoncurrentDays')) for x in R if 'NoncurrentVersionExpiration' in x}
          ok(e == {(w['p'], w['a'])} and n == {(w['p'], w['n'])})
      """)),
      chk('끝나지 않은 업로드를 버킷 전체에서 정리한다', check(r"""
          w = want('lc')
          try: R = [x for x in json.load(open('/srv/s3/lifecycle.json'))['Rules'] if x['Status'] == 'Enabled']
          except Exception: ok(False)
          m = [(x.get('Filter', {}).get('Prefix', x.get('Prefix', '')), x['AbortIncompleteMultipartUpload'].get('DaysAfterInitiation')) for x in R if 'AbortIncompleteMultipartUpload' in x]
          ok(m == [('', w['m'])])
      """))])

steps(b, '큰 파일을 나눠 올리는 순서',
      '20GB 백업을 멀티파트 업로드로 올립니다. 일어나는 순서대로 놓으세요.',
      '조각들을 하나로 묶는 번호를 먼저 받아야 조각을 올릴 수 있습니다.',
      ['업로드를 시작하겠다고 알리고 업로드 ID 를 받는다', '파일을 조각으로 나눠 번호를 붙여 동시에 올린다', '실패한 조각만 다시 올린다', '조각 번호와 ETag 목록을 보내 완료를 요청한다', '조각이 합쳐져 객체 하나로 목록에 나타난다'],
      '완료를 요청하기 전까지는 객체가 보이지 않습니다. 중간에 멈추면 이미 올라간 조각은 **보이지 않는 채로 용량과 비용을 차지**합니다. 목록(`ls`)에도 나오지 않아 놓치기 쉬워서, 앞 문제처럼 오래된 업로드를 정리하는 규칙을 둡니다.')

b.nt('보이지 않는 조각이 먹는 공간',
     '`backup` 버킷의 객체를 모두 더하면 청구된 용량보다 훨씬 작습니다. 끝나지 않은 멀티파트 업로드를 의심합니다. `/srv/s3/uploads.json` 은 `list-multipart-uploads` 응답이고, 업로드마다 올라간 조각은 `/srv/s3/parts/<UploadId>.json`(`list-parts` 응답)에 있습니다. 지금 시각은 `/srv/s3/now.txt` 입니다.\n\n'
     '시작한 지 **7일이 넘은** 업로드마다 `/tmp/stale.txt` 에 `UploadId 조각크기합(바이트)` 을 한 줄씩 쓰세요. 아직 올리는 중일 수 있는 최근 업로드는 뺍니다.',
     '`Initiated` 를 `datetime.fromisoformat` 으로 읽어 지금 시각과 빼면 됩니다. 조각이 하나도 올라가지 않은 업로드의 응답에는 `Parts` 가 없습니다. 이때 합은 0 입니다.',
     "python3 - <<'EOF' > /tmp/stale.txt\nimport json\nfrom datetime import datetime, timedelta\nD = '/srv/s3/'\nnow = datetime.fromisoformat(open(D + 'now.txt').read().strip())\nfor u in json.load(open(D + 'uploads.json'))['Uploads']:\n    if now - datetime.fromisoformat(u['Initiated']) > timedelta(days=7):\n        parts = json.load(open(D + 'parts/' + u['UploadId'] + '.json')).get('Parts', [])\n        print(u['UploadId'], sum(p['Size'] for p in parts))\nEOF\ncat /tmp/stale.txt\n\n"
     "# 정리는 aws s3api abort-multipart-upload --bucket backup --key 키 --upload-id ID 로 한다\n# 하나씩 지우기보다 수명 주기의 AbortIncompleteMultipartUpload 를 모든 버킷에 걸어 두는 편이 낫다",
     setup(r'''
         from datetime import datetime, timedelta, timezone
         fresh('/srv/s3', '/tmp/stale.txt')
         now = datetime(2026, 12, r.randint(18, 28), r.randint(1, 22), r.randint(0, 59), tzinfo=timezone.utc)
         put('/srv/s3/now.txt', now.isoformat() + '\n')
         U, out = [], []
         ages = [r.uniform(8, 60) for _ in range(3)] + [7 + 2 / 24, 7 - 2 / 24, r.uniform(0, 1), r.uniform(1, 6)]
         r.shuffle(ages); empty = r.choice([i for i, a in enumerate(ages) if a > 7])
         for i, a in enumerate(ages):
             uid = ''.join(r.choice('abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ0123456789') for _ in range(24))
             st = (now - timedelta(days=a)).replace(microsecond=0)
             key = 'db/%s-%s.dump' % (r.choice(['orders', 'users', 'billing', 'events']), st.strftime('%Y%m%d'))
             U.append(dict(UploadId=uid, Key=key, Initiated=st.isoformat(), StorageClass='STANDARD'))
             n = 0 if i == empty else r.randint(3, 9)
             P = [dict(PartNumber=k + 1, LastModified=st.isoformat(), ETag='"%032x"' % r.getrandbits(128), Size=67108864 if k < n - 1 else r.randint(5242880, 67108864)) for k in range(n)]
             body = dict(Bucket='backup', Key=key, UploadId=uid)
             if P: body['Parts'] = P
             put(f'/srv/s3/parts/{uid}.json', json.dumps(body, indent=4) + '\n')
             if a > 7: out.append(f"{uid} {sum(p['Size'] for p in P)}")
         put('/srv/s3/uploads.json', json.dumps(dict(Bucket='backup', Uploads=U), indent=4) + '\n')
         ans('stale', out)
     '''),
     [chk('7일이 넘은 업로드와 조각 크기 합이 맞는다', same_lines('/tmp/stale.txt', 'stale'))])

b.nt('아직 열리는 서명된 URL 고르기',
     '비공개 객체를 잠깐 내려받게 하려고 만든 **서명된 URL** 들이 `/srv/s3/urls.txt` 에 있습니다. 주소에 만든 시각과 유효 시간이 들어 있습니다.\n\n'
     '- `X-Amz-Date=20261222T031500Z`: 만든 시각(UTC)\n- `X-Amz-Expires=3600`: 만든 때부터 유효한 초\n\n'
     '`/srv/s3/now.txt` 의 시각(한국 시간, `+09:00`)에 **아직 유효한** URL 의 객체 이름(주소의 `?` 앞에서 마지막 `/` 뒤)을 한 줄에 하나씩 `/tmp/alive.txt` 에 쓰세요.',
     '`Z` 는 UTC 이고 지금 시각은 한국 시간이라 9시간 차이를 맞춰야 합니다. `date -u -d "2026-12-22T12:00:00+09:00" +%s` 처럼 둘 다 초로 바꾸면 비교하기 쉽습니다. 만든 시각 + 유효 시간이 지금보다 뒤면 아직 열립니다.',
     "python3 - <<'EOF' > /tmp/alive.txt\nimport re\nfrom datetime import datetime, timedelta\nnow = datetime.fromisoformat(open('/srv/s3/now.txt').read().strip())\nfor u in open('/srv/s3/urls.txt').read().split():\n    made = datetime.strptime(re.search(r'X-Amz-Date=(\\w+)', u)[1] + '+0000', '%Y%m%dT%H%M%SZ%z')\n    if made + timedelta(seconds=int(re.search(r'X-Amz-Expires=(\\d+)', u)[1])) > now:\n        print(u.split('?')[0].rsplit('/', 1)[1])\nEOF\ncat /tmp/alive.txt\n\n"
     "# 유효 시간은 서명에 들어 있어 주소의 숫자를 늘려 고치면 서명이 맞지 않아 거절된다\n# 임시 자격 증명으로 만든 URL 은 적힌 유효 시간이 남아도 그 자격 증명이 끝나면 함께 끝난다. AWS 의 최대 유효 시간은 7일이다",
     setup(r'''
         from datetime import datetime, timedelta, timezone
         fresh('/srv/s3', '/tmp/alive.txt')
         now = datetime(2026, 12, r.randint(10, 28), r.randint(0, 23), r.randint(0, 59), tzinfo=timezone(timedelta(hours=9)))
         put('/srv/s3/now.txt', now.isoformat() + '\n')
         L, out = [], []
         names = r.sample(['invoice-881.pdf', 'backup.tar.gz', 'photo-12.jpg', 'report-q4.xlsx', 'contract.docx', 'movie.mp4', 'logs-1220.zip', 'survey.csv'], 7)
         for i, (n, left) in enumerate(zip(names, [r.randint(100, 3000), r.randint(3600 * 2, 3600 * 8), -r.randint(100, 3000), -r.randint(3600, 3600 * 8), r.randint(60, 90000), -r.randint(3600 * 10, 90000), -r.randint(60, 900)])):
             ex = r.choice([x for x in (900, 3600, 43200, 86400, 604800) if x > left + 60]); made = (now + timedelta(seconds=left - ex)).astimezone(timezone.utc)
             d = made.strftime('%Y%m%d')
             L.append(f"https://files.s3.ap-northeast-2.amazonaws.com/share/{n}?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Credential=AKIAIOSFODNN7EXAMPLE%2F{d}%2Fap-northeast-2%2Fs3%2Faws4_request&X-Amz-Date={made.strftime('%Y%m%dT%H%M%SZ')}&X-Amz-Expires={ex}&X-Amz-SignedHeaders=host&X-Amz-Signature={r.getrandbits(256):064x}")
             if left > 0: out.append(n)
         r.shuffle(L); put('/srv/s3/urls.txt', '\n'.join(L) + '\n')
         ans('alive', out)
     '''),
     [chk('지금 유효한 URL 의 객체만 적었다', same_lines('/tmp/alive.txt', 'alive'))])
b.choice('서명된 URL 이 새어 나가면',
         '유효 시간이 7일인 서명된 URL 을 고객에게 보냈는데, 고객이 그것을 공개 게시판에 올렸습니다. 어떻게 되나요?',
         '서명된 URL 을 여는 사람은 따로 로그인하지 않습니다.',
         ['7일 동안 주소를 아는 누구나 받을 수 있다', '고객이 아닌 사람은 로그인 창을 만난다', '처음 연 사람만 받고 나머지는 거절된다', '게시판에 올라간 순간 서명이 무효가 된다'], 0,
         '서명된 URL 은 **주소 자체가 열쇠**입니다. 서명한 사람의 권한으로, 유효 시간 동안, 누구에게나 열립니다. 그래서 유효 시간은 몇 분에서 한 시간쯤으로 짧게 주고, 채팅이나 로그에 남지 않게 합니다. 급히 막으려면 서명에 쓴 키의 권한을 빼거나 그 객체의 이름을 바꿉니다.')
b.nt('누구나 읽을 수 있는 버킷 찾기',
     '버킷마다 정책이 `/srv/s3/policy/<버킷>.json` 에 있습니다. **인터넷의 누구나** 객체를 내려받을 수 있게 열린 버킷의 이름을 한 줄에 하나씩 `/tmp/public.txt` 에 쓰세요.\n\n'
     '아래 셋을 모두 채우는 문장(`Statement`)이 하나라도 있으면 열린 것입니다.\n\n'
     '- `Effect` 가 `Allow`\n- `Principal` 이 `"*"` 이거나 `{"AWS": "*"}`\n- 동작에 `s3:GetObject`, `s3:Get*`, `s3:*` 가운데 하나가 있고, `Condition` 이 없음\n\n이 버킷들에는 공개를 통째로 막는 설정(Block Public Access)이 꺼져 있습니다.',
     '`Action` 은 글자 하나일 수도, 목록일 수도 있습니다. `Principal` 이 특정 계정의 ARN 이면 공개가 아닙니다. `Condition` 으로 회사 IP 만 허락한 것도 이 문제에서는 뺍니다. `Deny` 문장에 `"*"` 가 있는 것은 오히려 막는 것입니다.',
     "cd /srv/s3/policy\npython3 - <<'EOF' > /tmp/public.txt\nimport glob, json\nfor f in sorted(glob.glob('*.json')):\n    for s in json.load(open(f))['Statement']:\n        act = s['Action'] if isinstance(s['Action'], list) else [s['Action']]\n        if (s['Effect'] == 'Allow' and s['Principal'] in ('*', {'AWS': '*'}) and 'Condition' not in s\n                and {'s3:GetObject', 's3:Get*', 's3:*'} & set(act)):\n            print(f[:-5]); break\nEOF\ncat /tmp/public.txt\n\n"
     "# 계정 전체에 Block Public Access 를 켜 두면 이런 정책이 있어도 공개되지 않는다. 새 AWS 버킷은 켜진 채로 만들어진다\n# 웹 사이트의 그림처럼 공개가 필요한 것은 버킷을 여는 대신 CDN 이 대신 읽게 하는 편이 안전하다",
     setup(r'''
         fresh('/srv/s3', '/tmp/public.txt')
         A = lambda b: f'arn:aws:s3:::{b}/*'
         kinds = [
          (1, lambda b: [dict(Sid='PublicRead', Effect='Allow', Principal='*', Action='s3:GetObject', Resource=A(b))]),
          (1, lambda b: [dict(Effect='Allow', Principal={'AWS': 'arn:aws:iam::111122223333:role/app'}, Action='s3:*', Resource=A(b)), dict(Effect='Allow', Principal={'AWS': '*'}, Action=['s3:ListBucket', 's3:GetObject'], Resource=[f'arn:aws:s3:::{b}', A(b)])]),
          (1, lambda b: [dict(Effect='Allow', Principal='*', Action=[r.choice(['s3:Get*', 's3:*'])], Resource=A(b)), dict(Effect='Deny', Principal='*', Action='s3:DeleteObject', Resource=A(b))]),
          (0, lambda b: [dict(Effect='Allow', Principal={'AWS': 'arn:aws:iam::111122223333:root'}, Action='s3:GetObject', Resource=A(b))]),
          (0, lambda b: [dict(Sid='OfficeOnly', Effect='Allow', Principal='*', Action='s3:GetObject', Resource=A(b), Condition={'IpAddress': {'aws:SourceIp': '203.0.113.0/24'}})]),
          (0, lambda b: [dict(Sid='TlsOnly', Effect='Deny', Principal='*', Action='s3:*', Resource=A(b), Condition={'Bool': {'aws:SecureTransport': 'false'}})]),
          (0, lambda b: [dict(Effect='Allow', Principal='*', Action='s3:PutObject', Resource=A(b), Condition={'StringEquals': {'aws:PrincipalOrgID': 'o-exampleorg'}}), dict(Effect='Allow', Principal={'AWS': ['arn:aws:iam::444455556666:user/ci']}, Action=['s3:GetObject'], Resource=A(b))]),
         ]
         names = r.sample(['web-assets', 'db-backup', 'logs', 'invoices', 'photos', 'build-cache', 'hr-docs', 'exports'], len(kinds)); r.shuffle(kinds); out = []
         for n, (pub, f) in zip(names, kinds):
             put(f'/srv/s3/policy/{n}.json', json.dumps(dict(Version='2012-10-17', Statement=f(n)), indent=2) + '\n')
             if pub: out.append(n)
         ans('pub', out)
     '''),
     [chk('누구나 읽을 수 있는 버킷만 적었다', same_lines('/tmp/public.txt', 'pub'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''cd /srv/s3

# 삭제 마커 가운데 reports/ 아래 것만 본다. 키, 버전ID, IsLatest 가 세 줄씩 나온다
sed -n '/"DeleteMarkers"/,$p' versions.json | grep -A 2 '"reports/'

# IsLatest 가 true 인 것만 옮겨 적는다
cat > /tmp/undelete.txt <<'EOF'
reports/2026-03.pdf WQqfKU5L...FL3kjZRh8h7Qqdfb8FCfd
reports/2026-06.pdf ._d_Cc4QgfXAJwAeuCAH8MNYzTem_TdF
reports/2026-08.pdf 0tynTQnk4HhSHFJE7EH.EEkhnA6Ywz1X
EOF

# 실제로는 aws s3api delete-object --bucket docs --key 키 --version-id 버전ID 로 마커를 지운다. 버전을 빼먹으면 삭제 마커가 하나 더 쌓인다
# 예전 버전을 같은 이름으로 복사해 올려도 되살아난다. 그때는 새 버전이 하나 더 생긴다''',
    4: EX + '''cat /srv/s3/ticket.txt

# 문제에 나온 모양에서 폴더와 숫자를 요청대로 바꾼다. 예전 버전 규칙은 같은 폴더의 규칙에 함께 적는다
cat > /srv/s3/lifecycle.json <<'EOF'
{"Rules": [
  {"ID": "expire-logs", "Status": "Enabled",
   "Filter": {"Prefix": "app/"},
   "Expiration": {"Days": 120},
   "NoncurrentVersionExpiration": {"NoncurrentDays": 30}},
  {"ID": "abort-uploads", "Status": "Enabled",
   "Filter": {"Prefix": ""},
   "AbortIncompleteMultipartUpload": {"DaysAfterInitiation": 3}}
]}
EOF

# JSON 모양이 맞는지 본다. 틀리면 몇째 줄인지 알려 준다
python3 -m json.tool /srv/s3/lifecycle.json

# 이 명령은 버킷의 규칙을 통째로 바꾼다. 이미 있는 규칙은 get-bucket-lifecycle-configuration 으로 받아 합쳐서 올린다
# 규칙은 하루 한 번쯤 돌아, 넣자마자 지워지지는 않는다. Status 가 Disabled 면 아무 일도 하지 않는다''',
    6: EX + '''cd /srv/s3
cat now.txt

# 업로드마다 시작한 시각을 본다. 지금보다 7일 넘게 앞선 것을 고른다
grep -E 'UploadId|Initiated' uploads.json

# 업로드마다 조각 크기(Size)를 더한다. 조각이 없으면 0 이 나온다
for f in parts/*.json; do echo "$f $(grep '"Size"' $f | tr -dc '0-9\\n' | awk '{s += $1} END {print s + 0}')"; done

cat > /tmp/stale.txt <<'EOF'
SaK4McZ61ftMMs183Mb5QT2k 390150198
FkWUxAxnpZ91WUPD2tXW8xZr 155147936
tQkra6rPYDDqFTqcLGMYKUye 0
06dzrReAjLVn60e93wgFhKUx 144001402
EOF

# 정리는 aws s3api abort-multipart-upload --bucket backup --key 키 --upload-id ID 로 한다
# 하나씩 지우기보다 수명 주기의 AbortIncompleteMultipartUpload 를 모든 버킷에 걸어 두는 편이 낫다''',
    7: EX + '''cd /srv/s3

# 지금 시각을 UTC 로 바꿔 본다
date -u -d "$(cat now.txt)"

# 주소에서 이름, 만든 시각, 유효한 초만 뽑아 본다
grep -oE '[^/]+[?]|Date=[0-9TZ]+|Expires=[0-9]+' urls.txt

# 끝나는 시각은 이렇게 구한다(예: 12월 26일 10:25:59 에 만들고 3600초 유효). 지금보다 뒤면 아직 열린다
date -u -d '2026-12-26 10:25:59 UTC + 3600 seconds'

printf '%s\\n' survey.csv report-q4.xlsx photo-12.jpg > /tmp/alive.txt

# 유효 시간은 서명에 들어 있어 주소의 숫자를 늘려 고치면 서명이 맞지 않아 거절된다
# 임시 자격 증명으로 만든 URL 은 적힌 유효 시간이 남아도 그 자격 증명이 끝나면 함께 끝난다. AWS 의 최대 유효 시간은 7일이다''',
    9: EX + '''cd /srv/s3/policy

# 정책이 짧으니 전부 읽는다. 문장마다 Effect, Principal, Action, Condition 순서로 본다
tail -n +1 *.json

# 세 조건을 모두 채우는 문장이 하나라도 있는 버킷을 적는다
printf '%s\\n' build-cache db-backup invoices > /tmp/public.txt

# 계정 전체에 Block Public Access 를 켜 두면 이런 정책이 있어도 공개되지 않는다. 새 AWS 버킷은 켜진 채로 만들어진다
# 웹 사이트의 그림처럼 공개가 필요한 것은 버킷을 여는 대신 CDN 이 대신 읽게 하는 편이 안전하다''',
})

if __name__ == '__main__':
    preview(b)
