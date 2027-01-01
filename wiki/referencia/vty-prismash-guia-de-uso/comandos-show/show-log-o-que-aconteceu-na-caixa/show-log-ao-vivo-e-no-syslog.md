# show log: ao vivo e no syslog

Esta página mostra como acompanhar o registro de eventos ao vivo e como mandá-lo para o syslog do NOC. Use durante uma manutenção ou para centralizar os eventos das caixas.


:::info
**Em poucas palavras:** `monitor log` mostra cada evento conforme é escrito, até Ctrl-C, com os mesmos filtros do `show log`. `system` > `logging` manda o registro para até quatro coletores syslog. Isso **não** é a exportação de registros do CGNAT.

:::

# Acompanhar ao vivo: `monitor log`

```
prisma> monitor log
prisma> monitor log severity warning
prisma> monitor log kind bgp last 5
```

* `monitor log` mostra o registro conforme é escrito, uma linha por evento, até Ctrl-C.
* `severity warning` acompanha só os avisos e o que for mais grave.
* `kind bgp last 5` mostra os últimos 5 eventos de BGP e continua acompanhando os novos.

| Opção | O que faz |
|-------|-----------|
| `severity`, `source`, `kind` | Escolhem o que é acompanhado |
| `last`, `since` | Escolhem o que é mostrado antes. Sem nenhum dos dois, começa agora |
| `seconds <n>` | Para sozinho depois desse tempo |

Um evento que chega depois da própria hora aparece quando chega, com a hora dele. Exemplos: a partida do dataplane, que o host registra quando a vê; um login, com a hora do wtmp.

# Mandar para um syslog: `system` > `logging`

O registro vai para até quatro coletores syslog (RFC 5424, UDP ou TCP), cada um com o nível mínimo.

* Quem manda é o próprio vigia, a partir do `events.log`, que serve de fila.
* Um coletor TCP que caiu recebe o que esperou quando volta, sem perder e sem repetir.
* `show system logging` mostra cada destino e se o vigia está conseguindo entregar.

A configuração está em [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m), e o passo a passo em [Mandar o log de eventos da caixa para o syslog do NOC](/s/wiki/doc/mandar-o-log-de-eventos-da-caixa-para-o-syslog-do-noc-N2uzxgzpZX).


:::warning
**Não é a exportação de registros do CGNAT** (`nat` > `cgnat` > `logging`), que é o registro de quem usou qual porta pública, para ordem judicial. São duas configurações e dois fluxos separados, e devem ir para coletores diferentes.

:::

# `show logging` é outra coisa

O `show logging` continua sendo o do FRR: a configuração de log de cada daemon de roteamento. Não mostra o que aconteceu; isso é `show log`.

# Ver também

* [show log: o que aconteceu na caixa](/s/wiki/doc/show-log-o-que-aconteceu-na-caixa-dLmanbe3Kc) — as opções e os tipos de evento
