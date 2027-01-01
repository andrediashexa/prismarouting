# GRE e IPIP: roteamento, CGNAT, telas e recusas

Esta página mostra como rodar BGP, OSPF e BFD por dentro de um túnel GRE ou IPIP, o cuidado numa caixa que também faz CGNAT, o que as telas mostram e o que o `commit check` recusa.


:::info
**Em poucas palavras:** o túnel aparece no Linux com o próprio nome, então os protocolos de roteamento o enxergam sem nada a mais. Numa caixa com CGNAT, o tráfego de assinante que entra no túnel é traduzido, a menos que o pool tenha `bypass destination`.

:::

# Roteamento por dentro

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

Medido em laboratório com duas caixas, a WAN na tabela 10, um túnel GRE e um IPIP: BGP estabelecido e OSPF `Full` pelos dois, BFD de pé pelos dois, as rotas de cada protocolo na tabela de encaminhamento e tráfego entre as caixas. E de novo, igual, depois de `save`, das duas caixas reiniciadas e da configuração salva carregada.

# Numa caixa que também faz CGNAT


:::warning
**O tráfego de um assinante que entra no túnel é traduzido.** O outro lado vê o endereço do pool, não o do assinante, e não consegue chegar até ele. Os pacotes do próprio túnel não são afetados. Para o tráfego do túnel não ser traduzido, o pool precisa de `bypass destination <rede do outro lado>`. A caixa não faz isso sozinha; o `show tunnel` lembra numa caixa que tem pool.

:::

# O que as telas mostram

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

| Onde mais olhar | O que mostra |
|-----------------|--------------|
| `show interface` | lista o túnel com as outras interfaces e diz embaixo da tabela `tun0: tunnel, gre, NOT ENCRYPTED; 'show tunnel' says more` |
| `show interface tun0` | a linha `tunnel` com o tipo e as pontas, ao lado dos contadores |
| `show running-config` | o bloco como a caixa o lê de volta |
| SNMP            | o túnel é uma linha própria da IF-MIB, com `ifType` `tunnel(131)` e o nome `tun0` |
| API de gerência | a interface tem `kind` `tunnel`, e as linhas `tunnel` vêm na área `tunnels` |

# O que o `commit check` recusa

| Recusa | Por quê |
|--------|---------|
| `interface tun0: no tunnel mode` (ou `source`, `destination`) | o túnel é criado com as três de uma vez |
| `interface tun0: source and destination differ in family` | o pacote de fora tem um cabeçalho só, IPv4 ou IPv6 |
| `interface tun0: source and destination are one address` | um endereço não pode ser as duas pontas |
| `interface tun1: a tunnel already made` | dois túneis do mesmo tipo, com as mesmas pontas e a mesma tabela, são um túnel só para a caixa; um GRE e um IPIP entre os mesmos endereços podem coexistir |
| `only a tun<n> tunnel takes tunnel statements` | uma linha `tunnel` numa porta, num loopback ou num bundle |

# Como saber se deu certo

`show tunnel tun0` com `state up`, e o vizinho BGP ou OSPF estabelecido pelo túnel.

# Ver também

* [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd): a visão geral
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ): o vizinho e o BFD
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6): o `bypass destination`
