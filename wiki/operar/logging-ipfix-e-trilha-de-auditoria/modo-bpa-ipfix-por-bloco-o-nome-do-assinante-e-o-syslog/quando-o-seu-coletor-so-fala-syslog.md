# Quando o seu coletor só fala syslog

Esta página mostra como exportar os registros de conexão como linhas syslog, para o coletor que não lê IPFIX, e como ler essas linhas.


:::info
**Em poucas palavras:** `logging syslog <coletor> enterprise <n>` exporta os mesmos eventos como linhas RFC 5424, sobre TCP, porta 601 por padrão, com transbordo em disco. O **número de empresa é obrigatório** e é seu. A hora é a mesma do IPFIX, em UTC, com milissegundos.

:::

# Ligar

A maioria dos coletores de provedor lê syslog e mais nada. Os mesmos eventos saem como linhas **RFC 5424**, sem mudar o que é registrado: um registro por alocação e por liberação, nunca por fluxo.

```
nat
 cgnat
  logging syslog 10.0.0.9 enterprise 44444
  exit
 exit
```

* O transporte é TCP, com enquadramento por contagem de octetos (RFC 6587): o tamanho e um espaço antes de cada linha. A porta padrão é 601.
* Se o coletor cair, os bytes vão para um arquivo de transbordo na própria caixa e voltam na reconexão, na ordem, como no IPFIX sobre TCP. Cada transporte tem o arquivo dele.
* Syslog e IPFIX podem ficar ligados ao mesmo tempo: o coletor do provedor lendo syslog e outro lendo IPFIX. `logging syslog disable` desliga só o syslog.

## O número de empresa é seu

**O número de empresa não tem padrão.** A RFC 5424 reserva um nome de dado estruturado sem sufixo `@empresa` para nomes registrados na IANA, e este produto não tem um. Inventar um colocaria, no log de todo operador, um nome que amanhã significa outra coisa para quem o registrar.

Então a caixa **recusa** o comando sem `enterprise <n>`: no prompt, onde dá para resolver, e não em um ano de linhas que o coletor interpretou errado.

## Erros de digitação

| Você digitou | A caixa diz |
|--------------|-------------|
| `logging syslog 10.0.0.9` | `an enterprise number is required`, com o porquê |
| `... enterprise 9 sideways 2` | `not an option of this statement`, listando as que são |
| `... enterprise 9 port 70000` | `port is 0-65535` |
| `... enterprise 9 facility 24` | `facility is 0-23` |

# Como ler uma linha

Uma linha de alocação chega assim:

```
<134>1 2026-09-18T02:40:59.123Z cgnat-sp-01 prisma-cgnat - BLOCK-ALLOC
[cgnat@44444 natEvent="16" subscriber="100.64.0.5" public="200.150.0.16"
portStart="1024" portEnd="1027" pool="0" subscriberId="joao.silva@isp"]
100.64.0.5 -> 200.150.0.16 ports 1024-1027 pool 0
```

(Quebrada aqui em três linhas para caber na página; chega como uma linha só.)

O campo que vem depois de `prisma-cgnat -` diz o que é a linha, e é por ele que se filtra:

| Nome | Evento |
|------|--------|
| `BLOCK-ALLOC` | bloco alocado (`natEvent` 16) |
| `BLOCK-RELEASE` | bloco liberado (`natEvent` 17); a frase no fim diz `released` no lugar da seta |
| `PORTS-EXHAUSTED` | portas esgotadas (`natEvent` 12) |
| `BOOT-MARKER` | o marcador de reinício, com o instante em que esta encarnação do dataplane começou |

* `subscriberId` vem sempre: com o nome da tabela de identidade, ou `unknown` quando a caixa não sabe quem estava no endereço.
* **O horário é o mesmo do registro IPFIX, com a mesma precisão de milissegundo, em UTC.** É isso que permite colocar os dois lado a lado. Um log cujo relógio não pode ser comparado com o outro não corrobora nada, e corroborar é a razão de existir um segundo transporte.

# Como saber se deu certo

`show cgnat logging` mostra a parte do syslog como `connected`, e o coletor recebe linhas `BLOCK-ALLOC` e `BLOCK-RELEASE`. `monitor cgnat logging raw` mostra a linha exatamente como o coletor a recebe.

# Ver também

* [Modo BPA: IPFIX por bloco, o nome do assinante e o syslog](/s/wiki/doc/modo-bpa-ipfix-por-bloco-o-nome-do-assinante-e-o-syslog-EVeuP6FJ4p) — a visão geral
