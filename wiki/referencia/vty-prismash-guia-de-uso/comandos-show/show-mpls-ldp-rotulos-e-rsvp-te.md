# show mpls: LDP, rótulos e RSVP-TE

Esta página mostra como responder "o MPLS está de pé?" sem sair do `prismash`. Use ao subir LDP ou túneis RSVP-TE, ou quando um caminho rotulado não leva tráfego.


:::info
**Em poucas palavras:** quatro telas cobrem o LDP e a tabela de rótulos (`show mpls ldp neighbor`, `binding`, `discovery` e `show mpls table`). `show mpls traffic-eng tunnel` mostra os caminhos RSVP-TE.

:::

O **MPLS** encaminha pacotes por rótulos curtos em vez de olhar o endereço de destino a cada salto. O **LDP** é o protocolo que distribui esses rótulos entre roteadores vizinhos. O **RSVP-TE** monta caminhos rotulados escolhidos de ponta a ponta.

# LDP e a tabela de rótulos

| Comando | Responde |
|---------|----------|
| `show mpls ldp neighbor` | As sessões LDP com outros roteadores e o estado de cada uma. `OPERATIONAL` é a sessão de pé |
| `show mpls ldp binding` | Para cada prefixo, o rótulo que a caixa deu (`local`) e o que o vizinho deu (`remote`). `imp-null` é o pedido de que o salto anterior retire o rótulo, e `in use` diz se o rótulo foi para a tabela que encaminha |
| `show mpls ldp discovery` | Os *hellos*: em quais interfaces o LDP achou um vizinho |
| `show mpls table` | Os rótulos que a caixa encaminha, de que protocolo vieram, para onde vão e quais rótulos empilham na saída |

**Duas respostas diferentes:**

* Uma caixa em que o `ldpd` não responde (não há `mpls ldp` configurado) diz que ele **não responde**. A pergunta a fazer é "o LDP está configurado?".
* `no LDP neighbour` é outra coisa: o LDP está de pé e não há vizinho. A pergunta a fazer é "por que o vizinho não sobe?".

# `show mpls traffic-eng tunnel`: os caminhos RSVP-TE

Lista cada **LSP** (caminho comutado por rótulo) que o serviço RSVP-TE da caixa tem, em um de três papéis:

* **ingress**: a ponta que o abriu;
* **transit**: um meio de caminho;
* **egress**: a outra ponta.

Os túneis são configurados com `mpls traffic-eng` e saem do `commit` já sinalizados.

| Coluna | O que diz |
|--------|-----------|
| `name` | O nome do túnel; só a ponta que o abriu o conhece |
| `role` | `ingress`, `transit` ou `egress` |
| `state` | `up` quando o Resv chegou e o caminho tem rótulos; `down` antes |
| `to`   | O destino do túnel |
| `in`, `out` | O rótulo anunciado a montante e o recebido a jusante. `pop` é o rótulo implícito nulo, em que o salto anterior ao fim retira o rótulo, e `-` é a ponta que não tem aquele lado |
| `next` | O vizinho para onde a Path segue |

**Como ler:**

* Sem nenhum caminho, a caixa diz `no label switched path`.
* A tela vem do estado do próprio serviço. Um túnel que o `commit` aceitou mas ainda não subiu aparece como `down`.
* Um túnel que não aparece é um que o serviço não recebeu.

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a visão geral e o roteiro
