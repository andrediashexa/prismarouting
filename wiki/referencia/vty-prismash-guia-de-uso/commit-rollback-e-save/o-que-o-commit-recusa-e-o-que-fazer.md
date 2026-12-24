# O que o commit recusa, e o que fazer

As recusas do `commit`, uma a uma. Esta página faz parte de [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA).

## O que o `commit` recusa, e o que fazer

Recusar é a coisa mais forte que este equipamento faz: ele conhece o estado da caixa e a mudança ao mesmo tempo, e há casos em que aplicar significa perder a caixa.

Nas recusas desta seção **nada é aplicado** - a candidata fica como está e você continua na sessão. Todas elas são decididas antes de a caixa tocar em qualquer coisa.

Há **duas** mensagens que não funcionam assim, e elas estão mais abaixo: a de leitura de volta do roteamento e a do roteamento que não mudou nada. As duas são descobertas depois que o roteamento já recebeu a configuração, e nelas o resto do commit está aplicado. Antes de sair de um erro acreditando que a caixa está intocada, leia a mensagem: ela diz qual dos casos você tem na tela.

As mensagens aparecem em inglês, porque é o que a caixa imprime. Elas estão aqui para você achar a sua.

### `this change locks everybody out`

Depois dessa mudança nenhuma conta entraria por SSH: ou nenhuma tem chave autorizada, ou a autenticação por senha ficaria desligada para todas as que têm senha. Dê uma chave a alguma conta, ou volte a permitir senha para uma que tenha.

### `this change leaves nobody able to configure the box`

Alguém ainda entra, mas ninguém que entre tem o papel de administrador. Um operador de CGNAT não concede papel, então a volta seria por um shell de root que talvez ninguém tenha. Dê `role administrator` a outra conta antes, ou permita o root por SSH.

### `cgnat logging enable: UDP export has no collector`

O log está ligado e não há para onde mandar. Uma caixa nesse estado parece registrar tudo e não entrega nada - e o registro é justamente o que precisa existir um ano depois. Acrescente `logging udp <coletor> src <origem>` dentro de `nat` > `cgnat`, ou exporte por TCP com `logging tcp <coletor>`, no mesmo nível.

Vale notar onde isso é recusado: **aqui**, e não no dataplane. Recusado lá, o resto da mudança já teria sido aplicado.

### `routing is configured and FRR is not answering`

Há configuração de roteamento na candidata e o roteamento não responde. Aplicar agora significaria perder silenciosamente tudo o que é de roteamento. A recusa vem em três linhas, e a segunda e a terceira dizem para onde **não** olhar:

```
error: routing is configured and FRR is not answering
    'systemctl status frr' and its journal say why; blaming the configuration
    for a daemon that is not running sends somebody to debug the wrong thing
```

A configuração não é o problema. Um daemon que não está de pé não recusa nada, não responde nada e não deixa log nenhum na candidata - quem for procurar o erro na configuração vai procurar muito tempo.

### `pool '<nome>': no prefix-inside` / `no prefix-outside`

Um pool sem um dos dois lados não traduz nada. Não é um ajuste que se completa depois: um pool assim aceito seria um pool que existe e não serve. A recusa diz qual dos dois falta e mostra a instrução que o completa:

```
error: pool 'RFC6598': no prefix-inside and no prefix-outside
    e.g. 'prefix-inside 100.64.0.0/10', 'prefix-outside 203.0.113.0/28'
```

São os **prefixos do pool** - quem chega (`prefix-inside`) e para onde é traduzido (`prefix-outside`) -, não o papel da interface (`interface <nome> inside|outside`), que é outra coisa. Até a versão 0.148.2 a mensagem dizia `inside and outside required`.

### `pool '<nome>' would be refused`

O dataplane olhou a definição inteira - tamanho de bloco, sobreposição de prefixo, capacidade, e se a faixa pública colide com um endereço local - e disse que não. A linha seguinte traz o motivo dele, nas palavras dele.

### `block-stride applies to bpa pools only, not to pool <nome>`

O `block-stride` diz a que distância fica o **segundo** bloco de um assinante que encheu o primeiro, contada ao longo dos blocos **mapeados** do endereço público dele. Num pool `deterministic` o bloco a mais não sai dali: sai da **reserva**, que é um conjunto à parte com regra própria de escolha - um bloco livre da reserva no próprio endereço do assinante, se a fatia daquele worker tiver um; senão, qualquer bloco livre que a fatia daquele worker tenha na reserva, em qualquer endereço, como descreve a página de [configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6). Esse caminho nunca passa pelos blocos mapeados, e por isso o `block-stride` nunca é lido ali - em nenhum tamanho, e em nenhuma máquina.

A recusa mostra as duas linhas em conflito, o `mode` e o `block-stride`, porque qualquer uma das duas resolve e qual delas mudar é decisão sua: tire o `block-stride`, ou ponha o pool em `mode bpa`.

É a mesma simetria da `reserve`, que só existe em pool determinístico: cada um dos dois ajustes pertence a um modo só, e o equipamento prefere dizer isso a guardar um ajuste que nunca teria efeito. Um pool que **era** dinâmico, tinha `block-stride` e passa a `deterministic` cai exatamente aqui - e essa é a hora de ficar sabendo o que ele está perdendo, não meses depois, olhando uma tela que promete uma distribuição que a caixa não faz.

**Um arquivo salvo por uma versão anterior** pode ter os dois no mesmo pool, porque a combinação era aceita e o `block-stride` simplesmente nunca valia ali. No boot a caixa **não recusa** esse arquivo: sobe o pool sem o `block-stride`, exatamente como ele já rodava, e deixa no log do boot a linha `note: block-stride <n> dropped from pool <nome>`. O próximo `save` grava o arquivo sem a linha. Um `rollback` para uma revisão que ainda tem os dois carrega a revisão na candidata e não aplica nada, como qualquer `rollback`; é o `commit` seguinte que cai na recusa acima. Numa caixa que subiu por esse caminho o pool já está rodando **sem** o `block-stride`, então o que esse `commit` recusa é a linha acrescentada a um pool que fica onde está - e não um pool novo. A diferença entre o boot e o prompt é deliberada: no boot ninguém está olhando, e uma caixa que sobe sem pool nenhum por causa de um ajuste que nunca teve efeito é um preço que ninguém pediu para pagar.

### `this box has no interface <nome>` e `interface <nome>: this box has no such interface`

Um statement nomeia uma interface que não existe aqui. A primeira forma vem de uma linha de roteamento ou de CGNAT que aponta para ela; a segunda, de entrar num bloco `interface` que a caixa não tem. `show interface` lista os nomes que ela tem, e é dali que o nome deve sair - inventar um é como o problema começa.

**No boot é diferente: uma placa que sumiu não derruba o resto.** Se o arquivo salvo cita uma placa que o dataplane não tem quando a caixa sobe - um módulo SFP que o driver recusou, uma placa tirada do servidor -, a caixa aplica tudo o que não depende dela e deixa de fora só o que depende: o bloco da própria placa, as sub-interfaces dela, um bundle que ficou sem nenhum membro, um `track` de VRRP nela, o bloco do FRR e qualquer linha de roteamento que a cite. A gerência, as rotas e os outros pools sobem normalmente. O console e o journal avisam com `warning: this box does not have: <placa>`, e o que ficou de fora aparece em:

```
show configuration pending
```

Enquanto houver algo pendente, o `save` é recusado (`save: refused, nothing was written`): a configuração em uso está sem as linhas da placa, e gravar seria a forma de o arquivo perdê-las. Quando a placa aparece, a caixa aplica sozinha o que esperava por ela - o mesmo que um boot com a placa faria. Se alguém fez `commit` depois do boot, ela não passa o arquivo por cima: avisa uma vez e deixa a decisão com você. Para abrir mão do que está pendente e voltar a poder gravar:

```
clear configuration pending
```

Pela API, o serviço de health `prisma.v1.Configuration` fica `NOT_SERVING` enquanto houver algo pendente.

### `a bundle member this box does not have`, `a port in two bundles` e `a bundle member with config of its own`

As três recusas de um bundle LACP (`interface ae<n>`), cada uma com o nome da porta no fim:

```
error: a bundle member this box does not have: ens29
error: a port in two bundles: enp2s0
error: a bundle member with config of its own: enp2s0
```

A primeira é um `member` com uma porta que o dataplane não tem, quase sempre um erro de digitação. A segunda é a mesma porta em dois bundles: uma porta só pode pertencer a um. A terceira é um membro com endereço ou lado de CGNAT próprio. Um membro deixa de encaminhar sozinho, então essa configuração vai no `ae<n>`, não na porta. Tire a configuração da porta e ponha no bundle.

### `this next hop is on no connected network: <próximo salto>`

Uma rota estática cujo próximo salto não está em nenhuma rede conectada desta caixa. Ela seria aceita e nunca encaminharia nada, porque não há interface por onde alcançar aquele endereço. Confira o endereço, ou configure a interface que deveria carregá-lo.

### `cannot reach the dataplane: <motivo>`

A VTY não conseguiu falar com o dataplane, então ela não pode nem aplicar nem conferir. Não é uma recusa sobre a sua mudança: é a caixa dizendo que metade dela não está respondendo. `show version` diz quais serviços estão de pé.

### `FRR accepted <n> statement(s) of this commit and did not keep them`

**Esta é a recusa diferente.** Ela não é decidida antes de aplicar: a caixa entregou a configuração ao roteamento, leu de volta o que ele guardou, e descobriu que parte não está lá. A descoberta só existe depois de aplicar.

```
error: FRR accepted 1 statement(s) of this commit and did not keep them
    router static / 203.0.113.0/24 next-hop blackhole
    this commit is NOT in effect as written, and nothing was rolled back: the
    rest of it is applied. 'rollback 1' puts the box back
    the configuration this box holds and the one FRR is running are not the
    same; 'show configuration' is this box's, 'start shell' then 'vtysh -c
    "show running-config"' is FRR's
```

Leia a segunda frase com cuidado, porque ela contradiz o que vale para todas as outras recusas: **nada foi desfeito, e o resto do commit está em efeito**. O CGNAT e a configuração da própria caixa estão aplicados. Quem sair daqui achando que a caixa está como estava vai diagnosticar a caixa errada.

`rollback 1` é a volta: ele carrega a revisão anterior na candidata, e você a aplica com `commit` como qualquer outra.

As sentenças recusadas aparecem uma por linha, com o bloco a que pertencem. As marcadas com `<- not checked` são as que esta caixa repassou sem ler: não têm gramática aqui, foram para o roteamento palavra por palavra, e são as que o roteamento tem mais chance de ter descartado.

A última frase é o que fazer em seguida. As duas configurações divergiram, e há um comando para ler cada uma: `show configuration` mostra a desta caixa.

### `the routing half of this commit reached FRR and changed nothing`

A irmã da anterior, e também descoberta **depois** de aplicar: o CGNAT e a configuração da própria caixa estão em efeito, e nenhuma das sentenças novas de roteamento pegou. A caixa lista até cinco delas e diz as duas causas prováveis:

```
error: the routing half of this commit reached FRR and changed nothing
    all 2 new statement(s) are still outstanding
```

A causa comum é um daemon de roteamento parado — `show version` diz quais estão de pé. A outra é inofensiva: sentenças que repetem o valor padrão do próprio roteamento, que ele não guarda. Nos dois casos a caixa não escreve `commit complete`, porque essa é a frase sobre a qual se constrói todo diagnóstico seguinte.

### E as duas que não são recusa, e sim pedido explícito

`commit remap` e `commit cutoff` existem porque re-mapear assinantes e retirar o prefixo que carrega a sua sessão são as duas piores coisas que se faz aqui sem querer. Estão descritas acima, e a diferença é que essas mudanças **podem** ser feitas: elas só não podem ser feitas por acidente.

São palavras diferentes de propósito: uma move os assinantes, a outra custa a sessão em que você está digitando, e quem reconheceu uma não foi avisado da outra.

# Ver também

* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — a página que reúne este assunto
