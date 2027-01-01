# Túneis WireGuard

Esta página mostra como configurar um túnel WireGuard na caixa, para ligar duas caixas, ou a caixa e um servidor Linux, um roteador de outro fabricante ou uma filial atrás de NAT, por um túnel cifrado e rodar BGP dentro dele.


:::info
**Em poucas palavras:** um túnel WireGuard é uma interface `tun<n>` com `tunnel mode wireguard`. Cada ponta tem uma chave privada e entrega a chave pública ao outro lado. É um par por túnel, e as chaves privadas nunca aparecem em tela.

:::

Endereços, VRF, MTU, MSS e roteamento funcionam como num túnel GRE ou IPIP (veja [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd)). Estas páginas tratam do que é diferente.

**Chave privada e chave pública**: o WireGuard usa um par de chaves por ponta. A privada fica só nesta caixa; a pública é a que você entrega ao outro lado.

# Um túnel, do começo ao fim

```
configure
 interface tun0
  tunnel mode wireguard
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel wireguard private-key generate
  tunnel wireguard peer-public-key 3p7bfXt9wbTTW2HC7OQ1Nz+DQ8hbeGdNrfx+FG+IK08=
  tunnel wireguard keepalive 10
  ipv4 address 10.255.0.1/30
  mtu 1420
  exit
 commit
```

`private-key generate` cria a chave desta ponta na própria caixa e mostra a chave **pública**, a que se entrega ao outro lado:

```
  tun0: a private key was generated, never shown.
  Give the peer this end's public key:
    hSDwCYkwp1R0i33ctD73Wg2/Og0mOBr066SpjqqbTmo=
```

Do outro lado o túnel é o espelho: a chave dele, a chave pública desta caixa em `peer-public-key` e `tunnel destination 192.0.2.1`.

# As páginas deste assunto

| Página | O que ela responde |
|--------|--------------------|
| [WireGuard: as linhas do túnel e as chaves](/s/wiki/doc/wireguard-as-linhas-do-tunel-e-as-chaves-uhn1ZYN3wt) | Cada linha `tunnel wireguard`, os padrões e como as chaves são feitas e guardadas |
| [WireGuard: NAT, DHCP, roteamento e MTU](/s/wiki/doc/wireguard-nat-dhcp-roteamento-e-mtu-TxeaGHyKib) | Túnel atrás de NAT, origem por DHCP, BGP e OSPF por dentro, e a MTU certa |
| [WireGuard: telas, monitoramento e recusas](/s/wiki/doc/wireguard-telas-monitoramento-e-recusas-XfQquX7THb) | `show tunnel`, SNMP, API e o que o `commit check` recusa |

# Ver também

* [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd): a interface de túnel, as tabelas, MTU e MSS
* [Túneis IPsec](/s/wiki/doc/tuneis-ipsec-dtBd8shjfW): o túnel IKEv2, para pares de outros fabricantes
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ): o vizinho
* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ): endereços, VRF, MTU e o resto do bloco
