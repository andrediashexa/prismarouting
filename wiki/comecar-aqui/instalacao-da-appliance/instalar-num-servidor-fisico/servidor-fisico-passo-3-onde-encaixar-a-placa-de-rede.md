# Servidor físico, passo 3: onde encaixar a placa de rede

Num servidor com dois processadores, o slot onde a placa de rede fica muda o desempenho. Esta página explica o porquê e como escolher.


:::info
**Em poucas palavras:** use um slot PCIe x8 ou maior, e ponha todas as placas de tráfego ligadas ao mesmo processador.

:::

# Por que o slot importa

Num servidor com dois processadores, cada um tem a **sua** memória e os **seus** slots PCIe. Esse arranjo se chama **NUMA**. Um processador consegue usar a memória e os slots do outro, mas paga um pedágio: o dado atravessa uma ponte entre os dois.

O Prisma sabe disso. Ele põe os workers no processador onde a placa está ligada, para nenhum pacote pagar o pedágio. Para isso funcionar:


1. **Todas as placas de tráfego no mesmo processador.** Com placas em processadores diferentes, metade do tráfego atravessa a ponte.
2. **Memória em todos os canais desse processador.** É nessa memória que ficam as sessões e os pacotes.
3. **Slot PCIe x8 ou maior** (Gen3 ou mais nova). Um slot x4 limita uma placa de 10 ou 25 Gb de duas portas.

# Como descobrir qual slot é de qual processador

* O **manual da placa-mãe** tem um desenho com essa informação; procure por "CPU1" e "CPU2" junto dos slots.
* Depois de instalado, o próprio Prisma mostra em qual processador cada placa ficou, no comando `show system tuning advice`.

Servidor com um processador só? Basta usar um slot x8 ou maior.

# Próximo passo

[Passo 4: gravar a ISO e instalar](/s/wiki/doc/servidor-fisico-passo-4-gravar-a-iso-e-instalar-fvbqJOGsC5)
