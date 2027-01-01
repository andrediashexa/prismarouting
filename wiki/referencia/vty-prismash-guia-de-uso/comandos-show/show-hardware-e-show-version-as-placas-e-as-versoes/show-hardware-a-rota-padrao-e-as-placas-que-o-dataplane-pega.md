# show hardware: a rota padrão e as placas que o dataplane pega

Esta página explica a parte mais importante do `show hardware`: qual placa carrega a rota padrão e quais placas o dataplane vai reivindicar. Leia antes de decidir qualquer coisa sobre placas, para não perder o acesso à caixa.


:::info
**Em poucas palavras:** a placa marcada `*** carries the DEFAULT ROUTE ***` é por onde a caixa é alcançada. O dataplane reivindica **todas as placas menos uma reservada para o Linux** (a de gerência gravada na instalação), **e nunca a última**. Embaixo da lista, a tela diz isso sobre esta caixa, com os nomes.

:::

# A marca `*** carries the DEFAULT ROUTE ***`

É a metade mais importante da tela. A placa que carrega a rota padrão é por onde esta caixa é alcançada, e é a pergunta a fazer antes de decidir qualquer coisa sobre placas.

# Quais placas o dataplane pega

A caixa não espera que alguém nomeie a placa do dataplane. Ela reivindica **todas as placas que tem, menos uma reservada para o Linux** (a da rede de gerência gravada na instalação), **e nunca a última**.

Embaixo da lista, a tela diz isso sobre esta caixa, com os nomes, e diz o que acontece com a placa da rota padrão se o dataplane ficar com ela:

```
  2 NIC(s) on this box, as Linux has them
  The dataplane claims 1 of this box's 2 cards. It claims every card this box
  has except one reserved for Linux, and never the last one.
  Claimed by the dataplane:
    ens1f0
  Reserved for Linux:
    eno1
  It is the management network this box was installed with.
  'interface <name>' under 'system', 'dataplane' claims that card alone
  instead.
  'eno1' carries the default route: it is how this box is reached. If the
  dataplane takes it, named or claimed, its address moves onto the linux_cp
  pair the dataplane keeps for it, and this box is then reached through the
  dataplane rather than beside it.
```

Como ler:

* `Claimed by the dataplane:` lista as placas que o dataplane vai pegar.
* `Reserved for Linux:` lista a que fica com o Linux, e a linha seguinte diz por quê.
* O último parágrafo avisa o que acontece se o dataplane ficar com a placa da rota padrão: o endereço vai para o par que o dataplane mantém, e a caixa passa a ser alcançada **através** do dataplane.

## A contagem é da caixa, não da lista

Uma placa que o dataplane já pegou some do Linux. Numa caixa com uma placa de gerência e duas de dados já entregues, a lista mostra só a de gerência.

A tela soma às placas do Linux as que o ajuste reivindicou neste boot (os blocos `dev` do `/etc/vpp/startup.conf`) e diz `claims 2 of this box's 3 cards`, com as duas embaixo de `Claimed by the dataplane:` e a de gerência embaixo de `Reserved for Linux:`.


:::info
Até a 0.153.3, a tela contava essa lista como a caixa inteira: dizia que a placa de gerência era *"the only card this box has"*, que o dataplane ficaria com ela e que isso aconteceria no próximo boot. Não acontecia; a reserva valia.

:::

## Escolher a placa você mesmo

`interface <placa>` em `system` > `dataplane` é uma **escolha explícita**: a caixa passa a reivindicar aquela placa e nenhuma outra, e a tela diz isso no lugar da regra. `no interface`, no mesmo nível, devolve a escolha à caixa.

# Os casos especiais

| Situação | O que a tela diz |
|----------|------------------|
| A rota padrão está numa placa que **não** é a reservada na instalação | Avisa que a caixa vai reivindicá-la no próximo início do dataplane. É aqui que se descobre que a reserva não foi feita |
| A caixa tem **só essa** placa | Ela vai para o dataplane de qualquer jeito (a reserva nunca fica com a última), e o endereço de gerência vai junto para o par que o dataplane mantém (abaixo) |
| Nenhuma rota padrão | Diz isso, em vez de simplesmente não marcar nada |
| A rota padrão está numa coisa que a lista não comporta | **Nomeia** essa coisa: uma ponte, um *bond*, uma VLAN, uma placa sem endereço PCI |
| Uma placa que o Linux enxerga e o dataplane **ainda não** tem | Nomeia a placa embaixo da lista (por exemplo, uma instalada com a caixa ligada), diz que o dataplane não a tem ainda e que `system reboot` resolve, dizendo antes o que o reinício custa |

## Caixa de uma placa só

A caixa passa a ser alcançada **através** do dataplane. A placa mantém o MAC, então nada do lado de fora precisa aprender um endereço novo. A tela diz isso e fecha com:

```
  Nothing is armed and nothing has to be confirmed.
```

Não há `commit confirmed` nem reinício a confirmar nessa entrega. O passo a passo está em [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7).

## Sem rota padrão, ou numa coisa que não é placa

Sem rota padrão nenhuma:

```
  no interface carries a default route on this box, so none of them is the
  management path by that test.
```

Com a rota padrão numa ponte, num *bond*, numa VLAN ou numa placa sem PCI:

```
  none of these carries the default route. It is on 'br0', which is not a PCI
  NIC, and that is still the path this box is reached over.
```

**Por que nomear.** Uma lista sem marca nenhuma seria lida como *"nenhuma destas é o caminho de gerência"*, e é exatamente essa leitura que custa a caixa.

# Ver também

* [show hardware: ler a lista de placas](/s/wiki/doc/show-hardware-ler-a-lista-de-placas-O4dwgyZRgh) — as colunas e o driver de cada placa
* [Interface: as placas do dataplane](/s/wiki/doc/interface-as-placas-do-dataplane-QuKzFg3ZAb) — como entregar uma placa com `system` > `dataplane`
* [show hardware e show version](/s/wiki/doc/show-hardware-e-show-version-as-placas-e-as-versoes-eyMXe5we3m) — a visão geral
