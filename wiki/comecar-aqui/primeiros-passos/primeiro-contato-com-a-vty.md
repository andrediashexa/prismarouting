# Primeiro contato com a VTY

Esta página explica o que vale na VTY (a linha de comando da caixa) desde o primeiro comando, e por que o console demora a oferecer o login no primeiro boot.

# Três coisas que valem desde o primeiro comando

| O quê | Como funciona |
|-------|---------------|
| Saída longa | Todo `show` maior que a tela para em `--More--`. Espaço mostra a próxima tela, Enter a próxima linha, `q` ou Ctrl-C param a saída e não a sessão. `\| no-more` no fim do comando mostra tudo de uma vez |
| Ctrl-C | Apaga a linha que está sendo digitada, ou interrompe o comando em curso, e volta ao prompt. Não encerra a sessão. Durante `commit`, `rollback` e o carregamento de uma configuração ele é ignorado |
| Shell | `start shell` abre um shell no sistema, e `exit` volta para a VTY. Só para `root` e contas `prisma-admin`. Ver [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U) |

A VTY roda num container próprio, o plano de gerência, com a sua conta e o seu papel. Isso não muda nada do que você digita. Está explicado na página de acesso.

# Por que o console fica quieto no primeiro boot

A caixa só oferece o prompt de login depois que o dataplane subiu. Se o VPP (o motor do dataplane) demora, o prompt demora junto. A caixa não travou: está esperando.

O motivo é prático. Uma VTY aberta antes do dataplane responder não consegue ler a configuração da caixa, e o `configure` digitado ali montaria um candidato incompleto. Enquanto isso, o self-test (o autoteste de boot) escreve o relatório no mesmo console. O prompt aparece depois dele, inteiro.


:::info
Se mesmo assim você entrar num momento em que o dataplane ainda não respondeu, o `configure` recusa e diz isso, em vez de deixar você trabalhar em cima de uma leitura vazia.

:::

# Ver também

* Volte para [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7)
* [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U): onde você cai ao entrar, e quem pode mudar o quê
