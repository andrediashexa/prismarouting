# Os serviços e as leituras

Esta página lista os serviços da API e o que cada leitura entrega: estado da caixa, `Show` em texto, telemetria e tabela de rotas.


:::info
**Em poucas palavras:** cada leitura tipada usa o mesmo leitor do `show` correspondente, e a maioria traz junto a tela em texto. Para um NMS, prefira a chamada tipada: o texto de uma tela pode mudar de uma versão para outra, os campos não.

:::

# Os serviços

| Serviço | O que alcança |
|---------|---------------|
| `ConfigService` | A configuração: candidato, edição, comparação, validação, commit, confirmação, rollback, save; a configuração lida e escrita em campos; a gramática inteira da VTY |
| `OperationalService` | As leituras tipadas por trás dos `show`, qualquer `show` como texto, os `clear`, o registro de eventos da caixa, `ping`, `traceroute` e `mtr` em fluxo |
| `TelemetryService` | O fluxo de contadores e eventos, 24 horas de histórico, e os registros do CGNAT ao vivo |
| `RouteService` | A tabela de rotas, em campos e paginada, e o resumo por VRF e protocolo |
| `SessionService` | Quem o cliente é para a caixa |
| `SystemService` | Reiniciar, desligar, reiniciar o dataplane, atualizar |
| `grpc.health.v1.Health` | O health check padrão do gRPC |

A configuração (`ConfigService`) tem página própria: [Configurar pela API: candidato e commit](/s/wiki/doc/configurar-pela-api-candidato-e-commit-URNyE69YRB).

# Leituras operacionais

Cada leitura tipada usa o mesmo leitor do `show` correspondente. A maioria traz junto, num campo `text`, a tela exatamente como o terminal a mostra. É a mesma leitura, então os campos e a tela não discordam.

| O que se lê | Exemplos de chamada |
|-------------|---------------------|
| A caixa     | `GetVersion`, `GetSystem` (memória, carga de cada worker, CPUs, por que o dataplane e o roteamento partiram pela última vez), `GetHardware`, `GetTuningAdvice` |
| Interfaces  | `ListInterfaces`, `ListBundles`, `ListTransceivers` (temperatura, potência óptica e os limiares do módulo) |
| CGNAT       | `ListPools`, `GetSubscriber`, `LookupTranslation` (quem estava atrás de um endereço público e uma porta), `ListTop`, `GetDrops`, `ListBlocks`, `GetCgnatMemory`, `GetLogging` |
| Roteamento  | `ListBgpNeighbors`, `ListOspfNeighbors`, `ListIsisAdjacencies`, `ListBfdSessions`, `ListVrrp`, `ListPolicies`, `TestPolicy` |
| PPPoE       | `ListPppoeSessions`, `GetPppoeSession`, `GetPppoeSummary`, `ListPppoeHistory` |
| O registro de eventos | `ListEvents` (o `show log`, com os mesmos filtros) e `WatchEvents`, ao vivo |
| Ações       | `Clear` (contadores, sessões de um assinante, BGP, OSPF, IS-IS, PPPoE); `Ping`, `Traceroute`, `Mtr`, linha a linha enquanto rodam |

## `Show`, o repasse

Qualquer `show`, `ping`, `traceroute` ou `mtr`, com os filtros `| include`, `| exclude` e `| count`, volta como texto.

* É só leitura: um comando que não começa por uma dessas palavras é recusado com `INVALID_ARGUMENT`.
* O `monitor` não passa: ele redesenha um terminal, e uma chamada não tem terminal. A visão ao vivo da API é a telemetria.
* Para um NMS, prefira a chamada tipada quando ela existe: o texto de uma tela pode mudar de uma versão para outra, os campos não.

# Telemetria

| Chamada | O que entrega |
|---------|---------------|
| `Subscribe` | Um fluxo, até o cliente cancelar: os contadores das interfaces no intervalo pedido, os totais do CGNAT e um evento a cada commit, com a revisão que ele deixou e o comentário (para o cliente saber quais commits foram dele) |
| `GetHistory` | Os contadores que o servidor amostrou, um por minuto, nas últimas 24 horas: interfaces (até 256), totais do CGNAT, carga dos workers, memória e, se pedido, cada CPU |
| `WatchLogging` | O `monitor cgnat logging`: cada alocação e liberação de bloco que a caixa exporta, à medida que exporta, e a cada 10 segundos o que cada destino entregou |

Os contadores são os totais do dataplane, como o `show` os mostra. O cliente calcula as diferenças, e um total menor que o anterior é um dataplane que reiniciou.

# A tabela de rotas

`RouteService.ListRoutes` foi feito para a tabela cheia. Ele lê a **RIB** do FRR (a tabela de rotas do roteamento) em páginas, filtrando por VRF, família, prefixo e protocolo.

* Páginas de 1000 rotas por padrão, até 5000.
* Tudo sai de **uma fotografia só**: a tabela mudar no meio da paginação não gera rota repetida nem faltando.
* A primeira página chega enquanto o resto ainda está sendo lido.
* Uma fotografia que ninguém pagina por 10 minutos é descartada, e o cliente recomeça.
* Se o roteamento parar de responder no meio, as rotas lidas são entregues e a chamada seguinte diz `UNAVAILABLE`: uma tabela incompleta nunca é passada como inteira.

# Próximo passo

* [Configurar pela API: candidato e commit](/s/wiki/doc/configurar-pela-api-candidato-e-commit-URNyE69YRB)
