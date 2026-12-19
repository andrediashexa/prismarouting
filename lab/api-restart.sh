#!/bin/sh
# NO-OFF-RUN: this lab compares the API with itself before and after a dataplane restart; there is no switch that makes the server stop following one.
# The management API after the dataplane was killed under it (#709).
#
#   sh tools/lab.sh api-restart
#
# WHY THIS LAB EXISTS. prisma-web stopped collecting traffic after the first
# production box's dataplane aborted at 06:12 on 2026-12-19 (and once before,
# #673), while the API process was not restarted. lab/api-grpc.sh starts the
# server once and never restarts the dataplane under it, which is the one
# thing the box did. This lab reads every Get* and List* the API offers, kills
# the dataplane with SIGKILL, starts it again, applies nothing, and reads them
# all again: what was answered before and is not answered after is the list.
set -u
mkdir -p /run/vpp /vpp_plugins /etc/prisma-routing /var/run/frr /etc/frr /var/log/prisma-routing
(cd /src/.build-vpp && ninja >/dev/null 2>&1) || {
  mkdir -p /src/.build-vpp && cd /src/.build-vpp && cmake -G Ninja /src >/dev/null && ninja
}
cd /src
. /src/lab/lib.sh   # startup_conf, start_frr, use_binary_api
use_binary_api
export PRISMA_ROLLBACK=/tmp/rollback PRISMA_CONFIG=/tmp/prisma-routing.conf
rm -rf /tmp/rollback
cat > /tmp/prisma-bng-stub <<'STUB'
#!/bin/sh
case "$1" in apply) echo started ;; reload) echo reloaded ;; stop|status) echo stopped ;; *) echo "not running"; exit 3 ;; esac
STUB
chmod 0755 /tmp/prisma-bng-stub; export PRISMA_BNG_CTL=/tmp/prisma-bng-stub
HX="python3 /src/src/prismash/prismash.py"
SC=$(startup_conf test workers)
vpp -c "$SC" > /tmp/vpp.log 2>&1 &
wait_vpp
sh tools/gen-api.sh /tmp/apistubs >/dev/null 2>&1
C=/tmp/api; rm -rf $C; mkdir -p $C/box
openssl req -x509 -newkey rsa:2048 -nodes -days 2 -subj "/CN=lab clients CA" \
  -keyout $C/ca.key -out $C/ca.crt 2>/dev/null
sign() {  # sign <name> <CN> [server]
  openssl req -newkey rsa:2048 -nodes -subj "/CN=$2" -keyout $C/$1.key -out $C/$1.csr 2>/dev/null
  if [ "${3:-}" = server ]; then
    printf 'subjectAltName=DNS:prisma-api,IP:127.0.0.1\n' > $C/ext
  else
    printf 'extendedKeyUsage=clientAuth\n' > $C/ext
  fi
  openssl x509 -req -in $C/$1.csr -CA $C/ca.crt -CAkey $C/ca.key -CAcreateserial \
    -days 2 -extfile $C/ext -out $C/$1.crt 2>/dev/null
}
sign server prisma-api server
sign root root
cp $C/server.key $C/server.crt $C/box/; cp $C/ca.crt $C/box/clients-ca.crt
export PRISMA_API_HISTORY=/tmp/api-history.json PRISMA_API_HISTORY_INTERVAL=1 PRISMA_STARTUP_CONF=$SC
rm -f $PRISMA_API_HISTORY
sleep 900 | python3 src/prismash/apiserver.py --listen 127.0.0.1:50551 --dir $C/box \
  --stubs /tmp/apistubs --stop-on-eof > /tmp/apiserver.log 2>&1 &
n=0; until grep -q "prisma.v1 on" /tmp/apiserver.log || [ $n -ge 30 ]; do sleep 0.5; n=$((n+1)); done
$HX -c configure -c "api permit-root yes" -c commit >/dev/null 2>&1
vppctl create packet-generator interface pg0 >/dev/null
vppctl set interface state pg0 up
vppctl set interface ip address pg0 100.64.3.254/22
sleep 3
CHK="python3 lab/api_restart_check.py /tmp/apistubs $C 127.0.0.1:50551"
$CHK > /tmp/before.txt 2>&1
echo "=========== before: $(grep -c . /tmp/before.txt) reads, $(grep -c '	OK	' /tmp/before.txt) answered ==========="
# A Subscribe held open across the kill, as a collector holds it.
python3 lab/api_restart_subscribe.py /tmp/apistubs $C 127.0.0.1:50551 40 > /tmp/subscribe.txt 2>&1 &
sleep 3
echo "=========== the dataplane killed and started again ==========="
for p in $(pgrep -f '^vpp [-]c'); do kill -9 "$p"; done
sleep 2
rm -f /run/vpp/*.sock
vpp -c "$SC" > /tmp/vpp2.log 2>&1 &
wait_vpp
vppctl create packet-generator interface pg0 >/dev/null
vppctl set interface state pg0 up
vppctl set interface ip address pg0 100.64.3.254/22
vppctl packet-generator new "name flow limit 0 rate 2000 node ip4-input interface pg0 size 60-60 data { UDP: 100.64.0.5 -> 8.8.8.8 UDP: 4000 -> 53 incrementing 8 }" >/dev/null 2>&1
vppctl packet-generator enable-stream flow >/dev/null 2>&1
sleep 8
$CHK > /tmp/after.txt 2>&1
HIST=$(python3 lab/api_restart_history.py /tmp/apistubs $C 127.0.0.1:50551 2>&1 | tr -d '\r')
echo "  pg0 rx_packets in the API's history, last samples: $(echo $HIST)"
RISING=$(echo "$HIST" | awk 'NR>1 && $1>p {n++} {p=$1} END{print n+0}')
echo "=========== after: $(grep -c . /tmp/after.txt) reads, $(grep -c '	OK	' /tmp/after.txt) answered ==========="
echo "  answered before and not after:"
join -t '	' -j 1 -o 1.2,2.2,1.1 /tmp/before.txt /tmp/after.txt 2>/dev/null | awk -F'\t' '$1=="OK" && $2!="OK"{print "    " $3 ": " $2}'
echo
echo "=========== checks ==========="
fails=0
ck() { if [ "$2" = "$3" ]; then echo "  [ ok ] $1"; else echo "  [FAIL] $1 (got '$2', want '$3')"; fails=$((fails+1)); fi; }
ck "the API answered reads before the kill" "$([ "$(grep -c '	OK	' /tmp/before.txt)" -gt 10 ] && echo yes || echo no)" yes
ck "every read answered before is answered after the dataplane came back" \
   "$(join -t '	' -j 1 -o 1.2,2.2 /tmp/before.txt /tmp/after.txt | awk -F'\t' '$1=="OK" && $2!="OK"' | grep -c .)" 0
sleep 12
LAST=$(grep -v ended /tmp/subscribe.txt | tail -1); KT=$(echo "$LAST" | cut -d' ' -f1)
SUBN=$(grep -vc ended /tmp/subscribe.txt)
echo "  the open Subscribe: $SUBN samples, the last at ${KT:-none} s"
awk '{print "    " $0}' /tmp/subscribe.txt | sed -n '1p;$p'
UPAFTER=$(awk '$1>16 && NF==2 {if(p!="" && $2!=p) n++; p=$2} END{print n+0}' /tmp/subscribe.txt)
ck "the open Subscribe goes on reporting a moving counter after the dataplane is back (changes after 16 s: $UPAFTER)" \
   "$([ "$UPAFTER" -ge 3 ] && echo yes || echo no)" yes
ck "the history follows the new dataplane: pg0's counter rises in at least 3 of the last samples (#673's frozen reader repeats one value)" \
   "$([ "$RISING" -ge 3 ] && echo yes || echo no)" yes
echo
if [ "$fails" -eq 0 ]; then echo "LAB PASSED"; else echo "LAB FAILED: $fails check(s)"; exit 1; fi
