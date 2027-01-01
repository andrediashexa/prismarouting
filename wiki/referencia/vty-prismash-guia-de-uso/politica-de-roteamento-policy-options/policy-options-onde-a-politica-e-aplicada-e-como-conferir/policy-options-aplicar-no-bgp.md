# policy-options: aplicar no BGP

Esta página mostra como usar uma política no BGP: nos vizinhos (`import` e `export`), em cadeia, e nos outros pontos do `router bgp` (default, `network`, agregado, anúncio condicional e `table-policy`).


:::info
**Em poucas palavras:** `neighbor <vizinho> import <política>` filtra o que chega; `export`, o que sai. Num vizinho BGP, o que nenhum term decidiu é **aceito**. Uma lista entre colchetes aplica várias políticas em cadeia.

:::

# Num vizinho: `import` e `export`

Dentro do `router bgp`, na família de endereço, por vizinho ou por peer group:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export SAIDA
 exit-address-family
 exit
```

| Comando | O que faz |
|---------|-----------|
| `neighbor <vizinho> import <política>` | A política filtra e altera o que chega desse vizinho. |
| `neighbor <vizinho> export <política>` | A política filtra e altera o que se anuncia para ele. |

* A política precisa existir: `import` ou `export` de um nome que nenhum `policy-statement` tem é recusado no prompt.
* Num vizinho BGP as rotas são do BGP: um term com `from protocol` que não inclua `bgp` não se aplica ali.

## Uma cadeia de políticas

No lugar de uma política, uma lista entre colchetes: `neighbor 10.0.0.2 import [ BOGONS CLIENTES ]`.

* A rota passa pelas políticas na ordem; a primeira que aceita ou rejeita decide.
* `then next policy` passa a rota adiante com o que o term mudou.
* O mesmo vale para `export [ ... ]` no OSPF e no IS-IS.
* Uma política não pode aparecer duas vezes na mesma cadeia.

## Como aparece na configuração em vigor

O vizinho aparece com a `route-map` em que a política foi traduzida: `neighbor 10.0.0.2 route-map PO-SAIDA-OUT out`, ou `PO-BOGONS+CLIENTES-IN` para uma cadeia. Todos os nomes que começam por `PO-` são dessa tradução, e uma `route-map` ou lista digitada à mão com esse começo é recusada.

# No BGP, além do vizinho

Dentro do `router bgp`, na família de endereço:

| Comando | O que faz |
|---------|-----------|
| `neighbor <vizinho> default-originate policy <política>` | Anuncia a rota default para o vizinho enquanto houver na tabela do BGP uma rota que a política aceita. Os `set` da política vão na default. |
| `network <prefixo> policy <política>` | Origina o prefixo com os `set` da política. Se ela rejeita, o prefixo não é anunciado. |
| `aggregate-address <prefixo> [summary-only] [policy <política>] [suppress-policy <política>]` | Origina o agregado (uma rota que resume as mais específicas). Veja abaixo. |
| `neighbor <vizinho> advertise <política> exist <condição>` | Anuncia o que a primeira política aceita só enquanto existir na tabela uma rota que a condição aceita. |
| `neighbor <vizinho> advertise <política> non-exist <condição>` | O contrário: anuncia só enquanto **não** existir. É o anúncio de backup. |
| `table-policy <política>` | Decide quais das melhores rotas do BGP vão para a tabela de roteamento e para o encaminhamento. Veja abaixo. |

**O agregado.** `policy` dá os `set` do agregado. `suppress-policy` segura as rotas mais específicas que ela aceita e deixa passar as outras. `summary-only` segura todas, e por isso não vai junto com `suppress-policy`.

**O** `**table-policy**`**.** A rota rejeitada continua no BGP e continua sendo anunciada; só não é instalada. Aceita `set metric` e `set next-hop`.

**O anúncio condicional.** O BGP confere a condição do `advertise` a cada 60 segundos. Para menos, `bgp conditional-advertisement timer <segundos>` no `router bgp`.

# Como saber se deu certo

`show policy` deve listar cada política com o lugar onde foi aplicada, por exemplo `applied: neighbor 10.0.0.2 export`. Veja [policy-options: show policy e os contadores](/s/wiki/doc/policy-options-show-policy-e-os-contadores-I2SU3nvesW).

# Ver também

* [policy-options: onde a política é aplicada e como conferir](/s/wiki/doc/policy-options-onde-a-politica-e-aplicada-e-como-conferir-JXcsifDmJc) — a página que reúne este assunto
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — vizinhos, peer groups e famílias de endereço
