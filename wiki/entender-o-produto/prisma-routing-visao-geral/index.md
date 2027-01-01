# Prisma Routing — visão geral

O Prisma Routing é um roteador por software com CGNAT embutido. Esta página diz o que o produto é, do que é feito e o que ele deliberadamente não faz, para quem está avaliando ou precisa explicar a caixa a alguém.


:::info
**Em poucas palavras:** um appliance Debian, instalado a partir de uma ISO, que encaminha pacotes com **VPP/DPDK**, roteia com **FRR** e faz CGNAT dando a cada assinante um **bloco de portas**. O log cai para um registro por bloco (BPA) ou para zero (determinístico).

:::

# Do que é feito

* **VPP/DPDK** é o **plano de dados** (*dataplane*): a parte que encaminha e traduz cada pacote, em alta velocidade.
* **FRR** é o **plano de controle**: a parte que conversa os protocolos de roteamento (BGP, OSPF, IS-IS) e decide as rotas.
* Tudo é entregue como **appliance Debian**, instalável a partir de uma ISO.

O diferencial é o **CGNAT por bloco de portas**. Em vez de registrar cada fluxo NAT, a caixa dá a cada assinante um **bloco contíguo de portas**. Isso reduz o log de terabytes para:

* um registro por bloco com **BPA** (*Bulk Port Allocation*, blocos alocados sob demanda);
* **zero** com o **determinístico** (bloco calculado por fórmula).

# Por que bloco de portas

O Marco Civil (Lei 12.965/2014) exige um ano de guarda de registros de conexão. Log por fluxo em CGNAT gera um volume impraticável.

Esta caixa **exporta** os registros e não guarda nenhum. Quem guarda pelo ano é o **coletor** (o servidor externo que recebe e arquiva os registros). Você escolhe a forma por pool:

| Modo | Como o bloco sai | O que é exportado |
|------|------------------|-------------------|
| **Determinístico** (`mode deterministic`) | O endereço público e o bloco são *calculados* a partir da definição do pool | Nada: não existe evento de alocação. Exceção: os blocos de uma `reserve`, que a fórmula não produz, são exportados um a um |
| **BPA** (`mode bpa`) | Alocado dinamicamente, sob demanda e em degraus | Um registro IPFIX por alocação e por liberação (RFC 8158), não por fluxo |

No determinístico, a prova entregue a uma autoridade é *"o algoritmo, mais a configuração vigente naquele instante"*. Por isso a caixa mantém uma trilha datada da configuração.

BPA é só o modo dinâmico: o determinístico não é um tipo de BPA. Os dois juntos são o *CGNAT por bloco de portas*.

# Além do CGNAT de IPv4

* [**NAT64**](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd): assinantes só IPv6 saindo pelo mesmo espaço público, nos mesmos blocos de portas.
* **Terminação PPPoE**: a caixa termina assinantes PPPoE, autenticados por RADIUS e traduzidos pelo CGNAT.
* **Monitoramento** por SNMP.
* Uma [API gRPC de gerência](/s/wiki/doc/api-de-gerencia-grpc-para-quem-integra-TCbE6aUHgs), desligada por padrão, que permite a um sistema externo configurar e ler a caixa pelas mesmas regras da VTY.

# Dimensionamento em uma linha

* 200 mil assinantes em modo determinístico com blocos de 512 portas exigem um `/21` de IPv4 público. BPA com sobreassinatura precisa de bem menos.
* O mínimo é **6 GB de RAM** (8 recomendados) e uma CPU com **SSE4.2**. Abaixo de 6 GB a caixa sobe e não encaminha nada.
* A memória que o CGNAT recebe para sessões é um número que você define.

# Páginas desta parte

| Página | Responde |
|--------|----------|
| [Arquitetura: o que roda em cada contêiner](/s/wiki/doc/arquitetura-o-que-roda-em-cada-conteiner-853kNCZ9ao) | Como dataplane, roteamento, gerência e sistema base se dividem na caixa |
| [Estado de cada componente e o que não existe](/s/wiki/doc/estado-de-cada-componente-e-o-que-nao-existe-MPdymz6UMl) | O que já foi verificado, o que não foi medido e as ausências deliberadas |

O projeto permanece em `0.x.x` até ser declarado pronto para produção. Mudanças incompatíveis são permitidas e vêm anunciadas.

# Ver também

* [Determinístico e BPA — conceitos e mapeamento](/s/wiki/doc/deterministico-e-bpa-conceitos-e-mapeamento-uh9nF6sRaa) — a aritmética por trás
* [Alta disponibilidade](/s/wiki/doc/alta-disponibilidade-Zc1pBKocic) — o par, o que a troca preserva e o que ela derruba
* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s) — RAM, CPU e endereços públicos para o seu caso
* [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7) — onde isso vira uma máquina no ar
