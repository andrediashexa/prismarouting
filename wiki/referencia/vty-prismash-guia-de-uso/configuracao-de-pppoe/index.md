# Configuração de PPPoE

Esta página é a referência do bloco `pppoe` e do bloco `aaa` > `radius`: a caixa termina as sessões PPPoE dos assinantes, autentica cada um no seu RADIUS, limita a banda de cada sessão e traduz o tráfego deles pelo CGNAT, como faz com um assinante atrás de uma interface `inside`. Ela diz o que cada declaração faz, o que a caixa recusa e como ler as sessões. Para pôr a caixa no ar como BNG pela primeira vez, na ordem, veja [Pôr assinantes PPPoE no ar, passo a passo](/s/wiki/doc/por-assinantes-pppoe-no-ar-passo-a-passo-Y43rTeDSXs).

```
prisma> configure
prisma# [edit] aaa
prisma# [edit aaa] radius
prisma# [edit aaa / radius] server 192.0.2.10 secret <segredo> priority 1
prisma# [edit aaa / radius] server 192.0.2.11 secret <segredo> priority 2
prisma# [edit aaa / radius] exit
prisma# [edit aaa] exit
prisma# [edit] pppoe
prisma# [edit pppoe] interface enp2s0
prisma# [edit pppoe] gateway 100.64.0.1
prisma# [edit pppoe] address-pool 100.64.0.10-100.64.3.250
prisma# [edit pppoe] dns 8.8.8.8
prisma# [edit pppoe] exit
prisma# [edit] commit
```

O `commit` gera a configuração do plano de controle PPPoE a partir da candidata e o põe no ar. Como todo o resto, a mudança entra no `rollback`, no `commit confirmed` e na trilha de auditoria. Os arquivos que o plano de controle lê são gerados pela caixa e reescritos a cada commit; não se editam à mão.


:::warning
Toda mudança no bloco `pppoe` reinicia o plano de controle PPPoE: **todas as sessões caem** e os CPEs discam de novo. O encaminhamento dos outros assinantes, o roteamento e a VTY não são afetados. Uma mudança só no `aaa` > `radius` (um servidor a mais, outro modo, outro tempo) **não derruba ninguém**: o plano de controle relê a configuração do RADIUS com as sessões de pé. As exceções são o primeiro servidor (o PPPoE passa de usuários locais para RADIUS) e o `dynamic-authorization`, que reiniciam.

:::

## Declarações

| Declaração | O que faz |
|------------|-----------|
| `interface <nome>` | uma interface de acesso: a placa, ou uma sub-interface dela com **uma** tag VLAN (`vlan <id>` no bloco da sub-interface). Pode haver várias, todas da mesma placa |
| `gateway <endereço>` | o endereço da caixa em cada sessão (o endereço local do IPCP). Obrigatório |
| `address-pool <prefixo>` ou `<primeiro>-<último>` | endereços para quem o RADIUS não manda `Framed-IP-Address`. Até 16 |
| `dns <endereço>` | um resolvedor entregue ao CPE. Até 2 |
| `authentication pap chap mschap-v2` | os métodos oferecidos; os três se omitido |
| `session-limit <n>` | no máximo tantas sessões; 16.000 se omitido. Cada sessão é uma interface no dataplane, e o segmento de estatísticas é dimensionado para esse número no boot, a partir da configuração salva. O `commit` recusa mais de 100.000 (o máximo medido) e mais do que a RAM da caixa deixa o segmento comportar; até o próximo reboot, a caixa aceita só o que o segmento em uso comporta, e o `show pppoe summary` diz isso |
| `mtu <576-1500>` | MTU e MRU do PPP; 1492 se omitido |
| `tcp-mss <536-1460>` | limita o MSS do TCP em cada sessão; no IPv6 da sessão, 20 bytes abaixo |
| `rate-limit default <download>/<upload>` | o limite de banda de uma sessão para a qual o RADIUS não mandou nenhum, em kbit/s ou com K, M ou G (`20M/10M`); sem ele, essa sessão não tem limite |
| `rate-limit download shaper` ou `policer` | como o limite de download é aplicado: por uma fila (shaper, o padrão) ou por descarte (policer). Veja [Fila ou descarte](#fila-ou-descarte-shaper-e-policer) |
| `rate-limit upload shaper` ou `policer` | o mesmo para o upload; policer se omitido |
| `ac-name <nome>` | o nome do concentrador no PADO; `prisma-routing` se omitido |
| `local-user <nome> password <senha>` | um usuário local, para laboratório sem RADIUS |
| `ipv6 prefix-pool <prefixo>` | liga o IPv6 nas sessões; cada sessão recebe um /64 deste prefixo como WAN, anunciado por RA (SLAAC). De /16 a /64. Até 16 |
| `ipv6 delegated-pool <prefixo> length <n>` | um prefixo `/n` deste para cada sessão, delegado por DHCPv6 (prefix delegation) para a LAN do cliente. Até 16 |
| `ipv6 dns <endereço>` | um resolvedor IPv6 entregue ao CPE, no RA e no DHCPv6. Até 2 |
| `ipv6 enable` | liga o IPv6 sem pool: os prefixos vêm só do RADIUS |

`no <declaração>` desfaz cada uma; `no pppoe`, no topo do modo de configuração, remove o bloco inteiro e desliga o plano de controle PPPoE no `commit`.

O RADIUS não fica mais dentro do `pppoe`: está no `aaa` > `radius`, abaixo. Digitar `radius ...` dentro do `pppoe` é recusado com o lugar novo. Uma caixa que veio da 0.154.0 com `radius server ...` no bloco `pppoe` não precisa de nada: ao carregar a configuração salva, cada uma dessas linhas vira a equivalente no `aaa` > `radius`, com o mesmo segredo, na mesma ordem (o primeiro servidor recebe `priority 1`), e a caixa avisa linha por linha e regrava o arquivo.

## RADIUS: `aaa` > `radius`

| Declaração | O que faz |
|------------|-----------|
| `server <endereço> secret <segredo> [auth-port <n>] [acct-port <n>] [role auth\|acct\|both] [priority <1-255>]` | um servidor. Portas 1812 e 1813 se omitidas. `role auth` só autentica, `role acct` só recebe contabilização, `both` (o padrão) os dois. `priority`: o menor é tentado primeiro; sem ela, o servidor vai depois do último. Até 8 |
| `mode failover` ou `mode round-robin` | como os servidores são usados; `failover` se omitido |
| `timeout <1-60>` | segundos que um pedido espera resposta; 3 se omitido |
| `retries <0-10>` | reenvios ao mesmo servidor antes de passar ao próximo; 1 se omitido |
| `dead-time <1-3600>` | segundos que um servidor que não respondeu fica de fora; 30 se omitido |
| `nas-identifier <nome>` | o NAS-Identifier enviado; `prisma-routing` se omitido |
| `interim-interval <segundos>` | atualizações intermediárias de contabilização: 0 (nenhuma) ou 60 a 86400; 300 se omitido |
| `dynamic-authorization listen <endereço> [port <n>]` | onde a caixa recebe Disconnect e CoA (RFC 5176); porta 3799 se omitida |
| `dynamic-authorization client <endereço> secret <segredo>` | um servidor que pode mandar Disconnect e CoA, com o segredo dele. Até 16 |
| `rate-profile <nome> down <taxa> up <taxa>` | as taxas que um `sub-qos-policy` do `Cisco-AVPair` com esse nome quer dizer (abaixo). Até 64 |

`**failover**`: todo pedido vai ao servidor de menor `priority`. Se ele não responde em `timeout` segundos, `retries` vezes, o pedido vai ao seguinte, e o que não respondeu fica de fora por `dead-time` segundos: o próximo assinante já vai direto ao seguinte. Com os padrões, um servidor morto custa 6 segundos a **um** assinante e nenhum aos outros. Passado o `dead-time`, ele volta a ser o primeiro. Dois servidores com a mesma `priority` dividem a carga entre si.

`**round-robin**`: cada pedido vai ao próximo servidor ativo, em rodízio. Os Accounting-Start também se revezam; os Interim e o Stop de uma sessão vão sempre ao servidor que recebeu o Start dela.

A contabilização segue a mesma escolha, entre os servidores que recebem contabilização; os Interim e o Stop de uma sessão vão ao servidor que recebeu o Start dela, enquanto ele responder. Sem nenhum servidor de contabilização (todos `role auth`), a contabilização fica desligada, e o `show pppoe summary` diz isso.

Uma sessão nunca é derrubada porque a contabilização ficou sem resposta.

```
prisma# [edit aaa / radius] server 192.0.2.10 secret <segredo> priority 1
prisma# [edit aaa / radius] server 192.0.2.11 secret <segredo> priority 2
prisma# [edit aaa / radius] server 192.0.2.20 secret <segredo> role acct priority 3
prisma# [edit aaa / radius] dynamic-authorization listen 10.0.0.1
prisma# [edit aaa / radius] dynamic-authorization client 192.0.2.10 secret <segredo>
```

O PPPoE tem duas páginas próprias:

| Página | O que traz |
|--------|------------|
| [PPPoE: limite de banda, IPv6 e CoA](/s/wiki/doc/pppoe-limite-de-banda-ipv6-e-coa-zX7ZqjkcEa) | plano de banda, IPv6, Disconnect e CoA |
| [PPPoE: sessões, histórico e registro](/s/wiki/doc/pppoe-sessoes-historico-e-registro-CGJk9noa0f) | as sessões, o histórico e `show log` |

## O que o commit recusa

| Situação | Por quê |
|----------|---------|
| sem `interface`, sem `gateway` | o plano de controle não teria onde atender nem que endereço usar |
| sem servidor em `aaa` > `radius` e sem `local-user` | ninguém para autenticar |
| sem `address-pool` e sem RADIUS | ninguém para dar endereço |
| `ipv6` sem `ipv6 prefix-pool` e sem RADIUS | nenhuma sessão teria prefixo de WAN, e sem ele o CPE não pede o delegado |
| dois pools IPv6 que se sobrepõem | o mesmo prefixo iria para dois assinantes |
| servidores em `aaa` > `radius`, nenhum que autentique (todos `role acct`) | ninguém para autenticar |
| `dynamic-authorization listen` sem `client`, ou `client` sem `listen` | ninguém poderia assinar um pedido, ou não haveria onde recebê-lo |
| interfaces de acesso em duas placas | o PPPoE do dataplane responde de um MAC só |
| uma sub-interface com duas tags (QinQ) | o PPPoE do dataplane lê uma tag só |
| uma sub-interface sem `vlan <id>` no bloco dela | não haveria tag para atender |
| duas interfaces de acesso com a mesma VLAN | as duas seriam a mesma porta |
| uma interface que o dataplane não tem | nada para atender nela |
| um `address-pool` com qualquer parte fora do `prefix-inside` de todo pool do CGNAT (e fora de todo `deny` de um `prefix-list-inside`), ou uma mudança no CGNAT que o deixe assim | esses assinantes conectariam e teriam todo o tráfego descartado |
| `dynamic-authorization listen` num endereço que a caixa não tem, ou numa interface de uma VRF que não é a da gerência | o receptor não abriria, e Disconnect e CoA ficariam sem resposta sem nada na tela |
| um segredo com espaço, vírgula, aspas ou `#` (recusado já na hora em que se digita) | quebraria a configuração gerada |

## Os segredos do RADIUS

O segredo de cada servidor e de cada `client` fica na configuração salva, para que um `rollback` consiga restaurá-lo, e **nunca aparece numa tela**: `show running-config`, `show configuration` e `show configuration compare` mostram `<set, not shown>`. Num `compare`, trocar o segredo aparece como uma linha removida e uma acrescentada, nenhuma das duas com o valor. A senha de um `local-user` é tratada do mesmo jeito.

## Como conferir

```
prisma> show pppoe summary
prisma> show pppoe sessions
```

O resumo deve dizer `running` e contar as sessões ativas; cada assinante que discou aparece em `show pppoe sessions` com o endereço que recebeu. No seu RADIUS, cada sessão deixa um Accounting-Start, as atualizações intermediárias com os bytes da sessão e, ao cair, um Accounting-Stop.


:::info
QinQ e alta disponibilidade das sessões ainda não existem. Uma sessão é sempre IPv4 com IPv6 opcional: só IPv6 não existe. O shaper tem uma fila por sessão, não uma por conexão: um UDP acima do plano faz o resto do tráfego do próprio assinante esperar.

:::

## Ver também

* [Pôr assinantes PPPoE no ar, passo a passo](/s/wiki/doc/por-assinantes-pppoe-no-ar-passo-a-passo-Y43rTeDSXs) — a primeira vez, na ordem, da porta de acesso ao primeiro assinante
* [Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ) — o pool que traduz as sessões
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — o `prefix-inside` que cobre os endereços das sessões
* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — a sub-interface com a VLAN de acesso
* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — como aplicar o que foi configurado aqui
