# GRE e IPIP: a origem que segue uma interface

Esta página mostra como montar um túnel GRE ou IPIP num link cujo endereço vem por DHCP e muda, e o que fazer na outra ponta quando ele muda.


:::info
**Em poucas palavras:** `tunnel source <interface>` faz o túnel usar o endereço que a interface tiver agora. Esta ponta se refaz sozinha; a outra ponta de um GRE ou IPIP **não** é avisada e precisa ter o `tunnel destination` trocado à mão. Para link com endereço que muda, prefira WireGuard ou IPsec.

:::

# Exemplo

```
interface tun0
 tunnel mode gre
 tunnel source enp3s0
 tunnel destination 203.0.113.2
 ipv4 address 10.255.0.1/30
 exit
```

A origem do túnel é o endereço que `enp3s0` tiver.

# O que a caixa faz sozinha

| Situação | O que acontece |
|----------|----------------|
| a concessão muda o endereço | a caixa refaz o túnel a partir do novo, sozinha, em 1,4 a 2 segundos |
| túnel configurado antes de a concessão chegar | é criado sem origem, não envia nada, e é refeito quando o endereço aparece |
| a interface fica sem endereço | o túnel fica como está |

`show tunnel` mostra a origem e de quem ela é: `192.0.2.106, enp3s0's, followed`.

# A outra ponta não é avisada


:::warning
**A outra ponta de um GRE ou IPIP não fica sabendo do endereço novo.** Ela identifica o túnel pelas duas pontas, e os pacotes do endereço novo não batem com nada lá até o `tunnel destination` dela ser trocado.

:::

O `commit check` avisa:

```
warning: a tunnel waits for its source's address
    tun0: enp3s0 holds none now; the tunnel is made, sends nothing, and is made
    again from the address enp3s0 takes
warning: a tunnel's far end is not told a new lease
    tun0 follows enp3s0's lease on this end; a GRE far end has no way to learn
    the new address, and its 'tunnel destination' must be changed there;
    WireGuard and IPsec learn it
```

Medido em laboratório: com a outra ponta trocada logo em seguida, o tráfego voltou 3,5 a 5 segundos depois de o endereço mudar, em GRE e em IPIP. Para um link cujo endereço muda, prefira WireGuard ou IPsec, que aprendem o endereço novo sozinhos.

# Próximo passo

[GRE e IPIP: tabelas, MTU e MSS](/s/wiki/doc/gre-e-ipip-tabelas-mtu-e-mss-aHmrVM9KJL)
