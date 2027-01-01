# OSPF e OSPFv3: os blocos router ospf e router ospf6

Esta página lista os comandos dos blocos `router ospf` (OSPF para IPv4) e `router ospf6` (OSPFv3, para IPv6). **OSPF** é o protocolo com que os roteadores da sua rede trocam rotas entre si.


:::info
**Em poucas palavras:** `router ospf` e `router ospf6` são **instâncias separadas**, e não ligam a interface do mesmo jeito. No OSPFv2 a interface entra com `network <prefixo> area <área>` no bloco. No OSPFv3 ela entra com `ipv6 ospf6 area <área>` **no bloco da interface**.

:::

# Duas instâncias, não duas metades

`router ospf` carrega IPv4; `router ospf6` carrega IPv6. Uma caixa pode rodar as duas ao mesmo tempo.

# Exemplo: OSPFv3 numa interface

```
configure
 router ospf6
  ospf6 router-id 10.0.0.1
  exit
 interface enp1s0
  ipv6 ospf6 area 0
  exit
 commit
```


1. `router ospf6` cria a instância OSPFv3; `ospf6 router-id` dá a ela um identificador.
2. No bloco `interface enp1s0`, `ipv6 ospf6 area 0` põe a porta na área 0.
3. `commit` aplica.


:::warning
Se você digitar só o `router ospf6` e esperar que ele encontre as interfaces sozinho, a configuração é aceita e nenhuma adjacência sobe: falta a linha na interface.

:::

# O que o bloco `router ospf` oferece

## Identidade e interfaces

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `ospf router-id` | `<A.B.C.D>` | o identificador desta caixa no OSPF |
| `network` | `<A.B.C.D/M> area <área>` | roda OSPF nas interfaces que esse prefixo cobre |
| `area`  | `<área> ...` | ajustes de uma área, na sintaxe do FRR |
| `passive-interface` | `<interface>` | roda OSPF na interface sem mandar hello — o que toda porta voltada a assinante deve ser. O FRR guarda isso como `ip ospf passive` no bloco da interface |
| `neighbor` | `<A.B.C.D> [poll-interval <n>] [priority <n>]` | um vizinho numa rede não-broadcast |

## O que anunciar

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `default-information originate` | `[always] [metric <n>] [metric-type 1\|2] [route-map <nome>\|policy <política>]` | anuncia `0.0.0.0/0`; com `policy`, enquanto houver uma rota que a política aceita ([Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE)) |
| `export` | `<política>` | exporta para o OSPF o que uma política de `policy-options` aceitar; o que nenhum termo aceita **não** é exportado |
| `redistribute connected\|static\|bgp\|isis` | `[metric <n>] [metric-type 1\|2] [route-map <nome>]` | injeta rotas de outra origem. `bgp` numa caixa de borda é uma tabela inteira dentro do IGP: dê a ele uma route-map |

## Custos e tempos

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `auto-cost reference-bandwidth` | `<1-4294967>` | em Mbit/s. Sem isso, todo enlace de 100 Mbit/s para cima custa 1, e numa caixa de 10G não há escolha de caminho |
| `maximum-paths` | `<1-256>` | quantos caminhos de mesmo custo instalar |
| `log-adjacency-changes` | `[detail]` | registra cada mudança de adjacência |
| `timers throttle spf` | `<atraso> <espera-inicial> <espera-máxima>` | em milissegundos |
| `distance` | `<1-255>` | distância administrativa |

# O que o bloco `router ospf6` oferece

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `ospf6 router-id` | `<A.B.C.D>` | o identificador desta caixa no OSPFv3; tem forma de endereço IPv4 e não é um endereço |
| `area`  | `<área> ...` | ajustes de uma área |
| `redistribute connected\|static\|bgp\|isis` | `[route-map <nome>]` | injeta rotas de outra origem |
| `default-information originate` | `[always] [metric <n>] [metric-type 1\|2] [route-map <nome>]` | anuncia `::/0` |
| `auto-cost reference-bandwidth` | `<1-4294967>` | como no OSPF |
| `maximum-paths` | `<1-256>` | quantos caminhos de mesmo custo instalar |
| `log-adjacency-changes` | `[detail]` | registra cada mudança de adjacência |
| `timers throttle spf` | `<atraso> <espera-inicial> <espera-máxima>` | em milissegundos |
| `distance` | `<1-255>` | distância administrativa |

Não há `network` nem `export` no OSPFv3: a interface entra pela linha `ipv6 ospf6 area` no bloco dela.

# Exportar por política

`export <política>` recusa uma política que dependa do que só uma rota BGP carrega — comunidade, AS-path, local-preference, prepend, próximo salto —, em vez de ignorá-lo em silêncio. As políticas são escritas em `policy-options`, descrito em [Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE). `test policy <política> <prefixo>` diz o que ela faz com uma rota antes de ser aplicada.

As declarações de OSPF que vão **na interface** (`ip ospf ...`, `ipv6 ospf6 ...`) estão em [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ). Uma MTU diferente nos dois lados trava a adjacência: veja [Três armadilhas de roteamento](/s/wiki/doc/tres-armadilhas-de-roteamento-LQIpO8dYRR).

# Próximo passo

* [IS-IS e a drenagem para manutenção](/s/wiki/doc/is-is-e-a-drenagem-para-manutencao-2BtiF2wV29)
