# BGP numa VRF

Esta página mostra como dar a uma VRF de cliente o seu próprio BGP. Uma **VRF** é uma tabela de rotas separada dentro da caixa, como um roteador virtual.


:::info
**Em poucas palavras:** `router bgp <AS> vrf <nome>` aceita os mesmos vizinhos, famílias e políticas do bloco principal. A VRF precisa existir no Linux, com `vrf <nome> table <n>`.

:::

# Um exemplo comentado

```
configure
 vrf red table 10
 interface enp2s0
  vrf 10
  exit
 router bgp 65000 vrf red
  neighbor 10.10.0.2 remote-as 65010
  address-family ipv4 unicast
   neighbor 10.10.0.2 activate
  exit-address-family
  exit
 commit
```


1. `vrf red table 10`: cria o dispositivo da VRF `red` no Linux, na tabela 10.
2. `interface enp2s0` > `vrf 10`: põe a interface na mesma tabela (o `vrf <n>` das interfaces tem de ser o mesmo número do `table`) (veja [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ)).
3. `router bgp 65000 vrf red`: o BGP da VRF, com um vizinho e a família IPv4.

# Regras

* **O AS local é o do bloco.** O mesmo AS vizinho pode ser eBGP num bloco e iBGP em outro, e o aviso de `maximum-prefix` segue isso (veja [BGP: aviso de sessão eBGP sem maximum-prefix](/s/wiki/doc/bgp-aviso-de-sessao-ebgp-sem-maximum-prefix-aeLyySgqNh)).
* **Rotas entre VRFs** passam com `vrf-import`, por uma política. Veja [policy-options: rotas entre VRFs (vrf-import)](/s/wiki/doc/policy-options-rotas-entre-vrfs-vrf-import-bJmo3wyNlj).
* **Os nomes que começam por** `**prisma-**` são das VRFs da própria caixa: `vrf <nome> table` os recusa, e nenhuma rota entra nelas ou sai delas por `vrf-import`.
* Um mesmo endereço de vizinho no bloco principal e no bloco da VRF são dois vizinhos diferentes.

# Ver também

* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — a visão geral
* [Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE) — o `vrf-import` e as políticas
