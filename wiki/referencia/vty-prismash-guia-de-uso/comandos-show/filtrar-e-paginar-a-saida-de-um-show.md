# Filtrar e paginar a saída de um show

Esta página mostra como filtrar a saída de qualquer `show` com a barra vertical e como andar numa saída maior que a tela. Use para achar uma linha numa configuração grande ou para ler um bloco só.


:::info
**Em poucas palavras:** depois de `|` vêm filtros como `include`, `exclude`, `section`, `count`, `first`, `last` e `no-more`, e eles podem ser encadeados. Uma saída maior que a tela para no `--More--`. O filtro roda sobre o texto já mascarado: senhas continuam escondidas.

:::

# Exemplos

```
show running-config | section interface
show running-config | include timeout | count
show log | exclude vty | last 20
```

* O primeiro mostra só os blocos de interface.
* O segundo conta quantas linhas têm `timeout`.
* O terceiro tira as linhas com `vty` e mostra as últimas 20 que sobram.

# Os filtros

| Filtro | O que faz |
|--------|-----------|
| `include <texto>` | Mantém as linhas que contêm o texto |
| `match <texto>` | O mesmo que `include`, para quem digita assim |
| `exclude <texto>` | Descarta as linhas que contêm o texto |
| `section <texto>` | Mantém o bloco que a linha casada abre, até a próxima linha que começa na coluna 0 |
| `count` | Quantas linhas, em vez das linhas |
| `first <n>` | As primeiras n linhas |
| `last <n>` | As últimas n linhas |
| `no-more` | Tudo de uma vez, sem parar no `--More--` |

## Como o argumento é lido

* O argumento pode ter espaços: `include mode deterministic` procura essas duas palavras juntas.
* Um par de aspas **em volta do argumento inteiro** é retirado antes da busca: `section "interface Gi"` procura `interface Gi`. É assim que um pipe se escreve em qualquer shell, e ninguém digitaria diferente.
* Uma aspa no meio do texto continua sendo um caractere procurado.

## `section` e a forma da configuração

`section` serve à forma desta configuração: um bloco é uma linha na coluna 0 mais tudo que está indentado embaixo dela. É como se pede a configuração de uma interface, ou de um pool, sem ler a caixa inteira.

## O que é recusado

* Um filtro que a caixa não conhece é **recusado**, com a lista do que existe, e não ignorado. Ignorar responderia a pergunta que ninguém fez, sem nada na tela dizendo que foi isso que aconteceu.
* `first` e `last` sem número, ou com algo que não é número, também são recusados (`needs a number, not 'x'`).


:::info
**O filtro roda sobre o texto que o comando já produziu, depois das ocultações.** É isso que faz `show running-config | include password` ser seguro: o que o filtro enxerga é `<set, not shown>`, a mesma linha que você veria sem filtro nenhum. Nenhum filtro alcança o valor por trás dela.

A barra vertical só é filtro depois de um `show`. Numa declaração de configuração, ela é um caractere de expressão regular ou de descrição (uma lista de AS-path é cheia delas), e tratá-la como filtro cortaria uma política em silêncio.

:::

# Saída maior que a tela: `--More--`

Numa sessão interativa, um `show` cuja saída passa da altura da tela para no `--More--`, com a linha `--More-- (space: next page, enter: next line, q: stop)`.

| Tecla | O que faz |
|-------|-----------|
| espaço (ou qualquer outra tecla) | A próxima tela |
| Enter | A próxima linha |
| `q` ou Ctrl-C | Para aqui; o resto não é mostrado e a sessão continua |

* A paginação é automática. Não existe um filtro `| more` para pedi-la, e digitá-lo é recusado como qualquer filtro que a caixa não conhece.
* `| no-more` desliga a paginação para um comando: `show running-config | no-more`.
* Os filtros continuam valendo, e a paginação vale para o que sobra deles. Então `show running-config | include interface` só para se o resultado filtrado não couber.

**Não pagina:** `prismash -c`, `ssh <conta>@<caixa> "<comando>"` e qualquer saída que não vai para um terminal. Um script nunca fica esperando uma tecla.

**Por que um paginador próprio.** O paginador é da própria VTY, e não o `more` ou o `less` do sistema. Os dois têm um atalho para abrir um shell (`!comando`), e entregar a saída a um deles daria shell a uma conta somente-leitura, que é justamente o que a caixa não dá.

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a visão geral e o roteiro
