#!/usr/bin/env python3
# 서비스 간 통신 실습용 gRPC 서버 (localhost:50051, 평문). comm-lab-start grpc 가 띄운다.
# 상품 데이터: /srv/lab/items.json ([{"id","name","category","stock","price"}...]), 없으면 기본 3개.
# 호출마다 /var/log/commlab/grpc.log 에 한 줄: 시각 메서드 상태 deadline=받았을 때 남은 초|none rid=x-request-id 메타데이터
import json
import os
import sys
import time
from concurrent import futures

sys.path.insert(0, '/opt/commlab/gen')
import grpc  # noqa: E402
from grpc_reflection.v1alpha import reflection  # noqa: E402
import inventory_pb2 as pb  # noqa: E402
import inventory_pb2_grpc as pbg  # noqa: E402

LOG = '/var/log/commlab/grpc.log'
DATA = '/srv/lab/items.json'


def load_items():
    try:
        with open(DATA) as f:
            return {i['id']: i for i in json.load(f)}
    except (OSError, ValueError):
        return {
            'A-100': {'id': 'A-100', 'name': 'keyboard', 'category': 'desk', 'stock': 5, 'price': 39000},
            'A-101': {'id': 'A-101', 'name': 'mouse', 'category': 'desk', 'stock': 12, 'price': 19000},
            'B-200': {'id': 'B-200', 'name': 'cable', 'category': 'parts', 'stock': 40, 'price': 3000},
        }


ITEMS = load_items()


def remaining(context):
    # 데드라인이 없으면 grpcio 는 아주 큰 값을 준다
    rem = context.time_remaining()
    return None if rem is None or rem > 1e8 else rem


def log(method, code, context, rem):
    md = dict(context.invocation_metadata())
    line = '%.3f %s %s deadline=%s rid=%s\n' % (
        time.time(), method, code,
        'none' if rem is None else '%.2f' % rem,
        md.get('x-request-id', '-'))
    with open(LOG, 'a') as f:
        f.write(line)


def to_pb(i):
    return pb.Item(id=i['id'], name=i['name'], category=i['category'], stock=int(i['stock']), price=int(i['price']))


class Inventory(pbg.InventoryServicer):
    def GetItem(self, request, context):
        rem = remaining(context)
        if request.slow_ms > 0:
            end = time.time() + request.slow_ms / 1000.0
            while time.time() < end:
                if not context.is_active():
                    log('GetItem', 'CANCELLED', context, rem)
                    return pb.Item()
                time.sleep(0.02)
        item = ITEMS.get(request.id)
        if item is None:
            log('GetItem', 'NOT_FOUND', context, rem)
            context.abort(grpc.StatusCode.NOT_FOUND, 'item %s not found' % request.id)
        log('GetItem', 'OK', context, rem)
        return to_pb(item)

    def ListItems(self, request, context):
        rem = remaining(context)
        n = 0
        for i in sorted(ITEMS.values(), key=lambda x: x['id']):
            if request.category and i['category'] != request.category:
                continue
            if not context.is_active():
                break
            yield to_pb(i)
            n += 1
            if request.interval_ms > 0:
                time.sleep(request.interval_ms / 1000.0)
        log('ListItems', 'OK n=%d' % n, context, rem)

    def AddStock(self, request_iterator, context):
        rem = remaining(context)
        count = 0
        touched = {}
        for d in request_iterator:
            count += 1
            item = ITEMS.get(d.id)
            if item is None:
                log('AddStock', 'NOT_FOUND', context, rem)
                context.abort(grpc.StatusCode.NOT_FOUND, 'item %s not found' % d.id)
            item['stock'] = int(item['stock']) + d.delta
            touched[d.id] = item['stock']
        log('AddStock', 'OK n=%d' % count, context, rem)
        return pb.StockSummary(messages=count, stock=touched)

    def Chat(self, request_iterator, context):
        rem = remaining(context)
        n = 0
        for m in request_iterator:
            n += 1
            yield pb.ChatMessage(user='server', text='%s said: %s' % (m.user, m.text))
        log('Chat', 'OK n=%d' % n, context, rem)


def main():
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=8))
    pbg.add_InventoryServicer_to_server(Inventory(), server)
    # 리플렉션: grpcurl 이 proto 파일 없이도 서비스 목록·메서드를 볼 수 있다 (grpcurl -plaintext localhost:50051 list)
    reflection.enable_server_reflection((pb.DESCRIPTOR.services_by_name['Inventory'].full_name, reflection.SERVICE_NAME), server)
    server.add_insecure_port('127.0.0.1:50051')
    server.start()
    print('grpc ready', flush=True)
    server.wait_for_termination()


if __name__ == '__main__':
    main()
