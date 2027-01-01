# Túneis GRE e IPIP

Esta página mostra como configurar um túnel GRE ou IPIP na caixa e o que cada linha dele faz. É para quem vai ligar duas caixas, ou a caixa e um roteador de outro fabricante, por um túnel e rodar BGP ou OSPF por dentro.


:::info
**Em poucas palavras:** um túnel é uma interface `tun<n>` com três linhas obrigatórias: `tunnel mode`, `tunnel source` e `tunnel destination`. O resto é igual a qualquer interface. GRE e IPIP não cifram nada.

:::


:::warning
**GRE e IPIP não cifram nada.** O que passa pelo túnel atravessa a rede de baixo às claras. Num circuito privado (MPLS, uma fibra própria) isso é o desenho; pela internet, quem estiver no caminho lê e altera o tráfego. A caixa diz `NOT ENCRYPTED` em toda tela que mostra um túnel desses. Para um túnel cifrado, `tunnel mode wireguard` tem página própria, [Túneis WireGuard](/s/wiki/doc/tuneis-wireguard-DPuWoBURox); `tunnel mode ipsec`, e o GRE protegido por IPsec, também: [Túneis IPsec](/s/wiki/doc/tuneis-ipsec-dtBd8shjfW).

:::

**Túnel** é um enlace virtual: cada pacote ganha um cabeçalho extra com o endereço das duas pontas e atravessa a rede de baixo como se fosse um cabo direto entre elas. **GRE** e **IPIP** são dois formatos desse cabeçalho.

# Um túnel, do começo ao fim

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

Aqui a WAN (`enp1s0`) está na tabela 10, e o túnel usa essa tabela para os pacotes de fora. O endereço do próprio túnel, e as rotas que passam por ele, ficam na tabela principal.

# As linhas do túnel

Só um `tun<n>` aceita estas linhas; numa porta elas são recusadas.

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `tunnel mode gre\|ipip` | o tipo do túnel: GRE (RFC 2784) ou IP dentro de IP (RFC 2003) | nenhum; obrigatório |
| `tunnel source <endereço\|interface>` | a ponta desta caixa, o endereço de origem dos pacotes de fora. Com o nome de uma interface, a origem é o endereço que ela tiver. | nenhum; obrigatório |
| `tunnel destination <endereço>` | a outra ponta | nenhum; obrigatório, da mesma família da origem |
| `tunnel underlay vrf <id>` | a tabela por onde os pacotes de fora são roteados | `0`, a tabela principal |
| `no tunnel mode`, `no tunnel source`, `no tunnel destination`, `no tunnel underlay` | tira a linha |        |

O resto do bloco é o de qualquer interface, e quer dizer a mesma coisa: `ipv4 address` e `ipv6 address` (pode repetir), `vrf <id>` (a tabela onde ficam os endereços do túnel e o que passa por dentro dele), `mtu`, `shutdown`, `description`, `urpf`, e o OSPF da interface (`ip ospf ...`).


:::warning
**Mudar o tipo, uma das pontas ou a tabela de baixo refaz o túnel** no mesmo `commit`: ele é apagado e criado de novo, e volta com os endereços, a MTU, o MSS e a VRF que tinha. As sessões que passam por ele caem por um instante.

:::

# As páginas deste assunto

| Página | O que ela responde |
|--------|--------------------|
| [GRE e IPIP: a origem que segue uma interface](/s/wiki/doc/gre-e-ipip-a-origem-que-segue-uma-interface-VmdeAEYjNH) | Túnel num link com endereço por DHCP, e o que a outra ponta precisa |
| [GRE e IPIP: tabelas, MTU e MSS](/s/wiki/doc/gre-e-ipip-tabelas-mtu-e-mss-aHmrVM9KJL) | A tabela de baixo e a de cima, e o tamanho de pacote certo |
| [GRE e IPIP: roteamento, CGNAT, telas e recusas](/s/wiki/doc/gre-e-ipip-roteamento-cgnat-telas-e-recusas-bEYaqtEBVC) | BGP, OSPF e BFD por dentro, o cuidado com CGNAT, `show tunnel` e o `commit check` |

# Ver também

* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ): endereços, VRF, MTU e o resto do bloco
* [Multi-tenant com VRF](/s/wiki/doc/multi-tenant-com-vrf-3PDsWxfy6D): tabelas separadas na mesma caixa
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ): o vizinho e o BFD
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6): o `bypass destination`
