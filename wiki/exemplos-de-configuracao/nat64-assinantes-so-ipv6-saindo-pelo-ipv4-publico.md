# NAT64: assinantes só IPv6 saindo pelo IPv4 público

Este exemplo atende assinantes que recebem só IPv6 (FTTH ou acesso móvel, com prefixo delegado) e precisam chegar à internet IPv4. Eles saem pelo mesmo espaço público do CGNAT, dividido em blocos de porta.


:::info
**Em poucas palavras:** o **DNS64** do provedor devolve aos assinantes endereços IPv6 "sintetizados" dentro do prefixo NAT64. O tráfego para esses endereços chega ao Prisma, que o traduz para um endereço público IPv4 e uma porta do bloco do assinante.

:::

# O cenário

* **NAT64** é a tradução de IPv6 para IPv4: o assinante fala IPv6, o destino só fala IPv4.
* **DNS64** é um resolvedor DNS que, para um site só IPv4, inventa uma resposta IPv6 (AAAA) juntando o prefixo NAT64 ao endereço IPv4 do site.
* **CLAT/464XLAT** é a peça no CPE ou no celular que deixa aplicações só IPv4 funcionarem numa rede só IPv6.

Observe que o DNS64 não é o Prisma: ele é seu, e precisa usar o mesmo prefixo NAT64 que a caixa.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Sua rede (só IPv6)"]
        S["Assinante<br/><small>um /56 de 2001:db8:1200::/48</small>"]
        D[("DNS64 do provedor")]
    end
    P(["<b>Prisma</b><br/><small>pool NAT64<br/>203.0.113.0/29</small>"])
    subgraph inet["Internet IPv4"]
        U["Upstream<br/><small>198.51.100.1</small>"]
    end
    S -- "pergunta o nome" --> D
    D -. "responde um AAAA<br/>em 64:ff9b:1::/48" .-> S
    S -- "IPv6 para o prefixo NAT64<br/>(enp1s0, inside)" --> P
    P -- "IPv4 público + porta do bloco<br/>(enp2s0, outside)" --> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class D ext
```

# A configuração completa

```
interface enp1s0
 description assinantes-ipv6
 ipv6 address 2001:db8:ffff::1/64
 cgnat inside
 no ipv6 nd suppress-ra
 ipv6 nd nat64 64:ff9b:1::/48
 no shutdown
 exit
interface enp2s0
 description upstream
 ipv4 address 198.51.100.2/30
 cgnat outside
 no shutdown
 exit
nat
 nat64
  pool v6
   prefix-inside 2001:db8:1200::/48
   subscriber-length 56
   nat64-prefix 64:ff9b:1::/48
   prefix-outside 203.0.113.0/29
   block-size 1024
   exit
  exit
 exit
! routing
router static
 0.0.0.0/0 next-hop 198.51.100.1 description upstream
 64:ff9b:1::/48 next-hop blackhole description prefixo NAT64
 203.0.113.0/29 next-hop blackhole description pool NAT64
 2001:db8:1200::/48 next-hop 2001:db8:ffff::2 description assinantes
 exit
```

# O que cada bloco faz

| Bloco | O que faz |
|-------|-----------|
| `interface enp1s0` | O lado dos assinantes IPv6 (`cgnat inside`). `no ipv6 nd suppress-ra` liga os anúncios de roteador; `ipv6 nd nat64 64:ff9b:1::/48` inclui neles o prefixo NAT64 (PREF64) para os CLATs |
| `interface enp2s0` | O lado de fora, IPv4, para o upstream (`cgnat outside`) |
| `nat` > `nat64` > `pool v6` | O pool NAT64: os prefixos dos assinantes (`prefix-inside`), o tamanho do prefixo de cada assinante (`subscriber-length 56`), o prefixo NAT64, o espaço público e as portas por bloco |
| `router static`, `0.0.0.0/0` | A saída IPv4 pelo upstream |
| `64:ff9b:1::/48` e `203.0.113.0/29` em `blackhole` | Rotas "de mentira" que só dão ao BGP algo para anunciar (ver abaixo) |
| `2001:db8:1200::/48 next-hop 2001:db8:ffff::2` | A rota de volta para os prefixos dos assinantes |

A rota `blackhole` do prefixo NAT64 não prende tráfego de assinante, porque a tradução acontece antes da consulta de rota: ela só dá ao BGP algo para anunciar. Num provedor com BGP, anuncie o prefixo NAT64 e o pool público como no [exemplo determinístico](/s/wiki/doc/cgnat-deterministico-com-um-upstream-em-bgp-RmNBNKJmXq).

# O que trocar para o seu caso

| No exemplo | Troque por | Cuidado |
|------------|------------|---------|
| `2001:db8:1200::/48`, `subscriber-length 56` | Os prefixos dos assinantes e o tamanho do prefixo delegado a cada um | Nenhum `prefix-inside` pode ser mais longo que o `subscriber-length` |
| `64:ff9b:1::/48` | O seu prefixo NAT64 (RFC 6052: 32, 40, 48, 56, 64 ou 96) | Sem `nat64-prefix` vale `64:ff9b::/96`; o DNS64 precisa do **mesmo** |
| `203.0.113.0/29`, `block-size 1024` | O seu espaço público e as portas por bloco | 8 endereços de 1024 portas dão 504 lugares; a conta é a de um pool IPv4 |
| `2001:db8:ffff::2` | O próximo salto IPv6 dos assinantes (o BNG ou o roteador do acesso) | Sem a rota de volta para os prefixos dos assinantes, a resposta não chega |


:::warning
**Um pool NAT64 vai em** `**nat**` **>** `**nat64**`**, não dentro de** `**cgnat**`**.** A forma antiga é recusada no `commit check`. As interfaces, o logging e os timeouts continuam em `cgnat`, compartilhados pelos dois tipos de pool.

:::


:::info
`**ipv6 nd nat64**` **anuncia o prefixo aos CLATs (PREF64)**, para o 464XLAT de quem tem aplicação só IPv4. Sem a linha, o CLAT usa o prefixo bem conhecido. O `commit check` recusa a linha em uma interface que não anuncia.

:::

# Como aplicar


1. Entre em `configure` e cole o bloco inteiro.
2. Rode `commit check`, depois `commit`.
3. Rode `save` para gravar em disco.
4. Configure o DNS64 do seu resolvedor com o prefixo `64:ff9b:1::/48`.

# Como saber se deu certo

```
prisma> show nat64 pool
prisma> show nat64 subscriber 2001:db8:1200:ab00::10
```

* `show nat64 pool` lista o pool, com a linha `inside6`. `no NAT64 pools configured` quer dizer que o pool não chegou ao dataplane: volte ao `commit check`.
* `show nat64 subscriber` com qualquer endereço do /56 de um assinante devolve o endereço público e o bloco dele.


:::success
O pool aparece em `show nat64 pool`, o assinante tem o bloco certo, e a tradução responde pelo prefixo dele quando ele navega para um destino IPv4.

:::

# Ver também

* [NAT64 — assinantes só IPv6 no mesmo espaço público](/s/wiki/doc/nat64-assinantes-so-ipv6-no-mesmo-espaco-publico-4Se191EJRd) — o passo a passo, os limites do pool NAT64, o par ativo/standby e os registros
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — os campos do pool
