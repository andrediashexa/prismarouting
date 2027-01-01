# Configuração de interface

Esta página mostra como configurar uma interface na VTY: endereços, VLAN, VRF, MTU, MAC, estado administrativo, filtro de origem, o lado do CGNAT, VRRP, OSPF e IS-IS na porta, loopbacks, bundles LACP e túneis. Use quando estiver subindo um enlace, terminando assinantes em VLAN ou investigando uma porta que não passa tráfego.


:::info
**Em poucas palavras:** você entra na interface com `interface <nome>`, escreve as linhas que quer, sai com `exit` e aplica com `commit`. Cada assunto tem uma página própria, listada no roteiro abaixo.

:::

# Como entrar numa interface

Você entra numa interface a partir do modo de configuração, e sai com `exit`:

```
prisma> configure
prisma# [edit] interface enp3s0
prisma# [edit interface enp3s0]
```

O prompt diz em qual interface você está. `?` ou TAB listam o que vale ali dentro, e nada além disso.

Mudar uma interface exige a capacidade de **administrador**. A exceção é o lado do CGNAT (`cgnat inside|outside`), que uma conta `cgnat-operator` também pode mudar.

# Um exemplo completo

Este exemplo sobe um uplink com descrição, endereço IPv4 e IPv6 e MTU maior. Cada linha está comentada logo abaixo.

```
prisma> configure
prisma# [edit] interface enp3s0
prisma# [edit interface enp3s0] description uplink-transito
prisma# [edit interface enp3s0] ipv4 address 198.51.100.1/24
prisma# [edit interface enp3s0] ipv6 address 2001:db8::1/64
prisma# [edit interface enp3s0] mtu 9000
prisma# [edit interface enp3s0] no shutdown
prisma# [edit interface enp3s0] exit
prisma# [edit] commit
```


1. `interface enp3s0` entra na interface. O nome é o que o dataplane (a parte da caixa que encaminha os pacotes) dá à porta.
2. `description` diz para que a porta serve. Aparece em `show interface description`.
3. `ipv4 address` e `ipv6 address` põem os endereços. Cada um pode se repetir.
4. `mtu 9000` aceita quadros maiores. Sem essa linha, a interface fica em 1500.
5. `no shutdown` garante que a interface está no ar.
6. `exit` sai da interface, e `commit` aplica tudo de uma vez.

Para conferir, use `show interface enp3s0`. A página [Interface: como conferir](/s/wiki/doc/interface-como-conferir-HdWdOjMF4I) explica como ler a resposta.

# Roteiro das páginas

| Página | O que ela responde |
|--------|--------------------|
| [Interface: todos os comandos](/s/wiki/doc/interface-todos-os-comandos-8MfggM0DA7) | A lista de tudo o que uma interface entende, por assunto, com o efeito de cada comando |
| [Interface: endereços e MTU](/s/wiki/doc/interface-enderecos-e-mtu-RKXYNxGC4N) | Como pôr e tirar endereços e qual MTU a interface usa |
| [Interface: endereço por DHCP](/s/wiki/doc/interface-endereco-por-dhcp-YBlTOQGPcF) | Como a caixa pede endereço, rota padrão e DNS a um provedor por DHCP |
| [Interface: endereço por PPPoE](/s/wiki/doc/interface-endereco-por-pppoe-AzLpjqagrE) | Como a caixa disca uma sessão PPPoE num link de provedor |
| [Interface: o nome no Linux (linux-name)](/s/wiki/doc/interface-o-nome-no-linux-linux-name-sCqdA3ArTz) | Como o roteamento enxerga cada porta e quando dar outro nome a ela |
| [Interface: shutdown e no](/s/wiki/doc/interface-shutdown-e-no-lbertlxtpI) | O que acontece ao derrubar uma porta e ao tirar um ajuste |
| [Interface: como conferir](/s/wiki/doc/interface-como-conferir-HdWdOjMF4I) | Como ler o relatório de uma interface e quais comandos usar para conferir |
| [Interface: sub-interfaces, VRF, túneis, bundles e loopbacks](/s/wiki/doc/interface-sub-interfaces-vrf-tuneis-bundles-e-loopbacks-gu8S8z2jVH) | VLAN, VRF, túneis GRE e IPIP, bundles LACP e loopbacks |
| [Interface: IPv6, par de caixas, OSPF e IS-IS](/s/wiki/doc/interface-ipv6-par-de-caixas-ospf-e-is-is-UOCJpM87L1) | Anúncio de roteador, PREF64, o par de caixas, OSPF e IS-IS, e as placas do dataplane |

# Ver também

* [Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ) — o nível `cgnat`, e o que o lado de cada interface significa
* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — os blocos `router ospf`, `router ospf6` e `router isis`
* [Alta disponibilidade](/s/wiki/doc/alta-disponibilidade-Zc1pBKocic) — o par de caixas e o que o VRRP preserva
* [uRPF e origens forjadas](/s/wiki/doc/urpf-e-origens-forjadas-1Mb4LB6Dhf) — quando usar `strict` e quando `loose`
* [Multi-tenant com VRF](/s/wiki/doc/multi-tenant-com-vrf-3PDsWxfy6D) — quando cada cliente tem a própria tabela
