# PPPoE 2: os servidores RADIUS

Segundo passo do roteiro PPPoE: cadastrar os servidores RADIUS que autenticam os assinantes e recebem a contabilização (o registro de início, uso e fim de cada sessão).

# 3. Cadastre os servidores RADIUS

O RADIUS fica num bloco próprio, `aaa` > `radius`, e não dentro do `pppoe`:

```
prisma# [edit] aaa
prisma# [edit aaa] radius
prisma# [edit aaa / radius] server 192.0.2.10 secret <segredo> priority 1
prisma# [edit aaa / radius] server 192.0.2.11 secret <segredo> priority 2
prisma# [edit aaa / radius] mode failover
prisma# [edit aaa / radius] nas-identifier bng-centro
prisma# [edit aaa / radius] exit
prisma# [edit aaa] exit
```

* Cada servidor autentica e recebe contabilização (portas 1812 e 1813), se você não disser outra coisa.
* Para separar os papéis, use `role auth` ou `role acct` no fim da linha do servidor.
* Para outras portas, use `auth-port` e `acct-port`.
* Até oito servidores.

# Failover ou round-robin

| `mode` | O que acontece | Quando escolher |
|------|----------------|-----------------|
| `failover` (o padrão) | Todo pedido vai ao servidor de menor `priority`. Se ele não responde, o pedido passa ao seguinte, e o que ficou mudo fica de fora por `dead-time` segundos | Um servidor principal e um reserva |
| `round-robin` | Cada pedido vai ao próximo servidor ativo, em rodízio | Servidores equivalentes, para dividir a carga |

Nos dois modos, a contabilização de uma sessão nunca se divide. O Interim e o Stop vão ao servidor que recebeu o Start dela, enquanto ele responder. E uma sessão nunca cai porque a contabilização ficou sem resposta.

Os tempos padrão (`timeout` 3 s, `retries` 1, `dead-time` 30 s) já fazem um servidor morto custar segundos a **um** assinante e nenhum aos outros. Só mude se tiver motivo.


:::info
O segredo nunca aparece numa tela. `show running-config` e `show configuration compare` mostram `<set, not shown>` no lugar dele.

:::

# Próximo passo

[PPPoE 3: o bloco pppoe e o IPv6](/s/wiki/doc/pppoe-3-o-bloco-pppoe-e-o-ipv6-jfNoq3ggWU)
