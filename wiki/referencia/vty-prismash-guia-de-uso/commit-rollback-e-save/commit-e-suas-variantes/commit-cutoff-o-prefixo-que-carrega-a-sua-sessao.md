# commit cutoff: o prefixo que carrega a sua sessão

Esta página explica a trava que impede você de, sem querer, parar de anunciar o prefixo por onde a sua própria sessão chegou à caixa.


:::info
**Em poucas palavras:** se a mudança deixa de anunciar o prefixo da sua sessão, o `commit` pede a palavra `cutoff`. Mesmo com ela, a mudança entra como `commit confirmed 10`: se você perder o acesso, a caixa volta sozinha.

:::

# Quando a trava aparece

Retirar um prefixo de propósito é rotina — uma drenagem de manutenção, um cliente que saiu —, e a caixa não distingue isso de um erro de política. Então ela não recusa para sempre: ela pede o nome. São duas formas, conforme o que a mudança faz.

**A caixa deixa de originar o prefixo:**

```
error: 200.150.0.0/24: this change stops originating it, and it covers 200.150.0.7 - the address this session arrived on
    nothing here would advertise a route back to this box's end of your own session
    if that is what you mean, type: commit cutoff
```

**A política de saída nega o prefixo a todos os vizinhos:**

```
error: 200.150.0.0/24: no neighbour would be sent it after this change, and it covers 200.150.0.7 - the address this session arrived on
    the outbound policy denies it to every neighbour that has one, so nothing would advertise a route back to this box's end of your own session
    if that is what you mean, type: commit cutoff
```

Se é isso mesmo que você quer, digite `commit cutoff`.

# Quando ela se cala

A trava **se cala** quando não consegue ter certeza:

* quando esta caixa não origina hoje um prefixo que cubra o endereço;
* quando nada o anunciaria de qualquer jeito;
* quando a política de saída de algum vizinho não pode ser lida até o fim;
* quando há `redistribute` e `aggregate-address` no meio.

Numa sessão de console serial não há endereço contra o que conferir, e a caixa diz isso em vez de deixar você acreditar que a checagem rodou.

# `cutoff` não é licença para se trancar fora

`commit cutoff` é aplicado como `commit confirmed 10`. Se você perder o acesso, ninguém confirma e a caixa desfaz sozinha. Veja [commit confirmed](/s/wiki/doc/commit-confirmed-a-rede-de-seguranca-para-mudar-remoto-eJdtMmEiTP).

# Próximo passo

* [commit confirmed: a rede de segurança para mudar remoto](/s/wiki/doc/commit-confirmed-a-rede-de-seguranca-para-mudar-remoto-eJdtMmEiTP)
