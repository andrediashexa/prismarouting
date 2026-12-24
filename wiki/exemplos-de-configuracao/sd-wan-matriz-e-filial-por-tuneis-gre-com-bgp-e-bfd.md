# SD-WAN: matriz e filial por túneis GRE com BGP e BFD

Uma matriz e uma filial ligadas por túneis GRE com eBGP e BFD, com dois hubs: a perda de um túnel ou de um hub move o tráfego em menos de um segundo, e nada do que está fora dos túneis (a WAN, a rota padrão do provedor) entra no que está dentro, nem o contrário.

## O que você vai montar

```mermaid
flowchart TB
    HA["Hub A · principal<br/>AS 4200000001<br/>LAN 10.1.0.0/24"]
    HB["Hub B · reserva<br/>AS 4200000002<br/>LAN 10.2.0.0/24"]
    F1["Filial 1<br/>AS 4200000011<br/>LAN 10.11.0.0/24"]
    F1 ==>|"tun0 · GRE · eBGP + BFD<br/>10.255.1.0/30"| HA
    F1 ==>|"tun1 · GRE · eBGP + BFD<br/>10.255.2.0/30"| HB
```

Um AS privado por site (faixa 4200000000 a 4294967294), eBGP em todo túnel e BFD em toda sessão. O hub não cita nenhuma filial: aceita toda sessão que vem da faixa dos túneis, então acrescentar uma filial só mexe na filial. O hub B anuncia com o seu AS repetido uma vez, e por isso o hub A é o principal.

## A configuração completa

A política é a mesma em toda caixa: o que vai dentro dos túneis são só as LANs dos sites, e `default-action reject` faz disto uma garantia, não uma lista dos vazamentos de que alguém se lembrou.

### Hub A

```
interface enp1s0
 description wan
 ipv4 address 192.0.2.10/24
 no shutdown
 exit
interface enp2s0
 description lan-matriz
 ipv4 address 10.1.0.1/24
 no shutdown
 exit
interface tun0
 description filial-1
 tunnel mode gre
 tunnel source 192.0.2.10
 tunnel destination 198.51.100.2
 ipv4 address 10.255.1.1/30
 mtu 1476
 tcp-mss 1436
 exit
policy-options
 as-path LOCAL ^$
 prefix-list UNDERLAY
  0.0.0.0/0
  192.0.2.0/24
  198.51.100.0/24
  203.0.113.0/24
  exit
 policy-statement OVERLAY-IN
  term underlay
   from prefix-list UNDERLAY
   then reject
   exit
  term tunnels
   from route-filter 10.255.0.0/16 orlonger
   then reject
   exit
  term lans
   from route-filter 10.0.0.0/8 upto /24
   then accept
   exit
  default-action reject
  exit
 policy-statement OVERLAY-OUT
  term tunnels
   from route-filter 10.255.0.0/16 orlonger
   then reject
   exit
  term lans
   from route-filter 10.0.0.0/8 upto /24
   then accept
   exit
  default-action reject
  exit
 exit
! routing
router static
 0.0.0.0/0 next-hop 192.0.2.254 description wan
 exit
router bgp 4200000001
 bgp router-id 10.1.0.1
 neighbor SPOKES peer-group
 neighbor SPOKES remote-as external
 neighbor SPOKES bfd
 neighbor SPOKES timers 3 9
 bgp listen range 10.255.1.0/24 peer-group SPOKES
 bgp listen limit 10
 address-family ipv4 unicast
  network 10.1.0.0/24
  neighbor SPOKES maximum-prefix 100
  neighbor SPOKES import OVERLAY-IN
  neighbor SPOKES export OVERLAY-OUT
  exit-address-family
 exit
```

### Filial 1

```
interface enp1s0
 description wan
 ipv4 address 198.51.100.2/30
 no shutdown
 exit
interface enp2s0
 description lan-filial-1
 ipv4 address 10.11.0.1/24
 no shutdown
 exit
interface tun0
 description hub-a
 tunnel mode gre
 tunnel source 198.51.100.2
 tunnel destination 192.0.2.10
 ipv4 address 10.255.1.2/30
 mtu 1476
 tcp-mss 1436
 exit
interface tun1
 description hub-b
 tunnel mode gre
 tunnel source 198.51.100.2
 tunnel destination 203.0.113.10
 ipv4 address 10.255.2.2/30
 mtu 1476
 tcp-mss 1436
 exit
policy-options
 as-path LOCAL ^$
 prefix-list UNDERLAY
  0.0.0.0/0
  192.0.2.0/24
  198.51.100.0/24
  203.0.113.0/24
  exit
 policy-statement OVERLAY-IN
  term underlay
   from prefix-list UNDERLAY
   then reject
   exit
  term tunnels
   from route-filter 10.255.0.0/16 orlonger
   then reject
   exit
  term lans
   from route-filter 10.0.0.0/8 upto /24
   then accept
   exit
  default-action reject
  exit
 policy-statement OVERLAY-OUT
  term tunnels
   from route-filter 10.255.0.0/16 orlonger
   then reject
   exit
  term lans
   from route-filter 10.0.0.0/8 upto /24
   from as-path LOCAL
   then accept
   exit
  default-action reject
  exit
 exit
! routing
router static
 0.0.0.0/0 next-hop 198.51.100.1 description wan
 exit
router bgp 4200000011
 bgp router-id 10.11.0.1
 neighbor HUBS peer-group
 neighbor HUBS remote-as external
 neighbor HUBS bfd
 neighbor HUBS timers 3 9
 neighbor HUBS timers connect 5
 neighbor 10.255.1.1 peer-group HUBS
 neighbor 10.255.2.1 peer-group HUBS
 address-family ipv4 unicast
  network 10.11.0.0/24
  neighbor HUBS maximum-prefix 100
  neighbor HUBS import OVERLAY-IN
  neighbor HUBS export OVERLAY-OUT
  exit-address-family
 exit
```

O hub B é igual ao A com o seu AS, a sua LAN, o seu túnel (`10.255.2.1/30`), a sua faixa (`10.255.2.0/24`) e, no termo `lans` do `OVERLAY-OUT`, `set as-path-prepend 4200000002`: é isso que o faz reserva. Cada filial nova é uma cópia da Filial 1 com o seu AS, a sua LAN e o seu par de endereços de túnel.

## O que trocar para o seu caso

| No exemplo | Troque por | Cuidado |
|------------|------------|---------|
| `192.0.2.10`, `198.51.100.2`, `203.0.113.10` | os endereços de WAN do hub A, da filial e do hub B | são o underlay: os túneis precisam de rota entre eles |
| `192.0.2.0/24` e vizinhos em `UNDERLAY` | os seus prefixos de WAN | tudo que está nessa lista é recusado de dentro dos túneis |
| `10.0.0.0/8`, `10.255.0.0/16` | o espaço das suas LANs e o das sub-redes dos túneis | `upto /24` aceita LANs até /24 |
| `timers connect 5` | mantenha   | só a filial abre a sessão, e sem isso um hub que volta espera dois minutos pelas filiais |
| `mtu 1476`, `tcp-mss 1436` | mantenha em GRE sobre Ethernet | 1500 menos os 24 bytes do GRE |


:::warning
**Uma filial de outro fabricante só pode anunciar a sua LAN.** Se anunciar a WAN, as sub-redes dos túneis ou uma rota padrão, o `OVERLAY-IN` dos hubs descarta, e é isso que se quer.

:::


:::info
**Filial a filial passa pelo hub.** Não há túnel entre filiais: o tráfego sobe ao hub e desce à outra. O hub precisa de capacidade para isso.

:::

## Como aplicar


1. `configure` e cole o bloco de cada caixa na sua; o BGP e a política vão como a VTY os conhece, e a conferência definitiva é o `commit check`.
2. `commit check`, depois `commit`. Com acesso remoto, `commit confirmed 5`.
3. `save` em cada caixa.

# Como conferir

```
prisma> show interface terse
prisma> show bgp summary
```

* `show interface terse` mostra `tun0` e `tun1` `up`, com os endereços dos túneis.
* Cada sessão BGP com os hubs aparece estabelecida, e o BFD está de pé em cada uma.


:::success
Derrubar o túnel do hub A move o tráfego da filial para o hub B em menos de um segundo, e a volta do hub A devolve o tráfego a ele.

:::

# Ver também

* [SD-WAN: hub e filiais com BGP](/s/wiki/doc/sd-wan-hub-e-filiais-com-bgp-h51eoJcmc2) — o desenho, a política e o que cada falha custa
* [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd) — as linhas do túnel
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — vizinhos e políticas
