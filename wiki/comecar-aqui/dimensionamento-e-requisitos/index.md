# Dimensionamento e requisitos

Esta página diz quanto de máquina e quantos endereços públicos o seu caso exige. Leia antes de comprar hardware ou de fechar o bloco de IPv4. Para só a conta rápida (a máquina mínima, os endereços e o log), veja [Quanto de máquina e de IP eu preciso?](/s/wiki/doc/quanto-de-maquina-e-de-ip-eu-preciso-ZY3l1rJUUE). Aqui está o detalhe, com núcleos, memória e buffers.


:::info
**Em poucas palavras:** 6 GB de RAM é o piso de uma caixa que encaminha (16 GB se ela recebe a tabela BGP completa), a CPU precisa de SSE4.2, uma placa de rede basta e o disco precisa de 8 GB de raiz mais o volume de log.

:::

# Requisitos de máquina

| Recurso | Mínimo | Por quê |
|---------|--------|---------|
| RAM     | **6 GB** (8 GB recomendado) | Com menos, a caixa sobe e não encaminha: medido com 4 GB, o dataplane fica sem placa nenhuma |
| CPU     | **SSE4.2** | O binário do VPP (o motor de encaminhamento) assume SSE4.2 e usa AVX quando existe |
| Placas de rede | **1**  | Uma basta: a caixa entrega essa placa ao dataplane levando o endereço de gerência junto. Duas é o formato de uma appliance no rack |
| Disco   | **raiz de 8 GB, mais o volume de log** | O instalador nunca deixa a raiz com menos de 8 GB. O volume de log tem 30 GB por padrão e pode ser menor (ver [Endereços públicos, volume de log e o segmento de contadores](/s/wiki/doc/enderecos-publicos-volume-de-log-e-o-segmento-de-contadores-bfMwFydPbR)) |


:::warning
**CPU sem SSE4.2 não é um problema lento, é um problema mudo.** O VPP morre com `SIGILL` em milissegundos e, com `Restart=always`, o sintoma vira um laço de reinício que não diz nada sobre a causa. Por isso o self-test de boot confere o conjunto de instruções **antes** de olhar para o VPP.

:::

## Quanta RAM, medido

Medido durante a validação: com 2 GB a ISO reporta `Out of memory: Killed process (vpp)` com o VPP segurando apenas **19 MB residentes**. Ele não era o glutão, era a vítima escolhida. Instalado em disco o consumo cai, porque não há a sobreposição em RAM, mas o piso de uma caixa que encaminha é 6 GB.

Medido numa VM com 8 núcleos, depois do reboot que aplica o ajuste:

| RAM | O que a caixa faz |
|-----|-------------------|
| 4 GB | Sobe no perfil conservador, sem hugepages (as páginas grandes de memória do dataplane): o dataplane não recebe placa e **não encaminha nada** |
| 6 GB | Encaminha, com 1 GB de heap: cabem umas 2,7 milhões de sessões |
| 8 GB | Encaminha, com 2 GB de heap |

Até a versão 0.128 uma VM de 6 GB não subia o VPP. Desde a 0.129 ela sobe.

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [Endereços públicos, volume de log e o segmento de contadores](/s/wiki/doc/enderecos-publicos-volume-de-log-e-o-segmento-de-contadores-bfMwFydPbR) | A conta dos endereços públicos, o volume de log e o segmento de contadores |
| [Núcleos e memória: o que o dataplane usa](/s/wiki/doc/nucleos-e-memoria-o-que-o-dataplane-usa-qUuifj8ydO) | Os núcleos e a memória do dataplane, por estrutura |
| [Quantas placas de rede](/s/wiki/doc/quantas-placas-de-rede-IMujEy2xrl) | Uma ou duas placas, e o que muda na gerência |
| [Filas e MTU que a caixa lê da placa](/s/wiki/doc/filas-e-mtu-que-a-caixa-le-da-placa-ZTM1Qchc1n) | O que o relatório de boot diz sobre filas e MTU de cada placa |
| [IOMMU: com ou sem, e o que muda](/s/wiki/doc/iommu-com-ou-sem-e-o-que-muda-rnAflODwzd) | Que driver a placa recebe, e o que fazer quando a entrega falha |
| [O kernel e o hardware que ele reconhece](/s/wiki/doc/o-kernel-e-o-hardware-que-ele-reconhece-zamndLb6E9) | O que o kernel da caixa traz e como ele é atualizado |
| [Memória para a tabela BGP completa](/s/wiki/doc/memoria-para-a-tabela-bgp-completa-9MV4f5vH3Y) | Quanta RAM a mais o roteamento pede com tabela cheia |

# Como saber se deu certo

Depois de instalar, olhe o console:

* O self-test reporta RAM, conjunto de instruções, VPP, contadores de reinício, estado do tuning, FRR e pools configurados.
* Ele também confere **os núcleos**: se o dataplane está nos núcleos que o plano dele nomeia e se o kernel está isolando esses núcleos. E diz quantos sobraram para o plano de controle.
* Ele **distingue aviso de falha** e sempre sai com código zero, porque um diagnóstico não pode derrubar o boot.
* O contador de reinícios importa mais do que parece. Um serviço em laço pode estar "ativo" no instante em que você olha, e só `NRestarts` conta a história.


:::success
Self-test dizendo pronto, sem aviso de instrução ausente e sem contador de reinício subindo: a máquina está dimensionada para o que você pediu dela.

:::

# Ver também

* [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7): a configuração depois que o hardware está certo
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6): onde `block-size` e o modo são escolhidos
* [Ampliar capacidade sem derrubar assinantes](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u): quando a conta acima mudar
