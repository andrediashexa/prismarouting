# PPPoE 3: o bloco pppoe e o IPv6

Terceiro passo do roteiro PPPoE: dizer à caixa onde atender os assinantes, que endereço dar a cada um e, se você quiser, ligar o IPv6 nas sessões.

# 4. Escreva o bloco `pppoe`

```
prisma# [edit] pppoe
prisma# [edit pppoe] interface enp1s0.100
prisma# [edit pppoe] gateway 100.64.0.1
prisma# [edit pppoe] address-pool 100.64.0.10-100.64.3.250
prisma# [edit pppoe] dns 192.0.2.53
prisma# [edit pppoe] dns 192.0.2.54
prisma# [edit pppoe] tcp-mss 1452
```

| Linha | O que decide |
|-------|--------------|
| `interface enp1s0.100` | Onde a caixa atende PPPoE. Pode haver várias, todas da mesma placa. Em qualquer outra interface (o uplink, uma porta `inside`) um PADI (o pedido inicial do CPE) é descartado e ninguém responde |
| `gateway 100.64.0.1` | O endereço da caixa em cada sessão. Obrigatório |
| `address-pool ...` | Endereços para quem o RADIUS não manda `Framed-IP-Address`. Prefixo ou faixa, até 16. Pode faltar se o RADIUS sempre manda o endereço |
| `dns ...` | Os resolvedores entregues ao CPE, até 2 |
| `tcp-mss 1452` | Limita o MSS (o maior pedaço de dados por pacote TCP) em cada sessão: 1492 de MTU do PPPoE menos 40 de cabeçalhos. Evita conexões que abrem e travam |

O que fica de fora vale o padrão:

* `mtu` 1492
* os três métodos de autenticação (PAP, CHAP, MS-CHAPv2)
* `session-limit` 16.000 sessões
* `ac-name` `prisma-routing`


:::warning
Se a caixa vai ter mais de 16.000 assinantes, ajuste `session-limit` agora e leia a linha dele na referência. O teto que a caixa aceita depende da RAM dela e só cresce de fato depois de salvar e reiniciar.

:::

# 5. IPv6 nas sessões (opcional)

Sem nenhuma linha `ipv6`, a sessão é só IPv4. Com elas, cada sessão recebe:

* um /64 de WAN por RA (o CPE monta o endereço sozinho, por SLAAC);
* se o CPE pedir, um prefixo delegado por DHCPv6 para a LAN do cliente.

```
prisma# [edit pppoe] ipv6 prefix-pool 2001:db8:100::/40
prisma# [edit pppoe] ipv6 delegated-pool 2001:db8:200::/36 length 56
prisma# [edit pppoe] ipv6 dns 2001:db8::53
```

| Linha | O que entrega |
|-------|---------------|
| `ipv6 prefix-pool` | O /64 de WAN de cada sessão, quando o RADIUS não manda `Framed-IPv6-Prefix` |
| `ipv6 delegated-pool ... length 56` | Um /56 para a LAN de cada cliente, quando o RADIUS não manda `Delegated-IPv6-Prefix` |
| `ipv6 dns` | Resolvedores IPv6, no RA e no DHCPv6 |

Se o seu RADIUS entrega os prefixos de todo mundo, `ipv6 enable` liga o IPv6 sem pool nenhum.


:::info
O IPv6 do assinante é **roteado**, não passa pelo CGNAT. Os prefixos dos dois pools precisam ser alcançáveis da internet, anunciados por esta caixa ou por outra, como qualquer rede sua.

:::

# Próximo passo

[PPPoE 4: plano de banda, Disconnect e CoA](/s/wiki/doc/pppoe-4-plano-de-banda-disconnect-e-coa-whaehQ3z5R)
