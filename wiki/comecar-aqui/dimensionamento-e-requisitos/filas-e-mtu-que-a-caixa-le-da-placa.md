# Filas e MTU que a caixa lê da placa

Esta página explica o que o ajuste de boot pergunta a cada placa (quantas filas ela tem e qual a MTU máxima) e como ler o que o relatório de boot diz sobre isso.


:::info
**Em poucas palavras:** a caixa lê a placa antes de escrever a configuração dela. Se a placa limita a caixa, o relatório de boot diz, numa linha por placa.

:::

# Filas: quantos workers recebem pacotes

Os **workers** são os núcleos que o dataplane usa para processar pacotes. Cada fila da placa entrega pacotes a um worker.

O ajuste de boot pergunta **à placa** quantas filas ela tem, em vez de deduzir do processador. Antes ele pedia uma fila por worker. Numa placa virtual, que tem **uma** fila, isso fazia o dispositivo ser recusado: a caixa subia dona de uma placa que não conseguia iniciar. Hoje o número de filas é corrigido a partir da placa.

**O limite é dito, não aplicado em silêncio.** Uma fila com sete workers significa um worker recebendo pacotes. Isso é uma fração da capacidade que aquele processador teria. Esconder o corte trocaria uma caixa que não sobe por uma caixa lenta sem explicação.

# MTU: com que tamanho as interfaces começam

A **MTU** é o maior pacote que uma interface aceita. Ela também é lida da placa e **corrigida**.

* Desde a 0.152.1 toda interface sem `mtu` começa em **1500**, o padrão da caixa. Antes começava nos 9000 do próprio VPP, e com isso o `tcp-mss auto` dava 8960 e não rebaixava nada num caminho de 1500.
* Uma placa que não aceita nem o padrão recusa o dispositivo: a porta fica em erro e não encaminha nada.
* Por isso, quando alguma placa reivindicada tem máximo abaixo de 1500, a caixa faz as interfaces começarem no **menor máximo** entre as placas que ela reivindica.
* O valor vale para todas. Numa caixa com uma placa de 1400 ao lado de uma de 9000, a de 9000 também começa em 1400. `mtu <n>` no bloco da interface sobe aquela porta depois.


:::info
**Uma caixa instalada antes da 0.152.1 continua em 9000.** A atualização escreve `mtu 9000` em toda interface da configuração salva que não tinha `mtu` e deixa o arquivo `/etc/prisma-routing/mtu-9000-kept`. Com ele, o ajuste de boot não escreve `default-mtu` nenhum, como antes.

:::

# Como ler o relatório de boot

**Máquina de oito núcleos com uma placa virtual** `**enp1s0**` **de máximo 1500:**

```
# NIC queues, enp1s0: 1, and this box has 7 worker(s). Capped at 1: only that many workers receive packets, so expect a fraction of the forwarding this CPU could do.
# interfaces start at: 1500, this box's default. 'mtu <n>' under
```

**Placa de máximo 1400:** aparece a linha dela e o parágrafo começa no máximo da placa:

```
# NIC max MTU, enp1s0: 1400, below the box's default of 1500
```

seguida de um parágrafo que começa com `# interfaces start at: 1400` e diz por que aquele valor vale para todas as placas.

**Caixa instalada antes da 0.152.1:**

```
# interfaces start at: VPP's 9000, kept on a box installed before
```

**Placa com filas de sobra** recebe uma linha curta. Placa que aguenta o padrão **não** ganha linha de MTU nenhuma:

```
# NIC queues, enp1s0: 8, enough for 7 worker(s)
```

**Quando a caixa não consegue ler as filas da placa**, ela diz isso:

```
# NIC queues, enp1s0: could not be read, so this asks for 7, one per worker. A card with fewer will refuse the device.
```


:::warning
Nesse caso ela volta a pedir uma fila por worker, que é o número que falhava. Uma caixa prestes a recusar a própria placa não pode ter a mesma cara de uma caixa saudável.

:::

Uma caixa **sem** placa de dataplane não fala em fila nenhuma: contagem de fila não é fato sobre uma máquina que não tem placa para contar.

# Ver também

* [VM: MTU e filas da placa virtual](/s/wiki/doc/vm-mtu-e-filas-da-placa-virtual-oKkWxDpA25): como ligar várias filas no hipervisor
* Volte para [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s)
