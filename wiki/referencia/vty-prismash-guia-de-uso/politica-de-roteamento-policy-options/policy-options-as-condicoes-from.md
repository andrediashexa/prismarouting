# policy-options: as condições from

Esta página lista tudo o que um term pode exigir de uma rota com `from`, e como várias condições se combinam.


:::info
**Em poucas palavras:** condições do **mesmo tipo** valem como "ou"; de **tipos diferentes**, como "e". Um term sem `from` casa com qualquer rota: é assim que se escreve o "todo o resto".

:::

# Como um term se organiza

Um term tem três partes, todas opcionais:

* `from` diz o que a rota precisa casar;
* `set` diz o que muda nela;
* `then` diz como a avaliação termina.

Um exemplo de `from` combinado:

```
policy-options
 policy-statement ENTRADA
  term clientes-marcados
   from prefix-list CLIENTES
   from route-filter 198.51.100.0/24 orlonger
   from community MARCA
   then accept
   exit
  exit
 exit
```

* `from prefix-list` e `from route-filter` são do mesmo tipo (falam do prefixo): basta uma das duas casar.
* `from community` é de outro tipo: a rota precisa **também** carregar a community `MARCA`.
* Resultado: aceita a rota que está em `CLIENTES` ou dentro de `198.51.100.0/24`, **e** que tem a community.

# Condições de prefixo

| Condição | Argumento | Casa quando |
|----------|-----------|-------------|
| `from prefix-list` | `<nome>`  | O prefixo da rota está na lista, exatamente. |
| `from route-filter` | `<rede> exact` | O prefixo é aquela rede, com aquele tamanho. |
| `from route-filter` | `<rede> orlonger` | O prefixo é aquela rede ou um mais específico dentro dela. |
| `from route-filter` | `<rede> longer` | O prefixo é um mais específico dentro dela, sem a própria. |
| `from route-filter` | `<rede> upto /<n>` | O prefixo está dentro dela, do tamanho dela até `/n`. `n` fica entre o tamanho da rede e 32 (ou 128). |
| `from family` | `inet` ou `inet6` | O prefixo é IPv4 (`inet`) ou IPv6 (`inet6`). Sem outra condição de prefixo, casa todos os prefixos da família. |

# Condições de origem e de atributos

| Condição | Argumento | Casa quando |
|----------|-----------|-------------|
| `from protocol` | `bgp`, `ospf`, `isis`, `static`, `direct` ou `kernel` | A rota veio desse protocolo. `direct` são as redes das próprias interfaces. |
| `from tag` | `<0-4294967295>` | A rota carrega essa tag. |
| `from metric` | `<0-4294967295>` | A rota tem essa métrica. |
| `from neighbor` | `<endereço>` | A rota veio desse vizinho BGP. |
| `from origin` | `igp`, `egp` ou `incomplete` | O atributo origin do BGP. |
| `from local-preference` | `<0-4294967295>` | A rota tem essa preferência local. |
| `from next-hop` | `<endereço>` | O próximo salto do BGP é esse. |

# Condições de communities e AS-path

| Condição | Argumento | Casa quando |
|----------|-----------|-------------|
| `from community` | `<nome>`  | A rota carrega a community do conjunto nomeado. |
| `from large-community` | `<nome>`  | A rota carrega a large community do conjunto. |
| `from extended-community` | `<nome>`  | A rota carrega a extended community do conjunto. |
| `from as-path` | `<nome>`  | O AS-path da rota casa a expressão nomeada. |

# Condições especiais

| Condição | Argumento | Casa quando |
|----------|-----------|-------------|
| `from validation-state` | `valid`, `invalid` ou `unknown` | O resultado da validação RPKI de origem (a conferência de que o AS pode anunciar aquele prefixo). `unknown` é a rota que nenhum ROA cobre. |
| `from source-vrf` | `<vrf>` ou `default` | A rota foi importada dessa VRF, ou da tabela default. Só numa política de `vrf-import`. |
| `from policy` | `<política>` | Chama outra política como sub-rotina. Veja abaixo. |

**Como funciona o** `**from policy**`**.**

* Se a política chamada rejeita, a rota é rejeitada; se aceita, o term segue.
* Num term `then reject` é diferente: o term rejeita exatamente o que a sub-rotina aceita, e o que ela rejeita segue para o próximo term. Até a 0.148.12, esse caso rejeitava tudo que as outras condições do term pegavam.
* Um term chama uma política só.

`from validation-state` só tem sentido com um cache RPKI configurado. Sem cache, toda rota é `unknown`, e o `commit` avisa.

# Como as condições se combinam

* **Mesmo tipo é "ou"; tipos diferentes é "e".** Duas `from prefix-list` casam uma rota que esteja em qualquer das duas; uma `from prefix-list` e uma `from community` exigem as duas coisas.
* `from prefix-list` e `from route-filter` são do mesmo tipo: as duas falam do prefixo.
* `from tag` e `from metric` valem por um valor só: um segundo, no mesmo term, fica no lugar do primeiro.
* `from neighbor`, `from origin`, `from local-preference`, `from next-hop`, `from validation-state` e `from source-vrf` aceitam vários valores, que valem como "ou".
* **Um term sem** `from` **casa com qualquer rota.**


:::warning
Cada combinação de valores de `from neighbor`, `from origin`, `from local-preference`, `from next-hop`, `from validation-state` e `from source-vrf` vira uma regra no roteamento. Um term pode ter no máximo **10 combinações**: mais que isso é recusado no `commit`, e a saída é dividir o term em dois.

:::

# Próximo passo

* [policy-options: set, then e no](/s/wiki/doc/policy-options-set-then-e-no-Yyr1zRgdg1) — o que o term faz com a rota que casou
