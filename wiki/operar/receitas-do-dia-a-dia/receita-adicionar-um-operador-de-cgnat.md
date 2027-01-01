# Receita: adicionar um operador de CGNAT

Esta receita cria uma conta que só pode mexer em CGNAT, com login por chave SSH.

# Passo a passo


1. **Crie a conta com o papel:**

   ```
   configure
    user joao
     role cgnat-operator
     ssh-key ssh-ed25519 AAAAC3Nza... joao@noc
     exit
    commit
    exit
   save
   ```
2. **Se for usar senha**, ela é **hash crypt**, nunca texto claro. Gere o hash com:

   ```sh
   openssl passwd -6
   ```


:::warning
**Sem a linha** `**role**`**, a conta entra somente leitura.** É o `role` que decide o que ela pode mudar. O `commit` o materializa nos grupos do sistema, acrescentando os que o papel exige e retirando os que ele não exige mais.

:::

| `role` | Pode mudar |
|------|------------|
| `administrator` | tudo: roteamento, sistema, contas e CGNAT |
| `cgnat-operator` | somente CGNAT |
| ausente | somente leitura |

# Como saber se deu certo

Rode `show running-config`: o papel aparece dentro do bloco da conta.

Uma promoção feita direto no grupo, por fora da VTY, é desfeita no commit seguinte.

# Ver também

* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2)
