# WireGuard: telas, monitoramento e recusas

Esta página mostra o que o `show tunnel`, o SNMP e a API dizem sobre um túnel WireGuard, e o que o `commit check` recusa.


:::info
**Em poucas palavras:** em `show tunnel`, olhe `peer state` (deve ser `established`) e `handshake` (mais de 3 minutos é um par que parou de responder).

:::

# A tela do túnel

```
prisma> show tunnel
  tun1  wireguard
    source        192.0.2.1
    destination   -
    underlay vrf  0 (default)
    listen-port   51821
    public key    hSDwCYkwp1R0i33ctD73Wg2/Og0mOBr066SpjqqbTmo=
    private key   set, not shown
    peer          3p7bfXt9wbTTW2HC7OQ1Nz+DQ8hbeGdNrfx+FG+IK08=
    peer port     learned from its handshake
    allowed       any (0.0.0.0/0, ::/0)
    keepalive     off
    preshared key none
    peer now      192.0.2.3:51149
    peer state    established
    handshake     4 s ago
    received      0 s ago
    bytes         in 1968, out 2814 (23 and 19 packets)
    state         up
    addresses     10.255.1.1/30
    mtu           1420, 1480 on the underlay (60 bytes of wireguard)
    linux         tun4097 tun1
    tcp-mss       not clamped
    encryption    WireGuard: ChaCha20-Poly1305, keys agreed by Curve25519
```

| Linha | O que diz |
|-------|-----------|
| `peer now` | o endereço e a porta para onde a caixa envia agora; aqui, o NAT na frente do par |
| `peer state` | `established` (chaves acordadas e válidas), `handshaking` (ainda não) ou `dead` (sem rota até o par) |
| `handshake` | segundos desde o último handshake completo; o WireGuard renova as chaves a cada 2 minutos enquanto algo passa, então mais de 3 minutos é um par que parou de responder |
| `received` | segundos desde o último pacote do par, keepalives incluídos |
| `bytes` | o que o túnel recebeu e enviou |

# Onde mais acompanhar

| Onde | O que mostra |
|------|--------------|
| SNMP | a `prWgPeerTable` da PRISMA-ROUTING-MIB tem uma linha por túnel WireGuard: o túnel, o estado do par, o endereço atual dele, a idade do handshake, o último pacote recebido e os bytes. O template do Zabbix a descobre e abre um problema para um par que não está estabelecido e para um handshake com mais de 3 minutos. O túnel também é uma linha da IF-MIB, `ifType` `tunnel(131)` |
| API de gerência | `ListTunnels` dá o mesmo que o `show tunnel`; o túnel na configuração diz `private_key_set` e `preshared_key_set` e entrega `public_key`, nunca as chaves |

# O que o `commit check` recusa

| Recusa | Por quê |
|--------|---------|
| `no tunnel wireguard private-key` (ou `peer-public-key`, `source`) | o túnel é criado com os três |
| `tunnel underlay vrf on a WireGuard tunnel` | o túnel WireGuard só funciona na tabela principal |
| `10.255.2.1/24 has no far end` | os endereços do túnel são `/30` ou `/31` (`/126`, `/127`) |
| `a tunnel already made` | dois túneis WireGuard na mesma porta, ou com a mesma chave de par |
| `tunnel wireguard keepalive on a gre tunnel` | as linhas `tunnel wireguard` são só para `tunnel mode wireguard` |

# Como saber se deu certo

Em `show tunnel`: `peer state established`, `handshake` com menos de 3 minutos e `bytes` subindo enquanto o tráfego passa.

# Ver também

* [Túneis WireGuard](/s/wiki/doc/tuneis-wireguard-DPuWoBURox): a visão geral
