# Interface: IPv6, par de caixas, OSPF e IS-IS

Esta página reúne quatro assuntos de interface: o anúncio de roteador IPv6 e o PREF64, o endereço que passa de uma caixa para a outra (VRRP), o OSPF e o IS-IS na porta, e as placas que o dataplane recebe. Ela faz parte de [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ).


:::info
**Em poucas palavras:** cada assunto tem uma página curta, listada abaixo. Todas as linhas ficam dentro do bloco `interface`, exceto a escolha das placas, que fica em `system` > `dataplane`.

:::

# Um exemplo que junta os assuntos

```
interface enp3s0
 ipv4 address 100.64.3.252/22
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 200
 vrrp 1 track enp4s0 decrement 150
 exit
```

* As três linhas `vrrp 1` fazem esta caixa disputar o gateway `100.64.3.254` com uma caixa parceira.
* `priority 200` diz que esta caixa deve ficar com o endereço quando as duas estão boas.
* `track enp4s0 decrement 150` derruba a prioridade se o uplink `enp4s0` cair, para a parceira assumir.

# Roteiro das páginas

| Página | O que ela responde |
|--------|--------------------|
| [Interface: anúncio de roteador IPv6 e PREF64](/s/wiki/doc/interface-anuncio-de-roteador-ipv6-e-pref64-Voj3rCGDyP) | Quando a caixa se anuncia como roteador IPv6 e como ela diz ao assinante qual é o prefixo NAT64 |
| [Interface: um par de caixas (VRRP)](/s/wiki/doc/interface-um-par-de-caixas-vrrp-wuoUqtdD6M) | Como duas caixas dividem um endereço de gateway e como ver quem está com ele |
| [Interface: OSPF e IS-IS na porta](/s/wiki/doc/interface-ospf-e-is-is-na-porta-8CEpGIh35K) | Todas as linhas de OSPF, OSPFv3 e IS-IS dentro de uma interface |
| [Interface: as placas do dataplane](/s/wiki/doc/interface-as-placas-do-dataplane-QuKzFg3ZAb) | Como entregar uma placa ao dataplane e o que acontece com uma placa adicionada com a caixa rodando |

# Ver também

* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — a página que reúne este assunto
