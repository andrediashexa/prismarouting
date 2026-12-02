# Túneis WireGuard

Como se configura um túnel WireGuard na caixa, como as chaves dele são feitas e guardadas, e o que as telas, o SNMP e a API de gerência mostram sobre ele. Para quem vai ligar duas caixas - ou a caixa e um servidor Linux, um roteador de outro fabricante ou uma filial atrás de NAT - por um túnel cifrado e rodar BGP dentro dele.


:::info
Um túnel WireGuard é a mesma interface `tun<n>` de um túnel GRE ou IPIP, com `tunnel mode wireguard`. Endereços, VRF, MTU, MSS e roteamento funcionam como na página *Túneis GRE e IPIP*; esta página trata do que é diferente.

:::

## Um túnel, do começo ao fim

```
configure
 interface tun0
  tunnel mode wireguard
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel wireguard private-key generate
  tunnel wireguard peer-public-key 3p7bfXt9wbTTW2HC7OQ1Nz+DQ8hbeGdNrfx+FG+IK08=
  tunnel wireguard keepalive 10
  ipv4 address 10.255.0.1/30
  mtu 1420
  exit
 commit
```

`private-key generate` cria a chave desta ponta na própria caixa e mostra a chave **pública** - a que se entrega ao outro lado:

```
  tun0: a private key was generated, never shown.
  Give the peer this end's public key:
    hSDwCYkwp1R0i33ctD73Wg2/Og0mOBr066SpjqqbTmo=
```

Do outro lado o túnel é o espelho: a chave dele, a chave pública desta caixa em `peer-public-key` e `tunnel destination 192.0.2.1`.

## As linhas do túnel

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `tunnel mode wireguard` | um túnel WireGuard | nenhum; obrigatório |
| `tunnel source <endereço\|interface>` | o endereço desta ponta, para onde o par envia. Com o nome de uma interface, a origem é o endereço que ela tiver. | nenhum; obrigatório |
| `tunnel destination <endereço>` | o endereço do par | nenhum: a caixa aprende no primeiro handshake do par |
| `tunnel wireguard listen-port <1-65535>` | a porta UDP em que esta ponta escuta | `51820`; um túnel por porta |
| `tunnel wireguard private-key <chave>` ou `generate` | a chave desta ponta | nenhuma; obrigatória |
| `tunnel wireguard peer-public-key <chave>` | a chave pública do par | nenhuma; obrigatória |
| `tunnel wireguard peer-port <1-65535>` | a porta do par, quando há destino | `51820` |
| `tunnel wireguard allowed-prefix <prefixo>` | um prefixo de onde o par pode enviar; pode repetir | qualquer endereço |
| `tunnel wireguard keepalive <1-65535>` | segundos entre keepalives | desligado |
| `tunnel wireguard preshared-key <chave>` ou `generate` | uma segunda chave opcional, igual nas duas pontas | nenhuma |
| `no tunnel wireguard ...` | remove a linha |        |

**Um par por túnel.** Cada túnel é um enlace ponto a ponto com contadores próprios; um hub com várias filiais tem um túnel por filial, cada um na sua porta.

**Mudar qualquer uma dessas linhas reconstrói o túnel** no mesmo `commit`: o par faz o handshake de novo e os contadores do túnel recomeçam do zero.

## As chaves


:::warning
**A chave privada e a chave pré-compartilhada nunca aparecem.** Toda tela - `show running-config`, `show configuration`, `show this`, `show configuration compare` - escreve `<set, not shown>` no lugar delas, e a API de gerência nunca as devolve: diz só se cada uma está definida e entrega a chave pública. Uma chave trocada no candidato aparece em `show configuration compare` como uma linha `-` e uma `+`, as duas mascaradas.

:::

* `**private-key generate**` é digitado no prompt e mostra só a chave pública. O arquivo de configuração guarda a chave em si, para a caixa carregá-la no boot; o arquivo só é legível pelos administradores da caixa.
* `**preshared-key generate**` mostra a chave **uma vez**, naquele prompt: o outro lado precisa da mesma chave, e nenhuma tela a mostra de novo.
* A chave também pode ser digitada inteira - 44 caracteres em base64, o formato do `wg genkey` e de outros fabricantes.
* `show tunnel` dá a chave pública desta ponta a qualquer momento.

## Atrás de NAT

O lado atrás do NAT é o que tem `tunnel destination` e `keepalive`; o lado com endereço público pode deixar `tunnel destination` de fora e aprende o endereço e a porta do NAT no primeiro handshake.


:::tip
**Atrás de NAT, é o keepalive que mantém o túnel alcançável.** Um NAT esquece um fluxo parado depois do seu tempo limite de UDP, e a partir daí o lado de fora não alcança mais o de dentro. Medido em laboratório, com um NAT de 20 segundos de tempo limite e o túnel parado por 45 segundos: com `keepalive 10` no lado de trás do NAT, 5 de 5 pings passaram; sem keepalive, 0 de 5. Use um keepalive menor que o tempo limite do NAT - 25 segundos é o valor usual.

:::

## Roteamento dentro dele

O BGP roda num túnel WireGuard como em qualquer interface:

```
router bgp 4200000001
 neighbor 10.255.0.2 remote-as external
 exit
```

* **Os endereços do túnel são** `**/30**` **ou** `**/31**` (`/126` ou `/127` em IPv6): a caixa alcança o par pelo outro endereço dessa sub-rede, e o `commit check` recusa qualquer outro tamanho.
* **Os hellos comuns do OSPF não atravessam o WireGuard**: vão para um endereço multicast, que o túnel não leva. O OSPF funciona com `ip ospf network non-broadcast` no túnel e um `neighbor` em `router ospf`; o `commit check` avisa quando isso falta. O BGP não precisa de nada.
* `**tunnel underlay vrf**` **é recusado**: o túnel WireGuard envia e recebe na tabela principal, então a WAN dele precisa estar na tabela principal.

Medido em laboratório: eBGP entre duas caixas e entre uma caixa e um servidor Linux atrás de NAT, as rotas na tabela de encaminhamento e tráfego entre as redes de cada lado - e de novo, igual, depois de `save`, as duas caixas reiniciadas e a configuração salva carregada, com as mesmas chaves públicas.

## Origem por DHCP

Com `tunnel source <interface>` a origem é o endereço que aquela interface tiver, e o túnel acompanha uma concessão DHCP que troca de endereço: a caixa refaz o túnel a partir do endereço novo, e a outra ponta aprende o endereço no handshake seguinte, sem ninguém mexer nela. Medido em laboratório: o tráfego voltou 5 segundos depois de o endereço mudar. É o modo indicado para o link de uma filial cujo endereço muda.

## MTU

O WireGuard soma 60 bytes a cada pacote sobre IPv4 (80 sobre IPv6). `mtu 1420` numa WAN de 1500 bytes faz os pacotes cheios caberem sem fragmentar.

## O que as telas mostram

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
| `peer now` | o endereço e a porta para onde a caixa envia agora - aqui, o NAT na frente do par |
| `peer state` | `established` (chaves acordadas e válidas), `handshaking` (ainda não) ou `dead` (sem rota até o par) |
| `handshake` | segundos desde o último handshake completo; o WireGuard renova as chaves a cada 2 minutos enquanto algo passa, então mais de 3 minutos é um par que parou de responder |
| `received` | segundos desde o último pacote do par, keepalives incluídos |
| `bytes` | o que o túnel recebeu e enviou |

* **SNMP**: a `prWgPeerTable` da PRISMA-ROUTING-MIB tem uma linha por túnel WireGuard - o túnel, o estado do par, o endereço atual dele, a idade do handshake, o último pacote recebido e os bytes. O template do Zabbix a descobre e abre um problema para um par que não está estabelecido e para um handshake com mais de 3 minutos. O túnel também é uma linha da IF-MIB, `ifType` `tunnel(131)`.
* **API de gerência**: `ListTunnels` dá o mesmo que o `show tunnel`; o túnel na configuração diz `private_key_set` e `preshared_key_set` e entrega `public_key`, nunca as chaves.

## O que o `commit check` recusa

| Recusa | Por quê |
|--------|---------|
| `no tunnel wireguard private-key` (ou `peer-public-key`, `source`) | o túnel é criado com os três |
| `tunnel underlay vrf on a WireGuard tunnel` | o túnel WireGuard só funciona na tabela principal |
| `10.255.2.1/24 has no far end` | os endereços do túnel são `/30` ou `/31` (`/126`, `/127`) |
| `a tunnel already made` | dois túneis WireGuard na mesma porta, ou com a mesma chave de par |
| `tunnel wireguard keepalive on a gre tunnel` | as linhas `tunnel wireguard` são só para `tunnel mode wireguard` |

# Ver também

* [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd) — a interface de túnel, as tabelas, MTU e MSS
* [Túneis IPsec](/s/wiki/doc/tuneis-ipsec-dtBd8shjfW) — o túnel IKEv2, para pares de outros fabricantes
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — o vizinho
* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — endereços, VRF, MTU e o resto do bloco
