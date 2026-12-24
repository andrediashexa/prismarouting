# Serviços e ordem de boot

Os serviços da caixa, a ordem em que sobem e como ver cada um. Esta página faz parte de [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt).

# Serviços e ordem de boot

**Desde a 0.117.0 o dataplane e o roteamento rodam em containers.** A caixa instalada habilita `prisma-routing-containers.service` e desabilita `vpp.service` e `frr.service` — os três não podem rodar juntos, porque disputam os mesmos sockets, as mesmas hugepages e a mesma placa.

```mermaid
flowchart LR
    T["prisma-routing-tune<br/><i>isolcpus, hugepages, bind da placa</i>"] -->|Before| C["prisma-routing-containers<br/><i>vpp + frr em containers</i>"]
    C --> H["prisma-routing.service<br/><i>aplica a config salva</i>"]
    H --> S["prisma-routing-selftest<br/><i>relatório no console</i>"]
    W["card-watch.timer<br/><i>a cada 5s</i>"] -.->|se o dataplane desistir| C
```

| Serviço | Função |
|---------|--------|
| `prisma-routing-tune` | tuning de boot (isolcpus, hugepages); roda em **todo** boot, sem sentinela, e de novo em cada `system dataplane restart` |
| `prisma-routing-containers` | sobe o dataplane, o roteamento, o plano de gerência (a VTY), o exportador dos registros de CGNAT e, com PPPoE configurado, o plano de controle do PPPoE como containers |
| `prisma-routing-doors` | executa no host o que a VTY pede (contas, sshd, SNMP, reboot), só nas formas que conhece; cada pedido vira uma linha no journal. Mudanças são de root; atualização, reboot, desligamento e reinício do dataplane também de quem tem `operator`; perguntas que só leem, de qualquer conta |
| `prisma-routing-card-watch.timer` | a cada 5 segundos: devolve a configuração a um dataplane que o Docker subiu de novo depois de uma queda, e percebe um dataplane que o Docker desistiu de reiniciar, anota o motivo e devolve a placa ao kernel |
| `prisma-routing-backplane` | a rede interna própria dos containers, numa VRF separada, que não vaza para a tabela principal |
| `prisma-routing.service` | aplica a configuração salva (`prismash --load`) |
| `prisma-routing-selftest` | verifica e reporta no console |

**A VTY roda no container de gerência** (`prisma-routing_mgmt_1`). O login cai nela com o próprio usuário e os próprios grupos, então o papel de cada conta é o mesmo de antes. O container só tem uma rede interna própria, que alcança o host e nada além dele, e lê do host, só leitura, o que a VTY precisa saber da caixa: as placas, as rotas, os núcleos, se a caixa está na mídia de instalação. O que age no host passa pelo host: `ping`, `traceroute` e `mtr` saem pela rede do host; `install`, `system upgrade` e `system dataplane restart` rodam na VTY do host, no mesmo terminal (para uma conta com `operator` que não é root, a atualização e o reinício do dataplane rodam no host como uma unidade própria, e a VTY mostra o que ela escreve); `start shell` abre um shell no host, e só para `root` e para contas com o papel `administrator` - qualquer outra conta recebe a recusa, e um comando que ela passe pelo `ssh` é executado pela VTY, com o papel dela, e não por um shell. Se o container não estiver no ar, a VTY roda no host, e ninguém fica trancado para fora. Para voltar a VTY para o host numa caixa: `touch /etc/prisma-routing/vty-on-host`.

```
docker ps --format "{{.Names}} {{.Status}}"
```

Numa caixa saudável, a lista traz `prisma-routing_vpp_1` (o dataplane), `prisma-routing_frr_1` (o roteamento), `prisma-routing_mgmt_1` (a VTY) e `prisma-routing_logger_1` (o exportador dos registros de CGNAT por TCP, syslog e UDP), todos `Up`; com PPPoE configurado, também `prisma-routing_bng_1`. Sem o `logger` a caixa continua registrando: o próprio dataplane volta a enviar os registros, e `show cgnat logging` diz quem está enviando.

Antes de o compose ver o arquivo, a unit faz três coisas, e cada uma existe porque uma caixa que pulou aquela etapa subiu errada:


1. **carrega as imagens** que a mídia trouxe (`/usr/lib/prisma-routing/images.tar.gz`) e escreve a tag encontrada onde o compose a lê — sem isso a caixa pediria uma imagem a um registry, e um appliance não tem rota para nenhum;
2. **escreve o nó de device da placa** que este boot vinculou, porque qual nó é depende do driver que a caixa conseguiu usar;
3. depois de subir, **entrega o segmento da API binária ao grupo** `vpp`, que é o que permite uma conta de operador configurar a caixa.

### Quando o dataplane desistiu

O dataplane em container tenta subir cinco vezes. Depois disso o Docker desiste, e a cada 5 segundos o vigia confere: achando o dataplane parado, ele **anota por quê** — o estado do container, o código de saída e as últimas oitenta linhas que o dataplane escreveu — em `/var/log/prisma-routing/why-the-dataplane-stopped`, e só então devolve a placa ao kernel, uma vez por boot.

O mesmo vigia cuida de dois casos antes desse. Um dataplane que caiu e que o Docker subiu de novo volta sem configuração nenhuma, e o vigia põe nele a configuração em vigor, alguns segundos depois. E um dataplane que saiu sozinho com status 0, sem ninguém mandar (o Docker não reinicia esse), é iniciado de novo, até cinco vezes por boot.

Esse arquivo é a primeira coisa a ler numa caixa que subiu sem encaminhar. Reiniciar a caixa apaga o log do container, e o arquivo fica justamente porque reiniciar é a primeira coisa que qualquer um faz. Quando ele existe, a VTY e o autoteste apontam para ele em vez de mandar consultar o log do container, que naquela caixa está vazio.

Duas decisões que valem entender:

* **Nenhuma unit “puxa” um dataplane.** `Requires=` e `Wants=` *iniciam* o que nomeiam: numa caixa em containers isso subiria um segundo dataplane ao lado do que está rodando. O que existe é `After=`, que só ordena.
* **Não existe** `**ExecStop**` **que apague configuração.** A configuração vive no VPP. Parar o serviço **não** apaga pools de produção — remover um pool é ação do operador, pela VTY.

### Voltar para as units

Dois comandos, e a caixa continua respondendo pela placa depois deles:

```sh
systemctl disable --now prisma-routing-containers.service
systemctl enable --now vpp.service frr.service
```

Esses dois comandos são percorridos a cada release, numa caixa instalada de verdade, que depois é conferida: ela volta a responder pela placa e volta a aplicar a configuração salva no boot. Um caminho de volta que ninguém percorreu não é um caminho de volta.

`prisma-routing.service` espera o dataplane **aceitar comandos** antes de aplicar configuração: o container é criado antes de o VPP dentro dele estar servindo — e, nas units, o systemd considera o `vpp.service` iniciado assim que o processo sobe. Nos dois casos o socket da CLI e os plugins demoram mais um pouco, e aplicar antes disso falha de forma intermitente.

Essa espera **se explica no console**, que é onde a pessoa está:

```
waiting for the dataplane to accept commands
(VPP is up; its CLI socket and plugins take a moment longer)
still waiting: 5s of at most 60s
the dataplane answered after 5s
```

Três desfechos, ditos de formas diferentes: uma espera curta o bastante para ninguém notar **não diz nada**; uma que termina normalmente **não deixa aviso**; e um estouro de tempo diz o que custou — *a configuração de CGNAT NÃO foi aplicada*.


:::info
O limite de 60 segundos é generoso de propósito: o VPP responde em 5 a 21 segundos numa VM sem hugepages e com um worker, e uma caixa com 32 GB de hugepages e dezesseis workers demora mais.

:::

O tuning roda em todo boot justamente para que uma mudança em `tune.env` ou uma troca de NIC seja honrada.

### `rx queues`: o que a placa abriu, e não só o que foi pedido

O autoteste lê, do dataplane em execução, quantas filas de recepção cada placa realmente abriu, e compara com o que o ajuste de boot pediu para aquela placa:

```
  [ ok ] rx queues: 1 of 1 on enp6s0, as requested (1)
```

`1 of 1` é o que a placa abriu e o máximo que ela tem; o nome é o que o dataplane dá à placa, que é o nome que ela tinha no Linux. Quando o que foi aberto difere do pedido, a linha vira aviso e diz por que isso importa:

```
  [warn] rx queues: 1 of 1 on enp6s0, 4 requested
         the tuner asked for one queue per worker, capped at
         what the card reported, and the dataplane opened 1:
         at most 1 worker(s) receive from this card, and the
         other workers receive nothing from it.
```

O ajuste de boot dimensiona os workers pelo processador e pede uma fila por worker, limitado ao que a placa informou. Cada fila é entregue a um worker: uma placa com menos filas do que o pedido entrega o que tem, só esse número de workers recebe dela, e os outros não recebem nada dessa placa. A caixa encaminha, mas com uma fração do que o processador poderia fazer.

Há um caso pior: o driver recusa a placa e não abre fila nenhuma, embora o dataplane ainda liste a contagem com que ela foi configurada. O autoteste lê o estado do driver junto com a contagem e trata isso como falha, não como fila aberta:

```
  [FAIL] rx queues: none opened on enp6s0
        'show hardware-interfaces' marks the card pmd-init-fail, so the
        1 of 1 it lists were configured and never opened:
        the driver refused the port and the card carries no
        traffic. 'journalctl -u vpp' has the driver's reason.
```

Essa mesma placa aparece como interface em estado `error`, algumas linhas abaixo.

A palavra `requested` fica só para a caixa em que nada pôde ser lido. O número é o que foi **pedido**, e a linha de baixo diz que é só isso:

```
  [ ok ] rx queues requested: num-rx-queues 4
         what the dataplane opened could not be read: it is not
         answering, so the count in effect is unknown on this box.
```

Numa caixa que não entregou placa nenhuma ao dataplane, e por isso não pediu nada, a linha diz isso por extenso em vez de sair vazia:

```
  [ ok ] rx queues requested: default (1 per interface, one worker takes all)
         the dataplane holds no card that reports its queues, so
         there is no count in effect to read back.
```

Nesse mesmo boot, o que a caixa **pediu** e o que ela **recebeu** são conferidos um contra o outro — e o que é lido de volta é o que o **kernel** está fazendo, não o que o arquivo gerado pediu. Um parâmetro pode se perder em três lugares: o `update-grub` não rodou, a caixa não reiniciou desde então, ou o kernel viu e recusou. Uma appliance que se diz ajustada quando o kernel não aceitou o parâmetro é pior que uma que não diz nada.

São **quatro** respostas por regra, e nenhuma delas se confunde com outra:

| Linha no autoteste | O que significa |
|--------------------|-----------------|
| `[ ok ] every tuning rule this box can read back is in effect (2)` | tudo que dava para conferir está valendo, e diz quantas regras foram |
| `[warn] requested and NOT in effect: isolcpus` | foi pedido e o kernel não está fazendo. A linha de baixo diz o que ele está fazendo em vez disso |
| `[info] cannot be read on this box: nohz_full` | esta caixa não expõe jeito de ler se pegou. Não é "pegou" nem "não pegou" |
| `[info] not requested on this box: 99-prisma-routing.conf` | ninguém pediu esse ajuste aqui. Uma caixa deliberada não pode ter a cara de uma caixa quebrada |

Medido numa caixa cujo kernel recusou o isolamento:

```
  [warn] requested and NOT in effect: isolcpus
         cpu(s) 1-3 were asked for and the kernel is not isolating them
```

A linha verde **não sai** ao lado de uma regra recusada: uma caixa com metade do ajuste no chão não é uma caixa ajustada. E duas regras caem em `cannot be read` em hardware real — o `rcu_nocbs`, que não tem leitura fora de um debugfs só de root, e a lista de CPUs do `irqbalance`, que fica no ambiente do daemon.

Três outras linhas valem a pena reconhecer no console:

| O que aparece | O que significa |
|---------------|-----------------|
| `deep C-states left enabled on purpose` | você pôs `PRISMA_LOW_LATENCY=0` e a caixa está fazendo o que foi mandada. Não é aviso |
| `booted a command line older than that file` | `tune.env` foi editado e a caixa ainda não reiniciou desde então. Reinicie para valer |
| `the kernel exposes no idle-state driver` | numa máquina virtual não há estado de energia para desligar, então esse ajuste não muda nada ali |

Um valor que a caixa não aceita em `tune.env` também aparece aí, com os valores que ela aceita no lugar. O que cada variável aceita está em *Dimensionamento e requisitos*.

### Quando a linha inteira de boot se perdeu, é **uma** linha

Se o arquivo gerado pede onze parâmetros e o boot não trouxe nenhum, isso é um fato só sobre a caixa — o `update-grub` não rodou, ou ela não reiniciou desde então — e não onze fatos. O autoteste diz uma vez:

```
  [warn] requested and NOT in effect: the kernel command line
         the generated file asks this boot for 11 parameter(s) and it carries
         none of them: update-grub has not run since that file was written, or
         the box has not rebooted since. Run update-grub and reboot
```

Onze cópias da mesma frase num console de oitenta colunas são vinte e duas linhas empurrando todo o resto para fora da tela, e uma tela que não cabe é uma tela que ninguém lê.

### E quando o próprio conferidor não está lá

Duas linhas separam *"o ajuste não pegou"* de *"ninguém conseguiu conferir"*:

| Linha no autoteste | O que significa |
|--------------------|-----------------|
| `[warn] prisma-routing-tune is not on this box, so what the kernel did with the tuning cannot be read here at all` | não há conferidor nesta caixa. Nada foi medido |
| `[warn] prisma-routing-tune could not say what tuning is in effect, so this box is unmeasured rather than confirmed` | o conferidor está lá e não respondeu. Também não foi medido |

Nenhuma das duas diz que o ajuste está valendo, e nenhuma diz que não está. Uma caixa **não medida** e uma caixa **conferida e boa** não podem ter a mesma cara na tela, que é o que uma ausência de linha faria com as duas.

Existe ainda uma quinta resposta que uma caixa entregue não deve ver:

```
  [warn] no way to read back a parameter this box sets: <parâmetro>
```

Ela quer dizer que a caixa escreve um parâmetro para o qual não existe leitura de volta — ou seja, algo que ela pede e nunca vai conseguir conferir. Se ela aparecer, o que está acontecendo é que a caixa ganhou um ajuste novo sem ganhar o conferidor dele.

# Ver também

* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt) — a página que reúne este assunto
