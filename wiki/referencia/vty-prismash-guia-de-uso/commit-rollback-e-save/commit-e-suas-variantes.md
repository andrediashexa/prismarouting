# commit e suas variantes

`commit`, `commit check`, `commit confirmed` e os demais. Esta página faz parte de [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA).

## `commit` e suas variantes

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `commit` |           | aplica a candidata |
| `commit check` |           | valida sem aplicar |
| `commit remap` |           | aplica uma mudança que move assinantes existentes para novos endereços públicos e blocos |
| `commit cutoff` |           | aplica uma mudança que deixa de anunciar o prefixo por onde esta sessão chegou |
| `commit diverge` |           | aplica uma mudança que mapeia assinantes de forma diferente do par com quem esta caixa divide um endereço de serviço |
| `commit confirmed [<1-60>]` | minutos; sem número, 10 | aplica, e desfaz sozinho a menos que seja confirmado |
| `commit at <quando>` | `03:00`, `amanhã`/`tomorrow 03:00`, dia da semana, `AAAA-MM-DD HH:MM` ou `in <n> minutes\|hours` | a própria caixa aplica a candidata nesse momento; nada é aplicado agora |
| `commit comment <texto>` | texto livre; aspas em volta são retiradas | registra uma nota junto com este commit, que `show rollback` mostra ao lado da revisão |

`commit` funciona em qualquer nível do modo de configuração — dentro de `nat`, de `cgnat`, de um pool, de uma conta, de um bloco de roteamento — e depois dele você continua no nível em que estava. No modo operacional ele é recusado: entre com `configure` antes.

**Como as palavras se combinam.** `remap`, `cutoff` e `diverge` combinam entre si, em qualquer ordem, e vêm **antes** de `confirmed` ou de `comment`: `commit remap comment "ampliação do pool residencial"` e `commit cutoff remap confirmed 5` funcionam. Cada uma reconhece só a consequência que nomeia — `diverge` não deixa passar um corte que pedia `cutoff`. `confirmed` e `comment` vão juntos, nessa ordem:

| Digitado | O que a caixa faz |
|----------|-------------------|
| `commit confirmed 5 comment "teste"` | janela de 5 minutos, e o comentário `teste` gravado com a revisão |
| `commit comment teste confirmed 5` | recusa: `'confirmed' comes first` — nada é aplicado |
| `commit comment "teste confirmed 5"` | grava o comentário `teste confirmed 5`, sem janela: entre aspas é texto |

A recusa da segunda linha existe porque quem digita aquilo espera um desfazer automático; antes ela gravava tudo como comentário e não abria janela nenhuma.

### Agendar: `commit at` e `system reboot at`

Quem agenda uma mudança para as 03:00 está dormindo às 03:00, e a sessão que digitou o comando já acabou. Por isso quem cumpre é a **caixa**, não a sessão: o agendamento é um arquivo, e uma unidade do sistema o consulta a cada 15 segundos. Sair do VTY não cancela nada.

| Digitado | O que a caixa faz |
|----------|-------------------|
| `commit at 03:00` | valida a candidata agora e a aplica às 03:00 — hoje, se ainda não passou, senão amanhã |
| `commit at tomorrow 03:00` | o mesmo, no dia seguinte (também `today`, um dia da semana em inglês ou `2026-12-20 03:00`) |
| `system reboot at 04:30` | reinicia a caixa nesse momento; as sessões terminam e ela volta sozinha |
| `show schedule` | o que está agendado, quando, e por quem |
| `clear schedule [commit \| reboot]` | cancela o agendamento, ou os dois |

O horário é o do relógio da caixa. Aceita-se de 1 minuto a 30 dias à frente; depois disso a caixa recusa, para que um agendamento esquecido não fique para sempre.

**Um** `**commit at**` **só se cumpre em uma caixa que não mudou.** Ele guarda a configuração em vigor contra a qual a candidata foi escrita. No momento marcado, se a configuração em vigor já é outra, alguém mexeu na caixa no intervalo e aplicar a candidata antiga desfaria o trabalho dessa pessoa: a caixa **recusa**, registra o motivo no histórico de eventos e apaga o agendamento.

**Uma caixa desligada no momento marcado não "tira o atraso".** Passados 10 minutos do horário, a ação é descartada e o evento diz isso: um reinício marcado para as 03:00 que encontra a caixa subindo às 09:00 é o reinício que ela acabou de fazer.

Há um `commit at` e um `system reboot at` por vez; agendar de novo troca o anterior. Todo agendamento, cumprimento, recusa e cancelamento vai para o histórico de eventos.

`commit check` vem sozinho: é uma pergunta, não aplica nada, e o que vier depois de `check` não muda a resposta.

### `commit check` antes de qualquer coisa

É o comando que responde *"isso passa na validação?"* antes de aplicar. Ele confere a candidata inteira sem tocar no equipamento — só comandos de leitura vão para o dataplane.

**Ele diz quem seria re-mapeado**, que é a razão de existir de perguntar antes:

```
configuration check succeeds
  this change RE-MAPS subscribers that already have mappings
    194 of 256 subscribers move
    100.64.0.1 -> 200.150.0.9 port 1536-2047
    100.64.0.2 -> 200.150.0.10 port 1024-1535
  'commit' refuses this until it is asked for by name, with 'commit remap'
```

A conta não é estimativa: quem faz é o dataplane, com as duas definições e a mesma aritmética que rodaria depois. Não é recusa — o `check` não aplicou nada, então não há o que recusar; é o aviso que o comando existe para dar. Quem recusa é o `commit` comum, descrito em `*commit remap*`, logo abaixo.

Uma mudança que não move ninguém não imprime nada disso. Aviso que aparece sempre é aviso que ninguém lê.

### `commit diverge`, quando a caixa faz par com outra

Numa caixa que **sustenta um endereço de serviço com um par** — quer dizer, que tem `vrrp` numa interface — o `commit` confere a candidata contra a configuração do par, aquela que você copiou para `/etc/prisma-routing/peer.conf`, e **recusa** uma mudança que faria as duas mapearem assinantes de formas diferentes:

```
error: this change maps subscribers differently from the peer
    this box stands for a service address with another one, so a takeover would
    translate them there
error: pool 'business' is on this box and not on the peer, so after a failover
    its subscribers are translated by nothing at all
    nat / cgnat / pool business
    a takeover would put subscribers on blocks the other box never used, and
    neither box would log anything unusual, because nothing unusual happened to
    either of them
    if that is what you mean, type: commit diverge
```

**Por que isso é uma recusa e não um aviso.** Em modo determinístico o mapeamento é função da configuração: duas caixas com o mesmo pool concordam sem trocar um byte, e duas caixas com pools diferentes **falham em silêncio** — o failover passa a mapear assinantes para blocos que a outra caixa nunca usou, e as duas registram um dia perfeitamente normal. Não existe sintoma para notar depois.

**Por que existe a palavra que passa por cima.** Duas caixas não se commitam no mesmo instante. Toda ampliação de capacidade correta diverge o par entre o primeiro commit e o segundo, então uma recusa sem saída dispararia em todo procedimento certo — e a saída viraria "parar de copiar a configuração do par", que remove a conferência em vez da divergência. `commit diverge` é você dizendo que sabe, e o commit segue.

**Numa caixa que não faz par, nada disso acontece.** Sem `vrrp` em interface nenhuma, um `peer.conf` ali é material de comparação e nada mais: a caixa **avisa** sobre a diferença e aplica, como sempre fez. Nenhum arquivo em `/etc` cria um relacionamento que a configuração não declara.

Ele também diz **o que não verificou**:

```
configuration check succeeds for CGNAT and the box's own configuration
  2 routing statement(s) have no grammar in this VTY and were not read at all
    'show configuration' marks them; they go to FRR exactly as typed
  routing statements are checked for structure only; FRR validates them at
  commit, and can still refuse one
```

A contagem é das sentenças que a caixa repassou ao roteamento sem ler. `show configuration` e `show this` mostram **quais** são, marcadas com `<- not checked`. O `commit` comum não diz nada sobre isso, de propósito: repassar sentença é o caso normal aqui, e um aviso em todo commit vira um aviso que ninguém lê - inclusive o aviso que importa, o de que o roteamento não guardou o que foi aplicado.


:::warning
Cada statement de roteamento — prefix-list, route-map, vizinhos BGP — é conferido pela gramática do próprio roteamento **no momento em que é digitado**, dentro do bloco em que você está: um statement que o roteamento não aceita é recusado ali mesmo, com as palavras dele, e nada entra na candidata. O que essa conferência não vê é o que só faz sentido diante da configuração inteira — e isso o roteamento só decide no `commit`.

Isso significa que um `commit check` aprovado **não garante** que o `commit` seguinte vai passar.

E as recusas não são todas iguais. A maioria é decidida **antes** de qualquer coisa ser aplicada — o travamento de SSH, um route-map que não existe, um pool que o dataplane recusaria — e nessas nada é aplicado: a caixa fica inteira como estava e a candidata também.

A recusa de leitura de volta é a exceção, e é a que importa aqui. Ela só pode ser decidida **depois** que o roteamento já recebeu a configuração, porque é exatamente a descoberta de que ele recebeu e não guardou. Nessa **o resto do commit está em efeito** — o CGNAT e a configuração da própria caixa — e a volta é `rollback 1`. A própria mensagem diz isso.

Uma linha de **route-map** ou de **lista** (prefix-list, community-list, as-path) é diferente, e aí o commit **volta atrás sozinho**. Uma linha que o daemon recusou depois de a conferência de sintaxe aceitar fica no texto da configuração do roteamento, palavra por palavra, mas a cláusula roda sem ela — sem o `set`, ou casando mais do que foi escrito — em rotas de verdade. Por isso o `commit` lê o que cada daemon que aplica o route-map está rodando de fato e, se nenhum deles roda a linha, recusa, nomeia a linha e põe o estado anterior de volta. Vale para o route-map que você digita e para o que a política compila:

```
error: FRR refused 1 line(s) of your route-maps and lists
      route-map OP permit 10: set extcommunity rt 65000:100 additive
error: commit failed; rolling back to the previous state
```

Um route-map usado ao mesmo tempo por um vizinho BGP e por uma redistribuição do OSPF pode ter `set community`: o OSPF não roda essa linha, o BGP roda, e o commit passa.

:::

Antes esse comando dizia apenas *"configuration check succeeds"*, o que prometia mais do que ele tinha conferido — e numa janela de manutenção é essa frase que decide se a pessoa segue em frente.

### `commit remap` — a trava contra o desastre silencioso

Um `commit` comum **recusa** mudanças que alterem o mapeamento de assinantes existentes. Elas precisam ser pedidas pelo nome, com `commit remap`.

O motivo é que esse é o pior tipo de falha possível neste equipamento: acrescentar um prefixo público derruba **toda** a base de assinantes ao mesmo tempo, e a máquina não reporta nada de anormal — porque, do ponto de vista dela, nada de anormal aconteceu. A recusa transforma um acidente silencioso numa decisão explícita.

**É nessa recusa que aparecem os números.** O dataplane segura as duas definições e roda a mesma aritmética que rodaria depois, então a conta é exata e não uma estimativa — e vem com dois assinantes de exemplo, de onde para onde:

```
error: this change re-maps subscribers that already have mappings
    1024 of 1024 subscribers change public address or port block; 512 hold live
    state right now
    100.64.0.5 moves from 200.150.0.17:1536-2047 to 200.150.0.33:2048-2559
    100.64.0.9 moves from 200.150.0.17:2048-2559 to 200.150.0.34:1536-2047
    every session on this pool ends when it is applied. Past answers stay
    resolvable - the configuration trail records which definition was in force
    - but the subscribers do not.
    if that is what you mean, type: commit remap
```

Registre esse primeiro número no chamado de mudança: é quantos clientes vão ligar.

### `commit cutoff` — a mesma trava para o prefixo que carrega a sua sessão

A outra mudança que o equipamento não aplica sem ouvir a palavra: a que deixa de anunciar o prefixo por onde a **sua própria sessão** chegou. Retirar um prefixo de propósito é rotina — uma drenagem de manutenção, um cliente que saiu —, e a caixa não distingue isso de um erro de política. Então ela não recusa para sempre: ela pede o nome.

Duas formas, conforme o que a mudança faz:

```
error: 200.150.0.0/24: this change stops originating it, and it covers 200.150.0.7 - the address this session arrived on
    nothing here would advertise a route back to this box's end of your own session
    if that is what you mean, type: commit cutoff
```

```
error: 200.150.0.0/24: no neighbour would be sent it after this change, and it covers 200.150.0.7 - the address this session arrived on
    the outbound policy denies it to every neighbour that has one, so nothing would advertise a route back to this box's end of your own session
    if that is what you mean, type: commit cutoff
```

Ela **se cala** quando não consegue ter certeza: quando esta caixa não origina hoje um prefixo que cubra o endereço, quando nada o anunciaria de qualquer jeito, quando a política de saída de algum vizinho não pode ser lida até o fim, ou quando há `redistribute` e `aggregate-address` no meio. Numa sessão de console serial não há endereço contra o que conferir, e a caixa diz isso em vez de deixar você acreditar que a checagem rodou.

E `commit cutoff` **não** é uma licença para se trancar do lado de fora: ele é aplicado como `commit confirmed 10` — veja logo abaixo.

### `commit confirmed` — a rede de segurança para mudar remoto

```
prisma# [edit] commit confirmed 5
```

Aplica agora, e desfaz automaticamente em 5 minutos a menos que você confirme. É o que permite mexer em roteamento numa máquina remota: se a mudança cortar seu próprio acesso, a máquina se recupera sozinha.

Sem número, a janela é de 10 minutos. O prazo vai de 1 a 60; fora disso o commit é recusado e nada é aplicado:

```
error: commit confirmed 0: expected 1-60 minutes
    the window has to outlast a reconnection and end while somebody is still at
    the console
```

Zero é recusado de propósito: seria uma janela que nunca se arma, sob um `commit complete` que parece ter dado certo.

A caixa responde dizendo onde o desfazer está armado:

```
rollback at 2026-02-11T14:32:07Z, in 5 minute(s)
    unless you type 'commit' to confirm
    the revert is armed on the box, not in this session: logging out, losing
    this session or rebooting does not cancel it, and confirming does
```

**Quem desfaz é a máquina, não a sua sessão.** O prazo fica gravado no equipamento. Sair da VTY, perder o SSH, fechar o console serial ou reiniciar a máquina **não** cancela nada — só `commit` cancela. Isso é o que torna o comando útil: a falha contra a qual ele protege é exatamente a que derruba a sessão em que você está digitando.

#### Confirmar

Qualquer `commit` confirma a janela aberta — o `commit` sem mais nada, e também o que já traz a próxima mudança:

```
prisma# [edit] commit
confirmed: the box will not roll this change back
```

A exceção é outro `commit confirmed`: ele não confirma a janela anterior, abre uma nova, com o prazo novo.

Enquanto a janela estiver aberta, quem entrar na VTY é avisado logo no banner:

```
A 'commit confirmed' is waiting: this box rolls the last change back at 2026-02-11T14:32:07Z
unless you type 'commit' to confirm it.
```

#### Reboot dentro da janela

* Reiniciou **depois** de confirmar: nada é desfeito. A confirmação é registrada no momento em que você a dá, não no fim da janela.
* Reiniciou **antes** do prazo: o prazo continua valendo, e é um horário — não uma contagem que recomeça. Uma caixa que ficou desligada além do próprio prazo volta e desfaz na hora, porque ninguém confirmou.


:::warning
A máquina não distingue "reiniciei porque a mudança deu errado" de "reiniciei no meio da manutenção". Nos dois casos ela desfaz. É o lado seguro: confirmar custa uma palavra, e recuperar uma caixa inalcançável não custa palavra nenhuma — custa uma viagem.

:::

#### As mudanças que viram `commit confirmed` sozinhas

Três casos viram `commit confirmed 10` **mesmo que você não peça**: qualquer mudança em `ssh`, qualquer mudança em `user`, e o `commit cutoff` que você acabou de digitar. Os três podem cortar a sessão em que você está digitando, e a caixa diz por quê:

```
this commit can cut off the session you are using
    it changes SSH or accounts, or stops advertising the prefix this session
    runs over
    applying it as 'commit confirmed 10' rather than as a plain commit
```

São **três**, e não quatro. Entregar ao dataplane a placa por onde a caixa é alcançada já foi o quarto caso, com uma janela de trinta minutos e um `commit` de confirmação depois do reinício. Deixou de ser: a caixa reivindica a própria placa ao iniciar, e o estado que aquele desfazer produzia — o ajuste vazio, numa caixa de uma placa só — é exatamente o estado que reivindica aquela placa. Quem confirmava e quem não fazia nada terminavam no mesmo lugar, e o segundo pagava um reinício para chegar lá.


:::warning
**Se você tem procedimento escrito dizendo "reinicie, entre de novo e digite** `**commit**` **para manter a placa", apague esse passo.** Não existe janela para confirmar. O `commit` é inofensivo e não faz nada, e nenhum desfazer reinicia a caixa. `commit confirmed <minutos>` continua igual para qualquer mudança em que você queira uma janela.

:::

#### Quando a promessa não pode ser feita

Se o equipamento não conseguir gravar o prazo — disco cheio, permissão negada em `/etc/prisma-routing` —, ele **não** finge:

```
warning: the revert could NOT be armed on the box
    /etc/prisma-routing: Permission denied
    it will run in 10 minute(s) IF THIS SESSION LASTS THAT LONG, and not
    otherwise
    which is not the case it exists for: keep a second session open, and use
    'rollback 1' there if this one stops answering
```

Nesse estado o desfazer vale só enquanto a sessão durar. Abra uma segunda sessão antes de mexer.

# Ver também

* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — a página que reúne este assunto
