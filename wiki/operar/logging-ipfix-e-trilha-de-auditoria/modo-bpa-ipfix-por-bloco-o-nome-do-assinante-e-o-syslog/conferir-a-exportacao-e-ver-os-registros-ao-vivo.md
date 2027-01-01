# Conferir a exportação e ver os registros ao vivo

Esta página mostra como confirmar que a caixa está mesmo exportando os registros de conexão, e como ver cada registro na hora em que sai.


:::info
**Em poucas palavras:** `show cgnat logging` mostra o estado de cada transporte, o destino e o transbordo. `exporter none` quer dizer que nada sai por UDP, mesmo com `enabled`. `monitor cgnat logging` mostra os eventos de bloco ao vivo, sem atrapalhar a exportação.

:::

# Conferir o estado

```
show cgnat logging       estado da exportação e para onde ela vai
```

## A parte do UDP

* Uma linha `exporter` com endereço é a prova de que existe destino.
* `exporter none` significa que nada sai por UDP, **mesmo com o estado** `**enabled**`. Apagar o destino não desliga a exportação, só a deixa sem para onde ir.
* A linha `sender` diz quem envia o IPFIX sobre UDP e, quando é o dataplane, por quê.

## As partes do TCP e do syslog

Cada uma diz:

* o coletor e se está `connected`, `connecting` ou `disconnected`;
* quanto já foi enviado e quanto está pendente;
* a linha `spill`: bytes no disco, quantos já voltaram ao coletor e quantos foram descartados.

Um transporte desligado aparece como `disabled`.

Acima das duas, uma linha diz quem carrega os fluxos TCP: `TCP streams carried by the log container` (o contêiner de log da caixa), ou `TCP streams carried by the dataplane` quando ele não está no ar.

## O arquivo de transbordo

* A linha `file` de cada transporte diz quantos bytes o arquivo de transbordo tem agora, o teto dele e quanto o teto já recusou.
* A linha `ceiling`, embaixo dela, diz de onde veio o teto (o volume de log, o que fica reservado e quantos transportes o dividem, ou os 256 MB fixos) e quantos dias de coletor fora do ar ele aguenta a 200 mil assinantes.

## O que a caixa confere sozinha

O autoteste de boot também confere isso, e compara duas coisas diferentes: o que a caixa foi mandada fazer e o que o dataplane realmente tem. Se a configuração pede exportação e o dataplane está sem ela, o boot falha e diz qual das duas metades não pegou. Uma configuração recusada é indistinguível de uma que está funcionando quando se olha só para o arquivo.

## Os blocos em uso agora

```
show cgnat logging       estado da exportação
show cgnat blocks        blocos atualmente alocados (e quantos estão presos)
```

`show cgnat blocks` mostra os blocos em uso agora; os registros já exportados estão no coletor.

# Ver os registros ao vivo

`show cgnat logging` mostra contadores. Para ver os próprios registros que a caixa está exportando, um por linha, enquanto acontecem:

```
monitor cgnat logging
```

```
monitor cgnat logging   Ctrl-C to stop
  each block event as the dataplane exports it, at the time its record carries.
  Whether an event reached a collector is not known one by one: the '--' lines
  say what each stream sent.
21:26:05 BOOT      this dataplane has been up since 2026-10-02 21:26:01
21:26:10 ALLOC     100.64.0.5      > 200.150.0.16    1024-17407  pool din
21:26:10 EXHAUSTED 100.64.0.12     no free block in pool din
21:26:12 RELEASE   100.64.0.5      > 200.150.0.16    1024-17407  pool din
21:26:15 -- ipfix-udp 10.0.0.2:4739  by the dataplane:  +7 sent
21:26:15 -- +30 exhaustion repeats held back
```

## Como ler

| Linha | O que significa |
|-------|-----------------|
| `ALLOC` | o assinante recebeu o bloco |
| `RELEASE` | o assinante devolveu o bloco |
| `EXHAUSTED` | pediu e não havia bloco livre; um por assinante a cada 10 segundos, não um por pacote recusado |
| `BOOT` | desde quando este dataplane está no ar |
| `--`  | por transporte, quanto foi enviado, quanto está esperando e quanto se perdeu; sai a cada 10 segundos, só quando algo mudou |

Cada evento traz o IP do assinante, o IP público, a faixa de portas e o pool pelo nome. A hora é a mesma que vai no registro. Quando a caixa conhece a identidade do assinante (login PPPoE ou DHCP), ela aparece logo abaixo.

A tela não sabe se **um** registro específico chegou ao coletor: a exportação conta por transporte, não por registro, e o cabeçalho diz isso.

## Filtros

Podem ser combinados:

```
monitor cgnat logging subscriber 100.64.0.5      só esse assinante
monitor cgnat logging public 200.150.0.16:2000   só quem usa essa porta pública
monitor cgnat logging event release              só um tipo de evento
monitor cgnat logging pool din                   só esse pool
monitor cgnat logging seconds 60                 para sozinho depois de 60 s
monitor cgnat logging raw                        a forma de fio
```

Com `raw`, cada evento sai como o registro IPFIX campo a campo (323 hora, 230 tipo do evento, 8 assinante, 225 IP público, 361/362 portas, 283 pool, 371 identidade) e, se o syslog estiver configurado, a linha RFC 5424 exatamente como o coletor a recebe.

O monitor só lê: não para, não atrasa e não tira nada da exportação. Se ele ficar para trás (um terminal lento, por exemplo), diz quantas linhas não mostrou.

# Sintoma, causa e o que fazer

| Sintoma | Causa provável | O que fazer |
|---------|----------------|-------------|
| `exporter none` com `enabled` | destino UDP apagado | configure `logging udp <coletor> src <origem>` |
| TCP ou syslog em `disconnected`, `spill` crescendo | coletor fora do ar ou inalcançável | restabeleça o coletor; os bytes voltam na reconexão, na ordem |
| `spill` com descartes | arquivo de transbordo no teto | o coletor ficou fora mais tempo do que o teto aguenta: há lacuna de registros |
| Boot falha na exportação | a configuração pede exportação e o dataplane está sem ela | leia qual metade não pegou na mensagem do autoteste |

# Próximo passo

[De onde vem o nome do assinante](/s/wiki/doc/de-onde-vem-o-nome-do-assinante-g8i0ML4fVb)
