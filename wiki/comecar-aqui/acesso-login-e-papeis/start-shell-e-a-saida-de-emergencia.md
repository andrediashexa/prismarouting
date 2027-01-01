# start shell e a saída de emergência

Esta página explica quem pode abrir um shell no sistema da caixa, e as duas saídas que existem para quando a VTY não inicia.

# `start shell`

Está na árvore de comandos: TAB e `?` oferecem. E é **restrito a administradores**. Um shell nesta caixa é todas as capacidades de uma vez, então quem não tem `prisma-admin` é recusado pelo nome do papel que tem:

```
error: start shell: permission denied for a read-only account
    membership of prisma-cgnat allows CGNAT configuration, prisma-admin allows
    everything
```

```
error: start shell: permission denied for a cgnat-operator account
    this change needs prisma-admin
```

Esconder o comando nunca foi a fronteira; a verificação de capacidade é. Um comando que o administrador não consegue encontrar é um comando que ele vai pedir a alguém. Por isso ele é oferecido em vez de escondido.

## Quem decide é o sistema

Quem abre o shell é o **sistema da caixa**, não a VTY:


1. a VTY confere o papel e pede;
2. o sistema confere de novo, pelos grupos da conta, e é a resposta dele que vale.

Se o sistema recusar, a VTY diz `start shell: the host refused a shell for this account`. Sair do shell volta para a VTY, com a configuração candidata intacta.

O limite vale para tudo que dá um shell, não só para `start shell`. Toda conta da VTY participa dos grupos que abrem o dataplane e o roteamento. Um shell para uma conta que não é administradora seria tudo o que o papel dela nega.

# Por que existe saída de emergência

Apontar o shell de login para uma aplicação cria risco de travamento total: um `prismash` que falhasse ao iniciar deixaria ninguém capaz de alcançar a máquina, nem por console nem por SSH. Por isso há **duas saídas independentes**, as duas de administrador:


1. Se o `prismash` falha ao iniciar, `root` e `prisma-admin` caem num shell, com o motivo impresso.
2. `prismash=off` no boot pula a VTY inteiramente. Essa saída não depende do `prismash` funcionar.

# Ver também

* [Papéis e permissões](/s/wiki/doc/papeis-e-permissoes-litQl86Agp)
* Volte para [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U)
