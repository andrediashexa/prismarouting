# Atualização, reinício e health check

Esta página diz o que um cliente da API vê quando a caixa é atualizada ou reiniciada, como usar o health check e onde fica o rastro do que a API fez.


:::info
**Em poucas palavras:** numa atualização a API fica fora por cerca de um minuto e todo candidato e fluxo termina: reconecte. O health check é o padrão do gRPC, com um estado por serviço.

:::

# Numa atualização e num reinício

| Evento | O que o cliente vê |
|--------|--------------------|
| `system upgrade` (pela VTY ou pela API) | O contêiner de gerência é recriado: a API fica fora por **cerca de um minuto**, e todo fluxo, todo candidato aberto e todo processo de conta terminam. Reconecte e abra de novo |
| `Upgrade` pela API | Um fluxo de fases (download com progresso, verificação, instalação) que termina **antes** de a API reiniciar, com quantos segundos ela vai ficar fora. Depois, reconecte e leia `GetVersion`; `GetUpgradeStatus` lê a última execução de volta, qualquer que tenha sido a conexão que a pediu |
| O histórico de 24 horas | Sobrevive a um reinício da API e do contêiner (a atualização faz os dois): os gráficos continuam. Um reboot o esvazia, como zera os contadores do dataplane |
| `RestartDataplane` | A resposta vem quando o reinício terminou. Enquanto o dataplane está fora, as leituras que dependem dele respondem `UNAVAILABLE` e o health check marca `OperationalService` e `TelemetryService` como `NOT_SERVING` |
| `Reboot`, `Shutdown` | A resposta vem antes de a caixa cair |


:::warning
`RestartDataplane` para o encaminhamento e descarta o bloco de portas e as sessões de **todos** os assinantes, como o `system dataplane restart` no prompt. Uma automação que chama isso precisa da mesma janela que um operador pediria.

:::

# Health check

É o `grpc.health.v1` padrão, então `grpc_health_probe`, o cliente de health de qualquer biblioteca gRPC ou um balanceador funcionam sem nada específico. Precisa de um certificado de cliente assinado pela CA, mesmo que ele não nomeie uma conta.

| Nome do serviço | `SERVING` quando | `NOT_SERVING` quando |
|-----------------|----------------|--------------------|
| `""` (o servidor), `prisma.v1.ConfigService`, `prisma.v1.RouteService`, `prisma.v1.SessionService`, `prisma.v1.SystemService` | O servidor está no ar | —                  |
| `prisma.v1.OperationalService`, `prisma.v1.TelemetryService` | O dataplane responde às leituras de estatística | O dataplane não responde (parado, reiniciando) |
| `prisma.v1.LogExport` | Todo destino de registros configurado está entregando | Um destino configurado não entrega nada há 60 segundos, tendo o que enviar |
| `prisma.v1.Configuration` | A configuração salva foi aplicada inteira no boot | Parte dela espera uma placa que a caixa não tinha no boot (`GetPendingConfiguration` diz qual) |

Um serviço que a caixa não serve volta `NOT_FOUND`.

O destino de registros parado tem nome próprio de propósito. Um coletor fora do ar não é uma caixa que não responde, e um cliente que parasse de chamar `OperationalService` deixaria de ler justamente o estado que diz o que está errado.

Exemplo, conferindo a exportação de registros:

```
grpc_health_probe -tls -tls-ca-cert ca.crt -tls-client-cert nms.crt \
  -tls-client-key nms.key -tls-server-name prisma-api \
  -addr 192.0.2.10:50051 -service prisma.v1.LogExport
```

# O rastro do que a API fez

* Cada commit fica no histórico de revisões em nome da conta do certificado, e na trilha de auditoria com `via api`.
* O registro de eventos da caixa separa quem agiu: `show log source api` lista o que veio pela API.
* Um commit feito pela API aparece no `show running-config` do prompt no mesmo instante, e no `Subscribe` de todo cliente conectado.

# Ver também

* [API de gerência (gRPC) — para quem integra](/s/wiki/doc/api-de-gerencia-grpc-para-quem-integra-TCbE6aUHgs) — a visão geral
* [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) — o que uma atualização faz com a caixa
