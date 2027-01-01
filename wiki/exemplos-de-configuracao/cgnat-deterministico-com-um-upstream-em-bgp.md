# CGNAT determinístico com um upstream em BGP

Este exemplo atende um provedor pequeno com assinantes em `100.64.0.0/22`, um bloco público `/28` e um upstream que fala BGP. O bloco de cada assinante sai de uma fórmula, então a caixa não precisa gravar registro de alocação nenhum.


:::info
**Em poucas palavras:** duas placas (assinantes e upstream), um pool em `mode deterministic`, a rota default para o upstream e o anúncio do pool em BGP para a resposta saber voltar.

:::

# O cenário

* **Determinístico** quer dizer que o endereço público e a faixa de portas de cada assinante são calculados por fórmula: o mesmo assinante sempre cai no mesmo lugar.
* **BGP** é o protocolo com que a caixa diz ao upstream "o pool `203.0.113.0/28` está aqui".

Observe que o tráfego sai pela rota default e volta porque a caixa anuncia o pool.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Sua rede"]
        S["Assinantes<br/><small>100.64.0.0/22</small>"]
    end
    P(["<b>Prisma · AS 65000</b><br/><small>pool residencial<br/>203.0.113.0/28</small>"])
    subgraph inet["Internet"]
        U["Upstream · AS 64500<br/><small>198.51.100.1</small>"]
    end
    S -- "enp1s0 · inside<br/>gateway 100.64.0.1" --> P
    P -- "enp2s0 · outside<br/>rota default" --> U
    P -. "BGP: anuncia 203.0.113.0/28" .-> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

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
 0.0.0.0/0 next-hop 198.51.100.1 description upstream
 203.0.113.0/28 next-hop blackhole description pool residencial
 exit
router bgp 65000
 bgp router-id 198.51.100.2
 neighbor 198.51.100.1 remote-as 64500
 neighbor 198.51.100.1 maximum-prefix 10000
 address-family ipv4 unicast
  network 203.0.113.0/28
 exit-address-family
 exit
```

# O que cada bloco faz

| Bloco | O que faz |
|-------|-----------|
| `interface enp1s0` | A placa dos assinantes, com o gateway deles (`100.64.0.1/22`), lado de dentro do CGNAT (`cgnat inside`) |
| `interface enp2s0` | A placa do upstream, lado de fora (`cgnat outside`) |
| `pool residencial` | Traduz `100.64.0.0/22` para `203.0.113.0/28`, com 512 portas por assinante, das portas 1024 a 65535, `policy interleaved` e `mode deterministic`. `tcp-mss auto` ajusta o tamanho dos segmentos TCP |
| `router static` | A default para o upstream e a rota `blackhole` do pool, que só dá ao BGP algo para anunciar |
| `router bgp 65000` | A sessão com o upstream (AS 64500), o anúncio do pool e o limite de 10000 prefixos (`maximum-prefix`) |
| Linhas que começam com `!` | Comentário |

# O que trocar para o seu caso

| No exemplo | Troque por | Cuidado |
|------------|------------|---------|
| `enp1s0`, `enp2s0` | Os nomes das suas placas (`show interface terse`) | **A placa de gerência nunca entra no CGNAT**, nem como `inside` nem como `outside` |
| `100.64.0.0/22`, `100.64.0.1/22` | A rede que o seu BNG ou OLT entrega aos assinantes, e o gateway deles | `100.64.0.0/10` é o espaço reservado para isso |
| `203.0.113.0/28` | O seu prefixo público, que **não** pode estar configurado em placa nenhuma | `203.0.113.0/28` é endereço de documentação: não sai na internet |
| `198.51.100.0/30` | O enlace com o seu upstream | `.1` é o upstream e `.2` é a caixa |
| `65000`, `64500` | O seu AS e o do upstream | O `maximum-prefix` protege a caixa de um vizinho que vaza a tabela inteira |
| `block-size 512` | Portas por assinante, potência de dois | 512 atende uso residencial comum; a conta de quantos endereços você precisa está em [Quanto de máquina e de IP eu preciso?](/s/wiki/doc/quanto-de-maquina-e-de-ip-eu-preciso-ZY3l1rJUUE) |


:::info
Se o upstream não fala BGP e prefere uma rota estática para o pool, tire o bloco `router bgp` e a rota `blackhole`. Peça a ele uma rota para `203.0.113.0/28` com próximo salto `198.51.100.2`.

:::

# Como aplicar


1. Entre em modo de configuração com `configure` e cole o bloco inteiro. As linhas que começam com `!` são comentário.
2. Rode `commit check`: valida sem aplicar e diz o que mudaria.
3. Rode `commit` para aplicar. Se está mexendo de longe, `commit confirmed 5` desfaz sozinho em 5 minutos se você não confirmar.
4. Rode `save` para gravar em disco. Sem ele, a configuração some no próximo boot.

# Como saber se deu certo

```
prisma> show cgnat pool
prisma> show cgnat subscriber 100.64.0.5
prisma> show interface terse
```

* `show cgnat pool` lista o pool `residencial`, no modo determinístico.
* `show cgnat subscriber 100.64.0.5` devolve o endereço público e a faixa de portas daquele assinante. Se ele responder `not inside any configured pool`, nenhum `inside` cobre aquele endereço.
* `show interface terse` mostra `up` e `up` nas duas placas, com os endereços.


:::success
O assinante de teste recebe um endereço público dentro de `203.0.113.0/28` e uma faixa de 512 portas, e a sessão BGP com o upstream está estabelecida.

:::

# Ver também

* [Configurar o CGNAT passo a passo](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7) — este exemplo, passo a passo, com a tela que a caixa mostra em cada um
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — cada campo do pool
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — vizinhos, políticas e o que mais o BGP aceita
