# Núcleos: quantos encaminham e quantos sobram

Esta página explica como a caixa divide os núcleos entre o encaminhamento e o resto, e como devolver núcleos ao plano de controle numa máquina grande.

# A divisão padrão

O equipamento entrega ao dataplane **todos os núcleos físicos do processador que atende a placa de rede, menos o primeiro**.

* Esses núcleos ficam isolados: o escalonador do Linux não coloca mais nada neles, e cada um roda uma thread de encaminhamento que nunca dorme.
* O primeiro núcleo fica com o sistema operacional, com o roteamento, com a VTY, com o SSH, e com a thread principal do dataplane.

| Núcleos do processador | Encaminhando | Para todo o resto |
|-----------------------:|-------------:|------------------:|
| 4                      | 3            | 1                 |
| 8                      | 7            | 1                 |
| 32                     | 31           | 1                 |

Numa caixa de 4 ou 8 núcleos isso é equilibrado. Num processador de 32 núcleos, não: são 31 núcleos encaminhando e **um** carregando tudo o que não encaminha.

E a thread principal do dataplane, que está nesse mesmo núcleo, precisa parar o encaminhamento por um instante uma vez por segundo para fazer a manutenção das sessões. Quanto mais trabalho de controle disputa esse núcleo, mais tempo ela espera para ser escalonada, e o encaminhamento espera junto.

# Devolvendo núcleos

`workers <n>`, em `system` > `cpu` na VTY, limita quantos núcleos físicos viram threads de encaminhamento. (A partir da 0.146.1. Antes, só editando `PRISMA_MAX_WORKERS` em `/etc/prisma-routing/tune.env`.)

* Ele **vem vazio**, e vazio significa sem limite: exatamente o comportamento acima.
* Preenchendo, os núcleos liberados deixam de ser isolados e voltam para o escalonador, onde o roteamento e a VTY podem usá-los de fato.

Cada núcleo devolvido é aquela fatia da capacidade de encaminhamento. Não existe um valor padrão, porque a troca depende de quanto trabalho de controle a caixa carrega. Uma caixa que só recebe rota padrão quase não tem plano de controle. Uma que recebe duas tabelas cheias, refaz política BGP e ainda serve consultas tem bastante.

## Quantos boots a mudança custa

**Diminuir o número de workers custa um boot; aumentar custa dois, e o segundo é diferente.** Medido:

| O que você faz | Próximo boot | O boot seguinte |
|----------------|--------------|-----------------|
| Baixa o limite (menos workers) | Já sobe com menos workers | Os núcleos liberados saem do isolamento e voltam para o escalonador |
| Sobe o limite, ou apaga o valor | Sobe **em modo conservador**: sem workers, sem hugepages, sem placa de dados | Sobe com o plano completo |

O modo conservador do segundo caso não é um defeito. O equipamento não pode fixar um worker num núcleo que o kernel ainda não isolou, e isolar é coisa de linha de comando do kernel, que só vale no boot seguinte.


:::warning
Mesmo assim, é uma caixa sem encaminhamento por um boot. **Programe essa mudança para uma janela**, e confira o self-test do primeiro boot antes de dar por encerrado.

:::


:::info
**O self-test de boot diz de que lado a sua caixa está.** Ele imprime quantos núcleos sobraram para o plano de controle e avisa quando sobrou **um** havendo mais de um isolado: havia núcleo para devolver e não foi devolvido. Uma caixa de dois núcleos não recebe esse aviso, porque não tem o que devolver.

:::

# O plano de controle fica preso aos seus núcleos

A cada boot, a caixa prende o sistema, o roteamento, o SSH, a VTY e os containers de controle a todos os núcleos que o kernel não isolou. O dataplane roda num grupo à parte, com os workers nos núcleos dele. `show system cpu` mostra a quais núcleos o plano de controle está preso.

Antes isso era só herança. Medido numa caixa de 4 núcleos com 1 a 3 isolados: o roteamento e o SSH podiam rodar em qualquer um dos quatro, e um shell que pedisse o núcleo 3 conseguia. Agora o mesmo pedido é recusado.

Quem decide quanto de CPU o plano de controle tem é a divisão dos núcleos por papel. Isso é uma decisão de dimensionamento, não um limite de processo.

# Próximo passo

[Núcleos por papel](/s/wiki/doc/nucleos-por-papel-4PNpJ21utJ)
