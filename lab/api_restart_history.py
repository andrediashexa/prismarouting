"""
pg0's received packets as the API's history holds them, the last 8 samples:
one number a line, for lab/api-restart.sh (#709). A history whose reader
holds a dead dataplane's statistics repeats one value however much arrives.

usage: api_restart_history.py <stubs> <certs> <host:port>
"""
import sys

sys.path.insert(0, sys.argv[1])
import grpc  # noqa: E402
from prisma.v1 import prisma_pb2 as pb, prisma_pb2_grpc as rpc  # noqa: E402

c, target = sys.argv[2], sys.argv[3]
creds = grpc.ssl_channel_credentials(open(f"{c}/ca.crt", "rb").read(),
                                     open(f"{c}/root.key", "rb").read(),
                                     open(f"{c}/root.crt", "rb").read())
ch = grpc.secure_channel(target, creds,
                         options=(("grpc.ssl_target_name_override", "prisma-api"),))
tel = rpc.TelemetryServiceStub(ch)
rows = []
for s in tel.GetHistory(pb.GetHistoryRequest(interfaces=["pg0"],
                                              interface_counters=True), timeout=30):
    for i in s.interfaces:
        if i.name == "pg0":
            rows.append(i.counters.rx_packets)
for v in rows[-8:]:
    print(v)
