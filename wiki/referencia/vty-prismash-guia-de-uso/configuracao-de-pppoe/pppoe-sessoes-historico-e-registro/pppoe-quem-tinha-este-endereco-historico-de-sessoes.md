# PPPoE: quem tinha este endereço (histórico de sessões)

Esta página responde a pergunta de um pedido judicial ou de abuso: **qual assinante** usava um endereço num instante do passado. É para quem atende esses pedidos ou investiga um incidente.


:::info
**Em poucas palavras:** o registro do CGNAT diz qual endereço interno estava atrás de um IP público e uma porta. O histórico de sessões PPPoE diz qual assinante tinha esse endereço interno naquela hora. Os dois juntos fecham a resposta.

:::

# Por que existe um histórico

Com PPPoE, o endereço interno do assinante é entregue na hora da discagem, por ordem de chegada. Amanhã o mesmo endereço pode ser de outra pessoa. Por isso a caixa guarda o próprio histórico de sessões:

* ele é escrito pelo plano de controle no início e no fim de cada sessão, responda ou não algum servidor RADIUS;
* fica em `/var/log/prisma-routing/pppoe-sessions.log`, ao lado da trilha de configuração;
* só cresce, e cada linha vai ao disco antes de a sessão seguir;
* cada linha carrega um **hash encadeado** na anterior: uma impressão digital que depende da linha de antes, de modo que editar qualquer linha quebra a cadeia dali em diante;
* numa sessão com IPv6, a linha de início traz o prefixo da WAN, e o prefixo delegado entra numa linha própria na hora em que é delegado, repetida no fim da sessão.

# Um exemplo

```
prisma> show pppoe history address 100.64.0.11 at 2026-10-13T02:51:00Z
maria.souza held 100.64.0.11
  from 2026-10-13T02:49:02.789Z  to still held
  session 7f3a0c1e00000005  mac 02:aa:00:00:00:05  on enp2s0.100
```

Às 02:51 UTC o endereço `100.64.0.11` era da `maria.souza`, numa sessão que começou às 02:49 e ainda está de pé, pela `enp2s0.100`.

# Os comandos

| Comando | O que mostra |
|---------|--------------|
| `show pppoe history address <A.B.C.D> at <hora>` | A sessão que tinha aquele endereço interno naquele instante: o usuário, de quando a quando, o id da sessão, o MAC e a interface de acesso. |
| `show pppoe history address <endereço IPv6> at <hora>` | A sessão cujo prefixo de WAN contém aquele endereço, ou cujo prefixo delegado o continha naquele instante. O delegado conta a partir da hora em que foi delegado, não do início da sessão. |
| `show pppoe history user <nome>` | As sessões de um usuário. |
| `show pppoe history session <id>` | Uma sessão, pelo id. |
| `show pppoe history since <hora>` | As sessões que estiveram de pé daquela hora em diante. |
| `show pppoe history last <n>` | Só as últimas `n` sessões. Também depois de um filtro (`user`, `address`, `since`). |
| `show pppoe history verify` | Confere a cadeia de hashes e diz a primeira linha que não confere. |
| `show cgnat translation <público> <porta> at <hora>` | Num pool determinístico, as duas etapas de uma vez: o endereço interno pela fórmula e a sessão que o tinha naquele instante. |

**Como escrever a hora.** É a mesma do `show log`: um horário ISO com `Z` (o do log de blocos, copiado como está), sem fuso (o da caixa), ou `30m`, `2d` para trás. As horas que o histórico mostra são sempre UTC, como as do log de blocos.

# Num pool dinâmico

Num pool **dinâmico**, o bloco de portas pertence a quem o tem agora: o `show cgnat translation` responde só pelo agora e recusa o `at`. Para um instante passado, faça em dois passos:


1. No log de blocos, ache a linha `BLOCK-ALLOC` cuja faixa contém a porta. Ela dá o endereço interno e a hora.
2. Rode `show pppoe history address <endereço> at <hora>`. Ele dá o assinante.

# Linhas que não foram escritas

O `show pppoe summary` tem a linha `session trail`: quantas linhas foram escritas e, em maiúsculas, quantas **não** puderam ser (volume cheio, por exemplo). Cada uma é uma sessão pela qual a caixa não consegue responder.

# Provar que o histórico é o original


:::warning
Uma cadeia que confere prova que o arquivo não foi editado, **não que é o mesmo arquivo**. Por isso a caixa manda a cabeça da cadeia (o número `seq` e o `sha256` da última linha) para fora dela. Sem um coletor de syslog configurado, essa cópia não sai da caixa.

:::

A caixa grava um evento `trail` com o `seq` e o `sha256`:

* de hora em hora, enquanto o histórico cresce;
* quando o vigia de eventos começa;
* com a última linha de cada mês, quando o arquivo é virado.

O registro de eventos vai para os coletores de syslog configurados em `system` > `logging` e para o `WatchEvents` da API.

Para conferir:


1. Rode `show pppoe history verify` e anote o `head seq` e o `sha256`.
2. Compare com o último evento `trail` que o coletor recebeu. `show log kind trail` mostra a cópia da própria caixa.

**Guarda.** A caixa nunca apaga o histórico. Uma vez por mês o arquivo vira `pppoe-sessions.log.<AAAA-MM>`, e os meses além do prazo de guarda podem ser arquivados ou removidos por você.

# Ver também

* [PPPoE: sessões, histórico e registro](/s/wiki/doc/pppoe-sessoes-historico-e-registro-CGJk9noa0f) — a página que reúne este assunto
* [Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ) — o log de blocos e a fórmula do determinístico
