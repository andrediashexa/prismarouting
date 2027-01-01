# IPsec: par baseado em política e GRE sobre IPsec

Esta página mostra como ligar a caixa a roteadores e firewalls de outros fabricantes que não trabalham com túnel baseado em rota: os que protegem só o tráfego entre duas redes definidas e os que esperam GRE protegido por IPsec.


:::info
**Em poucas palavras:** para um par baseado em política, diga a ele quais redes proteger com `local-selector` e `remote-selector`, e aponte a rota para o outro endereço da sub-rede do túnel. Para GRE sobre IPsec, use um túnel GRE com `tunnel protection ipsec`.

:::

# Com um par baseado em política

Muitos roteadores e firewalls são configurados por política: protegem só o tráfego entre duas redes definidas (por exemplo `10.20.0.0/24` do lado deles e `10.1.0.0/24` deste). Quando a caixa inicia, ela propõe tudo, e um par desses recusa (`TS_UNACCEPTABLE`).

**1. Diga a ele o que a política dele espera:**

```
configure
 interface tun0
  tunnel ipsec local-selector 10.1.0.0/24
  tunnel ipsec remote-selector 10.20.0.0/24
  exit
 commit
```

**2. Crie a rota para a rede do outro lado.** O próximo salto é o outro endereço da sub-rede do túnel, que não precisa existir do outro lado:

```
configure
 router static
  10.20.0.0/24 next-hop 10.255.0.2
  exit
 commit
```

O `commit check` recusa uma rota que aponta para o túnel só pelo nome: o plano de dados descartaria tudo o que ela leva.

# GRE sobre IPsec

Para um par que espera GRE protegido por IPsec (modo transporte), use um túnel GRE com `tunnel protection ipsec` e as mesmas linhas `tunnel ipsec`:

```
configure
 interface tun2
  tunnel mode gre
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel protection ipsec
  tunnel ipsec preshared-key generate
  tunnel ipsec local-id hub-gre
  tunnel ipsec remote-id branch-gre
  ipv4 address 10.255.2.1/30
  exit
 commit
```

* **O GRE protegido nunca sai às claras.** Do momento em que é criado até o IKE acordar as SAs, e sempre que ficar sem elas, o que ele levaria é descartado.
* Um túnel IPsec e um GRE sobre IPsec entre as mesmas duas caixas precisam de identidades diferentes (`local-id`, `remote-id`).

# Próximo passo

[IPsec: filial atrás de NAT, com DHCP e renovação](/s/wiki/doc/ipsec-filial-atras-de-nat-com-dhcp-e-renovacao-C1Dk3XhKQ2)
