# Interface: todos os comandos

Esta página é a referência rápida: tudo o que uma interface entende, separado por assunto, com o que cada comando faz. Use quando você sabe o que quer mudar e só precisa da grafia certa.


:::info
**Em poucas palavras:** dentro de `interface <nome>`, `?` ou TAB mostram os comandos desta lista que valem ali. Os detalhes de cada assunto estão nas páginas indicadas em cada seção.

:::

# Um exemplo antes da lista

```
interface enp3s0
 description uplink-transito
 ipv4 address 198.51.100.1/24
 mtu 9000
 urpf strict
 tcp-mss 1400
 exit
```

* `description` dá um nome humano à porta.
* `ipv4 address` põe o endereço.
* `mtu 9000` aumenta o tamanho máximo de quadro.
* `urpf strict` descarta pacotes com origem que não volta por esta porta.
* `tcp-mss 1400` baixa o tamanho de segmento das conexões TCP que passam por aqui.

# Identificação e estado

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `description` | `<texto>` | Diz para que a interface serve, até 63 caracteres. Aparece em `show interface description` |
| `shutdown` |           | Derruba a interface administrativamente |
| `no shutdown` |           | Traz a interface de volta |
| `mac-address` | `<xx:xx:xx:xx:xx:xx>` | O MAC ao qual a interface responde |
| `linux-name` | `<nome>`  | **Outro** nome pelo qual o roteamento e o `ip` enxergam esta interface. Sem ele, toda interface já entra no Linux com o próprio nome. Ver [Interface: o nome no Linux](/s/wiki/doc/interface-o-nome-no-linux-linux-name-sCqdA3ArTz) |
| `exit`  |           | Sai da interface |

# Endereços

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `ipv4 address` | `<prefixo>` | Endereço IPv4. Pode repetir |
| `ipv6 address` | `<prefixo>` | Endereço IPv6. Pode repetir |
| `no ipv4 address` | `<prefixo>` | Remove **um** endereço, sem tocar nos outros |
| `ipv4 address dhcp` |           | O endereço IPv4, a rota padrão e os servidores DNS vêm de uma concessão DHCP. Ver [Interface: endereço por DHCP](/s/wiki/doc/interface-endereco-por-dhcp-YBlTOQGPcF) |
| `dhcp default-route distance` | `<1-255>` | A distância da rota padrão que a concessão dá. Sem ela, 254 |
| `ipv4 address pppoe` e as linhas `pppoe ...` |           | O IPv4 vem de uma sessão PPPoE que a caixa disca. Ver [Interface: endereço por PPPoE](/s/wiki/doc/interface-endereco-por-pppoe-AzLpjqagrE) |

Mais detalhes em [Interface: endereços e MTU](/s/wiki/doc/interface-enderecos-e-mtu-RKXYNxGC4N).

# Tamanho de pacote

A **MTU** é o maior pacote que a interface aceita de uma vez. O **MSS** é o maior pedaço de dados que uma conexão TCP põe em cada pacote.

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `mtu`   | `<576-9216>` | MTU, na interface e no par Linux dela. Sem ela, 1500 |
| `tcp-mss` | `<536-9000>` | Baixa o MSS de toda conexão TCP que atravessa a interface, nos dois sentidos. O IPv6 fica 20 abaixo. `no tcp-mss` tira |

# Tabela de roteamento, VLAN e MPLS

Uma **VRF** é uma tabela de roteamento separada, como um roteador dentro do roteador.

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `vrf`   | `<1-4294967295>` | A tabela de roteamento onde os endereços vivem. `0` tira a interface de uma |
| `vlan`  | `<1-4094> [inner <1-4094>]` | A tag da sub-interface |
| `mpls`  |           | Encaminha rótulos MPLS nesta interface, no plano de dados e no par do kernel. `no mpls` desliga os dois. O kernel precisa ter `mpls_router` carregado e `net.mpls.platform_labels` diferente de zero, senão a caixa recusa dizendo qual |

VLAN e VRF estão em [Interface: sub-interfaces, VRF, túneis, bundles e loopbacks](/s/wiki/doc/interface-sub-interfaces-vrf-tuneis-bundles-e-loopbacks-gu8S8z2jVH).

# Segurança e CGNAT

O **uRPF** confere se a origem de cada pacote voltaria pela mesma porta. Isso barra endereços de origem forjados.

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `urpf`  | `strict\|loose\|off` | Descarta pacotes cuja origem não volta por aqui |
| `cgnat` | `inside\|outside` | O lado desta interface no CGNAT: `inside` é por onde os assinantes chegam, `outside` é por onde o tráfego traduzido sai |
| `no cgnat` |           | Tira a interface do CGNAT |

# Anúncio de roteador IPv6

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `no ipv6 nd suppress-ra` |           | Anuncia esta caixa como roteador nesta porta (por padrão não anuncia) |
| `ipv6 nd suppress-ra` |           | Volta ao padrão: não anuncia |
| `ipv6 nd nat64` | `[<X:X::X:X/M>]` | Põe o prefixo NAT64 nos anúncios (PREF64, RFC 8781), para o CLAT do assinante. Sem prefixo, `64:ff9b::/96`. Pode repetir |
| `no ipv6 nd nat64` | `[<X:X::X:X/M>]` | Tira aquele prefixo dos anúncios, ou todos |

Detalhes em [Interface: IPv6, par de caixas, OSPF e IS-IS](/s/wiki/doc/interface-ipv6-par-de-caixas-ospf-e-is-is-UOCJpM87L1).

# Par de caixas (VRRP)

O **VRRP** deixa duas caixas disputarem um mesmo endereço de gateway: se uma cai, a outra assume.

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `vrrp`  | `<1-255> address <A.B.C.D\|X:X::X:X>` | Um endereço de serviço que esta caixa disputa com o par (RFC 5798). IPv4 ou IPv6, sem máscara. Pode repetir |
| `vrrp`  | `<1-255> priority <1-254>` | Quem fica com o endereço quando as duas estão boas. Maior ganha |
| `vrrp`  | `<1-255> track <interface> decrement <1-254>` | Quanto a prioridade cai quando aquela outra porta cai |
| `no vrrp` | `<1-255>` | Tira o roteador virtual inteiro desta interface |

Detalhes em [Interface: IPv6, par de caixas, OSPF e IS-IS](/s/wiki/doc/interface-ipv6-par-de-caixas-ospf-e-is-is-UOCJpM87L1).

# Protocolos de roteamento

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `ip ospf ...`, `ipv6 ospf6 ...` |           | OSPF e OSPFv3 nesta interface |
| `ip router isis`, `ipv6 router isis` | `<instância>` | IS-IS nesta interface, para IPv4 e para IPv6 |
| `isis ...` |           | Ajustes do IS-IS nesta interface |

A lista completa de cada protocolo está em [Interface: IPv6, par de caixas, OSPF e IS-IS](/s/wiki/doc/interface-ipv6-par-de-caixas-ospf-e-is-is-UOCJpM87L1).

# Só em bundles e túneis

| Comando | Vale em | O que faz |
|---------|---------|-----------|
| `member`, `lacp`, `load-balance` | bundle `ae<n>` | Portas do bundle e como ele negocia e espalha os fluxos. Ver [Interface: sub-interfaces, VRF, túneis, bundles e loopbacks](/s/wiki/doc/interface-sub-interfaces-vrf-tuneis-bundles-e-loopbacks-gu8S8z2jVH) |
| `tunnel mode`, `tunnel source`, `tunnel destination`, `tunnel underlay vrf` | túnel `tun<n>` | O tipo do túnel e as duas pontas. Ver [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd) |
| `quality probe`, `quality threshold`, `quality hold`, `quality hysteresis` | túnel `tun<n>` | Mede o túnel como caminho e o rebaixa quando está ruim. Ver [SD-WAN: escolha de caminho pela qualidade do link](/s/wiki/doc/sd-wan-escolha-de-caminho-pela-qualidade-do-link-kT0Hu3ukIi) |

# Ver também

* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — a visão geral e o roteiro das páginas
