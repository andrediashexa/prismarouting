# Configurar a exportação

Esta página mostra como ligar a exportação dos registros de conexão de um pool BPA, por UDP, TCP ou syslog.


:::info
**Em poucas palavras:** para UDP, diga primeiro **para onde** (`logging udp <coletor> src <origem>`) e depois ligue (`logging enable`). Para TCP, basta `logging tcp <coletor>`. Os dois transportes são independentes.

:::

# Ligar a exportação por UDP

A exportação por UDP precisa saber **para onde** ir antes de ser ligada. São dois comandos, nesta ordem:

```
configure
 nat
  cgnat
   logging udp <coletor> src <origem> [port <n>]   destino do UDP
   logging enable                                  liga a exportação UDP
   exit
  exit
 commit
```

* `src` é o endereço de origem dos pacotes IPFIX e **não é opcional**: sem ele a caixa recusa. Use um endereço que o coletor reconheça como sendo desta caixa, normalmente o de gerência.
* Sem `port`, vale 4739, a porta registrada pelo RFC 7011.

O destino UDP volta em `show running-config`, sobrevive a `save`, a `rollback` e ao boot, e é reaplicado na ordem certa: o destino antes do estado.

# Os demais comandos

Todos ficam dentro de `nat` > `cgnat`:

| Comando | O que faz |
|---------|-----------|
| `logging tcp <coletor> [port <n>]` | exportação por TCP |
| `logging tcp disable` | desliga o transporte TCP |
| `logging syslog <coletor> enterprise <n> [port <n>] [facility <0-23>] [severity <0-7>]` | exporta os mesmos eventos como linhas syslog (RFC 5424) |
| `logging syslog disable` | desliga o transporte syslog |
| `logging udp disable` | apaga o destino UDP |
| `logging disable` | desliga a exportação UDP |

O syslog tem detalhes próprios em [Quando o seu coletor só fala syslog](/s/wiki/doc/quando-o-seu-coletor-so-fala-syslog-m9dQvIkgzw).

# Se você ligar a exportação sem dizer para onde

`commit check` recusa antes de aplicar qualquer coisa:

```
error: cgnat logging enable: UDP export has no collector
    nothing would leave this box; add 'logging udp <collector> src <source>'
    beside it under 'nat' / 'cgnat', or export over TCP with 'logging tcp
    <collector>'
    the dataplane refuses the statement, and it would refuse it half way
    through this commit
```

`logging tcp` **não** satisfaz esse requisito: os dois transportes são caminhos independentes, e `logging enable` liga o de UDP.

A recusa vale quando é **esta mudança** que cria o problema. Numa caixa que já está nesse estado (exportação ligada e o destino apagado por baixo dela), a mesma frase sai como `warning:` e o commit passa. Senão, a única configuração que a caixa não conseguiria aplicar seria justamente a que conserta isso.


:::warning
**Em versões até a 0.63.0, a exportação por UDP não funcionava em nenhuma appliance instalada.** Não havia comando na VTY que dissesse para qual coletor enviar, então o dataplane recusava `logging enable`, e o `commit` respondia `commit complete` por cima dessa recusa. Uma operação que acreditava estar guardando registros de retenção legal não estava guardando nada.

Se você opera modo BPA (chamado `dynamic` até a 0.151.0) e ligou a exportação por UDP em versão anterior, trate isso como uma lacuna de retenção no período: os registros daquele intervalo não existem. A exportação por TCP nunca foi afetada.

:::

# Como saber se deu certo

```
show cgnat logging
```

Uma linha `exporter` com endereço prova que existe destino UDP, e o transporte TCP aparece como `connected`. Detalhes em [Conferir a exportação e ver os registros ao vivo](/s/wiki/doc/conferir-a-exportacao-e-ver-os-registros-ao-vivo-v8oU6cPvd8).

# Próximo passo

[Conferir a exportação e ver os registros ao vivo](/s/wiki/doc/conferir-a-exportacao-e-ver-os-registros-ao-vivo-v8oU6cPvd8)
