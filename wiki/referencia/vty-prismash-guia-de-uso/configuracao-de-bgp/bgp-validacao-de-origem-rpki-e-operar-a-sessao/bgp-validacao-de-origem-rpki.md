# BGP: validação de origem (RPKI)

Esta página mostra como ligar o roteamento da caixa a um validador RPKI que você já opera, para que cada rota aprendida seja marcada e a sua política decida o que fazer com ela. Um provedor que valida origens no resto da rede não deveria ter, na borda, uma caixa que aceita o que lhe disserem.


:::info
**Em poucas palavras:** configure o validador em `rpki` com `rpki cache tcp ...` e, na política de entrada, negue `invalid` e deixe passar o resto. Não desconfie de `notfound`: no dia em que o validador cair, tudo vira `notfound`.

:::

# Como as peças se ligam

Observe no diagrama que o validador não está no caminho das rotas: ele só entrega a lista que a caixa usa para marcá-las.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    V[("Seu validador RPKI")]
    T["Trânsito<br/><small>AS 64500</small>"]
    P(["<b>Prisma</b><br/><small>marca cada rota:<br/>valid, invalid ou notfound</small>"])
    M["Sua política<br/><small>deny invalid<br/>permit o resto</small>"]
    F["Tabela de rotas"]
    V -. "lista de origens<br/>por RTR" .-> P
    T -- "rotas aprendidas" --> P
    P -- "rota marcada" --> M
    M -- "valid e notfound" --> F
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class V,T ext
```

# Um exemplo comentado

```
configure
 rpki
  rpki cache tcp 10.0.0.10 8282 preference 1
  exit
 route-map RM-TRANSITO-IN deny 5
  match rpki invalid
  exit
 route-map RM-TRANSITO-IN permit 10
  exit
 router bgp 65000
  neighbor 200.150.0.2 route-map RM-TRANSITO-IN in
  exit
 commit
```


1. `rpki cache tcp 10.0.0.10 8282 preference 1`: o validador, por RTR sobre TCP.
2. `route-map RM-TRANSITO-IN deny 5` com `match rpki invalid`: descarta o que o validador reprova.
3. `route-map RM-TRANSITO-IN permit 10`: deixa passar todo o resto.
4. `neighbor ... route-map RM-TRANSITO-IN in`: aplica na entrada do trânsito.


:::warning
Não esqueça a segunda cláusula (`permit 10`). Sem ela, a route-map nega tudo no fim, que é o comportamento normal de uma política, e aqui filtraria a sessão inteira em vez de filtrar só o inválido.

:::

Em `policy-options`, a condição equivalente é `from validation-state` (veja [policy-options: as condições from](/s/wiki/doc/policy-options-as-condicoes-from-GMkU3BNf1C)).

# O que o bloco `rpki` entende

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `rpki cache tcp` | `<host> <porta> [source <A.B.C.D>] preference <1-255>` | Um validador, por RTR sobre TCP. |
| `rpki cache ssh` | `<host> <porta> <usuário> <chave-privada> [known-hosts] [source <A.B.C.D>] preference <1-255>` | Um validador, por RTR sobre SSH. |
| `rpki polling_period` | `<1-86400>` | Segundos entre as atualizações. |
| `rpki expire_interval` | `<600-172800>` | Segundos até descartar o que o validador mandou. |
| `rpki retry_interval` | `<1-7200>` | Segundos até tentar de novo um validador perdido. |
| `rpki reset` |           | Descarta o que os validadores mandaram e pergunta de novo. |

**A palavra do transporte não é opcional.** A forma é `rpki cache tcp <host> <porta> [source <A.B.C.D>] preference <1-255>`, ou `rpki cache ssh ...`. Omitir o `tcp` não é um atalho: é um comando desconhecido, e a caixa o recusa como recusaria qualquer palavra que não existe.

# As duas coisas que o `commit` avisa

Escrever a política antes de configurar o cache é uma ordem legítima de trabalho, então nada disso é recusa. Mas as duas coisas mudam o que a política faz, e em silêncio:

```
warning: no RPKI cache is configured, so every route is notfound and this
    clause matches all of them
    match rpki notfound
```

* **Sem cache, tudo é** `**notfound**`**.** Uma cláusula em `notfound` casa **todas** as rotas da caixa.
* **O outro lado também é avisado**, com a frase equivalente: uma cláusula em `valid` ou `invalid` não casa **nenhuma**, porque sem validador nenhuma rota chega a ser uma coisa nem outra.

A mesma política, com e sem cache, faz coisas opostas.

# Quando aparece `bgpd is not running`

O suporte a RPKI vem num pacote separado do roteamento, `frr-rpki-rtrlib`. A appliance já o instala. O sintoma de quando ele falta é enganoso:

```
bgpd is not running
```

Toda e qualquer palavra de RPKI responde isso, porque o roteamento se recusa a subir quando mandam carregar um módulo que ele não acha. Parece roteamento caído; é módulo ausente. Por isso o autoteste de boot confere o módulo **pelo nome**, e não pela versão do roteamento, que informa suporte a RPKI esteja o módulo presente ou não.

# Próximo passo

* [BGP: quando o validador RPKI cai](/s/wiki/doc/bgp-quando-o-validador-rpki-cai-yg8ZjWVwdd)
