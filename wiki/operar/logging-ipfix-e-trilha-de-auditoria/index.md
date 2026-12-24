# Logging IPFIX e trilha de auditoria

Duas coisas diferentes com o mesmo objetivo — poder responder *"quem estava usando este IP público, nesta porta, neste instante?"* — e que se aplicam a modos diferentes.

```mermaid
flowchart TD
    P["Pergunta: quem usava<br/>este IP:porta naquela data?"] --> M{"Modo do pool"}
    M -->|deterministic| A["a aritmética responde<br/>+<br/>show cgnat history prova<br/>qual config estava em vigor"]
    M -->|bpa| B["os registros IPFIX ou syslog<br/>no coletor respondem"]
```


:::info
**A caixa não guarda os registros de conexão: ela os exporta, e quem guarda o ano de guarda é o seu coletor.** O volume de log da caixa tem só duas coisas: a trilha de configuração e o transbordo do exportador, os registros que um coletor fora do ar ainda não recebeu. O transbordo de cada transporte para num teto tirado do tamanho desse volume — nos 30 GB padrão, cerca de 267 dias de IPFIX sobre TCP a 200 mil assinantes — ou em 256 MB quando o transbordo não está num volume próprio: é esse teto que diz quanto tempo a caixa aguenta exportando para um coletor inalcançável, e nada ali é histórico.

:::

# Modo determinístico: a configuração **é** o log

Não existem eventos de alocação por assinante, então não há o que exportar. A prova oferecida a uma autoridade é:

> o algoritmo, mais a configuração que estava em vigor naquele instante

Isso só se sustenta enquanto se souber **qual** configuração estava em vigor. É para isso que existe a **trilha de configuração**.

**Uma exceção: a** `**reserve**`**.** Um pool determinístico com `reserve` guarda blocos fora da fórmula para entregar a quem enche o próprio bloco. Esses são justamente os blocos que a fórmula **não** produz, então cada um sai como `natEvent 16` ao ser entregue e `natEvent 17` ao voltar, igual a um bloco de um pool BPA — e um pool assim precisa de exportação ligada como um pool BPA.

## A trilha de configuração

Propriedades que não são acidentais:

* **Append-only** — nada é reescrito.
* `**fsync**` **a cada entrada** — sobrevive a queda de energia.
* **Carrega a definição inteira, não um diff** — reconstruir o estado de uma data somando diffs desde o começo é frágil; guardar o estado completo não é.
* **Registra o operador que fez a mudança**, capturado no instante em que a mudança é aplicada.
* **Não só a definição do pool**: cada forward acrescentado ou removido, e cada interface ligada ou desligada do CGNAT, com o lado (`inside` ou `outside`) na linha. Os pools dizem *como* traduzir e as interfaces dizem *onde*; uma trilha que omitisse o segundo descreveria um mapeamento que talvez nem estivesse valendo.
* **Cada entrada termina com um número de sequência e um resumo SHA-256**, que é o que permite provar que ela não foi editada (mais abaixo).

Cada entrada nomeia quem fez a mudança num destes formatos:

| Na linha | O que quer dizer |
|----------|------------------|
| `by marina uid 1001 via api` | a VTY sabia o nome da conta e o uid com que ela agia |
| `by marina uid 0 via api` | marina, **agindo como root** — o que nenhum dos dois campos diz sozinho |
| `by uid 1001 via api` | o sistema não conseguiu nomear a conta; o número é o que se sabe |
| `by unattributed via cli` | digitado direto no dataplane, onde não há sessão a quem perguntar |
| `by unattributed via api` | um cliente da API que não mandou identidade nenhuma |

Uma entrada que não puder ser atribuída a alguém **diz isso**, com a palavra `unattributed`. Omitir o campo seria indistinguível de uma entrada em que ninguém foi responsável — e um pedido sem nome e sem uid é registrado como não atribuído, nunca creditado ao root.


:::info
**O que a atribuição é, e o que não é.** É o registro de qual operador fez o quê entre as pessoas que já têm acesso à caixa — que é o que uma trilha de auditoria é. Não é prova contra quem tem acesso: o cliente declara a própria identidade, e quem alcança a API já pode reconfigurar a caixa.

:::

```
show cgnat history
```

Na trilha, um pool BPA aparece como `mode dynamic`, a palavra de antes da 0.151.0: uma entrada nunca é reescrita, e as novas usam a mesma palavra das antigas.

O resto do logging tem página própria:

| Página | O que traz |
|--------|------------|
| [Modo BPA: IPFIX por bloco, o nome do assinante e o syslog](/s/wiki/doc/modo-bpa-ipfix-por-bloco-o-nome-do-assinante-e-o-syslog-EVeuP6FJ4p) | o IPFIX por bloco, o assinante no registro e o syslog |
| [O formato do registro, as falhas e a verificação da trilha](/s/wiki/doc/o-formato-do-registro-as-falhas-e-a-verificacao-da-trilha-srAsqjO9hm) | o formato RFC 8158, as falhas e a verificação |

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — como ler `show cgnat translation` e o que ele prova
* [Receitas do dia a dia](/s/wiki/doc/receitas-do-dia-a-dia-IcocgdbXW2) — o roteiro para atender uma ordem judicial
* [Encaminhamento de porta](/s/wiki/doc/encaminhamento-de-porta-epIZfdmzU3) — o bloco preso por um forward, e por que ele é uma alocação
* [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) — o que o volume de log guarda, e o que uma reinstalação apaga
* [Mandar o log de eventos da caixa para o syslog do NOC](/s/wiki/doc/mandar-o-log-de-eventos-da-caixa-para-o-syslog-do-noc-N2uzxgzpZX) — o log de eventos da própria caixa (commits, enlaces, logins) é outro fluxo
