# Túneis IPsec

Esta página mostra como configurar um túnel IPsec (IKEv2) na caixa, para ligá-la a outra caixa, ou a um roteador ou firewall de outro fabricante, por um túnel cifrado e rodar BGP dentro dele.


:::info
**Em poucas palavras:** um túnel IPsec é uma interface `tun<n>` com `tunnel mode ipsec`. As duas pontas se autenticam por chave pré-compartilhada ou por certificado. O túnel é **baseado em rota**: ele é uma interface, e o roteamento decide o que passa por ele.

:::

Endereços, VRF, MTU, MSS e roteamento funcionam como num túnel GRE, IPIP ou WireGuard (veja [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd)). Estas páginas tratam do que é diferente.

Alguns termos:

* **IKE** é a conversa em que as duas pontas se autenticam e combinam as chaves. A caixa fala só a versão 2 (IKEv2).
* **SA** (associação de segurança) é o acordo resultante: chaves, suíte de cifra e prazo. Há uma SA do IKE e as SAs de dados (**ESP**, a parte que cifra os pacotes).
* **Chave pré-compartilhada** é uma senha igual nas duas pontas.

# Um túnel, do começo ao fim

Na matriz, um túnel para uma filial cujo endereço ela conhece, com chave pré-compartilhada:

```
configure
 interface tun0
  tunnel mode ipsec
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel ipsec preshared-key generate
  ipv4 address 10.255.0.1/30
  mtu 1400
  exit
 commit
```

`preshared-key generate` cria a chave na própria caixa e a mostra **uma vez**, naquele prompt. O outro lado precisa da mesma:

```
  tun0: a preshared key was generated.
  The peer needs the same one, and this is the only time this box shows it:
    Zk3x9pQ2-vB7sT4mN8wR1yC6dF0hJ5aLeU2iO7gK3c
```

Do outro lado o túnel é o espelho: `tunnel destination 192.0.2.1` e a mesma chave em `tunnel ipsec preshared-key`.

# As páginas deste assunto

| Página | O que ela responde |
|--------|--------------------|
| [IPsec: as linhas do túnel e as suítes](/s/wiki/doc/ipsec-as-linhas-do-tunel-e-as-suites-rSpFWJeGxu) | Cada linha `tunnel ipsec`, os padrões e as suítes que a caixa recusa |
| [IPsec: certificados](/s/wiki/doc/ipsec-certificados-kxkGeH1dKY) | Importar certificado e CA, e um túnel que os usa |
| [IPsec: par baseado em política e GRE sobre IPsec](/s/wiki/doc/ipsec-par-baseado-em-politica-e-gre-sobre-ipsec-ScxVz03HZo) | Como falar com um roteador ou firewall que protege só duas redes, ou espera GRE cifrado |
| [IPsec: filial atrás de NAT, com DHCP e renovação](/s/wiki/doc/ipsec-filial-atras-de-nat-com-dhcp-e-renovacao-C1Dk3XhKQ2) | Filial com endereço que muda, renovação das chaves e par morto |
| [IPsec: telas, monitoramento e recusas](/s/wiki/doc/ipsec-telas-monitoramento-e-recusas-HFdQcK7iTZ) | `show tunnel`, `show ipsec`, log, SNMP, API, CGNAT e o que o `commit check` recusa |

# Ver também

* [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd): a interface de túnel, as tabelas, MTU e MSS
* [Túneis WireGuard](/s/wiki/doc/tuneis-wireguard-DPuWoBURox): o outro túnel cifrado
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ): o vizinho
