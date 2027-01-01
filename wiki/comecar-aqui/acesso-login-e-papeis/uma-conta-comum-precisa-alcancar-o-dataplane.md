# Uma conta comum precisa alcançar o dataplane

Esta página mostra como criar a primeira conta de operador e conferir que o papel dela vale de verdade na caixa.

# Por que isso importa

Os papéis só valem alguma coisa se quem não é `root` conseguir configurar a caixa. Se apenas `root` consegue, todo operador vira `root`. Aí os papéis não são frouxos, são **decorativos**, que é pior: a caixa anuncia um limite que não tem.

Numa appliance instalada a partir da **0.39.0** isso está resolvido. O autoteste de boot verifica **fazendo a chamada** com uma conta que existe de verdade, e não conferindo permissão de arquivo nem fabricando a participação em grupo para poder responder sim.

# 1. Caixa recém-instalada: ainda não há conta

Numa caixa recém-instalada ainda não existe conta de operador nenhuma, e o autoteste diz isso, em vez de responder por contas que não existem:

```
[info] no operator account exists yet: only root can use this box
       create one with 'user <name>' and give it a role
```

# 2. Crie a conta

A conta se cria na própria VTY, com o papel `administrator` ou `cgnat-operator` (sem papel, ela é somente leitura):

```
prisma> configure
prisma# [edit] user <nome>
prisma# [edit user <nome>] role administrator
prisma# [edit user <nome>] commit
```

O resto (senha, chave SSH, remover a conta) está em [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m).

# Como saber se deu certo

Depois que você cria a conta e dá um papel a ela, o mesmo autoteste passa a **nomear** a conta que alcança o dataplane:

```
[ ok ] the binary API works for netadm, an account that really has the group
```

## Se aparecer `[FAIL]`

Os papéis não estão valendo naquela caixa: todo mundo que precisar configurar vai precisar de `root`. Há duas formas, e elas pedem ações diferentes.

**A conta tem papel, mas não alcança o dataplane:**

```
[FAIL] netadm has role administrator and is in none of: vpp frr frrvty
      the role cannot be exercised: VPP's sockets are group vpp
      and /etc/frr is group frr. Re-apply the role from the VTY:
      configure / user netadm / role administrator / commit
```

Ela recebeu o papel e ficou de fora dos grupos que abrem os sockets do dataplane e do roteamento. Então **todo comando que ela der falha por permissão**, inclusive os de leitura, e a mensagem parece recusa de autorização sem ser. Reaplicar o papel pela VTY, como a própria linha diz, refaz as participações.

**Nenhuma conta alcança o dataplane:**

```
[FAIL] no account on this box is in group vpp: only root can use the API
```

Antes de distribuir contas por papel, resolva isso. Senão os papéis existem no papel e não na máquina.


:::warning
Mídias anteriores à **0.37.0** não instalavam o componente que atende essa chamada, e nas 0.37.0 e 0.38.x ele respondia apenas para `root`. Numa caixa instalada com mídia anterior à 0.39.0, confira essa linha antes de distribuir contas por papel.

:::

# Próximo passo

[Usar o prismash em scripts](/s/wiki/doc/usar-o-prismash-em-scripts-XfN9OrmTyE)
