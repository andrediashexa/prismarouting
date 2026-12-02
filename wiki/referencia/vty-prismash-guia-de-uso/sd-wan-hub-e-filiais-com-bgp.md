# SD-WAN: hub e filiais com BGP

Como ligar uma matriz e suas filiais por túneis com eBGP e BFD, com dois hubs, de modo que uma filial chegue a outra através do hub, a perda de um túnel ou de um hub mova o tráfego em menos de um segundo, e nada passe entre a rede de dentro dos túneis e a rede dos provedores, de fora deles. Para quem desenha e configura o hub e as filiais; as filiais podem ser caixas Prisma ou roteadores de outro fabricante.


:::info
Esta página parte do princípio de que os túneis existem. Como se faz um túnel está nas páginas *Túneis GRE e IPIP* e *Túneis WireGuard*; os comandos de BGP, um a um, estão em *Configuração de BGP*.

:::

## O desenho

```mermaid
flowchart TB
    ISP["Provedor"] --- HA
    HA["Hub A - principal<br/>AS 4200000001"]
    HB["Hub B - reserva<br/>AS 4200000002"]
    B1["Filial 1<br/>AS 4200000011"]
    B2["Filial 2, outro fabricante<br/>AS 4200000012"]
    B1 ==>|"túnel, eBGP + BFD"| HA
    B1 ==> HB
    B2 ==>|"túnel, eBGP + BFD"| HA
    B2 ==> HB
```

* **Um AS privado por site**, da faixa 4200000000-4294967294 (RFC 6996), e **eBGP** em todo túnel. Todo fabricante fala, roda sobre qualquer túnel porque é unicast, e o próprio AS path impede laços através dos hubs.
* **BFD em toda sessão**, para que um caminho morto seja descoberto em menos de um segundo, e não no fim do hold time do BGP.
* **O hub não cita nenhuma filial.** Ele aceita toda sessão vinda dos endereços dos túneis, por uma *faixa de escuta*; acrescentar uma filial só mexe na filial.
* **O hub A é o principal**: o hub B anuncia com o seu AS repetido uma vez (*prepend*), então os dois sentidos preferem o hub A, e o hub B só carrega tráfego quando o hub A não pode.

O exemplo abaixo usa estes endereços:

| Site | AS  | LAN | Endereços dos túneis |
|------|-----|-----|----------------------|
| Hub A | 4200000001 | 10\.1.0.0/24 | 10\.255.1.0/24, um /30 por filial (o hub é `.1`, `.5`, ...) |
| Hub B | 4200000002 | 10\.2.0.0/24 | 10\.255.2.0/24, do mesmo jeito |
| Filial 1 | 4200000011 | 10\.11.0.0/24 | 10\.255.1.2 para o hub A, 10.255.2.2 para o hub B |
| Filial 2 | 4200000012 | 10\.12.0.0/24 | 10\.255.1.6 para o hub A, 10.255.2.6 para o hub B |

## 1. A política que separa o dentro e o fora

O **overlay** é o que vai dentro dos túneis: as LANs dos sites. O **underlay** é o que está fora: os endereços de WAN, a rota padrão do provedor, a internet. Nenhum dos dois pode chegar ao outro. Uma rota para a própria ponta remota de um túnel aprendida pelo túnel faz o túnel rotear para dentro de si mesmo; uma rota padrão aprendida de uma filial puxa o tráfego de internet do hub para dentro de um túnel.

Digite a mesma política em toda caixa Prisma:

```
configure
 policy-options
  as-path LOCAL ^$
  prefix-list UNDERLAY
   0.0.0.0/0
   192.0.2.0/24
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
  policy-statement UNDERLAY-IN
   term overlay
    from route-filter 10.0.0.0/8 orlonger
    then reject
    exit
   default-action accept
   exit
  policy-statement UNDERLAY-OUT
   term overlay
    from route-filter 10.0.0.0/8 orlonger
    then reject
    exit
   default-action reject
   exit
  exit
 commit
```

| Política | Aplicada | O que garante |
|----------|----------|---------------|
| `OVERLAY-IN` | nas sessões dos túneis, na entrada | de um túnel, só as LANs dos sites: nunca uma rota padrão, um prefixo de WAN ou uma sub-rede de túnel |
| `OVERLAY-OUT` | nas sessões dos túneis, na saída | para dentro de um túnel, o mesmo conjunto e nada mais |
| `UNDERLAY-IN` | na sessão do provedor, na entrada | nada do espaço do overlay é aceito de fora |
| `UNDERLAY-OUT` | na sessão do provedor, na saída | nenhum prefixo do overlay é anunciado ao provedor |

`default-action reject` é o que faz disto uma garantia, e não uma lista dos vazamentos que alguém lembrou: um prefixo que ninguém previu é descartado. Troque `192.0.2.0/24` pelos seus prefixos de WAN e `10.0.0.0/8` pelo espaço do seu overlay; um hub que anuncia um prefixo público próprio acrescenta ao `UNDERLAY-OUT` um termo que aceita exatamente ele.

Dois termos mudam conforme o site:

* **Numa filial**, o termo `lans` do `OVERLAY-OUT` tem também `from as-path LOCAL`: a filial anuncia só o que ela origina (`^$` é um AS path vazio). Sem isso, uma filial passa as rotas de um hub para o outro e vira um caminho entre os hubs - o caminho por onde um túnel quebrado mandaria o tráfego.
* **No hub B**, o termo `lans` do `OVERLAY-OUT` tem também `set as-path-prepend 4200000002`: é isso que o faz reserva.


:::info
Onde a WAN está numa VRF própria (`tunnel underlay vrf`), as duas tabelas já estão separadas e a política é uma segunda guarda. Onde não pode estar - um túnel WireGuard não tem VRF de underlay, e um hub com sessão BGP com o provedor na tabela principal - **a política é a única guarda**. Escreva-a em toda caixa, de qualquer jeito.

:::

## 2. O hub

```
configure
 router bgp 4200000001
  bgp router-id 10.1.0.1
  neighbor SPOKES peer-group
  neighbor SPOKES remote-as external
  neighbor SPOKES bfd
  neighbor SPOKES timers 3 9
  bgp listen range 10.255.1.0/24 peer-group SPOKES
  bgp listen limit 10
  neighbor 192.0.2.254 remote-as 64500
  address-family ipv4 unicast
   network 10.1.0.0/24
   neighbor SPOKES maximum-prefix 100
   neighbor SPOKES import OVERLAY-IN
   neighbor SPOKES export OVERLAY-OUT
   neighbor 192.0.2.254 maximum-prefix 1000
   neighbor 192.0.2.254 import UNDERLAY-IN
   neighbor 192.0.2.254 export UNDERLAY-OUT
   exit-address-family
  exit
 commit
```

* `bgp listen range` aceita a sessão de qualquer endereço do prefixo dos túneis, como membro de `SPOKES`; `remote-as external` aceita o AS que a filial anunciar.
* `bgp listen limit` é o máximo de filiais que o hub segura ao mesmo tempo (100 quando não dito); a seguinte é recusada.
* `192.0.2.254` é o provedor; deixe essas linhas de fora num hub que não tem.

O hub B é igual, com o seu AS, a sua LAN, a sua faixa e a sua política.

## 3. Uma filial Prisma

```
configure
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
 commit
```

`timers connect 5` importa aqui: só a filial abre a sessão, e sem ele um hub que volta espera dois minutos pelas filiais.

## 4. Uma filial de outro fabricante

Ela precisa do mesmo que uma filial Prisma, nas palavras dela:

* eBGP com o endereço de túnel de cada hub, com o seu AS privado;
* BFD em cada sessão;
* uma nova tentativa de conexão curta (5 segundos);
* anunciar **só a sua LAN**.

Se anunciar mais - a WAN, as sub-redes dos túneis, uma rota padrão - o `OVERLAY-IN` dos hubs descarta. Isso foi medido: uma filial anunciando todas as suas redes conectadas e uma rota padrão para os dois hubs, e nenhum hub nem outra filial aceitou nada disso.

## Por que filial a filial passa pelo hub, e do que isso precisa

A LAN de uma filial chega às outras porque o hub a repassa: ele a aprendeu por eBGP e a entrega a cada outra filial com **ele mesmo como próximo salto** - cada túnel é uma sub-rede própria, então é o que o eBGP faz sem ser pedido. `next-hop-self` não é necessário com um AS por site.

Se as filiais compartilham **um AS só**, cada uma descarta as rotas das outras como laço. Aí o hub precisa de `neighbor SPOKES as-override` na família de endereços, ou cada filial de `allowas-in 1`. Um AS por site evita as duas coisas.

## O que uma falha custa

Medido em laboratório com a configuração acima, BFD no padrão (300 ms, três perdidos: 900 ms) e um ping a cada 10 ms entre as LANs das duas filiais:

| Falha | O que acontece | Tráfego perdido |
|-------|----------------|-----------------|
| Um túnel, filial 1 ao hub A, cortado | o BFD derruba a sessão nas duas pontas; a filial 1 passa para o hub B, e o hub A retira a LAN da filial 1 da filial 2, que também passa para o hub B | 0,8 a 1 s       |
| Hub A morto | o BFD derruba as sessões das duas filiais com ele; as duas passam para o hub B | 0,9 a 1 s       |

Sem BFD a mesma falha dura até o hold time do BGP, 9 segundos com `timers 3 9` e 3 minutos no padrão. Quando o hub A volta, as filiais voltam para ele sozinhas.

## OSPF sobre um túnel

Suportado sobre túneis GRE, IPIP e IPsec, ponto a ponto. **Sobre WireGuard não é suportado** como rede comum: um túnel WireGuard não carrega os hellos multicast do OSPF, e a adjacência só se forma com `point-to-multipoint non-broadcast` e um `neighbor` configurado. Use eBGP, como acima.

# Como conferir

* `show bgp summary` num hub: cada filial com `*` (aceita da faixa), Established, e a última linha `* accepted from a listen range: <n> of at most <limite>`;
* `show bfd peers` em toda caixa: cada sessão `up`;
* `show route` numa filial: as LANs das outras filiais pelo túnel do hub A, e **nenhuma** rota padrão nem prefixo de WAN por um túnel;
* `show policy OVERLAY-IN` num hub: os termos `underlay` e `tunnels` contando o que descartaram de uma filial que anuncia demais;
* `ping` da LAN de uma filial para a de outra.

# Ver também

* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — faixas de escuta, peer groups e cada sentença de vizinho
* [Política de roteamento (policy-options)](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE) — tudo o que uma política aceita
* [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd) — os túneis e a VRF de underlay
* [Túneis WireGuard](/s/wiki/doc/tuneis-wireguard-DPuWoBURox) — o túnel cifrado
* [Túneis IPsec](/s/wiki/doc/tuneis-ipsec-dtBd8shjfW) — o túnel para um roteador de outro fabricante
* [SD-WAN: escolha de caminho pela qualidade do link](/s/wiki/doc/sd-wan-escolha-de-caminho-pela-qualidade-do-link-kT0Hu3ukIi) — medir perda, latência e jitter de cada túnel e tirar o tráfego de um caminho ruim
