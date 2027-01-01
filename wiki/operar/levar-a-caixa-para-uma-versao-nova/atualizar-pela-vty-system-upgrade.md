# Atualizar pela VTY: system upgrade

Esta página mostra o caminho curto para atualizar a caixa: o comando `system upgrade`, direto da VTY, com a caixa alcançando a internet.


:::info
**Em poucas palavras:** `system upgrade` mostra a versão atual e a mais nova; `system upgrade <versão>` baixa, confere o `sha256` e instala. Depois, `save`. O dataplane continua o antigo até você reiniciá-lo.

:::

# Antes de começar

* A caixa precisa alcançar a internet e resolver nomes (`dns server`, se a gerência não tiver DNS).
* **Só** `**root**` **ou uma conta com** `**operator**` pode atualizar (o grupo `prisma-operator`, desde a 0.149.26), como `system reboot`. A consulta, sem versão, qualquer conta pode fazer.

# Passo a passo


1. Veja qual versão a caixa roda e qual é a mais nova publicada (não muda nada):

   ```
   prisma> system upgrade
   ```
2. Atualize para a versão escolhida:

   ```
   prisma> system upgrade <versão>
   ```

   Ele baixa o pacote e o `sha256` do diretório público de versões, recusa o pacote antes de abrir qualquer coisa se a soma não bater, e roda o mesmo `upgrade` do [caminho manual](/s/wiki/doc/atualizar-a-mao-sem-internet-9RXyew4ug5), mostrando tudo o que ele diz.
3. No fim, ele diz `upgraded to <versão>` e lembra do `save`. Rode `save`.
4. Escolha a hora de reiniciar o dataplane: veja [Reiniciar o dataplane e ler o show version](/s/wiki/doc/reiniciar-o-dataplane-e-ler-o-show-version-oYbDeUg7JJ).

Uma versão igual ou mais antiga que a da caixa é recusada: voltar de versão é o caminho manual.


:::warning
* **Ctrl-C não interrompe** enquanto o `upgrade` roda: uma caixa atualizada pela metade é pior que uma atualização lenta.
* **Se o** `**upgrade**` **para no meio**, a VTY diz com que status ele saiu e em que diretório o pacote ficou guardado, para quem for ler o que aconteceu.

:::

# O download

O download mostra o progresso e não fica preso numa conexão ruim.

* A cada poucos segundos, a VTY diz quanto já chegou, de quanto, a que taxa e quanto falta (`downloaded 45.2 of 189.0 MB at 9.7 MB/s, about 15 s left`).
* Uma conexão que fica 30 s sem receber nada, que fica abaixo de 125 KB/s (1 Mbit/s) por 30 s, ou que cai no meio é largada. O resto é pedido numa conexão nova, de onde parou, com o nome resolvido de novo e o endereço anterior tentado por último. A VTY diz cada uma (`resuming at 14.1 MB on a new connection, 2 of 6`).
* São até seis conexões, e a sexta não é largada por ser lenta: uma caixa com link lento termina mesmo assim.
* Se o pacote baixado não bate com o `sha256`, ele é baixado mais uma vez do zero, e a VTY diz isso. Se a segunda também não bate, é recusado e nada foi mudado.

# O que muda logo depois

A partir da versão 0.148.0, a própria VTY passa para a versão nova logo em seguida, sem reboot:

* poucos segundos depois do `upgraded to`, o container de gerência é recriado com a imagem nova;
* a sessão que fez o upgrade cai, e o próximo login já é da versão nova;
* um login feito nesses segundos espera a VTY voltar, até 20 segundos, em vez de falhar;
* o container que exporta os registros de CGNAT também passa para a imagem nova nesse momento; enquanto ele não volta, o próprio dataplane retoma o envio.

O dataplane e os daemons de roteamento **não** são tocados nesse passo e continuam nas imagens anteriores até o reboot ou um `system dataplane restart`. Antes da 0.148.0, a VTY continuava na versão anterior até o reboot, mesmo com a caixa dizendo a versão nova.

## As imagens das versões antigas são apagadas

Cada upgrade carrega quatro imagens novas. Antes desta correção, nenhuma era apagada: uma caixa de teste chegou a 96% da raiz depois de uma série de patches.

Agora, logo depois do upgrade e a cada boot, a caixa apaga as imagens `prisma-*` que nenhum contêiner usa e que não são nem da versão instalada nem da versão anterior a ela. A anterior fica, como caminho de volta.

* O log do boot (e do `refresh-the-vty`) diz o que foi apagado e quanto espaço voltou.
* Imagens de outros repositórios nunca são tocadas.
* Se a caixa não consegue dizer com certeza qual versão ela é, não apaga nada e diz por quê.

# O que o pacote não leva


:::info
**O pacote não leva o kernel nem pacotes do sistema.** Ele leva os arquivos do produto e as imagens dos contêineres, e nada que o Debian por baixo instala: uma caixa atualizada pelo pacote continua com o kernel com que foi instalada. Uma atualização de segurança do kernel do Debian chega a uma caixa só pela mídia de uma versão completa. Pelo mesmo motivo, o `qemu-guest-agent` que a mídia instala desde a 0.156.0 não chega pelo pacote: numa máquina virtual atualizada, instale-o com `apt-get install qemu-guest-agent`, num shell da caixa.

:::


:::info
**Desde a 0.125.0 o pacote leva as imagens dos contêineres**, por isso tem perto de 200 MB e não alguns megabytes. Uma caixa que foi atualizada em vez de instalada, e ainda roda o dataplane e o roteamento como serviços do systemd, **passa para os contêineres no próximo boot**, igual a uma caixa instalada pela mídia. Uma caixa que já roda nos contêineres passa a usar as imagens da versão nova, e não mais as da versão anterior.

:::

# Próximo passo

[Reiniciar o dataplane e ler o show version](/s/wiki/doc/reiniciar-o-dataplane-e-ler-o-show-version-oYbDeUg7JJ)
