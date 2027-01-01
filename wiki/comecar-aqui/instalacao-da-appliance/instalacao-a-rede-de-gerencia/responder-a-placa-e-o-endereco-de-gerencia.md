# Responder a placa e o endereço de gerência

Esta página mostra as perguntas do instalador sobre a rede de gerência e o que cada padrão significa.

# 1. A placa

```
  A NEW BOX IS CONFIGURED AT ITS CONSOLE, and that is the default
  here: every card this machine has goes to the dataplane, and none
  of them is kept back to be managed on. Answer with a card only if
  this box is reached over the network after it reboots; that card
  is then the one card the dataplane will not claim.

Network cards on this machine:
  a) enp1s0     up     virtio_net   192.0.2.10/24   <- this medium is reaching the network on this one
  b) enp2s0     down   virtio_net   none
  none) no management network   (this box is reached at its console)   <- default

Which card is this box managed on (letter, or a name) [none]:
```

* **O nome** é o que o Linux dá à placa (`enp1s0`, `enp2s0`). É também o nome com que ela aparece na VTY depois: a caixa instalada mantém o nome do Linux para cada placa, inclusive as que o dataplane reivindica.
* **A lista mostra o que cada placa é**: se está no ar, qual driver a move, qual endereço ela está carregando neste minuto. `enp1s0` e `enp2s0` não dizem a ninguém qual cabo está em qual.
* **A placa pela qual a própria mídia está alcançando a rede agora é apontada na lista**, porque é a que você quer quando quer uma. Ela não é mais o padrão.


:::info
**O padrão é** `**none**`**.** Desde a 0.76.0 a caixa reivindica sozinha todas as placas que tem, e uma caixa nova é configurada no console dela. Responder uma placa é uma decisão: aquela placa passa a ser a única que o dataplane **não** vai reivindicar. Quem aperta Enter recebe a caixa que este produto descreve, em vez de uma placa guardada de lado sem ninguém ter decidido isso.

Antes desta versão o padrão era a placa da própria mídia, e uma instalação não assistida tomava essa placa sem nada dito.

:::

# 2. O endereço

Ao responder uma placa, o instalador pergunta em seguida como ela é endereçada:

```
Address: 'dhcp', or one like 10.0.0.2/24 [dhcp]:
```


:::info
**O padrão do endereço é** `**dhcp**`**.** Uma máquina virtual em rede de laboratório tem servidor DHCP e nenhum endereço reservado. Uma appliance no rack tem endereço reservado e muitas vezes nenhum DHCP. Só um dos dois pode ser o padrão, e é o primeiro: quem aperta Enter precisa receber uma caixa que funciona. Quem está montando o rack já tem o endereço anotado e digita.

O preço: uma caixa que responde `dhcp` onde ninguém responde espera o cliente desistir antes de terminar o boot, e depois **diz no console** que está sem endereço.

:::

# 3. O gateway e o DNS

Com endereço estático, o instalador ainda pergunta o gateway e os servidores DNS.

**Um gateway fora da sub-rede do endereço é recusado na hora**, por aritmética. O motivo: o `ifup` recusaria essa rota quando a interface sobe e seguiria em frente. A caixa subiria com endereço, sem rota padrão, alcançável a partir da própria sub-rede e de mais lugar nenhum. De longe isso é indistinguível de uma caixa que não bootou.

# Próximo passo

[Responder none: quem fica com as placas](/s/wiki/doc/responder-none-quem-fica-com-as-placas-565t8JS7Ir)
