# Núcleos e memória: o que o dataplane usa

Esta página explica quantos núcleos a caixa usa para encaminhar, o que sobra para o plano de controle, e como ela calcula a memória do dataplane. Ela faz parte de [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s).

Dois termos aparecem em todas as filhas:

* O **dataplane** é a parte que encaminha os pacotes. Seus **workers** são threads, uma por núcleo, que processam pacotes sem nunca dormir.
* O **plano de controle** é todo o resto: o sistema, o roteamento, o SSH, a VTY e os containers.


:::info
**Em poucas palavras:** por padrão o dataplane fica com todos os núcleos físicos menos um, e com a maior parte da RAM em hugepages. Você muda a divisão em `system` > `cpu` e `system` > `memory`, e a mudança vale no boot seguinte.

:::

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [Núcleos: quantos encaminham e quantos sobram](/s/wiki/doc/nucleos-quantos-encaminham-e-quantos-sobram-t5kBWxMDzO) | A divisão padrão, e como devolver núcleos ao plano de controle |
| [Núcleos por papel](/s/wiki/doc/nucleos-por-papel-4PNpJ21utJ) | `system` > `cpu`: plano de controle, thread principal dedicada e workers de CGNAT |
| [Memória por papel](/s/wiki/doc/memoria-por-papel-O7Rwct3GMu) | `system` > `memory`: quanto fica para o plano de controle, para o CGNAT e para os buffers |
| [O arquivo de ajuste tune.env](/s/wiki/doc/o-arquivo-de-ajuste-tuneenv-Ie6uWxpl0v) | O que cada variável aceita e como o self-test confere o que o kernel fez |
| [Memória do CGNAT: como a caixa calcula](/s/wiki/doc/memoria-do-cgnat-como-a-caixa-calcula-6c6JQMlDFz) | Quantas sessões cabem, e a conta das hugepages passo a passo |

# Ver também

* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s): a página que reúne este assunto
* [VM: a afinação que a caixa sugere](/s/wiki/doc/vm-a-afinacao-que-a-caixa-sugere-VfsTPU8fIC): `show system tuning advice`
