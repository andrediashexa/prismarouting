# policy-options: recusas no commit

Algumas recusas só aparecem no `commit`, quando a caixa olha a configuração inteira junta. Esta página lista cada uma e a mensagem. Em todas, nada é aplicado.


:::info
**Em poucas palavras:** o `commit` confere se tudo o que os terms citam existe, se as políticas não se chamam em roda e se o roteamento aceitou a tradução. Se o roteamento recusar alguma linha, o commit é desfeito e a caixa volta ao estado anterior.

:::

# Um exemplo

Um term que cita uma lista que ainda não foi criada é aceito no prompt (você pode escrever o term antes da lista). No `commit`, a caixa responde:

`policy-statement <política> term <term>: no prefix-list <lista>`

Crie a lista em `policy-options` e faça o `commit` de novo.

# As recusas

| No `commit`, quando há | A caixa diz |
|----------------------|-------------|
| Um term que cita uma `prefix-list`, `community`, `large-community`, `extended-community`, `as-path` ou política que não existe | `policy-statement <política> term <term>: no prefix-list <lista>` (ou o tipo que for); nada é aplicado |
| `set next-hop discard` no `import` de um vizinho eBGP direto sem `disable-connected-check` | `set next-hop discard is not resolved on a single-hop eBGP neighbor: add 'neighbor <vizinho> disable-connected-check', or the route is never installed and its traffic is forwarded` |
| Políticas que se chamam em roda com `from policy` | `policy-statement <política>: from policy reaches itself again` |
| Um term `then reject` com `from policy X`, quando X tem um term com `from policy` que não é `then accept` | `policy-statement <política> term <term>: then reject with from policy X, and ...` |
| Um term com mais de 10 combinações | `more than 10 combinations of neighbor, origin, local-preference, next-hop, validation-state and source-vrf; split it into terms` |
| Duas coisas que o tradutor nomearia igual no FRR (veja abaixo) | `policy-statement <política>: <um> and <outro> compile to the same FRR route-map <nome>; FRR keeps one object per name, so rename one of them` (ou a lista que for) |
| Uma linha em que a política foi traduzida que o daemon que a aplica recusou, embora a sintaxe tenha passado | `FRR refused <n> line(s) the routing policy compiled to`, com a política, o term e a linha; o commit é desfeito e a caixa volta ao estado anterior |

**Nomes que colidem no FRR.** O FRR é o software de roteamento dentro da caixa, e guarda um objeto por nome. Exemplos de colisão:

* uma política chamada `X-SUB` ou `X-NOT` ao lado do mapa que o `from policy X` chama;
* um term `1-Ta` da política `X` ao lado do term `a` da política `X-T1`;
* uma comunidade apagada com o mesmo nome da lista de um term.

A saída é renomear um dos dois.

# Ver também

* [policy-options: o que é recusado](/s/wiki/doc/policy-options-o-que-e-recusado-ksn0lwJAxa) — a página que reúne este assunto
* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — como o commit aplica e desfaz
