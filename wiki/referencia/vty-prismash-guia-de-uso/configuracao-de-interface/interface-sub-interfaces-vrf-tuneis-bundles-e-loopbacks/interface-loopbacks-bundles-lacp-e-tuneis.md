# Interface: loopbacks, bundles LACP e túneis

Esta página mostra três interfaces que você cria só por nomear: o loopback, o bundle LACP e o túnel. Use para ter um endereço que nunca cai, para somar portas ou para levar tráfego por cima de outra rede.


:::info
**Em poucas palavras:** `interface loop<n>` cria um loopback, `interface ae<n>` cria um bundle e `interface tun<n>` cria um túnel. `no interface <nome>` desfaz cada um, por inteiro.

:::

# Loopbacks

Um **loopback** é uma interface virtual que está sempre no ar, porque não depende de cabo.

**Para que serve.** Um endereço numa porta física some junto com a porta. Vários usos querem uma interface que está sempre no ar:

* um `router-id` de BGP, de OSPF ou de IS-IS;
* um `update-source` de iBGP que sobrevive à queda de um enlace;
* um endereço de origem de SNMP ou de log que não muda de lugar.

**Nomear um loopback é o que o cria**, do mesmo jeito que nomear uma sub-interface: não há mais nada no equipamento de onde criá-lo.

```
configure
 interface loop0
  ipv4 address 10.99.0.1/32
  description router-id, que uma porta não leva junto
  exit
 commit
```

* O loopback entra no Linux e no roteamento com o próprio nome, `loop0`, sem linha nenhuma a mais, como qualquer outra interface.
* `loop<n>` é a grafia do próprio dataplane, e o número que você escrever é o número que ele recebe: `loop3` produz `loop3`, e não o próximo livre. Assim a configuração e o `show interface` não podem discordar sobre como a coisa se chama.
* `no interface loop0` desfaz o caminho inteiro: endereço, par e interface.
* `no interface` numa **porta física** continua sendo recusado: ela não é algo que uma configuração possa remover, e aceitar as palavras prometeria o que o `commit` não entrega.

# Bundles LACP (802.3ad)

Um **bundle** junta duas ou mais portas numa interface só, `ae<n>`, como no Junos. O **LACP** é o protocolo que as duas pontas usam para combinar quais portas estão no grupo.

O bundle é criado quando é nomeado, igual a um loopback, e cada porta entra com `member`:

```
configure
 interface ae0
  member enp4s0
  member enp5s0
  lacp rate fast
  ipv4 address 10.9.0.1/24
  exit
 commit
```

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `member <porta>` | Põe uma porta no bundle. Pode repetir |        |
| `lacp mode active\|passive` | Quem começa a negociação | `active` |
| `lacp rate fast\|slow` | LACP a cada segundo ou a cada 30 | `slow` |
| `load-balance l2\|l23\|l34` | Como os fluxos se espalham pelos membros | `l34`  |
| `no member <porta>` | Tira a porta do bundle |        |
| `no interface ae0` | Desfaz o bundle. As portas voltam a ser portas |        |

**Onde vai cada coisa.** Endereços, MTU, descrição, OSPF, BGP e o lado do CGNAT vão no `ae0`, nunca nos membros.

O `commit` recusa:

* um membro que a caixa não tem;
* uma porta em dois bundles;
* um membro com configuração própria.


:::warning
Mudar `lacp mode`, `lacp rate` ou `load-balance` **refaz o bundle**: o balanceamento é fixado na criação, e o modo e o ritmo na entrada de cada membro. Por isso a mudança derruba o bundle por um instante. É melhor fazê-la numa janela.

:::

**Como conferir.** `show lacp` mostra o estado de cada membro. Um membro que está no bundle aparece com `MUX-state: COLLECTING_DISTRIBUTING`.

Medido num laboratório contra um bond 802.3ad do Linux: os dois membros negociaram e ficaram agregados dos dois lados, o tráfego atravessou o bundle e continuou atravessando com um membro cortado.

# Túneis GRE e IPIP

`interface tun<n>` (de `tun0` a `tun1023`) cria um túnel, igual a um loopback ou um bundle. O túnel nasce quando é nomeado e sai com `no interface tun<n>`.

* O que ele é vem das linhas `tunnel`: GRE ou IPIP, as duas pontas e a tabela por onde viajam os pacotes de fora.
* O resto (endereços, `vrf`, `mtu`, `tcp-mss`, OSPF) é igual ao de qualquer interface.
* Com `tunnel source <interface>`, a origem do túnel é o endereço que aquela interface tiver, e o túnel acompanha uma concessão DHCP que troca de endereço.


:::warning
**GRE e IPIP não cifram nada**, e a caixa diz isso em toda tela que mostra um túnel.

:::

A página [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd) tem a referência completa.

# Ver também

* [Interface: sub-interfaces, VRF, túneis, bundles e loopbacks](/s/wiki/doc/interface-sub-interfaces-vrf-tuneis-bundles-e-loopbacks-gu8S8z2jVH) — a visão geral destes assuntos
* [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd) — a referência completa dos túneis
