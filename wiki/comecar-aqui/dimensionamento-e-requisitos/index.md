# Dimensionamento e requisitos

Quanto de máquina e quantos endereços públicos o seu caso exige. Leia antes de comprar hardware ou de fechar o bloco de IPv4. Para só a conta rápida, a máquina mínima, os endereços e o log, veja [Quanto de máquina e de IP eu preciso?](/s/wiki/doc/quanto-de-maquina-e-de-ip-eu-preciso-ZY3l1rJUUE); esta página é o detalhe, com núcleos, memória e buffers.

# Requisitos de máquina

| Recurso | Mínimo | Por quê |
|---------|--------|---------|
| RAM     | **6 GB** (8 GB recomendado) | com menos, a caixa sobe e não encaminha: medido com 4 GB, o dataplane fica sem placa nenhuma |
| CPU     | **SSE4.2** | o binário do VPP assume SSE4.2 e usa AVX quando existe |
| Placas de rede | **1**  | uma basta, e a caixa entrega essa mesma placa ao dataplane levando o endereço de gerência junto; duas é o formato de uma appliance no rack |
| Disco   | **raiz de 8 GB, mais o volume de log** | o instalador nunca deixa a raiz com menos de 8 GB; o volume de log tem 30 GB por padrão e pode ser menor (seção *Volume de log*) |


:::warning
**CPU sem SSE4.2 não é um problema lento, é um problema mudo.** O VPP morre com `SIGILL` em milissegundos e, com `Restart=always`, o sintoma vira um laço de reinício que não diz nada sobre a causa. Por isso o self-test de boot confere o conjunto de instruções **antes** de olhar para o VPP.

:::

Medido durante a validação: com 2 GB a ISO reporta `Out of memory: Killed process (vpp)` com o VPP segurando apenas **19 MB residentes** — ele não era o glutão, era a vítima escolhida. Instalado em disco o consumo cai, porque não há a sobreposição em RAM, mas o piso de uma caixa que encaminha é 6 GB, pelo motivo da tabela acima.


:::warning
**Abaixo de 6 GB a caixa não encaminha.** Numa VM de 4 GB ela sobe no perfil conservador, sem hugepages, e o dataplane não recebe placa nenhuma.

:::

Medido numa VM com 8 núcleos, depois do reboot que aplica o ajuste:

| RAM | O que a caixa faz |
|-----|-------------------|
| 4 GB | sobe no perfil conservador, sem hugepages: o dataplane não recebe placa e **não encaminha nada** |
| 6 GB | encaminha, com 1 GB de heap: cabem umas 2,7 milhões de sessões |
| 8 GB | encaminha, com 2 GB de heap |

Até a versão 0.128 uma VM de 6 GB não subia o VPP; desde a 0.129 ela sobe.

# Quantas placas de rede

**Uma placa já serve, e é assim que a maioria das pessoas conhece este produto:** uma máquina virtual com uma placa virtual. O dataplane fica com a porta e o endereço de gerência vai junto, para a interface que o dataplane mantém emparelhada com ela do lado do Linux. A caixa deixa de ser alcançada *ao lado* do dataplane e passa a ser alcançada *através* dele, com o mesmo MAC, então nada do outro lado do cabo precisa reaprender.

**Duas placas é o formato de uma appliance no rack**, e a diferença não é desempenho: é onde fica a gerência. A caixa reivindica todas as placas menos a que foi respondida como rede de gerência na instalação, e nunca a última. Com duas e uma gerência respondida, a gerência fica **ao lado** do dataplane: reiniciar o dataplane não derruba a sua sessão. Com uma só, a gerência passa **através** do dataplane, e reiniciá-lo — ou reiniciar a caixa — derruba a sessão junto; a caixa volta a ser alcançável quando o dataplane sobe, sem ninguém digitar nada no console.

| Placas | O que a caixa faz | O que você paga |
|--------|-------------------|-----------------|
| 1      | entrega a placa ao dataplane e leva o endereço de gerência para o par | reiniciar o dataplane derruba a sessão de gerência até ele voltar |
| 2 ou mais, com gerência respondida na instalação | fica com todas menos a de gerência | nada            |
| 2 ou mais, com gerência `none` | fica com todas; o endereço de gerência, se houver, vai para o par da placa que o carregava | o mesmo da caixa de uma placa |

## Placa acrescentada com a caixa ligada

Uma placa posta na máquina com a caixa rodando — numa máquina virtual, uma placa acrescentada pelo hipervisor — encaminha **na hora**, sem reiniciar nada, se a regra do boot a reivindicaria. Ela entra com o nome que o Linux deu a ela, configura-se na VTY como qualquer outra, e `show interface` avisa que ela está num modo provisório. `system dataplane restart`, na janela que você escolher, passa essa placa para o modo definitivo: custa as sessões de todos os assinantes e alguns segundos sem encaminhar, e a tela diz isso antes de agir.

## A placa precisa ser um dispositivo PCI

O dataplane pega a porta pelo endereço PCI dela. Uma interface que **não** tem endereço PCI não pode ser entregue: `lo`, uma bridge, um bond e um veth não têm. Nesse caso a caixa escreve `no-pci` no arquivo do dataplane, sobe, roteia, responde - e não encaminha nada. O autoteste de boot diz isso em vez de deixar você descobrir pelo contador parado.

## A caixa lê a placa antes de escrever a configuração dela

O ajuste de boot pergunta **à placa** quantas filas ela tem e qual é a MTU máxima dela, em vez de deduzir do processador. Antes ele pedia uma fila por worker, e numa placa virtual, que tem **uma** fila, isso fazia o dispositivo ser recusado: a caixa subia dona de uma placa que não conseguia iniciar. O número de filas é corrigido a partir da placa.

A MTU também é lida e **corrigida**. Desde a 0.152.1 toda interface sem `mtu` começa em **1500**, o padrão da caixa — antes começava nos 9000 do próprio VPP, e com isso o `tcp-mss auto` dava 8960 e não rebaixava nada num caminho de 1500. Uma placa que não aceita nem o padrão recusa o dispositivo: a porta fica em erro e não encaminha nada. Por isso, quando alguma placa reivindicada tem máximo abaixo de 1500, a caixa faz as interfaces começarem no **menor máximo** entre as placas que ela reivindica. O valor vale para todas: numa caixa com uma placa de 1400 ao lado de uma de 9000, a de 9000 também começa em 1400, e `mtu <n>` no bloco da interface sobe aquela porta depois.

O relatório de boot diz o que ele encontrou, uma linha por placa. Numa máquina de oito núcleos com uma placa virtual `enp1s0` de máximo 1500:

```
# NIC queues, enp1s0: 1, and this box has 7 worker(s). Capped at 1: only that many workers receive packets, so expect a fraction of the forwarding this CPU could do.
# interfaces start at: 1500, this box's default. 'mtu <n>' under
```

Com uma placa de máximo 1400, aparece a linha dela e o parágrafo começa no máximo da placa:

```
# NIC max MTU, enp1s0: 1400, below the box's default of 1500
```

seguida de um parágrafo que começa com `# interfaces start at: 1400` e diz por que aquele valor vale para todas as placas.

**Uma caixa instalada antes da 0.152.1 continua em 9000.** A atualização escreve `mtu 9000` em toda interface da configuração salva que não tinha `mtu` e deixa o arquivo `/etc/prisma-routing/mtu-9000-kept`; com ele, o ajuste de boot não escreve `default-mtu` nenhum, como antes, e o relatório diz:

```
# interfaces start at: VPP's 9000, kept on a box installed before
```

**O limite é dito, não aplicado em silêncio.** Uma fila com sete workers significa um worker recebendo pacotes, e isso é uma fração da capacidade que aquele processador teria — é informação de dimensionamento, e esconder o corte trocaria uma caixa que não sobe por uma caixa lenta sem explicação.

Placa com filas de sobra recebe uma linha curta, e placa que aguenta o padrão **não** ganha linha de MTU nenhuma:

```
# NIC queues, enp1s0: 8, enough for 7 worker(s)
```

E quando a caixa não consegue ler as filas da placa, ela **diz isso**, porque é exatamente esse o estado em que o defeito morava:

```
# NIC queues, enp1s0: could not be read, so this asks for 7, one per worker. A card with fewer will refuse the device.
```

Nesse caso ela volta a pedir uma fila por worker, que é o número que falhava. Uma caixa prestes a recusar a própria placa não pode ter a mesma cara de uma caixa saudável.

Uma caixa **sem** placa de dataplane não fala em fila nenhuma: contagem de fila não é fato sobre uma máquina que não tem placa para contar.

## IOMMU: com ou sem, e o que muda

Havendo IOMMU no firmware, a placa vai para o `vfio-pci`, que passa o dispositivo pela IOMMU - um defeito no dataplane não consegue escrever em memória que o dispositivo nunca recebeu. Sem IOMMU o `vfio-pci` carrega e recusa todo dispositivo, então a caixa usa `uio_pci_generic`, que **não tem essa proteção**, e **diz na tela** que está usando:

```
bind: no IOMMU groups on this box, so vfio-pci cannot take a device.
      Using uio_pci_generic, which has no IOMMU protection.
```

A escolha é feita onde dá para explicá-la, e não descoberta como um bind que falha sem motivo aparente. Ligue a IOMMU no firmware (`VT-d` na Intel, `AMD-Vi` na AMD) se a máquina tiver: é uma opção de firmware, não um ajuste do produto.

### Quando a entrega da placa falha, o conselho é o da **sua** caixa

Se a placa não aceitar o driver, a caixa diz em que estado ela ficou — e o estado pior de todos, placa sem driver nenhum, é dito por extenso:

```
bind: 0000:5e:00.0 did NOT bind to vfio-pci; it is on no driver at all now.
      The dataplane will start without it. 'dmesg' says why vfio-pci
      refused the device.
```

Depois disso vem o conselho, e ele é **diferente nas duas caixas**. Numa caixa com IOMMU:

```
      This box has IOMMU groups, so the kernel command line is not the
      cause: vfio-pci is being offered a device it will not take.
      Read this, on the box:
        /sys/bus/pci/devices/0000:5e:00.0/iommu_group
      A device with no group of its own cannot go, and a group whose
      other members are still held by host drivers cannot either.
```

E numa caixa sem IOMMU:

```
      This box has no IOMMU groups, which is why vfio-pci was not
      tried. uio_pci_generic needs a legacy INTx interrupt, and a
      device that has only MSI-X is refused. Enabling an IOMMU in the
      firmware and on the kernel command line is what makes vfio-pci
      available instead.
```

Por um tempo as duas caixas recebiam a mesma frase — *"numa caixa com IOMMU a causa costuma ser* `*intel_iommu=on*` *faltando na linha de comando"* —, e ela era falsa nas duas, em direções opostas. Na caixa com IOMMU, o parâmetro **já estava** lá, e o operador era mandado conferir uma linha de comando que estava certa, na única mensagem que ele recebe quando a appliance sobe sem encaminhar. Na caixa sem IOMMU a frase falava de outra máquina, e o parâmetro que ela cita não teria ajudado: aquele driver não usa IOMMU nenhuma.

# O kernel, e o hardware que ele reconhece

O kernel da caixa é o do Prisma Routing: o mesmo código e a mesma configuração do kernel do Debian, recompilados, e `uname -r` termina em `-prisma`. Ficam **fora** as classes de módulo que um roteador não usa: som, Wi-Fi, Bluetooth, NFC, captura de vídeo, joystick, tela sensível ao toque, rádio amador, CAN, 802.15.4, modem celular, FireWire, sensores industriais, placas de vídeo AMD e NVIDIA dedicadas e os drivers experimentais (*staging*).

**Toda placa de rede, todo controlador de disco e todo driver de virtualização,** `**vfio**` **e** `**uio**` **continuam.** Uma máquina cujo hardware de rede e de disco o Debian 12 reconhece é reconhecida aqui. Um kernel novo, inclusive uma correção de segurança dele, chega **na mídia de instalação** de uma versão nova, não pelo `apt` e não pelo pacote de atualização: o pacote troca os arquivos do produto e não traz kernel. Numa caixa já em serviço, isso significa reinstalar a partir da mídia, com o que [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) diz sobre o que a reinstalação apaga.

# Se a caixa vai receber a tabela BGP completa

6 GB é o piso de uma caixa que **não** carrega tabela cheia. Recebendo uma tabela IPv4 completa de um trânsito, o roteamento sozinho passa a ocupar cerca de **1,4 GB** de RAM. Medido com uma sessão e um milhão de prefixos: o `bgpd` ficou com \~840 MB e o `zebra` com \~550 MB, contra 37 MB somados numa caixa que só recebe rota padrão. Cada trânsito adicional com tabela cheia soma de novo, e IPv6 soma por cima.

| Cenário de peering | RAM só para o roteamento | Piso recomendado da máquina |
|--------------------|-------------------------:|----------------------------:|
| Só rota padrão     | \~40 MB                  | 6 GB                        |
| Uma tabela IPv4 cheia | \~1,4 GB                 | 16 GB                       |
| Dois trânsitos com tabela cheia, mais IPv6 | mais que isso            | 32 GB                       |

O dataplane reserva a maior parte da RAM em hugepages e, sem ajuste, deixa `máx(2, RAM/4)` GB para todo o resto; `system memory control-plane <GB>` muda esse número (seção *Memória por papel*). Numa caixa de 6 GB isso são 2 GB, e uma tabela cheia sozinha já ocupa quase tudo — por isso 8 GB já é apertado e 16 GB é o número sensato.


:::info
**Não existe limite de memória configurado para o roteamento, e isso é deliberado.** Um limite apertado não deixa o BGP mais lento: ele mata o `bgpd` no meio da convergência, o serviço reinicia cinco segundos depois, converge de novo e morre de novo. Quem protege a caixa é o outro lado — o dataplane está fora da escolha do OOM killer, de modo que, faltando memória, o que o kernel escolhe é o próprio processo de roteamento que cresceu, e a caixa continua encaminhando com o que já aprendeu. O self-test de boot diz na tela se essa proteção está valendo.

:::

As contas mais longas têm página própria:

| Página | O que traz |
|--------|------------|
| [Núcleos e memória: o que o dataplane usa](/s/wiki/doc/nucleos-e-memoria-o-que-o-dataplane-usa-qUuifj8ydO) | os núcleos e a memória do dataplane, por estrutura |
| [Endereços públicos, volume de log e o segmento de contadores](/s/wiki/doc/enderecos-publicos-volume-de-log-e-o-segmento-de-contadores-bfMwFydPbR) | a conta dos endereços públicos, o volume de log e o segmento de contadores |

# Como conferir

Depois de instalar, no console:

* o self-test reporta RAM, conjunto de instruções, VPP, contadores de reinício, estado do tuning, FRR e pools configurados;
* ele também confere **os núcleos**: se o dataplane está nos núcleos que o plano dele nomeia e se o kernel está isolando esses núcleos, e diz quantos sobraram para o plano de controle;
* ele **distingue aviso de falha** e sempre sai com código zero, porque um diagnóstico não pode derrubar o boot;
* o contador de reinícios importa mais do que parece: um serviço em laço pode estar "ativo" no instante em que você olha, e só `NRestarts` conta a história.


:::success
Self-test dizendo pronto, sem aviso de instrução ausente e sem contador de reinício subindo: a máquina está dimensionada para o que você pediu dela.

:::

# Ver também

* [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7) — a configuração depois que o hardware está certo
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — onde `block-size` e o modo são escolhidos
* [Ampliar capacidade sem derrubar assinantes](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u) — quando a conta acima mudar
