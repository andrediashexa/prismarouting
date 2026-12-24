# NAT64: assinantes só IPv6 saindo pelo IPv4 público

Assinantes que recebem só IPv6 (FTTH ou acesso móvel, com prefixo delegado) chegando à internet IPv4 pelo mesmo espaço público do CGNAT, dividido em blocos de porta.

## O que você vai montar

```mermaid
flowchart LR
    S["Assinante só IPv6<br/>2001:db8:1200::/48<br/>um /56 cada"] -->|"enp1s0 · inside<br/>2001:db8:ffff::1/64"| B["Prisma Routing<br/>pool NAT64<br/>203.0.113.0/29"]
    B -->|"enp2s0 · outside<br/>198.51.100.2/30"| U["Upstream<br/>198.51.100.1"]
    D["DNS64<br/>do provedor"] -.->|"AAAA sintetizado<br/>em 64:ff9b:1::/48"| S
    U --> I["Internet IPv4"]
```

O assinante pergunta ao seu resolvedor DNS64, que devolve um endereço dentro do prefixo NAT64; o tráfego para esse endereço chega à caixa, que o traduz para um endereço público IPv4 e uma porta do bloco do assinante. A caixa **não** é o resolvedor: o DNS64 é seu, e tem de usar o mesmo prefixo NAT64.

## A configuração completa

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

A rota `blackhole` do prefixo NAT64 não prende tráfego de assinante, porque a tradução acontece antes da consulta de rota: ela só dá ao BGP algo para anunciar. Num provedor com BGP, anuncie o prefixo NAT64 e o pool público como no [exemplo determinístico](/s/wiki/doc/cgnat-deterministico-com-um-upstream-em-bgp-RmNBNKJmXq).

## O que trocar para o seu caso

| No exemplo | Troque por | Cuidado |
|------------|------------|---------|
| `2001:db8:1200::/48`, `subscriber-length 56` | os prefixos dos assinantes e o tamanho do prefixo delegado a cada um | nenhum `prefix-inside` pode ser mais longo que o `subscriber-length` |
| `64:ff9b:1::/48` | o seu prefixo NAT64 (RFC 6052: 32, 40, 48, 56, 64 ou 96) | sem `nat64-prefix` vale `64:ff9b::/96`; o DNS64 precisa do **mesmo** |
| `203.0.113.0/29`, `block-size 1024` | o seu espaço público e as portas por bloco | 8 endereços de 1024 portas dão 504 lugares; a conta é a de um pool IPv4 |
| `2001:db8:ffff::2` | o próximo salto IPv6 dos assinantes (o BNG ou o roteador do acesso) | sem a rota de volta para os prefixos dos assinantes, a resposta não chega |


:::warning
**Um pool NAT64 vai em** `**nat**` **>** `**nat64**`**, não dentro de** `**cgnat**`**.** A forma antiga é recusada no `commit check`. As interfaces, o logging e os timeouts continuam em `cgnat`, compartilhados pelos dois tipos de pool.

:::


:::info
`**ipv6 nd nat64**` **anuncia o prefixo aos CLATs (PREF64)**, para o 464XLAT de quem tem aplicação só IPv4. Sem a linha, o CLAT usa o prefixo bem conhecido. O `commit check` recusa a linha em uma interface que não anuncia.

:::

## Como aplicar


1. `configure` e cole o bloco inteiro.
2. `commit check`, depois `commit`.
3. `save` grava em disco.
4. Configure o DNS64 do seu resolvedor com o prefixo `64:ff9b:1::/48`.

# Como conferir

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
