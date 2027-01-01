# Declarações que mudaram de lugar

Algumas declarações mudaram de lugar na hierarquia, para ficarem onde o operador procura por elas. Esta página diz para onde cada uma foi e o que acontece com a forma antiga, digitada ou num arquivo salvo.


:::warning
**A forma de uma linha só do CGNAT (**`**nat cgnat pool ...**`**,** `**cgnat ...**`**) é recusada, digitada ou lida de um arquivo salvo.** Depois de atualizar, rode `save` antes de reiniciar.

:::

# Para onde foi cada uma

| Antes | Agora |
|-------|-------|
| CGNAT numa linha só | os níveis `nat` > `cgnat`, em que se entra (`nat`, `cgnat`, `pool residencial`) |
| rotas estáticas | um bloco embaixo de `router`: `router static`, com `<prefixo> next-hop <próximo-salto>` dentro |
| a placa do dataplane | `system` > `dataplane` |
| o lado do CGNAT de uma interface | no bloco dela: `cgnat inside` ou `cgnat outside` |
| pool NAT64 | `nat` > `nat64`, ao lado de `cgnat` |
| `mode dynamic` | `mode bpa` |
| `radius` dentro de `pppoe` | `aaa` > `radius` |

# O que acontece com a forma antiga

| Forma antiga | Digitada | Num arquivo salvo |
|--------------|----------|-------------------|
| `nat cgnat pool ...`, `cgnat ...` numa linha | recusada | recusada          |
| `dataplane interface` no topo | recusada, dizendo para onde foi | ainda é lida; o próximo `save` a reescreve |
| `route ...` dentro de `router static` | retirada: a única forma é `<prefixo> next-hop ...` | o arquivo é recusado **inteiro** |
| pool NAT64 dentro de `cgnat` | recusado, sem mudança automática | recusado, sem mudança automática |
| `mode dynamic` | recusado, com a palavra nova | lido e regravado com `mode bpa` |
| `radius` dentro de `pppoe` | recusado, dizendo para onde foi | lido e regravado na forma nova |

Duas formas antigas continuam valendo:

* `interface <nome> inside` dentro de `cgnat` ainda é aceito, com uma nota dizendo que vai aparecer no bloco da interface.
* `ip route ...` no topo continua indo para o roteamento.

# Ver também

* [Comandos do modo de configuração](/s/wiki/doc/comandos-do-modo-de-configuracao-zOvsY0YDfY)
* [Commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA)
