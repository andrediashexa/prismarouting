# Levar a caixa para uma versão nova

Como colocar uma versão nova do Prisma Routing numa caixa que já está em produção. Existem dois caminhos e eles custam coisas muito diferentes: o **pacote de atualização**, que troca os arquivos do produto e não encosta no disco, e a **reinstalação pela mídia**, que apaga o disco inteiro. Esta página diz qual dos dois é o seu, o que cada um custa e em que ordem fazer.

# Qual dos dois é o seu

|     | O pacote de atualização | A reinstalação pela mídia |
|-----|-------------------------|---------------------------|
| Quando | Sempre que o pacote aceitar a caixa | Quando o pacote recusa, ou quando a máquina é nova |
| O disco | Intocado                | **Apagado**               |
| Configuração, contas, comunidades SNMP | Ficam                   | Somem                     |
| Trilha de configuração e transbordo do exportador | Ficam                   | Somem                     |
| Parada | Só o reinício do dataplane, e no horário que você escolher | A janela inteira, com boot pela mídia |
| Publicado para | Toda versão, a partir da 0.79.0 | Só as versões completas (as que mudam o primeiro ou o segundo número) |
| Tamanho do download | Perto de 200 MB, com as imagens dos contêineres | Centenas de megabytes     |

**O pacote é o caminho normal.** A reinstalação existe para a máquina nova e para o caso em que a versão nova muda a plataforma por baixo do produto. Você não precisa adivinhar qual é: o pacote confere isso sozinho e **recusa antes de escrever qualquer coisa**, dizendo o que a caixa tem e o que a versão nova precisa.

# O pacote de atualização

**O caminho curto é pelo próprio VTY**, com a caixa alcançando a internet (e resolvendo nomes: `dns server`, se a gerência não tiver DNS):

```
prisma> system upgrade
prisma> system upgrade <versão>
```

Sem versão, ele diz qual versão a caixa roda e qual é a mais nova publicada, e não muda nada. Com a versão, ele baixa o pacote e o `sha256` do diretório público de versões (o mesmo do passo 2), recusa o pacote antes de abrir qualquer coisa se a soma não bater, e roda o mesmo `upgrade` dos passos abaixo, mostrando tudo o que ele diz. Uma versão igual ou mais antiga que a da caixa é recusada: voltar de versão é o caminho manual.

Três coisas a saber dele:

* **Só** `**root**` **ou uma conta com** `**operator**` **pode rodá-lo** (o grupo `prisma-operator`, desde a 0.149.26), como `system reboot`. A consulta, sem versão, qualquer conta pode fazer.
* **Ctrl-C não interrompe** enquanto o `upgrade` roda: uma caixa atualizada pela metade é pior que uma atualização lenta.
* **Se o** `**upgrade**` **para no meio**, a VTY diz com que status ele saiu e em que diretório o pacote ficou guardado, para quem for ler o que aconteceu.

**O download mostra o progresso e não fica preso numa conexão ruim.** A cada poucos segundos a VTY diz quanto já chegou, de quanto, a que taxa e quanto falta (`downloaded 45.2 of 189.0 MB at 9.7 MB/s, about 15 s left`). Uma conexão que fica 30 s sem receber nada, que fica abaixo de 125 KB/s (1 Mbit/s) por 30 s, ou que cai no meio é largada, e o resto é pedido numa conexão nova, de onde parou, com o nome resolvido de novo e o endereço anterior tentado por último; a VTY diz cada uma (`resuming at 14.1 MB on a new connection, 2 of 6`). São até seis conexões, e a sexta não é largada por ser lenta: uma caixa com link lento termina mesmo assim. Se o pacote baixado não bate com o `sha256`, ele é baixado mais uma vez do zero, e a VTY diz isso; se a segunda também não bate, é recusado e nada foi mudado.

No fim ele diz `upgraded to <versão>` e lembra do `save`. Vale o que vale para o caminho manual: `save` antes de reiniciar, e o dataplane continua o antigo até você escolher a hora do passo 4.

A partir da versão 0.148.0, a própria VTY passa para a versão nova logo em seguida, sem reboot: poucos segundos depois do `upgraded to`, o container de gerência é recriado com a imagem nova, a sessão que fez o upgrade cai e o próximo login já é da versão nova. Um login feito nesses segundos espera a VTY voltar, até 20 segundos, em vez de falhar. O container que exporta os registros de CGNAT também passa para a imagem nova nesse momento; enquanto ele não volta, o próprio dataplane retoma o envio. O dataplane e os daemons de roteamento **não** são tocados nesse passo e continuam nas imagens anteriores até o reboot ou um `system dataplane restart`. Antes da 0.148.0, a VTY continuava na versão anterior até o reboot, mesmo com a caixa dizendo a versão nova.

**As imagens das versões antigas são apagadas.** Cada upgrade carrega quatro imagens novas, e antes dessa correção nenhuma era apagada: uma caixa de teste chegou a 96% da raiz depois de uma série de patches. Agora, logo depois do upgrade e a cada boot, a caixa apaga as imagens `prisma-*` que nenhum contêiner usa e que não são nem da versão instalada nem da versão anterior a ela — esta fica, como caminho de volta. O log do boot (e do `refresh-the-vty`) diz o que foi apagado e quanto espaço voltou. Imagens de outros repositórios nunca são tocadas, e se a caixa não consegue dizer com certeza qual versão ela é, não apaga nada e diz por quê.

Os passos abaixo são o mesmo processo à mão, para uma caixa que não alcança a internet.


:::info
**O pacote não leva o kernel nem pacotes do sistema.** Ele leva os arquivos do produto e as imagens dos contêineres, e nada que o Debian por baixo instala: uma caixa atualizada pelo pacote continua com o kernel com que foi instalada. Uma atualização de segurança do kernel do Debian chega a uma caixa só pela mídia de uma versão completa. Pelo mesmo motivo, o `qemu-guest-agent` que a mídia instala desde a 0.156.0 não chega pelo pacote: numa máquina virtual atualizada, instale-o com `apt-get install qemu-guest-agent`, num shell da caixa.

:::


:::info
**Desde a 0.125.0 o pacote leva as imagens dos contêineres**, por isso tem perto de 200 MB e não alguns megabytes. Uma caixa que foi atualizada em vez de instalada, e ainda roda o dataplane e o roteamento como serviços do systemd, **passa para os contêineres no próximo boot**, igual a uma caixa instalada pela mídia. Uma caixa que já roda nos contêineres passa a usar as imagens da versão nova, e não mais as da versão anterior.

:::

## 1. Anote a versão que está rodando

```
prisma> show version
```

Guarde a saída inteira no chamado de mudança. Ela é o que diz de onde a caixa veio, e é com ela que você compara no fim.

## 2. Baixe o pacote da versão nova

Cada versão fica em uma pasta própria em <https://prismarouting.com.br/releases/>, com o pacote e o `sha256` dele lado a lado. A pasta `latest/` oferece sempre o pacote de atualização mais novo e, ao lado dele, a ISO mais nova, cada um com o seu `sha256`. A mídia de instalação só existe para as versões completas: uma versão que muda só o terceiro número publica apenas o pacote de atualização, e então a ISO em `latest/` é a da última versão completa. É isso que os números querem dizer: uma versão que muda só o terceiro número muda só o que o pacote leva; o kernel, o VPP, o FRR e a própria mídia só mudam numa versão que muda o primeiro ou o segundo. Na própria caixa, trocando `<versão>` pelo número:

```
curl -fO https://prismarouting.com.br/releases/<versão>/prisma-routing-<versão>-upgrade.tar.gz
curl -fO https://prismarouting.com.br/releases/<versão>/prisma-routing-<versão>-upgrade.tar.gz.sha256
sha256sum -c prisma-routing-<versão>-upgrade.tar.gz.sha256
```

Só continue se a última linha terminar em `OK`. Qualquer outra resposta quer dizer que o arquivo que chegou não é o que foi publicado. Baixe de novo e não rode o pacote.

A pasta tem todas as versões que ainda sabem atualizar uma caixa, a partir da 0.79.0, que foi a primeira com o nome atual. Nas versões de 0.79.0 a 0.82.0 o `sha256` foi calculado quando o arquivo foi copiado para lá, porque essas versões foram publicadas sem ele.


:::warning
**Rode** `**save**` **depois de atualizar e antes de reiniciar.** Duas mudanças de forma fazem uma caixa atualizada recusar o próprio arquivo salvo no boot e subir **sem configuração nenhuma**:

* a partir da 0.125.2, o CGNAT fica nos níveis `nat` > `cgnat`, e a forma de uma linha (`nat cgnat pool ...`, `nat cgnat interface ...`) não é mais aceita. **Isso vale para toda caixa que tem CGNAT configurado**;
* a partir da 0.122.10, a forma `route <prefixo> <próximo-salto>` dentro de `router static` não é mais aceita.

A configuração continua valendo depois do pacote, porque ele não reinicia nada, e o `save` grava o que está valendo já na forma nova. É só isso: `save`, e só então reiniciar. Para conferir antes, `show running-config` já mostra o bloco `nat` > `cgnat` que o `save` vai gravar.

As revisões de rollback anteriores à atualização continuam na forma antiga, e o `save` não chega nelas. Voltar para uma delas depois de atualizar é recusado: o `commit check` aponta a linha na forma antiga e nada é aplicado. Se precisar voltar para a configuração de antes, volte primeiro a caixa para a versão anterior.

:::

## 3. Descompacte e rode

```
tar xzf prisma-routing-<versão>-upgrade.tar.gz
cd prisma-routing-<versão>-upgrade
sudo sh upgrade
```

O pacote confere a plataforma da caixa, troca os arquivos do produto e diz, arquivo por arquivo, o que escreveu. Se a plataforma não bater, ele para aí mesmo e **nada foi escrito**: a caixa continua exatamente a que era antes do comando.


:::info
**A configuração não é tocada.** `/etc/prisma-routing/prisma-routing.conf`, as revisões de rollback e o ajuste de tuning que você editou continuam onde estavam. O pacote reescreve os arquivos do produto, não os seus.

**Com uma exceção, feita uma vez, para que nada mude sozinho: a MTU, ao passar para a 0.152.1 vindo de uma versão anterior.** Até a 0.152.1 uma interface sem `mtu` subia em 9000; dali em diante sobe em 1500. Para a caixa continuar como estava, o pacote escreve `mtu 9000` em toda interface da configuração salva que não tinha `mtu` (e nas revisões de rollback, mantendo as datas delas), diz quais foram na saída — o bloco `==> interface MTUs` — e registra no `show log` a linha "interfaces with no mtu pinned at 9000, the default before 0.152.1: ..." com a lista. Ele deixa também `/etc/prisma-routing/mtu-9000-kept`: com esse arquivo, a placa continua aceitando quadros de até 9000, como antes. Um `no mtu` seu depois disso é respeitado e não volta: a interface vai para 1500.

:::

## 4. Escolha quando reiniciar o dataplane

Este é o passo que custa alguma coisa, e é seu.

O pacote troca o dataplane **em disco** e não reinicia nada. Até o próximo reinício do dataplane, a caixa continua traduzindo com o dataplane antigo, que já estava carregado na memória.

Quem conta essa história é a linha `plugin` do `show version`, e **não** a linha `dataplane`. A tela tem, nesta ordem: a versão do Prisma Routing instalado, na primeira linha; `dataplane:`, a versão do próprio VPP; `plugin:`, a build com que o dataplane foi carregado; `routing:`, a do FRR; e `daemons:`, os daemons de roteamento que estão rodando.

A linha `dataplane` é a do VPP e não se mexe numa troca de versão do Prisma Routing. A que fica para trás é `plugin`: é a build com que o dataplane foi carregado no último boot. Compare-a com o número da **primeira** linha - e quando as duas discordam a caixa diz isso em voz alta, com um parágrafo embaixo da linha `plugin` explicando que só um reinício do dataplane as iguala. Quando concordam ela não diz nada, que é o estado normal.

A linha `plugin` responde de quatro jeitos, e três deles não são divergência: que a build é tal, que o dataplane não está respondendo, que o dataplane respondeu e não informa build nenhuma, ou que não há com o que comparar.

Quando for a hora, o reinício é pela própria VTY:

```
prisma> save
prisma> system dataplane restart
```

Ele diz o que custa antes de agir e então age, sem perguntar. Roda de novo o ajuste de tuning, sobe o dataplane nas imagens e no plugin da versão nova, e reaplica a configuração **salva** quando ele volta — por isso o `save` antes. Quando termina, `show interface` diz quando a caixa voltou a encaminhar. O fim do próprio `upgrade` lista as mesmas opções, com o custo de cada uma.


:::warning
**Reiniciar o dataplane derruba todas as sessões e todos os blocos de portas.** Cada assinante atrás da caixa volta a ser traduzido do zero. É rápido, mas não é de graça, e é por isso que o pacote não faz isso por conta própria.

Um reboot da caixa faz a mesma coisa. Nos dois casos a parada é ordenada: antes de sair, o dataplane fecha no log cada bloco que segurava.

:::

Enquanto a linha `plugin` estiver atrás da primeira, a caixa está rodando um produto novo com um dataplane antigo. É um estado válido e previsto, mas não é onde a caixa deve passar a semana.

# Quando o pacote recusa

A recusa vem com as duas versões da plataforma escritas, a que a caixa tem e a que a versão nova precisa. Ela acontece quando a versão nova traz também uma plataforma nova por baixo, e o pacote carrega só os arquivos do produto: ele não instala pacote de sistema nenhum e não acessa a rede.

Nesse caso o caminho é a mídia, e ele apaga o disco. **Leia a seção abaixo inteira antes de começar.**

A reinstalação tem página própria:

| Página | O que traz |
|--------|------------|
| [A reinstalação pela mídia](/s/wiki/doc/a-reinstalacao-pela-midia-oInGvXDpBa) | a reinstalação pela mídia, passo a passo |

# Como conferir

**Depois do pacote de atualização:**

* `show version` traz a versão nova na primeira linha, a do Prisma Routing instalado. A linha `plugin` só acompanha depois que o dataplane for reiniciado (`system dataplane restart` ou um reboot), e até lá ela fica na build antiga de propósito.
* Depois do reinício do dataplane a linha `plugin` passa a bater com a primeira, e o parágrafo de divergência some.
* A configuração continua lá: `show running-config` traz de volta o que já estava em vigor, sem ninguém digitar nada.
* Um assinante real navega, e `show cgnat subscriber` com o IP dele responde com o endereço público e a faixa de portas.

**Depois da reinstalação:**

* O autoteste do primeiro boot sai **sem nenhuma linha** `**[FAIL]**`.
* `show version` responde com a versão nova, e a linha `plugin` bate com ela desde o primeiro boot: a caixa inteira subiu nova, então não há build antiga carregada.
* `show running-config` traz de volta o que você digitou, comparável linha a linha com a cópia do passo 2, menos os valores mascarados.
* Um assinante real navega, e `show cgnat subscriber` com o IP dele responde com o endereço público e a faixa de portas.


:::success
Autoteste sem `**[FAIL]**`, `show version` na versão nova e um assinante traduzindo: a troca terminou.

Se o caminho foi a reinstalação, o que **não** volta é o que não saiu da caixa antes. É por isso que os passos 2 e 3 vêm antes do 4, e não depois.

:::

# Ver também

* [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5) - o instalador em detalhe, o volume de registros e o espelho em dois discos
* [Logging IPFIX e trilha de auditoria](/s/wiki/doc/logging-ipfix-e-trilha-de-auditoria-lREEjJu1Bq) - o que a trilha guarda e como conferir que ela não foi adulterada
* [Ampliar capacidade sem derrubar assinantes](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u) - a outra mudança que custa uma parada, e como medi-la antes
* [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U) - as contas e os papéis que o passo 6 recria
