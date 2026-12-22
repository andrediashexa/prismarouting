# Comandos show

O que cada `show` do `prismash` responde, como filtrar a saída e como ler as telas que mais importam numa investigação. Para quem opera a caixa e precisa saber qual comando responde a pergunta que tem na mão.

Os comandos `show` funcionam nos modos operacional **e** de configuração, em qualquer nível.

## `show cgnat`

As quatro primeiras respondem a pergunta de um operador em vez de reportar um contador. Todas tiram a resposta do **dataplane**, e todas são respondidas aqui: um operador que precisasse descer até a linha de comando do dataplane para diagnosticar seria um operador para quem esta VTY é decoração.

| Comando | Argumento | Responde |
|---------|-----------|----------|
| `show cgnat subscriber` | `<endereço-interno>` | tudo sobre um assinante |
| `show cgnat translation` | `<endereço-público> <porta> [at <tempo>]` | quem estava atrás de um endereço público e porta; com `at`, num instante passado |
| `show cgnat top` | `[<n>]`   | assinantes mais próximos de esgotar seus blocos |
| `show cgnat drops` |           | por que pacotes não passaram |
| `show cgnat pool` | `[<pool>]` | pools configurados, a capacidade de cada um e a distribuição de quanto os assinantes usam do próprio bloco; com o nome, um pool só, mais o que ele traduz e para onde, e de qual prefix-list cada lado veio |
| `show cgnat session` |           | sessões ativas por thread |
| `show cgnat memory` |           | a memória do CGNAT: quanto o heap tem, quanto está em uso, quantas sessões ainda cabem e o valor dado |
| `show cgnat blocks` |           | blocos alocados em `mode bpa`, e quantos um encaminhamento de porta prende |
| `show cgnat logging` |           | estado da exportação dos eventos de bloco: UDP, TCP e syslog |
| `show cgnat identity` |           | quantas identidades de assinante a caixa tem e quando as leu — nunca uma identidade em si |
| `show cgnat history` |           | trilha datada de configuração |
| `show cgnat history verify` |           | confere o encadeamento de hashes da trilha e nomeia a primeira entrada que não bate |
| `show cgnat alg` |           | quais ALGs o dataplane tem ligados, por pool |
| `show cgnat forward` | `[<pool>]` | os encaminhamentos de porta que o dataplane tem |
| `show cgnat ha` | `[peer <arquivo>]` | se esta caixa e o par mapeiam os assinantes do mesmo jeito; sem `peer`, compara com a cópia da configuração do par guardada na caixa |

`show cgnat translation` é o comando que responde uma ordem judicial: dado um IP público, uma porta e um instante, quem era o assinante.

`at <tempo>` pede a resposta para um instante passado, escrito como o `since` do `show log` (`2026-10-05T14:00`, ou `2h` para trás de agora). Só vale onde a resposta é a fórmula — um pool determinístico, fora da reserva —, porque a fórmula vale para qualquer instante; para um bloco BPA ou da reserva a caixa recusa o `at` e diz onde está o passado: o log de blocos dá o endereço interno, e `show pppoe history address <a> at <tempo>` a sessão. Numa caixa com PPPoE, a resposta traz embaixo a sessão PPPoE que tinha aquele endereço interno, agora ou no instante pedido.

`show cgnat` responde pelo dataplane inteiro, NAT44 e NAT64 juntos. Para as perguntas só do NAT64 há `show nat64 pool`, `show nat64 subscriber <endereço-IPv6>` e `show nat64 translation <endereço-público> <porta>`: cada uma recusa o que não é NAT64 e diz qual `show cgnat` responde.

`show cgnat history` é o outro lado disso no modo determinístico — qual configuração estava em vigor naquela data, e quem a colocou lá. `show cgnat history verify` é o que prova que essa trilha não foi alterada depois: é a conferência a rodar antes de entregar uma resposta, e antes de apagar o disco de uma caixa.

### `show cgnat alg` e `show cgnat forward`: o que o dataplane tem, não o que o arquivo diz

As duas respondem uma pergunta diferente da que o `show configuration` responde. O arquivo diz o que foi pedido; estas dizem o que a caixa está fazendo, e as duas coisas se separam em silêncio.

```
prisma> show cgnat alg
provider-a
  ftp    on   FTP PORT/EPRT and the 227/229 replies
  rtsp   off  RTSP Transport client_port, and the media pair it needs
  pptp   on   PPTP control channel and its GRE data channel
  esp    on   IPsec ESP passthrough, bound to the peer gateway
  sip    on   SIP over UDP: Via, Contact, SDP, and the RTP pair it needs
```

São os **cinco** ALGs do produto, um por linha, com a descrição que a caixa imprime em inglês. É a tela para "as transferências FTP deste cliente travam": ela diz se o ALG está ligado **no dataplane**, que não é a mesma pergunta que se ele está no arquivo.

```
prisma> show cgnat forward
pool provider-a
  tcp 200.150.0.17:8080 -> 100.64.0.5:80
```

E esta é a primeira coisa a estabelecer quando alguém liga dizendo que o encaminhamento de porta não funciona: se a caixa tem o encaminhamento. Aceita o nome de um pool para filtrar: `show cgnat forward provider-a`.

## `show route` — a tabela que encaminha

| Comando | Mostra |
|---------|--------|
| `show route` | a tabela de encaminhamento do VPP: o que esta caixa realmente faz com um pacote |
| `show route verbose` | a FIB do VPP e a RIB do FRR lado a lado, **marcando onde discordam** |
| `show route <prefixo>` | o mesmo, para um destino |

```
prisma> show route
  Destination    Next hop    Interface Kind
  0.0.0.0/0      200.150.0.1 enp2s0    forward
  200.150.0.0/24 -           enp2s0    connected

  2 entries carrying traffic
```


:::warning
`show ip route` responde pela tabela do **FRR**, não pela que encaminha. Numa caixa que está descartando o tráfego, a rota aparece presente e correta ali.

Quando o tráfego não passa e a rota parece certa, `show route verbose` é o comando: ele compara as duas tabelas e diz qual prefixo está numa e não na outra.

:::

## `show interface` — as do dataplane

```
prisma> show interface
  Interface                  State  MTU    Address             Linux
  enp1s0                     up     9000   203.0.113.1/24      tap0 enp1s0
  enp2s0                     up     1500   -                   -

  2 interface(s) on the dataplane can forward
```

Responde pelo **dataplane**, com estado, MTU, endereços e o par do `linux_cp`. Esse último porque é o nome que o FRR e o `ip` usam, e quem transita entre as duas ferramentas precisa dos dois lado a lado.

**A placa aparece com o nome que o Linux dava a ela.** A caixa reivindica as placas sozinha e batiza cada uma, no dataplane, com o nome que ela tinha no Linux: a `enp1s0` continua sendo `enp1s0`, e é assim que ela aparece aqui, no prompt e no roteamento. Uma placa com bloco `interface` entra no Linux com esse mesmo nome, e é ele que a coluna **Linux** mostra, ao lado do `tap` interno que o par usa - `linux-name` só é preciso para escolher outro. Uma porta cujo nome tem barras é uma placa que ninguém nomeou; o roteamento recusa nomes acima de 16 caracteres, e o `commit` diz isso antes de tentar.


:::warning
Este comando já foi repassado ao `vtysh`, que enxerga apenas o que o `linux_cp` espelhou. Numa caixa com uma `GigabitEthernet0/12/0` configurada, a resposta era `lo` — a lista sem as interfaces que carregam o tráfego.

É a mesma armadilha do `show ip route`: a pergunta respondida pelo lado errado.

:::

**A lista é do que você configurou**: placas, sub-interfaces de VLAN e loopbacks. O `local0` não aparece — é a interface nula do VPP e não configura nada — e o `tap` do par `linux_cp` também não: ele é criado e destruído por este produto, e o nome dele já está na coluna **Linux** da interface a que pertence.

Os dois apareciam até a 0.103.0, com o argumento de que esconder o que o dataplane reporta seria o comando decidindo o que você pode ver. O argumento vale para interfaces que a caixa tem; não vale para um artefato do VPP nem para a metade de um par — e o preço de mantê-los era uma conta errada pelo número de placas, cada uma contada duas vezes, uma como ela mesma e outra como o `tap` dela. A metade do argumento que era sobre diagnóstico continua de pé: um `tap` **nomeado explicitamente** ainda responde, então `show interface tap4096` mostra o que existe numa caixa com o par quebrado.

**O número no fim da lista** é o de interfaces que encaminham, que é o número a comparar com as placas que você instalou.

A visão do FRR continua em `show ip interface`.

### `show running-config interface <nome>` — o bloco de uma interface

```
show running-config interface <nome>
show configuration interface <nome>
```

Mostra só o bloco da interface, em vez da configuração inteira. `show running-config interface` lê o que está em efeito; `show configuration interface`, a candidata. O nome completa com TAB.

```
prisma> show running-config interface ens16.3002
interface ens16.3002
 vlan 3002
 description PUBLICA
 ipv4 address 10.234.10.253/30
 mtu 1500
 cgnat outside
 exit
```

* **O nome é comparado inteiro.** `ens16` não mostra também o bloco da `ens16.3002`.
* **Os segredos saem mascarados** exatamente como em `show running-config`.
* **Duas recusas, porque são duas respostas.** Uma interface que o dataplane tem e que não tem nada configurado diz `that interface has no configuration block`; um nome que não é interface alguma diz `no such interface`.
* O filtro `| section <nome>` continua funcionando, e continua sendo o jeito de ler qualquer bloco que não seja de interface.

### `show interface terse` — administrativo e enlace, separados

Uma linha por interface, com **duas** colunas de estado:

```
prisma> show interface terse
  Interface                  Admin  Link   Proto  Local
  enp1s0                     up     up     inet   203.0.113.1/24
  enp2s0                     up     down   -      -

  2 interface(s) on the dataplane can forward
  enp2s0: configured up, link down - that is the wire or the far end, not this configuration
```

| `Admin` | `Link` | O que é |
|-------|------|---------|
| `up`  | `up` | normal  |
| `up`  | `down` | **é o cabo, o transceiver ou o outro lado** — a configuração está de pé |
| `down` | `down` | alguém digitou `shutdown` |

São duas colunas porque são dois fatos, e a diferença entre eles é o defeito. Uma coluna só de "estado" não distingue *alguém aplicou* `shutdown` de *a fibra foi cortada* — e essa é justamente a listagem que se abre quando algo está errado. Por isso a caixa também nomeia, no fim, as interfaces configuradas up cujo enlace está down: é a conclusão da tabela, dita sem precisar ser procurada.

Uma sub-interface não é hardware e o dataplane não reporta enlace para ela. O enlace dela é o **do pai**, e é isso que a coluna mostra — as portas de assinante de um provedor são todas sub-interfaces, e uma coluna vazia justamente nelas não serviria para nada.

Um endereço por linha: uma interface com IPv4 e IPv6 aparece em duas linhas, com `inet` e `inet6` na coluna `Proto` e o nome escrito uma vez só.

### `show interface description` — para que cada porta serve

```
prisma> show interface description
  Interface                  Admin  Link   Description
  enp1s0                     up     up     ASSINANTES PON-3
  enp2s0                     up     down   TRANSITO Vivo AS26599

  2 of 2 interface(s) described
```

A descrição fica guardada como a **etiqueta da interface no próprio dataplane**, com espaços e tudo: ela sobrevive a um restart da VTY e diz a mesma coisa a quem consultar o dataplane por outro caminho. Escreve-se com `description <texto>` dentro de `interface <nome>`.

A coluna vem ao lado de `Admin` e `Link` de propósito: a pergunta *"o que é essa porta?"* quase nunca vem sozinha — vem junto de *"e ela está funcionando?"*.

### `show interface utilization` — quanto está passando agora

```
show interface utilization [<nome>] [interval <segundos>] [count <n>]
```

`show interface` mostra **contador**, que é um total desde o boot. Ninguém quer o total: quer saber se o enlace está cheio **agora**. Para isso são necessárias duas leituras e a divisão pelo tempo entre elas — então este comando **demora**, e diz de quanto é a demora antes de começar:

```
prisma> show interface utilization
  sampling every 2s, 5 time(s) - 10s in total; Ctrl-C stops early

  Interface                             rx            tx  rx history tx history
  enp1s0                       8.40 Mbit/s   3.10 Mbit/s  ▁▁▁▂▁      ▁▁▁▁▁
  enp2s0                     675.56 Mbit/s   1.24 Gbit/s  ▃▄▄▅▄      ▆▇▇█▇

  bars are each interface's share of its own line rate
    enp1s0                     0.8% of 1.00 Gbit/s
    enp2s0                    12.4% of 10.00 Gbit/s
```

| Argumento | Efeito |
|-----------|--------|
| `<nome>`  | só as interfaces cujo nome começa assim |
| `interval <segundos>` | tempo entre amostras; padrão 2, entre 0,1 e 60 |
| `count <n>` | quantas amostras; padrão 5, entre 1 e 120 |

O que vale saber para ler o gráfico:

* **A taxa é em bit/s**, no múltiplo em que um operador diria o número.
* **O tempo decorrido é medido, não suposto.** Numa caixa carregada — a única em que a pergunta interessa — dois segundos de espera não são dois segundos, e uma taxa calculada pelo intervalo nominal estaria errada exatamente ali.
* **Quando o dataplane informa a velocidade do enlace**, a barra é a fatia daquela interface da própria taxa de linha, e a porcentagem é real.
* **Quando não informa** — interface virtual, por exemplo — a barra é escalada para a maior amostra daquela execução, e a caixa **diz isso** em vez de apresentar porcentagem de uma capacidade que não conhece.
* Tráfego que arredondaria para nada é desenhado no nível mais baixo, não no traço de base: *um fio de tráfego* e *silêncio* são respostas diferentes.
* `Ctrl-C` encerra antes do fim e o gráfico sai com o que já foi amostrado. Interrompido antes da segunda leitura, não há taxa nenhuma a mostrar, e a caixa diz isso em vez de imprimir zeros.
* Pacotes descartados durante a amostragem, e um contador que andou para trás porque alguém limpou as interfaces no meio, são reportados no fim.

### `show interface drops` — por que cada interface descartou o que descartou

```
show interface drops
```

`show interface` mostra quantos pacotes uma interface descartou e `show cgnat drops` explica o que o CGNAT descartou, mas nenhuma das duas diz **de que é feito** o contador de descartes de uma interface. Esta diz. Cada interface que descartou algo aparece com os motivos que somam o seu contador:

```
prisma> show interface drops
  ens16.3002
      dropped 856016 of 45753584 received (1.9%)
          689458  aimed at a block nobody holds                     expected
          161137  aimed at a port in no block                       expected
            3910  a reply with no session                           expected
            1016  GRE that is not PPTP's                            expected
             395  a protocol the CGNAT does not translate           expected
              67  malformed: cut short                              look
              33  not explained by any counter read
```

* **A última linha de cada interface é um número.** Um motivo só é atribuído a uma interface quando os contadores bastam para dizer qual. O que nenhum contador lido explica aparece em `not explained by any counter read`, e a tela nunca afirma que tudo está explicado quando não está.
* `**expected**` é o que uma caixa em serviço conta: uma varredura da internet em um bloco que ninguém tem, LLDP numa porta onde ele está desligado. `**look**` é um contador que, quando cresce, é preciso descobrir quem o provoca: quadros MPLS que chegam a uma caixa que não roteia MPLS, por exemplo.
* **O contador de uma porta física inclui o das suas subinterfaces.** Por isso a tela tira o das subinterfaces antes de comparar a porta com os motivos dela.
* Os contadores do dataplane são somados entre todos os workers. Os motivos que não cabem a uma só interface aparecem à parte, em `not tied to one interface`.
* A tela lê contadores; não captura pacotes, e custa poucas consultas ao dataplane numa caixa que está carregando assinantes.

### `monitor interface` — o mesmo, ao vivo

```
monitor interface [<nome>...] [interval <segundos>]
```

`show interface utilization` responde por alguns segundos e termina. `monitor interface` é a tela que **fica**: redesenhada no lugar a cada amostra até `q` ou `Ctrl-C`, com um gráfico por interface para cada sentido. Esta é a tela de uma porta recebendo um fluxo de 800 kbit/s:

```
monitor interface   every 1s   page 1/1   q quit  l scale  n/p page    07:17:26
pg0   scale 1.00 Mbit/s, auto
  1.00 Mbit/s┤                                      ▂ ▂▂ rx 822.98 kbit/s
             │                                      █▄██    1029 pps
             │                                      ████
            0┤                                      ████ errors 0
  1.00 Mbit/s┤                                           tx 0 bit/s
             │                                              0 pps
             │
            0┤                                      ···· drops 0
```

| Tecla | Efeito |
|-------|--------|
| `q` ou `Ctrl-C` | sai, e devolve o terminal exatamente como estava |
| `l`   | troca a escala de todos os gráficos entre a própria e a taxa de linha |
| `n`, espaço, seta para a direita ou para baixo, Page Down | próxima página |
| `p`, `b`, seta para a esquerda ou para cima, Page Up | página anterior |

| Argumento | Efeito |
|-----------|--------|
| `<nome>`  | essa interface; uma palavra que não é o nome de nenhuma vale para todas que começam assim. Sem nome, todas menos `local0` |
| `interval <segundos>` | tempo entre amostras; padrão 1, entre 0,5 e 60 |

O que vale saber para ler a tela:

* **A escala está sempre escrita.** Por padrão cada interface usa a própria, arredondada para 1, 2 ou 5 vezes uma potência de dez — assim um fio de 10 Mbit/s numa porta de 10G aparece. Com `l` o gráfico passa a ser a fatia da taxa de linha, e o título diz, por exemplo, `line rate 10.00 Gbit/s: rx 12.4% tx 0.1%`. Uma interface cuja velocidade o dataplane não informa diz `no line rate known` e fica na própria escala.
* **Ao lado de cada gráfico**: a taxa mais recente em bit/s e em pacotes por segundo, e os erros e descartes somados sobre as amostras da tela. Antes da segunda leitura não há taxa, e a coluna diz `--` — nunca 0.
* **A janela anda**: tantas amostras quanto o terminal tem de largura, a mais nova à direita. Interfaces que não cabem na altura vão para as páginas seguintes, nunca são cortadas. Cabe num console serial de 80 colunas, e num console que responde em ASCII o gráfico é desenhado em ASCII.
* **Mesma amostragem de** `**show interface utilization**`, então os dois não discordam de uma taxa. Se o dataplane parar de responder a tela não fecha: o gráfico segura a última amostra e a linha de baixo diz desde quando.
* **Não é para script.** Em `prismash -c`, num pipe ou num arquivo o comando se recusa e indica `show interface utilization`, sem escrever nenhuma sequência de controle.
* **O custo foi medido antes do padrão de 1 segundo**: com 201 interfaces e tráfego, cada leitura levou 4 ms e ocupou 2,2 ms da thread principal do VPP — menos de 1% de um núcleo a uma leitura por segundo.

### `show interface transceiver` — o módulo óptico de cada porta

```
show interface transceiver
show interface <nome> transceiver
```

O módulo que está na gaiola da porta (SFP, SFP+, QSFP): quem fez, qual é, e — quando ele tem diagnóstico (DDM) — a temperatura, a tensão, a corrente do laser e as potências de TX e RX, cada uma ao lado dos limites de alarme e de aviso **que o próprio módulo grava** e dizendo se passou de algum. É a mesma leitura que o `display transceiver ... verbose` do switch do outro lado dá, e é a que se compara com ela:

```
prisma> show interface enp1s0 transceiver
  enp1s0: SFP/SFP+/SFP28, LC connector, 1310 nm
    vendor      Rei do SFP (OUI 00:90:65)
    part        RSMPP8510GL-03D  revision 2.1
    serial      FP23H150378  date 2023-08-15
    read from   the dataplane, through DPDK (0000:01:00.0)
    ddm         internally calibrated; rx power is an average

                     value  hi alarm   hi warn   lo warn  lo alarm  state
    temp (C)         36.50     75.00     70.00      0.00     -5.00  ok
    voltage (V)      3.300     3.600     3.500     3.100     3.000  ok
    bias (mA)        7.500    15.000    12.000     2.000     1.000  ok
    tx power (mW)   0.6166    1.5849    1.2589    0.1514    0.1202  ok
    tx power (dBm)   -2.10      2.00      1.00     -8.20     -9.20  ok
    rx power (mW)   0.0126    1.0000    0.7943    0.0158    0.0100  low warn
    rx power (dBm)  -19.00      0.00     -1.00    -18.01    -20.00  low warn
```

* **A potência vem em mW e em dBm**, com os limites nas duas unidades. Um receptor que lê 0 mW não tem dBm: a linha diz `-inf` e o estado `no light` — sem luz chegando, não um nível baixo.
* **O estado** é onde o valor está contra os limites do módulo: `ok`, `high warn`, `low warn`, `high alarm`, `low alarm`. Estar **exatamente** no limite não é passar dele, como o próprio módulo marca. Um módulo que não grava limites (todos zero) mostra `-` nas colunas e nenhum estado — não "tudo em alarme".
* **Um QSFP** mostra as quatro faixas: `bias1` a `bias4`, `tx1` a `tx4`, `rx1` a `rx4`.
* **Sem DDM, cabo de cobre, gaiola vazia**: cada um diz o que é, numa linha, em vez de uma tabela de zeros.
* **Calibração externa** (SFF-8472) é aplicada: o módulo grava a contagem bruta do conversor e as constantes, e a tela mostra o valor já calibrado.
* `read from` diz **de onde** os bytes vieram. Numa placa do dataplane, pelo próprio DPDK, sem tirar a placa do dataplane e sem parar o encaminhamento; numa placa do Linux — a de gerência, uma placa *hot* em AF_XDP, uma porta af_packet —, pelo host, como o `ethtool -m` lê.

**O custo da leitura.** O módulo é lido por I2C, e no 82599 (X520) cada byte é uma transação de fração de milissegundo. A caixa lê a identidade e os limites uma vez por minuto e, no resto das vezes, só os 24 bytes das leituras; dois pedidos em menos de 2 segundos (a tela e o SNMP, por exemplo) custam uma leitura só. A leitura roda na thread principal **sem parar os workers**: numa caixa com workers o encaminhamento não sente. Numa caixa sem workers, a thread principal é a que encaminha, e cada leitura a ocupa por alguns milissegundos.

**Quando a leitura não acontece.** `the card's driver cannot read a module` é um driver sem acesso ao módulo (virtio, por exemplo). `no module answered` é gaiola vazia — ou um módulo que não responde. Um dataplane que não é o build para o qual a caixa foi feita diz `unavailable` e não tenta.

**No** `**show interface**`, duas notas aparecem embaixo da lista quando valem — notas, não erros: a porta encaminha, e a nota diz onde olhar.

```
  enp1s0: rx power -19.00 dBm, below its low warning (-18.01 dBm)
    'show interface enp1s0 transceiver' has the module's levels
  enp1s0: 0.58% of received frames failed their CRC (60,674 of 10,460,674)
    since the counters started: look at the fibre, the connectors and the
    modules at both ends; 'show interface enp1s0 transceiver' has this end's
```

A primeira, quando a potência de RX de um módulo passou de um dos avisos dele. A segunda, quando os erros de CRC de uma porta passam de **0,01%** dos quadros recebidos desde que os contadores começaram (e são pelo menos dez, para que um enlace que pegou meia dúzia ao subir não diga isso para sempre). Óptica e fibra limpas não contam erro nenhum — a taxa de erro especificada de um enlace de 10G é de 1 bit em 10¹², alguns quadros por dia —, então uma taxa desse tamanho é fibra, conector ou módulo. A porta que motivou isso contava 0,58%: 58 vezes acima.

## `show hardware` — as placas de rede que a caixa tem

`show interface` responde pelo **dataplane**. Numa caixa recém-instalada o dataplane não recebeu placa nenhuma, então essa tela vem vazia — justamente no momento em que é preciso ver quais placas existem para escolher uma. `show hardware` responde a outra pergunta: **quais placas físicas o Linux enxerga nesta caixa**, com o que basta para decidir.

```
  Interface     PCI            Driver           Link           Speed
  eno1          0000:03:00.0   ixgbe            up             1000Mb/s
    3c:ec:ef:1a:2b:3c  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to vfio-pci
    *** carries the DEFAULT ROUTE ***
  ens1f0        0000:5e:00.0   ixgbe            down           -
    b4:96:91:0d:1e:2f  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to vfio-pci
```

Acima da lista vem uma linha sobre o que o dataplane já tem; abaixo dela, a contagem de placas e **o que a caixa vai fazer com cada uma** — as duas partes estão descritas mais abaixo.

| Coluna | O que é |
|--------|---------|
| `Interface` | o nome que o Linux dá à placa |
| `PCI`  | o endereço PCI, que é por onde o dataplane reclama o dispositivo |
| `Driver` | o driver que está com a placa **agora** |
| `Link` | o enlace, como o kernel o reporta |
| `Speed` | a velocidade, quando o kernel informa; `-` quando o enlace está caído e não há velocidade a informar |

A coluna `Link` é larga porque os valores que o kernel escreve ali não são só `up` e `down`: quando o estado não pode ser lido ele vira `unknown`, e existem `lowerlayerdown`, `notpresent`, `dormant` e `testing`. Por um tempo a coluna tinha a largura exata de `up`, e num estado mais comprido o estado e a velocidade saíam colados - `unknown-`, `unknown1000Mb/s` -, que é uma tela que o operador lê errado sem perceber que leu.

Embaixo de cada placa vêm o **MAC**, inteiro numa linha só — é o que se compara com a etiqueta da porta ou com a reserva no DHCP —, o driver que está com ela, e o que acontece com esse driver quando a placa for entregue ao dataplane.

Essa última linha importa mais do que parece. Toda caixa recém-instalada está com todas as placas em driver de kernel: dizer só *"o DPDK não pega uma placa por esse driver"* é verdade e lê-se como *"esta placa não serve"* — ainda mais numa VM de uma placa só, onde é a única coisa dita sobre a única placa. Dizer **para qual driver a caixa move a placa** transforma um beco sem saída num passo. O nome do driver ali não é chute: é o mesmo que a caixa vai usar de verdade, perguntado a quem decide, e numa caixa sem IOMMU ele sai `uio_pci_generic` em vez de `vfio-pci`.

### A marca `*** carries the DEFAULT ROUTE ***`

É a metade mais importante da tela. A placa que carrega a rota padrão é por onde esta caixa é alcançada, e é a pergunta a fazer antes de decidir qualquer coisa sobre placas.

A caixa não espera que alguém nomeie a placa do dataplane: ela reivindica **todas as placas que tem, menos uma reservada para o Linux** — a da rede de gerência gravada na instalação — **e nunca a última**. Embaixo da lista a tela diz isso sobre esta caixa, com os nomes, e diz o que acontece com a placa da rota padrão se o dataplane ficar com ela:

```
  2 NIC(s) on this box, as Linux has them
  The dataplane claims 1 of this box's 2 cards. It claims every card this box
  has except one reserved for Linux, and never the last one.
  Claimed by the dataplane:
    ens1f0
  Reserved for Linux:
    eno1
  It is the management network this box was installed with.
  'interface <name>' under 'system', 'dataplane' claims that card alone
  instead.
  'eno1' carries the default route: it is how this box is reached. If the
  dataplane takes it, named or claimed, its address moves onto the linux_cp
  pair the dataplane keeps for it, and this box is then reached through the
  dataplane rather than beside it.
```

A contagem é das placas **da caixa**, não da lista acima. Uma placa que o dataplane já pegou some do Linux, então numa caixa com uma placa de gerência e duas de dados já entregues a lista mostra só a de gerência — e a tela, até a 0.153.3, contava essa lista como a caixa inteira: dizia que a placa de gerência era *"the only card this box has"*, que o dataplane ficaria com ela e que isso aconteceria no próximo boot. Não acontecia; a reserva valia. Agora a tela soma às placas do Linux as que o ajuste reivindicou neste boot (os blocos `dev` do `/etc/vpp/startup.conf`) e diz `claims 2 of this box's 3 cards`, com as duas embaixo de `Claimed by the dataplane:` e a de gerência embaixo de `Reserved for Linux:`.

`interface <placa>` em `system` > `dataplane` é uma **escolha explícita**: a caixa passa a reivindicar aquela placa e nenhuma outra, e a tela diz isso no lugar da regra. `no interface`, no mesmo nível, devolve a escolha à caixa.

Quando a rota padrão está numa placa que **não** é a reservada na instalação, a tela avisa que a caixa vai reivindicá-la no próximo início do dataplane — é aqui que se descobre que a reserva não foi feita.

Numa caixa que tem **só essa** placa, ela vai para o dataplane de qualquer jeito, porque a reserva nunca fica com a última, e o endereço de gerência vai junto para o par que o dataplane mantém: a caixa passa a ser alcançada **através** do dataplane. A placa mantém o MAC, então nada do lado de fora precisa aprender um endereço novo. A tela diz isso e fecha com:

```
  Nothing is armed and nothing has to be confirmed.
```

Não há `commit confirmed` nem reinício a confirmar nessa entrega. O passo a passo está em [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7).

Numa caixa sem rota padrão nenhuma, a tela diz isso em vez de simplesmente não marcar nada:

```
  no interface carries a default route on this box, so none of them is the
  management path by that test.
```

E quando a rota padrão está numa coisa que esta lista não comporta — uma ponte, um *bond*, uma VLAN, uma placa sem endereço PCI —, a caixa **nomeia** essa coisa, em vez de deixar a ausência da marca falar:

```
  none of these carries the default route. It is on 'br0', which is not a PCI
  NIC, and that is still the path this box is reached over.
```

Uma lista sem marca nenhuma seria lida como *"nenhuma destas é o caminho de gerência"*, e é exatamente essa leitura que custa a caixa.

Uma placa que o Linux enxerga e o dataplane **ainda não** tem — uma placa instalada com a caixa ligada, por exemplo — é nomeada embaixo da lista: a caixa diz que o dataplane não a tem ainda e que `system reboot` resolve, dizendo antes o que o reinício custa.

### O veredito do driver, e o que a caixa faz com ele

O dataplane não consegue tomar uma placa que está presa a um driver do kernel. São três vereditos, e dois deles vêm com a segunda linha que diz o que a caixa fará:

| Veredito | O que significa | Segunda linha |
|----------|-----------------|---------------|
| `<driver>, a kernel driver` | a placa está com o driver do kernel (`ixgbe`, `i40e`, `virtio-pci`, …) | `DPDK cannot take the card through it as it is; when this card is given to the dataplane the box moves it to <driver de DPDK>` |
| `<driver> is a driver DPDK can use` | a placa já está preparada para o dataplane — `vfio-pci`, `uio_pci_generic` ou `igb_uio` | nenhuma: não há nada a mover |
| `no driver is bound to it at all` | nenhum driver está com o dispositivo | `DPDK needs a driver bound to the card; when this card is given to the dataplane the box moves it to <driver de DPDK>` |

```
  Interface     PCI            Driver           Link           Speed
  eno1          0000:03:00.0   ixgbe            up             1000Mb/s
    3c:ec:ef:1a:2b:3c  ixgbe, a kernel driver
      DPDK cannot take the card through it as it is; when this card is given to
      the dataplane the box moves it to vfio-pci
    *** carries the DEFAULT ROUTE ***
  ens1f0        0000:5e:00.0   vfio-pci         up             10000Mb/s
    b4:96:91:0d:1e:2f  vfio-pci is a driver DPDK can use
  ens1f1        0000:5e:00.1   (none)           down           -
    b4:96:91:0d:1e:30  no driver is bound to it at all
      DPDK needs a driver bound to the card; when this card is given to the
      dataplane the box moves it to vfio-pci
```

O nome do driver de DPDK na segunda linha **é o desta caixa**, e não um nome genérico: numa caixa com IOMMU ligado ele sai `vfio-pci`, e numa sem IOMMU sai `uio_pci_generic`. A tela não recalcula essa escolha — ela pergunta a quem a faz de verdade na hora de entregar a placa, para que uma tela não possa prometer um driver e a entrega usar outro.

Uma placa sem driver nenhum aparece com `(none)` na coluna `Driver`. É um estado normal e não um defeito: acontece com a placa que já esteve com o dataplane e foi devolvida, e com a que o kernel não conseguiu reivindicar.

O `mlx5` da Mellanox é a exceção: é um driver bifurcado e o dataplane trabalha com ele sem trocar de driver.

### A primeira linha diz o que o dataplane já tem

Sempre, e antes da lista. Uma placa que o **dataplane já tomou** desaparece da listagem do Linux — ela não está mais lá para ser listada. Sem essa linha, uma placa entregue ao dataplane e uma placa que nunca existiu na caixa ficariam com a mesma cara, e uma dessas duas é defeito de hardware.

```
prisma> show hardware
  the dataplane holds enp2s0. A NIC VPP owns is no longer listed by Linux, so
  it is not in the list below.
```

Quando o dataplane não tem interface nenhuma, a linha é o **mesmo diagnóstico** que o `show interface` e o autoteste de boot dão, lido das mesmas fontes: dois diagnósticos do mesmo fato que discordam entre si são piores que um.

E uma caixa onde o Linux não enxerga placa PCI nenhuma recebe uma frase, não uma tabela vazia. A frase separa os três casos, que têm a mesma cara numa tabela: o dataplane já tem todas as placas (a linha de cima diz quais), o dataplane não pôde ser consultado (e aí a frase diz onde esta caixa escreve por que o dataplane está calado: numa caixa instalada, `systemctl status prisma-routing-containers` e o log do contêiner do dataplane), ou não há placa nenhuma em lugar nenhum. Uma placa virtio numa máquina virtual tem endereço PCI e serve: se ela não aparece aqui, também não está no Linux.

*"Não há nada a mostrar"* e *"não há nada errado"* têm a mesma aparência numa tela, e esta tela é lida numa caixa que não encaminha nada.

## `show this` — o que há na hierarquia em que estou

Dentro de um bloco de configuração, mostra o que aquele bloco tem e nada acima dele:

```
prisma# [edit nat / cgnat / pool residential] show this
pool residential
 prefix-inside 100.64.0.0/22
 prefix-outside 200.150.0.16/30
 block-size 512
 policy interleaved
 mode deterministic
 tcp-mss 1400
 exit
```

Mostra a **candidata**, não a configuração em vigor: quem está no meio de uma edição pergunta sobre o que está construindo.

Repare que `policy` e `mode` aparecem sem você ter digitado. Não é a tela acrescentando nada: são os três campos que todo pool tem por construção — `block-size`, `policy` e `mode` —, e um pool sem eles não existe. Se a tela os omitisse quando estão no valor padrão, ela deixaria de dizer o que o pool está fazendo enquanto o pool continua fazendo. É a mesma razão pela qual `no policy` é recusado.

Dentro de um pool, o bloco sai como se digita ali: `pool residential` e os campos. Em `cgnat`, `show this` mostra o que o nível tem; em `nat`, o bloco inteiro; em `system` e nos níveis abaixo dele, o que aquele nível tem. `show configuration` e `show running-config`, que mostram a caixa inteira, trazem o CGNAT como o bloco `nat` > `cgnat` — pools e ajustes globais, na ordem em que se digita —, o lado de CGNAT de cada interface (`cgnat inside` ou `cgnat outside`) dentro do bloco da própria interface, e as rotas estáticas num bloco `router static`. É também como o `save` grava, então copiar a tela para um arquivo e carregá-lo de volta funciona.

O prompt nomeia onde você está, inclusive qual pool ou qual interface — `[edit interface enp2s0]` — para que a próxima declaração não caia no bloco errado.

## O que a caixa conferiu, e o que ela apenas repassou

O `prismash` conhece parte das sentenças de roteamento e repassa o resto ao roteamento sem ler. As duas coisas apareciam iguais na tela. Agora não:

```
prisma# [edit] show configuration
...
! routing
router bgp 65000
neighbor 10.0.0.2 remote-as 65001
coalesce-time 1000  <- not checked
neighbor 10.0.0.2 soft-reconfiguration inbound  <- not checked
exit
! prismash: 2 statement(s) above are marked '<- not checked': this VTY has no
! prismash: grammar for them and handed them to FRR word for word
```

A marca `<- not checked` quer dizer: **esta caixa não tem gramática para esta linha e a entregou ao roteamento exatamente como foi digitada.** Não quer dizer que a linha esteja errada - muita configuração correta de FRR passa por aqui. Quer dizer que quem conferiu foi o roteamento, no `commit`, e não o `prismash`, no prompt.

O que decide a marca é a mesma lista que o `?` oferece naquele bloco. Por isso a **mesma** sentença pode sair marcada num lugar e não sair em outro: `soft-reconfiguration inbound` é conhecida dentro de `address-family` e não é conhecida direto dentro de `router bgp`.

A marcação aparece em `show configuration`, `show running-config` e `show this`. A mais útil é a do `show this`, porque é a que aparece **enquanto você ainda está digitando**, e não depois.

Num bloco que a caixa não modela de jeito nenhum, a marca vem já no cabeçalho - a notícia ali é que nada daquele bloco foi lido:

```
prisma# [edit vrf red] show this
vrf red  <- not checked
 ip route 10.9.0.0/16 10.0.0.9  <- not checked
```

A marca é **só de tela**. Ela não entra no arquivo que o `save` grava, não vai para o roteamento no `commit` e não aparece nas revisões de rollback: o arquivo que a caixa lê no boot precisa ser um arquivo que o roteamento aceita. Copiar a tela marcada para um arquivo e carregá-la de volta funciona - a caixa tira a marca e a linha final na leitura.

A linha final só aparece quando há alguma coisa marcada. Um aviso que aparece sempre é um aviso que ninguém lê.

## `show bgp summary`, `show ospf` e `show isis` — a adjacência, e o que dela chegou a encaminhar

São cinco comandos — `show bgp summary`, `show ospf neighbor`, `show ospf interface`, `show isis adjacency` e `show isis interface` — e o que eles acrescentam ao que o roteamento já responde é a **última linha**: quantos prefixos daquele protocolo estão na tabela que de fato encaminha. Uma rota que o roteamento tem e o dataplane nunca recebeu é invisível em qualquer comando que responda pelo roteamento, e as duas metades ficam com cara de saudáveis olhadas separadamente.

`show bgp summary` traz uma linha por sessão — vizinho, AS, estado, prefixos recebidos e há quanto tempo está de pé —, depois a contagem de sessões estabelecidas e então a mesma última linha sobre a tabela que encaminha. O resto de `show bgp` é repassado ao roteamento sem alteração.

```
prisma> show ospf neighbor
  Neighbour         Interface      State            Dead       Up
  10.0.0.2          vppwan0        Full/DR          38         00:12:41

  1 adjacency(ies), 1 full
  all 3 OSPF prefix(es) are in the forwarding table
```

Quando alguma não chegou, a linha diz **quantas** e nomeia até cinco:

```
  2 of 7 OSPF prefix(es) are NOT in the forwarding table
    10.20.0.0/24
    10.20.1.0/24
    'show route verbose' compares the two tables in full
```

### A adjacência que para em Exchange

`show ospf neighbor` é onde a caixa diz uma coisa que o roteamento não diz: uma adjacência que não sai de `Exchange` quase sempre é MTU. O OSPF leva o MTU da interface dentro dos pacotes de descrição da base, e quem recebe descarta os que anunciam um MTU maior que o seu **sem registrar nada, nos dois lados**. É a falha que custa uma tarde em vez de um minuto.

A caixa não tem como saber o MTU do outro lado, mas sabe o que **ela** está anunciando - e é esse o número a comparar. Nesta caixa quem anuncia é a interface do lado do sistema, que começa na MTU da interface do dataplane — 1500 desde a 0.152.1, 9000 numa caixa instalada antes —, então confira os dois lados antes de mais nada.

### `show ospf interface` e `show isis interface`

O que cada protocolo acredita sobre cada interface, ao lado do que o dataplane tem. No IS-IS essa tela responde uma pergunta específica: um circuito `Up` com **zero** vizinhos, e por quê.

```
prisma> show isis interface
  Interface      Area       Circuit   State      Level   Metric   Neighbours
  vppwan0        CORE       0x1       Up         L2      10       0
```

Zero vizinhos num circuito que está `Up` é o sintoma do IS-IS não estar sendo entregue ao sistema: os quadros de IS-IS não andam sobre IP, andam direto sobre o enlace, e precisam ser entregues explicitamente. Sem isso a caixa dá boot, commita limpo, o processo de IS-IS sobe, a configuração lê de volta certa **e a adjacência nunca forma**. A tela diz isso em vez de deixar o operador com um contador.

`show isis adjacency` é a mesma leitura por vizinho, com a mesma última linha sobre a tabela que encaminha.

## `show version` — as versões da caixa e quais daemons estão de pé

Quando um `show bgp`, um `show ospf` ou um `show isis` não responde, e quando um `commit` recusa uma instância de roteamento, a caixa manda você para cá. Esta tela responde: ela nomeia os daemons rodando e os parados, um por um.

```
prisma> show version
Prisma Routing 0.67.0 (a1b2c3d)
  dataplane: 26.06
  plugin:    0.67.0 (a1b2c3d)
  api:       one connection (vpp_papi)
  routing:   FRRouting 10.7.1
  daemons:   running  bgpd mgmtd ospfd staticd zebra
             stopped  isisd ospf6d
             a stopped daemon takes the configuration that needs it and reaches
             nothing; enable it in /etc/frr/daemons and restart frr
```

A linha `api:` diz como esta sessão fala com o dataplane: `one connection (vpp_papi)` é o normal; `vat2, a process per message` funciona, é bem mais lento por mensagem, e vem com o motivo embaixo. Depois dos daemons vem a linha `uptime:`, com o tempo de pé da caixa e do dataplane.

A linha dos daemons diz o que fazer: um daemon parado recebe a configuração que depende dele e não chega a lugar nenhum. Habilite em `/etc/frr/daemons` e reinicie o `frr`. Se quem estiver parado for um dos que o próprio FRR sobe sozinho, a mensagem é outra — nesse caso o FRR não terminou de subir, e editar `/etc/frr/daemons` não muda nada.

Os parados aparecem **por nome**, e não como ausência na lista dos que rodam. Quem chega aqui veio de uma mensagem que citou **um** daemon, e procurar por uma palavra que não está lá é exatamente como se tira a conclusão errada.

Se o FRR não responder, a tela diz isso, e não "nenhum daemon rodando":

```
  daemons:   FRR is not answering, so which daemons are running is not known
             this box's routing control plane is down rather than idle:
             'systemctl status frr' and its journal say why
```

São falhas diferentes com correções diferentes: um FRR que não responde é o plano de controle fora do ar, e a correção é levantar o FRR; um FRR que responde sem nada de pé é uma caixa cujos daemons nunca foram habilitados, e a correção está em `/etc/frr/daemons`. Ler a primeira como a segunda manda o operador editar um arquivo numa caixa que não o teria lido.

### Qual build está encaminhando de verdade

A linha `plugin:` é a versão do **dataplane que está carregado agora**, lida da própria caixa. A primeira linha, `Prisma Routing`, é a versão do que está instalado em disco. Na imensa maioria das vezes as duas são iguais e a caixa não diz mais nada a respeito.

Elas se separam num momento previsível: **entre uma atualização e o próximo boot**. Atualizar troca o dataplane em disco e **não reinicia** o dataplane que está rodando — de propósito, porque reiniciá-lo derruba todas as sessões da caixa. Até o reboot, portanto, a VTY, o autoteste e o coletor já são a versão nova e quem traduz pacotes ainda é a antiga. A tela passa a dizer isso:

```
prisma> show version
Prisma Routing 0.68.0 (9f8e7d6)
  dataplane: 26.06
  plugin:    0.67.0 (a1b2c3d)
             this is the build the dataplane was loaded with at the last boot,
             and it is not the Prisma Routing build above. An upgrade replaces
             bpa_plugin.so on disk and does not restart the dataplane, so until
             this box is rebooted, or 'system dataplane restart' is run, it
             goes on translating with the old one - and both of those end every
             session it is carrying.
```

Não é um defeito, é um estado — e é um estado que **você escolhe quando encerrar**. Reiniciar o dataplane, por reboot ou pelo comando que a própria mensagem cita, carrega a versão nova e derruba todas as sessões traduzidas no momento em que o comando é dado. Por isso a caixa informa e não age sozinha: essa é uma janela de manutenção, não uma tarefa de rotina.

O sufixo entre parênteses identifica a árvore de onde aquele build saiu. Se ele terminar em `-dirty`, aquele build **não** é uma versão publicada: saiu de uma árvore com alterações não commitadas, e isso precisa aparecer antes de qualquer investigação começar pelo caminho errado.

Se o dataplane não responder, a linha diz isso — e não "sem plugin":

```
  plugin:    the dataplane is not answering, so its build is not known
             this box is not forwarding at all rather than forwarding with an
             old build: 'systemctl status vpp' and its journal say why the
             dataplane is silent
```

E se ele responder estando de pé **sem o plugin de CGNAT carregado**, a mensagem é outra, porque a correção é outra: aí a caixa encaminha e não traduz nada.

### O que esta tela não confere

A comparação acima é entre **dois** arquivos: o que está em disco e o que o dataplane carregou. A linha `Prisma Routing` é uma frase sobre cerca de trinta, e os outros vinte e oito não são conferidos aqui, de propósito: `show version` é rodado o tempo todo enquanto se trabalha, e refazer a conta a cada vez sairia caro para dizer que está tudo certo.

Quem confere todos é o **autoteste de boot**, uma vez por boot, contra a lista que a instalação deixou na caixa. Se algum arquivo não for da versão que a caixa informa, é lá que aparece, com o nome do arquivo. A página **Operação e diagnóstico** descreve essa linha e o que fazer com ela.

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
| `show system hardware` | os ajustes dos drivers das placas (módulos SFP+ não listados pelo `ixgbe`): o configurado, que vale a partir do próximo boot, e o que este boot tem |
| `show system management` | em qual VRF está a gerência da caixa: o configurado e o que o host tem em vigor — as regras, os serviços que atendem naquela VRF e as interfaces nela; o passo a passo está em [Gerência numa VRF própria](/s/wiki/doc/gerencia-numa-vrf-propria-J762fuX62R) |
| `show system load [seconds <1-60>]` | quão carregado está o encaminhamento, por worker do dataplane, numa janela de alguns segundos (5 por padrão): pacotes por segundo, vetores por chamada, voltas por segundo e a fração de ocupação; nomeia o worker mais ocupado, que é o limite da caixa, e dá o **piso** do que ele ainda carrega (pps sobre ocupação — o custo por pacote cai com a carga, então ele carrega mais que isso; abaixo de 5% de ocupação não estima). Mostra as perdas das placas na janela (`rx-miss`, `rx-no-buf`, `tx-error`) e o uso do pool de buffers. Não zera nenhum contador |
| `show traffic by-set` | o tráfego contado por conjunto de prefixos que o cliente da API definiu (por exemplo, um conteúdo): bytes de download e de upload de cada conjunto e a parte de cada um no total, e o que não está em nenhum conjunto (`other`), para que as partes somem 100%. O prefixo mais longo vence. Conta nas interfaces em que o CGNAT roda, antes de ele trocar um endereço |
| `show system tuning advice [seconds <1-60>] [host-topology]` | o ajuste desta caixa julgado pelo que ela tem e mede numa janela de alguns segundos (5 por padrão): cada achado com a medida, o limite e o porquê, e o que mudar, na caixa e — numa máquina virtual — no host. Não muda nada |
| `show system logging` | para onde vai o registro de eventos da caixa: cada destino syslog configurado em `system` > `logging` e se o vigia está conseguindo entregar (`sending`, `not reached: <motivo>`), com quantos eventos já mandou |
| `show system uptime` | desde quando a caixa, o dataplane (VPP) e o roteamento (FRR) estão no ar, o motivo do último boot quando foi registrado (`system reboot by <conta>`; senão `not recorded`) e quando a versão foi instalada. Um dataplane mais novo que a caixa aparece como `restarted after the boot`, e desde a 0.151.14 a linha `started by:` diz **por quê**, como a caixa registrou: o boot, um `system dataplane restart`, uma atualização, ou `nothing recorded: unexpected` quando nada na caixa pediu |
| `show version` | versões do Prisma Routing, do VPP e do FRR, **qual build o dataplane carregado é**, **quais daemons de roteamento estão rodando** e uma linha `uptime` com o tempo da caixa e do dataplane |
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

## Filtrando a saída com `|`

Qualquer `show` aceita filtros depois de uma barra vertical, e eles podem ser encadeados:

```
show running-config | section interface
show running-config | include timeout | count
show log | exclude vty | last 20
```

| Filtro | O que faz |
|--------|-----------|
| `include <texto>` | mantém as linhas que contêm o texto |
| `match <texto>` | o mesmo que `include`, para quem digita assim |
| `exclude <texto>` | descarta as linhas que contêm o texto |
| `section <texto>` | mantém o bloco que a linha casada abre, até a próxima linha que começa na coluna 0 |
| `count` | quantas linhas, em vez das linhas |
| `first <n>` | as primeiras n linhas |
| `last <n>` | as últimas n linhas |
| `no-more` | tudo de uma vez, sem parar no `--More--` |

O argumento pode ter espaços: `include mode deterministic` procura essas duas palavras juntas. Um par de aspas **em volta do argumento inteiro** é retirado antes da busca — `section "interface Gi"` procura `interface Gi` —, porque é assim que um pipe se escreve em qualquer shell e ninguém digitaria diferente. Uma aspa no meio do texto continua sendo um caractere procurado.

Um filtro que a caixa não conhece é **recusado**, com a lista do que existe — não ignorado. Ignorar responderia a pergunta que ninguém fez, sem nada na tela dizendo que foi isso que aconteceu. `first` e `last` sem número, ou com algo que não é número, também são recusados (`needs a number, not 'x'`).

## Saída maior que a tela: `--More--`

Numa sessão interativa, um `show` cuja saída passa da altura da tela para no `--More--`, com a linha `--More-- (space: next page, enter: next line, q: stop)`. A paginação é automática: não existe um filtro `| more` para pedi-la, e digitá-lo é recusado como qualquer filtro que a caixa não conhece.

| Tecla | O que faz |
|-------|-----------|
| espaço (ou qualquer outra tecla) | a próxima tela |
| Enter | a próxima linha |
| `q` ou Ctrl-C | para aqui; o resto não é mostrado e a sessão continua |

`| no-more` desliga a paginação para um comando: `show running-config | no-more`. Os filtros continuam valendo e a paginação vale para o que sobra deles, então `show running-config | include interface` só para se o resultado filtrado não couber.

**Não pagina**: `prismash -c`, `ssh <conta>@<caixa> "<comando>"` e qualquer saída que não vai para um terminal. Um script nunca fica esperando uma tecla.

O paginador é da própria VTY, e não o `more` ou o `less` do sistema. Os dois têm um atalho para abrir um shell (`!comando`), e entregar a saída a um deles daria shell a uma conta somente-leitura, que é justamente o que a caixa não dá.

`section` serve à forma desta configuração: um bloco é uma linha na coluna 0 mais tudo que está indentado embaixo dela. É como se pede a configuração de uma interface, ou de um pool, sem ler a caixa inteira.


:::info
**O filtro roda sobre o texto que o comando já produziu, depois das ocultações.** É isso que faz `show running-config | include password` ser seguro: o que o filtro enxerga é `<set, not shown>`, a mesma linha que você veria sem filtro nenhum. Nenhum filtro alcança o valor por trás dela.

A barra vertical só é filtro depois de um `show`. Numa declaração de configuração ela é um caractere de expressão regular ou de descrição — uma lista de AS-path é cheia delas — e tratá-la como filtro cortaria uma política em silêncio.

:::

## O que olhar primeiro

| Sintoma | Comando |
|---------|---------|
| "assinante sem internet" | `show cgnat subscriber <ip-interno>` |
| "pacotes sumindo" | `show cgnat drops` |
| "a rota está lá e o tráfego não passa" | `show route verbose` |
| "de quem era esse IP:porta?" | `show cgnat translation <ip> <porta>` |
| "o pool vai encher?" | `show cgnat top` |
| "o coletor está recebendo?" | `show cgnat logging` |
| "o que mudou aqui?" | `show cgnat history` |
| "o que eu estou prestes a aplicar?" | `show configuration compare` |
| "essa porta caiu ou alguém deu shutdown?" | `show interface terse` |
| "para que serve essa porta?" | `show interface description` |
| "o dataplane não tem interface nenhuma" | `show hardware` |
| "o enlace está cheio?" | `show interface utilization <nome>` |
| "quanta luz está chegando? erros de CRC?" | `show interface <nome> transceiver` |
| "a sessão BFD caiu?" | `show bfd peers` |
| "o que aconteceu nesta caixa?" | `show log` |

## Como ler a resposta de `show cgnat translation`

Este é o comando que responde uma ordem judicial, e a resposta dele **diz quanto vale como prova**. Não são a mesma coisa:

```mermaid
flowchart TD
    T["show cgnat translation<br/>&lt;ip-público&gt; &lt;porta&gt;"] --> Q{"A resposta traz…"}
    Q -->|"FORMULA<br/>past or present"| A["Determinístico.<br/>A conta é estável, logo vale<br/>para um instante passado —<br/>junto com show cgnat history."]
    Q -->|"BPA ou DETERMINISTIC RESERVE<br/>NOW ONLY"| B["BPA, ou bloco da reserva.<br/>Descreve o AGORA.<br/>O passado está nos registros<br/>IPFIX que foram ao coletor."]
```

Uma resposta de bloco BPA ou da reserva **nunca** afirma `FORMULA`. Essa recusa é deliberada: tratar uma alocação sob demanda como se fosse aritmética estável seria apresentar como prova algo que não sustenta a afirmação.

## O que cada resposta traz

| Comando | Na resposta você encontra |
|---------|---------------------------|
| `show cgnat subscriber <ip>` | o endereço público, a faixa de portas e `sessions N` |
| `show cgnat subscriber` de um IP fora dos pools | `not inside any configured pool` — é resposta, não erro |
| `show cgnat translation` | o assinante, mais `FORMULA`/`past or present`, ou `BPA` (ou `DETERMINISTIC RESERVE`)/`NOW ONLY` |
| `show cgnat top` | os assinantes mais carregados, com as portas que seguram (ex.: `3/512`) |
| `show cgnat drops` | seção *packets that did not get through* com o motivo, por exemplo `no pool for source address` |


:::info
`**show cgnat drops**` **não mistura sucesso com falha.** Pacotes traduzidos aparecem sob o próprio cabeçalho, fora da seção de descartes. O VPP conta as duas coisas como se fossem iguais; durante um incidente elas não são.

:::

# Ver também

* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt) — estes comandos aplicados a um problema real
* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) — o que responde pelo passado
