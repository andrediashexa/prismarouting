# Hub e filiais: falhas, OSPF e como conferir

Esta página mostra quanto tráfego uma falha de túnel ou de hub custa nesse desenho, quando o OSPF serve sobre um túnel e o que olhar para confirmar que tudo está de pé.


:::info
**Em poucas palavras:** com BFD, a perda de um túnel ou de um hub custa cerca de um segundo de tráfego. Sem BFD, dura até o hold time do BGP. Sobre WireGuard, use eBGP, não OSPF.

:::

# O que uma falha custa

Medido em laboratório com a configuração destas páginas, BFD no padrão (300 ms, três perdidos: 900 ms) e um ping a cada 10 ms entre as LANs das duas filiais:

| Falha | O que acontece | Tráfego perdido |
|-------|----------------|-----------------|
| Um túnel, filial 1 ao hub A, cortado | o BFD derruba a sessão nas duas pontas; a filial 1 passa para o hub B, e o hub A retira a LAN da filial 1 da filial 2, que também passa para o hub B | 0,8 a 1 s       |
| Hub A morto | o BFD derruba as sessões das duas filiais com ele; as duas passam para o hub B | 0,9 a 1 s       |

Sem BFD, a mesma falha dura até o hold time do BGP: 9 segundos com `timers 3 9` e 3 minutos no padrão. Quando o hub A volta, as filiais voltam para ele sozinhas.

# OSPF sobre um túnel

| Túnel | OSPF |
|-------|------|
| GRE, IPIP e IPsec | suportado, ponto a ponto |
| WireGuard | **não suportado** como rede comum: o túnel não carrega os hellos multicast do OSPF, e a adjacência só se forma com `point-to-multipoint non-broadcast` e um `neighbor` configurado. Use eBGP, como nestas páginas |

# Como saber se deu certo

* `show bgp summary` num hub: cada filial com `*` (aceita da faixa), Established, e a última linha `* accepted from a listen range: <n> of at most <limite>`.
* `show bfd peers` em toda caixa: cada sessão `up`.
* `show route` numa filial: as LANs das outras filiais pelo túnel do hub A, e **nenhuma** rota padrão nem prefixo de WAN por um túnel.
* `show policy OVERLAY-IN` num hub: os termos `underlay` e `tunnels` contando o que descartaram de uma filial que anuncia demais.
* `ping` da LAN de uma filial para a de outra.

# Ver também

* [SD-WAN: hub e filiais com BGP](/s/wiki/doc/sd-wan-hub-e-filiais-com-bgp-h51eoJcmc2): a visão geral
* [SD-WAN: escolha de caminho pela qualidade do link](/s/wiki/doc/sd-wan-escolha-de-caminho-pela-qualidade-do-link-kT0Hu3ukIi): tirar o tráfego de um caminho que está vivo, mas ruim
