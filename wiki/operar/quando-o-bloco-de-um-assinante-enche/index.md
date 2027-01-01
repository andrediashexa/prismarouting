# Quando o bloco de um assinante enche

Esta página ajuda o NOC quando um único assinante para de navegar, a caixa está saudável e os vizinhos não sentem nada. Ela mostra como confirmar que o bloco dele encheu, o que fazer e como impedir que um host infectado consuma o pool inteiro.


:::info
**Em poucas palavras:** cada assinante recebe um **bloco de portas** (uma faixa de portas num endereço público, só dele). Se o bloco enche, ele é descartado e o log registra `natEvent 12`. `show cgnat subscriber <ip>` diz qual dos três motivos causou a recusa, e cada motivo pede uma ação diferente.

:::

# O sintoma

Por padrão, um assinante que enche o bloco **é descartado**, e o log registra `natEvent 12`. Isso está correto, mas é ruim para o atendimento:

* o cliente fica sem internet;
* o equipamento não reporta nada de anormal;
* o operador não tem para onde apontar quando o cliente liga.

Muitas vezes o culpado não é o cliente. Um host infectado abre milhares de sessões e esgota o **próprio** bloco. Os vizinhos que dividem o mesmo endereço público não são afetados: é para isso que existe um bloco por assinante. Por isso mesmo o CGNAT leva a culpa por uma infecção que está do outro lado da rede de acesso.

# Descobrir se é isso


1. Consulte o assinante pelo endereço privado dele:

   ```
   show cgnat subscriber 100.64.3.19
   ```
2. Procure a linha de recusas na resposta:

   ```
   sessions 4   refusals: ports 0, session cap 6, rate cap 0
   ```

   Acima dela vêm os blocos que ele segura: endereço público, faixa de portas e quantas estão em uso. Um bloco de extensão vem marcado como tal. Cada contador de recusa diferente de zero ganha, embaixo, uma linha explicando o que ele quer dizer.
3. Veja qual contador subiu. São **três contadores separados, e cada um leva a uma ação diferente**:

| Contador | O que significa | O que fazer |
|----------|-----------------|-------------|
| `ports`  | o bloco do assinante está cheio para aquele protocolo | venda mais portas, ou eleve `max-blocks` (num pool determinístico, isso exige `reserve`) |
| `session cap` | ele está no limite configurado | o limite está funcionando, ou está baixo demais para esse cliente |
| `rate cap` | ele abre sessões mais rápido do que o permitido | normalmente é infecção, não é o cliente |


:::info
Um contador único para os três não responderia nada. A separação é a diferença entre saber que "algo foi recusado" e saber se você vende mais portas, ajusta um limite ou liga para o cliente avisando de uma infecção.

:::

## O caso que os contadores não mostram (pool BPA)

Num pool **BPA** (alocação dinâmica de blocos: o bloco é entregue quando o assinante aparece) existe um caso que nenhum dos três contadores mostra. É o assinante que ainda **não tem bloco** e é recusado porque a fatia do **worker** dele acabou. O worker é o núcleo do processador que trata os pacotes daquele assinante. Isso pode acontecer mesmo com blocos livres na fatia de outro worker.

Para esse assinante, `show cgnat subscriber` mostra na primeira linha qual é o worker dele. Embaixo, em vez da linha de recusas, diz que ele não tem estado vivo: nenhum bloco, nenhuma sessão. `show cgnat blocks` mostra quantos blocos de cada fatia estão em uso. O que o pool garante seja qual for o endereço, e o que fazer nesse caso, está em [Ampliar capacidade sem derrubar assinantes](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u).

## Achar quem está perto do limite antes de alguém ligar

```
show cgnat top
```

Ele lista os assinantes mais carregados, com as portas em uso de cada um, por exemplo `3/512`. O número é o do protocolo mais cheio, porque TCP e UDP têm, cada um, todas as portas do bloco. As colunas `tcp` e `udp` mostram os dois.

# O que fazer depois: as páginas deste assunto

| Página | O que ela responde |
|--------|--------------------|
| [Quantos estão perto do limite: o histograma e o alarme](/s/wiki/doc/quantos-estao-perto-do-limite-o-histograma-e-o-alarme-4siHfbL6Uz) | É um cliente infectado ou o pool está mal dimensionado? Como ser avisado antes da exaustão? |
| [Blocos estendidos e a reserva](/s/wiki/doc/blocos-estendidos-e-a-reserva-22l6FtiWLG) | Como dar um segundo bloco a quem encheu, e por que o pool determinístico precisa de `reserve` |
| [Começar pequeno e crescer só quem precisa](/s/wiki/doc/comecar-pequeno-e-crescer-so-quem-precisa-zGuyvixufZ) | Como combinar `block-size`, `max-blocks` e `initial-allocation` para atender perfis diferentes |
| [Onde os blocos extras caem](/s/wiki/doc/onde-os-blocos-extras-caem-wFAlv4N7BQ) | Pareamento de endereço e `block-stride` |
| [Limites por assinante](/s/wiki/doc/limites-por-assinante-xGMs42dstU) | `max-sessions` e `max-session-rate`, e o que eles não recusam |

# Como saber se deu certo

```
show cgnat subscriber <ip do assinante>
show cgnat top
```


:::success
As três recusas em zero e o assinante longe do total do bloco: o problema não está aqui. Se `rate cap` sobe sozinho, você achou uma infecção antes de o cliente ligar.

:::

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) - `max-blocks`, `reserve`, `initial-allocation`, `block-stride`, `max-sessions` e `max-session-rate`
* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb) — os assinantes perto do limite e as recusas, vistos pela NMS
* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s) — escolher `block-size` para que isso seja raro
* [Ampliar capacidade sem derrubar assinantes](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u) — quando o pool inteiro, e não um assinante, está no limite
