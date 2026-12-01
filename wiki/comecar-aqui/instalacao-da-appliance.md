# Instalação da appliance

A ISO é um **meio de instalação**, não uma appliance para uso direto. Ela dá boot sem credencial nenhuma, roda o produto para inspeção, e oferece um comando que a transforma em uma máquina com dono.

A ISO fica em <https://prismarouting.com.br/releases/>, na pasta da versão, com o `sha256` ao lado. Nem toda versão traz ISO: as que só trazem o pacote de atualização são correções que se aplicam por cima de uma caixa já instalada. Por isso a pasta <https://prismarouting.com.br/releases/latest/> oferece **duas** coisas, cada uma com o seu `sha256`: a **ISO mais nova** (`prisma-routing-<versão>.iso`), que é a que se grava para uma máquina nova, e o **pacote de atualização mais novo** (`prisma-routing-<versão>-upgrade.tar.gz`), que é o que se aplica depois. Depois de uma versão só de correção as duas têm números diferentes, e isso é o esperado: a ISO é da última versão completa e o pacote é da correção mais recente.

Para uma máquina nova, baixe a ISO de `latest/` e confira antes de gravar: `sha256sum -c prisma-routing-<versão>.iso.sha256` tem que responder `OK`. Depois de instalada, leve a caixa para a versão mais nova pela própria VTY:

```
prisma> system upgrade
prisma> system upgrade <versão>
```

Sem versão, ele só diz qual versão a caixa roda e qual é a mais nova publicada. Com versão, baixa o pacote do diretório público, recusa o pacote se ele não bater com o `sha256` e aplica. O resto, inclusive o `save` antes do próximo reboot, está em [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X).

```mermaid
flowchart TD
    A["boot pela ISO"] --> B["VTY do meio de instalação"]
    B --> C["digitar <code>install</code>"]
    C --> D["escolher o disco<br/><i>menu por letras, maior primeiro<br/>o disco de boot nunca aparece</i>"]
    D --> E["hostname · fuso · volume de log<br/>espelho · rede de gerência · senha de root"]
    E --> F{"confirmar com a palavra<br/><code>yes</code>"}
    F -->|"Enter ou y não valem"| F
    F -->|yes| G["escreve no disco"]
    G --> H["reiniciar sem a mídia"]
```


:::info
Nenhum byte é escrito antes de **todas** as respostas estarem coletadas e válidas.

:::

## Instalando

Dê boot pela ISO. O console cai direto na VTY, logo abaixo do nome do produto:

```
Prisma Routing VTY <versão>
'?' for help, TAB to complete, 'configure' to edit, 'exit' to leave.

This is the installation medium: nothing here survives a reboot.
Type 'install' to install Prisma Routing onto a disk.

prisma> install
```

**Console serial ou monitor, tanto faz.** O menu do GRUB aparece no vídeo e na porta serial (ttyS0, 115200 8N1), e toda entrada dá boot com `console=tty0 console=ttyS0,115200` - as mesmas palavras que a caixa instalada recebe. O relatório do self-test e uma instalação não assistida saem na serial; o monitor continua mostrando as mensagens do kernel e a VTY em tty1. Até a 0.152.x a mídia não tinha `console=` nenhum, e uma máquina acessada só pela serial ficava muda até alguém editar a linha do GRUB à mão.

**Numa máquina virtual, o agente do hipervisor já vem instalado.** Desde a 0.156.0 a mídia instala o `qemu-guest-agent`, porque a maioria das caixas roda como VM num Proxmox ou outro KVM: com o canal do agente ligado na VM (`agent: 1` no Proxmox), o hipervisor consegue desligar a caixa por ele, congelar o disco para um backup e mostrar os endereços dela. O agente só sobe quando esse canal existe, então num servidor físico nada muda. Uma caixa instalada por mídia anterior e levada à versão nova com `system upgrade` **não** o recebe, porque o pacote de atualização não traz pacotes do sistema: instale com `apt-get install qemu-guest-agent` num shell de administrador (`start shell`).

O comando `install` existe na VTY **somente quando a máquina está rodando a partir do meio**. Em uma appliance já instalada ele não está na árvore de comandos e o instalador se recusa a rodar — um comando que sobrescreve o disco não deve ficar a um TAB de distância de `interface` num roteador em produção.

## Escolha do disco

Os discos aparecem em lista com letras, **maior primeiro**, com tamanho e modelo. O padrão (Enter) é o maior, porque é o disco que alguém colocou na máquina para segurar o sistema — o pendrive de 32 GB usado no boot não é.

```
Disks on this machine:
  a) /dev/sdb         932G  WD Black 1TB   <- default, the largest
  b) /dev/sda          32G  KINGSTON SA400

Install onto which disk (letter, or a device path) [a]:
```

Duas garantias:

* **O meio de onde o sistema deu boot nunca aparece na lista.** É justamente o disco que alguém com pressa escolhe, e sobrescrevê-lo falha no meio do caminho deixando os dois sistemas inutilizáveis.
* **Um caminho de dispositivo continua sendo aceito.** Scripts têm caminhos e pessoas têm hábitos.

A confirmação repete o disco com tamanho e modelo, e é respondida com a palavra `yes`:

```
  About to ERASE /dev/sdb  932G WD Black 1TB
  Everything on it is lost. This cannot be undone.
  Type 'yes' to install:
```

Enter vazio não é resposta. `y` também não. **Um disco não pode ser destruído segurando a tecla Enter.**

## Rede de gerência

**Uma appliance que não pode ser alcançada depois de reiniciar não é uma appliance.** O instalador pergunta, junto com as outras perguntas e antes de qualquer escrita, **em qual placa** a caixa é gerenciada e **como ela é endereçada**:

```
  A NEW BOX IS CONFIGURED AT ITS CONSOLE, and that is the default
  here: every card this machine has goes to the dataplane, and none
  of them is kept back to be managed on. Answer with a card only if
  this box is reached over the network after it reboots; that card
  is then the one card the dataplane will not claim.

Network cards on this machine:
  a) enp1s0     up     virtio_net   192.0.2.10/24   <- this medium is reaching the network on this one
  b) enp2s0     down   virtio_net   none
  none) no management network   (this box is reached at its console)   <- default

Which card is this box managed on (letter, or a name) [none]:
```

A lista usa o nome que o Linux dá à placa (`enp1s0`, `enp2s0`), que é também o nome com que ela aparece na VTY depois: a caixa instalada mantém o nome do Linux para cada placa, inclusive as que o dataplane reivindica. A lista mostra **o que cada placa é** - se está no ar, qual driver a move, qual endereço ela está carregando neste minuto - porque `enp1s0` e `enp2s0` não dizem a ninguém qual cabo está em qual. A placa pela qual a própria mídia está alcançando a rede agora é apontada na lista, porque é a que o operador quer quando quer uma: ela não é mais o padrão.


:::info
**O padrão é** `**none**`**.** Desde a 0.76.0 a caixa reivindica sozinha todas as placas que tem, e uma caixa nova é configurada no console dela. Responder uma placa é uma decisão: aquela placa passa a ser a única que o dataplane **não** vai reivindicar. Quem aperta Enter recebe a caixa que este produto descreve, em vez de uma placa guardada de lado sem ninguém ter decidido isso.

Antes desta versão o padrão era a placa da própria mídia, e uma instalação não assistida tomava essa placa sem nada dito - com ninguém olhando, que é justamente quando a decisão não devia ser tomada sozinha.

:::

Ao responder uma placa, o instalador pergunta em seguida como ela é endereçada:

```
Address: 'dhcp', or one like 10.0.0.2/24 [dhcp]:
```


:::info
**O padrão do endereço é** `**dhcp**`**.** Uma máquina virtual em rede de laboratório tem servidor DHCP e nenhum endereço reservado; uma appliance no rack tem endereço reservado e muitas vezes nenhum DHCP. Só um dos dois pode ser o padrão, e é o primeiro: quem aperta Enter precisa receber uma caixa que funciona. Quem está montando o rack já tem o endereço anotado na frente e digita - é uma resposta nos dois casos.

O preço está dito: uma caixa que responde `dhcp` onde ninguém responde espera o cliente desistir antes de terminar o boot, e depois **diz no console** que está sem endereço.

:::

Com endereço estático, o instalador ainda pergunta o gateway e os servidores DNS. **Um gateway fora da sub-rede do endereço é recusado na hora**, por aritmética: o `ifup` recusa essa rota quando a interface sobe e segue em frente, então a caixa subiria com endereço, sem rota padrão, alcançável a partir da própria sub-rede e de mais lugar nenhum. De longe isso é indistinguível de uma caixa que não bootou.

`none` também é resposta, e é **gravada**. Sem o arquivo, uma caixa cujo operador escolheu não ter rede de gerência e uma caixa instalada por uma mídia que nunca perguntou são a mesma caixa no disco - e uma das duas precisa ser gritada em todo boot enquanto a outra não.


:::warning
**Responder** `**none**` **decide também quem fica com as placas.** A reserva que impede o dataplane de tomar uma placa **é** esta resposta: sem ela, nada está reservado para o Linux, e placa que nada reserva é placa que o dataplane reivindica no próximo boot — todas elas, inclusive a que você está usando para administrar a caixa.

A caixa não se perde: o endereço passa para o par que o dataplane mantém para aquela placa, e ela passa a ser alcançada **através** do dataplane em vez de ao lado dele. Mas é uma mudança de caminho que ninguém pediu, e o autoteste avisa em todo boot enquanto isso for verdade:

```
no management network was asked for, and this box is on one anyway
```

Para guardar uma placa para o Linux depois, escreva a estrofe que o instalador teria escrito — num shell de administrador (`start shell`) — e reinicie a caixa:

```
F=/etc/network/interfaces.d/prisma-routing
echo "auto enp2s0" >> $F
echo "iface enp2s0 inet dhcp" >> $F
```

Endereço estático leva `inet static` e uma linha `address`. O outro caminho, sem shell, é nomear na VTY a placa dos assinantes em `system` > `dataplane` > `interface <placa>`: o dataplane passa a reivindicar só ela, e as demais ficam com o Linux. Ver [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7).

:::

### O que a caixa diz depois

O autoteste de boot lê **o mesmo arquivo** de volta em todo boot e conta o que aconteceu com ele:

| Linha no autoteste | Significado |
|--------------------|-------------|
| `[ ok ] managed on enp1s0 (dhcp)` | com o endereço e a rota impressos embaixo |
| `[warn] enp1s0 is up with no default route` | tem endereço, não tem rota padrão, e nenhum gateway foi pedido |
| `[FAIL] ... has an address and no default route` | **o gateway respondido não valeu.** A linha nomeia o gateway que não entrou |
| `[FAIL] ... has no address` | DHCP sem resposta, ou o `ifup` falhou |
| `[FAIL] management network: this box has no card called enp1s0` | a placa da instalação não está mais na caixa. Lista as que estão |
| `[FAIL] no management network: nothing was ever written for one` | mídia até a 0.72.0. A linha traz os comandos que resolvem a partir daquele console |
| `[info] no management network was asked for at install time` | respondeu `none`, e a caixa está mesmo só no console |
| `[warn] no management network was asked for, and this box is on one anyway` | respondeu `none`, mas o Linux tem placa com endereço — e é placa que o dataplane reivindica no próximo boot |


:::success
**O endereço é impresso em todo boot**, e é metade do motivo de o DHCP poder ser o padrão: uma caixa cujo endereço ninguém escolheu ainda diz, para quem está de pé na frente do console serial, para onde dar `ssh`.

:::

## Mídia antiga traz chave de SSH, e a instalação avisa

Mídias antigas deste produto vinham com as chaves de host do SSH já prontas dentro da imagem. Toda caixa instalada de uma dessas mídias respondia com a mesma chave, e a metade privada dela está na própria mídia.

Essas chaves não vão para o disco: a instalação apaga o que veio na mídia e gera um par novo, desta caixa. Quando a mídia carrega chaves, ela diz isso no console:

```
==>   this medium carries ssh host keys; they are not going on the disk:
==>     ssh_host_ecdsa_key ssh_host_ed25519_key ssh_host_rsa_key
==>   every box installed from this medium answers with them
```


:::warning
**A caixa recém-instalada está limpa; o aviso é sobre a mídia.** As outras caixas que foram instaladas dessa mesma mídia continuam respondendo com aquela chave até alguém gerar chaves novas em cada uma. O procedimento, e o que ele custa a quem administra, estão em [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt), na seção sobre o autoteste dizer que as chaves SSH não foram geradas na caixa.

:::

Mídia nova não carrega chave nenhuma, e nesse caso a instalação não diz nada disso.

## Tudo é perguntado antes de qualquer escrita

| Pergunta | Recusada quando |
|----------|-----------------|
| Disco alvo | não é dispositivo de bloco, ou é o meio de onde o sistema deu boot |
| Hostname | contém caracteres que um hostname não pode ter |
| Fuso horário | não existe essa zona em `/usr/share/zoneinfo` |
| Gigabytes do volume de log | não é número inteiro, é menor que 1 GB, ou deixaria o sistema com menos de 8 GB |
| Disco do espelho | é o disco alvo, a mídia de boot, uma partição, ou é pequeno demais para o volume de log |
| Placa de gerência | esta máquina não tem placa com esse nome |
| Endereço de gerência | não é `dhcp`, não é `none` e não é endereço com prefixo entre 1 e 32 |
| Gateway  | não é endereço, não está na sub-rede do endereço, ou veio junto com `dhcp` |
| Senha de root | está vazia, ou as duas digitações não conferem |

Nenhum byte é escrito no disco antes de todas as respostas estarem coletadas e válidas.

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

# Como conferir

Depois do primeiro boot sem a mídia:

* o console mostra o relatório do self-test, **sem nenhuma linha** `**[FAIL]**`;
* entre elas, `binary API registered, so pools can be configured` — sem ela a caixa roteia e responde, e nenhum pool pode ser criado;
* se você respondeu uma placa de gerência, uma linha `managed on <placa>` com o endereço embaixo dela - é por ali que você chega na caixa sem voltar ao console; se respondeu `none`, a linha `[info] no management network was asked for at install time`;
* `the dataplane runs in a container on this box` e `backplane: 128.0.0.0/8 in VRF prisma-bp, out of the main table` — a caixa instalada roda em containers o dataplane, o roteamento, o plano de gerência (onde fica a VTY) e o exportador de registros do CGNAT; o plano de gerência fala com o sistema por uma rede interna em `128.0.0.0/8` que fica numa tabela de rotas própria: os endereços reais em `128.x` continuam alcançáveis, pela caixa e pelos assinantes;
* `show version` responde com a versão do Prisma Routing, do dataplane e do roteamento;
* você consegue entrar com a senha definida durante a instalação.

A mídia de cada versão é instalada em disco e bootada sem a mídia antes de ser publicada: bootar a imagem live prova que ela dá boot, não que ela produz uma appliance que funciona.


:::success
Self-test **sem** `**[FAIL]**` e `show version` respondendo: a instalação está válida. "Pronto" sozinho não basta: é a linha da API binária que diz que um pool pode ser criado. O próximo passo é [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7).

:::

# Ver também

* [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U) — onde você cai ao entrar, e quem pode o quê
* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s) — a máquina e o disco antes de instalar
* [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) — depois de instalada
