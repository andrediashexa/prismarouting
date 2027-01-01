# O operador: reinício e atualização sem root

Esta página mostra como deixar uma conta reiniciar, desligar e atualizar a caixa sem ser `root`.

# Dar `operator` a uma conta

`operator` é uma linha no bloco da conta, **ao lado** do papel, e não um papel a mais. Ela coloca a conta no grupo `prisma-operator`, que libera exatamente as quatro ações de sistema (`system reboot`, `system shutdown`, `system upgrade <versão>` e `system dataplane restart`) e nada mais do que o root faz: nem shell, nem gerenciar contas.

```
configure
 user prisma-web
  role administrator
  operator
  exit
 commit
```

* Um `administrator` **não** é operador só por ser administrador. Uma conta somente leitura de um NOC **pode** ser quem reinicia a caixa.
* `no operator` tira de novo. O `root` não aceita a linha: ele já pode tudo isso por ser root.
* É um grupo do sistema, como os papéis: desativar a conta no sistema tira a permissão junto.
* O grupo `prisma-operator` é criado pelo primeiro commit que dá `operator` a alguém. A partir da 0.150.0 o instalador já o cria.

Quem não tem `operator` recebe a recusa antes de qualquer coisa acontecer, com o motivo e o grupo que libera a ação: `prisma-operator`.

# A consulta de versões é livre

`system upgrade` sem versão só diz qual versão a caixa roda e qual é a mais nova publicada. Não muda nada, então **qualquer conta** pode fazer.

Ela é lida pelo sistema da caixa, porque a rede da VTY termina no backplane (a rede interna da caixa) e não alcança o site de releases. Até a 0.149.25 essa consulta falhava ali para todo mundo.

# Na API

`WhoAmI` diz `can_operate`, e as contas lidas por `GetConfig` trazem `operator`. O que cada papel pode chamar pela API está em [API de gerência (gRPC) — para quem integra](/s/wiki/doc/api-de-gerencia-grpc-para-quem-integra-TCbE6aUHgs).

# Como saber se deu certo

Pela API, `WhoAmI` dessa conta diz `can_operate`, e a conta aparece com `operator` em `GetConfig`.

# Próximo passo

[Uma conta comum precisa alcançar o dataplane](/s/wiki/doc/uma-conta-comum-precisa-alcancar-o-dataplane-KUn8YOm4mq)
