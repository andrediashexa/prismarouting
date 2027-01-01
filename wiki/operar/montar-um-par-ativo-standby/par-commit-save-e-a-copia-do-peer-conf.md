# Par: commit, save e a cópia do peer.conf

Esta página aplica a configuração do par e faz cada caixa conhecer a configuração da outra, para que elas possam se conferir.

# 3. `commit`, e o que o `commit check` recusa

Antes do `commit`, rode `commit check` para conferir a candidata. Duas recusas são específicas do `vrrp`, e as duas saem já no `check`, não no meio da aplicação.

Um roteador virtual sem endereço:

```
error: interface enp1s0: vrrp 1 has no address
    a virtual router with nothing to stand for would elect a master that
    answers for nothing
```

Um `track` apontando para uma interface que a caixa não tem:

```
error: interface enp1s0: vrrp 1: no interface enp5s0
    the dataplane does not have the interface this virtual router was told to
    track
```

E `vrrp` numa interface que a caixa não tem é recusado com as mesmas palavras de qualquer outra linha numa interface inexistente. Corrija e rode `commit`.


:::warning
**Mudar um roteador virtual que já existe custa duas eleições.** O roteador não é editado no lugar: a caixa o apaga e o recria. Se ele está com o endereço de serviço, a parceira assume durante a reconstrução, e o `preempt` devolve em seguida. A caixa avisa antes de aplicar:

```
  changing vrrp 1 on enp1s0 restarts it: this box stops advertising while it is
  rebuilt, the peer takes the address, and preempt hands it back - two
  elections, a few seconds apart
```

As conexões em curso caem nas duas trocas. Criar um roteador novo não custa nada; mudar qualquer campo de um existente é mudança de janela de manutenção.

:::

# 4. `save` em cada caixa, e a cópia para a outra


1. **Salve nas duas caixas.** `commit` faz valer agora; `save` faz sobreviver ao boot.

   ```
   save
   ```

   A caixa responde `configuration saved to /etc/prisma-routing/prisma-routing.conf`.
2. **Copie o arquivo de cada caixa para a outra.** Para que uma caixa confira a outra, ela precisa ter a configuração dela. O VRRP não carrega configuração nenhuma, então ela chega como arquivo:
   * o arquivo que o `save` da caixa A gravou vai para `/etc/prisma-routing/peer.conf` da caixa B;
   * o da B vai para o mesmo caminho na A.

   A cópia é feita com `scp` por uma conta de administrador. `root` ou `prisma-admin` passam por um shell de verdade; de dentro da VTY, `start shell` abre um. Na caixa B, por exemplo:

   ```
   scp prisma-admin@<caixa-a>:/etc/prisma-routing/prisma-routing.conf /etc/prisma-routing/peer.conf
   ```


:::warning
**O arquivo carrega os hashes de senha e as chaves públicas das contas da outra caixa.** Não deixe `peer.conf` legível por todos, nem copie esse arquivo para fora das duas caixas.

:::

**Copie de novo sempre que mudar a outra caixa.** Não há sessão entre as duas: o `peer.conf` é o que foi copiado por último. O `show cgnat ha` imprime a data da cópia justamente para que um arquivo velho apareça.

# Próximo passo

[Par: conferir o par](/s/wiki/doc/par-conferir-o-par-HjbMQphw2I)
