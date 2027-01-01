# WireGuard: NAT, DHCP, roteamento e MTU

Esta página mostra como deixar um túnel WireGuard estável atrás de NAT ou com endereço por DHCP, como rodar BGP e OSPF por dentro dele e qual MTU usar.


:::info
**Em poucas palavras:** o lado atrás do NAT tem `tunnel destination` e `keepalive`. Os endereços do túnel são /30 ou /31. BGP funciona direto; OSPF precisa de `non-broadcast`. `mtu 1420` numa WAN de 1500.

:::

# Atrás de NAT

| Lado | O que configurar |
|------|------------------|
| atrás do NAT | `tunnel destination` e `keepalive` |
| com endereço público | pode deixar `tunnel destination` de fora: aprende o endereço e a porta do NAT no primeiro handshake |


:::info
**Atrás de NAT, é o keepalive que mantém o túnel alcançável.** Um NAT esquece um fluxo parado depois do seu tempo limite de UDP, e a partir daí o lado de fora não alcança mais o de dentro. Medido em laboratório, com um NAT de 20 segundos de tempo limite e o túnel parado por 45 segundos: com `keepalive 10` no lado de trás do NAT, 5 de 5 pings passaram; sem keepalive, 0 de 5. Use um keepalive menor que o tempo limite do NAT; 25 segundos é o valor usual.

:::

# Origem por DHCP

Com `tunnel source <interface>`, a origem é o endereço que aquela interface tiver, e o túnel acompanha uma concessão DHCP que troca de endereço:

* a caixa refaz o túnel a partir do endereço novo;
* a outra ponta aprende o endereço no handshake seguinte, sem ninguém mexer nela.

Medido em laboratório: o tráfego voltou 5 segundos depois de o endereço mudar. É o modo indicado para o link de uma filial cujo endereço muda.

# Roteamento dentro dele

O BGP roda num túnel WireGuard como em qualquer interface:

```
router bgp 4200000001
 neighbor 10.255.0.2 remote-as external
 exit
```

| Regra | Por quê |
|-------|---------|
| **Os endereços do túnel são** `**/30**` **ou** `**/31**` (`/126` ou `/127` em IPv6) | a caixa alcança o par pelo outro endereço dessa sub-rede; o `commit check` recusa qualquer outro tamanho |
| **Os hellos comuns do OSPF não atravessam o WireGuard** | vão para um endereço multicast, que o túnel não leva. O OSPF funciona com `ip ospf network non-broadcast` no túnel e um `neighbor` em `router ospf`; o `commit check` avisa quando isso falta. O BGP não precisa de nada |
| `**tunnel underlay vrf**` **é recusado** | o túnel WireGuard envia e recebe na tabela principal, então a WAN dele precisa estar na tabela principal |

Medido em laboratório: eBGP entre duas caixas e entre uma caixa e um servidor Linux atrás de NAT, as rotas na tabela de encaminhamento e tráfego entre as redes de cada lado. E de novo, igual, depois de `save`, as duas caixas reiniciadas e a configuração salva carregada, com as mesmas chaves públicas.

# MTU

**MTU** é o tamanho máximo de pacote que passa sem ser quebrado. O WireGuard soma 60 bytes a cada pacote sobre IPv4 (80 sobre IPv6). `mtu 1420` numa WAN de 1500 bytes faz os pacotes cheios caberem sem fragmentar.

# Próximo passo

[WireGuard: telas, monitoramento e recusas](/s/wiki/doc/wireguard-telas-monitoramento-e-recusas-XfQquX7THb)
