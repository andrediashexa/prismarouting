# CGNAT BPA com coletor IPFIX

Este exemplo atende um provedor com mais assinantes do que endereços públicos. O pool entrega blocos de portas sob demanda, e cada alocação é exportada para um coletor, que é a prova de quem usava qual porta.


:::info
**Em poucas palavras:** pool em `mode bpa` (blocos alocados sob demanda) com exportação **IPFIX** ligada. Cada assinante começa com 64 portas e cresce até 512; o coletor recebe um registro por bloco alocado e liberado.

:::

# O cenário

* **BPA** (*Bulk Port Allocation*) entrega blocos de portas conforme o assinante precisa, em vez de calcular por fórmula.
* **IPFIX** é o formato dos registros que a caixa envia; o **coletor** é o servidor que os recebe e guarda.

Observe a seta tracejada para o coletor: é ela que, no BPA, guarda a prova de quem usava cada porta.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Sua rede"]
        S["Assinantes<br/><small>100.64.0.0/22</small>"]
    end
    P(["<b>Prisma</b><br/><small>pool dinâmico<br/>203.0.113.0/29</small>"])
    C[("Coletor IPFIX<br/><small>192.0.2.50</small>")]
    subgraph inet["Internet"]
        U["Upstream<br/><small>198.51.100.1</small>"]
    end
    S -- "enp1s0 · inside" --> P
    P -- "enp2s0 · outside<br/>endereço público + porta do bloco" --> U
    P -. "IPFIX por UDP: 1 registro<br/>por bloco alocado e liberado" .-> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class C ext
```

Cada assinante começa com 64 portas e recebe outro bloco só quando enche o que tem, até 8 blocos (512 portas). Os blocos livres voltam para o pool, e é por isso que 8 endereços públicos atendem 1.022 assinantes.

# A configuração completa

```
interface enp1s0
 description assinantes
 ipv4 address 100.64.0.1/22
 cgnat inside
 no shutdown
 exit
interface enp2s0
 description upstream
 ipv4 address 198.51.100.2/30
 cgnat outside
 no shutdown
 exit
nat
 cgnat
  logging udp 192.0.2.50 src 198.51.100.2
  logging enable
  pool dinamico
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/29
   block-size 64
   max-blocks 8
   ports 1024 65535
   policy interleaved
   mode bpa
   tcp-mss auto
   exit
  exit
 exit
! routing
router static
 0.0.0.0/0 next-hop 198.51.100.1 description upstream
 203.0.113.0/29 next-hop blackhole description pool dinamico
 exit
router bgp 65000
 bgp router-id 198.51.100.2
 neighbor 198.51.100.1 remote-as 64500
 neighbor 198.51.100.1 maximum-prefix 10000
 address-family ipv4 unicast
  network 203.0.113.0/29
 exit-address-family
 exit
```

# O que cada bloco faz

| Bloco | O que faz |
|-------|-----------|
| `interface enp1s0` / `enp2s0` | Assinantes (`cgnat inside`) e upstream (`cgnat outside`) |
| `logging udp 192.0.2.50 src 198.51.100.2` | Para onde vão os registros IPFIX e com que endereço de origem a caixa os envia |
| `logging enable` | Liga a exportação |
| `pool dinamico` | `mode bpa` com degraus de 64 portas (`block-size 64`) e no máximo 8 blocos por assinante (`max-blocks 8`) |
| `router static` | A default pelo upstream e a rota `blackhole` do pool, que dá ao BGP algo para anunciar |
| `router bgp 65000` | A sessão com o upstream, que anuncia o pool `203.0.113.0/29`, com `maximum-prefix 10000` como proteção |

# O que trocar para o seu caso

| No exemplo | Troque por | Cuidado |
|------------|------------|---------|
| `192.0.2.50` | O endereço do seu coletor IPFIX | Tem de ser alcançável a partir da caixa; `src` é o endereço da caixa que o coletor vê, e é obrigatório |
| `203.0.113.0/29` | O seu prefixo público | `203.0.113.0/29` é endereço de documentação |
| `block-size 64`, `max-blocks 8` | O piso e o teto de portas por assinante | O assinante vai de 64 a 512 portas; abaixo de 256 portas fixas, aplicações com muitas conexões começam a esbarrar |
| `interface`, redes, AS | Como no [exemplo determinístico](/s/wiki/doc/cgnat-deterministico-com-um-upstream-em-bgp-RmNBNKJmXq) | A placa de gerência nunca entra no CGNAT |


:::warning
**Sem coletor, um pedido judicial fica sem resposta.** No modo `bpa` a caixa decide na hora qual bloco cada assinante recebe, e o registro exportado é a única prova. O `commit` **não** avisa se a exportação não está configurada: um pool `bpa` sem ela é aceito em silêncio.

:::


:::info
Em vez de UDP, o transporte TCP (`logging tcp <ip-do-coletor>`, dentro de `cgnat`) evita perder registro quando o coletor cai.

:::

# Como aplicar


1. Entre em modo de configuração com `configure` e cole o bloco inteiro.
2. Rode `commit check`, depois `commit`. Com acesso remoto, use `commit confirmed 5`.
3. Rode `save` para gravar em disco.

# Como saber se deu certo

```
prisma> show cgnat pool
prisma> show cgnat logging
```

* `show cgnat pool` lista o pool `dinamico` em modo `bpa`, com a faixa de portas por assinante (de 64 a 512).
* `show cgnat logging` mostra o estado da exportação e para onde ela vai: `state enabled` e o endereço do coletor. Se não estiver habilitada, é o primeiro lugar a olhar.


:::success
`show cgnat logging` diz `state enabled` e o coletor está recebendo um registro por bloco alocado e liberado.

:::

# Ver também

* [Configurar o CGNAT passo a passo](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7) — a configuração em passos, com a tela de cada um e o modo dinâmico
* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) — o formato dos registros
* [Onde vão os registros: coletor, transporte e guarda](/s/wiki/doc/onde-vao-os-registros-coletor-transporte-e-guarda-0IG3JJOswC) — o coletor, o transporte e a guarda
