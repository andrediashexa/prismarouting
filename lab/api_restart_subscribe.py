"""
A Subscribe stream held open across the dataplane's death (#709): pg0's
received packets, one line a sample, "<seconds since start> <rx_packets>",
until the time given. The line says "ended <code>" if the server closed it.

usage: api_restart_subscribe.py <stubs> <certs> <host:port> <seconds>
"""
import sys
import time

sys.path.insert(0, sys.argv[1])
import grpc  # noqa: E402
from prisma.v1 import prisma_pb2 as pb, prisma_pb2_grpc as rpc  # noqa: E402

c, target, secs = sys.argv[2], sys.argv[3], float(sys.argv[4])
creds = grpc.ssl_channel_credentials(open(f"{c}/ca.crt", "rb").read(),
                                     open(f"{c}/root.key", "rb").read(),
                                     open(f"{c}/root.crt", "rb").read())
ch = grpc.secure_channel(target, creds,
                         options=(("grpc.ssl_target_name_override", "prisma-api"),))
t0 = time.time()
try:
    for u in rpc.TelemetryServiceStub(ch).Subscribe(
            pb.SubscribeRequest(interval_ms=500, interface_counters=True,
                                interfaces=["pg0"]), timeout=secs):
        for s in u.interfaces.samples:
            print(f"{time.time() - t0:.1f} {s.counters.rx_packets}", flush=True)
except grpc.RpcError as e:
    print(f"ended {e.code().name}", flush=True)
