# Configuração de CGNAT

A configuração de CGNAT fica dentro de uma hierarquia: entra-se em `nat`, depois em `cgnat`, e é ali que ficam pools, logging e timeouts. O lado de cada interface (`inside` ou `outside`) fica no bloco da própria interface. Esta página diz o que existe em cada nível e como se anda entre eles.

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial] prefix-inside 100.64.0.0/22
prisma# [edit nat / cgnat / pool residencial] exit
prisma# [edit nat / cgnat] top
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] cgnat inside
```

O prompt diz sempre em que nível você está. `?` e TAB oferecem só o que vale naquele nível: em `nat` aparecem `cgnat` e `nat64`; em `cgnat` aparecem `pool`, `interface`, `logging`, `timeout` e o resto desta página.

## Andando entre os níveis

| Comando | Onde você vai parar |
|---------|---------------------|
| `exit`  | um nível acima: do pool para `cgnat`, de `cgnat` para `nat`, de `nat` para o topo |
| `up`    | um nível acima, igual a `exit` |
| `up <n>` | `n` níveis acima de uma vez |
| `top` ou `end` | o topo do modo de configuração, de qualquer nível |

`commit` (com todas as suas variantes) e `show` funcionam em qualquer nível, inclusive dentro de um pool. Não é preciso sair para aplicar, e depois do `commit` você continua no nível em que estava. `rollback` funciona em `nat` e em `cgnat`; dentro de um pool, dê `exit` antes. `ping`, `traceroute` e `mtr` também respondem em qualquer nível.

Em `nat` existem dois níveis: `cgnat`, para os pools com dentro IPv4, e `nat64`, para os pools NAT64 (dentro IPv6). Qualquer outra coisa é recusada:

```
prisma# [edit nat] pool x
error: under 'nat' there is 'cgnat' and 'nat64'
    each enters its level; 'exit' leaves 'nat'
```


:::warning
**A forma de uma linha só não existe mais.** `nat cgnat pool residencial`, `nat cgnat interface enp1s0 inside` e a grafia mais antiga `cgnat pool ...` são recusadas no prompt e também num arquivo salvo:

```
prisma# [edit] nat cgnat pool residencial
error: the one-line CGNAT form is gone
    enter 'nat', then 'cgnat', and type the rest there: 'pool <name>',
    'interface <name> inside', 'logging ...'
```

Uma caixa cujo arquivo salvo ainda tem essa forma recusa o arquivo inteiro no boot. Depois de atualizar, e **antes de reiniciar**, rode `save`: ele grava o que está rodando já na forma nova. [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) explica.

:::

## O que fica em `cgnat`

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `pool <nome>` | `<word>`  | cria ou edita um pool (entra no pool) |
| `interface <if> inside\|outside` |           | habilita CGNAT numa interface, do lado interno ou externo |
| `block-holddown <s>` | `<1-4294967295>` | segundos que um bloco fica reservado depois de ocioso |
| `rebalance enable\|disable` |           | se um worker cuja fatia de um pool dinâmico acabou pode pegar emprestado um bloco da fatia de outro worker; desligado por padrão, seção abaixo |
| `session-table buckets <n> memory <MB>` |           | quantos buckets a tabela de sessões tem; o número de `memory` não dimensiona nada. Vale só antes do primeiro pool: com a tabela já criada, o dataplane recusa |
| `memory` | `<GB>`    | a memória dada às sessões do CGNAT, em GB inteiros; vale a partir do próximo reboot, e `show cgnat memory` diz se já está em vigor |
| `timeout <tipo> <segundos>` |           | timeouts globais, na tabela abaixo |
| `logging ...` |           | exportação dos eventos de bloco (IPFIX ou syslog), na tabela abaixo |
| `identity ...` |           | de onde a caixa lê quem estava num endereço privado, para pôr no registro; tabela abaixo |
| `no pool <nome>` |           | remove um pool |
| `no interface <nome>` |           | desabilita CGNAT na interface (a forma antiga; hoje é `no cgnat` no bloco da interface) |

Os campos de dentro de um pool estão na página [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6).

## Timeouts globais

`timeout <tipo> <segundos>`, dentro de `cgnat`:

| Tipo | O que expira |
|------|--------------|
| `udp` | sessões UDP  |
| `icmp` | sessões ICMP |
| `tcp-transitory` | TCP em transição |
| `tcp-established` | TCP estabelecido |

Um pool pode sobrescrever esses valores (ver a página de configuração de pool). Um pool sem timeout próprio herda o global.

Um nome de timeout que não é um dos quatro é recusado no prompt, com a lista dos que existem. Um valor abaixo do piso que a RFC daquele protocolo estabelece é **aplicado** e avisado no `commit`: a decisão é sua, e o aviso existe para que ela seja tomada sabendo. Os pisos, e o que quebra abaixo de cada um, estão em [Timeouts e os pisos das RFCs](/s/wiki/doc/timeouts-e-os-pisos-das-rfcs-GvPsvW3hLf).

## Logging IPFIX

Dentro de `cgnat`:

| Comando | O que faz |
|---------|-----------|
| `logging udp <coletor> src <origem> [port <n>]` | para onde vai a exportação IPFIX por UDP |
| `logging enable` | habilita a exportação por UDP |
| `logging disable` | desabilita a exportação por UDP |
| `logging udp disable` | apaga o destino UDP |
| `logging tcp <coletor> [port <n>]` | exporta IPFIX por TCP |
| `logging tcp disable` | para a exportação por TCP |
| `logging syslog <coletor> enterprise <n> [port <n>] [facility <0-23>] [severity <0-7>]` | exporta os mesmos eventos como linhas syslog RFC 5424, por TCP |
| `logging syslog disable` | para a exportação syslog |

`src` não é opcional, e o destino tem que existir antes de `enable`: sem ele, `commit check` recusa e nada é aplicado. Sem `port`, o IPFIX vai para a 4739 e o syslog para a 601.

TCP existe porque a pergunta que importa não é "o coletor recebeu?", é **"o que acontece quando o coletor cai?"**. Com UDP, a resposta é silêncio. Por TCP — IPFIX ou syslog — o que o coletor não recebeu fica guardado na caixa e é reenviado, em ordem, quando ele volta.

O syslog existe para o coletor que não fala IPFIX, que é a maioria. O `enterprise` é obrigatório e é o **seu** número de empresa privada na IANA: a RFC 5424 reserva os nomes sem esse sufixo para o que a própria IANA registrou, e toda linha que a caixa escreve o carrega. Sem ele o `commit` recusa a linha.

UDP, TCP e syslog são independentes: dá para exportar por mais de um ao mesmo tempo.

## Quem estava no endereço: `identity`

Uma ordem judicial nomeia uma pessoa; o registro nomeia um endereço privado num instante. `identity` faz o registro carregar a identidade do assinante, lida no instante da alocação, para que ninguém precise cruzar duas bases sob pressão.

| Comando | De onde a identidade vem |
|---------|--------------------------|
| `identity file <caminho>` | um arquivo com uma linha por assinante: `<endereço-interno> <identidade>` |
| `identity dhcp-leases <caminho>` | o arquivo de leases do servidor DHCP (formato ISC dhcpd); só lease ativo conta |
| `identity radius secret <segredo> [port <n>]` | o accounting RADIUS que o BNG já manda; sem `port`, 1813 |
| `identity radius disable` | para de ouvir o accounting |
| `identity none` | nenhuma tabela: todo registro diz `unknown` |

A caixa **não** é um servidor RADIUS: ela só ouve o accounting, confere cada pacote com o segredo compartilhado e descarta sem resposta o que não confere. Sem `secret` o `commit` recusa a linha.

O caminho é configuração; o conteúdo do arquivo não é, e **nenhuma tela mostra uma identidade**. `show cgnat identity` diz quantas a caixa tem e quando as leu, e o segredo do RADIUS sai como `<set, not shown>` no `show running-config`.

Um pool BPA, ou determinístico com `reserve`, numa caixa que não exporta nada **não** recebe aviso no `commit`: quem diz se a caixa exporta é o `show cgnat logging` (e o `prisma-routing-selftest`). Confira ali, porque sem o registro não há como dizer quem usava uma porta.

## Empréstimo de blocos entre workers: `rebalance`

Num pool BPA cada worker do dataplane entrega blocos da sua própria fatia do pool, e um assinante cai sempre no mesmo worker. Por isso um assinante pode ser recusado enquanto a fatia de outro worker ainda tem blocos livres. `rebalance enable` deixa a caixa emprestar um bloco livre de uma fatia para outra, no ciclo de um segundo em que ela já expira blocos ociosos: o assinante recusado é atendido na tentativa seguinte, cerca de um segundo depois.

```
prisma# [edit nat / cgnat] rebalance enable
prisma# [edit nat / cgnat] commit
```

Ele **vem desligado**, e isso é medição, não cautela. Medido numa bancada com carga desigual entre três workers, ligado ele levou a fatia lotada de 13-15% das sessões sem atendimento para 0,4%; em troca, 7-9% das sessões das fatias que emprestam foram recusadas de início (atendidas depois de 6-9 segundos, na mediana) e cerca de 1% ficou sem atendimento. Com carga equilibrada entre os workers ele não ajuda: com folga, emprestou blocos nos picos e deixou 4 a 6 sessões sem atendimento em cerca de mil, contra 1 a 2 desligado; com todas as fatias cheias, só mudou de worker a falta, e a caixa atendeu de 0,7% a 2,7% menos. Ligue quando `show cgnat blocks` mostrar um worker recusando ao lado de outro com blocos livres. Ligue quando o seu pool dinâmico recusa assinantes enquanto `show cgnat blocks` mostra blocos livres na fatia de outro worker; quando todas as fatias estão cheias, a resposta é capacidade, em [Ampliar capacidade sem derrubar assinantes](/s/wiki/doc/ampliar-capacidade-sem-derrubar-assinantes-rWQkaj9r1u).

É uma configuração como qualquer outra: aparece no `show running-config` enquanto está ligado, o `save` grava, o `rollback` desfaz, e a caixa aplica de novo depois de um reboot e depois de `system dataplane restart`. `rebalance disable` desliga; os blocos já emprestados ficam onde estão. `show cgnat blocks` começa pelo estado:

```
rebalance off: a worker serves its subscribers from its own slice only
```

Numa caixa com um worker só a linha diz `rebalance on, and idle`: não há outra fatia de onde pegar emprestado.

## Como a caixa grava

`show running-config`, `show configuration` e o arquivo que o `save` grava trazem o bloco inteiro, do jeito que se digita:

```
! cgnat
nat
 cgnat
  pool residencial
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/28
   block-size 512
   policy interleaved
   mode deterministic
   exit
  exit
 exit
! interfaces
interface enp1s0
 cgnat inside
 exit
interface enp2s0
 cgnat outside
 exit
```

Dentro de `nat` / `cgnat` ficam os pools e depois os ajustes globais. O lado de cada interface aparece no bloco dela, junto com o endereço, a descrição e o MTU: quem lê uma porta vê ali mesmo que os assinantes chegam por ela.

## Habilitando numa interface

O lado do CGNAT é uma propriedade da interface e se digita no bloco dela:

```
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] cgnat inside
prisma# [edit interface enp1s0] exit
prisma# [edit] interface enp2s0
prisma# [edit interface enp2s0] cgnat outside
prisma# [edit interface enp2s0] exit
```

`inside` é a porta por onde os assinantes chegam; `outside`, a porta por onde o tráfego traduzido sai. `no cgnat`, dentro do bloco, tira a interface do CGNAT.

A forma antiga, `interface enp1s0 inside` dentro de `nat` / `cgnat`, continua aceita, para que roteiros e scripts já escritos sigam funcionando. A caixa avisa onde a linha passa a aparecer:

```
prisma# [edit nat / cgnat] interface enp1s0 inside
  note: kept as 'cgnat inside' in the block of interface enp1s0
```

Um arquivo salvo por uma versão anterior, com as linhas dentro de `cgnat`, é lido normalmente, e o próximo `save` grava cada uma no bloco da sua interface.


:::info
**A placa que vai para o dataplane não se escolhe aqui.** Ela é nomeada em `system` > `dataplane` > `interface <placa>`, e `show hardware` marca qual delas carrega a rota padrão — o caminho por onde a caixa é gerenciada. Nomear essa placa é aceito, e o `commit` diz se a entrega derruba a sessão em que você está; numa caixa de uma placa só, o endereço de gerência vai junto para o par que o dataplane mantém. O passo a passo está em [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7).

:::

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — os campos de dentro do pool
* [Configurar o CGNAT passo a passo](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7) — do zero ao primeiro assinante traduzido
* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — como aplicar o que foi configurado aqui
