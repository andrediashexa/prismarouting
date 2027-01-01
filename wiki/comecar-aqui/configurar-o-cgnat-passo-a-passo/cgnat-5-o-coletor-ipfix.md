# CGNAT 5: o coletor IPFIX

Quinto passo do roteiro de CGNAT, obrigatório no modo dinâmico: mandar os registros de alocação de portas para um coletor. O **coletor IPFIX** é o servidor que recebe e guarda esses registros.

# Por que ele é obrigatório no modo dinâmico

No modo dinâmico a caixa decide na hora qual bloco cada assinante recebe. A única prova de quem tinha qual porta é o registro exportado.


:::warning
**Sem coletor, um pedido judicial fica sem resposta.** Configure antes de pôr assinantes no pool.

:::

# 9. Configure a exportação

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] logging udp <ip-do-coletor> src 198.51.100.2
prisma# [edit nat / cgnat] logging enable
prisma# [edit nat / cgnat] commit
```

* `src` é obrigatório, e `enable` sem destino é recusado.
* Para não perder registro quando o coletor cai, existe também o transporte TCP (`logging tcp <ip-do-coletor>`, também dentro de `cgnat`).
* Para um coletor que só entende syslog, use `logging syslog <ip-do-coletor> enterprise <n>`.

[Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) explica a diferença entre os três.


:::info
Se você esquecer, o `commit` **não** avisa. Um pool `bpa` sem exportação é aceito em silêncio, porque um pool montado antes de o coletor existir é uma configuração válida. Quem diz se a caixa está exportando é `show cgnat logging` e o autoteste de boot, que avisa quando um pool roda em modo `bpa` e nada está sendo exportado.

:::

# E no modo determinístico?

Este passo é opcional: a fórmula responde sozinha, como mostra o passo seguinte. A exceção é um pool determinístico com `reserve`. Os blocos da reserva ficam fora da fórmula e também precisam do coletor.

# Como saber se deu certo

`show cgnat logging` diz `state enabled`, e o seu coletor está recebendo registros.

# Próximo passo

[CGNAT 6: conferir com um assinante](/s/wiki/doc/cgnat-6-conferir-com-um-assinante-TCce3EqkdN)
