# show log: o que aconteceu na caixa

Como ler o histórico de eventos da caixa. Esta página faz parte de [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4).

## O que aconteceu na caixa: `show log`

Um registro só, da caixa inteira, escrito por quem age — a VTY, a API, o host — e nunca copiado do journal. Por isso as linhas de rotina que enchem o journal (`door: uid 1000: hostname -> 0` a cada 2 s, o timer do `commit confirmed` que não tem nada a fazer) não aparecem aqui. Fica em `/var/log/prisma-routing/events.log`, no volume de registros: sobrevive a reboot e a atualização, e tem tamanho limitado (dois arquivos de 256 KiB, o mais antigo sai).

```
prisma> show log
prisma> show log last 20
prisma> show log since 2h
prisma> show log since 2026-10-05
prisma> show log severity warning
prisma> show log source dataplane
prisma> show log since 1d source vty | match rollback
prisma> show log kind bgp
prisma> show log kind link since 1h
```

Sem `last` nem `since`, os últimos 50. `since` aceita `30m`, `1h`, `2d`, `1w` ou uma data ISO (`2026-10-05`, `2026-10-05T14:00`; sem fuso é o fuso da caixa). `severity` é `error`, `warning`, `notice` ou `info` e mostra aquele nível e os mais graves. `source` é `vty`, `api`, `host`, `dataplane` ou `routing` — quem viu. `kind` é o que o evento é: `commit`, `rollback`, `confirm`, `confirm-expired`, `asked`, `start`, `boot`, `upgraded`, e, desde a 0.152.0, `link`, `transceiver`, `bgp`, `bfd`, `pool`, `collector`, `login`, `settings` e `gave-up`; com PPPoE, `exit` (o plano de controle PPPoE parou, com o motivo), `radius` (um servidor RADIUS fora, e de volta) e `trail` (a cabeça da trilha de sessões PPPoE, mandada para fora da caixa). Um evento mais largo que o console dobra, com a continuação recuada, como toda linha que a VTY imprime: a primeira linha leva a hora, o nível, a origem e o começo da frase, e é por ela que o `| match` acha o evento. `source` e `severity` escolhem eventos inteiros.

O que ele registra hoje:

| Evento | Exemplo |
|--------|---------|
| commit, com comentário e janela de confirmação | `configuration committed: first pool (by ana, from ssh 192.0.2.7)` |
| rollback aplicado | `rollback to revision 1 committed (by ana, from ssh 192.0.2.7)` |
| `commit confirmed` confirmado ou vencido | `a commit confirmed 1 was not confirmed in time: the configuration before it was put back (from the box)` |
| reinício, atualização, reboot e desligamento pedidos | `system dataplane restart asked (by ana, from ssh 192.0.2.7)` |
| atualização concluída | `upgraded from 0.151.13 to 0.151.14 (from the box)` |
| o boot | `the box booted; the reason recorded: system reboot by ana` |
| cada partida do dataplane e do roteamento, **com a causa** | `the dataplane started again: system dataplane restart asked by ana from ssh 192.0.2.7` |

**A causa de um reinício é registrada antes do reinício.** Quem pede (`system dataplane restart`, `system upgrade`, `system reboot`, pela VTY ou pela API) escreve o pedido primeiro; quando a caixa vê o dataplane ou o roteamento de pé de novo, ela procura o pedido mais recente antes daquela partida. Sem pedido, e longe do boot, a partida sai como `unexpected`, em nível `warning`: **ninguém pediu**, e é isso que vale investigar (`/var/log/prisma-routing/why-the-dataplane-stopped` costuma dizer o resto). Uma caixa que acabou de chegar à 0.151.14 não sabe a causa das partidas anteriores a ela, e não inventa.

**O que a caixa vê acontecer (desde a 0.152.0).** Um vigia no host (`prisma-routing-events-watch.service`) lê o estado da própria caixa a cada 10 s e registra o que mudou desde a leitura anterior — nunca uma linha de log:

| Tipo (`kind`) | Exemplo |
|-------------|---------|
| `link`: enlace de uma porta, dizendo se não foi administrativo e quantas sub-interfaces caíram junto | `interface memif1/0: link down, administratively up: the wire or the far end; its 1 sub-interface(s) with it` |
| `link`: `shutdown` numa porta ou sub-interface | `sub-interface memif1/0.100 is administratively down: shut down by configuration` |
| `transceiver`: módulo inserido, removido, trocado; RX ou temperatura além de um limiar, e de volta | `memif1/0: rx power -19.00 dBm, below its low warning (-18.01 dBm)` |
| `bgp`: sessão Established, ou saindo dela com o motivo do FRR | `BGP session with 10.9.0.2 (AS 65001) left Established: BGP Notification received: Cease/Administrative Shutdown ('maintenance window')` |
| `bfd`: sessão de pé ou caída, com o diagnóstico do bfdd | `BFD session with 10.9.0.2 (on veth-a) down: control detection time expired` |
| `pool`: pool CGNAT sem blocos (uma vez, enquanto recusar), e com blocos livres de novo | `CGNAT pool small ran out of blocks: 1 request(s) for a block refused since the last reading, 4 of 4 blocks in use` |
| `collector`: a exportação de log do CGNAT perdeu ou alcançou o coletor | `the CGNAT log export (syslog) lost its collector 198.51.100.3:601: connecting` |
| `login`: login (por quem, de onde, na VTY ou num shell), logout, login com senha errada | `failed login as noc (from ssh 127.0.0.1)` |
| `settings`: as configurações de SNMP e da API aplicadas ou recusadas por um commit | `the SNMP settings were refused: ...` |
| `gave-up`: o dataplane abandonado, as placas devolvidas ao Linux, ou um `system dataplane restart` que não terminou | `system dataplane restart did not finish: the saved configuration did not load in 180 s` |
| `start` e `exit` do plano de controle PPPoE (`component` `bng`): cada partida com a causa, cada saída com o código ou o sinal | `the PPPoE control plane (prisma-bng) exited with code 1: accel-pppd was killed by signal 9 (KILL)` |
| `radius`: um servidor RADIUS que o plano de controle PPPoE deu como fora, e de volta | `RADIUS server 192.0.2.10 failed: it did not answer, and accel-ppp uses the others for its dead-time` |

Uma porta que fica caindo e voltando não enche o registro: quatro mudanças em 5 minutos saem uma a uma; dali em diante são contadas, e sai uma linha por janela de 5 minutos — `interface X flapped 37 times in 5 min, not each recorded; it is now link up`. Uma rajada de senhas erradas do mesmo endereço, igual. No primeiro minuto depois de o dataplane ou o FRR partir, nada disso é comparado: o reinício já é um evento, e as portas voltando são o reinício. Os logins vêm de `/var/log/wtmp` e `/var/log/btmp`, os registros que o sshd e o login(1) já escrevem; as placas que ficam com o Linux (a de gerência, uma porta sobrando) também são vigiadas — o link delas e o módulo, quando há um — e aparecem como `interface <placa> (held by Linux)`, origem `host`.

**O que já estava errado quando o vigia começou (desde a 0.152.2).** O vigia registra mudanças, então uma condição que já existia quando ele subiu nunca era dita — foi o caso de uma porta com o RX abaixo do aviso antes de o vigia rodar pela primeira vez. Agora a primeira leitura de cada boot também diz o que **está** errado, uma vez, no presente: uma porta ligada e sem enlace, um módulo além de um aviso ou alarme, uma sessão BGP ou BFD configurada que não está de pé, um pool sem blocos recusando, um coletor da exportação CGNAT não alcançado.

```
2026-10-07 00:04:12  warning  dataplane  standing at start: enp1s0: rx power
    -14.79 dBm, below its low warning (-13.00 dBm)
```

Reiniciar o vigia no mesmo boot não repete nada (o arquivo de estado guarda o que já foi dito); o próximo boot diz o que estiver errado então. O que está bem não é anunciado. Uma sessão BGP só entra depois de o FRR estar de pé há 3 minutos, para não chamar de problema a sessão que ainda está subindo.

**Acompanhar ao vivo:** `**monitor log**`**.** O registro conforme é escrito, uma linha por evento, até Ctrl-C, com os mesmos filtros do `show log`:

```
prisma> monitor log
prisma> monitor log severity warning
prisma> monitor log kind bgp last 5
```

`severity`, `source` e `kind` escolhem o que é acompanhado; `last` e `since` o que é mostrado antes. Sem nenhum dos dois, começa agora. `seconds <n>` para sozinho depois desse tempo. Um evento que chega depois da própria hora — a partida do dataplane, que o host registra quando a vê; um login, com a hora do wtmp — aparece quando chega, com a hora dele.

**Mandar para um syslog:** `**system**` **>** `**logging**`**.** O registro vai para até quatro coletores syslog (RFC 5424, UDP ou TCP), cada um com o nível mínimo; quem manda é o próprio vigia, a partir do `events.log`, que serve de fila: um coletor TCP que caiu recebe o que esperou quando volta, sem perder e sem repetir. Veja a configuração em [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) e o passo a passo em [Mandar o log de eventos da caixa para o syslog do NOC](/s/wiki/doc/mandar-o-log-de-eventos-da-caixa-para-o-syslog-do-noc-N2uzxgzpZX). **Não é a exportação de registros do CGNAT** (`nat` > `cgnat` > `logging`), que é o registro de quem usou qual porta pública, para ordem judicial: são duas configurações e dois fluxos separados, e devem ir para coletores diferentes.

O `show logging` continua sendo o do FRR: a configuração de log de cada daemon de roteamento.

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a página que reúne este assunto
