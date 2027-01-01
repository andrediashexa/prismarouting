# Limites e compatibilidade do contrato

Esta página reúne os limites que um cliente da API encontra e explica como o contrato evolui entre versões.


:::info
**Em poucas palavras:** chamadas sem resposta caem em 300 segundos, candidatos parados em 30 minutos, e cada processo da conta faz uma chamada por vez. O contrato `prisma.v1` só cresce: um cliente antigo continua funcionando numa caixa nova.

:::

# Limites

| Limite | Valor | O que fazer |
|--------|-------|-------------|
| Uma chamada sem resposta | 300 segundos | Volta `UNAVAILABLE`; a próxima chamada é atendida |
| Candidato parado | 30 minutos | Abrir outro |
| Uma chamada por vez em cada processo da conta | Cada candidato, as leituras, o `Show` e as rotas têm processos separados | Um `ping` longo não atrasa uma leitura de status; dois `Show` da mesma conta rodam um depois do outro |
| `commit confirmed` | 1 a 60 minutos | Fora disso, a chamada é recusada |
| A revisão num evento | Lida como a conta que assina o fluxo | Uma conta que vê menos da configuração (uma só de leitura não vê os pools) lê outro identificador para a mesma configuração |

# Como o contrato evolui

O contrato só cresce dentro de `prisma.v1`:

* campos, chamadas e valores são **apenas acrescentados**, com números nunca usados antes;
* nada é renumerado nem reaproveitado;
* um cliente feito para uma versão mais antiga continua funcionando numa caixa mais nova e simplesmente não vê o que não conhece;
* uma mudança incompatível seria um pacote `prisma.v2`, servido ao lado do `v1`.


:::info
O contrato (o arquivo `.proto` do pacote `prisma.v1`, mais o `grpc.health.v1` padrão) não é publicado nesta wiki: peça-o junto com a versão que as suas caixas rodam. O servidor não oferece reflexão do gRPC, então ferramentas como o `grpcurl` precisam do arquivo. A gramática da configuração, essa, a própria caixa responde por `GetSchema`.

:::

# Próximo passo

* [Atualização, reinício e health check](/s/wiki/doc/atualizacao-reinicio-e-health-check-7fssODDkH8)
