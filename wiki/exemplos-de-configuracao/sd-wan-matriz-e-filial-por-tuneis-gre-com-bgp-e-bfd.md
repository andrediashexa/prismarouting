# SD-WAN: matriz e filial por túneis GRE com BGP e BFD

Este exemplo liga uma matriz e uma filial por túneis GRE, com dois hubs. A perda de um túnel ou de um hub move o tráfego em menos de um segundo, e nada do que está fora dos túneis (a WAN, a rota padrão do provedor) entra no que está dentro, nem o contrário.


:::info
**Em poucas palavras:** cada site tem um AS privado. A filial fecha um túnel **GRE** com cada hub e conversa **eBGP** com **BFD** em cada um. Uma política igual em todas as caixas deixa passar nos túneis só as LANs dos sites.

:::

# O cenário

* **GRE** é um túnel: ele embrulha os pacotes entre duas caixas por cima da internet (a **underlay**, a rede de baixo). O que passa dentro dos túneis é a **overlay**.
* **eBGP** é o BGP entre sistemas autônomos (AS) diferentes; aqui, cada site é um AS.
* **BFD** é um "batimento cardíaco" rápido entre duas caixas: detecta em menos de um segundo que o outro lado sumiu, bem antes dos temporizadores do BGP.

Observe que a filial tem dois túneis, um para cada hub, e que o hub B é reserva porque anuncia um caminho mais longo.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart TB
    subgraph matriz["Matriz"]
        HA(["<b>Hub A · principal</b><br/><small>AS 4200000001<br/>LAN 10.1.0.0/24<br/>WAN 192.0.2.10</small>"])
        HB(["<b>Hub B · reserva</b><br/><small>AS 4200000002<br/>LAN 10.2.0.0/24<br/>WAN 203.0.113.10</small>"])
    end
    F1(["<b>Filial 1</b><br/><small>AS 4200000011<br/>LAN 10.11.0.0/24<br/>WAN 198.51.100.2</small>"])
    F1 == "tun0 · GRE 10.255.1.0/30<br/>eBGP + BFD: caminho preferido" ==> HA
    F1 == "tun1 · GRE 10.255.2.0/30<br/>eBGP + BFD: AS repetido, reserva" ==> HB
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class HA,HB,F1 prisma
```

Três decisões do desenho:

* **Um AS privado por site**, da faixa 4200000000 a 4294967294.
* **O hub não cita nenhuma filial.** Ele aceita toda sessão que vem da faixa dos túneis, então acrescentar uma filial só mexe na filial.
* **O hub B anuncia com o seu AS repetido uma vez.** O caminho por ele parece mais longo, e por isso o hub A é o principal.

# A configuração completa

A política é a mesma em toda caixa: o que vai dentro dos túneis são só as LANs dos sites. O `default-action reject` faz disto uma garantia, e não uma lista dos vazamentos de que alguém se lembrou.

## Hub A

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

## Filial 1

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

## Hub B e as próximas filiais

O hub B é igual ao A com o seu AS, a sua LAN, o seu túnel (`10.255.2.1/30`), a sua faixa (`10.255.2.0/24`) e, no termo `lans` do `OVERLAY-OUT`, `set as-path-prepend 4200000002`: é isso que o faz reserva.

Cada filial nova é uma cópia da Filial 1 com o seu AS, a sua LAN e o seu par de endereços de túnel.

# O que cada bloco faz

| Bloco | O que faz |
|-------|-----------|
| `interface enp1s0` (wan) e `enp2s0` (lan) | O endereço na internet (underlay) e o da rede local do site |
| `interface tun0` / `tun1` | O túnel GRE: de onde sai (`tunnel source`), para onde vai (`tunnel destination`) e o endereço dentro do túnel. `mtu 1476` e `tcp-mss 1436` descontam o cabeçalho do GRE |
| `as-path LOCAL ^$` | Casa rotas com AS-path vazio, isto é, as originadas na própria caixa |
| `prefix-list UNDERLAY` | A rota padrão e os prefixos de WAN: tudo que é "de fora" |
| `policy-statement OVERLAY-IN` | O que se aceita dos túneis: recusa a underlay, recusa as sub-redes dos túneis, aceita LANs de `10.0.0.0/8` até /24 e recusa o resto |
| `policy-statement OVERLAY-OUT` | O que se anuncia nos túneis: só LANs. Na filial, `from as-path LOCAL` limita à LAN da própria filial, que assim não repassa a um hub o que aprendeu do outro |
| `router static` | A rota padrão pela WAN, fora dos túneis |
| `router bgp` no hub | Peer-group `SPOKES` com `bgp listen range 10.255.1.0/24`: aceita sessão de qualquer filial nessa faixa, até `bgp listen limit 10`. BFD ligado, `timers 3 9`, no máximo 100 prefixos por vizinho |
| `router bgp` na filial | Peer-group `HUBS` com os dois hubs citados pelo endereço. `timers connect 5`: a filial tenta reabrir a sessão a cada 5 segundos |
| `network 10.x.0.0/24` | A LAN que o site anuncia |

# O que trocar para o seu caso

| No exemplo | Troque por | Cuidado |
|------------|------------|---------|
| `192.0.2.10`, `198.51.100.2`, `203.0.113.10` | Os endereços de WAN do hub A, da filial e do hub B | São a underlay: os túneis precisam de rota entre eles |
| `192.0.2.0/24` e vizinhos em `UNDERLAY` | Os seus prefixos de WAN | Tudo que está nessa lista é recusado de dentro dos túneis |
| `10.0.0.0/8`, `10.255.0.0/16` | O espaço das suas LANs e o das sub-redes dos túneis | `upto /24` aceita LANs até /24 |
| `timers connect 5` | Mantenha   | Só a filial abre a sessão, e sem isso um hub que volta espera dois minutos pelas filiais |
| `mtu 1476`, `tcp-mss 1436` | Mantenha em GRE sobre Ethernet | 1500 menos os 24 bytes do GRE |


:::warning
**Uma filial de outro fabricante só pode anunciar a sua LAN.** Se anunciar a WAN, as sub-redes dos túneis ou uma rota padrão, o `OVERLAY-IN` dos hubs descarta, e é isso que se quer.

:::


:::info
**Filial a filial passa pelo hub.** Não há túnel entre filiais: o tráfego sobe ao hub e desce à outra. O hub precisa de capacidade para isso.

:::

# Como aplicar


1. Entre em `configure` e cole o bloco de cada caixa na sua. O BGP e a política vão como a VTY os conhece, e a conferência definitiva é o `commit check`.
2. Rode `commit check`, depois `commit`. Com acesso remoto, use `commit confirmed 5`.
3. Rode `save` em cada caixa.

# Como saber se deu certo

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
