# VM: MTU e filas da placa virtual

Esta página explica duas coisas que a placa virtual impõe à caixa: o tamanho máximo de quadro (MTU) e quantas filas de recepção ela tem.

# A MTU que a placa virtual carrega

A **MTU** é o maior pacote que uma interface aceita. Toda placa virtual que o hipervisor configura anuncia um máximo, em geral 1500.

Desde a 0.152.1 a caixa começa toda interface sem `mtu` em **1500**, o padrão dela. Então uma placa virtual comum já aceita a porta. Uma placa que não aceita nem esse valor recusa a porta: ela fica em erro e não encaminha nada.

| O que a caixa faz | Consequência |
|-------------------|--------------|
| Lê no boot o máximo de cada placa que vai pegar | O número vem do hipervisor, não de uma suposição |
| Quando alguma placa pega tem máximo **abaixo de 1500**, faz **todas** as interfaces começarem no **menor** máximo entre as placas pegas | Numa VM com uma placa de 1400 ao lado de uma de 9000, a de 9000 também começa em 1400 |
| Aceita `mtu <n>` no bloco da interface depois | É assim que se sobe a porta que carrega mais |

Para carregar quadros maiores que 1500 numa VM:


1. Aumente a MTU da placa virtual, no hipervisor.
2. Configure `mtu <n>` na interface. A caixa lê o novo máximo da placa no boot seguinte.


:::info
Uma caixa instalada antes da 0.152.1 continua em 9000: a atualização escreveu `mtu 9000` nas interfaces dela.

:::

# Várias filas na placa virtual (multiqueue)

Os **workers** são os núcleos que o dataplane usa para processar pacotes. Cada fila da placa entrega pacotes a um worker. A caixa pergunta à placa quantas filas ela tem, e só esse número de workers recebe pacotes dela.

Uma placa virtual com **uma** fila numa VM de oito núcleos faz um worker receber tudo. O relatório de boot diz isso numa linha por placa, com o limite, em vez de deixar a caixa lenta sem explicação.

| Filas na placa virtual | Workers que recebem pacotes |
|------------------------|-----------------------------|
| 1                      | 1, qualquer que seja o número de núcleos |
| Igual ou maior que o número de workers | Todos                       |

Para aproveitar os núcleos da VM, ligue no hipervisor várias filas na placa virtual (a opção costuma se chamar *multiqueue*), com um número igual ao de workers. A caixa relê as filas a cada boot.

# Próximo passo

[VM: desligar e o agente do QEMU](/s/wiki/doc/vm-desligar-e-o-agente-do-qemu-qW71fraiKB)
