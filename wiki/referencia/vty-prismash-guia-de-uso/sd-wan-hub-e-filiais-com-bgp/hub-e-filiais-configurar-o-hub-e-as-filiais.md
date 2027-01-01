# Hub e filiais: configurar o hub e as filiais

Esta página traz o BGP do hub, o de uma filial Prisma e o que uma filial de outro fabricante precisa ter. Use depois de digitar a política em todas as caixas.


:::info
**Em poucas palavras:** o hub aceita as filiais por uma faixa de escuta, sem citar nenhuma. Cada filial cita os dois hubs. Um AS por site faz o hub repassar as rotas de uma filial para a outra sem nada a mais.

:::

# O hub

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

| Linha | O que faz |
|-------|-----------|
| `bgp listen range` | aceita a sessão de qualquer endereço do prefixo dos túneis, como membro de `SPOKES` |
| `remote-as external` | aceita o AS que a filial anunciar |
| `bgp listen limit` | o máximo de filiais que o hub segura ao mesmo tempo (100 quando não dito); a seguinte é recusada |
| `192.0.2.254` | é o provedor; deixe essas linhas de fora num hub que não tem |

O hub B é igual, com o seu AS, a sua LAN, a sua faixa e a sua política.

# Uma filial Prisma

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

# Uma filial de outro fabricante

Ela precisa do mesmo que uma filial Prisma, nas palavras dela:

* eBGP com o endereço de túnel de cada hub, com o seu AS privado;
* BFD em cada sessão;
* uma nova tentativa de conexão curta (5 segundos);
* anunciar **só a sua LAN**.

Se anunciar mais (a WAN, as sub-redes dos túneis, uma rota padrão), o `OVERLAY-IN` dos hubs descarta. Isso foi medido: uma filial anunciando todas as suas redes conectadas e uma rota padrão para os dois hubs, e nenhum hub nem outra filial aceitou nada disso.

# Por que filial a filial passa pelo hub

A LAN de uma filial chega às outras porque o hub a repassa. Ele a aprendeu por eBGP e a entrega a cada outra filial com **ele mesmo como próximo salto**: cada túnel é uma sub-rede própria, então é o que o eBGP faz sem ser pedido. `next-hop-self` não é necessário com um AS por site.


:::info
Se as filiais compartilham **um AS só**, cada uma descarta as rotas das outras como laço. Aí o hub precisa de `neighbor SPOKES as-override` na família de endereços, ou cada filial de `allowas-in 1`. Um AS por site evita as duas coisas.

:::

# Próximo passo

[Hub e filiais: falhas, OSPF e como conferir](/s/wiki/doc/hub-e-filiais-falhas-ospf-e-como-conferir-HktFp2RJwh)
