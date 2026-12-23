import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 618: OpenStack 과 Ceph 연계. 명세: docs/specs/spec_gap_set618.md
# 샌드박스 linux(Ceph·OpenStack 없음). rbd·ceph df 출력은 샘플로 읽고, glance 설정 파일은 일반 파일로 실제로 고치고, 풀 생성 명령은 파일에 적는다.

S118 = """rm -f /tmp/*.txt /tmp/*.log /tmp/*.conf
printf "rbd image 'volume-0b1c2d3e':\\n\\tsize 20 GiB in 5120 objects\\n\\torder 22 (4 MiB objects)\\n\\tid: 1a2b3c\\n\\tformat: 2\\n\\tfeatures: layering, exclusive-lock, object-map, fast-diff, deep-flatten\\n\\tparent: images/9f8e7d6c-aaaa-bbbb-cccc-0123456789ab@snap\\n\\toverlap: 2 GiB\\n" > /tmp/rbd_info.log
cat > /tmp/ceph_df.log <<'EOF'
--- POOLS ---
POOL      ID  PGS  STORED   USED     %USED  MAX AVAIL
images     3   32  200 GiB  600 GiB   2.1    9.0 TiB
volumes    4   64  1200 GiB 3600 GiB 12.5    9.0 TiB
vms        5   32  300 GiB  900 GiB   3.1    9.0 TiB
EOF
cat > /tmp/glance-api.conf <<'EOF'
[DEFAULT]
show_image_direct_url = False

[glance_store]
stores = file,http
default_store = file
filesystem_store_datadir = /var/lib/glance/images
EOF
true"""

b = SetBuilder(618, 'OpenStack 과 Ceph 연계: Glance·Cinder·Nova 가 같은 풀 체계를 쓰는 이유',
               'Ceph RBD 를 백엔드로 쓰면 이미지(Glance), 볼륨(Cinder), 임시 디스크(Nova)가 서로 다른 풀에 있어도 데이터를 복사하지 않고 스냅샷을 복제(CoW 클론)해 VM 을 빨리 만들 수 있습니다. rbd info 에서 부모 이미지를 읽고, ceph df 에서 풀 사용량과 복제 배수를 계산하고, Glance 설정을 RBD 로 바꾸고, 풀 생성 명령을 적고, raw 이미지가 필요한 이유와 흐름을 정리합니다. 샌드박스에는 Ceph 가 없어 샘플로 읽고 설정 파일은 일반 파일로 고칩니다.',
               'linux', 'OpenStack', 39, 878, '🐙',
               [{"title": "Ceph 와 OpenStack 연동", "url": "https://docs.ceph.com/en/latest/rbd/rbd-openstack/"}, {"title": "Glance 의 Ceph 저장소", "url": "https://docs.openstack.org/glance/latest/configuration/configuring.html"}], 18)
b.use_case = 'Ceph 를 백엔드로 쓰는 클라우드를 맡았을 때, 이미지·볼륨·임시 디스크 풀 관계와 raw 이미지가 필요한 이유를 알고 사용량을 계산할 수 있어요.'

b.nt('볼륨의 부모 이미지', '`/tmp/rbd_info.log` 는 Cinder 볼륨의 `rbd info` 출력입니다. `parent:` 줄은 이 볼륨이 어느 이미지의 스냅샷을 복제해 만들어졌는지 보여 줍니다(`풀/이미지@스냅샷`). **부모 이미지의 이름**(풀 이름과 `@스냅샷` 을 뺀 부분)을 `/tmp/parent.txt` 에 저장하세요.',
     '`parent:` 줄이 어떤 부분들로 이뤄져 있는지 살펴보세요.',
     "cat /tmp/rbd_info.log\ngrep parent /tmp/rbd_info.log | sed 's|.*/||; s|@.*||' > /tmp/parent.txt\ncat /tmp/parent.txt\n\n# 부모가 있다는 것은 데이터를 복사하지 않고 Glance 이미지의 스냅샷을 CoW 로 복제했다는 뜻이다. overlap 이 부모와 공유하는 크기다",
     S118, [chk('부모 이미지 이름이다', '[ "$(cat /tmp/parent.txt)" = 9f8e7d6c-aaaa-bbbb-cccc-0123456789ab ]')])
b.nt('가장 많이 쓰는 풀', '`/tmp/ceph_df.log` 는 `ceph df` 의 풀 목록입니다. **`USED`(복제본 포함 실제 사용량, GiB) 가 가장 큰 풀의 이름**을 `/tmp/big_pool.txt` 에 저장하세요.',
     'USED 칸은 모두 GiB 단위로 적혀 있습니다. 숫자 열을 기준으로 비교하세요.',
     "awk 'NR>2 {n=0; for(i=1;i<=NF;i++) if($i==\"GiB\" && ++n==2) print $1, $(i-1)}' /tmp/ceph_df.log | sort -k2 -n | tail -1 | awk '{print $1}' > /tmp/big_pool.txt\ncat /tmp/big_pool.txt\n\n# volumes 풀이 가장 크다. USED 는 STORED 의 복제 배수만큼 커진다(3복제면 3배)",
     S118, [chk('저장한 값이 맞다', '[ "$(cat /tmp/big_pool.txt)" = volumes ]')])
b.nt('복제 배수 구하기', '같은 출력에서 `images` 풀의 `STORED`(사용자 데이터 크기)는 200 GiB 이고 `USED` 는 600 GiB 입니다. **복제 배수**(USED ÷ STORED)를 정수로 `/tmp/replica.txt` 에 저장하세요.',
     'USED 를 STORED 로 나눕니다.',
     "echo $(( 600 / 200 )) > /tmp/replica.txt\ncat /tmp/replica.txt\n\n# 3복제 풀이다. 원본 200 GiB 를 담는 데 실제 디스크는 600 GiB 가 든다. 용량 계획은 USED 와 MAX AVAIL 로 한다",
     S118, [chk('저장한 값이 맞다', '[ "$(tr -d " \\n" < /tmp/replica.txt)" = 3 ]')])
b.nt('Glance 를 RBD 로', '`/tmp/glance-api.conf` 는 지금 이미지를 로컬 디렉터리에 저장합니다. Ceph 를 쓰도록 **`stores` 에 `rbd` 를 넣고, `default_store` 를 `rbd` 로 바꾸고, `[glance_store]` 구역에 `rbd_store_pool = images` 줄을 추가**하세요. 클라이언트가 이미지 위치를 알아야 복제할 수 있으므로 `[DEFAULT]` 의 `show_image_direct_url` 도 `True` 로 바꾸세요. (기존의 다른 줄은 그대로)',
     '값을 바꾸는 줄은 이미 있고, 풀 이름 줄은 구역 끝에 덧붙이면 됩니다.',
     "sed -i 's/^stores = .*/stores = rbd,file,http/; s/^default_store = .*/default_store = rbd/; s/^show_image_direct_url = .*/show_image_direct_url = True/' /tmp/glance-api.conf\necho 'rbd_store_pool = images' >> /tmp/glance-api.conf\ncat /tmp/glance-api.conf\n\n# 실제로는 rbd_store_user(예: glance)와 rbd_store_ceph_conf 도 지정하고 서비스를 재시작한다",
     S118, [chk('stores 에 rbd 가 있다', 'grep -Eq "^stores[[:space:]]*=.*rbd" /tmp/glance-api.conf'), chk('기본 저장소가 rbd 다', 'grep -Eq "^default_store[[:space:]]*=[[:space:]]*rbd[[:space:]]*$" /tmp/glance-api.conf'), chk('풀이 images 다', 'grep -Eq "^rbd_store_pool[[:space:]]*=[[:space:]]*images[[:space:]]*$" /tmp/glance-api.conf'), chk('직접 URL 이 켜졌다', 'grep -Eq "^show_image_direct_url[[:space:]]*=[[:space:]]*[Tt]rue[[:space:]]*$" /tmp/glance-api.conf'), chk('풀 줄이 glance_store 구역에 있다', '[ "$(grep -n "^rbd_store_pool" /tmp/glance-api.conf | head -1 | cut -d: -f1)" -gt "$(grep -n "^\\[glance_store\\]" /tmp/glance-api.conf | head -1 | cut -d: -f1)" ]')])
b.nt('볼륨 풀 만들기', 'Ceph 에 Cinder 가 쓸 풀 `volumes` 를 **만들고 RBD 용으로 초기화**하는 명령 두 줄을 `/tmp/pool_cmds.txt` 에 한 줄에 하나씩 적으세요. (실행하지 않습니다. 순서는 만들기가 먼저입니다)',
     '풀 생성은 `ceph` 명령, 초기화는 `rbd` 명령입니다. 둘 다 `pool` 하위 명령을 씁니다.',
     "printf '%s\\n' 'ceph osd pool create volumes 64' 'rbd pool init volumes' > /tmp/pool_cmds.txt\ncat /tmp/pool_cmds.txt\n\n# 숫자 64 는 PG 수다. 최신 Ceph 는 autoscaler 가 조정하므로 생략하거나 작게 시작해도 된다. images·vms 풀도 같은 방식으로 만든다",
     S118, [chk('풀을 만든다', 'grep -Eq "^[[:space:]]*(sudo )?ceph osd pool create volumes( [0-9a-z]+)*[[:space:]]*$" /tmp/pool_cmds.txt'), chk('RBD 로 초기화한다', 'grep -Eq "^[[:space:]]*(sudo )?rbd pool init( -p| --pool)? volumes[[:space:]]*$" /tmp/pool_cmds.txt'), chk('만들기가 먼저다', '[ "$(grep -n "pool create" /tmp/pool_cmds.txt | head -1 | cut -d: -f1)" -lt "$(grep -n "pool init" /tmp/pool_cmds.txt | head -1 | cut -d: -f1)" ]')])
b.choice('복제가 빠른 이유', 'Ceph RBD 백엔드에서 이미지로 볼륨(또는 VM 디스크)을 만들 때 수 초 만에 끝나는 가장 큰 이유는?', '이미지 전체를 읽어 새로 쓰는 것과 어떻게 다른지 생각해 보세요.',
         ['이미지의 스냅샷을 CoW 로 복제해 데이터를 복사하지 않는다', '이미지를 압축해 크기가 매우 작기 때문이다', '볼륨이 항상 메모리에만 만들어지기 때문이다', '네트워크 대신 USB 로 전송하기 때문이다'], 0,
         'RBD 는 이미지 스냅샷을 보호하고 그 위에 클론을 만들어, 클론이 변경한 블록만 따로 쓰는 Copy-on-Write 를 씁니다. 그래서 이미지 크기와 상관없이 거의 즉시 만들어집니다.')
b.choice('qcow2 로 올렸을 때', 'Ceph 백엔드의 Glance 에 이미지를 qcow2 로 올렸습니다. 이 이미지로 볼륨을 만들면 어떤 일이 생기나요?', '클론이 가능한 이미지 조건을 생각해 보세요.',
         ['이미지를 받아 raw 로 변환해 복사하므로 느려진다', '아무 영향 없이 똑같이 빠르게 만들어진다', '볼륨 생성 요청이 형식 때문에 항상 거부된다', '이미지가 자동으로 삭제되고 다시 올려야 한다'], 0,
         'qcow2 이미지는 RBD 클론으로 바로 쓸 수 없어 Cinder 가 이미지를 받아 변환·복사합니다. 올리기 전에 `qemu-img convert -O raw` 로 raw 로 바꿔 올리는 것이 정석입니다.')
b.choice('show_image_direct_url', 'Glance 설정의 `show_image_direct_url = True` 가 복제 성능에 필요한 이유는?', '이미지를 직접 다루려면 클라이언트에게 필요한 정보를 생각해 보세요.',
         ['이미지의 RBD 위치를 알아야 직접 클론할 수 있다', '이미지 파일의 크기를 자동으로 줄여 주기 때문이다', '사용자에게 이미지 다운로드 링크를 보여 주기 위해서다', '이미지 내용을 암호화해서 저장하기 위해서다'], 0,
         '이 옵션이 꺼져 있으면 클라이언트는 이미지 위치를 모르므로 Glance API 로 이미지를 받아 와야 합니다. 켜면 RBD 위치를 직접 알아 클론할 수 있습니다. 대신 위치 정보가 API 응답에 노출되므로 공개 클라우드에서는 주의합니다.')
b.fill('부모 확인', '`rbd` 로 이미지의 부모, 크기, 기능 등 상세 정보를 보는 하위 명령 이름을 채우세요.', '이미지의 상세 정보를 보여 주는 하위 명령입니다. `rbd help` 로 목록을 볼 수 있습니다.',
       'rbd -p volumes {0} volume-0b1c2d3e', ['info', 'ls', 'rm', 'status'], [0],
       '`info` 는 크기·기능·부모 등을 보여 줍니다. `ls` 는 목록, `rm` 은 삭제, `status` 는 사용 중인 클라이언트를 보여 줍니다.')
b.order('이미지에서 VM 까지', 'Ceph 백엔드에서 이미지를 올려 볼륨으로 부팅하는 VM 을 만드는 올바른 순서로 놓으세요.', '복제 가능한 형식으로 올려야 복제가 됩니다.',
        ['볼륨에서 VM 을 부팅한다', '이미지를 raw 로 변환한다', '이미지 스냅샷을 복제해 볼륨을 만든다', 'Glance 에 이미지를 올린다'], [1, 3, 2, 0],
        '이미지를 raw 로 변환해 Glance 에 올리면 RBD 이미지와 스냅샷이 만들어지고, 이를 복제해 볼륨을 만든 뒤 그 볼륨으로 VM 을 부팅합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cat /tmp/rbd_info.log

# parent 는 풀/이미지@스냅숏 모양이다. / 와 @ 사이를 적는다
echo 9f8e7d6c-aaaa-bbbb-cccc-0123456789ab > /tmp/parent.txt

# 부모가 있다는 것은 데이터를 복사하지 않고 Glance 이미지의 스냅샷을 CoW 로 복제했다는 뜻이다. overlap 이 부모와 공유하는 크기다''',
    2: '''cat /tmp/ceph_df.log

# USED 칸의 수가 가장 큰 풀을 적는다
echo volumes > /tmp/big_pool.txt

# volumes 풀이 가장 크다. USED 는 STORED 의 복제 배수만큼 커진다(3복제면 3배)''',
    4: '''# 이미지가 어디 있는지 다른 서비스에 알려 주어야 복사 없이 복제본을 만든다. 그래서 show_image_direct_url 을 True 로 바꾼다
# 저장소 목록 앞에 rbd 를 더하고 기본 저장소를 rbd 로 바꾼다. 이미지를 어느 풀에 둘지도 적는다
```edit /tmp/glance-api.conf
 [DEFAULT]
-show_image_direct_url = False
+show_image_direct_url = True
 
 [glance_store]
-stores = file,http
-default_store = file
+stores = rbd,file,http
+default_store = rbd
 filesystem_store_datadir = /var/lib/glance/images
+rbd_store_pool = images
```

cat /tmp/glance-api.conf

# 실제로는 rbd_store_user(예: glance)와 rbd_store_ceph_conf 도 지정하고 서비스를 재시작한다''',
})

if __name__ == '__main__':
    preview(b)
