"""
Every read the API offers, as one root client: {rpc: "OK" | "<code> <detail>"}
printed one per line, for lab/api-restart.sh to compare before and after the
dataplane was killed under the running server (#709).

usage: api_restart_check.py <stubs> <certs> <host:port>
"""
import sys
import time

sys.path.insert(0, sys.argv[1])
import grpc  # noqa: E402
from prisma.v1 import prisma_pb2 as pb, prisma_pb2_grpc as rpc  # noqa: E402

c, target = sys.argv[2], sys.argv[3]
creds = grpc.ssl_channel_credentials(open(f"{c}/ca.crt", "rb").read(),
                                     open(f"{c}/root.key", "rb").read(),
                                     open(f"{c}/root.crt", "rb").read())
ch = grpc.secure_channel(target, creds,
                         options=(("grpc.ssl_target_name_override", "prisma-api"),))
for stub_name in sorted(n for n in dir(rpc) if n.endswith("Stub")):
    stub = getattr(rpc, stub_name)(ch)
    for m in sorted(n for n in vars(stub) if n.startswith(("Get", "List"))):
        req = getattr(pb, f"{m}Request", None)
        if req is None:
            continue
        t0 = time.time()
        try:
            r = getattr(stub, m)(req(), timeout=30)
            if hasattr(r, "__next__"):
                next(r, None)
            what = "OK"
        except grpc.RpcError as e:
            what = f"{e.code().name} {(e.details() or '')[:90]}"
        except Exception as e:  # noqa: BLE001
            what = f"CLIENT {type(e).__name__}"
        print(f"{m}\t{what}\t{time.time() - t0:.1f}s")
