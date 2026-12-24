# show interface: as interfaces do dataplane

Tudo o que `show interface` mostra de cada porta do dataplane, e como ler. Esta página faz parte de [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4).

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

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a página que reúne este assunto
