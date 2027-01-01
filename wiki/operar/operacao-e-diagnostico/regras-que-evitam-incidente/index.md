# Regras que evitam incidente

As regras de operação desta página existem porque algo já derrubou uma caixa. Ela faz parte de [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt).


:::info
**Em poucas palavras:** mudança remota vai com `commit confirmed`; `commit` não é `save`; e mudança em prefixo de pool é decisão com janela. As páginas do roteiro tratam da placa do dataplane e do que cada `[FAIL]` do autoteste pede.

:::

# Mudança remota vai com rede de segurança

```
commit confirmed 5
```

Aplica agora e desfaz sozinho em 5 minutos se você não confirmar. Se a mudança cortar seu próprio acesso, a máquina se recupera.

* **O prazo é do equipamento, não da sessão.** Sair da VTY, perder o SSH, fechar o console ou reiniciar a máquina não cancela o desfazer. Só `commit` cancela.
* **Três mudanças viram** `**commit confirmed 10**` **mesmo sem você pedir:** qualquer coisa em `ssh`, qualquer coisa em `user`, e um `commit cutoff`. São as que podem cortar a sessão em que você está digitando.

Entregar ao dataplane a placa por onde a caixa é alcançada **não** está entre elas. A caixa lê o caminho de volta da placa no boot que a toma, e não há janela nenhuma para confirmar essa entrega.


:::warning
**Procedimento que mande reiniciar, entrar de novo e digitar** `**commit**` **para manter a placa não vale mais.** O `commit` extra não faz nada.

:::

# `commit` não é `save`

`commit` faz valer agora. `save` grava em disco. Uma configuração commitada e não salva **desaparece no próximo boot**.

# Antes de mexer em prefixo de pool

```
show configuration compare    o que muda
commit check                  valida sem tocar no equipamento
commit                        aplica, ou recusa se houver re-mapeamento
```

O `commit check` informa o **re-mapeamento** (assinantes que mudariam de endereço ou de bloco): a conta exata e dois assinantes de exemplo, sem tocar no equipamento.


:::warning
**Se aparecer re-mapeamento, aplicar derruba todos os assinantes daquele pool.** Isso é o esperado, mas precisa ser uma decisão, com janela. O `commit` comum recusa a mudança até ela ser pedida pelo nome, com `commit remap`.

:::

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [Regras: qual placa o dataplane toma](/s/wiki/doc/regras-qual-placa-o-dataplane-toma-kmI8RYKfur) | Quais placas vão para o dataplane, qual fica com o Linux, e como escolher à mão |
| [Regras: recuperar uma caixa que ficou inalcançável](/s/wiki/doc/regras-recuperar-uma-caixa-que-ficou-inalcancavel-Ryz5nmjgtk) | Pelo console, quando a caixa saiu da rede ao subir o dataplane, e o `[FAIL]` do par `linux_cp` |
| [Regras: um disco morreu debaixo do espelho dos registros](/s/wiki/doc/regras-um-disco-morreu-debaixo-do-espelho-dos-registros-Z6hpSo3eEE) | O `[FAIL]` do espelho e como devolver o disco novo ao arranjo |
| [Regras: chaves SSH que não nasceram na caixa](/s/wiki/doc/regras-chaves-ssh-que-nao-nasceram-na-caixa-WceeIkpRpg) | Por que isso é falha de segurança e como gerar chaves novas |
| [Regras: arquivos que não são da versão informada](/s/wiki/doc/regras-arquivos-que-nao-sao-da-versao-informada-DVeAheP0wx) | O que o autoteste confere nos arquivos instalados, e o conserto |

# Ver também

* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt): a página que reúne este assunto
