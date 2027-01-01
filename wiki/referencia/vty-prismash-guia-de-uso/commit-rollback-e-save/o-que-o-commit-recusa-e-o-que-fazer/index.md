# O que o commit recusa, e o que fazer

Esta página ajuda você a achar a recusa do `commit` que está na sua tela e saber o que fazer. Ela faz parte de [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA).


:::info
**Em poucas palavras:** quase toda recusa é decidida **antes** de a caixa tocar em qualquer coisa: nada é aplicado e a candidata fica como está. Duas mensagens são exceção — as do roteamento descobertas **depois** de aplicar. Nelas, o resto do commit **está** em vigor.

:::

# Por que o `commit` recusa

Recusar é a coisa mais forte que este equipamento faz. Ele conhece o estado da caixa e a mudança ao mesmo tempo, e há casos em que aplicar significa perder a caixa.

Nas recusas comuns **nada é aplicado**: a candidata fica como está e você continua na sessão.


:::warning
**Há duas mensagens que não funcionam assim:** `FRR accepted <n> statement(s) of this commit and did not keep them` e `the routing half of this commit reached FRR and changed nothing`. As duas são descobertas depois que o roteamento já recebeu a configuração, e nelas o resto do commit está aplicado. Antes de sair de um erro acreditando que a caixa está intocada, leia a mensagem: ela diz qual dos casos você tem na tela.

:::

As mensagens aparecem em inglês, porque é o que a caixa imprime. Elas estão aqui para você achar a sua.

# Ache a sua mensagem

| Mensagem | Onde está explicada |
|----------|---------------------|
| `this change locks everybody out` | [Recusas de acesso: SSH e contas](/s/wiki/doc/recusas-de-acesso-ssh-e-contas-M1bP2cPusM) |
| `this change leaves nobody able to configure the box` | [Recusas de acesso: SSH e contas](/s/wiki/doc/recusas-de-acesso-ssh-e-contas-M1bP2cPusM) |
| `cgnat logging enable: UDP export has no collector` | [Recusas de CGNAT e de pool](/s/wiki/doc/recusas-de-cgnat-e-de-pool-Wj3SKagO2G) |
| `pool '<nome>': no prefix-inside` / `no prefix-outside` | [Recusas de CGNAT e de pool](/s/wiki/doc/recusas-de-cgnat-e-de-pool-Wj3SKagO2G) |
| `pool '<nome>' would be refused` | [Recusas de CGNAT e de pool](/s/wiki/doc/recusas-de-cgnat-e-de-pool-Wj3SKagO2G) |
| `block-stride applies to bpa pools only, not to pool <nome>` | [Recusas de CGNAT e de pool](/s/wiki/doc/recusas-de-cgnat-e-de-pool-Wj3SKagO2G) |
| `this box has no interface <nome>` e `interface <nome>: this box has no such interface` | [Recusas de interface, bundle, rota e dataplane](/s/wiki/doc/recusas-de-interface-bundle-rota-e-dataplane-SXbLQkwfiI) |
| `a bundle member this box does not have`, `a port in two bundles`, `a bundle member with config of its own` | [Recusas de interface, bundle, rota e dataplane](/s/wiki/doc/recusas-de-interface-bundle-rota-e-dataplane-SXbLQkwfiI) |
| `this next hop is on no connected network: <próximo salto>` | [Recusas de interface, bundle, rota e dataplane](/s/wiki/doc/recusas-de-interface-bundle-rota-e-dataplane-SXbLQkwfiI) |
| `cannot reach the dataplane: <motivo>` | [Recusas de interface, bundle, rota e dataplane](/s/wiki/doc/recusas-de-interface-bundle-rota-e-dataplane-SXbLQkwfiI) |
| `routing is configured and FRR is not answering` | [Recusas do roteamento (FRR)](/s/wiki/doc/recusas-do-roteamento-frr-AVn3y06gEh) |
| `FRR accepted <n> statement(s) of this commit and did not keep them` | [Recusas do roteamento (FRR)](/s/wiki/doc/recusas-do-roteamento-frr-AVn3y06gEh) — **aplicado em parte** |
| `the routing half of this commit reached FRR and changed nothing` | [Recusas do roteamento (FRR)](/s/wiki/doc/recusas-do-roteamento-frr-AVn3y06gEh) — **aplicado em parte** |

# E as duas que não são recusa, e sim pedido explícito

`commit remap` e `commit cutoff` existem porque são as duas piores coisas que se faz aqui sem querer:

* `**commit remap**`: remapear assinantes (mudar o endereço público e o bloco de quem já está conectado).
* `**commit cutoff**`: retirar o anúncio do prefixo que carrega a sua própria sessão.

Essas mudanças **podem** ser feitas; elas só não podem ser feitas por acidente. As duas estão descritas em [commit e suas variantes](/s/wiki/doc/commit-e-suas-variantes-U227wMdBkM).

São palavras diferentes de propósito: uma move os assinantes, a outra custa a sessão em que você está digitando, e quem reconheceu uma não foi avisado da outra.

# Ver também

* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — a página que reúne este assunto
