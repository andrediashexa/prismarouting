# Interface: IPv6, par de caixas, OSPF e IS-IS

O anúncio de roteador IPv6, o PREF64, o endereço que passa de uma caixa para a outra e o OSPF e o IS-IS na interface. Esta página faz parte de [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ).

## Anúncio de roteador IPv6

Uma interface com endereço IPv6 **não anuncia** esta caixa como roteador. Esse é o padrão, e é deliberado: numa porta voltada para assinante, anunciar seria um segundo gateway para todo mundo que recebe prefixo por DHCPv6-PD, ao lado do roteador que o assinante já usa.

Nas portas em que o anúncio faz sentido — um uplink, um trânsito, uma porta voltada para outros roteadores — ligue por exceção:

```
interface enp3s0
 no ipv6 nd suppress-ra
 exit
```

Ligado, o anúncio sai a cada 200 segundos com validade de 600 segundos, e mais três anúncios iniciais logo que é ligado. `show running-config` mostra a linha só nas interfaces onde ela foi escrita, porque nas outras ela é o padrão.


:::info
`ipv6 nd suppress-ra` também é aceito. Ele não muda nada — diz em voz alta o que já vale — e serve para deixar a intenção escrita na configuração, ou para desfazer a exceção numa interface onde ela foi ligada.

:::

## O prefixo NAT64 nos anúncios (PREF64, 464XLAT)

Num acesso só IPv6 atendido por um pool NAT64, o assinante ainda tem programa que só fala IPv4: um jogo, um cliente de VPN, um aplicativo que abre conexão para um endereço IPv4 escrito por extenso. O 464XLAT (RFC 6877) resolve isso com um **CLAT** do lado do assinante — no roteador dele ou no celular —, que traduz esse IPv4 para IPv6 endereçado ao prefixo NAT64, e o pool NAT64 desta caixa traduz de volta. Para isso o CLAT precisa saber **qual** é o prefixo, e numa rede com mais de um pool, ou com um prefixo que não é o `64:ff9b::/96`, ele não tem como adivinhar.

A caixa diz a ele, nos próprios anúncios de roteador — a opção PREF64 da RFC 8781 —, na interface voltada para os assinantes:

```
interface enp4s0
 no ipv6 nd suppress-ra
 ipv6 nd nat64 64:ff9b:1::/48
 exit
```

O prefixo é o `nat64-prefix` de um pool NAT64 desta caixa (veja [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6)). Sem prefixo, `ipv6 nd nat64` anuncia o `64:ff9b::/96`; a linha pode repetir, um prefixo em cada. Os tamanhos aceitos são os da RFC 6052: `/32`, `/40`, `/48`, `/56`, `/64` ou `/96`.

O `commit check` recusa duas coisas, cada uma dizendo o que fazer:

* `ipv6 nd nat64` numa interface que **não anuncia** — sem `no ipv6 nd suppress-ra` não há anúncio para levar o prefixo;
* um prefixo que **nenhum pool NAT64 traduz** — o CLAT que aprendesse esse prefixo mandaria o IPv4 do assinante para um destino que a caixa descarta. A recusa lista os prefixos que os pools desta caixa usam.

**Quem manda esse anúncio é o FRR, não o dataplane.** O anúncio do VPP não tem a opção PREF64; o do FRR tem, e sai pela mesma porta. Numa interface com `ipv6 nd nat64` a caixa passa o anúncio para o FRR e desliga o do dataplane, para que o assinante ouça **um** roteador só, com o prefixo em todo anúncio. Tirando o `ipv6 nd nat64`, o anúncio volta para o dataplane. Você não precisa escrever nada no FRR: as linhas são da caixa, `show running-config` as mostra dentro do bloco da interface e nunca na parte de roteamento.


:::info
O CLAT também pode aprender o prefixo perguntando `ipv4only.arpa` a um resolvedor DNS64 (RFC 7050). Esta caixa não é o resolvedor do assinante: o DNS64 que você opera precisa sintetizar com **o mesmo** prefixo que a caixa anuncia, ou os dois métodos discordam.

:::

## Um par de caixas e o endereço que passa de uma para a outra

Duas caixas, um endereço de serviço, e o assinante apontado para ele em vez de para qualquer uma das duas. É o VRRP da RFC 5798, e aqui ele roda **na interface do dataplane**, que é onde os pacotes chegam:

```
interface enp3s0
 ipv4 address 100.64.3.252/22
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 200
 vrrp 1 track enp4s0 decrement 150
 exit
```

Na outra caixa, o mesmo com o endereço dela e prioridade menor:

```
interface enp3s0
 ipv4 address 100.64.3.251/22
 vrrp 1 address 100.64.3.254
 vrrp 1 priority 100
 vrrp 1 track enp4s0 decrement 150
 exit
```

**O** `**vrid**` **tem que ser o mesmo nas duas caixas**, e diferente do de qualquer outro par no mesmo domínio de broadcast: é ele que diz de qual eleição cada anúncio fala, e é dele que sai o MAC virtual (`00:00:5e:00:01:<vrid>`).

**O MAC virtual é o que faz o assinante não precisar saber de nada.** Quem assume o endereço assume também esse MAC e manda um ARP gratuito. O CPE que estava com aquele endereço na tabela ARP continua mandando para o mesmo MAC, e o quadro passa a chegar na outra caixa — sem ninguém limpar cache em lugar nenhum.

`**priority**` **é a sua afirmação de quem deve ficar com o serviço.** Maior ganha, e a caixa que volta de uma manutenção **retoma** o endereço, porque é isso que a configuração diz. 255 é recusado: a RFC reserva esse valor para quem é dono do endereço, e uma caixa que divide o endereço com outra não é.

`**track**` **é a falha que o resto não cobre.** Uma caixa com o uplink arrancado continua viva e continua anunciando: ela segura o endereço do gateway e não alcança nada. Com `track`, a prioridade dela cai pelo decremento e o par assume. Escolha o decremento de forma que a queda leve a prioridade **abaixo** da do outro — 200 com decremento 150 vira 50, contra os 100 do par.

**O mesmo** `**vrid**` **serve o IPv6** (a partir da versão 0.153.1). Um endereço IPv6 no mesmo `vrrp <vrid>` cria o roteador virtual IPv6 (VRRPv3, RFC 5798) ao lado do IPv4, com a mesma prioridade, o mesmo `track` e o mesmo preempt — então o gateway IPv6 dos assinantes muda de caixa junto com o lado IPv4:

```
interface enp3s0
 ipv6 address 2001:db8:1200:ab00::2/56
 ipv4 address 100.64.3.252/22
 vrrp 1 address 100.64.3.254
 vrrp 1 address fe80::1
 vrrp 1 address 2001:db8:1200:ab00::1
 vrrp 1 priority 200
 vrrp 1 track enp4s0 decrement 150
 exit
```

O roteador IPv6 precisa de **um** endereço link-local (`fe80::...`), que é o primeiro que ele anuncia e o gateway para onde os assinantes apontam (RFC 5798, seção 5.2.9); o `commit check` recusa um roteador IPv6 sem ele, e um segundo link-local é recusado na hora. O MAC virtual do IPv6 é `00:00:5e:00:02:<vrid>`, e quem assume manda um Neighbor Advertisement não solicitado. O `show cgnat ha` mostra os dois roteadores do mesmo `vrid`, o IPv6 marcado `ipv6`.

**O** `**track**` **vale para a família do roteador.** O dataplane só considera "de pé" uma interface rastreada que tem endereço da família do roteador. A caixa liga o IPv6 (só o link-local, sem anúncio de roteador) na interface que um roteador IPv6 rastreia; para o roteador IPv4, a interface rastreada precisa de um endereço IPv4, e o `commit check` avisa quando não tem — um lado dos assinantes só IPv6 rastreado pelo roteador IPv4 do uplink nunca seria visto de pé.

**O que é recusado na hora em que você digita:** um endereço com máscara (`100.64.3.254/22` — o endereço virtual é um dos endereços da sub-rede da interface, não uma sub-rede), prioridade 255, e uma interface rastreando a si mesma: uma porta que caiu já parou de anunciar, e o que vale rastrear é o **outro** lado.

**Cada lado quer o seu.** Um endereço que se move no lado do assinante e nada no lado do uplink é um failover que o tráfego de volta não acompanha: configure um roteador virtual em cada lado, com `vrid` diferente.

### O que o endereço virtual não faz

**Ele não responde ping.** Quem não é dono do endereço não responde ICMP por ele, que é o comportamento padrão da RFC 5798 (seção 6.4.3) — e é o que esta caixa faz. O monitoramento deve pingar o endereço **próprio** de cada caixa, que é o que diz se aquela caixa está viva; o endereço virtual só diz qual das duas está com ele. Encaminhar **através** dele funciona normalmente, e é para isso que ele existe.

**Ele não sincroniza sessão nenhuma.** Conexões em curso caem no failover, como caem em qualquer NAT. O que não muda é o endereço público do assinante, porque em modo determinístico o mapeamento é função da configuração — a página de alta disponibilidade explica o que isso preserva e o que não preserva.

### Vendo o papel de cada caixa

```
prisma> show cgnat ha
  this box
    mapping fingerprint  e3b0c44298fc1c14
    pools                residencial

  role
    enp3s0 vrrp 1   master, holding the address
      address(es)        100.64.3.254
      virtual mac        00:00:5e:00:01:01
      priority           200
```

Quando alguma porta rastreada está fora, a linha da prioridade diz as duas coisas — o que está sendo anunciado e o que foi configurado — porque uma caixa anunciando menos do que foi configurado é uma caixa com um cabo fora, e não um problema de VRRP.

## OSPF e IS-IS na interface

Os protocolos de roteamento entram na porta por declarações dentro do próprio bloco `interface`, que é onde o FRR as guarda. Estas vão para o roteamento palavra por palavra; as da tabela do começo da página são aplicadas pela caixa no dataplane.

```
interface enp4s0
 ip ospf area 0
 ip ospf network point-to-point
 ip ospf cost 10
 ip router isis CORE
 isis network point-to-point
 isis metric 100
 exit
```

### OSPF (`ip ospf ...`)

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `ip ospf area` | `<área>`  | roda OSPF nesta interface, nesta área |
| `ip ospf cost` | `<1-65535>` | o custo desta interface |
| `ip ospf network` | `point-to-point\|broadcast` | `point-to-point` dispensa a eleição de DR, que é o que um enlace de trânsito quer; `broadcast` é o padrão em Ethernet |
| `ip ospf hello-interval` | `<1-65535>` | segundos entre hellos |
| `ip ospf dead-interval` | `<1-65535>` | segundos até o vizinho ser dado como caído |
| `ip ospf priority` | `<0-255>` | a prioridade desta caixa na eleição de DR |
| `ip ospf authentication` | `message-digest\|null` | MD5, ou nenhuma, sobrepondo a da área |
| `ip ospf authentication-key` | `<chave>` | a chave em texto; nunca é mostrada de volta |
| `ip ospf message-digest-key` | `<1-255> md5 <chave>` | uma chave MD5; nunca é mostrada de volta |
| `ip ospf passive` |           | roda OSPF aqui e não manda hello |
| `ip ospf bfd` |           | acompanha a adjacência com BFD |
| `ip ospf mtu-ignore` |           | não compara MTU na troca de base — a saída quando os dois lados discordam e não podem ser igualados |

### OSPFv3 (`ipv6 ospf6 ...`)

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `ipv6 ospf6 area` | `<área>`  | roda OSPFv3 nesta interface, nesta área — é a **única** forma de pôr uma interface no OSPFv3 |
| `ipv6 ospf6 cost` | `<1-65535>` | o custo desta interface |
| `ipv6 ospf6 network` | `point-to-point\|broadcast` | como no OSPF |
| `ipv6 ospf6 passive` |           | roda OSPFv3 aqui e não manda hello |
| `ipv6 ospf6 bfd` |           | acompanha a adjacência com BFD |
| `ipv6 ospf6 mtu-ignore` |           | não compara MTU |

`ipv6 ospf6 hello-interval`, `dead-interval` e `priority` também são aceitos, na grafia do FRR, mas o `?` não os oferece: digitados no valor padrão, o FRR não os guarda.

### IS-IS

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `ip router isis` | `<instância>` | roda IS-IS para IPv4 nesta interface |
| `ipv6 router isis` | `<instância>` | roda IS-IS para IPv6 nesta interface, na topologia que a instância tiver |
| `isis circuit-type` | `level-1\|level-2-only\|level-1-2` | de quais níveis esta interface participa |
| `isis network point-to-point` |           | sem eleição de DIS nem pseudo-nó; configurado de um lado só, a adjacência não sobe |
| `isis metric` | `<0-16777215> [level-1\|level-2]` | a métrica desta interface; acima de 63 exige `metric-style wide` na instância |
| `isis passive` |           | anuncia a interface e não manda hello |
| `isis hello-interval` | `<1-600>` | segundos entre hellos |
| `isis hello-multiplier` | `<2-100>` | quantos hellos perdidos até o vizinho cair |
| `isis password` | `clear\|md5 <senha>` | autenticação desta interface; nunca é mostrada de volta |
| `isis bfd` |           | acompanha a adjacência com BFD |

As chaves e senhas aparecem como `<set, not shown>` em `show this`, `show configuration` e `show running-config`. A configuração salva e as revisões de rollback guardam o valor de verdade, ou um rollback não conseguiria restaurá-lo.

O bloco do protocolo (`router ospf`, `router ospf6`, `router isis`) está em [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m).

## A placa entregue ao dataplane não é uma destas

`interface <nome>` configura uma interface que o dataplane **já tem**. Qual placa física ele recebe é outra decisão, um nível abaixo, e mora no topo do modo de configuração:

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit system / dataplane] commit
```

A diferença é prática. Numa caixa que ainda não recebeu placa nenhuma o dataplane não tem interface alguma, então não há `interface <nome>` para entrar — e `show interface` está vazio justamente na hora em que você precisa escolher. Por isso o nome aqui é o que o **Linux** dá à placa, e quem lista os candidatos é o próprio `?`.

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `interface`, em `system` > `dataplane` | `<placa>` | entrega esta placa ao dataplane no próximo início dele |
| `no interface`, no mesmo nível |           | a caixa deixa de pegar placa: estado seguro, alcançável por rede |

O `commit` guarda a escolha, recalcula o ajuste de boot e **não reinicia o dataplane** — a entrega derruba todas as sessões da caixa, inclusive a sua, então a janela é sua. Um nome que o Linux não tem é recusado na hora em que você digita, com a lista das placas que ele tem; o caso, com o que a caixa imprime, está em [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7).

A placa que carrega a rota default **não** é recusada: uma caixa nova é configurada no console, e é o ajuste de boot que, no boot que entrega a placa, lê o caminho de volta por ela e recusa a placa se não conseguir lê-lo.

`system dataplane restart`, no modo operacional, é outra coisa: reinicia o dataplane que já existe, sem trocar de placa.

## Placa adicionada com a caixa rodando

O dataplane só pega placas pelo DPDK quando **inicia**. Para uma placa adicionada no hypervisor com a caixa no ar, a caixa não espera o próximo boot, e também não reinicia o dataplane sozinha: um reinício derruba o CGNAT inteiro, com o bloco de portas e as sessões de todos os assinantes.

Em vez disso ela **anexa a placa ao dataplane em funcionamento pelo AF_XDP**, que lê a placa pelo driver do kernel. A placa encaminha na hora, e ninguém perde sessão.

**O que a caixa faz sozinha**, segundos depois de a placa aparecer:

* confere se a regra do boot pegaria essa placa. A placa reservada para gerência, o `PRISMA_DATAPLANE_IF` e a placa que tem endereço ou a rota default continuam sendo do Linux, exatamente como no boot;
* anexa a placa com o **mesmo nome** que o Linux deu a ela (`enp5s0`, por exemplo) e com o MAC dela mesma.

**O que você faz** é configurar a placa como qualquer outra: `interface enp5s0`, o endereço e `no shutdown`. Ela entra no Linux e no roteamento com o próprio nome, como as outras. O `show interface` avisa, embaixo da contagem, que ela está no AF_XDP e o que a leva para o DPDK.

**Passar a placa para o DPDK** é uma decisão sua, na janela que você escolher:

```
prisma> system dataplane restart
```

**Dê** `**save**` **antes.** O que volta depois do reinício é a configuração **salva**, e o comando avisa se houver algo confirmado e não salvo. Ele diz o que custa e reinicia o dataplane. A placa volta pelo DPDK, com o mesmo nome e a mesma configuração, junto com as outras placas de dados. Medido numa VM: o encaminhamento parou por 18 segundos e voltou sem perda. Um reboot faz o mesmo.


:::info
**O custo do AF_XDP é velocidade, não correção.** Numa placa virtio com uma fila só, o próprio kernel avisa que o envio fica num modo mais lento. Para uma placa que vai carregar assinantes em volume, deixe no AF_XDP só até a próxima janela.

:::

# Ver também

* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — a página que reúne este assunto
