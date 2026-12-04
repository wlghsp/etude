#!/bin/sh
# 학습자 시나리오 (수용 조건 2). 학습자 자격(OS_CLOUD=etude, public 끝점)으로만 돈다. accept.sh 가 실습망 컨테이너 안에서 부른다.
# 각 줄의 결과 표시(OK:/ERR:)를 accept.sh 가 확인한다.
o() { openstack "$@" 2>&1; }
r() { label=$1; shift; if out=$(o "$@"); then echo "OK:$label $out"; else echo "ERR:$label $(echo "$out" | tail -1)"; fi; }
# keypair create 는 개인 키를 출력하므로 파일로 받는다
if openstack keypair create k1 > /tmp/k1.pem 2>/tmp/k1.err; then echo "OK:keypair k1"; else echo "ERR:keypair $(tail -1 /tmp/k1.err)"; fi
r net network create net1 -f value -c status
r subnet subnet create --network net1 --subnet-range 10.0.0.0/24 sub1 -f value -c cidr
r router router create r1 -f value -c status
r gw router set --external-gateway public r1
r iface router add subnet r1 sub1
r sgrule security group rule create --proto tcp --dst-port 22 default -f value -c port_range_min
r vm1 server create --flavor m1.tiny --image cirros --network net1 --key-name k1 --wait vm1 -f value -c status
r stop server stop vm1
for i in 1 2 3 4 5 6 7 8 9 10; do s=$(openstack server show vm1 -f value -c status 2>/dev/null); [ "$s" = SHUTOFF ] && break; sleep 2; done
echo "OK:vm1status $s"
FIP=$(openstack floating ip create public -f value -c floating_ip_address 2>&1) && echo "OK:fip $FIP" || echo "ERR:fip $FIP"
r fipadd server add floating ip vm1 "$FIP"
for n in 2 3 4 5; do r vm$n server create --flavor m1.tiny --image cirros --network net1 --wait vm$n -f value -c status; done
r vm6 server create --flavor m1.tiny --image cirros --network net1 vm6
r services compute service list
r users user list
r cleanup server delete --wait vm1 vm2 vm3 vm4 vm5
