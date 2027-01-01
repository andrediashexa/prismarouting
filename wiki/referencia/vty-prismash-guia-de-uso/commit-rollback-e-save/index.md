# commit, rollback e save

Esta página explica como uma mudança passa a valer na caixa: você edita um rascunho, confere, aplica e grava. É para todo mundo que configura pela VTY.


:::info
**Em poucas palavras:** nada do que você digita chega ao equipamento antes do `commit`. `commit` faz valer agora; `save` faz continuar valendo depois do reboot. São dois passos, e esquecer o segundo é o erro mais comum.

:::

# O modelo: candidata, em vigor e salvo

O modelo é o do Juniper. Você edita uma **configuração candidata** (um rascunho), revisa, e só então aplica.

Observe no desenho que o `commit` e o `save` são setas diferentes: uma muda o que vale agora, a outra o que está no disco.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    E["Você digita<br/><small>no modo configure</small>"]
    C["Candidata<br/><small>rascunho, ainda não vale</small>"]
    R(["<b>Em vigor</b><br/><small>o que a caixa faz agora</small>"])
    D[("Arquivo salvo<br/><small>prisma-routing.conf</small>")]
    V["Configuração anterior<br/><small>volta a valer</small>"]
    E -- "cada linha entra<br/>no rascunho" --> C
    C -- "commit:<br/>passa a valer" --> R
    R -- "save:<br/>grava no disco" --> D
    R -- "rollback N: uma revisão<br/>volta a ser rascunho" --> C
    R -. "commit confirmed<br/>sem confirmação" .-> V
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class R prisma
```

# Exemplo completo

O fim do exemplo de [Pool: remover um ajuste e o exemplo completo](/s/wiki/doc/pool-remover-um-ajuste-e-o-exemplo-completo-IOvTBrSpZc), depois de digitadas as linhas do pool dentro de `configure`:

```
 show configuration compare
 commit check
 commit comment "pool residencial inicial"
 exit
save
```


1. Até aqui, as linhas digitadas mudaram só a candidata. Nada mudou na caixa ainda.
2. `show configuration compare` mostra só o que vai mudar em relação ao que está valendo.
3. `commit check` valida sem tocar no equipamento.
4. `commit comment` aplica — a mudança passa a valer — e deixa uma nota na revisão.
5. `exit` volta ao modo operacional.
6. `save` grava no disco, para sobreviver ao reboot.

# Conferir antes de aplicar

| Comando | O que mostra |
|---------|--------------|
| `show configuration` | a candidata inteira |
| `show configuration compare` | só o que muda em relação ao que está valendo |
| `commit check` | valida sem tocar no equipamento |

* `show configuration compare` responde `no differences` quando a candidata é igual ao que está valendo. É o jeito de saber, antes de sair, se há alguma coisa por aplicar.
* Quem seria remapeado sai do `commit check` e, com os mesmos números, da recusa do `commit` comum que pede `commit remap`.
* Uma troca em muitas linhas pode ser vista antes de entrar na candidata: `replace pattern <regex> with <substituto> | compare` mostra a diferença e diz se o resultado passaria, sem guardar nada.
* `replace pattern` e `rename` mudam só a candidata. Então tudo nesta página — `show configuration compare`, `commit check`, `commit confirmed`, `rollback 0` — vale para o resultado como vale para linhas digitadas. As duas estão em [VTY prismash — guia de uso](/s/wiki/doc/vty-prismash-guia-de-uso-h6sDAK8Dsh).

# Sair sem aplicar

`exit` no topo do modo de configuração volta ao modo operacional e **descarta** a candidata. Se ela tinha alguma coisa que não foi aplicada, a caixa avisa na saída — e o que foi descartado não volta:

```
warning: uncommitted changes were discarded (use 'commit' to apply them)
```

Depois de um `commit` que aplicou tudo, esse aviso não aparece.

# Páginas deste assunto

| Página | O que responde |
|--------|----------------|
| [commit e suas variantes](/s/wiki/doc/commit-e-suas-variantes-U227wMdBkM) | As formas do `commit` (`check`, `confirmed`, `remap`, `at`...) e o que cada uma faz |
| [O que o commit recusa, e o que fazer](/s/wiki/doc/o-que-o-commit-recusa-e-o-que-fazer-TphElCCkRE) | Cada recusa do `commit` e a saída para ela |
| [rollback: voltar a uma configuração anterior](/s/wiki/doc/rollback-voltar-a-uma-configuracao-anterior-83hi35UUwy) | Como carregar uma revisão antiga e aplicá-la |
| [save: gravar para sobreviver ao reboot](/s/wiki/doc/save-gravar-para-sobreviver-ao-reboot-pHipMPPeDb) | O que o `save` grava, onde, e o cuidado com `commit confirmed` |
| [O que acontece no boot](/s/wiki/doc/o-que-acontece-no-boot-DdngLhbvAg) | Como a caixa carrega o arquivo salvo e o que ela recusa ou tolera |

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — quais mudanças exigem `commit remap`
* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt) — a ordem de boot que aplica o que foi salvo
