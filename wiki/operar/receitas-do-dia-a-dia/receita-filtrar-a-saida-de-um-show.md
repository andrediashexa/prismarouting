# Receita: filtrar a saída de um show

Numa caixa com vinte pools e política de BGP, `show running-config` ocupa várias telas. Esta receita mostra como achar a linha que interessa: qualquer `show` aceita filtro depois de uma barra vertical.

# Exemplos

```
show running-config | section interface         o bloco de cada interface
show running-config | include mode bpa      só as linhas com esse texto
show running-config | exclude description       tudo, menos as linhas com esse texto
show running-config | include timeout | count   quantas linhas casam
show cgnat top | first 10                       as dez primeiras linhas
show log | last 40                              os 40 eventos mais novos
```

# Os filtros

| Filtro | O que faz |
|--------|-----------|
| `include <texto>` (ou `match`) | mantém as linhas que contêm o texto |
| `exclude <texto>` | tira as linhas que contêm o texto |
| `section <texto>` | mantém a linha que casa e tudo que está indentado embaixo dela |
| `count` | o número de linhas, em vez das linhas |
| `first <n>`, `last <n>` | as primeiras ou as últimas `n` linhas |
| `no-more` | tudo de uma vez, sem parar em `--More--` |

* Os filtros se encadeiam, da esquerda para a direita.
* O texto procurado pode ter espaços. Um par de aspas em volta dele inteiro é retirado antes da busca (`section "interface Gi"` procura `interface Gi`).
* Um filtro que não existe é recusado com a lista dos que existem, nunca ignorado.


:::info
**O filtro não revela segredos.** Ele roda sobre o que o comando já imprimiu, **depois** das ocultações: `show running-config | include password` mostra `<set, not shown>`, a mesma linha que apareceria sem filtro. Nenhum filtro alcança o valor por trás dela.

:::

# A paginação `--More--`

Numa sessão interativa, todo `show` maior que a tela para em `--More--`.

| Tecla | O que faz |
|-------|-----------|
| Espaço | mostra a próxima tela |
| Enter | mostra a próxima linha |
| `q` ou Ctrl-C | encerra a saída, não a sessão |

* `| no-more` desliga a paginação para um comando.
* `prismash -c`, um comando passado pelo `ssh` e uma saída que não vai para um terminal nunca param.
* O paginador é o da própria VTY, e não `more` nem `less`, que deixariam abrir um shell a partir dele.

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4)
