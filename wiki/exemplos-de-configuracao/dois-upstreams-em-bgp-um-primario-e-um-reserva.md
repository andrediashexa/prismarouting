# Dois upstreams em BGP, um primário e um reserva

Um provedor com dois links de trânsito: o tráfego dos assinantes sai pelo primário e, se ele cair, passa sozinho para o reserva. O pool público é anunciado aos dois, com o caminho pelo reserva mais comprido para que a internet prefira o primário na volta.

## O que você vai montar

```mermaid
flowchart LR
    S["Assinantes<br/>100.64.0.0/22"] -->|"enp1s0 · inside<br/>100.64.0.1/22"| B["Prisma Routing<br/>AS 65000<br/>pool 203.0.113.0/28"]
    B -->|"enp2s0 · outside<br/>198.51.100.2/30"| A["Upstream A · AS 64500<br/>primário"]
    B -->|"enp3s0 · outside<br/>192.0.2.2/30"| R["Upstream B · AS 64501<br/>reserva"]
    A --> I["Internet"]
    R --> I
```

A saída escolhe o caminho pela preferência local: o que vem do upstream A entra com 200, o que vem do B com 100, e o maior ganha. A entrada escolhe pelo tamanho do caminho: ao upstream B o pool vai anunciado com o AS 65000 repetido três vezes, e a internet só passa a usá-lo se o caminho pelo A deixar de existir.

## A configuração completa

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

## O que trocar para o seu caso

| No exemplo | Troque por | Cuidado |
|------------|------------|---------|
| `enp2s0`, `enp3s0` | as placas dos dois enlaces | as duas levam `cgnat outside`; a placa de gerência nunca entra no CGNAT |
| `198.51.100.0/30`, `192.0.2.0/30` | o endereço de cada enlace | `.1` é o upstream e `.2` é a caixa |
| `65000`, `64500`, `64501` | o seu AS e o de cada upstream |         |
| `203.0.113.0/28` | o seu prefixo público | endereço de documentação não sai na internet |
| `local-preference 200` / `100` | qual enlace é o primário | o maior vence |
| três repetições do AS | quanto mais comprido o caminho pelo reserva | três costumam bastar; mais que isso só arrisca o filtro do upstream |


:::warning
**Quem manda no que sai é o upstream, não a sua caixa.** O prefixo anunciado tem de ser o seu e de tamanho aceito pelo upstream (um `/24` ou maior costuma passar; um `/28`, quase nunca, na internet pública). Em produção anuncie o bloco agregado que você tem registrado, e não só o pedaço do pool.

:::

## Como aplicar


1. `configure` e cole o bloco inteiro.
2. `commit check`, depois `commit`. Com acesso remoto, `commit confirmed 5`.
3. `save` grava em disco.

# Como conferir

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
