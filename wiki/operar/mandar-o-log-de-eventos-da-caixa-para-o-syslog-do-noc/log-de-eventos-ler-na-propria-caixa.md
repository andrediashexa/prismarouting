# Log de eventos: ler na própria caixa

Esta página mostra como ler o registro de eventos na VTY, com filtros, e como acompanhá-lo ao vivo. Qualquer conta pode ler.

# Ler o que já aconteceu: `show log`

Sem filtro, o comando mostra os últimos 50 eventos, o mais novo por último:

```
prisma> show log
prisma> show log last 20
prisma> show log since 2h
prisma> show log severity warning
prisma> show log source routing
prisma> show log kind bgp since 1d
prisma> show log since 1d source vty | match rollback
```

| Filtro | O que faz |
|--------|-----------|
| `last <n>` | os últimos n eventos |
| `since` | desde quando. Aceita `45s`, `30m`, `1h`, `2d`, `1w` ou uma data ISO (`2026-10-05`, `2026-10-05T14:00`) |
| `severity` | aquele nível e os mais graves |
| `source` | só uma origem (`vty`, `api`, `host`, `dataplane`, `routing`) |
| `kind` | só um tipo de evento (`bgp`, `link`, `login`...) |

Os filtros se combinam. A hora sai no fuso da caixa.

Uma linha mais larga que o console dobra, com a continuação recuada. A primeira linha leva a hora, o nível, a origem e o começo da frase.

# Acompanhar ao vivo: `monitor log`

Use `monitor log`, com os mesmos filtros. Ele segue até você apertar Ctrl-C:

```
prisma> monitor log
prisma> monitor log severity warning
prisma> monitor log kind link last 5
prisma> monitor log source routing seconds 300
```

* `severity`, `source` e `kind` escolhem o que é acompanhado.
* `last` e `since` escolhem o que é mostrado antes. Sem nenhum dos dois, começa agora.
* `seconds <n>` para sozinho depois de n segundos.


:::info
`**show logging**`**, sem o** `**log**`**, é outra coisa:** mostra a configuração de log de cada daemon do FRR.

:::

# Próximo passo

[Log de eventos: mandar para o syslog do NOC](/s/wiki/doc/log-de-eventos-mandar-para-o-syslog-do-noc-U7sEYKlvaj)
