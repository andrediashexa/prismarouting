# O que o ? lista em cada nível

Esta página mostra o que o `?` oferece dentro de um bloco e explica as palavras que aparecem em todo nível. Use para entender por que uma palavra aparece num lugar e não em outro.


:::info
**Em poucas palavras:** dentro de um bloco, o `?` mostra só o que vale ali, mais seis palavras que todo nível tem (`top`, `up`, `ping`, `traceroute`, `mtr`, `replace`).

:::

# Exemplo: o `?` dentro de uma interface

```
prisma# [edit interface enp1s0] ?
  cgnat        this interface's side of the CGNAT
  commit       apply the candidate configuration
  description  what this interface is for
  dhcp         what this interface's DHCP lease is worth
  exit         leave the interface
  ip           routing-protocol settings FRR owns on this interface
  ipv4         IPv4 addressing
  ipv6         IPv6 addressing
  isis         IS-IS settings on this interface
  linux-name   another name for FRR and 'ip' to see this interface by; without one it is its own
  mac-address  the MAC this interface answers to
  mpls         forward MPLS labels on this interface (dataplane and its pair)
  mtr          ping every hop of the path, as a report
  mtu          MTU, on both the dataplane interface and its TAP; unset is 1500
  no           remove a statement from this interface
  ping         send echo requests and say what came back
  pppoe        this interface's PPPoE session, as a client
  replace      a regular expression substituted across this level
  rollback     load a committed revision into the candidate
  save         write the running configuration to disk
  show         display information
  shutdown     take the interface administratively down
  tcp-mss      lower the MSS of TCP handshakes crossing this interface, both ways; IPv6 gets 20 less
  top          go to the top of the configuration
  traceroute   the path to a host, one row per hop
  up           go up one level, or <n> levels
  urpf         drop packets whose source does not route back this way
  vlan         VLAN tag, on a sub-interface
  vrf          the routing table this interface's addresses live in; 0 takes the interface back out of one
  vrrp         stand for a service address together with the peer (RFC 5798), on the dataplane interface where the packets are
```

# Palavras que aparecem em todo nível

| Palavra | Onde aparece |
|---------|--------------|
| `top`, `up` | em todo nível do modo de configuração, menos no topo: ali não há nível acima, e a caixa recusa as duas |
| `ping`, `traceroute`, `mtr`, `replace` | em todo nível do modo de configuração |
| `rename` | só onde há algo a renomear a partir dali: no topo, em `nat`, em `cgnat` e `nat64`, dentro de `router bgp` |

Essas seis primeiras não são declarações de configuração: são ferramentas disponíveis em qualquer lugar.

# Palavras que só aparecem no lugar certo

Numa porta, `member`, `lacp` e `load-balance` não aparecem. Elas são declarações de um bundle `ae<n>`, e é só lá que o `?` as oferece.

# Os blocos do roteamento

| Bloco | O que o `?` oferece |
|-------|-------------------|
| blocos que a VTY modela: `router bgp` e sua família de endereço, `router ospf`, `router ospf6`, `router isis`, `route-map`, `rpki` e `router static` | as declarações modeladas, com os argumentos |
| blocos do FRR que ela não modela (`vrf`, `key chain` e outros) | `exit` e as palavras de todo nível; ali vale a sintaxe do FRR, conferida por ele na hora em que você digita |

# Ver também

* [Descobrir comandos no VTY: o ?, as abreviações e as recusas](/s/wiki/doc/descobrir-comandos-no-vty-o-as-abreviacoes-e-as-recusas-tcggHYcsz1): a visão geral
* [Recusas na hora: interface que não existe e linha do FRR](/s/wiki/doc/recusas-na-hora-interface-que-nao-existe-e-linha-do-frr-8gha4oAZJO): como o FRR confere uma linha
