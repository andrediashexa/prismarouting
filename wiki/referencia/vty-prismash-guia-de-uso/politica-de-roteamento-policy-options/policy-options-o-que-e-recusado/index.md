# policy-options: o que é recusado

Esta página explica as recusas de uma política de roteamento: o que a caixa não aceita, a mensagem que ela mostra e o que fazer. Ela faz parte de [Política de roteamento (policy-options)](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE).


:::info
**Em poucas palavras:** a caixa recusa em dois momentos. **No prompt**, o que está mal escrito ou não cabe no lugar onde foi aplicado: nada é guardado na candidata. **No** `commit`, o que só dá para ver com tudo junto (uma lista que não existe, políticas que se chamam em roda): nada é aplicado.

:::

# Um exemplo

Uma rede com bits de host numa lista:

```
prisma# [edit policy-options / prefix-list CLIENTES] 10.0.0.1/8
```

A caixa responde `'10.0.0.1/8' is not a network (address/length, host bits zero)` e não guarda nada. O certo é `10.0.0.0/8`.

# Onde está cada recusa

| Página | O que ela lista |
|--------|-----------------|
| [policy-options: recusas ao escrever a política](/s/wiki/doc/policy-options-recusas-ao-escrever-a-politica-XJolPTOpLd) | Nomes, valores, condições e ações mal escritos |
| [policy-options: recusas ao aplicar a política](/s/wiki/doc/policy-options-recusas-ao-aplicar-a-politica-BQusGjQvta) | O que não cabe no lugar onde a política foi aplicada, inclusive no `vrf-import` |
| [policy-options: recusas no commit](/s/wiki/doc/policy-options-recusas-no-commit-Aw6abs6llf) | O que só aparece com a configuração inteira, e o que o roteamento recusou |

# O que só existe no BGP, exportado para um IGP

Uma rota de OSPF ou de IS-IS não tem community, AS-path, preferência local nem próximo salto de BGP. Um term que fala dessas coisas é recusado na hora do `export`. A caixa responde `this policy cannot be exported into isis; nothing staged` (ou `ospf`) e, embaixo, uma linha por term culpado, dizendo o term e o que nele `is for BGP routes`.

O que conta como só de BGP:

* **Condições:** `from community`, `from as-path`, `from neighbor`, `from origin`, `from local-preference`, `from next-hop`, `from large-community`, `from extended-community`, `from validation-state`, `from source-vrf`.
* **Ações:** `set local-preference`, `set community`, `set large-community`, `set extended-community`, `set as-path-prepend`, `set as-path`, `set med`, `set weight`, `set origin` e `set next-hop`.

Vale também para as políticas que a exportada chama com `from policy` ou que vêm depois dela na cadeia.

**Por que recusar, e não ignorar:** ignorar a condição em silêncio exportaria justamente o que o term foi escrito para segurar. Se a mesma lógica serve aos dois, escreva duas políticas: uma para o vizinho BGP, outra para o IGP.


:::warning
**Confira com** `show policy <política>` **e** `test policy` **antes do** `commit`. Uma política aplicada num vizinho decide o que a sessão carrega: um term que não faz o que você pensava derruba ou vaza prefixos na sessão inteira.

* O term pode ser digitado antes da lista que ele cita, mas o `commit` recusa um term que cita uma lista que não existe.
* Uma `prefix-list` que existe e está **vazia** não casa rota nenhuma: o term que depende só dela não pega nada.
* Num vizinho BGP, o que nenhum term decide é **aceito**. Para anunciar só o que as listas dizem, termine a política com um term que rejeita o resto.

:::

# Ver também

* [Política de roteamento (policy-options)](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE) — a página que reúne este assunto
* [policy-options: show policy e os contadores](/s/wiki/doc/policy-options-show-policy-e-os-contadores-I2SU3nvesW) — conferir antes do `commit`
* [policy-options: simular com test policy](/s/wiki/doc/policy-options-simular-com-test-policy-ne6lFB4zDz) — testar uma rota term por term
