# Par: mudar pools e voltar ao mestre

Esta página explica duas coisas do dia a dia do par: como mudar um pool sem que as caixas fiquem divergentes, e o que acontece quando a caixa principal volta depois de uma falha.

# 8. Mudanças de pool num par: `commit diverge`

Numa caixa com `vrrp` e com um `peer.conf` legível, o `commit` **recusa** uma mudança que faria as duas mapearem assinantes de formas diferentes, e diz qual pool diverge:

```
error: this change maps subscribers differently from the peer
    this box stands for a service address with another one, so a takeover would
    translate them there
```

A recusa termina com `if that is what you mean, type: commit diverge`. Como as duas caixas não recebem o `commit` no mesmo instante, toda ampliação correta passa por esse momento. O procedimento:


1. Na primeira caixa, faça a mudança e confirme com `commit diverge`.
2. Na segunda, faça a mesma mudança. Com o `peer.conf` antigo, ela também pode recusar; use `commit diverge` de novo.
3. Rode `save` nas duas e copie os dois arquivos de novo (veja [a cópia do peer.conf](/s/wiki/doc/par-commit-save-e-a-copia-do-peerconf-PcoR7vlYmx)).
4. `show cgnat ha` nas duas deve voltar a dizer que mapeiam igual.

`commit check` mostra a mesma recusa, para você decidir antes de digitar o `commit`. Numa caixa sem `vrrp`, nada disso é recusa: um `peer.conf` ali só gera aviso.

A recusa não vê a outra caixa mudar depois da cópia: ela só enxerga o arquivo. Por isso a data em `show cgnat ha`.

# 9. `preempt`: quem volta, retoma

`preempt` está sempre ligado. Quando a caixa A volta (reiniciada, com o cabo de volta, com a prioridade restaurada), ela **retoma** o endereço de serviço. O par termina onde a configuração diz, e não onde a última falha deixou.


:::warning
**A volta é uma segunda troca.** As conexões em curso caem de novo quando a caixa A retoma o endereço.

:::

Para tirar a caixa ativa de serviço sem desligá-la, baixe a prioridade dela, como descrito em [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2).

# Próximo passo

[Par: testar a troca](/s/wiki/doc/par-testar-a-troca-iZzvsUkCbB)
