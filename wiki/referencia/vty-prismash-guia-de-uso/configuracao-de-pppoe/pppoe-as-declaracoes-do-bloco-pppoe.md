# PPPoE: as declarações do bloco pppoe

Esta página lista tudo o que o bloco `pppoe` aceita: onde a caixa atende, que endereços entrega, como autentica e o plano padrão. Use-a como consulta ao montar ou ajustar o BNG.


:::info
**Em poucas palavras:** `interface` e `gateway` são obrigatórios. O resto tem padrão. Os servidores RADIUS **não** ficam aqui: ficam em `aaa` > `radius`.

:::

# Um exemplo comentado

```
prisma# [edit] pppoe
prisma# [edit pppoe] interface enp2s0
prisma# [edit pppoe] gateway 100.64.0.1
prisma# [edit pppoe] address-pool 100.64.0.10-100.64.3.250
prisma# [edit pppoe] dns 8.8.8.8
prisma# [edit pppoe] exit
```

Aqui a caixa atende na `enp2s0`, é `100.64.0.1` em cada sessão, entrega endereços de `100.64.0.10` a `100.64.3.250` a quem o RADIUS não manda um, e passa `8.8.8.8` como DNS. Sem mais nada, ela oferece PAP, CHAP e MS-CHAPv2, aceita até 16.000 sessões e usa MTU 1492.


:::warning
Toda mudança neste bloco reinicia o plano de controle PPPoE: **todas as sessões caem** e os CPEs discam de novo.

:::

# Onde atender e que endereço entregar

| Declaração | O que faz |
|------------|-----------|
| `interface <nome>` | Uma interface de acesso: a placa, ou uma sub-interface dela com **uma** tag VLAN (`vlan <id>` no bloco da sub-interface). Pode haver várias, todas da mesma placa. |
| `gateway <endereço>` | O endereço da caixa em cada sessão (o endereço local do IPCP, a parte do PPP que negocia o IPv4). Obrigatório. |
| `address-pool <prefixo>` ou `<primeiro>-<último>` | Endereços para quem o RADIUS não manda `Framed-IP-Address`. Até 16. |
| `dns <endereço>` | Um resolvedor entregue ao CPE. Até 2. |

O endereço de cada sessão vem do RADIUS (`Framed-IP-Address`) quando ele manda um, e do `address-pool` quando não.


:::warning
**O endereço da sessão precisa estar coberto por um pool do CGNAT.** Para o CGNAT traduzir as sessões, os endereços que elas recebem têm de estar no `prefix-inside` de um pool (um pool sem `vrf`, ou com `vrf 0`), como os de qualquer assinante. Uma sessão cujo endereço nenhum pool cobre conecta e tem tudo o que envia descartado.

O `commit` confere cada `address-pool` contra os pools; os `Framed-IP-Address` ele não enxerga. Endereços públicos que devem sair sem tradução vão num `deny` do `prefix-list-inside` do pool.

:::

# Autenticação e limites da sessão

| Declaração | O que faz |
|------------|-----------|
| `authentication pap chap mschap-v2` | Os métodos de senha oferecidos ao CPE. Os três, se omitido. |
| `local-user <nome> password <senha>` | Um usuário local, para laboratório sem RADIUS. |
| `ac-name <nome>` | O nome do concentrador no PADO (a resposta da caixa ao CPE que procura um concentrador). `prisma-routing`, se omitido. |
| `session-limit <n>` | No máximo tantas sessões. 16.000, se omitido. Veja abaixo. |
| `mtu <576-1500>` | MTU e MRU do PPP, o maior pacote que passa na sessão. 1492, se omitido. |
| `tcp-mss <536-1460>` | Limita o MSS do TCP (o maior pedaço de dados por pacote) em cada sessão. No IPv6 da sessão, 20 bytes abaixo. |

**Sobre o** `**session-limit**`**.** Cada sessão é uma interface no dataplane, e o segmento de estatísticas é dimensionado para esse número no boot, a partir da configuração salva. Por isso:

* o `commit` recusa mais de 100.000 (o máximo medido) e mais do que a RAM da caixa deixa o segmento comportar;
* até o próximo reboot, a caixa aceita só o que o segmento em uso comporta, e o `show pppoe summary` diz isso.

# Plano de banda padrão

| Declaração | O que faz |
|------------|-----------|
| `rate-limit default <download>/<upload>` | O limite de banda de uma sessão para a qual o RADIUS não mandou nenhum, em kbit/s ou com K, M ou G (`20M/10M`). Sem ele, essa sessão não tem limite. |
| `rate-limit download shaper` ou `policer` | Como o limite de download é aplicado: por uma fila (shaper, o padrão) ou por descarte (policer). |
| `rate-limit upload shaper` ou `policer` | O mesmo para o upload. Policer, se omitido. |

A diferença entre fila e descarte está em [PPPoE: fila ou descarte (shaper e policer)](/s/wiki/doc/pppoe-fila-ou-descarte-shaper-e-policer-z3ga1tydGN).

# IPv6

| Declaração | O que faz |
|------------|-----------|
| `ipv6 prefix-pool <prefixo>` | Liga o IPv6 nas sessões. Cada sessão recebe um /64 deste prefixo como WAN, anunciado por RA (SLAAC: o CPE monta o próprio endereço). De /16 a /64. Até 16. |
| `ipv6 delegated-pool <prefixo> length <n>` | Um prefixo `/n` deste para cada sessão, delegado por DHCPv6 (prefix delegation) para a LAN do cliente. Até 16. |
| `ipv6 dns <endereço>` | Um resolvedor IPv6 entregue ao CPE, no RA e no DHCPv6. Até 2. |
| `ipv6 enable` | Liga o IPv6 sem pool: os prefixos vêm só do RADIUS. |

Como as sessões usam esses prefixos está em [PPPoE: IPv6 nas sessões](/s/wiki/doc/pppoe-ipv6-nas-sessoes-xKyjucrKZw).

# Desfazer

* `no <declaração>` desfaz cada uma.
* `no pppoe`, no topo do modo de configuração, remove o bloco inteiro e desliga o plano de controle PPPoE no `commit`.

# O RADIUS mudou de lugar

O RADIUS não fica mais dentro do `pppoe`: está em `aaa` > `radius`. Digitar `radius ...` dentro do `pppoe` é recusado, e a caixa diz o lugar novo.

Uma caixa que veio da 0.154.0 com `radius server ...` no bloco `pppoe` não precisa de nada. Ao carregar a configuração salva, cada uma dessas linhas vira a equivalente em `aaa` > `radius`, com o mesmo segredo e na mesma ordem (o primeiro servidor recebe `priority 1`). A caixa avisa linha por linha e regrava o arquivo.

# Ver também

* [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O) — a visão geral
* [PPPoE: servidores RADIUS (aaa > radius)](/s/wiki/doc/pppoe-servidores-radius-aaa-radius-dxJW14La8r) — quem autentica as sessões
* [PPPoE: o que o commit recusa](/s/wiki/doc/pppoe-o-que-o-commit-recusa-bai7HUtjjz) — o que a caixa não aceita neste bloco
