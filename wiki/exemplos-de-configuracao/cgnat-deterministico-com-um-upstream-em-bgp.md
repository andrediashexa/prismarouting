# CGNAT determinístico com um upstream em BGP

Um provedor pequeno com assinantes em `100.64.0.0/22`, um bloco público `/28` e um upstream que fala BGP. O bloco de cada assinante sai de uma fórmula, então a caixa não precisa gravar registro de alocação nenhum.

## O que você vai montar

```mermaid
flowchart LR
    S["Assinantes<br/>100.64.0.0/22"] -->|"enp1s0 · inside<br/>100.64.0.1/22"| B["Prisma Routing<br/>pool residencial<br/>203.0.113.0/28"]
    B -->|"enp2s0 · outside<br/>198.51.100.2/30"| U["Upstream · AS 64500<br/>198.51.100.1"]
    U --> I["Internet"]
```

A caixa tem duas placas: uma virada para os assinantes e outra para o upstream. A rota default aponta para o upstream, e a própria caixa anuncia o pool `203.0.113.0/28` em BGP, para a resposta saber voltar.

## A configuração completa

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

## O que trocar para o seu caso

| No exemplo | Troque por | Cuidado |
|------------|------------|---------|
| `enp1s0`, `enp2s0` | os nomes das suas placas (`show interface terse`) | **a placa de gerência nunca entra no CGNAT**, nem como `inside` nem como `outside` |
| `100.64.0.0/22`, `100.64.0.1/22` | a rede que o seu BNG ou OLT entrega aos assinantes, e o gateway deles | `100.64.0.0/10` é o espaço reservado para isso |
| `203.0.113.0/28` | o seu prefixo público, que **não** pode estar configurado em placa nenhuma | `203.0.113.0/28` é endereço de documentação: não sai na internet |
| `198.51.100.0/30` | o enlace com o seu upstream | `.1` é o upstream e `.2` é a caixa |
| `65000`, `64500` | o seu AS e o do upstream | o `maximum-prefix` protege a caixa de um vizinho que vaza a tabela inteira |
| `block-size 512` | portas por assinante, potência de dois | 512 atende uso residencial comum; a conta de quantos endereços você precisa está em [Quanto de máquina e de IP eu preciso?](/s/wiki/doc/quanto-de-maquina-e-de-ip-eu-preciso-ZY3l1rJUUE) |

Se o upstream não fala BGP e prefere uma rota estática para o pool, tire o bloco `router bgp` e a rota `blackhole`: peça a ele uma rota para `203.0.113.0/28` com próximo salto `198.51.100.2`.

## Como aplicar


1. Entre em modo de configuração com `configure` e cole o bloco inteiro. As linhas que começam com `!` são comentário.
2. `commit check` valida sem aplicar e diz o que mudaria.
3. `commit` aplica. Se está mexendo de longe, `commit confirmed 5` desfaz sozinho em 5 minutos se você não confirmar.
4. `save` grava em disco. Sem ele, a configuração some no próximo boot.

# Como conferir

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
