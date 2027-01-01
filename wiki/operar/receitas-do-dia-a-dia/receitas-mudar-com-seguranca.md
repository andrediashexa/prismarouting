# Receitas: mudar com segurança

Três receitas para mudar a caixa sem susto: mexer à distância sem se trancar do lado de fora, desfazer uma mudança e fazer manutenção numa caixa que faz par.

# Mexer numa máquina remota sem se trancar do lado de fora

```
configure
 ... a mudança ...
 commit confirmed 10
```

* Se você continuar com acesso, confirme com `commit`.
* Se perder, espere 10 minutos, e a máquina volta sozinha ao estado anterior. Isso vale **mesmo se você não tiver mais nenhuma sessão aberta**, e mesmo se a máquina for reiniciada no meio da janela. O prazo fica gravado no equipamento, não na sessão que fez a mudança.

Quem entrar na VTY enquanto a janela estiver aberta é avisado logo no banner, com a hora em que a máquina vai desfazer.


:::warning
**Não use** `**save**` **antes de confirmar.** O desfazer devolve o que está valendo e não reescreve o arquivo de boot. Salvar uma mudança não confirmada a traz de volta no próximo reboot. Confirme primeiro, salve depois; o `save` avisa se você inverter a ordem.

:::

# Desfazer uma mudança

```
show rollback           revisões disponíveis (as 20 mais recentes)
rollback 0              carrega a última commitada na candidata
show configuration compare
commit
```

O `rollback` **não aplica sozinho**. Ele carrega a revisão na **candidata** (a configuração em edição, ainda não aplicada), que você revisa e aplica como qualquer edição.

# Fazer manutenção numa caixa que faz par

A caixa que você quer mexer está com o endereço de serviço. Passe o serviço para a parceira antes, em vez de derrubar a caixa e descobrir depois se o par funcionava.


1. **Baixe a prioridade:**

   ```
   configure
    interface enp1s0
     vrrp 1 priority 50
     exit
    commit
   ```

   A caixa avisa o que isso custa antes de aplicar:

   ```
     changing vrrp 1 on enp1s0 restarts it: this box stops advertising while it is
     rebuilt, the peer takes the address, and preempt hands it back - two
     elections, a few seconds apart
   ```
2. **Confira em qual caixa o serviço ficou:** `show cgnat ha` nas duas. Só então faça a manutenção.
3. **No fim, devolva a prioridade:**

   ```
   configure
    interface enp1s0
     vrrp 1 priority 200
     exit
    commit
   ```

Com `preempt` ligado, que é o padrão desta caixa, ela **retoma** o endereço assim que volta a anunciar a prioridade maior. Por isso a configuração é a afirmação de quem deve ficar com o serviço: o par termina onde a configuração diz, e não onde a última falha deixou.


:::warning
**As conexões em curso caem nas duas trocas.** O assinante mantém o mesmo endereço público e o mesmo bloco de portas (é isso que o modo determinístico preserva), mas as sessões em andamento não sobrevivem. Trate como janela, e não como operação transparente.

**A mudança precisa ir para as duas caixas.** Se você alterar pool numa caixa que faz par, o `commit` recusa enquanto a parceira discordar, e `commit diverge` é a palavra de quem sabe o que está fazendo. Aplique a mesma mudança nos dois lados, e copie o `peer.conf` de novo depois.

:::

# Ver também

* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA)
* [Montar um par ativo/standby](/s/wiki/doc/montar-um-par-ativostandby-CkNb7AvtnG)
