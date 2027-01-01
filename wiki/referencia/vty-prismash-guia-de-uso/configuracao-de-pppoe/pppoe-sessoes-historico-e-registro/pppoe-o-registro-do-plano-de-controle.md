# PPPoE: o registro do plano de controle

Esta página mostra como ler, no `show log`, quando o plano de controle PPPoE partiu, parou ou perdeu um servidor RADIUS. Use quando as sessões caíram todas de uma vez e você quer saber por quê.


:::info
**Em poucas palavras:** cada partida e parada entra no registro com o motivo. Uma partida em nível `warning` é uma que ninguém pediu: é ela que vale investigar.

:::

# Os comandos

```
prisma> show log kind start
prisma> show log kind exit
prisma> show log kind radius
```

| Comando | O que mostra |
|---------|--------------|
| `show log kind start` | As partidas do plano de controle PPPoE, com o motivo. |
| `show log kind exit` | As saídas e paradas, com o código, o sinal ou quem pediu. |
| `show log kind radius` | Cada servidor RADIUS que o plano de controle deu como fora, e a volta dele. |

# Como ler cada evento

| Evento | Exemplo |
|--------|---------|
| Partida pedida por um commit | `the PPPoE control plane (prisma-bng) started again: PPPoE's configuration committed by ana` |
| Saída por falha, com o código ou o sinal | `the PPPoE control plane (prisma-bng) exited with code 1: accel-pppd was killed by signal 9 (KILL)` |
| A partida que veio depois dela, sem ninguém pedir | `the PPPoE control plane (prisma-bng) started again, by its restart policy, after it exited: ...` |
| Parada pedida (commit, atualização, `no pppoe`) | `the PPPoE control plane (prisma-bng) stopped: stopped (SIGTERM): ...` |
| Reinício numa atualização que regrava os arquivos | `... started again: PPPoE's files from an older release (format 6) written again in format 7` |
| Servidor RADIUS fora, e de volta | `RADIUS server 192.0.2.10 failed: it did not answer, ...` / `RADIUS server 192.0.2.10 is active again: ...` |


:::warning
Uma partida em nível `warning` é uma que ninguém pediu. Comece a investigação por ela.

:::

# Ver também

* [PPPoE: sessões, histórico e registro](/s/wiki/doc/pppoe-sessoes-historico-e-registro-CGJk9noa0f) — a página que reúne este assunto
* [PPPoE: servidores RADIUS (aaa > radius)](/s/wiki/doc/pppoe-servidores-radius-aaa-radius-dxJW14La8r) — como um servidor é dado como fora
