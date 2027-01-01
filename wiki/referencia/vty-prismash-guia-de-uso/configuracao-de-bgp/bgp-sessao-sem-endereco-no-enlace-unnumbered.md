# BGP: sessão sem endereço no enlace (unnumbered)

Esta página mostra como subir um trânsito ou peering com um vizinho diretamente conectado sem gastar um /30 no enlace. A sessão sobe pelo endereço de enlace local (IPv6 `fe80::`) que os dois lados já têm, e o vizinho é a **interface**.


:::info
**Em poucas palavras:** `neighbor <interface> interface remote-as external`. Use o nome com que o roteamento conhece a interface. O outro lado precisa mandar anúncios de roteador (RA); sem eles a sessão fica em Idle com AS 0.

:::

# Um exemplo comentado

```
router bgp 65000
 neighbor vppwan0 interface remote-as external
 address-family ipv4 unicast
  neighbor vppwan0 activate
 exit-address-family
 exit
```

* `neighbor vppwan0 interface`: o vizinho é quem está do outro lado da `vppwan0`.
* `remote-as` vai na mesma linha, e aceita `external`, `internal` ou o número do AS. `external` é o caso comum: qualquer AS diferente do seu serve, o que é exatamente o que se quer num enlace ponto a ponto onde o outro lado é quem diz quem é.
* `activate` na família IPv4: a sessão carrega IPv4. Rotas IPv4 por cima de uma sessão IPv6 são o que `capability extended-nexthop` trata (veja [BGP: comandos do router bgp e do vizinho](/s/wiki/doc/bgp-comandos-do-router-bgp-e-do-vizinho-JdPaV8Fkxv)).

## Com peer group

A forma com peer group é a mesma:

```
 neighbor UPLINKS peer-group
 neighbor UPLINKS remote-as external
 neighbor vppwan0 interface peer-group UPLINKS
```

# Qual nome de interface usar

O nome ali é o nome pelo qual **o roteamento** conhece a interface: o mesmo que vale em `passive-interface` e nas estrofes de OSPF e IS-IS. Uma interface do `linux_cp` atende por mais de um nome, e quem escrever o nome do dataplane recebe um aviso dizendo qual é o outro:

```
warning: FRR knows this interface as vppwan0, not host-veth-vpp: written this
    way the session has nothing to run over
    neighbor host-veth-vpp interface remote-as external
```

**Como ler o aviso:** o motivo vem primeiro e a sentença recusada vem por último, numa linha só dela. A sentença é o que você vai procurar no `show configuration` e digitar de novo, então ela sai inteira e num pedaço só; o motivo é quebrado na largura do console.

# Quando a sessão fica em Idle com AS 0


:::warning
O enlace precisa carregar os anúncios de roteador do vizinho (router advertisement) para que o roteamento descubra o endereço de enlace local do outro lado. É assim que uma sessão sem endereço encontra com quem falar. Sem isso a sessão fica em Idle com AS 0, mesmo com a configuração inteira certa.

:::

* Deste lado não há nada a habilitar: o que chega pela interface é entregue ao roteamento.
* Se a sessão ficar em Idle com AS 0, o que falta está do outro lado ou no caminho: um vizinho que não anuncia, ou um enlace que não entrega o multicast de enlace local.

# Como saber se deu certo

* `show bgp summary`: a sessão deve sair de Idle e mostrar o AS do vizinho.
* `show bgp neighbors <interface>`: mostra o endereço aprendido quando ele chega, e `(unspec)` enquanto não chegou.

# Ver também

* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — a visão geral
* [BGP: o que é recusado antes do roteamento](/s/wiki/doc/bgp-o-que-e-recusado-antes-do-roteamento-jckVLsnrky) — sessão sem endereço apontada para interface que não existe
