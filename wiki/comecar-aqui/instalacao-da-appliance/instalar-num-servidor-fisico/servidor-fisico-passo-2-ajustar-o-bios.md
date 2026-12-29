# Servidor físico, passo 2: ajustar o BIOS

Algumas opções do BIOS fazem muita diferença no desempenho de um roteador. Esta página diz quais mudar e por quê, em linguagem direta.


:::info
**Em poucas palavras:** ligue a virtualização de E/S (VT-d), ponha o perfil de energia em desempenho máximo e desligue a economia de energia profunda.

:::

# O que mudar

Os nomes variam entre fabricantes; procure pelo nome parecido.

| Opção | Deixe | Por quê, em uma frase |
|-------|-------|-----------------------|
| **VT-d** (Intel) ou **IOMMU / AMD-Vi** (AMD) | ligado | permite entregar a placa de rede ao Prisma de forma segura |
| **Perfil de energia** (*Power Profile*, *System Profile*) | **Performance** | o processador fica sempre na velocidade máxima |
| **C-states** (C3, C6) e **C1E** | desligado | o processador não "cochila" entre um pacote e outro |
| **Turbo Boost** | ligado | os núcleos rodam o mais rápido que o servidor aguenta |
| **Hyper-Threading** | ligado | o Prisma sabe usar e separar os núcleos lógicos |
| **Sub-NUMA Clustering** ou **NPS** | desligado (1 por processador) | evita dividir a memória em pedaços pequenos |
| **SR-IOV** | ligado só se for usar | só serve para dividir uma placa entre VMs |

# Entendendo dois termos

**C-states** são modos de economia de energia: quando o processador fica ocioso por um instante, ele "dorme". Acordar leva alguns microssegundos, e num roteador isso aparece como pacotes perdidos quando chega uma rajada de tráfego.

**VT-d / IOMMU** é um recurso que controla o que cada placa pode acessar na memória. Com ele ligado, o Prisma usa o modo mais seguro de controlar a placa de rede. Sem ele, a caixa ainda funciona com a maioria das placas, mas sem essa proteção.

# Próximo passo

[Passo 3: onde encaixar a placa de rede](/s/wiki/doc/servidor-fisico-passo-3-onde-encaixar-a-placa-de-rede-XrbqZVH7wg)
