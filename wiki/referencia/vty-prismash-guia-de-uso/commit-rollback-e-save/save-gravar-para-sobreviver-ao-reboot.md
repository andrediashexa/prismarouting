# save: gravar para sobreviver ao reboot

Esta página explica o `save`, o segundo passo que as pessoas esquecem. Sem ele, o que você aplicou desaparece no próximo boot.


:::info
**Em poucas palavras:** `commit` faz a configuração valer agora. `save` grava a configuração **em vigor** no disco. Nenhum dos dois implica o outro. Dentro de uma janela de `commit confirmed`, confirme primeiro e salve depois.

:::

# Exemplo

```
prisma# [edit] commit
prisma# [edit] save
configuration saved to /etc/prisma-routing/prisma-routing.conf
```

`save` grava em `/etc/prisma-routing/prisma-routing.conf`, que é o arquivo que a caixa carrega no boot.

# O que o `save` grava

* Ele grava a configuração **em vigor**, não a candidata.
* Vale no prompt `prisma>` **e em qualquer nível do modo de configuração**: não é preciso sair do bloco em que você está. O `?` e o TAB o oferecem em todo nível, junto com `commit` e `rollback`, e `save ?` responde `<Enter>`.
* Se a candidata tem mudanças que ainda não foram commitadas, o `save` **avisa e grava só o que está em vigor**, sem elas:

```
the candidate holds changes that are not committed: what is saved is what is in effect, without them; 'commit' first to include them
```

Ele não recusa, para não deixar de gravar o que já vale. E não grava a candidata, para não salvar por engano algo que ainda não está valendo.

# `commit` e `save` são coisas diferentes

| Situação | O que acontece |
|----------|----------------|
| commitada e não salva | desaparece no próximo boot |
| salva, mas com a candidata ainda modificada | o arquivo não tem o que está na candidata; a candidata não é o que está valendo |

A separação é proposital: *"passe a valer agora"* e *"continue valendo depois de reiniciar"* são duas decisões. O `commit confirmed` só faz sentido se a segunda não for automática.


:::warning
`**save**` **dentro de uma janela de** `**commit confirmed**` **grava no disco uma mudança que ainda não foi confirmada.** O desfazer devolve o que está **valendo** e não reescreve o arquivo. Então a caixa desfaria agora e traria a mudança de volta no próximo boot. Por isso o `save` avisa:

```
warning: what you just saved has NOT been confirmed
    this box rolls the running configuration back at 2026-02-11T14:32:07Z, and
    does not touch the file you just wrote - so a reboot after that would bring
    the unconfirmed change back. Type 'commit' to confirm, then 'save' again
```

Confirme primeiro, salve depois.

:::

Enquanto houver configuração pendente de uma placa que sumiu no boot, o `save` é recusado (`save: refused, nothing was written`); veja [O que o commit recusa, e o que fazer](/s/wiki/doc/o-que-o-commit-recusa-e-o-que-fazer-TphElCCkRE).

# Como saber se deu certo

A caixa responde `configuration saved to /etc/prisma-routing/prisma-routing.conf`, sem o aviso de mudança não confirmada.

# Próximo passo

* [O que acontece no boot](/s/wiki/doc/o-que-acontece-no-boot-DdngLhbvAg)
