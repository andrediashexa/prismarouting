# show version: versões, build e daemons

Esta página mostra como ler o `show version`: as versões, qual build o dataplane está usando agora e quais daemons de roteamento estão de pé. A caixa manda você para cá quando um `show bgp`, um `show ospf` ou um `show isis` não responde, e quando um `commit` recusa uma instância de roteamento.


:::info
**Em poucas palavras:** a tela nomeia os daemons rodando e os parados, um por um. Se `plugin:` for diferente da primeira linha, a caixa foi atualizada e o dataplane ainda roda o build antigo até um reboot ou `system dataplane restart`.

:::

# Exemplo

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

# Como ler cada linha

| Linha | O que significa | Normal x problema |
|-------|-----------------|-------------------|
| `Prisma Routing` | A versão do que está instalado em disco | O sufixo entre parênteses identifica a árvore de onde o build saiu. Terminado em `-dirty`, **não** é uma versão publicada (abaixo) |
| `dataplane:` | A versão do VPP |                   |
| `plugin:` | A versão do **dataplane que está carregado agora**, lida da própria caixa | Normal: igual à primeira linha. Diferente: falta um reboot depois de uma atualização (abaixo) |
| `api:` | Como esta sessão fala com o dataplane | `one connection (vpp_papi)` é o normal. `vat2, a process per message` funciona, é bem mais lento por mensagem, e vem com o motivo embaixo |
| `routing:` | A versão do FRR |                   |
| `daemons:` | Os daemons de roteamento rodando e parados, por nome | Um daemon parado recebe a configuração que depende dele e não chega a lugar nenhum |
| `uptime:` | Depois dos daemons: o tempo de pé da caixa e do dataplane |                   |

# Os daemons parados

A linha dos daemons diz o que fazer: habilite o daemon em `/etc/frr/daemons` e reinicie o `frr`.

* Se quem estiver parado for um dos que o próprio FRR sobe sozinho, a mensagem é outra. Nesse caso o FRR não terminou de subir, e editar `/etc/frr/daemons` não muda nada.
* Os parados aparecem **por nome**, e não como ausência na lista dos que rodam. Quem chega aqui veio de uma mensagem que citou **um** daemon, e procurar por uma palavra que não está lá é exatamente como se tira a conclusão errada.

## Quando o FRR não responde

A tela diz isso, e não "nenhum daemon rodando":

```
  daemons:   FRR is not answering, so which daemons are running is not known
             this box's routing control plane is down rather than idle:
             'systemctl status frr' and its journal say why
```

São falhas diferentes, com correções diferentes:

| O que acontece | Correção |
|----------------|----------|
| O FRR não responde: o plano de controle está fora do ar | Levantar o FRR (`systemctl status frr` e o journal dizem por que caiu) |
| O FRR responde sem nada de pé: os daemons nunca foram habilitados | Editar `/etc/frr/daemons` |

Ler a primeira como a segunda manda você editar um arquivo numa caixa que não o teria lido.

# Qual build está encaminhando de verdade

A linha `plugin:` é a versão do **dataplane carregado agora**. A primeira linha, `Prisma Routing`, é a do que está em disco. Na imensa maioria das vezes as duas são iguais, e a caixa não diz mais nada.

Elas se separam num momento previsível: **entre uma atualização e o próximo boot**. Atualizar troca o dataplane em disco e **não reinicia** o dataplane que está rodando, de propósito, porque reiniciá-lo derruba todas as sessões da caixa. Até o reboot, a VTY, o autoteste e o coletor já são a versão nova, e quem traduz pacotes ainda é a antiga. A tela diz isso:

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

Não é um defeito, é um estado, e é um estado que **você escolhe quando encerrar**.


:::warning
Reiniciar o dataplane, por reboot ou pelo comando que a própria mensagem cita, carrega a versão nova e **derruba todas as sessões traduzidas** no momento em que o comando é dado. Por isso a caixa informa e não age sozinha: é uma janela de manutenção, não uma tarefa de rotina.

:::

**Sufixo** `**-dirty**`**.** Se o sufixo entre parênteses terminar em `-dirty`, aquele build **não** é uma versão publicada: saiu de uma árvore com alterações não commitadas. Isso precisa aparecer antes de qualquer investigação começar pelo caminho errado.

## Quando o dataplane não responde

A linha diz isso, e não "sem plugin":

```
  plugin:    the dataplane is not answering, so its build is not known
             this box is not forwarding at all rather than forwarding with an
             old build: 'systemctl status vpp' and its journal say why the
             dataplane is silent
```

Se o dataplane responder estando de pé **sem o plugin de CGNAT carregado**, a mensagem é outra, porque a correção é outra: aí a caixa encaminha e não traduz nada.

# O que esta tela não confere

A comparação acima é entre **dois** arquivos: o que está em disco e o que o dataplane carregou. A linha `Prisma Routing` é uma frase sobre cerca de trinta arquivos, e os outros vinte e oito não são conferidos aqui, de propósito: `show version` é rodado o tempo todo, e refazer a conta a cada vez sairia caro para dizer que está tudo certo.

Quem confere todos é o **autoteste de boot**, uma vez por boot, contra a lista que a instalação deixou na caixa. Se algum arquivo não for da versão que a caixa informa, é lá que aparece, com o nome do arquivo. A página [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt) descreve essa linha e o que fazer com ela.

# Ver também

* [show hardware e show version](/s/wiki/doc/show-hardware-e-show-version-as-placas-e-as-versoes-eyMXe5we3m) — a visão geral
* [Os demais show: sistema e versões](/s/wiki/doc/os-demais-show-sistema-e-versoes-jeSrKoDPdv) — `show system uptime` e os outros comandos de sistema
