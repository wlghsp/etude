import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import PY
# 세트 1268: OpenStack 단원 39(스토리지와 이미지) 실습 4 — 자동화에 등록된 빈(queued) 이미지에 파일 채우기(image stage·import),
#   빌드 흔적 속성·태그 걷어내기(image unset), 떠난 팀과의 이미지 공유 끊기(image remove project, private 에 숨은 멤버),
#   qcow2 의 가상 크기(virtual_size)로 min_disk 적기. 1092 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달). 단원 39 는 실습 32.6%.
# 비교한 세트(단원 39 전부): 359·360·386·388(퀴즈), 608(image create·속성·상태 읽기), 618(Ceph 연계),
#   1063(속성·태그 달아 올리기·sha512 대조·protected 정리·shared+add project·deactivate·413 한도),
#   1088(min_ram 으로 플레이버 고르기·min-ram/min-disk 고정값 적기·형식 415·숨기기·안 쓰는 이미지·용량 합계),
#   1092(내려받아 sha256·hw_* 속성·최신 golden·이름 바꿔 새 버전·백업 후 되살리기·이름에서 os_distro 채우기).
#   다른 단원: 1066(server rebuild), 1253 등(queued 언급). 새 세트·마이그레이션·스냅숏에 image unset, image remove project, image stage,
#   virtual_size, member 가 private 뒤에 남는 문제는 없다(2026-12-15 grep). image import 는 388 퀴즈에만 있다(1092 는 결과로 구분이 안 돼 뺐다).
#   겹치지 않게: 1번은 새로 올리기가 아니라 이미 있는 ID 를 지키며 데이터를 넣는 일이라 ID 로 채점한다. 2번은 속성을 '빼는' 일(1063·1092 는 붙이는 일).
#   3번은 공유를 '끊는' 일(1063 은 더하는 일). 4번은 min_disk 값을 파일 크기가 아니라 virtual_size 에서 계산하는 일(1088 은 정해 준 값을 적는다).
# 2026-12-15 클라우드 제어부(os-kB, 학습자 자격)에서 확인:
#   이 클라우드에는 Cinder 가 없다(volume list → block-storage 서비스 없음). 그래서 이미지(Glance)만 다룬다.
#   openstackclient 10.3.1 에서 --file 없이 image create 를 하면 0바이트 이미지가 바로 active 가 된다(queued 가 아니다).
#   SDK 의 낮은 단계 _create 로 만든 기록은 queued. image stage --file → uploading, image import --method glance-direct → 몇 초 뒤 active,
#   ID 그대로, os_hash_value 가 파일의 sha512 와 같다. queued 가 아닌 이미지에 import 하면 "can only be used with an image in status 'uploading'".
#   image import info 의 방법은 glance-direct 하나, image task list 는 403(학습자 정책).
#   image unset --property 키 --tag 태그 가 된다. 없는 키를 unset 하면 "nonexistent property" 로 rc=1.
#   image remove project 가 된다. 멤버가 있는 shared 이미지를 --private 로 바꾸면 member list 가 403("Only shared images have members"),
#   다시 --shared 로 바꾸면 옛 멤버(pending)가 그대로 돌아온다. private 이미지에는 add project 가 403.
#   파이썬으로 만든 qcow2(헤더·refcount·L1 만, 256KB)를 qcow2 로 올리면 size 262144, virtual_size 가 헤더의 크기(예: 3221225472)로 잡힌다.
#   가짜 드라이버라 virtual_size 가 플레이버 디스크보다 커도 서버가 만들어진다(m1.tiny 1GB 에 3GB 이미지). min_disk 는 Nova 가 400 으로 막는다(1088).
#   플레이버 m1.tiny 512MB·1GB, m1.small 1024MB·2GB. Glance 한도 50MB. 문제마다 새 프로젝트지만 setup 은 다시 돌 수 있어 먼저 내 이미지를 지운다.
#   정답 사본은 /var/tmp/.lab_* (위협 모델 안).

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

def ok(code):
    return sdk(code) + ' 2>/dev/null | grep -qx ok'

CLEAN = ('for _i in list(c.image.images(owner=c.current_project_id)):\n'
         '    if _i.is_protected:\n        c.image.update_image(_i, is_protected=False)\n'
         '    c.image.delete_image(_i, ignore_missing=True)\n')

b = SetBuilder(1268, 'OpenStack 이미지 손연습 4: 빈 이미지에 파일 채우기, 빌드 흔적 속성 걷어내기, 떠난 팀과 공유 끊기, 가상 크기로 최소 디스크 적기',
               'Glance 이미지를 운영하며 뒷정리하는 일을 진짜 openstack 명령으로 합니다. 자동화에 ID 가 이미 적힌 빈 이미지에 파일을 채우고, '
               '빌드 파이프라인이 남긴 비밀 속성과 임시 태그를 걷어내고, 떠난 팀과의 공유를 숨은 멤버까지 끊고, qcow2 이미지의 가상 크기로 최소 디스크를 적습니다.',
               'openstack', 'OpenStack', 39, 0, '💿',
               [{"title": "openstack image 명령(stage·import·unset·remove project)", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/image-v2.html"},
                {"title": "Glance 이미지 가져오기(interoperable import)", "url": "https://docs.openstack.org/glance/latest/admin/interoperable-image-import.html"},
                {"title": "Glance 이미지 공유와 멤버", "url": "https://docs.openstack.org/glance/latest/user/glanceapi.html"}], 1268)
b.use_case = '이미 등록된 이미지 ID 에 파일을 채우고, 빌드 흔적 속성을 지우고, 떠난 팀과의 공유를 끊고, virtual_size 로 min_disk 를 맞게 적을 수 있어요.'

# 1 빈 이미지에 파일 채우기
b.nt('자동화에 등록된 빈 이미지에 파일 채우기',
     '배포 자동화 설정 `/root/deploy.conf` 에는 이미지 ID 가 이미 적혀 있습니다. 그 ID 의 이미지 `app-2027` 은 기록만 만들어지고 파일이 올라가지 않아 `queued` 에 머물러 있습니다. '
     '동료가 고치려고 `openstack image create app-2027` 을 `--file` 없이 한 번 더 실행하는 바람에, 같은 이름의 **0바이트** 이미지도 하나 생겼습니다.\n\n'
     '1. `deploy.conf` 의 **그 ID 그대로** `/root/app-2027.raw` 를 채워 `active` 로 만드세요. 새로 만들면 ID 가 바뀌어 자동화가 못 찾습니다.\n'
     '2. 실수로 생긴 0바이트 `app-2027` 은 지우세요.',
     '이름이 같은 이미지가 둘이라 이름 대신 ID 를 씁니다. 이미 있는 기록에 데이터를 넣을 때는 `openstack image stage --file 파일 ID`(상태가 `uploading` 이 됨) 뒤 '
     '`openstack image import --method glance-direct ID` 를 합니다. 가져오기는 몇 초 걸리니 `openstack image show ID -c status` 로 `active` 를 기다립니다.',
     "id=$(sed -n 's/^IMAGE_ID=//p' /root/deploy.conf)\n"
     "openstack image list --long -c ID -c Name -c Status -c Size\n"
     "openstack image stage --file /root/app-2027.raw $id\n"
     "openstack image import --method glance-direct $id\n"
     "for k in 1 2 3 4 5 6 7 8 9 10; do [ \"$(openstack image show $id -f value -c status)\" = active ] && break; sleep 1; done\n"
     "openstack image list --long -f json | jq -r --arg id $id '.[] | select(.Name == \"app-2027\" and .ID != $id) | .ID' | xargs -r openstack image delete\n"
     "openstack image list --long -c ID -c Name -c Status -c Size\n\n"
     "# 이 클라우드의 openstackclient 는 --file 없이 image create 를 하면 빈 데이터를 올려 내용이 없는 0바이트 active 이미지를 만든다\n"
     "# queued 기록에 데이터를 넣는 길이 stage + import 다. import 는 비동기라 바로 active 가 되지 않는다\n"
     "# 다 되면 os_hash_value 가 파일의 sha512 와 같아진다: sha512sum /root/app-2027.raw",
     sdk(CLEAN + 'import os\nfrom openstack.image.v2 import image as I\n'
         'i = c.image._create(I.Image, name="app-2027", disk_format="raw", container_format="bare", visibility="private")\n'
         'open("/root/app-2027.raw", "wb").write(os.urandom(1048576 * (1 + os.urandom(1)[0] % 3)))\n'
         'open("/root/deploy.conf", "w").write("# 배포 자동화가 쓰는 이미지\\nIMAGE_ID=" + i.id + "\\nFLAVOR=m1.tiny\\n")\n'
         'open("/var/tmp/.lab_qid", "w").write(i.id)\n')
     + ' && openstack image create --disk-format raw --container-format bare app-2027 >/dev/null',
     [chk('deploy.conf 의 ID 가 active 이고 내용이 /root/app-2027.raw 와 같다',
          'id=$(cat /var/tmp/.lab_qid) && grep -qx "IMAGE_ID=$id" /root/deploy.conf && j=$(openstack image show "$id" -f json) && '
          '[ "$(printf "%s\\n" "$j" | jq -r .status)" = active ] && '
          '[ "$(printf "%s\\n" "$j" | jq -r .properties.os_hash_value)" = "$(sha512sum < /root/app-2027.raw | cut -d" " -f1)" ]'),
      chk('app-2027 이름의 이미지는 그 ID 하나뿐이다',
          '[ "$(openstack image list --long -f json | jq -r \'[.[] | select(.Name == "app-2027") | .ID] | join(" ")\')" = "$(cat /var/tmp/.lab_qid)" ]')])

# 2 빌드 흔적 걷어내기
b.nt('빌드 파이프라인이 남긴 속성과 태그 걷어내기',
     'CI 가 이미지를 올리면서 `build_` 로 시작하는 속성(빌드 서버 이름, 작업 번호, **접근 토큰**까지)과 임시 태그 `ci-tmp` 를 남겼습니다. 이미지 속성은 이미지를 볼 수 있는 사람이면 누구나 읽습니다.\n\n'
     '이 프로젝트의 모든 이미지에서 **이름이 `build_` 로 시작하는 속성**과 태그 `ci-tmp` 를 지우세요. 이미지는 다시 올리지 않고, '
     '다른 속성(`os_distro`, `team`, `prebuild_check` 등)과 다른 태그는 **그대로** 둡니다.',
     '`openstack image show 이미지 -f json | jq -r \'.properties | keys[]\'` 로 속성 키를 봅니다. 지우기는 `openstack image unset --property 키 --tag ci-tmp 이미지` 입니다. '
     '없는 키나 태그를 unset 하면 오류가 나니 이미지마다 있는 것만 고릅니다.',
     "p=$(openstack token issue -f value -c project_id)\n"
     "for id in $(openstack image list --long -f json | jq -r --arg p $p '.[] | select(.Project == $p) | .ID'); do\n"
     "  j=$(openstack image show $id -f json)\n"
     "  a=$(printf '%s\\n' \"$j\" | jq -r '(.properties | keys[] | select(startswith(\"build_\")) | \"--property \" + .), ((.tags // [])[] | select(. == \"ci-tmp\") | \"--tag ci-tmp\")')\n"
     "  [ -n \"$a\" ] && openstack image unset $a $id\n"
     "done\n"
     "for n in web-2027 db-2027 batch-2027; do openstack image show $n -c name -c properties -c tags; done\n\n"
     "# startswith(\"build_\") 로 고르니 prebuild_check 같은 키는 남는다. grep build 로 고르면 함께 지워진다\n"
     "# 다시 올리면 ID 가 바뀌고 그 이미지로 만든 서버의 image 칸과 어긋난다. 속성만 고칠 때는 image set/unset 을 쓴다\n"
     "# 새어 나간 토큰은 속성을 지워도 이미 본 사람이 있을 수 있으니, 실제로는 토큰을 폐기하고 새로 발급한다",
     sdk(CLEAN + 'import os, random, json\n'
         'open("/tmp/.u", "wb").write(os.urandom(1048576))\n'
         'names = ["web-2027", "db-2027", "batch-2027"]\nci = random.sample(names, 2)\nbase = {}\n'
         'for k, nm in enumerate(names):\n'
         '    bk = {"build_host": "ci-%d" % random.randint(1, 9), "build_job": str(random.randint(1000, 9999)), "build_token": os.urandom(12).hex()}\n'
         '    bk = dict(random.sample(sorted(bk.items()), random.randint(1, 3)))\n'
         '    keep = {"os_distro": random.choice(["ubuntu", "rocky", "debian"]), "team": random.choice(["web", "data", "infra"])}\n'
         '    if k == 0:\n        keep["prebuild_check"] = "passed"\n'
         '    tags = (["ci-tmp"] if nm in ci else []) + (["golden"] if k != 2 else [])\n'
         '    kw = dict(bk, **keep)\n'
         '    i = c.image.create_image(name=nm, filename="/tmp/.u", disk_format="raw", container_format="bare", wait=True, allow_duplicates=True, visibility="private", tags=tags, **kw)\n'
         '    base[i.id] = [keep, sorted(t for t in tags if t != "ci-tmp")]\n'
         'os.remove("/tmp/.u")\n'
         'open("/var/tmp/.lab_base", "w").write(json.dumps(base))\n'),
     [chk('내 이미지에 build_ 로 시작하는 속성과 ci-tmp 태그가 없다',
          ok('ims = list(c.image.images(owner=c.current_project_id))\n'
             'bad = [i.name for i in ims if any(k.startswith("build_") for k in (i.properties or {})) or "ci-tmp" in (i.tags or [])]\n'
             'print("ok" if ims and not bad else "no")\n')),
      chk('세 이미지가 같은 ID 로 남아 있고 다른 속성·태그는 그대로다',
          ok('import json\nbase = json.load(open("/var/tmp/.lab_base"))\n'
             'ims = {i.id: i for i in c.image.images(owner=c.current_project_id)}\n'
             'good = set(ims) == set(base) and all(all((getattr(ims[k], p, None) or (ims[k].properties or {}).get(p)) == v for p, v in kp.items()) and sorted(t for t in (ims[k].tags or []) if t != "ci-tmp") == tg for k, (kp, tg) in base.items())\n'
             'print("ok" if good else "no")\n'))])

# 3 공유 끊기
b.nt('떠난 팀과의 이미지 공유 모두 끊기',
     '데이터 팀이 다른 회사로 분사해 이미지 공유를 모두 끊어야 합니다. 그 팀의 프로젝트 ID 는 `/root/offboard.txt` 에 있습니다.\n\n'
     '- 이 프로젝트의 **어떤 이미지에도** 그 프로젝트가 멤버로 남지 않게 하세요. 지금 `private` 인 이미지도 나중에 누가 `shared` 로 바꿨을 때 그 팀이 되살아나면 안 됩니다.\n'
     '- 다른 팀과의 공유는 **그대로** 둡니다.\n'
     '- 그 팀을 빼고 나서 멤버가 하나도 없는 `shared` 이미지는 `private` 로 바꿉니다. 원래 `private` 인 이미지는 `private` 로 둡니다.',
     '멤버 빼기는 `openstack image remove project 이미지 프로젝트ID`, 멤버 보기는 `openstack image member list 이미지` 입니다. '
     '`private` 이미지는 member list 가 403 이라 멤버가 보이지 않지만 기록은 남아 있습니다. 잠깐 `--shared` 로 바꿔 확인하고 정리한 뒤 다시 `--private` 로 돌립니다.',
     "t=$(cat /root/offboard.txt)\n"
     "openstack image list --long -c Name -c Visibility\n"
     "for i in $(openstack image list --private -f value -c Name); do\n"
     "  openstack image set --shared $i\n"
     "  openstack image member list $i -f value -c 'Member ID' | grep -qx $t && openstack image remove project $i $t\n"
     "  openstack image set --private $i\ndone\n"
     "for i in $(openstack image list --shared -f value -c Name); do\n"
     "  openstack image member list $i -f value -c 'Member ID' | grep -qx $t && openstack image remove project $i $t\n"
     "  [ -z \"$(openstack image member list $i -f value)\" ] && openstack image set --private $i\ndone\n"
     "for i in $(openstack image list --shared -f value -c Name); do echo \"$i: $(openstack image member list $i -f value -c 'Member ID' | tr '\\n' ' ')\"; done\n\n"
     "# --private 로 바꾸면 멤버가 안 보일 뿐 기록은 지워지지 않는다. 다시 --shared 로 바꾸면 옛 멤버가 그대로 돌아온다(이 클라우드에서 확인)\n"
     "# 그래서 공유를 끊을 때는 remove project 로 멤버 기록을 지운다. private 는 공유할 상대가 아예 없을 때 쓰는 마무리다",
     sdk(CLEAN + 'import os, json\n'
         'open("/tmp/.u", "wb").write(os.urandom(1048576))\n'
         'A, B, C = [os.urandom(16).hex() for _ in range(3)]\n'
         'def mk(name, members, vis="shared"):\n'
         '    i = c.image.create_image(name=name, filename="/tmp/.u", disk_format="raw", container_format="bare", wait=True, allow_duplicates=True, visibility="shared")\n'
         '    for m in members:\n        c.image.add_member(i, member_id=m)\n'
         '    if vis != "shared":\n        c.image.update_image(i, visibility=vis)\n'
         '    return i.id\n'
         'ids = {"etl-tool": mk("etl-tool", [A, B, C]), "report-base": mk("report-base", [B]), "ml-base": mk("ml-base", [B], "private"), "app-tool": mk("app-tool", [A])}\n'
         'os.remove("/tmp/.u")\n'
         'open("/root/offboard.txt", "w").write(B + "\\n")\n'
         'open("/var/tmp/.lab_share", "w").write(json.dumps({"A": A, "B": B, "C": C, "ids": ids}))\n'),
     [chk('etl-tool 은 남은 두 팀과, app-tool 은 원래 팀과 그대로 shared 다',
          ok('import json\ns = json.load(open("/var/tmp/.lab_share"))\n'
             'def mem(n):\n    i = c.image.get_image(s["ids"][n])\n    return i.visibility, sorted(m.member_id for m in c.image.members(i))\n'
             'print("ok" if mem("etl-tool") == ("shared", sorted([s["A"], s["C"]])) and mem("app-tool") == ("shared", [s["A"]]) else "no")\n')),
      chk('report-base 와 ml-base 는 private 이다',
          ok('import json\ns = json.load(open("/var/tmp/.lab_share"))\n'
             'print("ok" if all(c.image.get_image(s["ids"][n]).visibility == "private" for n in ("report-base", "ml-base")) else "no")\n')),
      chk('private 이미지까지 어디에도 떠난 팀이 멤버로 남지 않았다',
          ok('import json\ns = json.load(open("/var/tmp/.lab_share"))\nleft = []\n'
             'for i in c.image.images(owner=c.current_project_id):\n'
             '    v = i.visibility\n'
             '    if v == "private":\n        c.image.update_image(i, visibility="shared")\n'
             '    try:\n        ms = [m.member_id for m in c.image.members(i)] if v in ("private", "shared") else []\n'
             '    finally:\n'
             '        if v == "private":\n            c.image.update_image(i, visibility="private")\n'
             '    if s["B"] in ms:\n        left.append(i.name)\n'
             'print("ok" if not left else "no")\n'))])

# 4 virtual_size 로 min_disk
QCOW = ('import struct\n'
        'def qcow(path, size):\n'
        '    C = 65536\n'
        '    l1 = -(-size // (C * C // 8))\n'
        '    h = struct.pack(">4sIQIIQIIQQIIQQQQII", bytes([81, 70, 73, 251]), 3, 0, 0, 16, size, 0, l1, 3 * C, C, 1, 0, 0, 0, 0, 0, 4, 104) + bytes(8)\n'
        '    buf = bytearray(4 * C)\n    buf[0:len(h)] = h\n'
        '    struct.pack_into(">Q", buf, C, 2 * C)\n'
        '    for k in range(4):\n        struct.pack_into(">H", buf, 2 * C + 2 * k, 1)\n'
        '    open(path, "wb").write(buf)\n')
b.nt('가상 크기를 보고 이미지에 최소 디스크 적기',
     '이 프로젝트의 qcow2 이미지들은 파일은 작지만, 풀어서 부팅하면 훨씬 큰 디스크가 됩니다. 그런데 최소 디스크(`min_disk`)가 모두 0 이라, 디스크가 작은 플레이버로도 서버를 만들라고 받아 줍니다.\n\n'
     '**이 프로젝트의 모든 이미지**에 대해 `min_disk` 를 그 이미지의 디스크를 담을 수 있는 **가장 작은 GB 정수**로 적으세요(1GB = 1024³ 바이트). 이미지를 다시 올리지 않습니다.',
     '`openstack image show 이미지 -c size -c virtual_size -c disk_format` 을 비교해 보세요. `size` 는 Glance 에 저장된 파일 크기이고, `virtual_size` 는 게스트가 보게 될 디스크 크기입니다. '
     '올림 계산은 셸 산술로 `$(( (v + 1073741823) / 1073741824 ))`, 적기는 `openstack image set --min-disk N 이미지`.',
     "p=$(openstack token issue -f value -c project_id)\n"
     "openstack image list --long -c Name -c 'Disk Format' -c Size\n"
     "for id in $(openstack image list --long -f json | jq -r --arg p $p '.[] | select(.Project == $p) | .ID'); do\n"
     "  v=$(openstack image show $id -f value -c virtual_size)\n"
     "  openstack image set --min-disk $(( (v + 1073741823) / 1073741824 )) $id\ndone\n"
     "for id in $(openstack image list --long -f json | jq -r --arg p $p '.[] | select(.Project == $p) | .ID'); do openstack image show $id -f value -c name -c size -c virtual_size -c min_disk | tr '\\n' ' '; echo; done\n\n"
     "# qcow2 는 쓰지 않은 블록을 파일에 담지 않아 size 가 작다. 디스크 크기는 virtual_size 다. raw 는 둘이 같다\n"
     "# 이 실습 클라우드는 가짜 하이퍼바이저라 virtual_size 가 플레이버 디스크보다 커도 서버를 만들어 준다. 실제 하이퍼바이저에서는 보통 서버 생성 중에 실패한다\n"
     "# min_disk 를 적어 두면 Nova 가 서버를 만들기 전에 400 으로 막아, 너무 작은 플레이버를 고른 실수를 바로 알려 준다",
     sdk(CLEAN + QCOW + 'import os, random\n'
         'G, M = 1073741824, 1048576\n'
         'vs = random.sample([1280 * M, 2 * G, 2662 * M, 3584 * M, 4198 * M], 3)\nout = []\n'
         'for nm, v in zip(["build-vm", "win-test", "gpu-base"], vs):\n'
         '    qcow("/tmp/.q", v)\n'
         '    i = c.image.create_image(name=nm, filename="/tmp/.q", disk_format="qcow2", container_format="bare", wait=True, allow_duplicates=True, visibility="private")\n'
         '    out.append("%s %d" % (i.id, -(-v // G)))\n'
         'open("/tmp/.q", "wb").write(os.urandom(1572864))\n'
         'i = c.image.create_image(name="tools-raw", filename="/tmp/.q", disk_format="raw", container_format="bare", wait=True, allow_duplicates=True, visibility="private")\n'
         'out.append("%s 1" % i.id)\nos.remove("/tmp/.q")\n'
         'open("/var/tmp/.lab_disk", "w").write("\\n".join(out) + "\\n")\n'),
     [chk('네 이미지가 같은 ID 로 남아 있고 min_disk 가 virtual_size 를 담는 가장 작은 GB 다',
          ok('want = dict(l.split() for l in open("/var/tmp/.lab_disk").read().split("\\n") if l)\n'
             'ims = {i.id: i for i in c.image.images(owner=c.current_project_id)}\n'
             'good = set(ims) == set(want) and all(ims[k].min_disk == int(g) and ims[k].min_disk == -(-ims[k].virtual_size // 1073741824) for k, g in want.items())\n'
             'print("ok" if good else "no")\n'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /root/deploy.conf
openstack image list --long -c ID -c Name -c Status -c Size

# deploy.conf 에 적힌 ID 의 기록에 파일을 채운다
openstack image stage --file /root/app-2027.raw d8198bba-1201-479c-835f-19b13818d6fb
openstack image import --method glance-direct d8198bba-1201-479c-835f-19b13818d6fb
sleep 5
openstack image show d8198bba-1201-479c-835f-19b13818d6fb -c status -c size

# 크기가 0 인 다른 app-2027 을 지운다
openstack image delete 3632062c-d447-41b5-895d-22e4131e893b
openstack image list

# 이 클라우드의 openstackclient 는 --file 없이 image create 를 하면 빈 데이터를 올려 내용이 없는 0바이트 active 이미지를 만든다
# queued 기록에 데이터를 넣는 길이 stage + import 다. import 는 비동기라 바로 active 가 되지 않는다
# 다 되면 os_hash_value 가 파일의 sha512 와 같아진다: sha512sum /root/app-2027.raw''',
    2: EX + '''openstack image list

# 내 이미지마다 속성 이름과 태그를 본다
for i in batch-2027 db-2027 web-2027; do openstack image show $i -f json | jq -c '[.name, (.properties | keys), .tags]'; done

# build_ 로 시작하는 속성과 ci-tmp 태그만, 있는 이미지에서 지운다
openstack image unset --property build_host --property build_job --property build_token --tag ci-tmp batch-2027
openstack image unset --property build_host --property build_token db-2027
openstack image unset --property build_job --property build_token --tag ci-tmp web-2027
for i in batch-2027 db-2027 web-2027; do openstack image show $i -f json | jq -c '[.name, (.properties | keys), .tags]'; done

# 이름이 build_ 로 시작하는 키만 지운다. prebuild_check 처럼 가운데에 build 가 든 키는 남긴다
# 다시 올리면 ID 가 바뀌고 그 이미지로 만든 서버의 image 칸과 어긋난다. 속성만 고칠 때는 image set/unset 을 쓴다
# 새어 나간 토큰은 속성을 지워도 이미 본 사람이 있을 수 있으니, 실제로는 토큰을 폐기하고 새로 발급한다''',
    3: EX + '''cat /root/offboard.txt
openstack image list --long -c Name -c Visibility

# private 이미지는 멤버가 안 보이니 잠깐 shared 로 바꾼다
openstack image set --shared ml-base

# 이미지마다 멤버를 보고, 떠난 팀의 ID 가 있으면 뺀다
for i in app-tool etl-tool ml-base report-base; do echo $i; openstack image member list $i; done
openstack image remove project etl-tool 3197a63af4399a52c7550c3d728da689
openstack image remove project ml-base 3197a63af4399a52c7550c3d728da689
openstack image remove project report-base 3197a63af4399a52c7550c3d728da689

# 원래 private 였던 이미지와 이제 멤버가 없는 이미지를 private 로 둔다
openstack image set --private ml-base
openstack image set --private report-base
openstack image list --long -c Name -c Visibility

# --private 로 바꾸면 멤버가 안 보일 뿐 기록은 지워지지 않는다. 다시 --shared 로 바꾸면 옛 멤버가 그대로 돌아온다(이 클라우드에서 확인)
# 그래서 공유를 끊을 때는 remove project 로 멤버 기록을 지운다. private 는 공유할 상대가 아예 없을 때 쓰는 마무리다''',
    4: EX + '''openstack image list

# size 는 파일 크기고 virtual_size 가 게스트가 보는 디스크 크기다. 내 이미지마다 virtual_size 를 GB 로 바꿔 본다
for i in build-vm gpu-base tools-raw win-test; do echo "$i $(openstack image show $i -f value -c virtual_size | awk '{print $1 / 1024 / 1024 / 1024}')"; done

# 나온 값을 정수로 올려 적는다
openstack image set --min-disk 2 build-vm
openstack image set --min-disk 5 gpu-base
openstack image set --min-disk 1 tools-raw
openstack image set --min-disk 4 win-test
for i in build-vm gpu-base tools-raw win-test; do openstack image show $i -c name -c virtual_size -c min_disk; done

# qcow2 는 쓰지 않은 블록을 파일에 담지 않아 size 가 작다. 디스크 크기는 virtual_size 다. raw 는 둘이 같다
# 이 실습 클라우드는 가짜 하이퍼바이저라 virtual_size 가 플레이버 디스크보다 커도 서버를 만들어 준다. 실제 하이퍼바이저에서는 보통 서버 생성 중에 실패한다
# min_disk 를 적어 두면 Nova 가 서버를 만들기 전에 400 으로 막아, 너무 작은 플레이버를 고른 실수를 바로 알려 준다''',
})

if __name__ == '__main__':
    preview(b)
