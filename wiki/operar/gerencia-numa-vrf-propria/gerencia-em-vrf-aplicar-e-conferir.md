# Gerência em VRF: aplicar e conferir

Esta página aplica a gerência em VRF com segurança e mostra como provar que deu certo. Você está mudando o caminho pelo qual chega à caixa, então aplique com janela de volta.

# 1. Aplique com `commit confirmed`


1. Aplique com uma janela de 10 minutos:

   ```
   commit confirmed 10
   ```
2. **Abra uma sessão nova** pelo endereço de gerência, por IPv4 e por IPv6.
3. Confirme nessa sessão nova:

   ```
   commit
   ```

A sessão em que você digitou o `commit confirmed` em geral continua viva durante a mudança. Mas o que prova que deu certo é uma conexão nova chegando pela VRF.

Se nada mais alcança a caixa, ninguém confirma, e em 10 minutos ela desfaz tudo sozinha:

* a placa sai da VRF;
* as regras e os ajustes do kernel saem;
* numa placa só do Linux, a default do instalador volta para a tabela principal.

A caixa volta a responder SSH, API e SNMP pela tabela principal. O desfazer está armado na caixa, não na sua sessão: perder a conexão não o cancela. O mecanismo está em [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA).


:::warning
**Tirar a gerência da VRF derruba as sessões SSH abertas por ela.** Vale para um `commit confirmed` que expira e para `no vrf` dentro de `management`. A caixa atende as conexões novas pela tabela principal.

:::

# 2. Salve

`commit` faz valer; só `save` faz sobreviver ao reboot. Depois de confirmar, no modo operacional:

```
save
```

Um `save` dentro da janela do `commit confirmed` grava uma mudança ainda não confirmada, e a caixa avisa. Confirme primeiro, salve depois.

# Como saber se deu certo


1. **A caixa diz onde está a gerência:**

   ```
   show system management
   ```

   Com a gerência na VRF e tudo em vigor, a tela é:

   ```
   configured:
     management VRF       mgmt, table 100
   in effect:
     the box's own        by table 100, after main without its default
     listeners            answer on a VRF, and may bind its addresses
     IPv6 addresses       kept when a card moves between VRFs
     interfaces in it     enp1s0
   ```

   `configured` é o que a configuração pede; `in effect` é o que o host tem agora. Se os dois diferem, a tela termina dizendo isso. Um `commit` que mude `system` > `management`, ou o próximo boot, os põe em acordo. Sem gerência em VRF, a linha `management VRF` diz `none: the main table`.
2. **A default dos assinantes está no dataplane:**

   ```
   show route 0.0.0.0/0
   ```

   Com mais de uma tabela, a tela separa as VRFs. Na tabela principal, a default precisa apontar para o upstream (`203.0.113.254` no exemplo), não para o gateway da gerência, e não pode estar descartando. As rotas da gerência estão no roteamento, em `show ip route vrf mgmt`.
3. **A gerência responde:** de fora, abra um SSH novo para `192.0.2.10` e outro para `2001:db8:6::10`. Se você usa SNMP, faça uma consulta a cada um.


:::success
`show system management` com `in effect` igual ao `configured`, a default da tabela principal apontando para o upstream e SSH novo entrando pelos dois endereços de gerência: os assinantes têm a tabela principal só para eles, e a gerência tem o caminho dela.

:::

# Próximo passo

[Gerência em VRF: o que chega, o que sai e o boot](/s/wiki/doc/gerencia-em-vrf-o-que-chega-o-que-sai-e-o-boot-2zkDrejfXV)
