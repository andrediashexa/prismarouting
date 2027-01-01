# PPPoE: onde a caixa aceita PPPoE

Esta página explica duas proteções do dataplane: a caixa só atende PPPoE nas portas de acesso, e um MAC fica preso à porta onde já tem sessão. Leia quando um CPE não recebe resposta ou quando há CPEs com MAC repetido.


:::info
**Em poucas palavras:** PPPoE que chega pelo uplink ou por uma porta `inside` é descartado em silêncio e contado. Um MAC que já tem sessão numa porta é recusado nas outras até a sessão acabar.

:::

# Só nas interfaces de acesso

Um PADI (o primeiro pedido do CPE procurando concentrador), ou qualquer quadro PPPoE, que chega por uma interface que não está no bloco `pppoe` é descartado no dataplane e contado. Exemplos: o uplink, uma porta `inside` do CGNAT. Ninguém responde.

Antes dessa proteção, um CPE do lado errado da caixa recebia PADO e podia abrir sessão.

# Um MAC pertence à porta onde está a sessão dele

Se o mesmo MAC aparece em duas interfaces de acesso (um CPE clonado, ou duas OLTs com o mesmo endereço), a caixa **mantém a sessão que já existe**. Ela recusa, e conta, a descoberta e o controle desse MAC vindos da outra porta enquanto a sessão estiver viva.

A outra porta pode discar quando:

* o assinante desliga na primeira porta (o PADT dele); ou
* passam 60 s do último sinal de vida da sessão (o mesmo tempo em que o plano de controle a daria como morta).

Sem isso, as duas sessões existiam juntas e cada quadro de controle ia para a porta que tinha falado por último: um assinante recebia o controle da sessão do outro.


:::info
Dois assinantes **diferentes** com o mesmo MAC em duas portas não são atendidos ao mesmo tempo: o dataplane identifica a sessão pelo MAC e pelo número da sessão, sem a porta. O primeiro fica; o segundo espera.

:::

# Como ver o que foi recusado

```
prisma> show pppoe summary
```

O que foi recusado está no `show bpa pppoe-access` do dataplane, em duas linhas, `discovery` e `session`, cada uma com:

* quantos quadros passaram;
* quantos chegaram por uma interface que não é de acesso (`not-access`);
* quantos traziam um MAC que pertence a outra porta (`held`).

# Ver também

* [PPPoE: sessões, histórico e registro](/s/wiki/doc/pppoe-sessoes-historico-e-registro-CGJk9noa0f) — a página que reúne este assunto
* [PPPoE: as declarações do bloco pppoe](/s/wiki/doc/pppoe-as-declaracoes-do-bloco-pppoe-mobTJsOZ8X) — como declarar as interfaces de acesso
