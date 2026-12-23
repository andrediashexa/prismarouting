# CGNAT BPA com coletor IPFIX

Um provedor com mais assinantes do que endereços públicos: o pool entrega blocos de portas sob demanda e cada alocação é exportada para um coletor, que é a prova de quem usava qual porta.

## O que você vai montar

```mermaid
flowchart LR
    S["Assinantes<br/>100.64.0.0/22"] -->|"enp1s0 · inside<br/>100.64.0.1/22"| B["Prisma Routing<br/>pool dinâmico<br/>203.0.113.0/29"]
    B -->|"enp2s0 · outside<br/>198.51.100.2/30"| U["Upstream<br/>198.51.100.1"]
    B -.->|"IPFIX · UDP"| C["Coletor<br/>192.0.2.50"]
    U --> I["Internet"]
```

Cada assinante começa com 64 portas e recebe outro bloco só quando enche o que tem, até 8 blocos (512 portas). Os blocos livres voltam para o pool, e é por isso que 8 endereços públicos atendem 1.022 assinantes.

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

## O que trocar para o seu caso

| No exemplo | Troque por | Cuidado |
|------------|------------|---------|
| `192.0.2.50` | o endereço do seu coletor IPFIX | tem de ser alcançável a partir da caixa; `src` é o endereço da caixa que o coletor vê, e é obrigatório |
| `203.0.113.0/29` | o seu prefixo público | `203.0.113.0/29` é endereço de documentação |
| `block-size 64`, `max-blocks 8` | o piso e o teto de portas por assinante | o assinante vai de 64 a 512 portas; abaixo de 256 portas fixas, aplicações com muitas conexões começam a esbarrar |
| `interface`, redes, AS | como no [exemplo determinístico](/s/wiki/doc/cgnat-deterministico-com-um-upstream-em-bgp-RmNBNKJmXq) | a placa de gerência nunca entra no CGNAT |


:::warning
**Sem coletor, um pedido judicial fica sem resposta.** No modo `bpa` a caixa decide na hora qual bloco cada assinante recebe, e o registro exportado é a única prova. O `commit` **não** avisa se a exportação não está configurada: um pool `bpa` sem ela é aceito em silêncio.

:::

Em vez de UDP, o transporte TCP (`logging tcp <ip-do-coletor>`, dentro de `cgnat`) evita perder registro quando o coletor cai.

## Como aplicar


1. Entre em modo de configuração com `configure` e cole o bloco inteiro.
2. `commit check`, depois `commit`. Com acesso remoto, `commit confirmed 5`.
3. `save` grava em disco.

# Como conferir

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
