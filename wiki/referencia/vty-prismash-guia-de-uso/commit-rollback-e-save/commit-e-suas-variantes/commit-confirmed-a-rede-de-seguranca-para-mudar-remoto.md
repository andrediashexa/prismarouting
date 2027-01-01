# commit confirmed: a rede de segurança para mudar remoto

Esta página explica o `commit confirmed`: ele aplica agora e desfaz sozinho se você não confirmar. É o que permite mexer em roteamento, SSH ou contas numa caixa remota sem risco de perdê-la.


:::info
**Em poucas palavras:** `commit confirmed 5` aplica e arma um desfazer em 5 minutos. Se a mudança cortar seu acesso, a caixa volta sozinha. Se deu certo, digite `commit` para confirmar. Quem desfaz é a caixa, não a sua sessão: sair ou reiniciar não cancela.

:::

# Exemplo completo

```
prisma# [edit] commit confirmed 5
```

A caixa aplica e responde dizendo onde o desfazer está armado:

```
rollback at 2026-02-11T14:32:07Z, in 5 minute(s)
    unless you type 'commit' to confirm
    the revert is armed on the box, not in this session: logging out, losing
    this session or rebooting does not cancel it, and confirming does
```

Você confere que ainda alcança a caixa e confirma:

```
prisma# [edit] commit
confirmed: the box will not roll this change back
```

# O prazo

* Sem número, a janela é de 10 minutos.
* O prazo vai de 1 a 60 minutos. Fora disso o commit é recusado e nada é aplicado:

```
error: commit confirmed 0: expected 1-60 minutes
    the window has to outlast a reconnection and end while somebody is still at
    the console
```

Zero é recusado de propósito: seria uma janela que nunca se arma, sob um `commit complete` que parece ter dado certo.

# Quem desfaz é a máquina, não a sua sessão

O prazo fica gravado no equipamento. Sair da VTY, perder o SSH, fechar o console serial ou reiniciar a máquina **não** cancela nada — só `commit` cancela. É isso que torna o comando útil: a falha contra a qual ele protege é exatamente a que derruba a sessão em que você está digitando.

# Confirmar

* Qualquer `commit` confirma a janela aberta: o `commit` sem mais nada, e também o que já traz a próxima mudança.
* A exceção é outro `commit confirmed`: ele não confirma a janela anterior, abre uma nova, com o prazo novo.

Enquanto a janela estiver aberta, quem entrar na VTY é avisado logo no banner:

```
A 'commit confirmed' is waiting: this box rolls the last change back at 2026-02-11T14:32:07Z
unless you type 'commit' to confirm it.
```

# Reboot dentro da janela

* Reiniciou **depois** de confirmar: nada é desfeito. A confirmação é registrada no momento em que você a dá, não no fim da janela.
* Reiniciou **antes** do prazo: o prazo continua valendo, e é um horário — não uma contagem que recomeça. Uma caixa que ficou desligada além do próprio prazo volta e desfaz na hora, porque ninguém confirmou.


:::warning
A máquina não distingue "reiniciei porque a mudança deu errado" de "reiniciei no meio da manutenção". Nos dois casos ela desfaz. É o lado seguro: confirmar custa uma palavra, e recuperar uma caixa inalcançável não custa palavra nenhuma — custa uma viagem.

:::

Não rode `save` dentro da janela: confirme primeiro, salve depois (veja [save: gravar para sobreviver ao reboot](/s/wiki/doc/save-gravar-para-sobreviver-ao-reboot-pHipMPPeDb)).

# As mudanças que viram `commit confirmed` sozinhas

Três casos viram `commit confirmed 10` **mesmo que você não peça**:

* qualquer mudança em `ssh`;
* qualquer mudança em `user`;
* o `commit cutoff` que você acabou de digitar.

Os três podem cortar a sessão em que você está digitando, e a caixa diz por quê:

```
this commit can cut off the session you are using
    it changes SSH or accounts, or stops advertising the prefix this session
    runs over
    applying it as 'commit confirmed 10' rather than as a plain commit
```

São **três**, e não quatro. Entregar ao dataplane a placa por onde a caixa é alcançada já foi o quarto caso, com uma janela de trinta minutos e um `commit` de confirmação depois do reinício. Deixou de ser: a caixa reivindica a própria placa ao iniciar, e o estado que aquele desfazer produzia — o ajuste vazio, numa caixa de uma placa só — é exatamente o estado que reivindica aquela placa. Quem confirmava e quem não fazia nada terminavam no mesmo lugar, e o segundo pagava um reinício para chegar lá.


:::warning
**Se você tem procedimento escrito dizendo "reinicie, entre de novo e digite** `**commit**` **para manter a placa", apague esse passo.** Não existe janela para confirmar. O `commit` é inofensivo e não faz nada, e nenhum desfazer reinicia a caixa. `commit confirmed <minutos>` continua igual para qualquer mudança em que você queira uma janela.

:::

# Quando a promessa não pode ser feita

Se o equipamento não conseguir gravar o prazo — disco cheio, permissão negada em `/etc/prisma-routing` —, ele **não** finge:

```
warning: the revert could NOT be armed on the box
    /etc/prisma-routing: Permission denied
    it will run in 10 minute(s) IF THIS SESSION LASTS THAT LONG, and not
    otherwise
    which is not the case it exists for: keep a second session open, and use
    'rollback 1' there if this one stops answering
```

Nesse estado o desfazer vale só enquanto a sessão durar. Abra uma segunda sessão antes de mexer.

# Como saber se deu certo

Depois de confirmar, a caixa responde `confirmed: the box will not roll this change back`, e o banner de quem entra na VTY não mostra mais o aviso de `commit confirmed` pendente.

# Próximo passo

* [commit at e system reboot at: agendar](/s/wiki/doc/commit-at-e-system-reboot-at-agendar-Nl1Zc6UZaJ)
