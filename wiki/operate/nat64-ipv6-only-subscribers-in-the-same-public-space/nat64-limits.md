# NAT64: limits

This page lists what a NAT64 pool does not accept, and why. `commit check` refuses by name what a NAT64 pool does not accept.

# What is refused

| What | Why |
|------|-----|
| `bypass` is refused, for good | an IPv6 packet to the NAT64 prefix reaches IPv4 only translated; there is no untranslated path for a bypass to name |
| Every ALG but FTP is refused, for good | RTSP and SIP carry addresses in the body, which no RFC translates between IPv6 and IPv4. PPTP uses GRE and IPsec uses ESP, which stateful NAT64 does not carry. IPsec crosses as NAT-T over UDP 4500, with no ALG |
| `prefix-list-inside` and `prefix-list-outside` are refused | they are IPv4 sets; a NAT64 pool's sides are its prefixes |
| An inside with IPv4 and IPv6 together is refused | a NAT44 pool and a NAT64 pool are two pools |
| An IPv6 `prefix-outside` is refused | the outside is always IPv4 |
| A public address belongs to one pool only | NAT44 or NAT64, never both |

An **ALG** is a helper that reads the content of protocols that carry addresses inside the message, so it can translate them too.

# How the traffic behaves

| What | Why |
|------|-----|
| A NAT64 session costs about a third more memory than an IPv4 one | the inside key carries the whole IPv6 address |
| An unsolicited packet to the public port is dropped and counted as `no session`, with no answer | as on an IPv4 pool |
| A fragmentable IPv4 datagram that would exceed 1280 bytes as IPv6 is cut to 1280 | the path to the subscriber is not known to be any larger |

The translation follows RFC 7915:

* TCP and UDP (an IPv4 UDP datagram with a zero checksum gets one, because IPv6 does not accept zero);
* ICMP echo both ways;
* ICMP errors, with the quoted packet translated too;
* fragments both ways.

# See also

* [NAT64: the pool's fields](/s/wiki-en/doc/nat64-the-pools-fields-eZLfaCRMZA)
* [Protocols and ALGs](/s/wiki-en/doc/protocols-and-algs-z0NTWXgdda)
