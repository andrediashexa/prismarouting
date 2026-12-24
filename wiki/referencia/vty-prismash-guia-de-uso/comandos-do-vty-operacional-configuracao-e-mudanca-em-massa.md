# Comandos do VTY: operacional, configuração e mudança em massa

Os comandos do modo operacional e do modo de configuração, e como mudar muitas linhas de uma vez. Esta página faz parte de [VTY prismash — guia de uso](/s/wiki/doc/vty-prismash-guia-de-uso-h6sDAK8Dsh).

## Comandos do modo operacional

| Comando | O que faz |
|---------|-----------|
| `configure` | entra no modo de configuração |
| `show ...` | exibe informação (ver a página de comandos `show`) |
| `start shell` | abre um shell como processo filho; `exit` volta para a VTY. **Só administradores** — um shell nesta caixa é toda a capacidade de uma vez |
| `ping <host>` | manda echo requests e mostra o que voltou. Aceita `count <n>` e `source <endereço>` |
| `traceroute <host>` | o caminho até um host, uma linha por salto. Aceita `count <n>` (teto de saltos) e `source <endereço>` |
| `mtr <host>` | pinga todos os saltos do caminho e imprime um relatório. Aceita `count <n>` (ciclos) e `source <endereço>` |
| `monitor interface [<nome>] [interval <segundos>]` | o tráfego de cada interface como gráfico ao vivo, até `q` (ver a página de comandos `show`) |
| `monitor log [...]` | o registro de eventos da caixa conforme é escrito, até Ctrl-C, com os filtros do `show log` |
| `monitor cgnat logging [...]` | cada evento de bloco que o CGNAT exporta, em palavras, conforme sai; filtra por `subscriber`, `public`, `event`, `pool`, e `raw` mostra também a forma que vai no fio |
| `test policy <política> [route\|rib] <prefixo>` | passa uma rota para aquele prefixo pelos termos de uma política de `policy-options` e diz qual termo a decide, antes de a política ser aplicada em algum lugar; com `route`, uma rota descrita com os atributos dela; com `rib`, uma rota que a caixa tem |
| `clear bgp <vizinho> [soft [in\|out]]` | reinicia uma sessão BGP; `soft` reaplica a política sem derrubar a sessão. Só administradores |
| `clear ospf process` / `clear ospf neighbor <A.B.C.D>` | refaz o processo OSPF inteiro (toda adjacência cai junto) ou uma adjacência |
| `clear isis adjacency [<system-id>]` | refaz as adjacências IS-IS, todas ou uma |
| `clear interface counters [<interface>]` | zera os contadores de uma interface, ou de todas, no plano de dados. Só administradores |
| `clear cgnat subscriber <A.B.C.D>` | encerra todas as sessões de um assinante. O bloco de portas dele não volta na hora: fica reservado pelo hold-down e é liberado depois, com o registro de liberação no log, como numa expiração. Operadores de CGNAT também podem |
| `clear nat64 subscriber <endereço-IPv6>` | o mesmo, para um assinante NAT64, por qualquer endereço do prefixo dele |
| `clear pppoe session <id>` / `user <nome>` / `address <A.B.C.D>` / `all` | encerra uma sessão PPPoE, as de um usuário, a de um endereço, ou todas; os assinantes discam de novo |
| `clear configuration pending` | abre mão do que o boot deixou esperando por uma placa que a caixa não tem, para que o `save` volte a gravar (ver *Commit, rollback e save*) |
| `rollback <0-19>` | carrega uma revisão commitada na candidata |
| `save`  | grava a configuração em vigor em disco |
| `system upgrade [<versão>]` | sem versão, diz qual versão a caixa roda e qual é a mais nova publicada, sem mudar nada; com versão, baixa o pacote, recusa se o `sha256` não conferir e roda a atualização mostrando o que ela diz. A versão em uso e as anteriores são recusadas. Só `root` ou uma conta com `operator`, como o `system reboot` |
| `system dataplane restart` | para e sobe o dataplane de novo: **para de encaminhar e descarta o bloco de portas de todo assinante**. É o que leva para o DPDK uma placa adicionada com a caixa rodando. Diz o que custa antes de agir. Só `root` ou uma conta com `operator`, como o `system reboot` |
| `system reboot` | reinicia a caixa. **Só** `**root**` **ou uma conta com** `**operator**` (o grupo `prisma-operator`, desde a 0.149.26). Ser `administrator` não basta: quem não tem `operator` é recusado antes de qualquer coisa acontecer. Antes de agir, avisa o que custa: toda sessão nesta caixa termina; o dataplane para; **se há algo em vigor que o boot não repõe e não foi salvo, isso se perde no boot** (`save` o mantém; contas, SSH e SNMP ficam na caixa e não contam, então uma appliance recém-instalada, sem nada salvo, não é avisada); **se há um** `**commit confirmed**` **sem confirmar, a caixa volta revertida** (`commit` confirma). Os dois últimos são medidos na hora e só aparecem quando são verdade. Depois, a caixa volta sozinha assumindo a placa dela — nada precisa ser digitado no console dela |
| `system shutdown` | desliga a caixa. **Só** `**root**` **ou uma conta com** `**operator**`, como o `system reboot`, e com os mesmos avisos — sessões, dataplane, o que não foi salvo, o que não foi confirmado. Uma diferença: ela fica desligada até alguém ligá-la de novo, e só então volta assumindo a placa sozinha |
| `install` | instala o Prisma Routing num disco desta máquina — **só existe rodando a partir da ISO** |
| `exit`  | encerra a sessão |

### Alcançabilidade: `ping`, `traceroute` e `mtr`

A primeira pergunta que alguém faz a um roteador é se ele alcança alguma coisa. As três respondem isso **de dentro da VTY**, e **qualquer conta pode rodá-las**, inclusive uma conta só de leitura: elas não mudam nada na caixa, e quem é chamado para dizer se a caixa alcança um destino nem sempre é quem pode configurá-la. Antes desta versão o único caminho era o `start shell`, que é só de administrador e entrega toda a capacidade de uma vez para responder uma pergunta sobre um pacote.

```
prisma> ping 8.8.8.8
PING 8.8.8.8 (8.8.8.8) 56(84) bytes of data.
64 bytes from 8.8.8.8: icmp_seq=1 ttl=117 time=8.44 ms
...
--- 8.8.8.8 ping statistics ---
5 packets transmitted, 5 received, 0% packet loss, time 4006ms

prisma> traceroute 8.8.8.8 source 200.0.113.10
prisma> mtr 8.8.8.8 count 10
```

**Toda sonda termina sozinha.** O padrão são 5 pacotes, o máximo que `count` aceita é 100, e existe um prazo de 300 segundos que interrompe a ferramenta que travar. Isso é deliberado: uma sonda que só para quando alguém interrompe, digitada no console serial de uma caixa no rack por quem depois foi embora, deixa aquele console inutilizável até alguém voltar. Ctrl-C também volta para o prompt, sem encerrar a sessão.

O `mtr` roda em **modo relatório**, não em tela cheia: uma tela curses num console serial a 115200 é ilegível.

**O que é recusado no prompt:**

| Você digitou | A caixa diz |
|--------------|-------------|
| `ping`       | `ping: no host`, com a forma de uso |
| `ping 1.1.1.1 count` | `not an option of this statement` — a opção veio sem valor |
| `ping x;rm`  | `not a host` — nome é letra, dígito e hífen em rótulos separados por ponto |
| `ping 1.1.1.1 count 0` | `count out of range` — é um inteiro de 1 a 100 |
| `traceroute 1.1.1.1 source nome` | `not a source address` — a origem é um endereço, não um nome |
| `mtr ...` numa caixa sem o `mtr` | `this box has no mtr`, dizendo o pacote que o traz |

Nada do que você digita chega a um shell: a caixa monta a lista de argumentos e executa o programa direto, sem shell nenhum no caminho.

## Comandos do modo de configuração

| Comando | O que faz |
|---------|-----------|
| `nat`   | entra na hierarquia de NAT; dentro dela, `cgnat` guarda pools, logging, timeouts e a memória do CGNAT, e `nat64` guarda os pools NAT64 |
| `interface <nome>` | entra na configuração de uma interface, ou cria uma sub-interface, um loopback ou um bundle LACP |
| `interface tun<n>` — túneis GRE e IPIP: modo, pontas, tabela de baixo | [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd) |
| `interface tun<n>` com `tunnel mode wireguard` — túnel cifrado: chaves, peer, keepalive | [Túneis WireGuard](/s/wiki/doc/tuneis-wireguard-DPuWoBURox) |
| `interface tun<n>` com `tunnel mode ipsec` — túnel IKEv2 para outros fabricantes: chaves, certificados, propostas | [Túneis IPsec](/s/wiki/doc/tuneis-ipsec-dtBd8shjfW) |
| `router bgp` com `bgp listen range` — hub e filiais do SD-WAN, BFD, dois hubs e a política contra vazamento | [SD-WAN: hub e filiais com BGP](/s/wiki/doc/sd-wan-hub-e-filiais-com-bgp-h51eoJcmc2) |
| `quality` em `interface tun<n>` — mede perda, latência e jitter e rebaixa o caminho ruim no BGP | [SD-WAN: escolha de caminho pela qualidade do link](/s/wiki/doc/sd-wan-escolha-de-caminho-pela-qualidade-do-link-kT0Hu3ukIi) |
| `traffic-steering` — manda por um túnel escolhido o tráfego de um prefixo ou de uma marca DSCP, e volta para a tabela de roteamento quando o túnel não pode levá-lo | [SD-WAN: desvio de tráfego por prefixo e DSCP](/s/wiki/doc/sd-wan-desvio-de-trafego-por-prefixo-e-dscp-HOMi2r7wC8) |
| `router static` | entra no bloco das rotas estáticas |
| `router bgp <AS>` / `router ospf [vrf <nome>]` / `router ospf6` / `router isis <nome>` | protocolos de roteamento (FRR) |
| `rpki`  | validação de origem: os caches que esta caixa consulta |
| `bfd`   | detecção de falha em fração de segundo: sessões e perfis; quem usa diz `bfd` na própria declaração (um vizinho BGP, uma rota estática) |
| `fib-policy bgp\|ospf\|isis\|static <política>` | quais rotas de um protocolo vão para a tabela de encaminhamento, por uma `policy-statement` |
| `policy-options` | política de roteamento no formato do Junos: listas de prefixos, comunidades, AS-path e `policy-statement` |
| `ip prefix-list <nome> ...` / `ipv6 prefix-list <nome> ...` | uma lista de prefixos, na sintaxe do FRR, para casar em route-map |
| `bgp as-path access-list` / `bgp community-list` / `bgp large-community-list` | as listas que uma route-map consulta |
| `system` | a máquina: `dataplane` (a placa entregue ao dataplane), `cpu` (núcleos por papel), `memory` (memória por papel), `hardware` (ajustes dos drivers das placas), `logging` (para onde vai o registro de eventos) e `management` (a VRF da gerência) |
| `pppoe` | assinantes PPPoE: interfaces de acesso, endereços, limites |
| `aaa`   | autenticação e contabilização: os servidores RADIUS, em `radius` |
| `hostname <nome>` / `no hostname` | o nome da caixa: o do Linux, o do FRR e o `sysName` do SNMP — e o que o prompt mostra |
| `dns server <endereço>` / `no dns server <endereço>` | os resolvedores que a caixa consulta, até três |
| `ssh ...` | daemon SSH |
| `user <nome>` | uma conta que pode logar |
| `snmp ...` | agente SNMP, somente leitura por construção |
| `snmp-user <nome>` | um usuário SNMPv3 |
| `api ...` | a API de gerência (gRPC, TLS mútuo), desligada por padrão |
| `commit ...` | aplica a candidata; vale em qualquer nível |
| `rollback <0-19>` | carrega uma revisão commitada na candidata |
| `show ...` | exibe informação |
| `ping` / `traceroute` / `mtr <host>` | as mesmas sondas do modo operacional, em qualquer nível |
| `top` / `up [<n>]` | anda na hierarquia sem sair do modo de configuração |
| `replace pattern <regex> with <substituto> [upto <n>] [\| compare]` | troca uma expressão regular em toda a candidata, ou só no nível em que você está; veja abaixo |
| `rename <caminho> <nome> to <nome-novo>` | renomeia um pool, uma prefix-list, uma route-map, um peer-group ou uma interface criada pela configuração, e tudo o que aponta para ele |
| `exit`  | sai do nível atual; no topo, sai do modo de configuração |


:::info
**Algumas declarações mudaram de lugar.** O CGNAT virou os níveis `nat` > `cgnat`, em que se entra (`nat`, `cgnat`, `pool residencial`); as rotas estáticas viraram um bloco embaixo de `router` (`router static`, com `<prefixo> next-hop <próximo-salto>` dentro); a placa do dataplane foi para `system` > `dataplane`; e o lado do CGNAT de uma interface é escrito no bloco dela (`cgnat inside` ou `cgnat outside`). É onde o operador procura por elas.

A forma de uma linha só do CGNAT (`nat cgnat pool ...`, `cgnat ...`) é recusada, digitada ou lida de um arquivo salvo: depois de atualizar, rode `save` antes de reiniciar. `dataplane interface` no topo é recusado no prompt, dizendo para onde foi; um arquivo salvo com ele ainda é lido, e o próximo `save` o reescreve. `interface <nome> inside` dentro de `cgnat` ainda é aceito, com uma nota dizendo que vai aparecer no bloco da interface. `ip route ...` no topo continua indo para o roteamento. Dentro de `router static`, a única forma é `<prefixo> next-hop ...`: a forma `route ...` dentro do bloco foi retirada, e um arquivo salvo que ainda a tenha é recusado inteiro.

Um pool NAT64 é escrito em `nat` > `nat64`, ao lado de `cgnat`; dentro de `cgnat` ele é recusado, digitado ou lido de um arquivo salvo, sem mudança automática. `mode dynamic` virou `mode bpa`: digitado é recusado com a palavra nova, e um arquivo salvo com a antiga é lido e regravado com a nova. `radius` dentro de `pppoe` foi para `aaa` > `radius`: digitado é recusado dizendo para onde foi, e um arquivo salvo na forma antiga é lido e regravado.

:::

## Mudar muitas linhas de uma vez: `replace pattern` e `rename`

As duas palavras do Junos para a mudança que mexe em muitas linhas — um /30 que muda, uma VLAN renumerada, um pool ou uma lista que troca de nome —, que de outro jeito é apagar e redigitar cada linha que a menciona. As duas mudam **só a candidata**: nada chega ao equipamento antes do `commit`, então `show configuration compare`, `commit check`, `commit confirmed` e `rollback` funcionam sobre o resultado como sobre linhas digitadas.

### `replace pattern`

```
replace pattern <regex> with <substituto> [upto <n>] [| compare]
```

No topo, vale para a candidata inteira; dentro de um nível — `nat` > `cgnat`, um pool, `router bgp 65000`, uma interface — vale só para as declarações **dentro** dele, nunca para o cabeçalho do próprio nível. `upto <n>` troca só as `n` primeiras ocorrências, na ordem em que `show configuration` as mostra. A caixa diz quantas trocas fez.

`| compare` no fim é o ensaio: mostra a diferença e o veredito e **não guarda nada**:

```
prisma# [edit] replace pattern "200\.150\.0\.16/30" with 200.150.0.20/30 | compare
--- candidate
+++ after replace
@@ -31,3 +31,3 @@
 ip prefix-list CGN-IN seq 10 permit 100.64.0.0/22 le 32
-ip prefix-list CGN-OUT seq 10 permit 200.150.0.16/30
+ip prefix-list CGN-OUT seq 10 permit 200.150.0.20/30
 !
1 substitution(s) in 1 statement(s)
it passes the checks; nothing staged ('| compare' is a dry run)
```

Sem o `| compare`, o resultado vai para a candidata:

```
prisma# [edit nat / cgnat / pool lab] replace pattern 4096 with 2048
1 substitution(s) in 1 statement(s)
staged in the candidate; 'show configuration compare' reviews it
```

A expressão é a do Python, com `\1` no substituto. Um padrão com espaço, ou com uma `|` que não é o pipe, vai entre aspas. Três decisões, tomadas pelo lado conservador:

* **Um padrão nunca atravessa uma declaração.** Cada declaração é comparada sozinha, sem o recuo que a posiciona — `^` é o começo da declaração. Um padrão que casa com o vazio (`a*`) e um substituto que quebra a declaração em duas são recusados.
* `**!**` **não entra no padrão:** nesta VTY ele começa um comentário.
* **O nível não renomeia a si mesmo.** Dentro de `pool lab`, o `replace` não muda o nome `lab`; quem renomeia é o `rename`, que segue as referências.

### `rename`

```
rename <caminho> <nome> to <nome-novo>
```

Renomeia o nome onde ele é declarado **e em todo lugar que aponta para ele**. O caminho é relativo ao nível em que você está, como no Junos: no topo, `rename nat cgnat pool lab to lab-a`; dentro de `nat` > `cgnat`, `rename pool lab to lab-a`.

| No topo | O que segue |
|---------|-------------|
| `rename nat cgnat pool <nome> to <novo>` / `rename nat nat64 pool ...` | o pool; um nome só entre `cgnat` e `nat64`, como no dataplane |
| `rename ip prefix-list <nome> to <novo>` / `rename ipv6 prefix-list ...` | as entradas (com a descrição de cada uma), o `prefix-list-inside`/`-outside` de um pool, o `match ip address prefix-list` de uma route-map, o `neighbor ... prefix-list` do BGP, o `area ... filter-list prefix` do OSPF |
| `rename route-map <nome> to <novo>` | as entradas e cada `route-map <nome>` que a usa: BGP, `redistribute`, `ip protocol`, `call` |
| `rename router bgp <AS> peer-group <nome> to <novo>` | a declaração e cada `neighbor` daquela instância que o nomeia; de dentro de `router bgp`, `rename peer-group <nome> to <novo>` |
| `rename interface <nome> to <novo>` | uma sub-interface (o pai fica o mesmo), um loopback ou um bundle: o bloco, a estrofe do FRR, a rota estática, o `passive-interface`, o `track` do VRRP |

```
prisma# [edit] rename ip prefix-list CGN-IN to CGN-INSIDE
renamed in 4 place(s)
staged in the candidate; 'show configuration compare' reviews it
```

O que fica de fora, por enquanto: os nomes de `policy-options` (o compilador deriva deles as route-maps `PO-`), VRFs e contas. Uma porta física também — o nome dela é o da placa, não da configuração. Renomear um pool o **recria** no dataplane com o nome novo: o mapeamento é o mesmo, e as sessões em curso nele caem, como em qualquer mudança que recria um pool.

### O que é recusado, e como

O resultado passa pelas mesmas conferências de uma linha digitada: cada declaração alterada é conferida no nível dela pelo próprio prompt (o FRR incluído, para as linhas de roteamento) e depois vem o `commit check`. Se algo é recusado, **nada** fica na candidata, e a recusa diz a primeira linha que falha e por quê:

```
error: line 34 of the result is refused; nothing staged
    route-map UPSTREAM-OUT allow 10
    not a statement FRR accepts here; nothing staged
    FRR answered: % Unknown command: route-map UPSTREAM-OUT allow 10
    '?' lists what this level takes
```

Uma troca que deixa uma referência pendurada — a lista de um pool renomeada à mão com `replace`, por exemplo — é recusada pelo `commit check`, que diz o que ficou pendurado:

```
error: the result fails the commit check; nothing staged
error: pool 'lab-a': prefix-list-outside CGN-OUT does not exist
    the pool's addresses come from an 'ip prefix-list' with at least one
    permit; write it, or name another
```

O `commit check` só recusa pelo que **esta** troca causou: se a candidata já não passava antes — um daemon parado, um pool pela metade —, quem diz isso é o `commit`.

O `rename` recusa também um nome que já existe, e uma linha de roteamento que menciona o nome antigo num lugar que a VTY não sabe ler — em vez de renomear o resto e deixar aquela apontando para nada:

```
error: rename: that name is taken; nothing renamed
    'CGN-OUT' is already a prefix-list here, or a name it would collide with
error: rename: a reference this VTY cannot follow; nothing renamed
    distribute-list prefix CGN-INSIDE out
    change that statement by hand first, or take the reference out
```

Pela API nada muda: o `ConfigService.Edit` aceita as duas linhas como o prompt, e o `SetConfig` já recebe a candidata inteira.

# Ver também

* [VTY prismash — guia de uso](/s/wiki/doc/vty-prismash-guia-de-uso-h6sDAK8Dsh) — a página que reúne este assunto
