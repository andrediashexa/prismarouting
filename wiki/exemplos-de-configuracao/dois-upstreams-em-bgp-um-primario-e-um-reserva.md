# Dois upstreams em BGP, um primário e um reserva

Este exemplo atende um provedor com dois links de trânsito. O tráfego dos assinantes sai pelo primário e, se ele cair, passa sozinho para o reserva. O pool público é anunciado aos dois, com o caminho pelo reserva mais comprido, para que a internet prefira o primário na volta.


:::info
**Em poucas palavras:** a **saída** é decidida pela **preferência local** (200 no primário, 100 no reserva). A **volta** é decidida pelo **tamanho do caminho**: ao reserva, o pool vai com o seu AS repetido três vezes.

:::

# O cenário

* **Preferência local** (`local-preference`) é uma nota que a sua caixa dá às rotas recebidas: a maior ganha. Ela decide por onde o tráfego **sai**.
* **AS-path prepend** é repetir o seu AS no anúncio, para o caminho parecer mais longo. A internet prefere caminhos curtos, então isso decide por onde o tráfego **volta**.

Observe que as duas setas para os upstreams levam decisões diferentes: a ida pela nota, a volta pelo caminho.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Sua rede"]
        S["Assinantes<br/><small>100.64.0.0/22</small>"]
    end
    P(["<b>Prisma · AS 65000</b><br/><small>pool 203.0.113.0/28</small>"])
    subgraph inet["Internet"]
        A["Upstream A · AS 64500<br/><small>primário</small>"]
        R["Upstream B · AS 64501<br/><small>reserva</small>"]
    end
    S -- "enp1s0 · inside" --> P
    P == "enp2s0 · saída preferida (local-pref 200)<br/>pool anunciado normal" ==> A
    P -- "enp3s0 · só se A cair (local-pref 100)<br/>pool com 65000 repetido 3 vezes" --> R
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

A internet só passa a usar o caminho pelo B na volta se o caminho pelo A deixar de existir.

# A configuração completa

```
interface enp1s0
 description assinantes
 ipv4 address 100.64.0.1/22
 cgnat inside
 no shutdown
 exit
interface enp2s0
 description upstream-a
 ipv4 address 198.51.100.2/30
 cgnat outside
 no shutdown
 exit
interface enp3s0
 description upstream-b
 ipv4 address 192.0.2.2/30
 cgnat outside
 no shutdown
 exit
nat
 cgnat
  pool residencial
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/28
   block-size 512
   ports 1024 65535
   policy interleaved
   mode deterministic
   tcp-mss auto
   exit
  exit
 exit
! routing
router static
 203.0.113.0/28 next-hop blackhole description pool residencial
 exit
ip prefix-list POOL seq 10 permit 203.0.113.0/28
route-map A-ENTRADA permit 10
 set local-preference 200
 exit
route-map B-ENTRADA permit 10
 set local-preference 100
 exit
route-map A-SAIDA permit 10
 match ip address prefix-list POOL
 exit
route-map B-SAIDA permit 10
 match ip address prefix-list POOL
 set as-path prepend 65000 65000 65000
 exit
router bgp 65000
 bgp router-id 198.51.100.2
 neighbor 198.51.100.1 remote-as 64500
 neighbor 192.0.2.1 remote-as 64501
 address-family ipv4 unicast
  network 203.0.113.0/28
  neighbor 198.51.100.1 route-map A-ENTRADA in
  neighbor 198.51.100.1 route-map A-SAIDA out
  neighbor 198.51.100.1 maximum-prefix 10000
  neighbor 192.0.2.1 route-map B-ENTRADA in
  neighbor 192.0.2.1 route-map B-SAIDA out
  neighbor 192.0.2.1 maximum-prefix 10000
 exit-address-family
 exit
```

Não há rota default estática: ela vem dos dois vizinhos, e a de preferência local 200 vence. Se o seu upstream não manda a default, peça-a, ou acrescente `0.0.0.0/0 next-hop <endereço do upstream>` em `router static`.

# O que cada bloco faz

| Bloco | O que faz |
|-------|-----------|
| `interface enp1s0` / `enp2s0` / `enp3s0` | Assinantes (`cgnat inside`) e os dois enlaces de trânsito (`cgnat outside`) |
| `nat` > `cgnat` > `pool residencial` | O pool determinístico dos assinantes |
| `router static` com `blackhole` | A rota do pool, que dá ao BGP algo para anunciar |
| `ip prefix-list POOL` | Casa só o prefixo do pool |
| `route-map A-ENTRADA` / `B-ENTRADA` | Dão nota 200 ao que vem do A e 100 ao que vem do B |
| `route-map A-SAIDA` / `B-SAIDA` | Anunciam só o pool; ao B, com `set as-path prepend 65000 65000 65000` |
| `router bgp 65000` | Os dois vizinhos, o `network` do pool, os route-maps de entrada e saída e o limite de 10000 prefixos por vizinho (`maximum-prefix`) |

# O que trocar para o seu caso

| No exemplo | Troque por | Cuidado |
|------------|------------|---------|
| `enp2s0`, `enp3s0` | As placas dos dois enlaces | As duas levam `cgnat outside`; a placa de gerência nunca entra no CGNAT |
| `198.51.100.0/30`, `192.0.2.0/30` | O endereço de cada enlace | `.1` é o upstream e `.2` é a caixa |
| `65000`, `64500`, `64501` | O seu AS e o de cada upstream |         |
| `203.0.113.0/28` | O seu prefixo público | Endereço de documentação não sai na internet |
| `local-preference 200` / `100` | Qual enlace é o primário | O maior vence |
| Três repetições do AS | Quanto mais comprido o caminho pelo reserva | Três costumam bastar; mais que isso só arrisca o filtro do upstream |


:::warning
**Quem manda no que sai é o upstream, não a sua caixa.** O prefixo anunciado tem de ser o seu e de tamanho aceito pelo upstream (um `/24` ou maior costuma passar; um `/28`, quase nunca, na internet pública). Em produção, anuncie o bloco agregado que você tem registrado, e não só o pedaço do pool.

:::

# Como aplicar


1. Entre em `configure` e cole o bloco inteiro.
2. Rode `commit check`, depois `commit`. Com acesso remoto, use `commit confirmed 5`.
3. Rode `save` para gravar em disco.

# Como saber se deu certo

```
prisma> show interface terse
prisma> show cgnat pool
```

* `show interface terse` mostra as três placas `up`, com os endereços.
* `show cgnat pool` lista o pool `residencial`, no modo determinístico.
* O estado das duas sessões BGP e a tabela de rotas estão em [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ), com os comandos `show` de roteamento.


:::success
As duas sessões BGP estão estabelecidas, a rota default usada é a do upstream A, e ao derrubar o enlace A o tráfego dos assinantes passa para o B.

:::

# Ver também

* [CGNAT determinístico com um upstream em BGP](/s/wiki/doc/cgnat-deterministico-com-um-upstream-em-bgp-RmNBNKJmXq) — o mesmo cenário com um só enlace
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — vizinhos, políticas e filtros
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — cada campo do pool
