# A trilha de configuração: quem mudou o quê

Esta página explica a **trilha de configuração**: o registro, dentro da caixa, de cada definição de pool e de cada mudança, com quem a fez. É ela que sustenta a resposta de um pool determinístico.


:::info
**Em poucas palavras:** a trilha só cresce, grava em disco a cada entrada, guarda a definição inteira (não um diff) e nomeia o operador. Leia com `show cgnat history`. Quem não pôde ser identificado aparece como `unattributed`.

:::

# O que a trilha garante

Propriedades que não são acidentais:

* **Só acrescenta (append-only):** nada é reescrito.
* `**fsync**` **a cada entrada:** cada entrada é forçada para o disco na hora, então sobrevive a uma queda de energia.
* **Carrega a definição inteira, não um diff.** Reconstruir o estado de uma data somando diffs desde o começo é frágil; guardar o estado completo não é.
* **Registra o operador que fez a mudança**, capturado no instante em que a mudança é aplicada.
* **Não só a definição do pool:** cada forward acrescentado ou removido, e cada interface ligada ou desligada do CGNAT, com o lado (`inside` ou `outside`) na linha. Os pools dizem *como* traduzir e as interfaces dizem *onde*; uma trilha que omitisse o segundo descreveria um mapeamento que talvez nem estivesse valendo.
* **Cada entrada termina com um número de sequência e um resumo SHA-256**, que é o que permite provar que ela não foi editada (veja [Verificar que a trilha não foi adulterada](/s/wiki/doc/verificar-que-a-trilha-nao-foi-adulterada-AWtXrQS1QL)).

# Como a trilha nomeia o operador

Cada entrada nomeia quem fez a mudança num destes formatos:

| Na linha | O que quer dizer |
|----------|------------------|
| `by marina uid 1001 via api` | a VTY sabia o nome da conta e o uid com que ela agia |
| `by marina uid 0 via api` | marina, **agindo como root**, o que nenhum dos dois campos diz sozinho |
| `by uid 1001 via api` | o sistema não conseguiu nomear a conta; o número é o que se sabe |
| `by unattributed via cli` | digitado direto no dataplane, onde não há sessão a quem perguntar |
| `by unattributed via api` | um cliente da API que não mandou identidade nenhuma |

Uma entrada que não puder ser atribuída a alguém **diz isso**, com a palavra `unattributed`. Omitir o campo seria indistinguível de uma entrada em que ninguém foi responsável. Um pedido sem nome e sem uid é registrado como não atribuído, nunca creditado ao root.


:::info
**O que a atribuição é, e o que não é.** É o registro de qual operador fez o quê entre as pessoas que já têm acesso à caixa, que é o que uma trilha de auditoria é. Não é prova contra quem tem acesso: o cliente declara a própria identidade, e quem alcança a API já pode reconfigurar a caixa.

:::

# Ler a trilha

```
show cgnat history
```

Na trilha, um pool BPA aparece como `mode dynamic`, a palavra de antes da 0.151.0. Uma entrada nunca é reescrita, e as novas usam a mesma palavra das antigas.

# Ver também

* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) — a visão geral
* [Verificar que a trilha não foi adulterada](/s/wiki/doc/verificar-que-a-trilha-nao-foi-adulterada-AWtXrQS1QL)
