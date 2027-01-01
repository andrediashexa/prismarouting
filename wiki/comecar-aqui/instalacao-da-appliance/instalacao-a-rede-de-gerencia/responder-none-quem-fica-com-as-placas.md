# Responder none: quem fica com as placas

Esta página explica o que acontece quando você responde `none` à pergunta da rede de gerência, e como guardar uma placa para o Linux depois da instalação.

# `none` também é resposta, e é gravada

Sem esse registro, uma caixa cujo operador escolheu não ter rede de gerência e uma caixa instalada por uma mídia que nunca perguntou seriam a mesma caixa no disco. E uma das duas precisa ser avisada em todo boot, enquanto a outra não.

# `none` decide quem fica com as placas

A reserva que impede o dataplane de tomar uma placa **é** esta resposta. Sem ela, nada está reservado para o Linux. Placa que nada reserva é placa que o dataplane reivindica no próximo boot: todas elas, inclusive a que você está usando para administrar a caixa.

A caixa não se perde. O endereço passa para o par que o dataplane mantém para aquela placa, e ela passa a ser alcançada **através** do dataplane em vez de ao lado dele. Mas é uma mudança de caminho que ninguém pediu, e o autoteste avisa em todo boot enquanto isso for verdade:

```
no management network was asked for, and this box is on one anyway
```

# Guardar uma placa para o Linux depois

Há dois caminhos.

## Pelo shell

Escreva a estrofe que o instalador teria escrito, num shell de administrador (`start shell`), e reinicie a caixa:

```
F=/etc/network/interfaces.d/prisma-routing
echo "auto enp2s0" >> $F
echo "iface enp2s0 inet dhcp" >> $F
```

Endereço estático leva `inet static` e uma linha `address`.

## Pela VTY, sem shell

Nomeie a placa dos assinantes em `system` > `dataplane` > `interface <placa>`. O dataplane passa a reivindicar só ela, e as demais ficam com o Linux. Ver [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7).


:::info
Nos dois caminhos a placa só muda de dono no reinício seguinte.

:::

# Próximo passo

[O que o autoteste diz da gerência](/s/wiki/doc/o-que-o-autoteste-diz-da-gerencia-3C5s4ukwAJ)
