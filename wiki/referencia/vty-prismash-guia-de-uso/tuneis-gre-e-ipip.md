# Túneis GRE e IPIP

Como se configura um túnel GRE ou IPIP na caixa, o que cada linha dele faz e o que as telas mostram sobre ele. Para quem vai ligar duas caixas — ou a caixa e um roteador de outro fabricante — por um túnel e rodar BGP ou OSPF por dentro.


:::warning
**GRE e IPIP não cifram nada.** O que passa pelo túnel atravessa a rede de baixo às claras. Num circuito privado (MPLS, uma fibra própria) isso é o desenho; pela internet, quem estiver no caminho lê e altera o tráfego. A caixa diz `NOT ENCRYPTED` em toda tela que mostra um túnel desses. Para um túnel cifrado, `tunnel mode wireguard` tem página própria, [Túneis WireGuard](/s/wiki/doc/tuneis-wireguard-DPuWoBURox); `tunnel mode ipsec`, e o GRE protegido por IPsec, também: [Túneis IPsec](/s/wiki/doc/tuneis-ipsec-dtBd8shjfW).

:::

## Um túnel, do começo ao fim

Um túnel é uma interface `tun<n>`, de `tun0` a `tun1023`. Ele nasce quando é nomeado, como um loopback ou um bundle, e sai com `no interface tun<n>`:

```
configure
 interface enp1s0
  vrf 10
  ipv4 address 192.0.2.1/30
  exit
 interface tun0
  tunnel mode gre
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel underlay vrf 10
  ipv4 address 10.255.0.1/30
  mtu 1476
  tcp-mss 1436
  exit
 commit
```

Aqui a WAN (`enp1s0`) está na tabela 10, e o túnel usa essa tabela para os pacotes de fora; o endereço do próprio túnel, e as rotas que passam por ele, ficam na tabela principal.

## As linhas do túnel

Só um `tun<n>` aceita estas linhas; numa porta elas são recusadas.

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `tunnel mode gre\|ipip` | o tipo do túnel: GRE (RFC 2784) ou IP dentro de IP (RFC 2003) | nenhum; obrigatório |
| `tunnel source <endereço>` | a ponta desta caixa, o endereço de origem dos pacotes de fora | nenhum; obrigatório |
| `tunnel destination <endereço>` | a outra ponta | nenhum; obrigatório, da mesma família da origem |
| `tunnel underlay vrf <id>` | a tabela por onde os pacotes de fora são roteados | `0`, a tabela principal |
| `no tunnel mode`, `no tunnel source`, `no tunnel destination`, `no tunnel underlay` | tira a linha |        |

O resto do bloco é o de qualquer interface, e quer dizer a mesma coisa: `ipv4 address` e `ipv6 address` (pode repetir), `vrf <id>` — a tabela onde ficam os endereços do túnel e o que passa por dentro dele —, `mtu`, `shutdown`, `description`, `urpf`, e o OSPF da interface (`ip ospf ...`).

**Mudar o tipo, uma das pontas ou a tabela de baixo refaz o túnel** no mesmo `commit`: ele é apagado e criado de novo, e volta com os endereços, a MTU, o MSS e a VRF que tinha. As sessões que passam por ele caem por um instante.

## A tabela de baixo e a de cima

| Tabela | Onde se diz | Para quê |
|--------|-------------|----------|
| a de baixo (*underlay*) | `tunnel underlay vrf <id>` no túnel, e `vrf <id>` na WAN | onde ficam os endereços das pontas e a rota até a outra caixa |
| a de cima (*overlay*) | `vrf <id>` no túnel, ou nada para a principal | onde ficam o endereço do túnel e as rotas aprendidas por dentro dele |

Separar as duas impede que uma rota padrão aprendida pelo túnel vire a rota até a ponta do próprio túnel. A origem do túnel tem que ser um endereço de uma interface na tabela de baixo; se não for, o `commit check` avisa:

```
warning: interface tun0: its source is not held here
    no interface in table 0 holds 192.0.2.1; the dataplane sends from it
    anyway, and what the far end answers reaches nothing
```

## MTU e MSS

Todo pacote que entra no túnel ganha um cabeçalho:

| Tipo | Por cima de IPv4 | Por cima de IPv6 |
|------|------------------|------------------|
| GRE  | 24 bytes         | 44 bytes         |
| IPIP | 20 bytes         | 40 bytes         |

Um túnel criado sem `mtu` fica em 1500, como qualquer interface; numa WAN de 1500 os pacotes cheios saem então fragmentados. `mtu 1476` num GRE (ou `mtu 1480` num IPIP) faz eles caberem. O `tcp-mss <n>` abaixa o MSS que o TCP pede nas duas direções — o IPv6 fica 20 abaixo — e vale em qualquer interface, não só num túnel. Medido em laboratório: um SYN que saiu com MSS 1360 chegou do outro lado com 1300, sob `tcp-mss 1300`.

## Roteamento por dentro

O túnel entra no Linux com o próprio nome, como qualquer interface com bloco, então o BGP, o OSPF e o BFD o enxergam sem nada a mais:

```
interface tun0
 ip ospf network point-to-point
 ip ospf bfd
 exit
router bgp 4200000001
 neighbor 10.255.0.2 remote-as external
 neighbor 10.255.0.2 bfd
 exit
```

Medido em laboratório com duas caixas, a WAN na tabela 10, um túnel GRE e um IPIP: BGP estabelecido e OSPF `Full` pelos dois, BFD de pé pelos dois, as rotas de cada protocolo na tabela de encaminhamento e tráfego entre as caixas — e de novo, igual, depois de `save`, das duas caixas reiniciadas e da configuração salva carregada.

## Numa caixa que também faz CGNAT


:::warning
**O tráfego de um assinante que entra no túnel é traduzido.** O outro lado vê o endereço do pool, não o do assinante, e não consegue chegar até ele. Os pacotes do próprio túnel não são afetados. Para o tráfego do túnel não ser traduzido, o pool precisa de `bypass destination <rede do outro lado>`. A caixa não faz isso sozinha; o `show tunnel` lembra numa caixa que tem pool.

:::

## O que as telas mostram

`show tunnel`, ou `show tunnel tun0` para um só:

```
prisma> show tunnel
  tun0  gre, NOT ENCRYPTED
    source        192.0.2.1
    destination   192.0.2.2
    underlay vrf  10
    state         up
    addresses     10.255.0.1/30
    mtu           1476, 1500 on the underlay (24 bytes of gre)
    linux         tun4099 tun0
    tcp-mss       1436
    encryption    none: what this tunnel carries crosses the underlay in clear
```

* `show interface` lista o túnel com as outras interfaces e diz embaixo da tabela `tun0: tunnel, gre, NOT ENCRYPTED; 'show tunnel' says more`;
* `show interface tun0` traz a linha `tunnel` com o tipo e as pontas, ao lado dos contadores;
* `show running-config` mostra o bloco como a caixa o lê de volta;
* no SNMP, o túnel é uma linha própria da IF-MIB, com `ifType` `tunnel(131)` e o nome `tun0`;
* na API de gerência, a interface tem `kind` `tunnel`, e as linhas `tunnel` vêm na área `tunnels`.

## O que o `commit check` recusa

| Recusa | Por quê |
|--------|---------|
| `interface tun0: no tunnel mode` (ou `source`, `destination`) | o túnel é criado com as três de uma vez |
| `interface tun0: source and destination differ in family` | o pacote de fora tem um cabeçalho só, IPv4 ou IPv6 |
| `interface tun0: source and destination are one address` | um endereço não pode ser as duas pontas |
| `interface tun1: a tunnel already made` | dois túneis do mesmo tipo, com as mesmas pontas e a mesma tabela, são um túnel só para a caixa; um GRE e um IPIP entre os mesmos endereços podem coexistir |
| `only a tun<n> tunnel takes tunnel statements` | uma linha `tunnel` numa porta, num loopback ou num bundle |

# Ver também

* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — endereços, VRF, MTU e o resto do bloco
* [Multi-tenant com VRF](/s/wiki/doc/multi-tenant-com-vrf-3PDsWxfy6D) — tabelas separadas na mesma caixa
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — o vizinho e o BFD
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — o `bypass destination`
