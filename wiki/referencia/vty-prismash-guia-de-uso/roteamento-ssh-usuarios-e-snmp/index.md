# Roteamento, SSH, usuários e SNMP

Esta página é o mapa de tudo o que não é CGNAT na VTY: rotas estáticas, OSPF, IS-IS, BFD, política de roteamento, a placa do dataplane, DNS, SSH, contas e SNMP. Cada assunto tem uma página curta, com cada comando, o argumento e o efeito.


:::info
**Em poucas palavras:** tudo o que roteia fica debaixo de `router`. Os protocolos são do **FRR**, o conjunto de programas de roteamento da caixa. Todas essas mudanças exigem a capacidade de **administrador** (`prisma-admin` ou root).

:::

# Os blocos de roteamento

```
router static
router bgp <AS>
router ospf [vrf <nome>]
router ospf6
router isis <nome>
```

* `router static` guarda as rotas que ninguém aprende — as estáticas.
* `router bgp`, `router ospf`, `router ospf6` e `router isis` são os protocolos, que rodam no FRR.

Dentro de cada bloco, `?` e TAB oferecem as declarações que esta VTY modela. O resto da sintaxe do FRR também é aceito, e cada linha é conferida pelo próprio FRR na hora em que é digitada: uma linha que ele não aceita é recusada no prompt, com a resposta dele, e nada é guardado.

# Exemplo: a primeira rota de uma caixa nova

```
configure
 router static
  0.0.0.0/0 next-hop 200.150.0.1
  exit
 commit
```


1. `router static` entra no bloco das rotas estáticas.
2. `0.0.0.0/0 next-hop 200.150.0.1` cria a rota padrão.
3. `exit` sai do bloco e `commit` aplica.

# Interfaces e roteamento

As declarações de interface que importam para o roteamento estão com o resto do bloco em [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ):

* `mtu`, que muda a interface do dataplane **e** o TAP dela juntos (o TAP é a cópia da porta que o Linux e o FRR enxergam);
* `urpf strict|loose|off` — uRPF numa interface interna é o que impede uma origem forjada de ser traduzida;
* as linhas de OSPF e IS-IS na porta.


:::info
**Toda interface com um bloco** `**interface**` **existe para o roteamento com o próprio nome.** Não há linha a escrever: o par que o roteamento enxerga é criado sozinho. `linux-name` só serve para dar **outro** nome. Uma porta que "está configurada e não fala com ninguém" é outro assunto; o self-test do boot diz quais portas ficaram sem par, se alguma ficou.

:::

# Páginas deste assunto

## Roteamento

| Página | O que responde |
|--------|----------------|
| [Rotas estáticas: o bloco router static](/s/wiki/doc/rotas-estaticas-o-bloco-router-static-3enFCJi9d1) | Rotas estáticas na tabela principal e numa VRF |
| [OSPF e OSPFv3: os blocos router ospf e router ospf6](/s/wiki/doc/ospf-e-ospfv3-os-blocos-router-ospf-e-router-ospf6-NUWUHnuG1N) | Cada comando dos dois blocos, e como a interface entra na área |
| [IS-IS e a drenagem para manutenção](/s/wiki/doc/is-is-e-a-drenagem-para-manutencao-2BtiF2wV29) | O bloco `router isis` e o bit de sobrecarga |
| [BFD: a queda do vizinho em milissegundos](/s/wiki/doc/bfd-a-queda-do-vizinho-em-milissegundos-hdtiyIxNR1) | Sessões e perfis de BFD, e como BGP e estáticas os usam |
| [Ver a tabela de rotas e os daemons](/s/wiki/doc/ver-a-tabela-de-rotas-e-os-daemons-sHCGHdFNG0) | `show route` × `show ip route`, e quais daemons rodam |
| [Três armadilhas de roteamento](/s/wiki/doc/tres-armadilhas-de-roteamento-LQIpO8dYRR) | MTU que trava o OSPF, IS-IS fora do IP, pool com endereço de peering |
| [Listas de AS-path, de comunidade e route-maps](/s/wiki/doc/listas-de-as-path-de-comunidade-e-route-maps-ZtxK9WLZU8) | As listas e as route-maps |
| [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) | Vizinhos, `policy-options` e RPKI |

## Sistema, acesso e gerência

| Página | O que responde |
|--------|----------------|
| [Sistema, SSH, hostname, DNS e contas de usuário](/s/wiki/doc/sistema-ssh-hostname-dns-e-contas-de-usuario-GEgsKRdB1d) | O sistema, o SSH, o nome da caixa, o DNS e as contas de usuário |
| [SNMP e API de gerência no prismash](/s/wiki/doc/snmp-e-api-de-gerencia-no-prismash-rUPSDMbRvb) | O agente SNMP, a API gRPC e os certificados de cliente |

# Ver também

* [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U) — o que cada grupo pode mudar
* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — OSPF e IS-IS na porta, MTU, uRPF
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — vizinhos, `policy-options` e RPKI
* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb) — o que o agente SNMP responde
* [API de gerência (gRPC) — para quem integra](/s/wiki/doc/api-de-gerencia-grpc-para-quem-integra-TCbE6aUHgs) — o que a API oferece a quem integra: papéis, serviços, limites e health check
* [VTY prismash — guia de uso](/s/wiki/doc/vty-prismash-guia-de-uso-h6sDAK8Dsh) — os modos e a árvore de comandos
