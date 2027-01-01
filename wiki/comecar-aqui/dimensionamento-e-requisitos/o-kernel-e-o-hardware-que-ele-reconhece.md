# O kernel e o hardware que ele reconhece

Esta página diz que hardware o kernel da caixa reconhece e como ele é atualizado.


:::info
**Em poucas palavras:** se o Debian 12 reconhece a rede e o disco da sua máquina, a caixa também reconhece. Kernel novo chega pela mídia de instalação, não pelo pacote de atualização.

:::

# O que fica dentro e o que fica fora

O kernel da caixa é o do Prisma Routing: o mesmo código e a mesma configuração do kernel do Debian, recompilados. `uname -r` termina em `-prisma`.

**Ficam fora** as classes de módulo que um roteador não usa: som, Wi-Fi, Bluetooth, NFC, captura de vídeo, joystick, tela sensível ao toque, rádio amador, CAN, 802.15.4, modem celular, FireWire, sensores industriais, placas de vídeo AMD e NVIDIA dedicadas e os drivers experimentais (*staging*).

**Continuam** toda placa de rede, todo controlador de disco e todo driver de virtualização, `vfio` e `uio`. Uma máquina cujo hardware de rede e de disco o Debian 12 reconhece é reconhecida aqui.

# Como o kernel é atualizado

Um kernel novo, inclusive uma correção de segurança dele, chega **na mídia de instalação** de uma versão nova. Ele não vem pelo `apt` nem pelo pacote de atualização: o pacote troca os arquivos do produto e não traz kernel.


:::warning
Numa caixa já em serviço, trocar o kernel significa reinstalar a partir da mídia. Leia antes o que [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) diz sobre o que a reinstalação apaga.

:::

# Como saber se deu certo

`uname -r`, num shell da caixa, termina em `-prisma`.

# Ver também

* Volte para [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s)
