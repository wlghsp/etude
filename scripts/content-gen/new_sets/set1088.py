import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy, PY
# 세트 1088: OpenStack 단원 39(스토리지와 이미지) 실습 2 — 이미지 요구 사양(min_ram·min_disk), 디스크 형식 검사, 옛 이미지 숨기기,
#   지우기 전에 쓰는 서버 찾기, 내 이미지 용량 합계. 1063 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "컨텐츠 보강, 실습 보강 작업 시작하자". OpenStack 실습 비율 13.5% → 29% 목표.
# 샌드박스 openstack(학습자 member, 플레이버 m1.tiny 512MB·1GB, m1.small 1024MB·2GB). 2026-12-07 클라우드 제어부에서 확인:
#   min_ram 1024 이미지로 m1.tiny 서버 → 400 "Flavor's memory is too small for requested image."
#   min_disk 5 이미지로 m1.small → 400 "Flavor's disk is smaller than the minimum size specified in image metadata…"
#   raw 내용을 --disk-format qcow2 로 올리면 415 Unsupported Media Type(Glance 형식 검사). image set --hidden(os_hidden)은 기본 목록에서 빠지고
#   image list --hidden 에 보인다. server list --image 이미지 로 그 이미지를 쓰는 서버를 거른다.
# 비교한 세트: 1063(속성·해시·보호·공유·비활성·저장 한도), 360·388(Glance 퀴즈), 608(이미지 올리기·속성, 샘플 읽기).

def sdk(code):
    src = 'import openstack\nc = openstack.connect()\n' + code
    assert "'" not in src
    return f"{PY} -c '{src}'"

def mk(path, mb, seed):
    return f"yes {seed} | head -c {mb * 1048576} > {path}"

def up(name, f, extra=''):
    return f'c.image.create_image(name="{name}", filename="{f}", disk_format="raw", container_format="bare", wait=True, allow_duplicates=True{extra})\n'

b = SetBuilder(1088, 'OpenStack 이미지 손연습 2: 이미지가 요구하는 사양, 최소 사양 적어 두기, 형식을 속인 이미지, 옛 이미지 숨기기, 지우기 전에 쓰는 서버 찾기, 용량 합계',
               'Glance 이미지를 운영하면서 자주 겪는 일을 진짜 openstack 명령으로 합니다. 이미지의 최소 사양 때문에 서버가 안 만들어지는 경우를 풀고, 최소 사양을 적어 두고, 형식을 잘못 적어 거절된 업로드를 고치고, 옛 이미지를 지우지 않고 숨기고, 지우기 전에 그 이미지를 쓰는 서버를 찾고, 내 이미지가 쓰는 용량을 셉니다.',
               'openstack', 'OpenStack', 39, 0, '📀',
               [{"title": "openstack image 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/image-v2.html"},
                {"title": "Glance 이미지 속성(min_ram·min_disk·os_hidden)", "url": "https://docs.openstack.org/glance/latest/admin/useful-image-properties.html"},
                {"title": "디스크·컨테이너 형식", "url": "https://docs.openstack.org/glance/latest/user/formats.html"}], 1088)
b.use_case = '이미지 최소 사양·형식 오류를 바로 풀고, 옛 이미지를 숨기고, 지우기 전에 쓰는 서버를 확인할 수 있어요.'

NET = 'n = net("app-net", "10.20.0.0/24")\n'

# 1 min_ram
b.nt('이미지가 요구하는 사양에 맞는 플레이버 고르기',
     '이미지 `analytics` 로 서버 `ana1` 을 만들려는데 오류가 납니다. 오류를 읽고, 이미지의 요구 사양을 만족하는 **가장 작은** 플레이버로 `ana1` 을 만드세요(네트워크 `app-net`). 이미지는 고치지 않습니다.',
     '"Flavor\'s memory is too small for requested image" 는 플레이버 RAM 이 이미지의 `min_ram` 보다 작다는 뜻입니다. `openstack image show analytics -c min_ram -c min_disk` 와 `openstack flavor list` 를 비교합니다.',
     "openstack server create --flavor m1.tiny --image analytics --network app-net ana1 2>&1 | tail -1   # 400 Flavor's memory is too small\n"
     "openstack image show analytics -c min_ram -c min_disk\nopenstack flavor list\n"
     "openstack server create --flavor m1.small --image analytics --network app-net --wait ana1\n\n"
     "# 이미지의 min_ram·min_disk 는 '이보다 작은 플레이버로는 만들지 말라' 는 표시다. Nova 가 서버를 만들기 전에 검사해 400 으로 거절한다",
     'yes ana | head -c 1048576 > /tmp/.a && ' + ospy(NET + up('analytics', '/tmp/.a', ', min_ram=1024')) + ' && rm -f /tmp/.a',
     [chk('ana1 이 analytics 이미지와 m1.small 로 ACTIVE 다',
          sdk('s = c.compute.find_server("ana1")\ni = c.image.find_image("analytics")\n'
              'print("ok" if s and i and i.min_ram == 1024 and s.status == "ACTIVE" and s.flavor["original_name"] == "m1.small" and s.image["id"] == i.id else "no")\n') + ' | grep -qx ok')])

# 2 최소 사양 적어 두기
b.nt('이미지에 최소 사양 적어 두기',
     '이미지 `db-base` 로 만든 서버가 RAM 이 모자라 자꾸 죽습니다. 앞으로는 너무 작은 플레이버로 아예 만들 수 없게, `db-base` 에 **최소 RAM 1024MB, 최소 디스크 2GB** 를 적어 두세요. 이미지를 다시 올리지 않습니다.',
     '`openstack image set --min-ram 1024 --min-disk 2 db-base` 로 바꿉니다. 이미 만들어진 서버에는 영향이 없고, 새로 만들 때만 검사합니다.',
     "openstack image set --min-ram 1024 --min-disk 2 db-base\nopenstack image show db-base -c min_ram -c min_disk\n"
     "openstack server create --flavor m1.tiny --image db-base --network app-net t 2>&1 | tail -1   # 이제 400 으로 막힌다\n\n"
     "# min_ram 단위는 MB, min_disk 단위는 GB 다",
     'yes db | head -c 1048576 > /tmp/.d && ' + ospy(NET + up('db-base', '/tmp/.d')) + ' && rm -f /tmp/.d && '
     + ospy('i = c.image.find_image("db-base")\nopen("/var/tmp/.lab_db", "w").write(i.id)\n'),
     [chk('같은 db-base 의 min_ram 1024·min_disk 2 다',
          sdk('i = c.image.find_image("db-base")\n'
              'print("ok" if i and i.id == open("/var/tmp/.lab_db").read().strip() and i.min_ram == 1024 and i.min_disk == 2 else "no")\n') + ' | grep -qx ok')])

# 3 형식
b.nt('형식을 잘못 적어 거절된 이미지 올리기',
     '동료가 `/root/app.img` 를 `--disk-format qcow2` 로 올리다 `415 Unsupported Media Type` 으로 실패했다고 합니다. 파일의 실제 형식을 확인하고, 맞는 디스크 형식으로 이미지 `app` 을 올려 `active` 로 만드세요(컨테이너 형식 `bare`). 남은 실패 이미지가 있으면 정리합니다.',
     'Glance 는 올라온 내용이 적힌 형식과 맞는지 검사합니다. qcow2 파일은 맨 앞 4바이트가 `QFI` 와 `0xfb` 입니다: `head -c 4 /root/app.img | od -c`. 그런 머리글이 없는 디스크 이미지는 `raw` 입니다.',
     "openstack image create --disk-format qcow2 --container-format bare --file /root/app.img app 2>&1 | tail -1   # 415\n"
     "head -c 4 /root/app.img | od -c       # QFI 373 이 아니다 → raw\n"
     "openstack image list --long -c ID -c Name -c Status\n"
     "openstack image list -f value -c ID -c Name -c Status | awk '$2==\"app\" && $3!=\"active\"{print $1}' | xargs -r openstack image delete\n"
     "openstack image create --disk-format raw --container-format bare --file /root/app.img app\n\n"
     "# 형식을 속인 이미지는 하이퍼바이저가 엉뚱하게 해석해 부팅이 안 되거나, 호스트 파일을 읽게 만드는 공격에 쓰인다. 그래서 Glance 가 업로드 때 검사한다\n"
     "# 실패한 업로드는 queued 이미지로 남을 수 있으니 목록에서 확인해 지운다",
     mk('/root/app.img', 2, 'app-raw-disk'),
     [chk('app 하나가 raw 로 active 이고 내용이 파일과 같다',
          'l=$(openstack image list --long -f json) && [ "$(printf "%s\\n" "$l" | jq -r \'[.[] | select(.Name == "app") | "\\(.Status) \\(."Disk Format") \\(."Hash Value")"] | join("|")\')" = "active raw $(sha512sum < /root/app.img | cut -d" " -f1)" ]')])

# 4 숨기기
b.nt('옛 이미지를 지우지 않고 목록에서 숨기기',
     '이미지 목록에 우분투 이미지가 여러 버전 있어 사람들이 옛 버전을 고릅니다. 속성 `os_version` 이 `22.04` 보다 **오래된** 이미지(`18.04`, `20.04`)에 태그 `deprecated` 를 달고, 기본 목록에서 **숨기세요**. 지우지는 않습니다(그 이미지로 만든 서버를 다시 구울 때 필요).',
     '`openstack image set --tag deprecated --hidden 이미지` 로 태그를 달고 숨깁니다. 숨긴 이미지는 `openstack image list` 에 안 나오고 `openstack image list --hidden` 에 나오며, ID 나 이름으로는 여전히 쓸 수 있습니다.',
     "openstack image list --long -c Name -c Tags\n"
     "for i in $(openstack image list -f value -c Name); do\n"
     "  v=$(openstack image show $i -f json | jq -r '.properties.os_version // empty')\n"
     "  case $v in 18.04|20.04) openstack image set --tag deprecated --hidden $i;; esac\ndone\n"
     "openstack image list; openstack image list --hidden\n\n"
     "# 숨긴 이미지(os_hidden)는 목록에서만 빠진다. 지우면 그 이미지로 만든 서버를 rebuild·evacuate 할 때 문제가 생길 수 있다",
     'yes u | head -c 1048576 > /tmp/.u && ' + ospy('import random\n'
          'vs = ["18.04", "20.04", "22.04", "24.04"]\nnames = ["ubuntu-a", "ubuntu-b", "ubuntu-c", "ubuntu-d"]\nrandom.shuffle(vs)\n'
          'for nm, v in zip(names, vs):\n'
          '    c.image.create_image(name=nm, filename="/tmp/.u", disk_format="raw", container_format="bare", wait=True, allow_duplicates=True, os_distro="ubuntu", os_version=v)\n') + ' && rm -f /tmp/.u',
     [chk('18.04·20.04 만 deprecated 태그와 숨김이 있고 넷 다 남아 있다',
          sdk('r = []\n'
              'for i in c.image.images(os_hidden=True):\n    r.append(i)\n'
              'for i in c.image.images(os_hidden=False):\n    r.append(i)\n'
              'def ver(i):\n    return getattr(i, "os_version", None) or (i.properties or {}).get("os_version")\n'
              'mine = [i for i in r if i.name.startswith("ubuntu-")]\n'
              'ok = len(mine) == 4 and all((ver(i) in ("18.04", "20.04")) == bool(i.is_hidden) == ("deprecated" in (i.tags or [])) for i in mine)\n'
              'print("ok" if ok else "no")\n') + ' | grep -qx ok')])

# 5 쓰는 서버
b.nt('이미지를 지우기 전에 쓰는 서버 찾기',
     '정리 대상 이미지 `old-base`, `tmp-build`, `test-img` 가 있습니다. 서버를 만든 이미지는 지우면 나중에 다시 굽기(rebuild)가 어려우니, **어떤 서버도 쓰지 않는 이미지만** 지우세요.\n\n'
     '그리고 남긴 이미지를 쓰는 서버 이름을 `/tmp/users.txt` 에 한 줄에 하나씩, 이름순으로 적으세요.',
     '`openstack server list --image 이미지` 는 그 이미지로 만든 서버만 보여 줍니다. 비어 있으면 지워도 됩니다.',
     "for i in old-base tmp-build test-img; do echo \"$i: $(openstack server list --image $i -f value -c Name | tr '\\n' ' ')\"; done\n"
     "for i in old-base tmp-build test-img; do [ -z \"$(openstack server list --image $i -f value -c Name)\" ] && openstack image delete $i; done\n"
     "for i in old-base tmp-build test-img; do openstack server list --image $i -f value -c Name 2>/dev/null; done | sort > /tmp/users.txt\n"
     "cat /tmp/users.txt\n\n"
     "# Glance 는 이미지를 쓰는 서버가 있어도 지우게 둔다. 지우기 전 확인은 운영자 몫이다",
     'yes b | head -c 1048576 > /tmp/.b && ' + ospy(NET + 'import random\n'
          'ims = {}\n'
          'for nm in ("old-base", "tmp-build", "test-img"):\n'
          '    ims[nm] = c.image.create_image(name=nm, filename="/tmp/.b", disk_format="raw", container_format="bare", wait=True, allow_duplicates=True)\n'
          'used = random.choice(["old-base", "tmp-build", "test-img"])\n'
          'ss = [c.compute.create_server(name=sn, flavor_id="m1.tiny", image_id=ims[used].id, networks=[{"uuid": n.id}]) for sn in ("svc-b", "svc-a")]\n'
          'for s in ss:\n    c.compute.wait_for_server(s, interval=0.5)\n'
          'open("/var/tmp/.lab_used", "w").write(used)\n') + ' && rm -f /tmp/.b',
     [chk('쓰는 이미지만 남았고 쓰는 서버를 적었다',
          sdk('names = sorted(i.name for i in c.image.images() if i.name in ("old-base", "tmp-build", "test-img"))\n'
              'print(" ".join(names))\n') + ' | grep -qx "$(cat /var/tmp/.lab_used)" && '
          '[ "$(grep -v "^$" /tmp/users.txt | tr "\\n" " ")" = "svc-a svc-b " ]')])

# 6 용량 합계
b.nt('내 프로젝트 이미지가 쓰는 용량 세기',
     '이미지 저장 한도(50MB)에 얼마나 남았는지 보려 합니다. **이 프로젝트가 가진**(공용 `cirros` 같은 남의 이미지는 빼고) 이미지들의 크기를 모두 더해 바이트 수를 `/tmp/used_bytes.txt` 에 숫자만 적으세요.',
     '`openstack image list --long` 에서 `Project` 가 내 프로젝트 ID 인 것만 고릅니다. 내 프로젝트 ID 는 `openstack token issue -c project_id` 로 봅니다. 고른 줄의 `Size` 를 `echo $((수 + 수))` 로 더합니다.',
     "p=$(openstack token issue -f value -c project_id)\n"
     "openstack image list --long -f json | jq --arg p $p '[.[] | select(.Project == $p) | .Size] | add' > /tmp/used_bytes.txt\n"
     "cat /tmp/used_bytes.txt\n\n"
     "# Glance 의 사용자 저장 한도는 그 프로젝트가 가진 이미지 크기의 합으로 센다. 공유받은 이미지·공용 이미지는 세지 않는다",
     'n=$(od -An -tu1 -N1 /dev/urandom | tr -d " ") && yes s | head -c $(( (n % 4 + 2) * 1048576 + n )) > /tmp/.s && yes t | head -c 3000000 > /tmp/.t && '
     + ospy('c.image.create_image(name="svc", filename="/tmp/.s", disk_format="raw", container_format="bare", wait=True)\n'
            'c.image.create_image(name="tools", filename="/tmp/.t", disk_format="raw", container_format="bare", wait=True)\n') + ' && echo $(( $(stat -c %s /tmp/.s) + 3000000 )) > /var/tmp/.lab_sum && rm -f /tmp/.s /tmp/.t',
     [chk('합계가 맞다',
          'p=$(openstack token issue -f value -c project_id) && [ "$(tr -d " \\n" < /tmp/used_bytes.txt)" = "$(openstack image list --long -f json | jq --arg p "$p" \'[.[] | select(.Project == $p) | .Size] | add\')" ] && [ "$(tr -d " \\n" < /tmp/used_bytes.txt)" = "$(cat /var/tmp/.lab_sum)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: '''# QFI 로 시작하지 않으면 qcow2 가 아니라 raw 다
head -c 4 /root/app.img | od -c

# 실패한 app 이미지가 남아 있으면 그 ID 로 지운다. 여기서는 없다
openstack image list

openstack image create --disk-format raw --container-format bare --file /root/app.img app
openstack image list

# 형식을 속인 이미지는 하이퍼바이저가 엉뚱하게 해석해 부팅이 안 되거나, 호스트 파일을 읽게 만드는 공격에 쓰인다. 그래서 Glance 가 업로드 때 검사한다
# 실패한 업로드는 queued 이미지로 남을 수 있으니 목록에서 확인해 지운다''',
    4: EX + '''openstack image list

# 이미지마다 os_version 을 본다
for i in ubuntu-a ubuntu-b ubuntu-c ubuntu-d; do echo $i; openstack image show $i -f json | grep os_version; done

# 18.04 와 20.04 인 이미지에 태그를 달고 숨긴다
openstack image set --tag deprecated --hidden ubuntu-b
openstack image set --tag deprecated --hidden ubuntu-d
openstack image list
openstack image list --hidden

# 숨긴 이미지(os_hidden)는 목록에서만 빠진다. 지우면 그 이미지로 만든 서버를 rebuild·evacuate 할 때 문제가 생길 수 있다''',
    5: EX + '''openstack server list --image old-base
openstack server list --image tmp-build
openstack server list --image test-img

# 서버가 나온 이미지는 tmp-build 뿐이다. 나머지를 지우고, 나온 서버 이름을 적는다
openstack image delete old-base test-img
echo svc-a > /tmp/users.txt
echo svc-b >> /tmp/users.txt

# Glance 는 이미지를 쓰는 서버가 있어도 지우게 둔다. 지우기 전 확인은 운영자 몫이다''',
    6: EX + '''openstack token issue -c project_id
openstack image list --long -c Name -c Size -c Project

# Project 가 내 프로젝트 ID 와 같은 줄의 Size 만 더한다
echo $((2097300 + 3000000)) > /tmp/used_bytes.txt
cat /tmp/used_bytes.txt

# Glance 의 사용자 저장 한도는 그 프로젝트가 가진 이미지 크기의 합으로 센다. 공유받은 이미지·공용 이미지는 세지 않는다''',
})

if __name__ == '__main__':
    preview(b)
