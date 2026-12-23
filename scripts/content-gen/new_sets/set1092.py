import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1092: OpenStack 단원 39(이미지) 실습 3 — 내려받아 지문으로 손상 이미지 가리기, 하드웨어 속성, 최신 골든 이미지로 서버 만들기,
#   새 버전으로 갈아 끼우기(옛 ID 유지), 지우기 전에 파일로 백업하고 되살리기, 이름에서 os_distro·os_version 채우기. 1088 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "컨텐츠 보강, 실습 보강 작업 시작하자". OpenStack 실습 비율 13.5% → 29% 목표.
# 2026-12-07 클라우드 제어부에서 확인: image save --file 로 내려받은 파일이 올린 파일과 같다(cmp). image set --property hw_* · --min-ram · --name 은 학습자가 된다.
#   image list --tag golden --property os_distro=ubuntu --sort created_at:desc 동작. 단 --property 는 클라이언트가 거르므로 --limit 1 을 붙이면 빈 결과가 날 수 있다(실제로 겪음). --community 는 403(communitize_image 정책).
#   새 이미지 기본 가시성은 shared(다른 프로젝트 목록에 안 보임, 다른 학습자 프로젝트에서 확인). setup 은 private 로 올리고 채점은 owner 로 거른다.
#   image create --import(glance-direct)도 동작하지만 결과로 구분할 수 없어 다루지 않는다. Glance 쿼터 50MB(1063·1088), 이 세트의 이미지는 1MB 씩.
# 비교한 세트: 1063(속성·태그·sha512·protected·공유·비활성화·쿼터), 1088(min_ram·min-disk·형식 오류·숨기기·안 쓰는 이미지·크기 합계).

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

UP = ('import os, hashlib\n'
      'def up(name, data, **kw):\n'
      '    open("/tmp/.u", "wb").write(data)\n'
      '    i = c.image.create_image(name=name, filename="/tmp/.u", disk_format="raw", container_format="bare", wait=True, allow_duplicates=True, visibility="private", **kw)\n'
      '    os.remove("/tmp/.u")\n'
      '    return i\n')
PROP = 'def prop(i, k):\n    return getattr(i, k, None) or (i.properties or {}).get(k)\n'

b = SetBuilder(1092, 'OpenStack 이미지 손연습 3: 내려받아 손상 이미지 가리기, 하드웨어 속성, 최신 골든 이미지로 서버 만들기, 새 버전으로 갈아 끼우기, 백업하고 되살리기, 이름에서 속성 채우기',
               'Glance 이미지 운영을 한 번 더 손으로 합니다. 이미지를 내려받아 지문을 대조해 손상된 것을 가리고, 하드웨어 속성을 붙이고, 태그·속성·생성 시각으로 최신 골든 이미지를 골라 서버를 만들고, 옛 이미지를 지우지 않고 새 버전으로 갈아 끼우고, 지우기 전에 파일로 백업했다가 되살리고, 이름에서 os_distro·os_version 을 채웁니다.',
               'openstack', 'OpenStack', 39, 0, '💿',
               [{"title": "openstack image 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/image-v2.html"},
                {"title": "Glance 이미지 속성(hw_*·os_*)", "url": "https://docs.openstack.org/glance/latest/admin/useful-image-properties.html"},
                {"title": "Glance 이미지 지문(checksum·os_hash)", "url": "https://docs.openstack.org/glance/latest/user/signature.html"}], 1092)
b.use_case = '이미지를 내려받아 대조하고, 골든 이미지를 고르고, 버전을 갈아 끼우고, 백업했다 되살리는 이미지 운영을 할 수 있어요.'

# 1 손상 이미지 가리기
b.nt('내려받아 지문으로 손상되지 않은 이미지 가리기',
     '같은 앱 이미지가 `app-v1-a`, `app-v1-b`, `app-v1-c` 셋으로 올라가 있는데, 빌드 서버가 알려 준 SHA-256 지문(`/root/golden.sha256`)과 맞는 것은 하나뿐입니다. 맞는 이미지의 ID 를 `/tmp/good.txt` 에 적고, 맞지 않는 두 이미지는 지우세요.',
     'Glance 가 보여 주는 지문은 MD5(`checksum`)와 SHA-512(`os_hash_value`)라 SHA-256 과 바로 비교할 수 없습니다. `openstack image save --file 파일 이미지` 로 내려받아 `sha256sum` 으로 계산합니다.',
     "cat /root/golden.sha256\nwant=$(cut -d' ' -f1 /root/golden.sha256)\n"
     "for i in app-v1-a app-v1-b app-v1-c; do\n  openstack image save --file /tmp/$i.img $i\n"
     "  if [ \"$(sha256sum /tmp/$i.img | cut -d' ' -f1)\" = \"$want\" ]; then openstack image show $i -f value -c id > /tmp/good.txt\n"
     "  else openstack image delete $i; fi\n  rm -f /tmp/$i.img\ndone\ncat /tmp/good.txt; openstack image list\n\n"
     "# 빌드 서버와 Glance 가 쓰는 해시 종류가 다르면 내려받아 직접 계산하는 수밖에 없다\n"
     "# 이미지 ID 는 다시 올리면 바뀌니, 맞는 것을 남기고 나머지를 지운다(다시 올리지 않는다)",
     ospy(UP + 'import random\n'
          'g = random.choice("abc")\nkeep = ""\n'
          'for x in "abc":\n'
          '    d = os.urandom(1048576)\n'
          '    i = up("app-v1-" + x, d)\n'
          '    if x == g:\n        keep = i.id\n        open("/root/golden.sha256", "w").write(hashlib.sha256(d).hexdigest() + "  app-v1.raw" + chr(10))\n'
          'open("/var/tmp/.lab_keep", "w").write(keep)\n'),
     [chk('맞는 이미지만 남았고 그 ID 를 적었다',
          sdk('k = open("/var/tmp/.lab_keep").read().strip()\n'
              'm = [i.id for i in c.image.images(owner=c.current_project_id) if (i.name or "").startswith("app-v1-")]\n'
              'print("ok" if m == [k] and open("/tmp/good.txt").read().strip() == k else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 2 하드웨어 속성
HW = [("hw_disk_bus", ["scsi", "virtio"]), ("hw_vif_model", ["virtio", "e1000"]), ("hw_qemu_guest_agent", ["yes", "no"]), ("hw_rng_model", ["virtio"])]
b.nt('이미지에 하드웨어 속성 붙이기',
     'DB 팀 이미지 `db-base` 는 특정 가상 하드웨어로 부팅해야 성능이 납니다. 요구 사항이 `/root/hw.txt` 에 `속성=값` 꼴로 있습니다. 그대로 이미지 속성(property)으로 붙이고, 이미지가 최소 RAM 1024MB 를 요구한다는 것도 적어 두세요.',
     '`openstack image set --property 속성=값 --property … --min-ram 1024 db-base`. 확인은 `openstack image show db-base -c properties -c min_ram`.',
     "cat /root/hw.txt\n"
     "openstack image set $(sed 's/^/--property /' /root/hw.txt | tr '\\n' ' ') --min-ram 1024 db-base\n"
     "openstack image show db-base -c properties -c min_ram\n\n"
     "# Nova 는 서버를 만들 때 이미지의 hw_* 속성을 읽어 가상 디스크 버스·NIC 모델·게스트 에이전트 채널을 정한다\n"
     "# 플레이버 extra spec 과 겹치면 플레이버 쪽이 우선이거나 충돌로 거절되니, 이미지 쪽에는 '이 OS 가 필요한 것' 만 둔다",
     ospy(UP + 'import random\n'
          'up("db-base", os.urandom(1048576))\n'
          'hw = ' + repr(HW).replace("'", '"') + '\n'
          'x = "".join("%s=%s" % (k, random.choice(v)) + chr(10) for k, v in random.sample(hw, 3))\n'
          'open("/root/hw.txt", "w").write(x)\nopen("/var/tmp/.lab_hw", "w").write(x)\n'),
     [chk('요구한 하드웨어 속성과 min_ram 1024 가 붙었다',
          sdk(PROP + 'w = dict(l.split("=", 1) for l in open("/var/tmp/.lab_hw").read().split())\n'
              'i = [i for i in c.image.images(owner=c.current_project_id) if i.name == "db-base"]\n'
              'print("ok" if len(i) == 1 and i[0].min_ram == 1024 and all(str(prop(i[0], k)) == v for k, v in w.items()) else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 3 최신 골든
b.nt('최신 골든 이미지로 서버 만들기',
     '이미지가 여럿 쌓여 있습니다. 태그 `golden` 이 붙고 속성 `os_distro=ubuntu` 인 이미지 중 **가장 최근에 만든** 이미지로 서버 `app`(`m1.tiny`, `app-net`)을 만드세요. 이름만 보고 고르면 틀립니다.',
     '`openstack image list --tag golden --property os_distro=ubuntu --sort created_at:desc -f value -c ID` 의 첫 줄이 그 이미지입니다. `--limit 1` 은 쓰지 마세요(아래 해설). 서버는 이름 대신 이 ID 로 만듭니다.',
     "openstack image list --long -c Name -c Tags -c Status\n"
     "id=$(openstack image list --tag golden --property os_distro=ubuntu --sort created_at:desc -f value -c ID | head -1)\n"
     "openstack server create --flavor m1.tiny --image $id --network app-net --wait app\n"
     "openstack server show app -c image\n\n"
     "# --tag·--sort·--limit 은 Glance 서버가 처리하지만 --property 는 openstackclient 가 받은 결과에서 거른다\n"
     "# 그래서 --limit 1 을 붙이면 서버가 '최신 golden 하나' 만 주고, 그게 ubuntu 가 아니면 빈 결과가 나온다. head -1 로 자른다\n"
     "# 같은 이름의 이미지가 여럿일 수 있으니 서버를 만들 때는 ID 를 쓴다",
     ospy('n = net("app-net", "10.20.0.0/24")\n' + UP + 'import random, time\n'
          'plan = [("ubuntu", True, 0), ("rocky", True, 0), ("ubuntu", True, 1), ("ubuntu", False, 0), ("rocky", True, 0)]\n'
          'nm = ["base-%s" % x for x in random.sample(["alpha", "bravo", "delta", "kilo", "omega", "sierra"], 5)]\n'
          'd = os.urandom(1048576)\nt = ""\n'
          'for (dist, gold, tgt), name in zip(plan, nm):\n'
          '    i = up(name, d, os_distro=dist, tags=["golden"] if gold else [])\n'
          '    if tgt: t = i.id\n'
          '    time.sleep(1.2)\n'
          'open("/var/tmp/.lab_img", "w").write(t)\n'),
     [chk('app 이 최신 골든 ubuntu 이미지로 떠 있다',
          sdk('s = c.compute.find_server("app")\n'
              's = s and c.compute.get_server(s.id)\n'
              'print("ok" if s and s.status == "ACTIVE" and s.image.id == open("/var/tmp/.lab_img").read().strip() else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 4 새 버전으로 갈아 끼우기
b.nt('새 버전 이미지로 갈아 끼우기',
     '팀의 스크립트는 이미지를 이름 `app-base` 로 찾습니다. 새 버전 파일 `/root/app-base-v2.raw` 가 나왔으니\n\n'
     '- 지금의 `app-base` 는 **지우지 말고** 이름을 `app-base-v1` 로 바꿉니다(같은 이미지, 같은 ID).\n'
     '- 새 파일을 `app-base` 라는 이름으로 올리고(`raw`, `bare`) 속성 `version=2` 를 붙입니다.',
     '`openstack image set --name app-base-v1 app-base` 로 이름만 바꿉니다. 이어서 `openstack image create --disk-format raw --container-format bare --file /root/app-base-v2.raw --property version=2 app-base`.',
     "openstack image set --name app-base-v1 app-base\n"
     "openstack image create --disk-format raw --container-format bare --file /root/app-base-v2.raw --property version=2 app-base\n"
     "openstack image list --long -c ID -c Name -c Checksum\n\n"
     "# 옛 이미지를 지우면 그것으로 만든 서버를 다시 굽거나 되돌릴 수 없다. 이름만 비켜 두면 스크립트는 새 이미지를 쓰고 옛 것은 남는다\n"
     "# 같은 이름으로 먼저 올리면 app-base 가 둘이 되어 이름으로 찾는 스크립트가 '여러 개' 오류를 낸다",
     ospy(UP + 'i = up("app-base", os.urandom(1048576), version="1")\n'
          'd = os.urandom(1048576)\nopen("/root/app-base-v2.raw", "wb").write(d)\n'
          'open("/var/tmp/.lab_keep", "w").write(i.id + " " + hashlib.md5(d).hexdigest())\n'),
     [chk('옛 이미지가 같은 ID 로 app-base-v1 이고, app-base 는 새 파일 하나에 version=2 다',
          sdk(PROP + 'old, md = open("/var/tmp/.lab_keep").read().split()\n'
              'ims = list(c.image.images(owner=c.current_project_id))\n'
              'o = [i for i in ims if i.id == old]\nnw = [i for i in ims if i.name == "app-base"]\n'
              'ok = len(o) == 1 and o[0].name == "app-base-v1" and str(prop(o[0], "version")) == "1" and len(nw) == 1 and nw[0].checksum == md and str(prop(nw[0], "version")) == "2" and nw[0].status == "active"\n'
              'print("ok" if ok else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 5 백업하고 되살리기
b.nt('지우기 전에 파일로 백업하고 되살리기',
     '저장소를 옮기느라 이미지 `legacy-app` 을 지웠다가 다시 올려야 합니다.\n\n'
     '1. 지우기 전에 `/root/backup/legacy-app.img` 로 내려받아 둡니다.\n2. `legacy-app` 을 지웁니다.\n'
     '3. 백업 파일로 다시 올립니다. 이름, 디스크·컨테이너 형식, 속성(`team`, `os_distro`), 최소 RAM 을 원래와 같게 합니다.',
     '지우기 전에 `openstack image show legacy-app -f json` 을 파일로 남겨 두면 원래 값을 다시 볼 수 있습니다. 내려받기는 `openstack image save --file …`, 다시 올리기는 `openstack image create … --property … --min-ram …`.',
     "mkdir -p /root/backup\nopenstack image show legacy-app -f json > /root/backup/legacy-app.json\n"
     "openstack image save --file /root/backup/legacy-app.img legacy-app\n"
     "j=/root/backup/legacy-app.json\nopenstack image delete legacy-app\n"
     "openstack image create --file /root/backup/legacy-app.img \\\n"
     "  --disk-format $(jq -r .disk_format $j) --container-format $(jq -r .container_format $j) \\\n"
     "  --property team=$(jq -r .properties.team $j) --property os_distro=$(jq -r .properties.os_distro $j) \\\n"
     "  --min-ram $(jq -r .min_ram $j) legacy-app\n"
     "openstack image show legacy-app -c checksum -c properties -c min_ram\n\n"
     "# 다시 올리면 ID 가 새로 생긴다. 그 이미지로 만든 서버의 image 칸은 옛 ID 를 가리키니, 되살릴 일이 있으면 ID 를 쓰는 곳도 고친다\n"
     "# 내용이 같으면 checksum(MD5)·os_hash_value 가 같으니 백업이 온전한지 이것으로 확인한다",
     ospy(UP + 'import random\n'
          'd = os.urandom(1048576)\n'
          'w = random.choice(["team-b", "team-c", "team-d"])\no = random.choice(["centos", "debian", "rocky"])\nr = random.choice([256, 512, 768])\n'
          'open("/tmp/.u", "wb").write(d)\n'
          'i = c.image.create_image(name="legacy-app", filename="/tmp/.u", disk_format="raw", container_format="bare", wait=True, visibility="private", team=w, os_distro=o, min_ram=r)\n'
          'os.remove("/tmp/.u")\n'
          'open("/var/tmp/.lab_keep", "w").write(" ".join([i.id, hashlib.md5(d).hexdigest(), w, o, str(r)]))\n'),
     [chk('백업 파일이 원본과 같고, legacy-app 이 새 ID 로 원래 값 그대로 되살아났다',
          sdk(PROP + 'import hashlib\n'
              'old, md, w, o, r = open("/var/tmp/.lab_keep").read().split()\n'
              'bk = hashlib.md5(open("/root/backup/legacy-app.img", "rb").read()).hexdigest()\n'
              'm = [i for i in c.image.images(owner=c.current_project_id) if i.name == "legacy-app"]\n'
              'i = m[0] if len(m) == 1 else None\n'
              'ok = bk == md and i and i.id != old and i.status == "active" and i.checksum == md and i.disk_format == "raw" and i.container_format == "bare" and str(prop(i, "team")) == w and str(prop(i, "os_distro")) == o and str(i.min_ram) == r\n'
              'print("ok" if ok else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 6 이름에서 속성 채우기
POOL = ["ubuntu-22.04-web", "ubuntu-24.04-ci", "rocky-9.4-db", "debian-12-cache", "rocky-8.10-legacy", "debian-11-batch"]
b.nt('이름에서 os_distro·os_version 채우기',
     '스케줄러와 비용 보고서가 이미지 속성 `os_distro`, `os_version` 을 읽는데, 내 이미지 중 몇 개는 이 속성이 비어 있습니다. 이미지 이름은 `배포판-버전-용도` 꼴(예: `rocky-9.4-db`)입니다. 이름이 이 꼴인 이미지마다 두 속성을 이름에 맞게 채우세요. 이미 맞게 들어 있는 이미지는 그대로 둬도 됩니다.',
     '`openstack image list -f value -c Name` 에서 `-` 가 두 개인 이름을 골라 `cut -d- -f1`, `cut -d- -f2` 로 나눕니다. `openstack image set --property os_distro=… --property os_version=… 이름`.',
     "for i in $(openstack image list -f value -c Name | grep -E '^[^-]+-[^-]+-[^-]+$'); do\n"
     "  d=$(echo $i | cut -d- -f1); v=$(echo $i | cut -d- -f2)\n"
     "  openstack image set --property os_distro=$d --property os_version=$v $i\ndone\n"
     "openstack image list --long -c Name -c Properties\n\n"
     "# 이름은 사람이 읽으라고 있고, 도구는 속성을 읽는다. 이름에만 정보가 있으면 자동화가 그 정보를 못 쓴다\n"
     "# os_distro 값은 libosinfo 의 짧은 이름(ubuntu·rocky·debian)을 쓰는 것이 관례다",
     ospy(UP + 'import random\n'
          'd = os.urandom(1048576)\n'
          'nm = random.sample(' + repr(POOL).replace("'", '"') + ', 4)\n'
          'for k, x in enumerate(nm):\n'
          '    kw = {"os_distro": x.split("-")[0], "os_version": x.split("-")[1]} if k == 0 else {}\n'
          '    up(x, d, **kw)\n'),
     [chk('이름이 배포판-버전-용도 인 이미지 넷 모두 속성이 이름과 맞다',
          sdk(PROP + 'm = [i for i in c.image.images(owner=c.current_project_id) if i.name.count("-") == 2]\n'
              'ok = len(m) == 4 and all(str(prop(i, "os_distro")) == i.name.split("-")[0] and str(prop(i, "os_version")) == i.name.split("-")[1] for i in m)\n'
              'print("ok" if ok else "no")\n') + ' 2>/dev/null | grep -qx ok')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /root/golden.sha256
openstack image save --file /tmp/a.img app-v1-a
openstack image save --file /tmp/b.img app-v1-b
openstack image save --file /tmp/c.img app-v1-c
sha256sum /tmp/a.img /tmp/b.img /tmp/c.img

# 지문이 같은 것은 app-v1-a 다. 목록에서 그 ID 를 보고 적은 뒤 나머지를 지운다
openstack image list
echo 2d40948e-618a-4781-a8cb-ef2d2fdfffda > /tmp/good.txt
openstack image delete app-v1-b app-v1-c

# 빌드 서버와 Glance 가 쓰는 해시 종류가 다르면 내려받아 직접 계산하는 수밖에 없다
# 이미지 ID 는 다시 올리면 바뀌니, 맞는 것을 남기고 나머지를 지운다(다시 올리지 않는다)''',
    2: EX + '''cat /root/hw.txt
openstack image set --property hw_rng_model=virtio --property hw_qemu_guest_agent=no --property hw_disk_bus=virtio --min-ram 1024 db-base
openstack image show db-base -c properties -c min_ram

# Nova 는 서버를 만들 때 이미지의 hw_* 속성을 읽어 가상 디스크 버스·NIC 모델·게스트 에이전트 채널을 정한다
# 플레이버 extra spec 과 겹치면 플레이버 쪽이 우선이거나 충돌로 거절되니, 이미지 쪽에는 '이 OS 가 필요한 것' 만 둔다''',
    3: EX + '''# 최근에 만든 것이 맨 위에 나온다
openstack image list --tag golden --property os_distro=ubuntu --sort created_at:desc

# 첫 줄의 ID 로 서버를 만든다
openstack server create --flavor m1.tiny --image 26eacd88-8a11-495e-9af1-1a21368d6677 --network app-net --wait app
openstack server show app -c image

# --tag·--sort·--limit 은 Glance 서버가 처리하지만 --property 는 openstackclient 가 받은 결과에서 거른다
# 그래서 --limit 1 을 붙이면 서버가 '최신 golden 하나' 만 주고, 그게 ubuntu 가 아니면 빈 결과가 나온다. 여기서는 모두 받아 첫 줄을 고른다
# 같은 이름의 이미지가 여럿일 수 있으니 서버를 만들 때는 ID 를 쓴다''',
    5: EX + '''# 지우기 전에 원래 값을 보고 파일을 받아 둔다
openstack image show legacy-app
mkdir -p /root/backup
openstack image save --file /root/backup/legacy-app.img legacy-app
ls -l /root/backup

# 지우고 같은 값으로 다시 올린다
openstack image delete legacy-app
openstack image create --file /root/backup/legacy-app.img --disk-format raw --container-format bare --property team=team-b --property os_distro=rocky --min-ram 256 legacy-app

# 다시 올리면 ID 가 새로 생긴다. 그 이미지로 만든 서버의 image 칸은 옛 ID 를 가리키니, 되살릴 일이 있으면 ID 를 쓰는 곳도 고친다
# 내용이 같으면 checksum(MD5)·os_hash_value 가 같으니 백업이 온전한지 이것으로 확인한다''',
    6: EX + '''openstack image list

# 이름의 첫 칸이 배포판, 둘째 칸이 버전이다
openstack image set --property os_distro=debian --property os_version=12 debian-12-cache
openstack image set --property os_distro=rocky --property os_version=9.4 rocky-9.4-db
openstack image set --property os_distro=ubuntu --property os_version=22.04 ubuntu-22.04-web
openstack image set --property os_distro=ubuntu --property os_version=24.04 ubuntu-24.04-ci
openstack image list --long -c Name -c Properties

# 이름은 사람이 읽으라고 있고, 도구는 속성을 읽는다. 이름에만 정보가 있으면 자동화가 그 정보를 못 쓴다
# os_distro 값은 libosinfo 의 짧은 이름(ubuntu·rocky·debian)을 쓰는 것이 관례다''',
})

if __name__ == '__main__':
    preview(b)
