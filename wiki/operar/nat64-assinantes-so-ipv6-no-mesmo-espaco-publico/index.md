# NAT64 — assinantes só IPv6 no mesmo espaço público

Esta página explica o que é um pool NAT64 e quando usar. Ele serve para assinantes que recebem só IPv6 (FTTH ou acesso móvel com prefixo delegado) chegarem à internet IPv4 pelo mesmo espaço público, dividido em blocos de porta, que o CGNAT já usa. É para quem opera a caixa e responde pelos registros.


:::info
**Em poucas palavras:** um pool NAT64 é o CGNAT com o lado de dentro em IPv6. O lado de fora é o mesmo IPv4 público, repartido em blocos de porta. Ele usa a mesma tabela de sessões, os mesmos blocos, o mesmo logging e a mesma trilha de configuração. O assinante é identificado pelo **prefixo** que ele recebe, nunca por um endereço único.

:::

# Quando usar

**NAT64** é a tradução de IPv6 para IPv4: o assinante fala IPv6 e a caixa sai para a internet com um endereço IPv4. A pergunta que o registro precisa responder é a mesma do CGNAT: quem estava com aquele endereço público e aquela porta naquele instante.

| Situação | O que usar |
|----------|------------|
| Assinante com IPv4 privado (100.64.0.0/10), com ou sem IPv6 | pool em `nat` > `cgnat` |
| Assinante **só IPv6**, com prefixo delegado, que precisa alcançar destinos IPv4 | pool em `nat` > `nat64` |
| Aplicação IPv4 dentro de um assinante só IPv6 (jogo, VPN, endereço literal) | o mesmo pool NAT64, com um CLAT do lado do assinante (464XLAT) |

O **CLAT** é um pequeno tradutor no roteador ou no celular do assinante: ele pega o IPv4 de uma aplicação antiga e o embrulha em IPv6 até a caixa. A combinação CLAT + NAT64 se chama **464XLAT**.

DS-Lite, MAP-E/MAP-T e NPTv6 não fazem parte do produto.

# O assinante é o prefixo, nunca o /128

Dentro de um /64, o endereço de um aparelho muda sozinho (são as extensões de privacidade do IPv6). Um mapeamento determinístico preso a esse endereço não existiria.

O **prefixo delegado** é estável. É ele que o RADIUS atribui a uma pessoa (atributo Delegated-IPv6-Prefix). O pool corta os prefixos internos no comprimento `subscriber-length`, e cada pedaço é um assinante, com o seu bloco de portas.

# Como o tráfego passa

Observe no desenho os dois jeitos de o assinante chegar à caixa: pelo DNS64 (para nomes) e pelo CLAT (para aplicações IPv4).

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Sua rede"]
        S["Assinante só IPv6<br/><small>2001:db8:1200:ab00::/56</small>"]
        C["CLAT no assinante<br/><small>para apps IPv4</small>"]
    end
    D[("Resolvedor DNS64<br/>do provedor")]
    P(["<b>Prisma</b><br/><small>pool NAT64</small>"])
    subgraph inet["Internet IPv4"]
        I["Site IPv4"]
    end
    S -- "pede o endereço<br/>de um nome" --> D
    D -- "responde um endereço<br/>no prefixo NAT64" --> S
    S -- "manda para o<br/>prefixo NAT64" --> P
    C -- "embrulha o IPv4<br/>no prefixo NAT64" --> P
    P -- "sai com endereço público<br/>e porta do bloco do assinante" --> I
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class D ext
```

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [NAT64: criar o pool](/s/wiki/doc/nat64-criar-o-pool-zPKaTw52wO) | O que definir antes, a interface, o pool, as rotas e o `commit` |
| [NAT64: PREF64 e DNS64 para os assinantes](/s/wiki/doc/nat64-pref64-e-dns64-para-os-assinantes-MhIOxo5ifd) | Como o CLAT e o resolvedor do assinante descobrem o prefixo NAT64 |
| [NAT64: os campos do pool](/s/wiki/doc/nat64-os-campos-do-pool-j8fV7cUcNj) | Cada campo de `nat` > `nat64` e o que muda ao alterá-lo |
| [NAT64: registros e consultas](/s/wiki/doc/nat64-registros-e-consultas-7gdEb1KfCF) | Como o assinante aparece no IPFIX e no syslog, e os comandos `show nat64` |
| [NAT64 num par ativo/standby](/s/wiki/doc/nat64-num-par-ativostandby-Aod4MALQSi) | O gateway IPv6 que acompanha o mestre, e o que se mediu numa troca |
| [NAT64: limites](/s/wiki/doc/nat64-limites-FaVsECqaB0) | O que o pool NAT64 recusa e por quê |

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6)
* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq)
