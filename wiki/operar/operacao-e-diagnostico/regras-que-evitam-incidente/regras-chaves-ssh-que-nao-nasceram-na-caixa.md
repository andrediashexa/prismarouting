# Regras: chaves SSH que não nasceram na caixa

Esta página explica o `[FAIL]` do autoteste sobre as chaves de host do SSH, por que ele é uma falha de segurança e como gerar chaves novas.

# O que o autoteste confere

A **chave de host** é a identidade da caixa no SSH: o seu cliente guarda a impressão digital dela e reclama se ela mudar.

A cada boot, o autoteste compara as chaves de host do SSH com o sistema de arquivos em que elas estão guardadas. Um arquivo não pode ter conteúdo mais antigo que ele próprio. Se as chaves forem mais antigas que o sistema de arquivos, elas não nasceram nesta caixa: vieram prontas, dentro da imagem do sistema. Nesse caso, o autoteste avisa como falha:

```
  [FAIL] the ssh host keys were not generated on this box
```

# Por que importa

Uma chave de host que veio pronta de fora é a mesma em toda caixa instalada daquela mídia, e a metade privada dela está onde a mídia estiver. Quem tiver essa metade consegue se passar por esta caixa numa sessão SSH, **e o cliente de quem administra não reclama**: a impressão digital que ele guardou é exatamente a que ele recebeu.

# O mesmo aviso ao entrar na caixa

Uma caixa em rack é alcançada por SSH, e ninguém está olhando o console no boot. Por isso a caixa repete o aviso no banner, toda vez que alguém entra na VTY, exatamente nas caixas em que ele é verdade:

```
This box's ssh host keys were not generated on it:
    ssh_host_ecdsa_key ssh_host_ed25519_key ssh_host_rsa_key
    they came in with the system image, so every box installed from that
    medium answers with this same key and the private half of it is in the
    published download. This ssh session can be impersonated and your client
    will not object, because the fingerprint it pinned is the fingerprint it
    was handed.
regenerate them, in a shell on this box ('start shell'):
    rm /etc/ssh/ssh_host_*_key /etc/ssh/ssh_host_*_key.pub
    ssh-keygen -A
    systemctl restart ssh

    every client that pinned the old fingerprint will then refuse to connect
    and report that the host key changed. That is this being fixed, not an
    attack, and it is the cost of fixing it.
```

A resposta é medida a cada login, não lembrada do último boot.

# O conserto


1. Gere as chaves da própria caixa. No console:

   ```
   rm /etc/ssh/ssh_host_*_key /etc/ssh/ssh_host_*_key.pub
   ssh-keygen -A
   systemctl restart ssh
   ```
2. Em cada máquina que administra a caixa, apague a entrada antiga com `ssh-keygen -R <endereço da caixa>`.
3. Na primeira conexão, confira a impressão digital nova lendo-a no console da caixa: é o único lugar onde ela não pode ter sido trocada no caminho.


:::warning
**Depois disso, toda máquina que já tinha esta caixa no** `**known_hosts**` **vai recusar a próxima conexão** e dizer que a chave do host mudou. Isso é o conserto acontecendo, não um ataque, e é o preço dele.

:::

# Como saber se deu certo

O aviso some do banner no login seguinte, sem precisar reiniciar a caixa. No próximo boot, o autoteste diz:

```
  [ ok ] the ssh host keys were generated on this box, not handed to it
```

# Linhas vizinhas, com outro significado

| Linha | O que quer dizer | O que fazer |
|-------|------------------|-------------|
| `[FAIL] no ssh host keys in /etc/ssh: sshd cannot start` | não existe chave nenhuma. O SSH não sobe, e a caixa só é alcançável pelo console | `ssh-keygen -A` seguido de `systemctl restart ssh` |
| `[warn] cannot tell where these ssh host keys were made` | o sistema de arquivos não registra quando cada arquivo foi criado, então não há com o que comparar | nada: não é um defeito, e também não é um aval |

# Próximo passo

[Regras: arquivos que não são da versão informada](/s/wiki/doc/regras-arquivos-que-nao-sao-da-versao-informada-DVeAheP0wx)
