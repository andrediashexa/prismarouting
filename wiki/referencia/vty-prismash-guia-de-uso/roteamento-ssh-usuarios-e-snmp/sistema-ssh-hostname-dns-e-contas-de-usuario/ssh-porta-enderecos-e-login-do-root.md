# SSH: porta, endereços e login do root

Esta página lista os ajustes do SSH da caixa: porta, endereços de escuta, login do root e senha. Toda mudança aqui vira `commit confirmed 10` sozinha, porque pode cortar a sua sessão.


:::info
**Em poucas palavras:** por padrão o SSH escuta em todos os endereços, IPv4 e IPv6, na porta 22, com root só por chave. O `commit` recusa uma configuração em que ninguém consegue entrar, ou em que ninguém que entra consegue mudar nada.

:::

# Os comandos

```
configure
 ssh port <1-65535>
 ssh listen-address <endereço> [<endereço> ...]
 no ssh listen-address
 ssh permit-root-login yes|no|prohibit-password|forced-commands-only
 ssh password-authentication yes|no
```

| Ajuste | Padrão | O que faz |
|--------|--------|-----------|
| `ssh port` | `22`   | a porta do SSH |
| `ssh listen-address` | `0.0.0.0 [::]` (todos os endereços, IPv4 e IPv6) | em quais endereços o SSH responde |
| `ssh permit-root-login` | `prohibit-password` | como o root pode entrar |
| `ssh password-authentication` | `yes`  | se senha é aceita |

| Valor de `permit-root-login` | Significado |
|----------------------------|-------------|
| `yes`                      | senha ou chave |
| `no`                       | de jeito nenhum |
| `prohibit-password`        | só chave    |
| `forced-commands-only`     | só comandos forçados |

# Endereços de escuta

**Desde a versão 0.152.5,** `**ssh listen-address**` **aceita uma lista**, IPv4 e IPv6 juntos, como `snmp listen-address` e `api listen-address` desde a 0.151.8:

```
configure
 ssh listen-address 192.0.2.166 2001:db8:1000:6::166
 commit
```

O SSH passa a responder em cada endereço da lista, e só neles. `show running-config` mostra o IPv6 entre colchetes, como o próprio sshd escreve: `ssh listen-address 192.0.2.166 [2001:db8:1000:6::166]`.

* `listen-address` tem de ser um endereço. Qualquer outra coisa é recusada no prompt, porque o SSH recusaria o próprio arquivo e não subiria — numa caixa cujo outro caminho é um cabo serial.
* **Sem** `**listen-address**` — ou depois de `no ssh listen-address` — o SSH responde em todos os endereços da caixa, **IPv4 e IPv6** (`0.0.0.0 [::]`), que é o padrão do próprio sshd. Até a 0.152.4, qualquer `commit` que mexesse no `ssh` gravava `ListenAddress 0.0.0.0` e o SSH por IPv6 parava de responder.
* **Um endereço que a caixa não tem é recusado no** `**commit**`, antes de o sshd ser avisado: `error: ssh listen-address 192.0.2.99: not an address of this box`.
* Um endereço de uma interface que está numa VRF só é aceito quando a gerência está nessa VRF (`system` > `management` > `vrf`), que é o que permite ao sshd escutar nele.
* Um `0.0.0.0` (ou `::`) junto com um endereço da mesma família é recusado: o curinga já escuta em todos.
* **Uma configuração salva antes da 0.152.5 carrega igual.** Um endereço só continua sendo um endereço só. Uma caixa que nunca teve um `commit` de `ssh` salvou `ssh listen-address [::]` — o primeiro endereço do padrão do sshd, lido sozinho. Carregada numa caixa em que o sshd está no padrão, essa linha continua valendo IPv4 e IPv6, em vez de tirar o SSH por IPv4 no boot.

# As travas contra se trancar fora

**O** `**commit**` **recusa uma configuração em que ninguém mais consegue entrar por SSH**, ou em que ninguém que entra consegue mudar nada — tirar o papel do último administrador, por exemplo. O console não conta: pode não estar ao alcance de quem está configurando. As mensagens estão em [Recusas de acesso: SSH e contas](/s/wiki/doc/recusas-de-acesso-ssh-e-contas-M1bP2cPusM).

Além disso, qualquer mudança em `ssh` é aplicada como `commit confirmed 10` ([commit confirmed](/s/wiki/doc/commit-confirmed-a-rede-de-seguranca-para-mudar-remoto-eJdtMmEiTP)).

# Como saber se deu certo

Abra uma **segunda** sessão SSH pelo endereço novo antes de confirmar com `commit`. `show running-config` mostra os endereços configurados.

# Próximo passo

* [Nome da caixa e DNS](/s/wiki/doc/nome-da-caixa-e-dns-4jZfIYYlcv)
