# Modo BPA: IPFIX por bloco, o nome do assinante e o syslog

Esta página explica como um pool **BPA** registra quem segurou cada porta pública: o IPFIX por bloco, como dar nome ao assinante no registro e o que fazer se o coletor só fala syslog. Faz parte de [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq).


:::info
**Em poucas palavras:** num pool BPA (o bloco é entregue quando o assinante aparece), sai **um registro por alocação de bloco**, não por fluxo. Para guarda legal, use **IPFIX sobre TCP** ou **syslog**, que têm transbordo em disco e carregam o nome do assinante. UDP serve para telemetria.

:::

# Um registro por bloco

O registro é um por **alocação de bloco** (RFC 8158), não por fluxo. É a diferença entre alguns registros por assinante por dia e um por conexão.

São três transportes, que podem ficar ligados ao mesmo tempo:

| Transporte | Por onde sai | Quando usar |
|------------|--------------|-------------|
| IPFIX sobre UDP | pelo contêiner de log da caixa, de um socket no endereço `src`; pelo próprio dataplane quando o exportador está numa VRF, quando o contêiner não consegue usar esse endereço ou quando ele não está no ar | telemetria. Perde registro sob congestionamento, sem aviso |
| IPFIX sobre TCP | pelo Linux da caixa (o contêiner de log; o próprio dataplane, se o contêiner não estiver no ar), com transbordo em disco se o coletor cair | **guarda legal**. Carrega a identidade do assinante, como o syslog; o UDP não |
| syslog (RFC 5424 sobre TCP) | pelo Linux, com o mesmo transbordo | o coletor que só lê syslog, que é a maioria |


:::warning
**Um pool BPA sem nenhuma exportação é um pool que não consegue responder a um ofício.** Em modo BPA, o registro exportado é a única prova de quem segurava uma porta pública. `commit check` e `commit` avisam, nomeando o pool, quando um pool BPA (ou determinístico com `reserve`) vai ficar numa caixa em que nada exporta: nem UDP ligado com coletor, nem coletor TCP, nem syslog. É aviso e não recusa, porque um pool montado antes do coletor existir é uma configuração correta; mas não o deixe carregando assinantes assim.

:::

## Por que o TCP existe

Com UDP, a pergunta *"o coletor recebeu?"* não tem resposta. E a pergunta que realmente importa é **"o que acontece quando o coletor cai?"**. Com UDP, a resposta é silêncio: registros de retenção legal desaparecem sem que nada indique.

É exatamente esse o caso que o produto verifica: derrubar o coletor e conferir o que acontece com os registros.

## Bloco preso por encaminhamento de porta também é evento

Um [encaminhamento de porta](/s/wiki/doc/encaminhamento-de-porta-epIZfdmzU3) num pool BPA prende o bloco do assinante enquanto o forward existir. Prender gera uma **alocação** e soltar gera uma **liberação**, como qualquer outro bloco. Em modo BPA o log é o único registro de quem segurou um bloco, e um bloco segurado sem registro é um mapeamento que ninguém consegue atribuir depois.

Um segundo forward dentro de um bloco que já está preso **não** gera outro registro: o evento é do bloco, não do forward. Duas alocações do mesmo bloco sem uma liberação entre elas seriam exatamente a lacuna que faz uma consulta futura responder errado.

# As páginas deste assunto

| Página | O que traz |
|--------|------------|
| [Configurar a exportação](/s/wiki/doc/configurar-a-exportacao-VvmKjSYjGy) | os comandos `logging`, a ordem certa e a recusa sem coletor |
| [Conferir a exportação e ver os registros ao vivo](/s/wiki/doc/conferir-a-exportacao-e-ver-os-registros-ao-vivo-v8oU6cPvd8) | `show cgnat logging`, o autoteste de boot e `monitor cgnat logging` |
| [De onde vem o nome do assinante](/s/wiki/doc/de-onde-vem-o-nome-do-assinante-g8i0ML4fVb) | a identidade por arquivo, por lease de DHCP ou pela contabilidade RADIUS |
| [Como o nome vai para o registro](/s/wiki/doc/como-o-nome-vai-para-o-registro-drwL0dLd02) | em que instante o nome é tomado, `unknown`, privacidade e NAT64 |
| [Quando o seu coletor só fala syslog](/s/wiki/doc/quando-o-seu-coletor-so-fala-syslog-m9dQvIkgzw) | o formato RFC 5424 e o número de empresa |

# Ver também

* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) — a página que reúne este assunto
