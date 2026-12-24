# commit, rollback e save

O modelo é o do Juniper: você edita uma **configuração candidata**, revisa, e só então aplica. Nada do que você digita chega ao equipamento antes do `commit`.

```mermaid
flowchart LR
    E["editar"] --> C["candidata"]
    C -->|"show configuration compare"| C
    C -->|"commit check"| C
    C -->|commit| R["em vigor<br/><i>vale agora</i>"]
    R -->|save| D["em disco<br/><i>sobrevive ao boot</i>"]
    R -->|"rollback N"| C
    R -.->|"commit confirmed:<br/>sem confirmação, volta sozinho"| C
```

O `commit` tem duas páginas próprias:

| Página | O que traz |
|--------|------------|
| [commit e suas variantes](/s/wiki/doc/commit-e-suas-variantes-U227wMdBkM) | as formas do `commit` e o que cada uma faz |
| [O que o commit recusa, e o que fazer](/s/wiki/doc/o-que-o-commit-recusa-e-o-que-fazer-TphElCCkRE) | as recusas e a saída para cada uma |

## `rollback`

```
rollback <0-19>
```

Carrega uma revisão commitada na candidata. **Ela não é aplicada** — vira a sua candidata, que você revisa e aplica com `commit`, como qualquer outra edição.

| Comando | O que faz |
|---------|-----------|
| `rollback 0`, ou `rollback` sem número | descarta o que você editou e volta a candidata ao que está em vigor agora (`candidate reset to the running configuration`) |
| `rollback 1` | a revisão do commit anterior ao último — é a volta de um commit que deu errado |
| `rollback <2-19>` | revisões mais antigas, uma por commit |
| `show rollback` | as revisões guardadas: número, data e hora do commit em UTC, quantos commits atrás, e o `comment` quando houve um |

Depois de carregar uma revisão a caixa responde `load complete (revision <n>)` e sugere o próximo passo: `show configuration compare` para revisar, `commit` para aplicar. Um número que não tem revisão é recusado com `revision <n> does not exist`.

São mantidas as **20 revisões** mais recentes, em `/etc/prisma-routing/rollback/`; cada `commit` que aplica alguma coisa grava uma e empurra as outras uma posição para trás.

Funciona no modo operacional — e ali ele já **entra no modo de configuração**, com a revisão como candidata — e em qualquer nível do modo de configuração, menos dentro de um pool, de uma conta (`user`) ou de um usuário SNMP (`snmp-user`): nesses três, dê `exit` antes.

## `save` — o segundo passo que as pessoas esquecem

`commit` faz a configuração passar a valer. `save` grava em `/etc/prisma-routing/prisma-routing.conf` para que ela sobreviva ao reboot, e responde `configuration saved to /etc/prisma-routing/prisma-routing.conf`.

`save` grava a configuração **em vigor**, não a candidata, e vale no prompt `prisma>` **e em qualquer nível do modo de configuração**: não é preciso sair do bloco em que você está. O `?` e o TAB o oferecem em todo nível, junto com `commit` e `rollback`, e `save ?` responde `<Enter>`.

Se a candidata tem mudanças que ainda não foram commitadas, o `save` **avisa e grava só o que está em vigor**, sem elas: `the candidate holds changes that are not committed: what is saved is what is in effect, without them; 'commit' first to include them`. Ele não recusa, para não deixar de gravar o que já vale, e não grava a candidata, para não salvar por engano algo que ainda não está valendo. Dentro de um pool, de uma conta ou de um usuário SNMP o `rollback` não é oferecido, porque ele troca a candidata que o bloco está editando.

**São coisas diferentes e nenhuma implica a outra.** Uma configuração commitada e não salva desaparece no próximo boot. Uma configuração salva mas com a candidata ainda modificada não é o que está valendo.

A separação é proposital: *"passe a valer agora"* e *"continue valendo depois de reiniciar"* são duas decisões, e o `commit confirmed` só faz sentido se a segunda não for automática.


:::warning
`save` dentro de uma janela de `commit confirmed` grava no disco uma mudança que ainda não foi confirmada. O desfazer devolve o que está **valendo** e não reescreve o arquivo — então a caixa desfaria agora e traria a mudança de volta no próximo boot. Por isso o `save` avisa:

```
warning: what you just saved has NOT been confirmed
    this box rolls the running configuration back at 2026-02-11T14:32:07Z, and
    does not touch the file you just wrote - so a reboot after that would bring
    the unconfirmed change back. Type 'commit' to confirm, then 'save' again
```

Confirme primeiro, salve depois.

:::

## Inspecionando antes de aplicar

```
show configuration            a candidata inteira
show configuration compare    só o que muda em relação ao que está valendo
commit check                  valida sem tocar no equipamento
```

`show configuration compare` responde `no differences` quando a candidata é igual ao que está valendo — é o jeito de saber, antes de sair, se há alguma coisa por aplicar.

Quem seria re-mapeado sai do `commit check` e, com os mesmos números, da recusa do `commit` comum que pede `commit remap`.

Uma troca em muitas linhas pode ser vista antes de entrar na candidata: `replace pattern <regex> with <substituto> | compare` mostra a diferença e diz se o resultado passaria, sem guardar nada. `replace pattern` e `rename` mudam só a candidata, então tudo o que está nesta página — `show configuration compare`, `commit check`, `commit confirmed`, `rollback 0` — vale para o resultado como vale para linhas digitadas. As duas estão em [VTY prismash — guia de uso](/s/wiki/doc/vty-prismash-guia-de-uso-h6sDAK8Dsh).

## Sair sem aplicar

`exit` no topo do modo de configuração volta ao modo operacional e **descarta** a candidata. Se ela tinha alguma coisa que não foi aplicada, a caixa avisa na saída — e o que foi descartado não volta:

```
warning: uncommitted changes were discarded (use 'commit' to apply them)
```

Depois de um `commit` que aplicou tudo, esse aviso não aparece.

## No boot

A `prisma-routing.service` roda `prismash --load /etc/prisma-routing/prisma-routing.conf` depois que o VPP aceita comandos.

O `--load` **recusa o arquivo inteiro** se houver uma linha que a VTY não consiga interpretar, em vez de aplicar o resto. Isso é deliberado: rodando sem ninguém olhando, aplicar um arquivo *menos uma linha* deixaria a configuração em disco e a em execução diferentes, e alguém descobriria isso lendo as duas muito depois.

O que o `--load` **não** recusa, e por quê:

* **Uma placa que a caixa não tem.** O que depende dela fica esperando, o resto sobe, e `show configuration pending` lista o que ficou de fora — veja `this box has no interface <nome>`, acima.
* **O** `**block-stride**` **de um pool** `**deterministic**`, que nunca teve efeito ali. O pool sobe como já rodava, o log do boot diz `note: block-stride <n> dropped from pool <nome>`, e até o próximo `save` o arquivo em disco e a configuração em execução diferem por essa linha. A recusa `block-stride applies to bpa pools only`, acima, explica por quê.
* **Palavras antigas que mudaram de nome.** `mode dynamic` é lido como `mode bpa`, com a nota `note: 'mode dynamic' is now 'mode bpa' in pool <nome>`, e `radius` dentro de `pppoe` é lido como `aaa` > `radius`; o arquivo é regravado com a forma nova. Um pool NAT64 escrito dentro de `cgnat`, ao contrário, é recusado: ele vai em `nat` > `nat64`, e a mudança não é automática.

A recusa é lida no boot, num console de 80 colunas, então ela é quebrada em partes que cabem: o caminho do arquivo e a linha recusada saem **inteiros**, cada um na sua própria linha, para você conseguir copiar e procurar; o motivo vem em texto corrido embaixo.

```
error: refusing to load this file, these lines are not understood:
    /etc/prisma-routing/prisma-routing.conf
    line 2: password 6$Xq7kPz2r$4Pv3cJ9sQm2WdT1hRfLb8XkY6nAeUoZgC5iMt...
        (password: expected a crypt hash such as $y$... or $6$... (openssl
        passwd -6), not a plaintext password)
```

O mesmo vale quando o desfazer automático de um `commit confirmed` encontra uma linha assim no que ia voltar, e quando `rollback` não consegue ler uma revisão: o caminho e a linha ficam inteiros, o motivo é quebrado.

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — quais mudanças exigem `commit remap`
* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt) — a ordem de boot que aplica o que foi salvo
