# Os demais comandos show

Os comandos `show` que não têm página própria, em ordem alfabética de assunto. Esta página faz parte de [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4).

## `show` — restante

| Comando | Mostra |
|---------|--------|
| `show configuration` | a configuração candidata; no modo operacional, onde não há candidata, a que está em vigor |
| `show configuration compare` | diferenças da candidata contra a configuração em vigor, ou `no differences` |
| `show configuration pending` | o que o arquivo salvo tem para uma placa que a caixa não tinha no boot, e que ficou esperando por ela (ver *Commit, rollback e save*) |
| `show running-config` (ou `show run`) | a configuração em efeito, CGNAT e roteamento |
| `show running-config interface <nome>`, `show configuration interface <nome>` | só o bloco de uma interface, no que está em efeito ou na candidata (abaixo) |
| `show this` | a configuração do nível em que você está (acima) |
| `show rollback` | revisões commitadas disponíveis, com data e comentário |
| `show interface [<nome>]` (ou `show interfaces`) | as interfaces do dataplane; com o nome, uma interface em detalhe, com os contadores |
| `show interface terse`, `description`, `utilization` | as três leituras de interface descritas acima |
| `show interface drops` | por que cada interface descartou o que descartou, com o que nenhum contador explica (acima) |
| `show interface transceiver`, `show interface <nome> transceiver` | o módulo de cada porta: identidade, temperatura, tensão, bias, potências de TX e RX e os limites do módulo (acima) |
| `show hardware` | as placas de rede físicas da caixa, com endereço PCI, driver, enlace e **qual delas carrega a rota padrão** |
| `show lacp` | os bundles LACP: cada membro e se ele está no bundle |
| `show tunnel [<túnel>]` | os túneis: tipo, pontas, tabelas, MTU, MSS, e se cifram — GRE e IPIP aparecem como `NOT ENCRYPTED` |
| `show system cpu` | quais núcleos fazem o quê: o configurado e o que está em vigor |
| `show system cpu cores` | cada CPU lógica, uma por linha: soquete, núcleo, nó NUMA, irmãos de HT, o plano que ela serve neste boot (plano de controle, thread principal, worker N ou nenhum) e quanto ela está ocupada, com o steal à parte, medido em um segundo. Uma CPU onde uma thread do VPP faz polling marca `polling` — ela aparece perto de 100% ocupada não importa o que encaminhe — e, num worker, o busy do próprio VPP ao lado, que é a carga de verdade |
| `show system memory` | a RAM por papel: o configurado e o que está em vigor |
| `show system hardware` | os ajustes das placas: os módulos SFP+ que o `ixgbe` não lista e o anel de recepção e de transmissão, com o que a placa instalada aceita; o configurado, que vale a partir do próximo boot, e o que este boot tem |
| `show system management` | em qual VRF está a gerência da caixa: o configurado e o que o host tem em vigor — as regras, os serviços que atendem naquela VRF e as interfaces nela; o passo a passo está em [Gerência numa VRF própria](/s/wiki/doc/gerencia-numa-vrf-propria-J762fuX62R) |
| `show system load [seconds <1-60>]` | quão carregado está o encaminhamento, por worker do dataplane, numa janela de alguns segundos (5 por padrão): pacotes por segundo, vetores por chamada, voltas por segundo e a fração de ocupação; nomeia o worker mais ocupado, que é o limite da caixa, e dá o **piso** do que ele ainda carrega (pps sobre ocupação — o custo por pacote cai com a carga, então ele carrega mais que isso; abaixo de 5% de ocupação não estima). Mostra as perdas das placas na janela (`rx-miss`, `rx-no-buf`, `tx-error`) e o uso do pool de buffers. Não zera nenhum contador |
| `show traffic by-set` | o tráfego contado por conjunto de prefixos que o cliente da API definiu (por exemplo, um conteúdo): bytes de download e de upload de cada conjunto e a parte de cada um no total, e o que não está em nenhum conjunto (`other`), para que as partes somem 100%. O prefixo mais longo vence. Conta nas interfaces em que o CGNAT roda, antes de ele trocar um endereço |
| `show system tuning advice [seconds <1-60>] [host-topology]` | o ajuste desta caixa julgado pelo que ela tem e mede numa janela de alguns segundos (5 por padrão): cada achado com a medida, o limite e o porquê, e o que mudar, na caixa e — numa máquina virtual — no host. Não muda nada |
| `show system logging` | para onde vai o registro de eventos da caixa: cada destino syslog configurado em `system` > `logging` e se o vigia está conseguindo entregar (`sending`, `not reached: <motivo>`), com quantos eventos já mandou |
| `show system uptime` | desde quando a caixa, o dataplane (VPP) e o roteamento (FRR) estão no ar, o motivo do último boot quando foi registrado (`system reboot by <conta>`; senão `not recorded`) e quando a versão foi instalada. Um dataplane mais novo que a caixa aparece como `restarted after the boot`, e desde a 0.151.14 a linha `started by:` diz **por quê**, como a caixa registrou: o boot, um `system dataplane restart`, uma atualização, ou `nothing recorded: unexpected` quando nada na caixa pediu |
| `show version` | versões do Prisma Routing, do VPP e do FRR, **qual build o dataplane carregado é**, **quais daemons de roteamento estão rodando** e uma linha `uptime` com o tempo da caixa e do dataplane |
| `show license` | a licença do software: livre (GPL-3.0-or-later), sem chave a comprar nem licença para rodar, onde está o código e o link para quem quiser fazer uma doação ao mantenedor |
| `show route [verbose] [<prefixo>]` | a tabela que encaminha (acima) |
| `show bgp summary` | uma linha por sessão BGP, com o que chegou à tabela que encaminha |
| `show bgp neighbor <vizinho>` | uma sessão em detalhe; com `received-routes`, o que o vizinho mandou antes da política de entrada |
| `show bgp ...` | o restante do BGP (repassado ao FRR) |
| `show ospf neighbor`, `show ospf interface` | as adjacências OSPF e o que cada interface acredita (acima); `show ip ospf ...` chega ao mesmo lugar |
| `show isis adjacency`, `show isis interface` | o mesmo para o IS-IS |
| `show bfd peers` | cada sessão BFD em duas linhas: onde roda, o estado, há quanto tempo, o intervalo, o tempo de detecção, o diagnóstico e quantas vezes caiu |
| `show bfd peer <endereço>` | as sessões com aquele vizinho em detalhe: os timers dos dois lados, o eco, os pacotes e as contagens de subida e queda |
| `show policy [<política> \| route <prefixo> [vrf <nome>]]` | as políticas de roteamento, os terms de cada uma e onde estão aplicadas; com o nome, a política inteira e quantas rotas cada term casou em cada lugar onde ela está aplicada; com `route`, qual política decidiu uma rota em cada lugar por onde ela passou |
| `show nat64 pool`, `show nat64 subscriber <endereço-IPv6>`, `show nat64 translation <endereço-público> <porta>` | as perguntas do `show cgnat`, só para o NAT64 (acima) |
| `show pppoe sessions` | uma linha por sessão PPPoE: id, usuário, endereço, limite de banda, há quanto tempo |
| `show pppoe session <id>` | uma sessão inteira: MAC, tráfego, limite e os contadores dos policers |
| `show pppoe summary` | o plano de controle PPPoE, as contagens de sessão, a trilha de sessões e o estado de cada servidor RADIUS |
| `show pppoe history [user <nome>] [address <endereço>] [session <id>] [at <tempo> \| since <tempo>] [last <n>]` | a trilha de sessões: quem teve qual endereço interno, de quando a quando; `show pppoe history verify` confere o encadeamento de hashes dela |
| `show aaa radius dictionary` | o dicionário RADIUS do Prisma Routing (vendor 67033), para instalar no servidor RADIUS |
| `show snmp mib` | a PRISMA-ROUTING-MIB, com o número de empresa que esta caixa serve, para carregar no NMS |
| `show snmp zabbix-template` | o template do Zabbix 7.0 para esta caixa, com o número de empresa preenchido, para importar |
| `show ip ...` | informação de IP (repassado ao FRR) |
| `show ip interface` | interfaces como o FRR as enxerga |
| `show log [last <n>] [since <tempo>] [severity <nível>] [source <origem>] [kind <tipo>]` | **o que aconteceu na caixa**, o mais novo por último: commits, rollbacks, `commit confirmed` vencido, atualização, reboot e reinício pedidos (por quem e de onde), cada partida do dataplane e do roteamento com a causa, e o que a caixa vê acontecer — enlaces, módulos, sessões BGP e BFD, pool esgotado, coletor de log, logins. Veja abaixo |
| `show logging` | a configuração de log de cada daemon de roteamento, como o FRR a informa — não o que aconteceu; isso é `show log` |

O que não é respondido pela própria caixa é repassado ao `vtysh` do FRR, então a sintaxe completa do FRR vale depois da primeira palavra.

### `show system load`

O CPU não diz quanto falta para o limite: um worker do VPP fica em *polling* e lê 100% mesmo parado. O que diz é o que ele faz a cada volta: quantos pacotes leva por chamada (`vectors/call`, perto de 1 parado e até 256 no limite) e que fração do seu tempo vai para o grafo de encaminhamento (`busy`). O limite da caixa é o do worker **mais ocupado**, não a soma: o CGNAT prende cada assinante ao worker que é dono do seu bloco.

```
prisma> show system load seconds 10
forwarding load, measured over 10.0 s (no counter cleared)
  worker      pps in  vectors/call     loops/s    busy
  0               29          1.62     2223474    0.1%
  1              290          1.36     2252894    0.4%
  busiest: worker 1, 0.4% busy, 290 pps in
  headroom: not estimated, the busiest worker is under 5% busy
    at this load a packet costs far more than it does under load, so
    pps over busy would mean nothing; the ceiling is measured on the bench
  bench reference: one worker flat out, graph only (lab/ceiling.sh), does
    808 at 1500 B, 1100 at 512 B, 1513 at 64 B, in kpps. The same run in the
    first production VM (hyperthreads, a busy host) gave 130 to 190 at
    1500 B: plan with that figure, not the bench's
buffers  20667 of 430184 in use (4.8%)
```

Com pouco tráfego a caixa **não estima**: com um pacote por chamada cada pacote custa de 10 a 50 vezes o que custa sob carga, e o quociente não significaria nada. Acima de 5% o número que aparece é um piso. O teto de verdade se mede no laboratório e não se lê do tráfego ao vivo. Abaixo do bloco, a **referência da bancada** diz quanto um worker encaminha a toda velocidade, só pelo grafo do CGNAT, por tamanho de quadro: é a medida de uma CPU de laboratório. Medida dentro da primeira VM de produção, a mesma prova deu de 130 a 190 mil pacotes por segundo por worker a 1500 bytes, de quatro a seis vezes menos: o número para planejar é o da VM, não o da bancada.

### `show traffic by-set`

Mostra **quanto do tráfego é de cada conteúdo**. Quem define os conjuntos é o cliente da API (`SetPrefixSets`): cada conjunto tem um nome e seus prefixos IPv4 e IPv6, e a caixa conta, para cada pacote que passa pelas interfaces onde o CGNAT roda, em qual conjunto está o endereço **do outro lado** — a origem para o que chega (download), o destino para o que sai (upload) — e soma os bytes. Quando dois conjuntos se sobrepõem, vale o prefixo mais longo; o tráfego que não está em nenhum conjunto aparece como `other`, de modo que as partes somam 100%. A caixa **guarda o último envio aceito** e o recarrega sozinha depois de um restart do dataplane ou de um reboot, e registra um evento (`prefix sets restored ...`); um `SetPrefixSets` vazio desliga a contagem e apaga o que foi guardado.

```
prisma> show traffic by-set
traffic by set (CGNAT interfaces, counted before translation)
  set                      prefixes        down   share          up   share
  YouTube                      3200      3.0 TB   71.4%      1.0 GB    8.7%
  Netflix                      2100      1.0 TB   23.8%    500.0 MB    4.3%
  other                                200.0 GB    4.8%     10.0 GB   87.0%
  down = the packet's source is in the set, up = its destination is;
  bytes from the IP header on, since the sets were loaded
```

Os contadores só crescem desde que os conjuntos foram carregados; as taxas e as janelas (1 h, 24 h, 7 dias) são de quem lê. O que a caixa **não** guarda: nada por assinante, nenhum registro de fluxo. Os conjuntos ficam na memória do dataplane: um reinício do dataplane os perde, e quem os enviou precisa enviar de novo. Sem conjuntos carregados a caixa diz `no prefix sets loaded` e nenhum pacote passa por esse trabalho.

### `capture`

Captura **os pacotes de um assinante** por segundos ou minutos, para ver o que o tráfego do cliente realmente faz (por exemplo, se a porta de um jogo é uma que o CGNAT consegue manter). `capture <A.B.C.D> [packets <n>] [seconds <n>] [port <n>] [proto udp|tcp|icmp] [snaplen <n>] [file <caminho>]`: o endereço é o **interno** do assinante, um host e nunca uma rede. Também está na API (`StartCapture`, `GetCapture`, `StreamCapture`, `AnalyzeCapture`), para o prisma-web.

```
prisma> capture 100.64.0.5 seconds 30
capture 1: running
  subscriber  100.64.0.5
  packets     0 kept of at most 20000, 0 dropped by a full ring
  keeps       the first 96 bytes of each packet, no more
  asked by    ana
  capturing; Ctrl-C ends it early
capture 1: ended (its bounds were reached)
  subscriber  100.64.0.5
  packets     9 kept of at most 20000, 0 dropped by a full ring
  keeps       the first 96 bytes of each packet, no more
  asked by    ana

  port         out     in  remotes  remote ports     reading
  udp/3074       6      3        1  30000            both-ways

  both-ways: it sends from the port and receives on it; inbound-first:
  the remote reached it before it sent; receive-only / send-only: one way.
```

Cada pacote é guardado dos **dois** lados do CGNAT: o upload antes de ele trocar o endereço, o download depois, de modo que o que você lê é o que a própria máquina do cliente vê. Termina no número de pacotes (200.000 no máximo), nos segundos (120 no máximo) ou com Ctrl-C, e imprime uma linha por porta: pacotes de saída e de entrada, quantos remotos, as portas deles e uma **leitura** - `both-ways`, `inbound-first` (o remoto chegou à porta antes de o cliente enviar por ela), `receive-only` ou `send-only`. Com `file <caminho>` grava o pcap (`tcpdump -r`, Wireshark; modo 600).

O que ela **não** faz, de propósito: guarda **os cabeçalhos e os primeiros 96 bytes** de cada pacote (até 256 com `snaplen`), nunca o resto do conteúdo; é só para **administradores**, e cada início, parada e remoção fica no log da caixa com quem pediu; **uma captura por vez**; é recusada, ou parada, se o worker mais ocupado passar de 70%; e o plano de dados a encerra no prazo mesmo que o plano de controle tenha morrido. Captura só IPv4 (o IPv6 é encaminhado, não traduzido), e pedir por endereço público e porta ou pelo nome do cliente não está nela.

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a página que reúne este assunto
