# Endereços públicos, volume de log e o segmento de contadores

Esta página reúne três contas de dimensionamento: quantos endereços públicos o seu número de assinantes pede, quanto log isso gera, e o segmento de contadores, que derruba o dataplane quando enche. Ela faz parte de [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s).


:::info
**Em poucas palavras:**

* **Endereços públicos:** no determinístico, `assinantes × block-size ÷ 64512`. No dinâmico, dimensione pelo piso garantido que `show cgnat pool` mostra.
* **Log:** no dinâmico, \~80 MB por dia para 200 mil assinantes. No determinístico, zero.
* **Segmento de contadores:** a caixa o dimensiona sozinha. Só importa se você cria uma interface por cliente.

:::

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [Quantos endereços públicos](/s/wiki/doc/quantos-enderecos-publicos-LrZ8A3fLzN) | A conta do determinístico, e por que o dinâmico tem um teto e um piso garantido |
| [Volume de log e a partição de registros](/s/wiki/doc/volume-de-log-e-a-particao-de-registros-strGbRtcpA) | Quanto log cada modo gera, e por que os registros têm sistema de arquivos próprio |
| [O segmento de contadores](/s/wiki/doc/o-segmento-de-contadores-VTXJGN7uHz) | O que é, quando ele enche e como escolher o tamanho |

# Ver também

* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s): a página que reúne este assunto
* [Quanto de máquina e de IP eu preciso?](/s/wiki/doc/quanto-de-maquina-e-de-ip-eu-preciso-ZY3l1rJUUE): a conta rápida
