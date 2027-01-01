# Quando a caixa para ou cai

Esta página explica o que acontece com os registros de conexão quando a caixa para de forma planejada, quando o coletor está atrasado e quando a caixa cai sem aviso, e como o coletor separa esses casos.


:::info
**Em poucas palavras:** numa parada planejada, a caixa fecha cada bloco com um `natEvent 17`. O que o coletor não conseguir receber na hora vai para um arquivo de transbordo e é entregue depois. Numa queda, nada sai; o **marcador de reinício** (IE 160) permite ao coletor saber que as alocações abertas terminaram ali.

:::

# Por que o reinício importa

A mesma lacuna da liberação aparece no reinício, e por um motivo mais comum que a ociosidade: **todo reboot planejado** deixaria para trás um bloco segurado no instante da parada, sem liberação nenhuma.

* O **pacote de atualização** não passa por aqui: ele troca os arquivos e não reinicia nada. Os blocos do dataplane antigo são fechados quando você o reiniciar, no horário que escolher.
* A **reinstalação pela mídia** passa, porque começa parando a caixa.

# Parada planejada

Uma parada ordenada do dataplane (`system dataplane restart`, `system reboot`, `system shutdown`) **libera todos os blocos antes de sair**. Sai um `natEvent 17` por bloco ainda segurado, em todo transporte ligado, carimbado com o **instante da parada**.

O mesmo vale para um pool apagado, ou trocado por uma mudança de prefixo ou de tamanho de bloco: cada bloco que ele segurava é fechado com um `natEvent 17` no instante da mudança, antes de o pool deixar de saber de quem era.

O instante é o da parada, e não um anterior, de propósito: a caixa não observou o momento em que o bloco deixou de ser usado, e um registro que chutasse esse momento seria um registro inventado.

## Quando o coletor está atrasado na hora da parada

As liberações são escritas no instante da parada, mas o coletor pode não estar pronto para recebê-las todas de uma vez. Dois casos, e o segundo é o comum:

* um coletor lento, ou que parou de ler sem fechar a conexão;
* uma caixa com **muitos blocos segurados**. A parada escreve uma liberação por bloco, de uma só vez, e isso é mais do que cabe no socket em uma passada.

Nos dois casos, os bytes que sobraram **não são perdidos** enquanto houver onde escrever. Eles vão para um arquivo no disco da própria caixa e voltam na próxima conexão com o coletor, na ordem em que foram escritos:

* `/var/log/prisma-routing/ipfix-spill.bin` para o IPFIX sobre TCP;
* `/var/log/prisma-routing/syslog-spill.bin` para o syslog.

São os mesmos arquivos que cobrem um coletor fora do ar, e cada um para no seu teto.

O que isso muda para quem opera:

* Depois de um reboot, parte das liberações pode chegar ao coletor **alguns segundos depois de a caixa voltar**, e não no instante da parada. O carimbo de cada registro continua sendo o instante da parada, que é o que responde a uma ordem judicial.
* Enquanto a exportação por TCP não voltar a conectar, o arquivo fica no disco.
* O estado da exportação mostra, por transporte, quantos bytes foram para o arquivo, quantos já voltaram e quantos foram descartados. Descarte só acontece quando não há onde escrever ou quando o arquivo chegou ao seu teto, e é contado, nunca silencioso. Um descarte na própria parada, quando o contador morre junto com o processo, é dito no registro do sistema com quantos bytes não puderam ser escritos.


:::warning
Uma caixa desligada em definitivo deixa esses registros no arquivo. **Copie o arquivo antes de descomissionar.**

:::

```
show cgnat logging
```


:::info
Medido com o coletor lendo normalmente e 4001 blocos segurados: 70 kB de liberações ainda estavam no buffer de saída no instante em que o processo terminou, cerca de 1500 registros. Todos chegaram ao coletor no reinício seguinte.

:::

# Queda de energia

Uma caixa que perde energia, que é morta pelo kernel por falta de memória ou que entra em pânico **não emite nada**. Não há o que fazer a respeito: não existe instante em que ela poderia ter escrito o registro. As alocações dela ficam abertas.

Por isso a parada ordenada sozinha **não** resolve o problema. Ela fecha os casos que a caixa viu chegando, e deixaria quem lê o log convencido de que toda alocação aberta é uma alocação em vigor, errando justamente nas caixas que caíram.

# O marcador de reinício

Para separar os dois casos, a caixa anuncia **quando esta encarnação do dataplane começou**, num segundo template, no campo `systemInitTimeMilliseconds` (IE 160). A IANA registra esse campo exatamente como *"o instante absoluto da última (re)inicialização do dispositivo IPFIX"*.

Quando o anúncio sai:

* a cada 30 segundos, no UDP;
* uma vez por boot, no começo do fluxo, no TCP e no syslog;
* e mais uma vez logo depois de entregue um transbordo cujo teto descartou registros, já que o anúncio pode ter estado entre eles.

Com isso, uma alocação sem liberação passa a ter três leituras, e não duas:

| O que o coletor tem | Leitura |
|---------------------|---------|
| alocação e liberação | o assinante segurou aquelas portas entre os dois instantes: resposta exata |
| alocação sem liberação, e o valor do marcador **não** mudou depois | **ainda em vigor**: o assinante segura aquelas portas agora |
| alocação sem liberação, e o marcador anunciou um valor **novo** depois | **terminou naquele reinício**: a caixa caiu segurando o bloco e não observou o fim. A resposta honesta é a janela entre o último registro da encarnação anterior e o novo instante de início, não um instante |


:::info
O valor do marcador é **fixado** (*latched*) no início do processo e não é recalculado. O que importa é que ele **mude** quando o processo é substituído; um valor recalculado a cada envio pularia a cada ajuste de relógio e seria lido como um reinício que não houve.

Em compensação, uma caixa cujo relógio ainda estava errado quando o dataplane subiu carrega um valor absoluto errado até ser reiniciada. Ele continua diferente do da encarnação anterior, que é para o que o coletor o lê.

:::


:::warning
**Um coletor que não conhece o IE 160 continua vendo alocações abertas e não consegue distingui-las.** Isso não é defeito da caixa: os registros saem, o segundo template é anunciado junto com o primeiro, e quem decodifica é o coletor. Ao escolher ou configurar um coletor para guarda legal, confirme que ele guarda o `systemInitTimeMilliseconds` por exportador e reprocessa as alocações abertas quando esse valor muda.

:::

# Como saber se deu certo

```
show cgnat logging
```

A linha do marcador aparece no estado da exportação, com o template que o carrega, quantos já saíram e o instante de início desta encarnação.

Se o número de marcadores enviados não sai do zero com a exportação ligada, o coletor não tem como separar os casos acima. Trate como exportação quebrada, não como cosmética.

# Próximo passo

[Verificar que a trilha não foi adulterada](/s/wiki/doc/verificar-que-a-trilha-nao-foi-adulterada-AWtXrQS1QL)
