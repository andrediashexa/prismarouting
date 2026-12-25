# Sistema, SSH, hostname, DNS e contas de usuário

A placa entregue ao dataplane, o acesso por SSH, o nome da caixa, o DNS e as contas. Esta página faz parte de [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m).

# Sistema: a placa entregue ao dataplane

```
configure
 system
  dataplane
   interface enp2s0
   exit
  exit
 commit
```

| Comando | Onde | O que faz |
|---------|------|-----------|
| `interface <placa>` | `system` > `dataplane` | entrega esta placa, pelo nome que o **Linux** dá a ela, ao dataplane no próximo início dele; um nome que o Linux não tem é recusado com a lista dos que ele tem |
| `no interface` | `system` > `dataplane` | a caixa deixa de pegar placa no próximo início do dataplane |
| `control-plane`, `main-thread`, `workers`, `cgnat-workers` | `system` > `cpu` | os núcleos por papel |
| `control-plane`, `buffers` | `system` > `memory` | a memória por papel |
| `unsupported-sfp allow` | `system` > `hardware` | a placa ixgbe (X520 e família) aceita um módulo SFP+ que a Intel não homologou; `no unsupported-sfp` volta ao padrão, que recusa |
| `rx-ring <n>`, `tx-ring <n>` | `system` > `hardware` | o anel de recepção e o de transmissão de cada fila da placa, em descritores (padrão 1024); a caixa recusa o que a placa instalada não aceita; `no rx-ring` e `no tx-ring` voltam ao padrão |
| `host <endereço> [...]` | `system` > `logging` | manda o registro de eventos da caixa para um syslog; vale **no commit** (veja abaixo) |
| `vrf <nome>` | `system` > `management` | os serviços da própria caixa passam a viver na VRF de gerência; vale **no commit** (veja abaixo) |

Todas, menos `logging` e `management`, valem a partir do próximo boot ou do próximo início do dataplane: o `commit` grava a escolha e **não reinicia nada**. `cpu` e `memory` estão explicados em [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s), e a escolha da placa em [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ).

## Módulo SFP+ não homologado numa placa ixgbe

O driver `ixgbe` (Intel X520, X540, X550 e família) recusa a placa inteira quando o módulo SFP+ não está na lista dele. A placa some do Linux e não chega ao dataplane, e o journal do boot diz:

```
ixgbe 0000:01:00.0: failed to load because an unsupported SFP+ or QSFP module type was detected.
```

Com módulo de terceiros, que é comum, ou com um módulo que às vezes é lido errado, ligue a aceitação:

```
configure
 system
  hardware
   unsupported-sfp allow
   exit
  exit
 commit
```

Vale a partir do próximo boot: a caixa põe `ixgbe.allow_unsupported_sfp=1` na linha de comando do kernel, que o driver lê quando carrega. `show system hardware` mostra o que está configurado e o que o boot atual tem. A Intel avisa que um módulo que ela não testou pode ser instável; por isso vem desligado.

## O anel da placa: `rx-ring` e `tx-ring`

Cada fila de cada placa tem um anel de recepção e um de transmissão, medidos em descritores: quantos pacotes a placa guarda enquanto o dataplane não os busca (RX) ou enquanto ela não consegue enviá-los (TX). O padrão do driver é 1024. Um anel maior absorve rajadas curtas ao custo de um pouco de memória, e é o que se tenta primeiro quando o `rx-miss` ou o `tx-error` de `show interface` crescem sem o enlace estar saturado.

```
configure
 system
  hardware
   tx-ring 2048
   exit
  exit
 commit
```

O que um anel aceita depende da placa, e a caixa sabe qual é a sua. Um número que a placa instalada não aceita é recusado na hora, dizendo o que ela aceita:

```
error: hardware: tx-ring must be 64 to 8192, a multiple of 8 on ixgbe
```

| Placa | O que o anel aceita |
|-------|---------------------|
| Intel X520, X540, X550 e família (`ixgbe`) | de 64 a 8192, múltiplo de 8 |
| Intel X710, XL710 e família (`i40e`) | de 64 a 8160, múltiplo de 32 |
| Mellanox ConnectX (`mlx5`) | potência de 2, de 64 até o máximo que o firmware da placa informa |

Com mais de uma placa entregue ao dataplane, o número vale para todas, e a caixa aplica o limite da mais restrita. Uma placa que a tabela não conhece é tratada com o que todas as famílias aceitam, uma potência de 2 de 64 a 4096, e a tela diz que não a conhece.

O anel é lido quando o dataplane começa, então vale a partir do próximo boot: o `commit` grava o número e **não reinicia nada**. Só vale se o arquivo for salvo: o boot reaplica o arquivo salvo, e um arquivo que não tem o anel o desfaz. Rode `save` antes de reiniciar; o `commit` avisa quando falta. Reiniciar o dataplane para encaminhar e descarta o bloco de portas e as sessões de **todos** os assinantes; faça numa janela. `show system hardware` diz quais placas o dataplane pegou, o que cada uma aceita e o que está configurado:

```
cards the dataplane claims:
  0000:3b:00.0
    driver family ixgbe
    PCI ID 8086:154d
  a ring takes 64 to 8192, a multiple of 8
configured, in effect from the next reboot:
  unsupported SFP+     refused, ixgbe's default
  RX ring              set to 4104
  TX ring              set to 2048
this boot:
  unsupported SFP+     refused, ixgbe's default
```

Para saber se o anel maior ajudou, compare a **taxa** do `tx-error` (o quanto subiu, dividido pelos pacotes enviados no mesmo intervalo) antes e depois, no mesmo horário de tráfego. O contador sozinho só cresce e não diz nada.

## Para onde vai o registro de eventos: `system` > `logging`

A tarefa completa, com como conferir, está em [Mandar o log de eventos da caixa para o syslog do NOC](/s/wiki/doc/mandar-o-log-de-eventos-da-caixa-para-o-syslog-do-noc-N2uzxgzpZX).

O que o `show log` mostra — commits, reinícios com a causa, enlaces, módulos, sessões BGP e BFD, pools sem bloco, logins — vai também para até quatro coletores syslog:

```
configure
 system
  logging
   host 192.0.2.10
   host 192.0.2.11 protocol tcp severity warning
   exit
  exit
 commit
```

| Opção | Padrão | O que faz |
|-------|--------|-----------|
| `port <n>` | 514 em UDP, 601 em TCP | a porta do coletor |
| `protocol udp\|tcp` | `udp`  | UDP: um datagrama por evento. TCP: um fluxo, com o enquadramento por contagem de octetos (RFC 6587) |
| `severity error\|warning\|notice\|info` | `info` (tudo) | o nível mínimo mandado: aquele e os mais graves |
| `source-address <endereço>` | o da rota | o endereço de origem |
| `vrf <nome>` | a tabela padrão | a VRF por onde sai; tem de ser um `vrf <nome> table <n>` da configuração |

`no host <endereço>` para de mandar para ele; um segundo `host` com o mesmo endereço substitui o primeiro. O coletor é um **endereço**, nunca um nome: uma caixa cujo DNS caiu é justamente a que mais precisa mandar os eventos. Vale no `commit`, sem reiniciar nada.

Cada evento sai em RFC 5424, facility `daemon`, com o tipo do evento (`LINK`, `BGP`, `COMMIT`...) no MSGID e os campos como dados estruturados:

```
<28>1 2026-10-07T00:01:01.250Z edge-1 prisma-routing - LINK [event@67033
source="dataplane" kind="link" subject="memif1/0" reason="link"] interface
memif1/0: link down, administratively up: the wire or the far end
```

**Nada se perde se o coletor TCP cair.** Quem manda é o vigia de eventos da caixa, a partir do próprio `events.log`, que serve de fila: cada destino guarda até onde já mandou, e o que esperou vai quando o coletor volta — sem repetir —, mesmo depois de reiniciar o vigia ou a caixa. `show system logging` diz cada destino e se está chegando:

```
192.0.2.10:514 udp  info and above
  sending
  sent 3 event(s) since the watcher started, the last at 2026-10-07 00:01:01
192.0.2.11:601 tcp  warning and above
  not reached: connection refused; tried again every 30 s
  sent 0 event(s) since the watcher started
```

**Não confunda com a exportação do CGNAT.** `nat` > `cgnat` > `logging syslog` manda os registros de quem usou qual porta pública, para ordem judicial, e continua igual. São duas configurações e dois fluxos separados — um não carrega as linhas do outro — e devem ir para coletores diferentes.

## A gerência numa VRF própria: `system` > `management`

Desde a 0.152.4, a gerência pode morar numa VRF própria, para que a tabela principal fique livre para a default dos assinantes enquanto o SSH, a API e o SNMP continuam alcançáveis pelo gateway da gerência. A placa de gerência entra numa VRF como qualquer interface, com as rotas dela no bloco `vrf <nome>`, e `system` > `management` > `vrf <nome>` faz os serviços da própria caixa irem junto: sem ele, a placa fica na VRF e a caixa **não** responde por ela. Com ele, o SSH, a API e o SNMP respondem nos endereços da VRF, e o que a própria caixa origina - DNS, NTP, downloads do `system upgrade`, notificações SNMP, `system` > `logging` - sai pelas rotas da gerência, a não ser que a tabela principal tenha uma rota específica para o destino. O IPFIX por UDP, que o plano de dados manda, continua saindo pela tabela principal.

Vale no `commit` e de novo a cada boot. O `commit check` recusa uma VRF que a configuração não cria com `vrf <nome> table <n>` e, no commit que a liga, uma VRF sem nenhuma interface. `show system management` mostra a VRF configurada e o que o sistema tem em vigor. O exemplo completo, e o caso da placa de gerência que só o Linux tem (a virtio de uma máquina virtual), estão em [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ).


:::warning
**Use** `**commit confirmed**`**.** Se a sessão que fez o commit perder o acesso, ninguém confirma, e o rollback tira a placa da VRF e devolve a gerência à tabela principal. Tirar a gerência da VRF encerra as sessões SSH abertas por ela; a caixa atende as novas pela tabela principal.

:::

# SSH

```
configure
 ssh port <1-65535>
 ssh listen-address <endereço> [<endereço> ...]
 no ssh listen-address
 ssh permit-root-login yes|no|prohibit-password|forced-commands-only
 ssh password-authentication yes|no
```

| Valor de `permit-root-login` | Significado |
|----------------------------|-------------|
| `yes`                      | senha ou chave |
| `no`                       | de jeito nenhum |
| `prohibit-password`        | só chave    |
| `forced-commands-only`     | só comandos forçados |

| Ajuste | Padrão |
|--------|--------|
| `ssh port` | `22`   |
| `ssh listen-address` | `0.0.0.0 [::]` (todos os endereços, IPv4 e IPv6) |
| `ssh permit-root-login` | `prohibit-password` |
| `ssh password-authentication` | `yes`  |

`listen-address` tem de ser um endereço: qualquer outra coisa é recusada no prompt, porque o SSH recusaria o próprio arquivo e não subiria — numa caixa cujo outro caminho é um cabo serial.

**Desde a versão 0.152.5,** `**ssh listen-address**` **aceita uma lista**, IPv4 e IPv6 juntos, como `snmp listen-address` e `api listen-address` desde a 0.151.8:

```
configure
 ssh listen-address 192.0.2.166 2001:db8:1000:6::166
 commit
```

O SSH passa a responder em cada endereço da lista, e só neles. `show running-config` mostra o IPv6 entre colchetes, como o próprio sshd escreve: `ssh listen-address 192.0.2.166 [2001:db8:1000:6::166]`.

* **Sem** `**listen-address**` — ou depois de `no ssh listen-address` — o SSH responde em todos os endereços da caixa, **IPv4 e IPv6** (`0.0.0.0 [::]`), que é o padrão do próprio sshd. Até a 0.152.4, qualquer `commit` que mexesse no `ssh` gravava `ListenAddress 0.0.0.0` e o SSH por IPv6 parava de responder.
* **Um endereço que a caixa não tem é recusado no** `**commit**`, antes de o sshd ser avisado: `error: ssh listen-address 192.0.2.99: not an address of this box`. Um endereço de uma interface que está numa VRF só é aceito quando a gerência está nessa VRF (`system` > `management` > `vrf`), que é o que permite ao sshd escutar nele.
* Um `0.0.0.0` (ou `::`) junto com um endereço da mesma família é recusado: o curinga já escuta em todos.
* **Uma configuração salva antes da 0.152.5 carrega igual.** Um endereço só continua sendo um endereço só. Uma caixa que nunca teve um `commit` de `ssh` salvou `ssh listen-address [::]` — o primeiro endereço do padrão do sshd, lido sozinho; carregada numa caixa em que o sshd está no padrão, essa linha continua valendo IPv4 e IPv6, em vez de tirar o SSH por IPv4 no boot.

**O** `**commit**` **recusa uma configuração em que ninguém mais consegue entrar por SSH**, ou em que ninguém que entra consegue mudar nada — tirar o papel do último administrador, por exemplo. O console não conta: pode não estar ao alcance de quem está configurando.

# Nome da caixa (hostname)

```
configure
 hostname cgnat-sp1
 commit
```

O nome da caixa, num lugar só: o do Linux (o que `hostname` responde, o `/etc/hostname` e a linha `127.0.1.1` do `/etc/hosts`) e o `sysName` que o SNMP responde. Antes da versão 0.145.0, mudar o nome era editar esses arquivos à mão.

O nome segue as regras de hostname: letras, dígitos e hífens, com pontos separando as partes, até 64 caracteres, e **começando por letra** — o FRR recusa qualquer outro. `no hostname` volta ao nome padrão da instalação, `prisma-routing`.

`show running-config` mostra o nome que a caixa tem agora. Uma configuração salva antes da 0.145.0 não tem essa linha e não muda o nome da caixa ao carregar; o primeiro `save` depois do upgrade passa a gravá-la.

A partir da versão 0.148.0 **o prompt mostra o nome da caixa**: `cgnat-sp1>` no modo operacional e `cgnat-sp1# [edit]` no de configuração. Ele muda logo depois do `commit` que renomeia a caixa, na mesma sessão. Uma caixa com o nome padrão da instalação (`prisma-routing`) continua mostrando `prisma>`, como nas telas deste guia. Um nome com mais de 20 caracteres aparece cortado, com um `~` no fim.

Os daemons do FRR recebem o nome no `commit`, mas continuam mostrando o nome com que foram iniciados.

# DNS

```
configure
 dns server 1.1.1.1
 dns server 2606:4700::1111
 commit
```

Os servidores DNS que a caixa consulta, sem editar `/etc/resolv.conf` à mão. Até três, consultados na ordem em que foram digitados. Um quarto é recusado, porque o sistema só consulta os três primeiros e um quarto apareceria na configuração sem nunca ser usado. `no dns server <endereço>` remove um.

**Numa caixa com gerência por DHCP, o DHCP para de mexer no DNS enquanto houver** `**dns server**` **configurado.** Sem isso, a próxima renovação do lease colocaria de volta os servidores do DHCP, sem aviso. Removido o último `dns server`, a caixa volta a usar o que o DHCP (ou a instalação) tinha definido.

`show running-config` mostra os `dns server` que foram configurados pela VTY. Os servidores recebidos do DHCP não aparecem ali, porque não são uma configuração sua.

**Comando por ssh cai no VTY.** `ssh <conta>@<caixa> "show cgnat pool"` é executado pelo VTY, com o papel da conta. Só root e administradores (`prisma-admin`) recebem um shell do sistema, seja por comando direto, por `scp`/`rsync` ou quando o VTY falha. Uma conta de CGNAT ou somente leitura que tenta um comando do sistema recebe uma explicação e a sessão termina.

# Contas de usuário

```
configure
 user <nome>
  role administrator|cgnat-operator
  operator
  ssh-key <tipo> <chave> [comentário]
  password <hash>
  no role
  no operator
  no ssh-key <chave>
  no password
  exit
 no user <nome>
```

| Comando | O que faz |
|---------|-----------|
| `role administrator\|cgnat-operator` | o que a conta pode mudar; sem papel, somente leitura |
| `operator` | a conta pode atualizar, reiniciar e desligar a caixa e reiniciar o plano de dados; `no operator` tira |
| `ssh-key <tipo> <chave> [comentário]` | uma chave pública autorizada, como aparece no `authorized_keys`; pode repetir |
| `password <hash>` | um hash crypt; texto claro é recusado |
| `no ssh-key <chave>` | tira uma chave; o começo dela basta |
| `no user <nome>` | remove a conta; `root` não pode ser removido — restrinja-o com `ssh permit-root-login` |

O hash aparece como `password <set, not shown>` em `show this` e `show configuration`.

`**password**` **recebe um hash crypt, nunca uma senha em texto claro.** Gere com:

```sh
openssl passwd -6
```

## `role` — o que a conta pode mudar

| Valor | O que a conta pode mudar |
|-------|--------------------------|
| `role administrator` | roteamento, CGNAT, contas e a própria máquina |
| `role cgnat-operator` | só configuração de CGNAT |
| sem `role` | somente leitura          |

**A configuração é quem decide.** O papel é escrito no bloco do usuário, sai em `show running-config` e sobrevive ao `save` — e o `commit` o materializa nos grupos do sistema, acrescentando os que o papel exige e **retirando** os que ele não exige mais. Uma promoção feita por fora, direto no grupo, é desfeita no commit seguinte: é aqui que ela se escreve.

Além do grupo do papel, toda conta criada aqui entra nos grupos que dão **alcance** — os sockets do dataplane e os do roteamento. Sem eles a conta tem posto e não consegue exercê-lo: todo comando falha por permissão, inclusive os de leitura. É por isso que reaplicar o papel pela VTY conserta uma conta cujas participações saíram do lugar.

**Atualizar, reiniciar, desligar a caixa e reiniciar o plano de dados não vêm de papel nenhum.** Desde a 0.149.26 é o `operator`, ao lado do papel: ele dá exatamente `system upgrade <versão>`, `system reboot`, `system shutdown` e `system dataplane restart`, na VTY e pela API, e nada mais do que é do root. Vale com qualquer papel, inclusive sem papel: uma conta do NOC que só lê a configuração pode ser a que reinicia a caixa. E um administrador sem `operator` é recusado nesses quatro comandos, pelo nome. O `root` já pode tudo isso e não recebe `operator`.

`no role` devolve a conta a somente leitura. Um papel que não existe é recusado com a lista do que existe:

```
error: role 'supervisor': expected one of administrator, cgnat-operator
```

E `root` não recebe papel — os direitos dele vêm de ser root, não de grupo:

```
error: root's rights come from being root, not from a group
    this VTY does not manage root's memberships
```

O veredito fica na primeira linha e o motivo na segunda, dentro da largura do console. Como frase única ela passava de cem colunas e o terminal a quebrava onde calhasse.

A recusa vale para qualquer papel dado ao `root`, inclusive o nome certo de um papel que existe: não é o papel que está errado, é a conta.

# Ver também

* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — a página que reúne este assunto
