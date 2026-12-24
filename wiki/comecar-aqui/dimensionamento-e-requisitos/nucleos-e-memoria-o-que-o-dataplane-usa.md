# Núcleos e memória: o que o dataplane usa

Quantos núcleos a caixa usa e o que sobra para o plano de controle, e como ela calcula a memória do dataplane. Esta página faz parte de [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s).

# Quantos núcleos, e o que sobra para o plano de controle

O equipamento entrega ao dataplane **todos os núcleos físicos do processador que atende a placa de rede, menos o primeiro**. Esses núcleos ficam isolados: o escalonador do Linux não coloca mais nada neles, e cada um roda uma thread de encaminhamento que nunca dorme. O primeiro núcleo fica com o sistema operacional, com o roteamento, com a VTY, com o SSH - e com a thread principal do dataplane.

Numa caixa de 4 ou 8 núcleos isso é equilibrado. Num processador de 32 núcleos, não: são 31 núcleos encaminhando e **um** carregando tudo o que não encaminha. E a thread principal do dataplane, que está nesse mesmo núcleo, precisa parar o encaminhamento por um instante uma vez por segundo para fazer a manutenção das sessões. Quanto mais trabalho de controle disputa esse núcleo, mais tempo ela espera para ser escalonada - e o encaminhamento espera junto.

| Núcleos do processador | Encaminhando | Para todo o resto |
|-----------------------:|-------------:|------------------:|
| 4                      | 3            | 1                 |
| 8                      | 7            | 1                 |
| 32                     | 31           | 1                 |

## Devolvendo núcleos

`workers <n>`, em `system` > `cpu` na VTY (a partir da 0.146.1; antes, só editando `PRISMA_MAX_WORKERS` em `/etc/prisma-routing/tune.env`), limita quantos núcleos físicos viram threads de encaminhamento. Ele **vem vazio**, e vazio significa sem limite - exatamente o comportamento acima. Preenchendo, os núcleos liberados deixam de ser isolados e voltam para o escalonador, onde o roteamento e a VTY podem usá-los de fato.

Cada núcleo devolvido é aquela fatia da capacidade de encaminhamento. Não existe um valor padrão porque a troca depende de quanto trabalho de controle a caixa carrega: uma caixa que só recebe rota padrão quase não tem plano de controle; uma que recebe duas tabelas cheias, refaz política BGP e ainda serve consultas tem bastante.

**Diminuir o número de workers custa um boot; aumentar custa dois, e o segundo é diferente.** Medido:

| O que você faz | Próximo boot | O boot seguinte |
|----------------|--------------|-----------------|
| Baixa o limite (menos workers) | já sobe com menos workers | os núcleos liberados saem do isolamento e voltam para o escalonador |
| Sobe o limite, ou apaga o valor | sobe **em modo conservador**: sem workers, sem hugepages, sem placa de dados | sobe com o plano completo |

O modo conservador do segundo caso não é um defeito: o equipamento não pode fixar um worker num núcleo que o kernel ainda não isolou, e isolar é coisa de linha de comando do kernel, que só vale no boot seguinte. Mas é uma caixa sem encaminhamento por um boot. **Programe essa mudança para uma janela**, e confira o self-test do primeiro boot antes de dar por encerrado.


:::info
**O self-test de boot diz de que lado a sua caixa está.** Ele imprime quantos núcleos sobraram para o plano de controle e avisa quando sobrou **um** havendo mais de um isolado - ou seja, quando havia núcleo para devolver e não foi devolvido. Uma caixa de dois núcleos não recebe esse aviso: ela não tem o que devolver.

:::


:::warning
**O plano de controle fica preso aos núcleos que não são do dataplane.** A cada boot, a caixa prende o sistema, o roteamento, o SSH, a VTY e os containers de controle a todos os núcleos que o kernel não isolou, e o dataplane roda num grupo à parte, com os workers nos núcleos dele. Antes isso era só herança: medido numa caixa de 4 núcleos com 1 a 3 isolados, o roteamento e o SSH podiam rodar em qualquer um dos quatro, e um shell que pedisse o núcleo 3 conseguia. Agora o mesmo pedido é recusado, e `show system cpu` mostra a quais núcleos o plano de controle está preso.

Quem decide quanto de CPU o plano de controle tem é a divisão dos núcleos por papel, logo abaixo, e isso é uma decisão de dimensionamento, não um limite de processo.

:::

## Núcleos por papel: plano de controle, thread principal e workers

Os núcleos físicos do processador que atende a placa são distribuídos nesta ordem: primeiro os do **plano de controle**, depois - se pedido - um só para a **thread principal do dataplane**, e o resto vira **worker**. Isso se configura na VTY, em `system` > `cpu`:

```
prisma# [edit] system
prisma# [edit system] cpu
prisma# [edit system / cpu] control-plane 2
prisma# [edit system / cpu] main-thread dedicated
prisma# [edit system / cpu] commit
```

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `control-plane <n>` | quantos núcleos físicos ficam com o sistema, o roteamento, o SSH, a VTY e os containers | `1`    |
| `main-thread shared` | a thread principal do dataplane divide o primeiro núcleo do plano de controle | sim    |
| `main-thread dedicated` | a thread principal ganha um núcleo só dela, isolado como o de um worker; custa um worker | não    |
| `workers <n>` | no máximo `n` workers; os núcleos que sobram ficam com o Linux, sem ser isolados | um worker por núcleo restante |
| `cgnat-workers <n>` | quantos workers traduzem; os outros só recebem da placa e entregam ao worker dono do assinante | todos fazem as duas coisas |
| `no control-plane`, `no main-thread`, `no workers`, `no cgnat-workers` | volta ao padrão |        |

**Por que dar um núcleo à thread principal:** uma vez por segundo ela para os workers para expirar sessões, e o encaminhamento espera enquanto ela não roda. Dividindo núcleo com o roteamento, ela espera o roteamento - numa tabela BGP cheia convergindo, isso aparece. Num núcleo só dela, não espera ninguém.

**Workers de RX e workers de CGNAT.** Por padrão, todo worker recebe pacotes da placa e também traduz. Com `cgnat-workers <n>`, os últimos `n` workers ficam só com a tradução, e os outros só recebem e entregam cada pacote ao worker dono daquele assinante. Isso custa uma entrega entre workers por pacote; se compensa depende do tráfego e da máquina, e é exatamente o que um benchmark mede comparando os dois jeitos. Medido num laboratório com três workers e o 0 só recebendo: todo pacote entrou pelo worker 0, a tradução aconteceu só nos workers 1 e 2, e o pool dinâmico ficou dividido entre esses dois.

Pedir tantos workers de CGNAT quanto a caixa tem não separa nada: pelo menos um precisa receber, e a caixa diz isso no relatório de boot.

**O worker vem primeiro.** Numa caixa pequena demais para o que foi pedido, a caixa mantém pelo menos um worker, abre mão primeiro do núcleo dedicado e depois de núcleos do plano de controle, e diz isso no relatório de boot com uma linha `WARNING`.

A mudança vai para `tune.env` (`PRISMA_CONTROL_PLANE_CORES`, `PRISMA_MAIN_THREAD` e `PRISMA_CGNAT_WORKERS`) e **vale no boot seguinte**, como tudo o que é isolamento de núcleo - e com a mesma regra da seção anterior: tirar núcleos do plano de controle isola núcleos que não estavam isolados, e isso passa por um boot em modo conservador antes do plano completo. `show system cpu` mostra lado a lado o que está configurado e o que este boot está rodando:

```
prisma> show system cpu
configured, in effect from the next reboot:
  control-plane cores   2
  VPP main thread       dedicated
  VPP workers at most   every core left
  CGNAT workers         all, each also receiving
this boot:
  VPP main thread       core 0
  VPP workers           1-3
  translating workers   all of them
  isolated from Linux   1-3
  control plane held to 0
```

`show system tuning advice` diz se o layout que está rodando é o que a caixa deveria ter — workers desiguais, filas que não batem, thread principal sobrando ou faltando — com a linha da VTY que muda isso, e traz uma tabela de 4 a 32 vCPUs com a divisão recomendada e os workers que o ajuste da caixa tira de cada uma. Numa VM, traz também a fixação de CPUs para o hipervisor: veja [Rodar o Prisma Routing numa máquina virtual](/s/wiki/doc/rodar-o-prisma-routing-numa-maquina-virtual-4l9Vu3QoL5).

## Memória por papel: plano de controle, CGNAT e buffers

A RAM da caixa se divide em dois lados. As **hugepages** são do dataplane: a memória do CGNAT (sessões e assinantes), os buffers de pacote e uma folga. O **resto** é do plano de controle: o sistema, o roteamento, o SSH, a VTY e os containers. Uma hugepage nunca é devolvida para ninguém, então o que o plano de controle tem garantido é exatamente a RAM que não virou hugepage.

Os três números se configuram na VTY:

```
prisma# [edit] system
prisma# [edit system] memory
prisma# [edit system / memory] control-plane 12
prisma# [edit system / memory] buffers 65536
prisma# [edit system / memory] commit
```

| Comando | O que faz | Sem ele |
|---------|-----------|---------|
| `system memory control-plane <GB>` | a RAM que o plano de controle mantém, fora das hugepages | um quarto da RAM, no mínimo 2 GB |
| `system memory buffers <n>` | quantos buffers de pacote por nó NUMA | 16384 por worker |
| `nat cgnat memory <GB>` | a memória das sessões e dos assinantes do CGNAT | calculada pela meta de assinantes |

Uma tabela BGP completa ocupa uns 840 MB no bgpd e uns 550 MB no zebra, medidos. Uma caixa que recebe duas tabelas completas e ainda serve consultas quer mais do que o padrão numa máquina pequena. Se a soma pedida passar do que a RAM dá, o boot limita as hugepages e diz isso no relatório.

Vale no boot seguinte, porque as hugepages são reservadas na linha de comando do kernel. `show system memory` mostra lado a lado o configurado e o que este boot tem:

```
prisma> show system memory
configured, in effect from the next reboot:
  control plane keeps   12 GB
  CGNAT memory          8 GB
  packet buffers        65536 per NUMA node
this boot:
  RAM                   16.0 GB
  hugepages             4.0 GB
  VPP main heap         2G
  packet buffers        49152 per NUMA node
  statistics segment    VPP default, 32M
  control plane uses    3.0 GB
```

## O que o arquivo de ajuste aceita

`/etc/prisma-routing/tune.env` é lido a cada boot, e cada valor dele tem uma forma. Um valor fora dessa forma é **recusado em voz alta**, com o nome da variável e o valor entre aspas, e a caixa usa o padrão de fábrica no lugar.

| Variável | Aceita | De fábrica | Se for recusado |
|----------|--------|------------|-----------------|
| `PRISMA_DATAPLANE_IF` | nome de interface, ou vazio | vazio      | —               |
| `PRISMA_SUBSCRIBERS` | só dígitos | `200000`   | `200000`        |
| `PRISMA_LOW_LATENCY` | `1` ou `0`, mais nada | `1`        | `1`             |
| `PRISMA_MAX_WORKERS` | só dígitos, ou vazio para sem limite | vazio      | sem limite      |
| `PRISMA_CGNAT_MEMORY_GB` | GB inteiros, ou vazio para a estimativa por `PRISMA_SUBSCRIBERS` | vazio      | a estimativa    |
| `PRISMA_CONTROL_PLANE_CORES` | só dígitos, 1 ou mais, ou vazio | vazio (um núcleo) | um núcleo       |
| `PRISMA_MAIN_THREAD` | `shared` ou `dedicated`, ou vazio | vazio (`shared`) | `shared`        |
| `PRISMA_CGNAT_WORKERS` | só dígitos, 1 ou mais, ou vazio | vazio (todos) | todos fazem as duas coisas |
| `PRISMA_CONTROL_PLANE_MEMORY_GB` | GB inteiros, 1 ou mais, ou vazio | vazio (um quarto da RAM) | um quarto da RAM |
| `PRISMA_BUFFERS_PER_NUMA` | só dígitos, ou vazio | vazio (16384 por worker) | 16384 por worker |

`PRISMA_LOW_LATENCY=1` desliga os estados profundos de economia de energia do processador, desliga as páginas grandes transparentes e mantém o governador de frequência em `performance`. Custa energia e compra rajada previsível, e é por isso que vem `1`: isto é um roteador. `0` deixa os três em paz, para uma caixa que precisa economizar mais do que precisa encaminhar.


:::warning
**Escreva exatamente** `**1**` **ou** `**0**`**.** Um valor como `true` ou `sim` é recusado: a caixa diz qual variável recusou, com que valor, e quais são os dois valores que ela aceita e o que cada um faz. Ela segue com `1` e o boot continua.

Isso é deliberado: um erro de digitação **não** pode custar o ajuste da caixa. Uma configuração ignorada você conserta editando uma linha; um boot que falha no meio do ajuste deixa a linha de comando do kernel dizendo uma coisa e o arquivo do dataplane dizendo outra, e aí a caixa encaminha pela metade sem contador nenhum para mostrar.

:::

**Mudou** `**tune.env**`**? Só vale no boot seguinte.** Isolamento de núcleos, hugepages e estados de energia são linha de comando do kernel. Quando o arquivo já diz uma coisa e a caixa ainda está rodando a linha antiga, o self-test de boot diz isso com todas as letras, em vez de dar a caixa por ajustada.

**E ele lê o que o kernel fez, não o que foi pedido.** Um parâmetro pode se perder em três lugares — o `update-grub` não rodou, a caixa não reiniciou, ou o kernel viu e recusou —, e a caixa que pediu páginas de 1 GB num processador que não tem página de 1 GB ficou a vida inteira dizendo que estava ajustada. São dezesseis regras lidas de volta da máquina em funcionamento, cada uma em um de quatro estados: **valendo**, **pedido e não valendo**, **não dá para ler nesta caixa** e **não foi pedido aqui**. Os quatro estão descritos, com as linhas que a caixa imprime, em *Operação e diagnóstico*.

## O self-test confere os núcleos que o dataplane recebeu

O equipamento calcula o plano de núcleos a cada boot e o grava em um arquivo que o dataplane lê ao iniciar. Duas coisas podem sair do lugar sem nenhum sintoma:

* o dataplane pode estar rodando desde **antes** da última mudança de plano, e nesse caso ele continua nos núcleos com que subiu enquanto a tela reporta o plano novo;
* a linha de comando do kernel pode não ter acompanhado, e nesse caso uma thread de encaminhamento divide o núcleo com todo o resto.

Nos dois casos a caixa dá boot, encaminha, responde a tudo e entrega uma fração da capacidade. **Não há contador que denuncie isso**: uma thread que nunca dorme marca 100% de uso tendo ou não o núcleo só para ela.

Por isso o self-test não confere o arquivo: ele confere onde o kernel realmente colocou as threads do dataplane e quais núcleos o kernel realmente está isolando, e reclama quando os três não concordam. Reiniciar o dataplane resolve o primeiro caso; o segundo pede um `update-grub` e um reboot.

# Como a caixa calcula a memória do dataplane

A cada boot, o `prisma-routing-tune` decide quantas páginas de 1 GB (hugepages) o kernel reserva para o VPP. É memória que sai do Linux e fica dedicada ao dataplane. Dentro dela fica o **heap principal**, que é a memória do CGNAT: todas as sessões, as duas tabelas de sessão e os registros de assinante moram ali.

## Dando ao CGNAT uma memória sua

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] memory 8
prisma# [edit nat / cgnat] exit
prisma# [edit nat] exit
prisma# [edit] commit
```

O `commit` diz quantas sessões esse número comporta e que ele **vale a partir do próximo reboot**: a memória é reservada pela linha de comando do kernel, e até lá o dataplane tem a que tinha no boot. Dê `save` e reinicie na sua janela. `no memory` volta para a estimativa.

**Como escolher o número.** O que decide é o número de **sessões** abertas ao mesmo tempo, não o de assinantes. Medido: cerca de 300 bytes por sessão com milhões delas, e menos de 1 KB por assinante. 200 mil assinantes com 100 sessões cada são 20 milhões de sessões, uns **6 GB**. Com 300 sessões cada, uns 17 GB.

`show cgnat memory` mostra o tamanho do heap, quanto está em uso, quantas sessões ainda cabem, quantas foram recusadas por falta de memória e se o número dado já está em vigor.

## A conta

**1. A memória do CGNAT.** O número que você deu. Sem ele, uma estimativa: `PRISMA_SUBSCRIBERS` × 13,5 KB, arredondado para GB, no mínimo 1. Com o padrão de 200000 dá **3 GB**, umas 45 sessões por assinante.

**2. Buffers de pacote.** 1 GB para cada 4 workers, arredondando para cima, no mínimo 1. Numa máquina de 8 núcleos, 1 fica para o sistema e 7 viram workers: **2 GB**.

**3. Folga.** **1 GB**, fixo, para o resto da memória física do VPP.

**4. O desejado** é a soma. Com 8 GB dados: 8 + 2 + 1 = **11 GB**.

**5. O teto pela RAM da máquina.** O Linux, o Docker e o FRR ficam fora das hugepages, com `máx(2, RAM ÷ 4)` GB. A RAM entra em GB inteiros, arredondada para baixo: uma VM de "16 GB" mostra uns 15,6, que viram 15. Então ficam 3 GB para o sistema, o teto é 12, e a caixa reserva **mín(11, 12) = 11 GB**.

**6. O heap** é o reservado, menos os buffers, menos a folga: 11 − 2 − 1 = **8 GB**, exatamente o que foi dado. **Não há mais teto de 2 GB**: esse teto segurava qualquer caixa em uns 10 milhões de sessões, fosse qual fosse a RAM.

| RAM da VM | Memória do CGNAT pedida | Reservado | Heap do CGNAT | Sessões, cerca de |
|-----------|-------------------------|-----------|---------------|-------------------|
| 8 GB      | estimativa (3 GB)       | 5 GB      | 2 GB          | 6 milhões         |
| 16 GB     | 8 GB                    | 11 GB     | 8 GB          | 27 milhões        |
| 32 GB     | 16 GB                   | 19 GB     | 16 GB         | 56 milhões        |

Quando o teto corta o desejado, o log do ajuste avisa quantos GB faltaram. Abaixo de 2 GB a caixa não reserva nada e sobe no perfil conservador, que funciona mas não tem desempenho.

**Quando o heap enche, a caixa recusa a sessão nova e conta**, e o dataplane continua de pé: as sessões que já existem seguem traduzindo.

# Memória por estrutura

| Estrutura | Dimensionamento | Ordem de grandeza |
|-----------|-----------------|-------------------|
| Bitmap de portas | `block-size` bits por assinante ativo | 64 bytes com blocos de 512 → \~13 MB para 200 mil assinantes |
| Sessões   | um pool e duas tabelas por worker | \~300 bytes por sessão, medido com 2 milhões de sessões |
| Posse de bloco (modo dinâmico) | 4 bytes por bloco, por fatia de worker |                   |

A tabela de sessões é ajustada com:

```
nat
 cgnat
  session-table buckets <n> memory <MB>
  exit
 exit
```

O padrão é 16 mil buckets. **O número de** `**memory**` **não dimensiona nada:** as tabelas, como todas as sessões, ficam no heap principal do dataplane, e é esse heap que enche.

**Quem decide a memória é o número de sessões, não o de assinantes.** Medido: um assinante custa menos de 1 KB, e uma sessão cerca de 300 bytes quando são milhões. 200 mil assinantes com 100 sessões cada são 20 milhões de sessões, uns 6 GB.

Quando o heap enche, a caixa **recusa a sessão nova e conta**, e o dataplane continua de pé: as sessões que já existem seguem traduzindo. O contador aparece como `no memory for a new session`. Antes disso o dataplane caía inteiro, levando todos os assinantes junto.

# Ver também

* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s) — a página que reúne este assunto
