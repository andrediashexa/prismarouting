# Política de roteamento (policy-options)

Esta é a referência de `policy-options` no `prismash`: como escrever as regras que decidem quais rotas entram, saem e com que atributos. É para quem escreve filtros de BGP ou decide o que entra no OSPF e no IS-IS.


:::info
**Em poucas palavras:** você escreve a política uma vez, com nome, no formato do Junos, e a aplica em quantos lugares precisar. Uma política é uma lista de **terms**; cada term diz o que a rota precisa casar (`from`), o que muda nela (`set`) e como a avaliação termina (`then`). No `commit`, a caixa a traduz para o que o roteamento entende.

:::

# Os termos desta página

* **Política** (`policy-statement`): um conjunto de regras com nome.
* **Term**: uma regra dentro da política. Os terms são lidos em ordem, como os itens de um checklist.
* **Prefix-list, community, as-path**: listas nomeadas que os terms citam. Uma **community** é uma etiqueta numérica que a rota BGP carrega; o **AS-path** é a lista de redes (ASs) por onde a rota passou.
* **Cadeia**: várias políticas aplicadas no mesmo lugar, uma depois da outra.

# Um exemplo completo

A política `SAIDA`, na forma em que a caixa a salva e em que você pode digitá-la ou colá-la:

```
policy-options
 prefix-list CLIENTES
  203.0.113.0/24
  exit
 community MARCA members 65000:100
 policy-statement SAIDA
  term 10
   from prefix-list CLIENTES
   set as-path-prepend 65000 65000
   then accept
   exit
  term 20
   from community MARCA
   then reject
   exit
  exit
 exit
```

O que ela faz:


1. `prefix-list CLIENTES` guarda a rede `203.0.113.0/24`.
2. `community MARCA` guarda a community `65000:100`.
3. `term 10`: a rota `203.0.113.0/24` é aceita com o AS 65000 repetido duas vezes no caminho (o **prepend**, que deixa o caminho mais longo e menos preferido lá fora).
4. `term 20`: uma rota com a community `MARCA` é rejeitada.
5. Qualquer outra rota não é decidida por nenhum term e recebe o **padrão do lugar** onde a política é aplicada (abaixo).

Para aplicá-la ao que se anuncia para um vizinho BGP: `neighbor 10.0.0.2 export SAIDA` na família de endereço (veja [policy-options: onde a política é aplicada e como conferir](/s/wiki/doc/policy-options-onde-a-politica-e-aplicada-e-como-conferir-JXcsifDmJc)).

# O caminho de uma rota pela política

Observe no diagrama que o primeiro term que aceita ou rejeita encerra tudo, e que a rota que ninguém decidiu passa para a política seguinte e, no fim, para o padrão do lugar.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    R["Rota chega<br/><small>203.0.113.0/24</small>"]
    subgraph A["Política BOGONS"]
        A1["term 10"]
        A2["term 20"]
    end
    subgraph B["Política CLIENTES"]
        B1["term 10"]
    end
    D["Padrão do lugar<br/><small>BGP: aceita<br/>OSPF/IS-IS: não exporta</small>"]
    OK(["Aceita, com os set"])
    NO(["Rejeitada"])
    R --> A1
    A1 -- "não casou" --> A2
    A1 -- "casou: then reject" --> NO
    A2 -- "casou: then next policy" --> B1
    A2 -- "ninguém decidiu" --> B1
    B1 -- "casou: then accept" --> OK
    B1 -- "ninguém decidiu<br/>e sem default-action" --> D
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class OK prisma
    class D ext
```

# A rota que nenhum term decidiu

O padrão depende de onde a política é usada, como no Junos:

| Onde a política é aplicada | Rota que nenhum term aceitou nem rejeitou |
|----------------------------|-------------------------------------------|
| `import` ou `export` num vizinho BGP | **aceita**                                |
| `export` para OSPF ou IS-IS | **não exportada**                         |
| `network ... policy`, `aggregate-address ... policy`, `table-policy` | **aceita**: anunciada, ou instalada       |
| `fib-policy`               | **instalada**                             |
| `default-originate policy`, `default-information originate ... policy` | **não conta**: sem um term que aceite, o default não é originado |
| `suppress-policy`          | **não suprimida**                         |
| as duas políticas de `advertise` | **fora**: não é anunciada nem conta como presente |
| `vrf-import ... policy`    | **não importada**: a VRF só recebe o que um term aceitou |

* **Para rejeitar o resto no BGP:** use `default-action reject` na política, ou termine com um term sem `from` e com `then reject`.
* **Para exportar o resto para um IGP:** use `default-action accept`, ou um term sem `from` e com `then accept`.
* **Numa cadeia:** a rota que nenhum term de uma política decidiu passa para a próxima. O `default-action` de uma política, quando existe, decide ali mesmo.

# Onde está cada assunto

| Página | O que ela responde |
|--------|--------------------|
| [policy-options: níveis, listas e communities](/s/wiki/doc/policy-options-niveis-listas-e-communities-85ecNs1bE9) | Os prompts, as listas de prefixos, as communities, os as-paths e o `default-action` |
| [policy-options: as condições from](/s/wiki/doc/policy-options-as-condicoes-from-GMkU3BNf1C) | Tudo o que um term pode exigir da rota, e como as condições se combinam |
| [policy-options: set, then e no](/s/wiki/doc/policy-options-set-then-e-no-Yyr1zRgdg1) | O que um term muda na rota e como ele termina |
| [policy-options: onde a política é aplicada e como conferir](/s/wiki/doc/policy-options-onde-a-politica-e-aplicada-e-como-conferir-JXcsifDmJc) | BGP, OSPF, IS-IS, FIB e VRFs; `show policy` e `test policy` |
| [policy-options: o que é recusado](/s/wiki/doc/policy-options-o-que-e-recusado-ksn0lwJAxa) | As recusas, uma a uma, e o que fazer |

# Ver também

* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — vizinhos, peer groups e famílias de endereço, onde `import` e `export` são aplicados
* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — o OSPF e o IS-IS, e as route-maps e listas escritas na forma do próprio roteamento
* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — como a política vai para o roteamento e como desfazer
* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — `show policy` ao lado dos outros
