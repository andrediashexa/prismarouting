# Contas de usuário e papéis

Esta página mostra como criar contas na caixa e decidir o que cada uma pode mudar. Toda mudança em `user` vira `commit confirmed 10` sozinha, porque pode cortar a sua sessão.


:::info
**Em poucas palavras:** `role administrator` muda tudo; `role cgnat-operator` muda só o CGNAT; sem `role`, a conta só lê. `operator` é à parte: dá o direito de atualizar, reiniciar e desligar a caixa. A senha é sempre um **hash**, nunca texto claro.

:::

# Exemplo: a sintaxe completa

```
configure
 user <nome>
  role administrator|cgnat-operator
  operator
  ssh-key <tipo> <chave> [comentário]
  password <hash>
  no role
  no operator
  no ssh-key <chave>
  no password
  exit
 no user <nome>
```

Gere o hash da senha com:

```sh
openssl passwd -6
```

# Os comandos

| Comando | O que faz |
|---------|-----------|
| `role administrator\|cgnat-operator` | o que a conta pode mudar; sem papel, somente leitura |
| `no role` | devolve a conta a somente leitura |
| `operator` | a conta pode atualizar, reiniciar e desligar a caixa e reiniciar o plano de dados |
| `no operator` | tira esse direito |
| `ssh-key <tipo> <chave> [comentário]` | uma chave pública autorizada, como aparece no `authorized_keys`; pode repetir |
| `no ssh-key <chave>` | tira uma chave; o começo dela basta |
| `password <hash>` | um hash crypt; texto claro é recusado |
| `no password` | tira a senha |
| `no user <nome>` | remove a conta; `root` não pode ser removido — restrinja-o com `ssh permit-root-login` |

`**password**` **recebe um hash crypt, nunca uma senha em texto claro.** O hash aparece como `password <set, not shown>` em `show this` e `show configuration`.

# `role` — o que a conta pode mudar

| Valor | O que a conta pode mudar |
|-------|--------------------------|
| `role administrator` | roteamento, CGNAT, contas e a própria máquina |
| `role cgnat-operator` | só configuração de CGNAT |
| sem `role` | somente leitura          |

**A configuração é quem decide.** O papel é escrito no bloco do usuário, sai em `show running-config` e sobrevive ao `save`. O `commit` o materializa nos grupos do sistema, acrescentando os que o papel exige e **retirando** os que ele não exige mais. Uma promoção feita por fora, direto no grupo, é desfeita no commit seguinte: é aqui que ela se escreve.

Além do grupo do papel, toda conta criada aqui entra nos grupos que dão **alcance** — os sockets do dataplane e os do roteamento. Sem eles a conta tem posto e não consegue exercê-lo: todo comando falha por permissão, inclusive os de leitura. É por isso que reaplicar o papel pela VTY conserta uma conta cujas participações saíram do lugar.

# `operator` — reiniciar e atualizar

**Atualizar, reiniciar, desligar a caixa e reiniciar o plano de dados não vêm de papel nenhum.** Desde a 0.149.26 é o `operator`, ao lado do papel. Ele dá exatamente `system upgrade <versão>`, `system reboot`, `system shutdown` e `system dataplane restart`, na VTY e pela API, e nada mais do que é do root.

* Vale com qualquer papel, inclusive sem papel: uma conta do NOC que só lê a configuração pode ser a que reinicia a caixa.
* Um administrador sem `operator` é recusado nesses quatro comandos, pelo nome.
* O `root` já pode tudo isso e não recebe `operator`.

# As recusas

Um papel que não existe é recusado com a lista do que existe:

```
error: role 'supervisor': expected one of administrator, cgnat-operator
```

`root` não recebe papel — os direitos dele vêm de ser root, não de grupo:

```
error: root's rights come from being root, not from a group
    this VTY does not manage root's memberships
```

* O veredito fica na primeira linha e o motivo na segunda, dentro da largura do console. Como frase única ela passava de cem colunas, e o terminal a quebrava onde calhasse.
* A recusa vale para qualquer papel dado ao `root`, inclusive o nome certo de um papel que existe: não é o papel que está errado, é a conta.

Se a mudança deixar ninguém capaz de entrar ou de configurar, o `commit` recusa: veja [Recusas de acesso: SSH e contas](/s/wiki/doc/recusas-de-acesso-ssh-e-contas-M1bP2cPusM).

# Como saber se deu certo

`show running-config` mostra o bloco `user` com o `role` e o `operator`. Entre com a conta nova numa **segunda** sessão antes de confirmar com `commit`.

# Ver também

* [Sistema, SSH, hostname, DNS e contas de usuário](/s/wiki/doc/sistema-ssh-hostname-dns-e-contas-de-usuario-GEgsKRdB1d) — a visão geral
* [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U) — o que cada grupo pode mudar
