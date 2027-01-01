# Servidor físico, passo 1: o hardware certo

O que o servidor precisa ter para o Prisma Routing render bem. Se você já tem o servidor, use esta página como checklist.

# O que conferir

| Peça | Recomendado | Mínimo aceito |
|------|-------------|---------------|
| Processador | Intel Xeon ou AMD EPYC, 8 núcleos ou mais | qualquer x86 de 64 bits com **SSE4.2** |
| Memória | **16 GB** ou mais | 6 GB          |
| Placa de rede para o tráfego | Intel **X520**, **X710** ou **E810**, ou Mellanox **ConnectX-3**, a partir da versão 0.164.0. A NVIDIA ConnectX-4 ou mais nova deve funcionar, mas ainda não foi testada | qualquer placa reconhecida pelo Debian 12 |
| Porta de gerência | uma porta separada (a da placa-mãe serve) | opcional      |
| Disco | SSD de 64 GB; dois, se quiser espelho | 40 GB         |
| Acesso remoto | IPMI, iDRAC ou iLO | monitor e teclado |

# Por que cada item importa

* **Núcleos:** o Prisma reserva um núcleo inteiro para cada *worker*, que é a parte que encaminha os pacotes. Mais núcleos, mais workers, mais tráfego.
* **Memória:** as sessões de CGNAT ficam na memória. Abaixo de 6 GB a caixa liga, mas não encaminha nada.
* **SSE4.2:** é um conjunto de instruções do processador. Sem ele o encaminhamento nem inicia. Qualquer servidor dos últimos dez anos tem.
* **Placa de rede:** as placas da lista têm drivers maduros para o motor de encaminhamento do Prisma. Placa de desktop funciona, mas rende menos.
* **Porta de gerência:** o Prisma toma para si todas as portas de tráfego. A porta de gerência é a única que fica livre para você acessar a caixa por SSH.

O tamanho exato para o seu número de assinantes está em [Quanto de máquina e de IP eu preciso?](/s/wiki/doc/quanto-de-maquina-e-de-ip-eu-preciso-ZY3l1rJUUE)

# Próximo passo

[Passo 2: ajustar o BIOS](/s/wiki/doc/servidor-fisico-passo-2-ajustar-o-bios-toBvea9I61)
