# show interface transceiver: o módulo óptico

Esta página mostra como ler o módulo óptico de cada porta: quem fez, quanta luz chega e se algum valor passou dos limites. Use quando um enlace óptico está com erro, cai sozinho ou não sobe.


:::info
**Em poucas palavras:** `show interface <nome> transceiver` lê o módulo (SFP, SFP+, QSFP). Com **DDM** (o diagnóstico que o módulo grava), mostra temperatura, tensão, corrente do laser e potências de TX e RX, ao lado dos limites **que o próprio módulo grava**, e diz se passou de algum. É a mesma leitura que o switch do outro lado dá.

:::

# Os comandos

```
show interface transceiver
show interface <nome> transceiver
```

O primeiro mostra todas as portas; o segundo, uma só. É a mesma leitura que o `display transceiver ... verbose` do switch do outro lado dá, e é a que se compara com ela.

# Exemplo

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

Neste exemplo, tudo está `ok` menos a potência de RX: −19,00 dBm está abaixo do aviso baixo do módulo (−18,01 dBm). Chega pouca luz.

# Como ler

## O cabeçalho

| Linha | O que significa |
|-------|-----------------|
| Primeira linha | O tipo do módulo, o conector e o comprimento de onda |
| `vendor`, `part`, `serial` | Quem fez, o modelo, a revisão, o número de série e a data |
| `read from` | **De onde** os bytes vieram (abaixo) |
| `ddm` | Como o diagnóstico é calibrado e se o RX é uma média |

`read from`: numa placa do dataplane, a leitura é pelo próprio DPDK, sem tirar a placa do dataplane e sem parar o encaminhamento. Numa placa do Linux (a de gerência, uma placa *hot* em AF_XDP, uma porta af_packet), é pelo host, como o `ethtool -m` lê.

## A tabela de valores

| Linha | O que mede |
|-------|------------|
| `temp (C)` | A temperatura do módulo |
| `voltage (V)` | A tensão de alimentação |
| `bias (mA)` | A corrente do laser |
| `tx power` | A luz que o módulo envia, em mW e em dBm |
| `rx power` | A luz que chega, em mW e em dBm |

* **A potência vem em mW e em dBm**, com os limites nas duas unidades. Um receptor que lê 0 mW não tem dBm: a linha diz `-inf`, e o estado `no light`. Quer dizer sem luz chegando, não um nível baixo.
* **O estado** é onde o valor está contra os limites do módulo: `ok`, `high warn`, `low warn`, `high alarm`, `low alarm`. Estar **exatamente** no limite não é passar dele, como o próprio módulo marca.
* Um módulo que não grava limites (todos zero) mostra `-` nas colunas e nenhum estado, e não "tudo em alarme".
* **Um QSFP** mostra as quatro faixas: `bias1` a `bias4`, `tx1` a `tx4`, `rx1` a `rx4`.
* **Sem DDM, cabo de cobre, gaiola vazia:** cada um diz o que é, numa linha, em vez de uma tabela de zeros.
* **Calibração externa** (SFF-8472) é aplicada: o módulo grava a contagem bruta do conversor e as constantes, e a tela mostra o valor já calibrado.

# Quando a leitura não acontece

| Mensagem | Quer dizer |
|----------|------------|
| `the card's driver cannot read a module` | Um driver sem acesso ao módulo (virtio, por exemplo) |
| `no module answered` | Gaiola vazia, ou um módulo que não responde |
| `unavailable` | Um dataplane que não é o build para o qual a caixa foi feita; a caixa não tenta |

# O custo da leitura

* O módulo é lido por I2C, e no 82599 (X520) cada byte é uma transação de fração de milissegundo.
* A caixa lê a identidade e os limites uma vez por minuto e, no resto das vezes, só os 24 bytes das leituras.
* Dois pedidos em menos de 2 segundos (a tela e o SNMP, por exemplo) custam uma leitura só.
* A leitura roda na thread principal **sem parar os workers**: numa caixa com workers, o encaminhamento não sente. Numa caixa sem workers, a thread principal é a que encaminha, e cada leitura a ocupa por alguns milissegundos.

# As notas no `show interface`

Duas notas aparecem embaixo da lista do `show interface` quando valem. São notas, não erros: a porta encaminha, e a nota diz onde olhar.

```
  enp1s0: rx power -19.00 dBm, below its low warning (-18.01 dBm)
    'show interface enp1s0 transceiver' has the module's levels
  enp1s0: 0.58% of received frames failed their CRC (60,674 of 10,460,674)
    since the counters started: look at the fibre, the connectors and the
    modules at both ends; 'show interface enp1s0 transceiver' has this end's
```

| Nota | Quando aparece |
|------|----------------|
| `rx power ... below its low warning` | A potência de RX de um módulo passou de um dos avisos dele |
| `... failed their CRC` | Os erros de CRC de uma porta passam de **0,01%** dos quadros recebidos desde que os contadores começaram, e são pelo menos dez (para que um enlace que pegou meia dúzia ao subir não diga isso para sempre) |

**Por que 0,01% já é problema.** Óptica e fibra limpas não contam erro nenhum: a taxa de erro especificada de um enlace de 10G é de 1 bit em 10¹², alguns quadros por dia. Uma taxa desse tamanho é fibra, conector ou módulo. A porta que motivou essa nota contava 0,58%: 58 vezes acima.

# Ver também

* [show interface: as interfaces do dataplane](/s/wiki/doc/show-interface-as-interfaces-do-dataplane-GCEAZG3SAX) — a visão geral
* [show log: o que aconteceu na caixa](/s/wiki/doc/show-log-o-que-aconteceu-na-caixa-dLmanbe3Kc) — o tipo `transceiver` registra módulos trocados e RX além do limiar
