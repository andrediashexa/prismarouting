# PPPoE 6: quem tinha o endereço

Último passo do roteiro PPPoE: descobrir qual assinante usava um endereço (e uma porta) num dado instante.

# 10. Consulte o histórico de sessões

Com PPPoE, o endereço interno é entregue na discagem, por ordem de chegada. A resposta vem em duas etapas:


1. O CGNAT diz qual endereço interno estava atrás de um IP público e de uma porta.
2. O **histórico de sessões** da caixa diz quem tinha aquele endereço interno naquele instante. Ele é gravado no início e no fim de cada sessão, responda ou não o RADIUS.

```
prisma> show pppoe history address 100.64.0.10 at 2026-10-13T02:51:00Z
prisma> show pppoe history user <nome>
prisma> show pppoe history verify
```

O `verify` confere a cadeia de hashes do histórico (cada registro leva o hash do anterior, então uma alteração no meio aparece). Quando ela confere, ele diz `chain intact` e a cabeça da cadeia.

Num pool determinístico, as duas etapas saem de uma vez:

```
prisma> show cgnat translation 203.0.113.5 1029 at 2026-10-13T02:51:00Z
```


:::warning
**Sem um coletor de syslog, a prova do histórico fica só dentro da caixa.** A caixa manda a cabeça da cadeia para fora como evento `trail`, mas ele só sai dela se houver coletor configurado em `system` > `logging`. Configure antes de pôr assinantes de verdade, junto com o coletor IPFIX se o pool for dinâmico. Ver [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq).

:::

# Como saber se deu certo

`show pppoe history verify` diz `chain intact`. Depois, confira a lista completa em [Pôr assinantes PPPoE no ar, passo a passo](/s/wiki/doc/por-assinantes-pppoe-no-ar-passo-a-passo-Y43rTeDSXs).
