# Pool: campos de mapeamento

Esta página lista os campos que definem o **mapeamento** de um pool: quem são os assinantes, por quais endereços públicos saem e em que blocos de portas. Mudar qualquer um deles reconstrói o pool.


:::warning
**Todos os campos desta página derrubam as sessões do pool quando mudam**, e a mudança exige `commit remap`. Veja a divisão em [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6).

:::

# Exemplo

```
prisma# [edit nat / cgnat / pool residencial] prefix-inside 100.64.0.0/22
prisma# [edit nat / cgnat / pool residencial] prefix-outside 203.0.113.0/28
prisma# [edit nat / cgnat / pool residencial] block-size 512
prisma# [edit nat / cgnat / pool residencial] policy interleaved
prisma# [edit nat / cgnat / pool residencial] mode deterministic
```

Assinantes de `100.64.0.0/22` saem pelos endereços de `203.0.113.0/28`, em blocos de 512 portas, com vizinhos espalhados por endereços públicos diferentes, e o bloco de cada um calculado pela fórmula.

# Prefixos: quem entra e por onde sai

| Comando | Argumento | O que define |
|---------|-----------|--------------|
| `prefix-inside <prefixo>` | `<A.B.C.D/M\|X:X::X:X/M>` | prefixo interno (os assinantes); pode repetir. IPv6 faz do pool um pool NAT64 ([Pool NAT64](/s/wiki/doc/pool-nat64-assinantes-so-ipv6-17ba8jFwFF)) |
| `prefix-outside <prefixo>` | `<A.B.C.D/M>` | prefixo público; pode repetir |
| `subscriber-length <n>` | `<32-128>` | só NAT64: o tamanho do prefixo IPv6 de **um** assinante — o prefixo delegado, por exemplo `56` |
| `nat64-prefix <prefixo>` | `<X:X::X:X/M>` | só NAT64: onde ficam os destinos IPv4 (RFC 6052); ausente, vale `64:ff9b::/96` |

* Os dois lados são obrigatórios. O `commit` recusa um pool sem `prefix-inside` ou sem `prefix-outside` (ou sem a `prefix-list-inside`/`prefix-list-outside` daquele lado, em [Pool: prefix-list, faixa de portas e reserva](/s/wiki/doc/pool-prefix-list-faixa-de-portas-e-reserva-eAA1Wnl7zp)).
* `prefix-outside` e `bypass` são IPv4. `prefix-inside` é IPv4 ou, num pool NAT64, IPv6 — nunca os dois no mesmo pool.
* Um prefixo com bits de host (`100.64.0.1/10`) é recusado dizendo qual rede ele nomeia (`100.64.0.0/10`).
* Um `/0` é recusado: todo endereço não é pool nem bypass.

Até a 0.148.2, `prefix-inside` e `prefix-outside` se chamavam `inside` e `outside`. Os nomes antigos continuam sendo lidos — de uma configuração salva, de uma revisão de rollback ou digitados —, mas a caixa só escreve os novos, e o `?` só oferece os novos. O papel de uma interface no CGNAT (`interface <nome> inside|outside`) não mudou.

# Blocos e portas

| Comando | Argumento | O que define |
|---------|-----------|--------------|
| `block-size <n>` | `<64-32768>` | portas por bloco, potência de dois; padrão `512`. Um número que não é potência de dois é recusado com as duas potências mais próximas |
| `ports <min> <max>` | `<1-65535> <1-65535>` | faixa de portas utilizável; ausente, vale a faixa do próprio equipamento |
| `reserve <n>` | `<0-65535>` | blocos de **cada** endereço público guardados fora da fórmula, para dar a quem encher o seu; `0` = nenhum. Só em `mode deterministic` |

As conferências de `ports` e a reserva estão explicadas em [Pool: prefix-list, faixa de portas e reserva](/s/wiki/doc/pool-prefix-list-faixa-de-portas-e-reserva-eAA1Wnl7zp).

# Política: vizinhos juntos ou espalhados

| Comando | O que define |
|---------|--------------|
| `policy interleaved` | vizinhos em endereços públicos distintos; é o padrão |
| `policy blocked` | vizinhos no mesmo endereço público |

`interleaved` espalha vizinhos por endereços públicos distintos. Isso dilui o impacto de um bloqueio de reputação em um IP: se um site bloquear um endereço, menos vizinhos caem juntos.

# Modo: determinístico ou BPA

| Comando | O que define |
|---------|--------------|
| `mode deterministic` | por fórmula, sem log de alocação: o assinante se acha pela configuração em vigor. É o padrão. Só o bloco entregue da reserva é registrado |
| `mode bpa` | BPA: blocos alocados sob demanda, cada alocação registrada. É o modo que o Prisma recomenda |


:::warning
**No BPA, o registro é a única prova de quem usou uma porta.** Configure a exportação (`logging` em `cgnat`, veja [Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ)). O `commit` não avisa quando falta; quem diz se a caixa exporta é o `show cgnat logging`.

:::

# VRF

Uma **VRF** é uma tabela de roteamento separada dentro da mesma caixa, como se fossem roteadores diferentes.

| Comando | Argumento | O que define |
|---------|-----------|--------------|
| `vrf <n>` | `<0-4294967295>` | a VRF cujos assinantes este pool atende; ausente = todas |
| `outside-vrf <n>` | `<0-4294967295>` | a VRF por onde o tráfego traduzido sai; ausente = deixa onde estava |

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — a visão geral
* [Pool: timeouts e limites por assinante](/s/wiki/doc/pool-timeouts-e-limites-por-assinante-yg0BZy7VJZ) — a próxima página
