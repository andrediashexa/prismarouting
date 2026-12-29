# MPLS: LDP, BGP com rótulo, L3VPN e RSVP-TE

O que a caixa faz com MPLS e as linhas que ligam cada parte. Para quem opera um núcleo MPLS, ou entrega VPN de camada 3 para clientes.

## Escolha o que você precisa

| Você quer | Use |
|-----------|-----|
| Rótulos automáticos em todo o núcleo, seguindo o OSPF ou o IS-IS | LDP |
| Trocar rótulos com um vizinho BGP | BGP labeled-unicast |
| Separar clientes, cada um com a sua tabela de rotas | L3VPN |
| Escolher por qual caminho um tráfego passa | RSVP-TE |

## Ligar MPLS na interface

Toda porta por onde passam pacotes com rótulo precisa da linha `mpls`. Sem ela, o pacote que chega com rótulo é descartado.

```
interface enp1s0
 mpls
 exit
```

## LDP

O LDP dá um rótulo para cada rota do OSPF ou do IS-IS. O roteamento precisa funcionar antes.

```
mpls ldp
 router-id 10.0.0.1
 address-family ipv4
  discovery transport-address 10.0.0.1
  interface enp1s0
  exit
 exit-address-family
 exit
```

Coloque também a interface que dá para os assinantes. Sem ela, o vizinho não recebe rótulo para a rede deles, e a volta do tráfego é descartada.

```
prisma> show mpls ldp neighbor
  family id               state        transport        uptime
  ipv4   10.0.1.1         OPERATIONAL  10.0.1.1         00:00:01
```

`OPERATIONAL` quer dizer que a sessão está de pé. `show mpls ldp binding` lista os rótulos trocados, `show mpls ldp discovery` as interfaces que acharam vizinhos, e `show mpls table` o que a caixa troca:

```
prisma> show mpls table
    label type   next hop         interface    out
       16 LDP    10.0.0.2         enp1s0       16
```

## BGP com rótulo

```
router bgp 65001
 no bgp default ipv4-unicast
 neighbor 10.0.0.2 remote-as 65002
 address-family ipv4 labeled-unicast
  neighbor 10.0.0.2 activate
  redistribute connected
  exit
 exit
```

Dois cuidados:

* `no bgp default ipv4-unicast` vem antes. Sem ela, o vizinho entra em IPv4 unicast e o BGP recusa a família com rótulo.
* Use `redistribute connected`, e não `network`. Nesta família, o `network` é aceito e não anuncia nada.

## L3VPN: uma tabela por cliente

A VRF separa o cliente. O BGP leva as rotas dela para o outro PE com um rótulo próprio, por cima do rótulo do núcleo.

```
vrf red table 10
interface enp2s0
 vrf 10
 ipv4 address 10.7.7.1/24
 exit
router bgp 65001
 bgp router-id 10.0.0.1
 no bgp default ipv4-unicast
 neighbor 10.255.0.2 remote-as 65001
 neighbor 10.255.0.2 update-source enp1s0
 address-family ipv4 vpn
  neighbor 10.255.0.2 activate
  exit
 exit
router bgp 65001 vrf red
 address-family ipv4 unicast
  redistribute connected
  rd vpn export 65001:1
  rt vpn export 65001:10
  rt vpn import 65001:20
  label vpn export auto
  export vpn
  import vpn
  exit-address-family
 exit
```

| Linha | O que faz |
|-------|-----------|
| `rd vpn export` | diferencia prefixos iguais de clientes diferentes |
| `rt vpn export` | a marca com que as rotas desta VRF saem |
| `rt vpn import` | as marcas que esta VRF aceita |
| `label vpn export auto` | a caixa escolhe o rótulo da VRF |

Escreva sempre o `bgp router-id` no BGP principal. Sem ele, a marca de saída (`rt vpn export`) pode ser trocada pelo `rd`.

Clientes IPv6 usam as mesmas linhas em `address-family ipv6 vpn` e, na VRF, `address-family ipv6 unicast`. Nesse caso o núcleo e as sessões entre os PEs precisam ser IPv6.

## RSVP-TE: o caminho escolhido por você

```
mpls traffic-eng router-id 10.0.0.1
mpls traffic-eng tunnel to-tail destination 10.0.1.2
mpls traffic-eng tunnel to-tail path 10.0.0.2 10.0.1.2
mpls traffic-eng tunnel to-tail steer 10.8.8.8/32
mpls traffic-eng tunnel to-tail refresh 5
```

| Linha | O que faz | Padrão |
|-------|-----------|--------|
| `destination` | onde o túnel termina | obrigatório |
| `path` | cada roteador do caminho, em ordem, pelo endereço do enlace; o último é o destino | obrigatório |
| `steer` | um prefixo que passa pelo túnel; pode repetir | nenhum |
| `refresh` | segundos entre as mensagens que mantêm o túnel | 30     |

```
prisma> show mpls traffic-eng tunnel
  name         role     state to                    in      out next
  to-tail      ingress  up    10.0.1.2               -     1000 10.0.0.2
```

`role` diz o papel da caixa naquele túnel: `ingress` no início, `transit` no meio, `egress` no fim.


:::warning
Com `refresh 30`, a caixa leva até 158 segundos para perceber um roteador que morreu sem avisar, e nesse tempo o tráfego do túnel se perde. Com `refresh 5`, são 27 segundos.

:::

## Quando um vizinho some

| O que aconteceu | O que a caixa faz |
|-----------------|-------------------|
| O enlace cai    | tira o rótulo na hora |
| A sessão LDP fecha | tira o rótulo na hora, e o tráfego segue por IP |
| Um roteador do túnel RSVP-TE para de responder | tira o rótulo em até cinco vezes o `refresh`, mais um pouco |
| Um vizinho LDP para de responder sem fechar a sessão | espera o tempo do próprio LDP vencer, e então faz o mesmo |
| O vizinho volta | o rótulo e o túnel voltam sozinhos |

## O que ainda não existe

* EVPN.
* 6PE, e VPN de IPv6 por cima de um núcleo só IPv4.
* No RSVP-TE: cálculo automático do caminho, reserva de banda, desvio rápido (*fast reroute*) e IPv6.
* O RSVP-TE foi testado entre caixas Prisma, e não com roteadores de outros fabricantes.

## Ver também

* [Interface: sub-interfaces, VRF, túneis, bundles e loopbacks](/s/wiki/doc/interface-sub-interfaces-vrf-tuneis-bundles-e-loopbacks-gu8S8z2jVH)
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ)
