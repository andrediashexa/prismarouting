# Quais campos precisam ser iguais nas duas caixas

Esta página lista os campos de pool que precisam bater entre as duas caixas de um par e o que a conferência faz quando não consegue comparar.


:::info
**Em poucas palavras:** precisam ser iguais os campos que mudam o **mapeamento** (a conta que dá endereço e bloco). Os outros podem diferir. Quando a conferência não sabe, ela diz que não sabe, nunca que concorda.

:::

# Os campos

No modo determinístico, o endereço público e o bloco de portas do assinante são função da definição do pool. O que precisa bater é exatamente o que muda essa conta. É a mesma lista de campos que, quando alterada, derruba as sessões do pool.

| Precisam ser iguais nas duas caixas | Podem diferir |
|-------------------------------------|---------------|
| `prefix-inside`, `prefix-outside`, ou o que `prefix-list-inside` e `prefix-list-outside` resolvem | `timeout ...` |
| `block-size`, `ports`               | `alg` de cada protocolo, `tcp-mss` |
| `policy`, `mode`                    | `bypass source`, `bypass destination` |
| `reserve`                           | `max-sessions`, `max-session-rate` |
| `vrf`, `outside-vrf`                | `forward ...`, `block-stride`, `max-blocks`, `utilisation-alarm` |
| `subscriber-length`, `nat64-prefix` (pool NAT64) | `initial-allocation`, `filter` |

A coluna da direita o dataplane altera num pool que está passando tráfego, e nenhum desses ajustes move assinante nenhum. Duas caixas que diferem só ali estão corretas. Avisar sobre elas seria ensinar o operador a ignorar o aviso que importa.

# O que a conferência nunca faz

Ela pode dizer "diferem", "concordam" ou "não sei", e a terceira resposta **nunca** vira a segunda.

| Situação | O que a caixa diz |
|----------|-------------------|
| Não há arquivo da parceira | Que não há, e que isso não é uma concordância |
| O arquivo está vazio, truncado ou sem pool nenhum | O motivo, nunca "iguais" |
| O arquivo tem uma linha que esta VTY não sabe ler | Qual linha, porque o pool comparado não seria o que a parceira tem |
| O dataplane não responde | Que parou aí: sem ele esta caixa não sabe o que ela própria mapeia |


:::warning
O arquivo da parceira é uma **cópia**, e cópia tem idade. Por isso o relatório mostra a data ao lado da impressão digital. Uma impressão digital que bate com uma configuração que a outra caixa parou de usar semana passada é a mesma falsa concordância que a conferência existe para remover. **Copie de novo sempre que alterar a parceira.**

:::

# Próximo passo

* [Operar o par no dia a dia](/s/wiki/doc/operar-o-par-no-dia-a-dia-t82sb0gWWo)
