# show bgp, ospf e isis: a adjacência e o que chegou a encaminhar

Esta página mostra como conferir as sessões BGP, OSPF e IS-IS e se as rotas delas chegaram ao dataplane. Use quando uma adjacência não sobe ou quando o roteamento parece saudável e o tráfego não passa.


:::info
**Em poucas palavras:** são cinco comandos: `show bgp summary`, `show ospf neighbor`, `show ospf interface`, `show isis adjacency` e `show isis interface`. O que eles acrescentam ao que o roteamento já responde é a **última linha**: quantos prefixos daquele protocolo estão na tabela que de fato encaminha.

:::

**Por que a última linha importa.** Uma rota que o roteamento tem e o dataplane nunca recebeu é invisível em qualquer comando que responda pelo roteamento. Olhadas separadamente, as duas metades ficam com cara de saudáveis.

# Exemplo: `show ospf neighbor`

```
prisma> show ospf neighbor
  Neighbour         Interface      State            Dead       Up
  10.0.0.2          vppwan0        Full/DR          38         00:12:41

  1 adjacency(ies), 1 full
  all 3 OSPF prefix(es) are in the forwarding table
```

| Coluna | O que significa |
|--------|-----------------|
| `Neighbour` | O vizinho       |
| `Interface` | A interface, com o nome que o roteamento enxerga |
| `State` | O estado da adjacência; `Full` é a adjacência completa |
| `Dead` | Segundos até o vizinho ser dado como caído, se nada chegar |
| `Up`   | Há quanto tempo a adjacência está de pé |

**O normal:** a contagem de adjacências bate com a de `full`, e a última linha diz `all ... prefix(es) are in the forwarding table`.

**O que indica problema:** quando algum prefixo não chegou, a linha diz **quantos** e nomeia até cinco:

```
  2 of 7 OSPF prefix(es) are NOT in the forwarding table
    10.20.0.0/24
    10.20.1.0/24
    'show route verbose' compares the two tables in full
```

# `show bgp summary`

Traz uma linha por sessão: vizinho, AS, estado, prefixos recebidos e há quanto tempo está de pé. Depois vêm a contagem de sessões estabelecidas e a mesma última linha sobre a tabela que encaminha. O resto de `show bgp` é repassado ao roteamento sem alteração.

# A adjacência que para em `Exchange`

`show ospf neighbor` é onde a caixa diz uma coisa que o roteamento não diz: **uma adjacência que não sai de** `**Exchange**` **quase sempre é MTU**.

* O OSPF leva o MTU da interface dentro dos pacotes de descrição da base.
* Quem recebe descarta os que anunciam um MTU maior que o seu **sem registrar nada, nos dois lados**.
* É a falha que custa uma tarde em vez de um minuto.

A caixa não tem como saber o MTU do outro lado, mas sabe o que **ela** está anunciando, e é esse o número a comparar. Nesta caixa, quem anuncia é a interface do lado do sistema, que começa na MTU da interface do dataplane: 1500 desde a 0.152.1, 9000 numa caixa instalada antes. Confira os dois lados antes de mais nada. Se não puder igualá-los, `ip ospf mtu-ignore` na interface é a saída.

# `show ospf interface` e `show isis interface`

Mostram o que cada protocolo acredita sobre cada interface, ao lado do que o dataplane tem.

```
prisma> show isis interface
  Interface      Area       Circuit   State      Level   Metric   Neighbours
  vppwan0        CORE       0x1       Up         L2      10       0
```

No IS-IS, essa tela responde uma pergunta específica: um circuito `Up` com **zero** vizinhos, e por quê.

**Zero vizinhos num circuito** `**Up**` é o sintoma do IS-IS não estar sendo entregue ao sistema. Os quadros de IS-IS não andam sobre IP: andam direto sobre o enlace, e precisam ser entregues explicitamente. Sem isso, a caixa dá boot, commita limpo, o processo de IS-IS sobe, a configuração lê de volta certa **e a adjacência nunca forma**. A tela diz isso, em vez de deixar você com um contador.

`show isis adjacency` é a mesma leitura por vizinho, com a mesma última linha sobre a tabela que encaminha.

# Ver também

* [show route: a tabela que encaminha](/s/wiki/doc/show-route-a-tabela-que-encaminha-L2wSG2aCfK) — `show route verbose` compara as duas tabelas inteiras
* [Interface: OSPF e IS-IS na porta](/s/wiki/doc/interface-ospf-e-is-is-na-porta-8CEpGIh35K) — as linhas de OSPF e IS-IS na interface
* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a visão geral e o roteiro
