import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from gen_pilot_sets import *
from os_lab import ospy
# 세트 1063: OpenStack 단원 39(스토리지와 이미지) 첫 진짜 실습 — Glance. 퀴즈 360(Glance 이미지 기초) 바로 뒤에 둔다.
# 근거: 2026-12-07 Jiho "컨텐츠 보강, 실습 보강 작업 시작하자". OpenStack 실습 비율 13.5% → 29% 목표(lab-ratio-remaining).
# 샌드박스 openstack(공유 미니 클라우드, 학습자는 자기 프로젝트의 member). Glance 학습자 저장 한도 50MB(user_storage_quota).
#   2026-12-07 클라우드 제어부에서 확인: member 가 자기 이미지를 deactivate·activate 할 수 있다. 비활성 이미지로 서버를 만들면 400 "Image … is not active."
#   보호(protected) 이미지 삭제는 403 "… is protected and cannot be deleted." 공유는 --shared 뒤 image add project(없는 프로젝트 ID 도 받는다, 상태 pending).
#   한도를 넘는 업로드는 413 Request Entity Too Large. 서버 스냅숏(server image create)은 가짜 드라이버라 queued 에 멈춰 다루지 않는다.
# 비교한 세트: 360·388(Glance 퀴즈), 608(image create·속성·상태, 샘플 출력 읽기), 618(Ceph 연계 퀴즈+읽기).
#   608 은 출력을 읽기만 했다. 여기서는 내 프로젝트에서 직접 올리고, 해시로 확인하고, 보호·공유·비활성·한도를 다룬다.

def mk(path, mb, seed):
    """학습자 컨테이너에 크기 mb 인 내용이 정해진 파일을 만든다(같은 seed 면 같은 내용)."""
    return f"yes {seed} | head -c {mb * 1048576} > {path}"

b = SetBuilder(1063, 'OpenStack 이미지 손연습: 속성 달아 올리기, 해시로 확인하기, 보호된 옛 이미지 정리, 다른 프로젝트와 공유, 문제 이미지 막기',
               'Glance 이미지를 진짜 openstack 명령으로 다룹니다. 내 프로젝트에 이미지를 올리고, 받은 파일이 올린 것과 같은지 해시로 확인하고, 지우지 못하게 보호된 옛 이미지를 정리하고, 다른 팀과 공유하고, 문제가 생긴 이미지로 새 서버를 못 만들게 막습니다.',
               'openstack', 'OpenStack', 39, 0, '💿',
               [{"title": "openstack image 명령", "url": "https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/image-v2.html"},
                {"title": "Glance 이미지 공유", "url": "https://docs.openstack.org/glance/latest/admin/manage-images.html"},
                {"title": "Glance 이미지 속성 키", "url": "https://docs.openstack.org/glance/latest/admin/useful-image-properties.html"}], 1063)
b.use_case = '골든 이미지를 속성과 함께 올리고, 해시로 무결성을 확인하고, 옛 이미지 정리·팀 간 공유·문제 이미지 차단을 직접 할 수 있어요.'

IMG = 'openstack image show {0} -f json'

# 1 속성 달아 올리기
b.nt('이미지에 속성과 태그 달아 올리기',
     '`/root/web-base.raw` 는 팀이 만든 웹 서버용 디스크 이미지입니다. 이 파일을 이름 `web-base` 로 올리세요. 형식은 디스크 `raw`, 컨테이너 `bare` 이고, 다른 프로젝트에는 보이지 않게(`private`) 합니다.\n\n'
     '이미지를 고를 때 쓸 수 있게 속성 `os_distro=ubuntu`, `os_version=24.04` 를 달고, 태그 `golden` 을 붙이세요. 다 올라가 `active` 가 되어야 합니다.',
     '`openstack image create` 에 `--file`, `--disk-format`, `--container-format`, `--private`, `--property 키=값`(여러 번), `--tag 태그` 를 함께 줍니다. 올린 뒤 `openstack image show web-base` 로 확인합니다.',
     "openstack image create --file /root/web-base.raw --disk-format raw --container-format bare --private \\\n"
     "  --property os_distro=ubuntu --property os_version=24.04 --tag golden web-base\n"
     "openstack image show web-base -c status -c visibility -c properties -c tags\n\n"
     "# os_distro·os_version 은 Glance 가 권하는 표준 속성 키다. 스케줄러·대시보드·자동화가 이 키로 이미지를 고른다\n"
     "# 태그는 목록에서 거르는 데 쓴다: openstack image list --tag golden",
     mk('/root/web-base.raw', 2, 'web-base'),
     [chk('web-base 가 raw·bare·private·active 이고 내용이 파일과 같다',
          f'j=$({IMG.format("web-base")}) && [ "$(printf "%s\\n" "$j" | jq -r \'"\\(.status) \\(.disk_format) \\(.container_format) \\(.visibility)"\')" = "active raw bare private" ] && '
          '[ "$(printf "%s\\n" "$j" | jq -r .properties.os_hash_value)" = "$(sha512sum < /root/web-base.raw | cut -d" " -f1)" ]'),
      chk('속성 os_distro=ubuntu·os_version=24.04 와 태그 golden 이 있다',
          f'[ "$({IMG.format("web-base")} | jq -r \'"\\(.properties.os_distro) \\(.properties.os_version) \\(.tags | index("golden") != null)"\')" = "ubuntu 24.04 true" ]')])

# 2 해시로 확인
b.nt('받은 파일이 올린 이미지와 같은지 해시로 확인하기',
     '이미지 `app-v3` 를 받아서 다른 곳에 옮기려 합니다. `/root/candidates/` 에는 누군가 미리 받아 둔 파일 세 개가 있는데, 어느 것이 `app-v3` 와 같은지 모릅니다.\n\n'
     '1. `app-v3` 를 Glance 에서 직접 받아 `/tmp/app-v3.raw` 로 저장하세요.\n'
     '2. `/root/candidates/` 의 파일 중 `app-v3` 와 내용이 같은 파일의 이름(예: `b.raw`)을 `/tmp/match.txt` 에 적으세요. Glance 가 기록한 해시와 비교해서 찾으세요.',
     '`openstack image save --file 경로 이미지` 로 받습니다. `openstack image show app-v3` 의 `properties` 안 `os_hash_algo`·`os_hash_value` 가 Glance 가 올릴 때 계산한 해시(기본 sha512)이고, `sha512sum` 으로 각 파일의 해시를 내서 비교합니다.',
     "openstack image save --file /tmp/app-v3.raw app-v3\n"
     "h=$(openstack image show app-v3 -f json | jq -r .properties.os_hash_value)\n"
     "openstack image show app-v3 -c properties     # os_hash_algo=sha512, os_hash_value=...\n"
     "for f in /root/candidates/*; do [ \"$(sha512sum < $f | cut -d' ' -f1)\" = \"$h\" ] && basename $f; done > /tmp/match.txt\n"
     "cat /tmp/match.txt\n\n"
     "# checksum 열은 예전부터 있던 md5 다. 위조를 막는 확인에는 os_hash_value(sha512) 를 쓴다. 값만 뽑기: openstack image show app-v3 -f json | jq -r .properties.os_hash_value\n"
     "# openstack image save 는 받으면서 해시를 비교해 다르면 'checksum mismatch' 로 멈춘다",
     'mkdir -p /root/candidates && ' + mk('/tmp/.v3', 3, 'app-v3-release') + ' && ' + mk('/root/candidates/a.raw', 3, 'app-v3-rc1') + ' && '
     + mk('/root/candidates/c.raw', 3, 'app-v3-rc2') + ' && cp /tmp/.v3 /root/candidates/b.raw && '
     'n=$(od -An -tu1 -N1 /dev/urandom | tr -d " ") && case $((n % 3)) in 0) mv /root/candidates/b.raw /root/candidates/t && mv /root/candidates/a.raw /root/candidates/b.raw && mv /root/candidates/t /root/candidates/a.raw;; 1) mv /root/candidates/b.raw /root/candidates/t && mv /root/candidates/c.raw /root/candidates/b.raw && mv /root/candidates/t /root/candidates/c.raw;; esac && '
     + ospy('c.image.create_image(name="app-v3", filename="/tmp/.v3", disk_format="raw", container_format="bare", wait=True)\n') + ' && rm -f /tmp/.v3',
     [chk('/tmp/app-v3.raw 가 Glance 의 app-v3 와 같다',
          '[ -s /tmp/app-v3.raw ] && [ "$(sha512sum < /tmp/app-v3.raw | cut -d" " -f1)" = "$(openstack image show app-v3 -f json | jq -r .properties.os_hash_value)" ]'),
      chk('같은 파일 이름 하나만 적었다',
          'h=$(sha512sum < /tmp/app-v3.raw | cut -d" " -f1) && m=$(for f in /root/candidates/*; do [ "$(sha512sum < $f | cut -d" " -f1)" = "$h" ] && basename $f; done; true) && [ -n "$m" ] && [ "$(tr -d " \\n" < /tmp/match.txt)" = "$m" ]')])

# 3 보호된 옛 이미지
b.nt('보호된 옛 이미지 정리하기',
     '프로젝트에 해마다 만든 기본 이미지 `base-2024`, `base-2025`, `base-2026` 이 있고, 셋 다 실수로 지워지지 않게 보호(`protected`)되어 있습니다.\n\n'
     '이제 `base-2026` 만 쓰므로 `base-2024`, `base-2025` 를 지우세요. `base-2026` 은 남기고 **보호도 그대로** 두어야 합니다.',
     '보호된 이미지는 `openstack image delete` 가 403 으로 거절합니다. `openstack image set --unprotected 이름` 으로 보호를 푼 뒤 지웁니다.',
     "openstack image list --long -c Name -c Protected\n"
     "openstack image delete base-2024        # 403 ... is protected and cannot be deleted\n"
     "openstack image set --unprotected base-2024\nopenstack image set --unprotected base-2025\n"
     "openstack image delete base-2024 base-2025\nopenstack image list\n\n"
     "# protected 는 권한이 아니라 실수 방지 장치다. 지울 권한이 있는 사람도 먼저 풀어야 해서, 지우려는 이미지가 맞는지 한 번 더 보게 된다",
     ospy('import subprocess\n'
          'for y in (2024, 2025, 2026):\n'
          '    subprocess.run("yes base-%d | head -c 1048576 > /tmp/.b" % y, shell=True, check=True)\n'
          '    c.image.create_image(name="base-%d" % y, filename="/tmp/.b", disk_format="raw", container_format="bare", is_protected=True, wait=True)\n') + ' && rm -f /tmp/.b',
     [chk('base-2024·base-2025 가 없고 원래 base-2026 이 보호된 채 남아 있다',
          '[ "$(openstack image list --long -f json | jq -r \'[.[] | select(.Name | startswith("base-")) | "\\(.Name)=\\(.Protected)=\\(."Hash Value")"] | sort | join(" ")\')" = "base-2026=true=$(yes base-2026 | head -c 1048576 | sha512sum | cut -d" " -f1)" ]')])

# 4 공유
PARTNER = "od -An -tx1 -N16 /dev/urandom | tr -d ' \\n' > /root/partner-project.txt"
b.nt('이미지를 다른 프로젝트와 공유하기',
     '데이터 팀도 이미지 `team-tool` 을 써야 합니다. 데이터 팀 프로젝트 ID 는 `/root/partner-project.txt` 에 있습니다.\n\n'
     '`team-tool` 을 **모두에게 공개하지 말고** 데이터 팀 프로젝트에게만 보이게 공유하세요. (데이터 팀이 수락하기 전이라 멤버 상태는 `pending` 으로 보입니다.)',
     '이미지의 공개 범위(visibility)를 `shared` 로 바꾸고(`openstack image set --shared`), `openstack image add project 이미지 프로젝트ID` 로 멤버를 더합니다. `openstack image member list 이미지` 로 확인합니다.',
     "p=$(cat /root/partner-project.txt)\nopenstack image set --shared team-tool\nopenstack image add project team-tool $p\nopenstack image member list team-tool\n\n"
     "# 받는 쪽이 openstack image set --accept 이미지ID 로 수락하면 멤버 상태가 accepted 가 되고 자기 이미지 목록에 보인다\n"
     "# --public 은 모든 프로젝트에 보이고 보통 관리자만 할 수 있다. 한두 팀에게만 줄 때는 shared + 멤버를 쓴다",
     PARTNER + ' && ' + mk('/tmp/.t', 1, 'team-tool') + ' && ' + ospy('c.image.create_image(name="team-tool", filename="/tmp/.t", disk_format="raw", container_format="bare", visibility="private", wait=True)\n') + ' && rm -f /tmp/.t',
     [chk('team-tool 이 shared 이고 데이터 팀만 멤버다',
          '[ "$(openstack image show team-tool -f value -c visibility)" = shared ] && '
          '[ "$(openstack image member list team-tool -f value -c "Member ID" | sort | tr "\\n" " ")" = "$(cat /root/partner-project.txt) " ]')])

# 5 문제 이미지 막기 + 한도
b.nt('문제 이미지로 새 서버를 못 만들게 막고, 저장 한도 안에서 새 이미지 올리기',
     '이미지 `api-2026-12` 에 커널 버그가 있다는 보고가 왔습니다. 원인을 조사해야 하니 **지우지는 말고**, 이 이미지로 새 서버를 만들 수 없게 막으세요.\n\n'
     '그다음 고친 이미지 `/root/api-fixed.raw` 를 이름 `api-2026-12b`(`raw`·`bare`)로 올려야 하는데, 프로젝트의 이미지 저장 한도(50MB)가 거의 찼습니다. **이름이 `tmp-` 로 시작하는 임시 이미지는 모두** 지우고, 다른 이미지는 그대로 둔 채 올리세요.',
     '`openstack image set --deactivate 이미지` 는 이미지를 남긴 채 새 서버 생성과 내려받기를 막습니다(되돌릴 때는 `--activate`). 올리다 `413 Request Entity Too Large` 가 나면 한도를 넘은 것이니 `openstack image list --long` 의 크기를 보고 지울 것을 고릅니다.',
     "openstack image set --deactivate api-2026-12\n"
     "openstack image create --file /root/api-fixed.raw --disk-format raw --container-format bare api-2026-12b   # 413\n"
     "openstack image list --long -c Name -c Size -c Status\n"
     "openstack image list -f value -c Name | grep '^tmp-' | xargs openstack image delete\n"
     "openstack image create --file /root/api-fixed.raw --disk-format raw --container-format bare api-2026-12b\n\n"
     "# deactivated 이미지로 서버를 만들면 400 'Image ... is not active.' 이미 돌고 있는 서버에는 영향이 없다\n"
     "# 한도는 프로젝트의 모든 이미지 크기를 더해 본다. 413 으로 실패한 업로드의 이미지 기록은 남지 않는다(이 실습 환경에서 확인). 혹시 queued 로 남으면 지운다",
     mk('/tmp/.a', 6, 'api-bug') + ' && ' + mk('/tmp/.k', 12, 'keep') + ' && ' + mk('/tmp/.x', 8, 'tmp') + ' && ' + mk('/root/api-fixed.raw', 26, 'api-fixed') + ' && '
     + ospy('def up(n, f):\n'
            '    c.image.create_image(name=n, filename=f, disk_format="raw", container_format="bare", wait=True)\n'
            'up("api-2026-12", "/tmp/.a")\n'
            'up("db-base", "/tmp/.k")\n'
            'up("tmp-build-1", "/tmp/.x")\n'
            'up("tmp-build-2", "/tmp/.x")\n') + ' && rm -f /tmp/.a /tmp/.k /tmp/.x',
     [chk('api-2026-12 은 남아 있고 deactivated 다', '[ "$(openstack image show api-2026-12 -f value -c status)" = deactivated ]'),
      chk('tmp- 이미지만 지웠고 api-2026-12b 가 고친 파일로 active 다',
          'l=$(openstack image list --long -f json) && [ "$(printf "%s\\n" "$l" | jq -r \'[.[] | .Name] | sort | join(" ")\')" = "api-2026-12 api-2026-12b cirros db-base" ] && '
          '[ "$(printf "%s\\n" "$l" | jq -r \'.[] | select(.Name == "api-2026-12b") | .Status\')" = active ] && '
          '[ "$(openstack image show api-2026-12b -f json | jq -r .properties.os_hash_value)" = "$(sha512sum < /root/api-fixed.raw | cut -d" " -f1)" ]')])

b.choice('삭제와 비활성화',
         '운영 중 이미지에 보안 문제가 발견됐습니다. 이 이미지로 만든 서버가 20대 돌고 있고, 원인 조사에 이미지가 필요합니다. 가장 알맞은 조치는?',
         '새로 만드는 것만 막고, 조사할 이미지와 돌고 있는 서버는 그대로 두는 방법입니다.',
         ['이미지를 deactivate 해서 새 서버 생성과 내려받기만 막는다', '이미지를 바로 지운다', '이미지를 protected 로 바꾼다', '이미지 visibility 를 shared 로 바꾼다'], 0,
         'deactivate 는 이미지를 남긴 채 새 서버 생성과 내려받기를 막고, 이미 돌고 있는 서버에는 영향이 없습니다. 지우면 조사할 원본이 사라지고, protected 는 삭제만 막을 뿐 새 서버 생성은 막지 못합니다. shared 는 공개 범위 설정이라 관계없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''openstack image save --file /tmp/app-v3.raw app-v3
openstack image show app-v3 -f json | grep os_hash
sha512sum /root/candidates/*

# os_hash_value 가 0a94e5a6bccf… 로 시작한다. 같은 해시가 나온 파일의 이름을 적는다
echo a.raw > /tmp/match.txt

# checksum 열은 예전부터 있던 md5 다. 위조를 막는 확인에는 os_hash_value(sha512) 를 쓴다. 값만 뽑기: openstack image show app-v3 -f json | jq -r .properties.os_hash_value
# openstack image save 는 받으면서 해시를 비교해 다르면 'checksum mismatch' 로 멈춘다''',
    5: EX + '''openstack image set --deactivate api-2026-12
openstack image create --file /root/api-fixed.raw --disk-format raw --container-format bare api-2026-12b

# 413 은 저장 한도를 넘었다는 뜻이다. 목록에서 tmp- 로 시작하는 이미지를 찾는다
openstack image list --long -c Name -c Size -c Status

# 찾은 이미지를 지우고 다시 올린다
openstack image delete tmp-build-1 tmp-build-2
openstack image create --file /root/api-fixed.raw --disk-format raw --container-format bare api-2026-12b

# deactivated 이미지로 서버를 만들면 400 'Image ... is not active.' 이미 돌고 있는 서버에는 영향이 없다
# 한도는 프로젝트의 모든 이미지 크기를 더해 본다. 413 으로 실패한 업로드의 이미지 기록은 남지 않는다(이 실습 환경에서 확인). 혹시 queued 로 남으면 지운다''',
})

if __name__ == '__main__':
    preview(b)
