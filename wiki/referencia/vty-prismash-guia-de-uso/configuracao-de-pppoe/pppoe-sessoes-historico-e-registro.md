# PPPoE: sessões, histórico e registro

As sessões, o histórico de quem tinha cada endereço, onde a caixa aceita PPPoE e o registro. Esta página faz parte de [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O).

## Sessões

| Comando | O que mostra ou faz |
|---------|---------------------|
| `show pppoe sessions` | uma linha por sessão: o id, o usuário, o endereço, o limite (download/upload, `-` sem limite) e há quanto tempo está de pé; uma sessão ainda autenticando diz `start` no lugar do tempo. Uma sessão com IPv6 tem embaixo uma linha `ipv6` com o prefixo da WAN e uma `delegated` com o prefixo delegado |
| `show pppoe session <id>` | uma sessão inteira: os prefixos IPv6, o MAC do CPE, o tráfego e o limite. Para cada sentido limitado por policer, quantos pacotes ele deixou passar e quantos descartou. Para cada sentido com shaper, o que está na fila agora, quantos pacotes passaram direto e quantos esperaram, quanto esperaram (média e máximo) e o que foi descartado: fila cheia, CoDel, ou buffers da caixa |
| `show pppoe summary` | se o plano de controle PPPoE está rodando, quantas sessões estão ativas, começando e terminando, cada servidor RADIUS (com `failed` se o plano de controle o deu como fora) e o resumo da configuração |
| `clear pppoe session <id>` | encerra uma sessão; o id é o da primeira coluna de `show pppoe sessions`, o mesmo `Acct-Session-Id` que o RADIUS recebeu |
| `clear pppoe session user <nome>` | encerra as sessões de um usuário |
| `clear pppoe session address <A.B.C.D>` | encerra a sessão que tem aquele endereço interno, achada em `show pppoe sessions` |
| `clear pppoe session all` | encerra todas       |

Uma sessão encerrada manda PADT ao CPE e Accounting-Stop ao RADIUS; o CPE disca de novo. As interfaces que o dataplane cria para as sessões nunca entram na configuração: são assinantes discando, não algo que alguém configurou.

Tudo isso também está na API de gerência (gRPC), com campos tipados: as sessões, uma sessão com seus policers, o resumo com os contadores do histórico e das recusas, o histórico e a verificação da cadeia, e o `clear` por id, usuário, endereço ou todas. Os blocos `pppoe` e `aaa` são lidos e escritos como campos pelo `GetConfig` e pelo `SetConfig`; os segredos nunca voltam numa leitura.

## Quem tinha o endereço: o histórico de sessões

Com PPPoE, o endereço interno do assinante é entregue na hora da discagem, por ordem de chegada. O registro do CGNAT (o log de blocos, ou a fórmula) diz qual **endereço interno** estava atrás de um IP público e de uma porta; para saber **qual assinante** tinha esse endereço naquele instante, a caixa guarda o próprio histórico de sessões. Ele é escrito pelo plano de controle no início e no fim de cada sessão, responda ou não algum servidor RADIUS, em `/var/log/prisma-routing/pppoe-sessions.log`, ao lado da trilha de configuração: só cresce, cada linha vai ao disco antes de a sessão seguir, e cada uma carrega um hash encadeado na anterior. Numa sessão com IPv6, a linha de início traz o prefixo da WAN, e o prefixo delegado entra numa linha própria na hora em que é delegado, repetida no fim da sessão.

| Comando | O que mostra |
|---------|--------------|
| `show pppoe history address <A.B.C.D> at <hora>` | a sessão que tinha aquele endereço interno naquele instante: o usuário, de quando a quando, o id da sessão, o MAC e a interface de acesso |
| `show pppoe history address <endereço IPv6> at <hora>` | a sessão cujo prefixo de WAN contém aquele endereço, ou cujo prefixo delegado o continha naquele instante: o delegado conta a partir da hora em que foi delegado, não do início da sessão |
| `show pppoe history user <nome>` | as sessões de um usuário |
| `show pppoe history session <id>` | uma sessão, pelo id |
| `show pppoe history since <hora>` | as sessões que estiveram de pé daquela hora em diante |
| `show pppoe history last <n>` | só as últimas `n` sessões; também depois de um filtro (`user`, `address`, `since`) |
| `show pppoe history verify` | confere a cadeia de hashes e diz a primeira linha que não confere |
| `show cgnat translation <público> <porta> at <hora>` | num pool determinístico, as duas etapas de uma vez: o endereço interno pela fórmula e a sessão que o tinha naquele instante |

A hora é a do `show log`: um horário ISO com `Z` (o do log de blocos, copiado como está), sem fuso (o da caixa), ou `30m`, `2d` para trás. As horas que o histórico mostra são sempre UTC, como as do log de blocos.

```
prisma> show pppoe history address 100.64.0.11 at 2026-10-13T02:51:00Z
maria.souza held 100.64.0.11
  from 2026-10-13T02:49:02.789Z  to still held
  session 7f3a0c1e00000005  mac 02:aa:00:00:00:05  on enp2s0.100
```

Num pool **dinâmico**, o bloco pertence a quem o tem agora: o `show cgnat translation` responde só pelo agora e recusa o `at`. Para um instante passado, a linha `BLOCK-ALLOC` do log de blocos cuja faixa contém a porta dá o endereço interno e a hora, e o `show pppoe history address <endereço> at <hora>` dá o assinante.

O `show pppoe summary` tem a linha `session trail`: quantas linhas foram escritas e, em maiúsculas, quantas **não** puderam ser (volume cheio, por exemplo) - cada uma é uma sessão pela qual a caixa não consegue responder.


:::warning
Uma cadeia que confere prova que o arquivo não foi editado, não que é o mesmo arquivo. Por isso a caixa manda a cabeça da cadeia para fora dela: de hora em hora enquanto o histórico cresce, quando o vigia de eventos começa, e a última linha de cada mês quando o arquivo é virado, ela grava um evento `trail` com o `seq` e o `sha256` — e o registro de eventos vai para os coletores de syslog configurados em `system` > `logging` e para o `WatchEvents` da API. Para conferir, compare o `head seq` e o `sha256` do `show pppoe history verify` com o último evento `trail` que o coletor recebeu (`show log kind trail` mostra a cópia da própria caixa). Sem um coletor de syslog configurado, essa cópia não sai da caixa. A caixa nunca apaga o histórico: uma vez por mês o arquivo vira `pppoe-sessions.log.<AAAA-MM>`, e os meses além do prazo de guarda podem ser arquivados ou removidos por você.

:::

## Onde a caixa aceita PPPoE

**Só nas interfaces de acesso.** Um PADI, ou qualquer quadro PPPoE, que chega por uma interface que não está no bloco `pppoe` — o uplink, uma porta `inside` do CGNAT — é descartado no dataplane e contado; ninguém responde. Antes disso, um CPE do lado errado da caixa recebia PADO e podia abrir sessão.

**Um MAC pertence à porta onde está a sessão dele.** Se o mesmo MAC aparece em duas interfaces de acesso (um CPE clonado, ou dois OLTs com o mesmo endereço), a caixa **mantém a sessão que já existe** e recusa, contando, a descoberta e o controle desse MAC vindos da outra porta enquanto a sessão estiver viva. Assim que o assinante desliga ali (o PADT dele), ou 60 s depois do último sinal de vida da sessão (o mesmo tempo em que o plano de controle a daria como morta), a outra porta pode discar. Sem isso, as duas sessões existiam juntas e cada quadro de controle ia para a porta que tinha falado por último: um assinante recebia o controle da sessão do outro.

```
prisma> show pppoe summary
```

O que foi recusado está no `show bpa pppoe-access` do dataplane, em duas linhas — `discovery` e `session` — com quantos quadros passaram, quantos chegaram por uma interface que não é de acesso (`not-access`) e quantos traziam um MAC que pertence a outra porta (`held`).


:::info
Dois assinantes **diferentes** com o mesmo MAC em duas portas não são atendidos ao mesmo tempo: o dataplane identifica a sessão pelo MAC e pelo número da sessão, sem a porta. O primeiro fica; o segundo espera.

:::

## O registro: `show log`

Cada partida e cada parada do plano de controle PPPoE entra no registro da caixa com o motivo, e cada servidor RADIUS que o plano de controle dá como fora, e de volta:

```
prisma> show log kind start
prisma> show log kind exit
prisma> show log kind radius
```

| Evento | Exemplo |
|--------|---------|
| partida pedida por um commit | `the PPPoE control plane (prisma-bng) started again: PPPoE's configuration committed by ana` |
| saída por falha, com o código ou o sinal | `the PPPoE control plane (prisma-bng) exited with code 1: accel-pppd was killed by signal 9 (KILL)` |
| a partida que veio depois dela, sem ninguém pedir | `the PPPoE control plane (prisma-bng) started again, by its restart policy, after it exited: ...` |
| parada pedida (commit, atualização, `no pppoe`) | `the PPPoE control plane (prisma-bng) stopped: stopped (SIGTERM): ...` |
| reinício numa atualização que regrava os arquivos | `... started again: PPPoE's files from an older release (format 6) written again in format 7` |
| servidor RADIUS fora, e de volta | `RADIUS server 192.0.2.10 failed: it did not answer, ...` / `RADIUS server 192.0.2.10 is active again: ...` |

Uma partida em nível `warning` é uma que ninguém pediu: é ela que vale investigar.

# Ver também

* [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O) — a página que reúne este assunto
