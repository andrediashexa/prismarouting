# VM: memória e processador

Esta página diz quanta memória e que processador dar à VM, e o que a caixa ajusta sozinha quando o processador virtual não tem páginas de 1 GB.

# Memória e processador

| Recurso | O que pedir | O que acontece se faltar |
|---------|-------------|--------------------------|
| RAM     | **6 GB no mínimo, 8 GB recomendado** | Com 4 GB a caixa sobe no perfil conservador, sem hugepages, e o dataplane não recebe placa nenhuma: `show interface` só mostra `local0` e nada é encaminhado |
| Instruções do processador | **SSE4.2** (AVX2 é aproveitado quando existe) | Sem SSE4.2 o dataplane morre na partida, em laço. O autoteste de boot confere o processador **antes** de olhar para o dataplane e diz o que falta |
| Páginas de 1 GB (`pdpe1gb`) | Desejável, não obrigatório | A caixa cai para páginas de 2 MB sozinha (veja abaixo) |

**Hugepages** são páginas grandes de memória: o processador trabalha menos para encontrar cada pacote. O dataplane guarda nelas os pacotes e as sessões.

Medido numa VM com 8 núcleos, depois do segundo boot, que é o que aplica o ajuste:

| RAM da VM | O que a caixa faz |
|-----------|-------------------|
| 4 GB      | Sobe, não encaminha |
| 6 GB      | Encaminha, com 1 GB de heap: cabem umas 2,7 milhões de sessões |
| 8 GB      | Encaminha, com 2 GB de heap |


:::warning
**O primeiro boot ainda não é o boot definitivo.** Hugepages e isolamento de núcleos vêm da linha de comando do kernel, então só valem a partir do boot seguinte. Uma VM avaliada no primeiro boot está no perfil conservador e não diz nada sobre o que a caixa faz.

:::

## O modelo de processador conta

O modelo genérico `qemu64` do QEMU não tem SSE4.2. Dê à VM o processador do hospedeiro, ou um modelo que tenha SSE4.2.

# Processador sem páginas de 1 GB

Muitos modelos de processador virtual não expõem páginas de 1 GB. É o caso do modelo padrão de uma VM no Proxmox. A caixa lê isso no boot e ajusta três coisas:

| O que ela ajusta | Por quê |
|------------------|---------|
| Reserva as hugepages em páginas de **2 MB** em vez de 1 GB | Pedir páginas de 1 GB a um processador que não as tem não reserva nada, em silêncio |
| Mantém o número de páginas que calculou, mesmo contra o ajuste que o pacote do dataplane traz de fábrica | Aquele ajuste, numa caixa de 2 MB, encolheria a reserva depois do boot e o dataplane não subiria |
| Endereça a placa por endereço físico | Numa caixa de 2 MB é o único modo em que o dataplane consegue usar a placa |

Não há nada a configurar. Desde a versão 0.120 uma VM sem páginas de 1 GB sobe e encaminha. Antes disso ela subia sem dataplane.

# Próximo passo

[VM: placas de rede virtuais](/s/wiki/doc/vm-placas-de-rede-virtuais-2YlKcsEaVa)
