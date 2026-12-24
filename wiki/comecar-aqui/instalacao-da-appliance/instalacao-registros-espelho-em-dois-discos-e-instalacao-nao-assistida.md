# Instalação: registros, espelho em dois discos e instalação não assistida

Onde ficam os registros de conexão, o espelho do volume de log em dois discos e a instalação não assistida. Esta página faz parte de [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5).

## Onde ficam os registros de conexão

O disco é dividido em **três** partições, não duas:

| Partição | Conteúdo |
|----------|----------|
| ESP      | 512 MB   |
| raiz     | o resto, menos os registros |
| `/var/log/prisma-routing` | o que o operador pediu |

**Esta caixa não guarda registros de conexão.** Ela **exporta** — IPFIX por UDP ou TCP, ou syslog — e não fica com nenhum: quem guarda pelo ano que o Marco Civil exige é o coletor. O que fica neste volume é a **trilha de configuração**, que é pequena e é a prova datada do que a caixa foi configurada para fazer, e o **spill** que o exportador escreve enquanto o coletor está inalcançável.

No sistema de arquivos raiz, qualquer um dos dois divide espaço com tudo que a caixa precisa para funcionar — um coletor inalcançável por uma semana para a caixa de escrever a própria configuração. Com sistema de arquivos próprio, um volume de log cheio é um volume de log cheio.

O padrão é conta, não chute:

```
  The configuration trail and the export spill go on their own
  filesystem, so that a full log cannot stop the box working. This box
  does not keep connection records: it exports them, and whoever keeps
  them for the year the law asks for is the collector. What this size
  buys is how long the box can spill while a collector is unreachable.
  The arithmetic is in
  /usr/share/doc/prisma-routing/logging.md once this box is installed.
  This disk is 240 GB; at most 231 GB can go to this volume.
Gigabytes for the trail and the export spill [30]:
```

O teto do *spill* é este volume, menos o maior entre 1 GB e um décimo, reservado para a trilha: 30 GB dão cerca de 267 dias de coletor fora do ar no IPFIX sobre TCP a 200 mil assinantes em modo dinâmico (cerca de 106 MB/dia nesse fio), ou cerca de 53 dias no syslog; com os dois ligados, metade para cada. **Modo determinístico exporta quase nada** e precisa de quase nada disso — por isso é uma pergunta e não uma constante. A raiz nunca fica com menos de 8 GB, e um tamanho que a deixaria é recusado com a conta, em vez de aceito e descoberto depois.


:::info
O volume é montado com `nofail`. Uma caixa que não sobe porque esse volume sumiu é uma caixa em que ninguém consegue entrar para descobrir por quê — ela sobe e reclama. Por isso o autoteste de boot **informa onde o volume está**: sem isso, uma caixa cujo volume não montou volta a escrever na raiz em silêncio.

:::

## Espelho do volume de log em dois discos

Com um disco só, uma única falha de hardware perde **o que está nesse volume**, e isso não é a mesma coisa que ficar fora do ar: indisponibilidade acaba com uma reinstalação, e essa perda não acaba. A trilha de configuração é a prova datada do que a caixa foi configurada para fazer — em modo determinístico, metade da resposta a uma ordem judicial, sendo o algoritmo a outra metade — e o spill são registros que o coletor **ainda não recebeu**, então um disco que os leva abre um buraco no ano de guarda de outra pessoa que nada nesta caixa recompõe.

Por isso, quando a máquina tem um segundo disco, o instalador pergunta:

```
  This machine has another disk. The log volume - the configuration
  trail, and the records the collector has not received yet - can be
  kept on BOTH, so that one disk failing does not take it with it,
  which is a loss no reinstall undoes.
  The system is NOT mirrored: a dead system disk is a reinstall, and
  what is on the survivor can still be read on another machine.
  EVERYTHING ON THE DISK YOU CHOOSE IS DESTROYED.
  a) /dev/sdc         932G  WD Black 1TB
  none) one disk, no mirror   <- default

Mirror the log volume onto which disk [none]:
```


:::info
**O padrão é** `**none**`**, e Enter vazio aceita o padrão.** Um segundo disco dentro da máquina não é autorização para destruir o que há nele. A confirmação final repete **os dois** discos, porque os dois são apagados pelo mesmo `yes`.

:::

**É espelhado esse volume, e não o sistema.** A assimetria é a razão de existir do espelho, e os dois lados dela foram medidos numa caixa instalada e depois ligada com aquele disco fora:

| Morre o disco | O que foi observado |
|---------------|---------------------|
| do espelho    | a caixa sobe normalmente, o volume continua montado no arranjo rodando com uma perna só, o que foi gravado antes da falha continua lá, e o autoteste diz `[FAIL] the records mirror is DEGRADED: 1 of 2 disks` sem ninguém logado |
| do sistema    | a máquina não chega a carregar nada: fica no firmware. É reinstalação. **O conteúdo do disco sobrevivente foi lido em outra máquina**, com aquela caixa desligada |

Uma caixa com **um disco só** não é perguntada, não ganha arranjo nenhum e o autoteste dela não fala em espelho. Nada muda para quem tem um disco.

O segundo disco é recusado quando é o disco alvo, quando é a mídia de boot, quando é uma partição em vez de um disco inteiro, ou quando é menor que o tamanho pedido para o volume de log - um espelho tem o tamanho do menor disco dele.

### O que a caixa diz depois

O autoteste de boot informa o estado do espelho em **todo** boot. Um espelho que ninguém acompanha vira, em silêncio, um disco só - e depois nenhum.

| Linha no autoteste | Significado |
|--------------------|-------------|
| `[ ok ] records mirrored on 2 disks (...)` | os dois discos, em dia |
| `[ ok ] ... synchronising 20.0%` | os dois discos, ainda copiando. Já está protegido |
| `[warn] the records mirror is REBUILDING` | disco trocado, cópia em andamento |
| `[FAIL] the records mirror is DEGRADED` | **um disco morreu.** A próxima falha perde o ano |
| `[FAIL] ... installed with a records mirror and is not using it` | a caixa foi instalada com espelho e não está usando nenhum |

Logo depois da instalação o espelho ainda está sincronizando, em segundo plano. A caixa já pode ser usada: a gravação vai para os dois discos desde o primeiro instante.

## Instalação não assistida

Para laboratório, teste de boot e PXE, as respostas vêm da linha de comando do kernel:

| Parâmetro | Efeito |
|-----------|--------|
| `prisma-routing.install` | pergunta tudo no console |
| `prisma-routing.install=/dev/vda` | usa esse disco, ainda perguntando o resto |
| `prisma-routing.hostname=<nome>` | responde a pergunta do hostname |
| `prisma-routing.timezone=<zona>` | responde a pergunta do fuso |
| `prisma-routing.password=<senha>` | responde a pergunta da senha de root |
| `prisma-routing.log-gb=<n>` | gigabytes para os registros de conexão |
| `prisma-routing.mirror=<disco>` | espelha os registros nesse segundo disco |
| `prisma-routing.mgmt-interface=<placa>` | placa pela qual a caixa é gerenciada |
| `prisma-routing.mgmt-address=<a>` | `dhcp`, `a.b.c.d/nn`, ou `none` |
| `prisma-routing.mgmt-gateway=<ip>` | só com endereço estático |
| `prisma-routing.mgmt-dns=<ip>[,<ip>]` | só com endereço estático |
| `prisma-routing.answers[=<arquivo>]` | lê as respostas de um arquivo (seção seguinte) |
| `prisma-routing.yes` | pula as confirmações e depois **desliga a máquina** |


:::warning
**Atenção com** `prisma-routing.password`**:** a linha de comando do kernel fica legível para todos em `/proc/cmdline` durante toda a vida do sistema que deu boot. Ela não sobrevive para a máquina instalada, mas qualquer um logado no meio durante a instalação consegue lê-la. Para instalação presencial, deixe de fora e responda no prompt. Para instalação não assistida, use o arquivo de respostas.

:::

Com `prisma-routing.yes`, a rede de gerência é `none` e o instalador diz isso: uma instalação não assistida que quer rede de gerência passa `prisma-routing.mgmt-address=`, e aí o instalador usa a placa pela qual a mídia está alcançando a rede - ou `prisma-routing.mgmt-interface=` para escolher outra.

Com `prisma-routing.yes` e sem `prisma-routing.log-gb`, o instalador toma o padrão **e diz que tomou**. Uma instalação não assistida não tem console de onde responder, e uma pergunta que ninguém pode responder é uma instalação pendurada.

O desligamento ao final não é conveniência: sem ele a máquina fica num prompt de login até alguém desligá-la, e a mensagem de conclusão sai truncada.

### Respostas num arquivo

É o caminho recomendado para instalação não assistida: as mesmas respostas, a senha entre elas, lidas de um arquivo em vez de publicadas para todo processo da mídia.

```
disk     = /dev/sda
hostname = cgnat01
timezone = America/Sao_Paulo
log-gb   = 30
password = <a senha de root desta caixa>
yes      = yes
```

`prisma-routing.answers` sem valor lê `prisma-routing.answers` na raiz da mídia; com valor, o caminho dado. As chaves são `disk`, `hostname`, `timezone`, `log-gb`, `mirror`, `password`, `mgmt-interface`, `mgmt-address`, `mgmt-gateway`, `mgmt-dns` e `yes`, com o mesmo significado dos parâmetros acima.

| Regra | Por quê |
|-------|---------|
| Chave desconhecida é **recusada**, não ignorada | um `password` digitado errado seria uma instalação parada numa pergunta sem console para responder |
| Arquivo que não existe é recusado | cair nas perguntas é o mesmo travamento por outro caminho |
| Resposta dada na linha de comando **vence** o arquivo | a linha é digitada para este boot; o arquivo viaja com a mídia para toda instalação |
| `#` só começa comentário no **início** da linha | uma senha pode conter `#`, e cortá-la ali instalaria uma caixa com um pedaço da senha |
| A senha nunca é impressa, nem num erro | uma linha que não foi entendida é citada pelo número, não pelo conteúdo |


:::warning
**O arquivo é uma credencial.** Ele tira a senha de `/proc/cmdline` e a põe na mídia: quem lê a mídia lê a senha, e a instalação diz isso no console. Nenhuma ISO publicada traz arquivo de respostas; escreva o seu na mídia que você usa e guarde essa mídia como guardaria a senha. O arquivo não é copiado para a caixa instalada.

:::

# Ver também

* [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5) — a página que reúne este assunto
