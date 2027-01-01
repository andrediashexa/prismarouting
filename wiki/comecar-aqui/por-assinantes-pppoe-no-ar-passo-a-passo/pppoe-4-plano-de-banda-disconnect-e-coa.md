# PPPoE 4: plano de banda, Disconnect e CoA

Quarto passo do roteiro PPPoE: aplicar a cada assinante o plano de banda que vem do RADIUS e, se quiser, deixar o RADIUS derrubar ou mudar uma sessão em andamento.

# 6. O plano de banda

O plano de cada assinante vem do RADIUS, na resposta que aceita o login (Access-Accept). Os atributos próprios do Prisma (fornecedor 67033) são os mais simples:

| Atributo | O que é |
|----------|---------|
| `Prisma-Rate-Limit-Down` | Download, em kbit/s (`100000` é 100 Mbit/s) |
| `Prisma-Rate-Limit-Up` | Upload, em kbit/s |

Se o seu RADIUS já manda `Cisco-AVPair` (`rate-limit` ou `sub-qos-policy`), ele também é lido. Os formatos aceitos estão na referência. O `Mikrotik-Rate-Limit` não é lido.

O dicionário para instalar no servidor RADIUS sai da própria caixa:

```
prisma> show aaa radius dictionary
```

Para quem o RADIUS não manda plano nenhum, defina um plano padrão no bloco `pppoe`. Sem ele, essa sessão fica sem limite:

```
prisma# [edit pppoe] rate-limit default 20M/10M
```

## Como o limite é aplicado

O padrão serve para a maioria:

* **Download:** passa por uma fila por sessão (**shaper**), que segura o excesso e o entrega no ritmo do plano. Com ele, um teste de velocidade TCP chega ao plano com poucas retransmissões e o tráfego fica dividido por igual entre as conexões do assinante.
* **Upload:** passa por descarte (**policer**): o que excede o plano é jogado fora.

Para voltar ao descarte no download, use `rate-limit download policer`. A comparação medida dos dois está em [Configuração de PPPoE](/s/wiki/doc/configuracao-de-pppoe-bfl7lzpl2O). O limite vale para IPv4 e IPv6 somados.

# 7. Disconnect e CoA (opcional)

**Disconnect** e **CoA** (Change of Authorization) são pedidos que o seu RADIUS, ou o sistema de gestão por trás dele, manda à caixa para derrubar uma sessão ou trocar o plano dela sem o assinante discar de novo. Diga em que endereço da caixa os pedidos chegam e quem pode mandá-los:

```
prisma# [edit pppoe] top
prisma# [edit] aaa
prisma# [edit aaa] radius
prisma# [edit aaa / radius] dynamic-authorization listen 198.51.100.2
prisma# [edit aaa / radius] dynamic-authorization client 192.0.2.10 secret <segredo>
prisma# [edit aaa / radius] top
```

* O endereço do `listen` precisa ser um que a caixa tem, fora de qualquer VRF que não seja a da gerência. O plano de controle PPPoE só o pega quando inicia. Se não conseguir, Disconnect e CoA ficam sem resposta sem nada na tela.
* Por isso o `commit` recusa `listen` num endereço que a caixa não tem (`not on this box`) ou numa interface de outra VRF (`in vrf <nome>`).
* A porta é a 3799 se você não der outra (`port <n>` no fim do `listen`).
* Um pedido de um endereço que não é `client`, ou com o segredo errado, não recebe resposta.

| Pedido | Efeito |
|--------|--------|
| Disconnect-Request com `User-Name` ou `Acct-Session-Id` | A sessão cai. O Stop sai com `Acct-Terminate-Cause = Admin-Reset` |
| CoA-Request com `Prisma-Rate-Limit-Down` e/ou `-Up` | O plano muda na hora, na sessão de pé |
| CoA-Request com `Session-Timeout` | A sessão cai quando o prazo vence |

Um CoA com algo que a caixa não aplica é recusado inteiro (CoA-NAK) e nada muda.

# Próximo passo

[PPPoE 5: aplicar e ver a primeira sessão](/s/wiki/doc/pppoe-5-aplicar-e-ver-a-primeira-sessao-obMrUZ0dcx)
