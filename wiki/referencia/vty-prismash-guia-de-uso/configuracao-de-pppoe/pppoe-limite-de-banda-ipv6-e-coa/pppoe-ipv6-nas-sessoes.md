# PPPoE: IPv6 nas sessões

Esta página explica como ligar o IPv6 nas sessões PPPoE e de onde vêm os dois prefixos que cada assinante recebe.


:::info
**Em poucas palavras:** cada sessão recebe um /64 para a WAN (por RA) e um prefixo delegado para a LAN do cliente (por DHCPv6). Os dois vêm do RADIUS, quando ele manda, ou dos pools da caixa. O IPv6 é roteado, não passa pelo CGNAT.

:::

# Um exemplo comentado

```
prisma# [edit pppoe] ipv6 prefix-pool 2001:db8:100::/40
prisma# [edit pppoe] ipv6 delegated-pool 2001:db8:200::/36 length 56
prisma# [edit pppoe] ipv6 dns 2001:4860:4860::8888
```


1. `ipv6 prefix-pool`: cada sessão recebe um /64 de `2001:db8:100::/40` como WAN.
2. `ipv6 delegated-pool ... length 56`: cada sessão recebe um /56 de `2001:db8:200::/36` para a LAN.
3. `ipv6 dns`: o resolvedor entregue ao CPE.

# Os dois prefixos

Sem nenhuma declaração `ipv6`, a sessão continua só IPv4: o CPE que pede IPv6 recebe recusa. Com elas, cada sessão negocia o IPv6CP (a parte do PPP que liga o IPv6) e recebe dois prefixos:

| Prefixo | Para quê | Como chega ao CPE | De onde vem |
|---------|----------|-------------------|-------------|
| **WAN**, um /64 | O endereço do próprio CPE | Router Advertisement: o CPE monta o próprio endereço nele (SLAAC) | `Framed-IPv6-Prefix` do RADIUS, quando ele manda; senão o `ipv6 prefix-pool` |
| **Delegado** | A LAN do cliente | DHCPv6, quando o CPE pede (prefix delegation) | `Delegated-IPv6-Prefix` do RADIUS, quando ele manda; senão o `ipv6 delegated-pool` |

As declarações estão em [PPPoE: as declarações do bloco pppoe](/s/wiki/doc/pppoe-as-declaracoes-do-bloco-pppoe-mobTJsOZ8X). Com `ipv6 enable`, sem pool, os prefixos vêm só do RADIUS.

# Como o tráfego IPv6 anda

* A caixa é `fe80::1` em toda sessão: o roteador padrão do CPE é ela.
* Os dois prefixos são roteados no dataplane para a sessão. O tráfego IPv6 do assinante é roteado, não traduzido pelo CGNAT.
* O limite de banda da sessão vale para o IPv6 também, no mesmo balde do IPv4: um plano de 20 Mbit/s é 20 Mbit/s somando os dois.
* O `tcp-mss` do bloco `pppoe` vale no IPv6 com 20 bytes a menos.

# O que o RADIUS recebe

* No Accounting-Start: o `Framed-IPv6-Prefix` e o `Framed-Interface-Id`.
* Numa atualização intermediária, enviada na hora em que o prefixo é delegado: o `Delegated-IPv6-Prefix`.

# Como saber se deu certo

Em `show pppoe sessions`, a sessão com IPv6 tem embaixo uma linha `ipv6` com o prefixo da WAN e uma `delegated` com o prefixo delegado.

# Ver também

* [PPPoE: limite de banda, IPv6 e CoA](/s/wiki/doc/pppoe-limite-de-banda-ipv6-e-coa-zX7ZqjkcEa) — a página que reúne este assunto
* [PPPoE: quem tinha este endereço (histórico de sessões)](/s/wiki/doc/pppoe-quem-tinha-este-endereco-historico-de-sessoes-oY5gulmPuw) — o histórico também responde por endereço IPv6
