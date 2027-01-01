# Configuração de BGP

Esta página é a porta de entrada do BGP no `prismash`: vizinhos, peer groups, famílias de endereço e o que a caixa recusa antes de mandar para o roteamento. É para quem está subindo um trânsito, um peering ou anunciando os prefixos públicos do CGNAT.


:::info
**Em poucas palavras:** `remote-as` cria a sessão; `activate`, dentro da família de endereço, faz a sessão carregar rotas; `network` anuncia o seu prefixo. A caixa confere a forma do que você digita e avisa o que o roteamento aceitaria em silêncio e deixaria a sessão muda.

:::

# Os termos desta página

* **BGP** é o protocolo com que a sua rede troca rotas com outras redes (trânsito, IX, clientes). Cada rede é um **AS**, identificado por um número.
* **Vizinho** (`neighbor`) é o roteador do outro lado de uma sessão BGP.
* **Família de endereço** (`address-family`) separa o que a sessão carrega: IPv4 unicast ou IPv6 unicast.
* **eBGP** é a sessão com outro AS; **iBGP**, com um roteador do seu próprio AS.

# Entrar no BGP

```
prisma> configure
prisma# [edit] router bgp 65000
prisma# [edit router bgp 65000]
```

`?` ou TAB listam o que vale ali dentro. Dentro de uma família de endereço, listam outro conjunto: são gramáticas diferentes, porque a mesma palavra significa coisas diferentes nos dois lugares.

# Uma sessão do começo ao fim

```
router bgp 65000
 bgp router-id 10.0.0.1
 neighbor 200.150.0.2 remote-as 65001
 neighbor 200.150.0.2 description transito-primario
 address-family ipv4 unicast
  neighbor 200.150.0.2 activate
  network 200.150.8.0/22
 exit-address-family
 exit
```


1. `bgp router-id 10.0.0.1`: o identificador desta caixa no BGP.
2. `neighbor 200.150.0.2 remote-as 65001`: **cria a sessão**. Sem ele, o FRR (o software de roteamento da caixa) recusa qualquer outra sentença daquele vizinho, e a caixa recusa antes, dizendo qual vizinho está faltando.
3. `description`: para que serve a sessão, para quem ler depois.
4. `address-family ipv4 unicast` + `activate`: faz a sessão **carregar** IPv4. Uma sessão que sobe e não carrega nada é uma sessão Established e muda.
5. `network 200.150.8.0/22`: o prefixo que esta caixa anuncia. Só é anunciado se estiver na tabela de rotas.


:::warning
Uma sessão **eBGP** sem `maximum-prefix` faz o `commit` avisar: um vizinho que vaza a tabela inteira enche a caixa. Veja [BGP: aviso de sessão eBGP sem maximum-prefix](/s/wiki/doc/bgp-aviso-de-sessao-ebgp-sem-maximum-prefix-aeLyySgqNh).

:::

# A senha

`neighbor <endereço> password <senha>` é o segredo em si, não um hash dele, e ele abre a sessão **no outro roteador** também. Por isso ele não é impresso de volta:

```
 neighbor 200.150.0.2 password <set, not shown>
```

* Vale tanto em `show running-config` quanto em `show this` dentro do bloco.
* Isso é só a exibição: a configuração salva e as revisões de rollback guardam o valor real, senão um rollback não conseguiria restaurar a sessão. É por isso que esses arquivos não são legíveis por qualquer um.

# Onde está cada assunto

| Página | O que ela responde |
|--------|--------------------|
| [BGP: comandos do router bgp e do vizinho](/s/wiki/doc/bgp-comandos-do-router-bgp-e-do-vizinho-JdPaV8Fkxv) | Tudo o que o `router bgp`, a família de endereço e um vizinho entendem |
| [BGP: sessão sem endereço no enlace (unnumbered)](/s/wiki/doc/bgp-sessao-sem-endereco-no-enlace-unnumbered-7cEYfv4ptO) | Subir a sessão pela interface, sem um /30 |
| [BGP: peer groups e faixas de escuta](/s/wiki/doc/bgp-peer-groups-e-faixas-de-escuta-8MiSz6rPRO) | Agrupar vizinhos, tirar um vizinho e aceitar sessões de uma faixa |
| [BGP numa VRF](/s/wiki/doc/bgp-numa-vrf-amobEvts80) | O BGP próprio de uma VRF de cliente |
| [BGP: política de roteamento, recusas e avisos](/s/wiki/doc/bgp-politica-de-roteamento-recusas-e-avisos-8ZxM1AwphI) | `policy-options` no BGP, route-maps, o que é recusado e o que é avisado |
| [BGP: validação de origem (RPKI) e operar a sessão](/s/wiki/doc/bgp-validacao-de-origem-rpki-e-operar-a-sessao-ffzE1SG8ip) | RPKI e os comandos para operar uma sessão |

# Como saber se deu certo

| Comando | O que mostra |
|---------|--------------|
| `show running-config` | A estrofe BGP como a caixa a lê de volta, com a senha omitida. |
| `show this` | Dentro do bloco, só o que está naquele nível. |
| `show bgp summary` | As sessões e quantos prefixos cada uma trouxe. |
| `show route` | O que **encaminha**. Uma rota que o BGP aprendeu e não está aí não move pacote nenhum. |

# Ver também

* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — prefix-lists, políticas e o prefixo público de um pool
* [Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE) — tudo o que `policy-options` aceita, e onde uma política se aplica
* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — como uma mudança é aplicada e desfeita
* [SD-WAN: hub e filiais com BGP](/s/wiki/doc/sd-wan-hub-e-filiais-com-bgp-h51eoJcmc2) — um desenho completo com faixas de escuta, BFD, dois hubs e a política que separa o overlay
