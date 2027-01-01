# Interface: OSPF e IS-IS na porta

Esta página lista as linhas que põem uma interface no OSPF, no OSPFv3 ou no IS-IS, e o que cada uma ajusta. Use ao subir um enlace de núcleo ou de trânsito com roteamento dinâmico.


:::info
**Em poucas palavras:** os protocolos de roteamento entram na porta por linhas dentro do próprio bloco `interface`, que é onde o FRR (o programa de roteamento) as guarda. Elas vão para o roteamento palavra por palavra. O bloco do protocolo (`router ospf`, `router ospf6`, `router isis`) fica em outra página.

:::

# Exemplo

```
interface enp4s0
 ip ospf area 0
 ip ospf network point-to-point
 ip ospf cost 10
 ip router isis CORE
 isis network point-to-point
 isis metric 100
 exit
```

* `ip ospf area 0` põe a porta no OSPF, na área 0.
* `ip ospf network point-to-point` dispensa a eleição de DR, como quer um enlace de trânsito.
* `ip ospf cost 10` dá custo 10 à porta.
* `ip router isis CORE` põe a porta na instância IS-IS `CORE`.
* `isis network point-to-point` e `isis metric 100` fazem o mesmo papel do lado do IS-IS.

Estas linhas vão para o roteamento. As outras linhas da interface (endereços, MTU, VRRP...) são aplicadas pela caixa no dataplane.

Alguns termos: o **DR** (no OSPF) e o **DIS** (no IS-IS) são o roteador eleito para falar por todos num segmento compartilhado. O **hello** é a mensagem periódica que mantém a vizinhança. O **BFD** é um teste rápido de enlace que derruba a adjacência em frações de segundo.

# OSPF (`ip ospf ...`)

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `ip ospf area` | `<área>`  | Roda OSPF nesta interface, nesta área |
| `ip ospf cost` | `<1-65535>` | O custo desta interface |
| `ip ospf network` | `point-to-point\|broadcast` | `point-to-point` dispensa a eleição de DR, que é o que um enlace de trânsito quer. `broadcast` é o padrão em Ethernet |
| `ip ospf hello-interval` | `<1-65535>` | Segundos entre hellos |
| `ip ospf dead-interval` | `<1-65535>` | Segundos até o vizinho ser dado como caído |
| `ip ospf priority` | `<0-255>` | A prioridade desta caixa na eleição de DR |
| `ip ospf authentication` | `message-digest\|null` | MD5, ou nenhuma, sobrepondo a da área |
| `ip ospf authentication-key` | `<chave>` | A chave em texto. Nunca é mostrada de volta |
| `ip ospf message-digest-key` | `<1-255> md5 <chave>` | Uma chave MD5. Nunca é mostrada de volta |
| `ip ospf passive` |           | Roda OSPF aqui e não manda hello |
| `ip ospf bfd` |           | Acompanha a adjacência com BFD |
| `ip ospf mtu-ignore` |           | Não compara MTU na troca de base. É a saída quando os dois lados discordam e não podem ser igualados |

# OSPFv3 (`ipv6 ospf6 ...`)

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `ipv6 ospf6 area` | `<área>`  | Roda OSPFv3 nesta interface, nesta área. É a **única** forma de pôr uma interface no OSPFv3 |
| `ipv6 ospf6 cost` | `<1-65535>` | O custo desta interface |
| `ipv6 ospf6 network` | `point-to-point\|broadcast` | Como no OSPF |
| `ipv6 ospf6 passive` |           | Roda OSPFv3 aqui e não manda hello |
| `ipv6 ospf6 bfd` |           | Acompanha a adjacência com BFD |
| `ipv6 ospf6 mtu-ignore` |           | Não compara MTU |

`ipv6 ospf6 hello-interval`, `dead-interval` e `priority` também são aceitos, na grafia do FRR, mas o `?` não os oferece: digitados no valor padrão, o FRR não os guarda.

# IS-IS

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `ip router isis` | `<instância>` | Roda IS-IS para IPv4 nesta interface |
| `ipv6 router isis` | `<instância>` | Roda IS-IS para IPv6 nesta interface, na topologia que a instância tiver |
| `isis circuit-type` | `level-1\|level-2-only\|level-1-2` | De quais níveis esta interface participa |
| `isis network point-to-point` |           | Sem eleição de DIS nem pseudo-nó. Configurado de um lado só, a adjacência não sobe |
| `isis metric` | `<0-16777215> [level-1\|level-2]` | A métrica desta interface. Acima de 63, exige `metric-style wide` na instância |
| `isis passive` |           | Anuncia a interface e não manda hello |
| `isis hello-interval` | `<1-600>` | Segundos entre hellos |
| `isis hello-multiplier` | `<2-100>` | Quantos hellos perdidos até o vizinho cair |
| `isis password` | `clear\|md5 <senha>` | Autenticação desta interface. Nunca é mostrada de volta |
| `isis bfd` |           | Acompanha a adjacência com BFD |

# Chaves e senhas

* As chaves e senhas aparecem como `<set, not shown>` em `show this`, `show configuration` e `show running-config`.
* A configuração salva e as revisões de rollback guardam o valor de verdade. Sem isso, um rollback não conseguiria restaurá-lo.

# Ver também

* [Interface: IPv6, par de caixas, OSPF e IS-IS](/s/wiki/doc/interface-ipv6-par-de-caixas-ospf-e-is-is-UOCJpM87L1) — a visão geral destes assuntos
* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — o bloco do protocolo (`router ospf`, `router ospf6`, `router isis`)
