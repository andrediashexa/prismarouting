# show log: o que aconteceu na caixa

Esta página mostra como ler o histórico de eventos da caixa com `show log`. Use quando quiser saber quem mudou o quê, por que algo reiniciou ou quando uma porta ou sessão caiu. Ela faz parte de [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4).


:::info
**Em poucas palavras:** `show log` é um registro só, da caixa inteira, escrito por quem age (a VTY, a API, o host). Sem opções, mostra os últimos 50 eventos, o mais novo por último. Filtre por tempo (`since`, `last`), gravidade (`severity`), origem (`source`) e tipo (`kind`).

:::

# O que é o registro

* É escrito por quem age (a VTY, a API, o host), e nunca copiado do journal do sistema.
* Por isso as linhas de rotina que enchem o journal (`door: uid 1000: hostname -> 0` a cada 2 s, o timer do `commit confirmed` que não tem nada a fazer) não aparecem aqui.
* Fica em `/var/log/prisma-routing/events.log`, no volume de registros. Sobrevive a reboot e a atualização.
* Tem tamanho limitado: dois arquivos de 256 KiB, e o mais antigo sai.

# Exemplos

```
prisma> show log
prisma> show log last 20
prisma> show log since 2h
prisma> show log since 2026-10-05
prisma> show log severity warning
prisma> show log source dataplane
prisma> show log since 1d source vty | match rollback
prisma> show log kind bgp
prisma> show log kind link since 1h
```

* `show log` traz os últimos 50.
* `last 20` traz os últimos 20; `since 2h`, tudo das últimas duas horas.
* `severity warning` mostra os avisos e o que for mais grave.
* `source dataplane` mostra só o que o dataplane viu.
* `since 1d source vty | match rollback` acha os rollbacks feitos pela VTY no último dia.
* `kind bgp` e `kind link` mostram só aquele tipo de evento.

# As opções

| Opção | Valores | O que faz |
|-------|---------|-----------|
| `last <n>` | um número | Os últimos n eventos. Sem `last` nem `since`, os últimos 50 |
| `since <tempo>` | `30m`, `1h`, `2d`, `1w` ou uma data ISO (`2026-10-05`, `2026-10-05T14:00`) | Os eventos desde então. Data sem fuso usa o fuso da caixa |
| `severity <nível>` | `error`, `warning`, `notice` ou `info` | Aquele nível e os mais graves |
| `source <origem>` | `vty`, `api`, `host`, `dataplane` ou `routing` | Quem viu o evento |
| `kind <tipo>` | ver a tabela abaixo | O que o evento é |

`source` e `severity` escolhem eventos inteiros.

## Os tipos (`kind`)

| Grupo | Tipos |
|-------|-------|
| Configuração e sistema | `commit`, `rollback`, `confirm`, `confirm-expired`, `asked`, `start`, `boot`, `upgraded` |
| O que a caixa vê acontecer (desde a 0.152.0) | `link`, `transceiver`, `bgp`, `bfd`, `pool`, `collector`, `login`, `settings`, `gave-up` |
| Com PPPoE | `exit` (o plano de controle PPPoE parou, com o motivo), `radius` (um servidor RADIUS fora, e de volta), `trail` (a cabeça da trilha de sessões PPPoE, mandada para fora da caixa) |

Outras páginas citam também `show log kind dhcp`, `show log kind pppoe-client` e `show log kind flowspec`.

## Eventos longos

Um evento mais largo que o console dobra, com a continuação recuada, como toda linha que a VTY imprime. A primeira linha leva a hora, o nível, a origem e o começo da frase, e é por ela que o `| match` acha o evento.

# Roteiro das páginas

| Página | O que ela responde |
|--------|--------------------|
| [show log: ações e reinícios](/s/wiki/doc/show-log-acoes-e-reinicios-S0vIoeUlUR) | Commits, rollbacks, atualizações e reinícios, e como a caixa registra a causa de cada partida |
| [show log: o que a caixa vê acontecer](/s/wiki/doc/show-log-o-que-a-caixa-ve-acontecer-bHj6bnlEBo) | Enlaces, módulos, sessões BGP e BFD, pools, coletores, logins e o que já estava errado no boot |
| [show log: ao vivo e no syslog](/s/wiki/doc/show-log-ao-vivo-e-no-syslog-o759BtYbA5) | Como acompanhar com `monitor log` e mandar o registro para um syslog |

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a página que reúne este assunto
