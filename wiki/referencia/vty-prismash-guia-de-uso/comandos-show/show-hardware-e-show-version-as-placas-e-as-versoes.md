# show hardware e show version: as placas e as versões

As placas de rede que a caixa tem, e as versões do que está instalado e de pé. Esta página faz parte de [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4).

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

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a página que reúne este assunto
