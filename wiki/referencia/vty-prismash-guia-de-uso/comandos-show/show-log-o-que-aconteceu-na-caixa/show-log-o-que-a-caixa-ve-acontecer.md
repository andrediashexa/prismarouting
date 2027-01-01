# show log: o que a caixa vê acontecer

Esta página mostra os eventos que a própria caixa observa: enlaces, módulos, sessões, pools, coletores e logins. Use para saber quando uma porta caiu, quando uma sessão BGP saiu ou quando um pool ficou sem blocos.


:::info
**Em poucas palavras:** desde a 0.152.0, um vigia no host lê o estado da caixa a cada 10 s e registra o que mudou desde a leitura anterior. Desde a 0.152.2, a primeira leitura de cada boot também diz o que **já está** errado.

:::

# Como o vigia funciona

Um vigia no host (`prisma-routing-events-watch.service`) lê o estado da própria caixa a cada 10 s e registra o que mudou desde a leitura anterior. Ele nunca copia uma linha de log.

Exemplo de consulta:

```
prisma> show log kind link since 1h
```

Mostra as mudanças de enlace da última hora.

# Os tipos de evento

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

**Como ler um evento** `**link**`**:** `link down, administratively up` quer dizer que a configuração está de pé e o problema é o cabo ou o outro lado. `administratively down` quer dizer que alguém deu `shutdown`.

# O que não enche o registro

* **Porta que fica caindo e voltando:** quatro mudanças em 5 minutos saem uma a uma. Dali em diante são contadas, e sai uma linha por janela de 5 minutos: `interface X flapped 37 times in 5 min, not each recorded; it is now link up`.
* **Rajada de senhas erradas** do mesmo endereço: igual.
* **Logo depois de uma partida:** no primeiro minuto depois de o dataplane ou o FRR partir, nada disso é comparado. O reinício já é um evento, e as portas voltando são o reinício.

# De onde vêm alguns eventos

* Os logins vêm de `/var/log/wtmp` e `/var/log/btmp`, os registros que o sshd e o login(1) já escrevem.
* As placas que ficam com o Linux (a de gerência, uma porta sobrando) também são vigiadas: o link delas e o módulo, quando há um. Elas aparecem como `interface <placa> (held by Linux)`, origem `host`.

# O que já estava errado no boot

Desde a 0.152.2. O vigia registra mudanças, então uma condição que já existia quando ele subiu nunca era dita. Foi o caso de uma porta com o RX abaixo do aviso antes de o vigia rodar pela primeira vez.

Agora a primeira leitura de cada boot também diz o que **está** errado, uma vez, no presente:

* uma porta ligada e sem enlace;
* um módulo além de um aviso ou alarme;
* uma sessão BGP ou BFD configurada que não está de pé;
* um pool sem blocos recusando;
* um coletor da exportação CGNAT não alcançado.

```
2026-10-07 00:04:12  warning  dataplane  standing at start: enp1s0: rx power
    -14.79 dBm, below its low warning (-13.00 dBm)
```

Como ler: `standing at start` marca uma condição que já existia quando o vigia começou.

* Reiniciar o vigia no mesmo boot não repete nada: o arquivo de estado guarda o que já foi dito. O próximo boot diz o que estiver errado então.
* O que está bem não é anunciado.
* Uma sessão BGP só entra depois de o FRR estar de pé há 3 minutos, para não chamar de problema a sessão que ainda está subindo.

# Próximo passo

* [show log: ao vivo e no syslog](/s/wiki/doc/show-log-ao-vivo-e-no-syslog-o759BtYbA5) — acompanhar e mandar para fora
