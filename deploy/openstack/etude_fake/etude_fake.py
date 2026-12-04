"""Etude OpenStack 실습용 ML2 메커니즘 드라이버.

실습 클라우드에는 데이터 플레인(OVS·OVN 에이전트)이 없다. 이 드라이버는 모든 포트를 묶었다고 답해
Nova 가짜 드라이버의 서버가 ACTIVE 가 되게 한다. 패킷은 흐르지 않는다.
명세: docs/specs/spec_openstack_lab.md
"""
from neutron_lib.api.definitions import portbindings
from neutron_lib import constants
from neutron_lib.plugins.ml2 import api


class EtudeFakeMechanismDriver(api.MechanismDriver):
    def initialize(self):
        pass

    def bind_port(self, context):
        for segment in context.segments_to_bind:
            context.set_binding(segment[api.ID], portbindings.VIF_TYPE_OVS,
                                {portbindings.CAP_PORT_FILTER: True},
                                status=constants.PORT_STATUS_ACTIVE)
            return
