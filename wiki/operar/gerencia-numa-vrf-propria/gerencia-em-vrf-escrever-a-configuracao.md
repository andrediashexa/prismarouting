# Gerência em VRF: escrever a configuração

Esta página escreve a configuração da gerência em VRF e confere com `commit check`, antes de aplicar.

# O exemplo

| O quê | Valor no exemplo |
|-------|------------------|
| Placa de gerência | `enp1s0`         |
| Endereços de gerência | `192.0.2.10/24` e `2001:db8:6::10/64` |
| Gateway da gerência | `192.0.2.1` e `2001:db8:6::1` |
| Rede do NOC | `198.51.100.0/24` |
| Upstream dos assinantes | `203.0.113.254`  |

# 1. Escreva a configuração

```
configure
 vrf mgmt table 100
 interface enp1s0
  vrf 100
  exit
 vrf mgmt
  ip route 0.0.0.0/0 192.0.2.1
  ip route 198.51.100.0/24 192.0.2.1
  ipv6 route ::/0 2001:db8:6::1
  exit
 router static
  0.0.0.0/0 next-hop 203.0.113.254
  exit
 system
  management
   vrf mgmt
   exit
  exit
```

| Linha | O que muda |
|-------|------------|
| `vrf mgmt table 100` | cria a VRF `mgmt` no Linux, na tabela 100 |
| `interface enp1s0` / `vrf 100` | a placa de gerência entra na tabela 100, com os endereços dela, IPv4 e IPv6 |
| `vrf mgmt` / `ip route`, `ipv6 route` | as rotas da gerência, dentro da VRF: as duas defaults e qualquer outra rede de onde você administra a caixa |
| `router static` / `0.0.0.0/0 next-hop` | a default dos assinantes, na tabela principal, que agora não tem mais com quem disputar |
| `system` > `management` > `vrf mgmt` | diz à caixa que os serviços dela moram na VRF. Sem isto, a placa vai para a VRF e a caixa **não** responde por ela |

Cuidados:

* O `router static` é só a tabela principal. Rota estática de uma VRF vai no bloco `vrf <nome>` dela, fechado com `exit` ou `exit-vrf`.
* O próximo salto de cada rota da VRF precisa estar numa rede que a placa de gerência alcança.
* O bloco `vrf` de uma interface e as VRFs do Linux estão em [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ).


:::info
**Para o SSH responder só na gerência**, liste os dois endereços dela em `ssh listen-address`, como no `snmp` e no `api`: `ssh listen-address 192.0.2.10 2001:db8:6::10`. Com a gerência na VRF, o `commit` aceita esses endereços.

:::

# 2. Confira antes de aplicar

```
commit check
```

| A recusa começa com | O que falta |
|---------------------|-------------|
| `management vrf mgmt: no such VRF here` | a linha `vrf mgmt table 100` |
| `management vrf mgmt: no interface is in it` | o `vrf 100` na placa de gerência. Sem ninguém dentro, o tráfego da própria caixa iria para uma tabela sem saída |
| `interface enp1s0: Linux's, so 'vrf' alone applies` | a placa é só do Linux, e o bloco dela tem algo além de `vrf` |
| `interface enp1s0: vrf 100 has no VRF device` | a placa é só do Linux, e nenhum `vrf <nome> table 100` cria a tabela dela |
| `this next hop is on no connected network:` | uma rota da VRF aponta para um gateway que a placa de gerência não alcança |

O `commit check` também recusa um `vrf` numa interface que nem o dataplane nem o Linux têm. Normalmente é um nome digitado errado.

# Próximo passo

[Gerência em VRF: aplicar e conferir](/s/wiki/doc/gerencia-em-vrf-aplicar-e-conferir-ZGRXsjOCQx)
