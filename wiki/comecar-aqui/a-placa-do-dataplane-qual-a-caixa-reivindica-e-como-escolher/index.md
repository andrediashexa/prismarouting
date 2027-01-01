# A placa do dataplane: qual a caixa reivindica e como escolher

Esta página é para quem tem uma caixa com mais de uma placa de rede, ou precisa guardar uma delas para o Linux. Ela explica qual placa o dataplane toma, como conferir e como mudar. Uma caixa recém-instalada já encaminha sem você mexer em nada aqui.

O **dataplane** é a parte da caixa que encaminha os pacotes dos assinantes. Para isso ele precisa "reivindicar" placas: tirar a placa do Linux e passar a usá-la sozinho.


:::info
**A regra, numa frase:** o dataplane reivindica todas as placas PCI que a caixa tem, exceto uma reservada para o Linux, e nunca a última.

:::

# Como a regra funciona

* **A reserva não é um ajuste novo.** É a rede de gerência que o instalador já perguntou, lida de volta do arquivo que ele mesmo escreveu. Quer guardar uma placa para o Linux? Diga isso na instalação, e em nenhum outro lugar depois.
* **"Nunca a última"** resolve o caso mais comum: a máquina virtual de uma placa só. Ali a reserva é ignorada e o dataplane fica com a placa. Sem essa regra, a caixa ficaria instalada, correta e sem encaminhar nada.
* **Placa ilegível não é reivindicada.** Se a caixa não consegue ler inteiros o endereço, o MAC e o gateway de uma placa, ela não a entrega. Um endereço que ela não sabe ler é um endereço que ela não saberia devolver.

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [Conferir qual placa o dataplane pegou](/s/wiki/doc/conferir-qual-placa-o-dataplane-pegou-z06WXLSLAH) | Como ler o `show hardware` e o que ele diz em cada tipo de caixa |
| [Escolher a placa do dataplane](/s/wiki/doc/escolher-a-placa-do-dataplane-UwsplEYSI1) | O override `system` > `dataplane`, as recusas e o que o `commit` avisa |
| [Caixa de uma placa só: a gerência vai junto](/s/wiki/doc/caixa-de-uma-placa-so-a-gerencia-vai-junto-u5qwbfJeO6) | Como a caixa continua alcançável quando a única placa vai para o dataplane |
| [Placa sem driver no DPDK](/s/wiki/doc/placa-sem-driver-no-dpdk-bQx8Hr4POb) | O que os avisos `NOT LOADED BY DPDK` e `NOT IN THE DATAPLANE (VPP)` querem dizer |

# Como saber se deu certo

* `show hardware` lista as placas que o dataplane reivindicou, e a de gerência não está entre elas.
* Numa caixa de uma placa só, a caixa continua alcançável depois do reinício que entrega a placa ao dataplane.

# Ver também

* [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7): o caminho da ISO ao primeiro CGNAT
* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s): quantas placas a máquina precisa
* [Gerência numa VRF própria](/s/wiki/doc/gerencia-numa-vrf-propria-J762fuX62R): quando a gerência não pode ficar na rede principal
