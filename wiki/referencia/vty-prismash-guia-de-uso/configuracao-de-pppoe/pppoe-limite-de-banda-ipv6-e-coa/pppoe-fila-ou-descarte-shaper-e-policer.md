# PPPoE: fila ou descarte (shaper e policer)

Esta página explica as duas formas de a caixa segurar o download de um assinante no plano: pôr numa fila (shaper) ou descartar o excesso (policer). Leia antes de trocar o padrão.


:::info
**Em poucas palavras:** o padrão é o shaper no download e o policer no upload. O shaper dá menos retransmissões e divide o plano por igual entre conexões; o policer dá menos atraso quando o assinante satura o plano. Trocar reinicia o PPPoE e derruba todas as sessões.

:::

# Como o shaper funciona

Por padrão, o **download** de cada sessão passa por uma fila própria no dataplane. O que chega acima do plano espera na fila e sai no ritmo do plano, em vez de ser descartado.

* A fila guarda até 100 ms do plano (25.000 bytes num plano de 2 Mbit/s, 250.000 num de 20 Mbit/s).
* Para que um download TCP não a mantenha cheia, a caixa descarta um pacote de vez em quando enquanto a espera passa de 15 ms. Esse mecanismo se chama **CoDel**.
* O **upload** continua por policer: o que passa do plano é descartado.

# O que foi medido

Num plano de 20 Mbit/s, o shaper contra o policer:

| Situação | shaper | policer |
|----------|--------|---------|
| Uma conexão TCP | 19,3 Mbit/s, 17 retransmissões | 19,7 Mbit/s, 823 retransmissões |
| Ping durante essa conexão | 25 ms  | 12 ms   |
| Quatro conexões dividindo o plano | por igual (Jain 0,994) | desigual (Jain 0,832) |
| UDP a 40 Mbit/s | chega o plano, 19,6 | chega o plano, 20,3 |
| Ping durante esse UDP | até 104 ms: a fila cheia | 12 ms   |

O índice de Jain mede a justiça da divisão: 1 é tudo igual.

Duas coisas para ler certo:

* O shaper mede o plano em bytes IP, sem os cabeçalhos PPPoE e Ethernet. Por isso um teste de velocidade TCP lê um pouco abaixo de 20 (o máximo é 19,47).
* Um assinante que manda UDP acima do plano sem parar espera, no próprio tráfego, até o tamanho da fila. O tráfego dos outros assinantes não é afetado.

# Trocar a forma

Para voltar ao policer no download:

```
prisma# [edit pppoe] rate-limit download policer
```

| Comando | O que faz |
|---------|-----------|
| `rate-limit download policer` | Download por descarte. |
| `rate-limit download shaper` | Download por fila (o padrão). |
| `rate-limit upload shaper` ou `policer` | O mesmo para o upload (policer é o padrão). |
| `no rate-limit download` | Volta ao padrão. |


:::warning
A troca, em qualquer sentido, reinicia o plano de controle do PPPoE: **todas as sessões caem** e discam de novo, já com a nova escolha.

:::

**Ao atualizar uma caixa que já tem PPPoE**, os arquivos do plano de controle são reescritos na próxima carga da configuração. Nessa hora as sessões discam de novo, uma vez, e o download passa para o shaper.

# Como saber se deu certo

* `show pppoe summary` diz o que aplica cada sentido.
* `show pppoe session <id>` mostra, para cada sentido com shaper, a fila agora, os pacotes que passaram direto e os que esperaram, a espera (média e máximo) e os descartes.
* Um NMS acompanha as filas pelo SNMP, em `prBngShaper`: o que aplica cada sentido, as filas agora e os pacotes que passaram, esperaram e foram descartados, somados na caixa inteira (veja [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb)).

# Ver também

* [PPPoE: limite de banda, IPv6 e CoA](/s/wiki/doc/pppoe-limite-de-banda-ipv6-e-coa-zX7ZqjkcEa) — a página que reúne este assunto
