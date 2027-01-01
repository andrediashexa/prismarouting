# Registros e PPPoE: os contêineres auxiliares

Esta página descreve os dois contêineres que isolam tarefas que poderiam atrapalhar o encaminhamento: o envio dos registros ao coletor e o PPPoE.


:::info
**Em poucas palavras:** os dois têm memória própria limitada. Se um coletor travar ou o PPPoE falhar, quem sofre é o contêiner deles, nunca o dataplane.

:::

# Registros (log)

|     |     |
|-----|-----|
| O que guarda | O envio dos registros de bloco ao coletor: syslog e IPFIX por TCP, com o arquivo de transbordo, a reposição dele e a reconexão, e normalmente também o IPFIX por UDP |
| Rede | A do próprio sistema: sai com a mesma rota, a mesma origem e a mesma VRF que o dataplane usaria |
| O que divide com o sistema | O segmento de memória onde o dataplane deixa cada evento, e `/var/log/prisma-routing`, onde ficam os arquivos de transbordo |
| Limites | Memória própria limitada: se um coletor travar, é este contêiner que fica sem memória, nunca o dataplane |
| Quando para | O dataplane volta a enviar os registros ele mesmo em cerca de um segundo |

Um exportador UDP numa VRF, ou numa origem que o contêiner não consegue usar, fica sempre no dataplane. `show cgnat logging` diz quem está enviando e por quê.

# PPPoE

|     |     |
|-----|-----|
| O que guarda | A terminação dos assinantes PPPoE e o cliente RADIUS, comandando o PPPoE do dataplane |
| Quando sobe | Só numa caixa com PPPoE configurado. O `commit` que gera a configuração dele o inicia ou reinicia, e uma caixa sem PPPoE nunca o roda |
| Rede | A do próprio sistema, por onde o RADIUS é alcançado |
| O que divide com o sistema | O socket da API do dataplane, a configuração que a VTY gerou (só leitura) e `/var/log/prisma-routing` |
| Limites | Memória e processos próprios, e é o primeiro que o sistema encerra se faltar memória: uma falha do PPPoE não leva o encaminhamento, o roteamento nem a VTY junto |
| Quando para | Encerra cada sessão com o assinante e com o RADIUS antes de sair |

# Próximo passo

* [O backplane: a rede interna 128.0.0.0/8](/s/wiki/doc/o-backplane-a-rede-interna-1280008-HkbgcZjq7K)
