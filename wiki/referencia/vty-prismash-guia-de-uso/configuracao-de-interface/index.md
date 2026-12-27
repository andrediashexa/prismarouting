# Configuração de interface

Tudo o que se configura dentro de uma interface: endereços, VLAN, VRF, MTU, MAC, estado administrativo, filtro de origem, o lado do CGNAT, VRRP, OSPF e IS-IS na porta, loopbacks, bundles LACP e túneis. Para quem está subindo um enlace, terminando assinantes em VLAN ou investigando uma porta que não passa tráfego.

Entra-se numa interface a partir do modo de configuração, e sai-se com `exit`:

```
prisma> configure
prisma# [edit] interface enp3s0
prisma# [edit interface enp3s0]
```

O prompt diz em qual interface você está. `?` ou TAB listam o que vale ali dentro e nada além disso.

Mudar uma interface exige a capacidade de **administrador**. A exceção é o lado do CGNAT (`cgnat inside|outside`), que uma conta `cgnat-operator` também pode mudar.

## O que uma interface entende

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `description` | `<texto>` | para que a interface serve, até 63 caracteres; aparece em `show interface description` |
| `shutdown` |           | derruba a interface administrativamente |
| `no shutdown` |           | traz de volta |
| `ipv4 address` | `<prefixo>` | endereço IPv4; pode repetir |
| `ipv6 address` | `<prefixo>` | endereço IPv6; pode repetir |
| `no ipv4 address` | `<prefixo>` | remove **um** endereço, sem tocar nos outros |
| `ipv4 address dhcp` |           | o endereço IPv4, a rota padrão e os servidores DNS vêm de uma concessão DHCP; ver *Endereço por DHCP* abaixo |
| `dhcp default-route distance` | `<1-255>` | a distância da rota padrão que a concessão dá; sem ela, 254 |
| `mtu`   | `<576-9216>` | MTU, na interface e no par Linux dela; sem ela, 1500 |
| `linux-name` | `<nome>`  | **outro** nome pelo qual o roteamento e o `ip` enxergam esta interface; sem ele, toda interface já entra no Linux com o próprio nome |
| `vrf`   | `<1-4294967295>` | tabela de roteamento onde os endereços vivem; `0` tira a interface de uma |
| `vlan`  | `<1-4094> [inner <1-4094>]` | tag da sub-interface |
| `mac-address` | `<xx:xx:xx:xx:xx:xx>` | o MAC ao qual a interface responde |
| `cgnat` | `inside\|outside` | o lado desta interface no CGNAT: `inside` é por onde os assinantes chegam, `outside` por onde o tráfego traduzido sai |
| `no cgnat` |           | tira a interface do CGNAT |
| `no ipv6 nd suppress-ra` |           | anuncia esta caixa como roteador nesta porta (por padrão não anuncia) |
| `ipv6 nd suppress-ra` |           | volta ao padrão: não anuncia |
| `ipv6 nd nat64` | `[<X:X::X:X/M>]` | põe o prefixo NAT64 nos anúncios (PREF64, RFC 8781), para o CLAT do assinante; sem prefixo, `64:ff9b::/96`; pode repetir. Ver *O prefixo NAT64 nos anúncios* abaixo |
| `no ipv6 nd nat64` | `[<X:X::X:X/M>]` | tira aquele prefixo dos anúncios, ou todos |
| `mpls`  |           | encaminha rótulos MPLS nesta interface, no plano de dados e no par do kernel; `no mpls` desliga os dois. O kernel precisa ter `mpls_router` carregado e `net.mpls.platform_labels` diferente de zero, senão a caixa recusa dizendo qual |
| `urpf`  | `strict\|loose\|off` | descarta pacotes cuja origem não volta por aqui |
| `vrrp`  | `<1-255> address <A.B.C.D\|X:X::X:X>` | um endereço de serviço que esta caixa disputa com o par (RFC 5798); IPv4 ou IPv6, sem máscara; pode repetir. Ver *Um par de caixas* abaixo |
| `vrrp`  | `<1-255> priority <1-254>` | quem fica com o endereço quando as duas estão boas; maior ganha |
| `vrrp`  | `<1-255> track <interface> decrement <1-254>` | quanto a prioridade cai quando aquela outra porta cai |
| `no vrrp` | `<1-255>` | tira o roteador virtual inteiro desta interface |
| `member`, `lacp`, `load-balance` |           | só num bundle `ae<n>`; ver *Bundles LACP* abaixo |
| `tunnel mode`, `tunnel source`, `tunnel destination`, `tunnel underlay vrf` |           | só num túnel `tun<n>`; ver *Túneis GRE e IPIP* abaixo |
| `quality probe`, `quality threshold`, `quality hold`, `quality hysteresis` |           | só num túnel `tun<n>`: mede o túnel como caminho e o rebaixa quando está ruim; ver [SD-WAN: escolha de caminho pela qualidade do link](/s/wiki/doc/sd-wan-escolha-de-caminho-pela-qualidade-do-link-kT0Hu3ukIi) |
| `tcp-mss` | `<536-9000>` | baixa o MSS de toda conexão TCP que atravessa a interface, nos dois sentidos; o IPv6 fica 20 abaixo. `no tcp-mss` tira |
| `ip ospf ...`, `ipv6 ospf6 ...` |           | OSPF e OSPFv3 nesta interface; ver *OSPF e IS-IS na interface* abaixo |
| `ip router isis`, `ipv6 router isis` | `<instância>` | IS-IS nesta interface, para IPv4 e para IPv6 |
| `isis ...` |           | ajustes do IS-IS nesta interface |
| `exit`  |           | sai da interface |

## MTU

Uma interface sem `mtu` fica em **1500**, o padrão da caixa desde a 0.152.1, e `no mtu` volta para ele. Vale também para o que o `commit` cria: uma VLAN, um loopback, um bundle. Numa placa que não aguenta 1500 o padrão é o máximo da placa.

```
interface enp3s0
 mtu 9000
 exit
```

O `mtu` muda a interface do dataplane e o par dela no Linux, juntos. O `tcp-mss auto` de um pool é tirado da MTU das interfaces do CGNAT: em 1500 ele dá 1460.

Numa caixa instalada **antes** da 0.152.1 as interfaces continuam em 9000: a atualização escreveu `mtu 9000` em cada uma que não tinha `mtu`, e a placa segue aceitando quadros de até 9000. Ali, `no mtu` também leva a interface para 1500.

## Endereços

```
interface enp3s0
 ipv4 address 200.150.0.1/24
 ipv4 address 200.150.1.1/24
 ipv6 address 2001:db8::1/64
 exit
```

A palavra e o prefixo têm de combinar. `ipv6 address 10.0.0.1/24` é recusado:

```
error: '10.0.0.1/24' is not an IPv6 prefix
```

Isso não é preciosismo. Sem a checagem o endereço seria aceito e configurado do jeito errado, calado.

A grafia do FRR, `ip address <prefixo>`, também é recusada dentro do bloco, dizendo para usar `ipv4 address`: é essa que põe o endereço no dataplane, e o roteamento o enxerga pelo par Linux. `no ip address` continua aceito, para limpar uma linha que já esteja no roteamento.

`no ipv4 address 200.150.1.1/24` remove **aquele** endereço. Os outros ficam.


:::info
Ao trocar um endereço por outro, o antigo sai antes de o novo entrar — quem escreve as duas linhas no mesmo commit termina com um endereço, não com dois por um instante.

:::

## Endereço por DHCP

Num link de filial o provedor costuma entregar o endereço por DHCP. `ipv4 address dhcp` faz o próprio dataplane pedir uma concessão naquela interface:

```
interface enp3s0
 ipv4 address dhcp
 dhcp default-route distance 10
 exit
interface enp4s0
 ipv4 address dhcp
 dhcp default-route distance 20
 exit
```

Com a concessão vêm três coisas:

* **o endereço**, na interface do dataplane e no par dela no Linux, de modo que o roteamento o enxerga como uma rede conectada;
* **a rota padrão** para o roteador que o servidor indicou, entregue ao roteamento com a distância de `dhcp default-route distance`. Sem ela a distância é 254: qualquer rota configurada — uma estática, o BGP de um túnel — ganha da concessão. Com dois links por DHCP, dê uma distância a cada um: a menor vence e o outro link fica de reserva. Quando a concessão do preferido acaba, a rota dele sai e o tráfego passa ao outro sozinho;
* **os servidores DNS** da concessão preferida, gravados em `/etc/resolv.conf` — a não ser que `dns server` esteja configurado, que manda sobre qualquer concessão.

O endereço da concessão não aparece em `show running-config` nem vai para o arquivo salvo: o que se configura é `ipv4 address dhcp`. Uma interface tem o IPv4 por DHCP ou digitado, não os dois — o `commit check` recusa. Loopbacks e túneis não pedem concessão. Um túnel pode seguir o endereço que a concessão der: ver `tunnel source <interface>` em [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd).

Medido em laboratório: a concessão chegou 4,4 a 4,6 segundos depois do `commit`; quando o servidor trocou o endereço, a interface ficou 3,1 segundos sem endereço e voltou com o novo; quando o servidor sumiu, a concessão expirou no fim do prazo e a rota padrão passou para o outro link.

A concessão de cada interface:

```
prisma> show dhcp client
  enp3s0  bound
    address       192.0.2.106/24
    router        192.0.2.1, default route at distance 10, preferred
    server        192.0.2.1
    resolvers     192.0.2.53
    lease         120 s, renewed at 60 s, expires in 117 s
    followed by   tun0

  enp4s0  bound
    address       198.51.100.107/24
    router        198.51.100.1, default route at distance 20
    server        198.51.100.1
    resolvers     198.51.100.53
    lease         120 s, renewed at 60 s, expires in 117 s
```

`show interface <nome>` mostra a concessão numa linha `dhcp`, e `show log kind dhcp` registra uma concessão obtida, um endereço trocado, uma concessão perdida e os túneis que seguiram a troca.

## Endereço por PPPoE

Quando o provedor entrega o link em PPPoE - uma ONT ou um modem em modo bridge na frente da caixa - a própria caixa disca a sessão naquela interface:

```
interface enp3s0
 no shutdown
 ipv4 address pppoe
 pppoe username branch1
 pppoe password <a senha que o provedor deu>
 pppoe default-route distance 10
 exit
```

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `ipv4 address pppoe` | o IPv4 da interface, a rota padrão e os servidores DNS da caixa vêm de uma sessão PPPoE que a caixa disca nela | nenhum |
| `pppoe username <nome>` | o nome que o concentrador autentica (PAP ou CHAP, o que ele pedir) | nenhum; obrigatório |
| `pppoe password <senha>` | a senha; nunca mais aparece, em tela nenhuma | nenhum; obrigatório |
| `pppoe service-name <nome>` | disca só num concentrador que ofereça esse serviço | qualquer |
| `pppoe default-route distance <1-255>` | a distância da rota padrão que a sessão dá, contra qualquer outra rota para 0.0.0.0/0 | 254: qualquer rota configurada ganha |
| `no ipv4 address pppoe` | para de discar e tira todas as linhas `pppoe` da interface |        |

A sessão traz as mesmas três coisas que uma concessão DHCP: **o endereço**, numa interface de sessão da própria caixa (`pppoe-client0`, e o par dela no Linux, para o roteamento enxergar); **a rota padrão** por ela, com a distância de `pppoe default-route distance` - com um segundo link por DHCP ou PPPoE numa distância maior, o tráfego passa a ele sozinho enquanto a sessão está fora e volta quando ela volta; e **os servidores DNS** que o concentrador deu, quando essa rota é a preferida e `dns server` não está configurado. A caixa redisca sozinha: depois que o concentrador reinicia, quando a sessão cai e a cada boot.

A senha é guardada como uma chave IPsec: `show running-config` mostra `pppoe password <set, not shown>`, e o arquivo salvo a tem, para a caixa discar de novo depois de um reboot. O endereço da sessão não é configuração e não é salvo. Um túnel pode segui-lo: `tunnel source enp3s0` toma o endereço que a sessão deu.

O `commit check` recusa uma interface que disca e também tem IPv4 digitado ou por DHCP, uma sem usuário ou sem senha, uma que é também interface de acesso do servidor PPPoE (`pppoe` > `interface`), e uma numa VRF:

```
error: no pppoe password
    interface enp3s0: the concentrator asks for a username and a password;
    'pppoe password <...>' gives it
```

Medido em laboratório contra um concentrador PPPoE, com PAP e com CHAP: a sessão levou tráfego 9 a 11 segundos depois do `commit`; com o concentrador reiniciado, a caixa discou de novo sozinha e o tráfego voltou 9 a 12 segundos depois que ele caiu; com o concentrador fora, a rota padrão passou ao link DHCP em menos de 2 segundos e voltou para a sessão quando o concentrador voltou - em 4 segundos, ou até uns 20 quando a caixa estava entre duas tentativas. O servidor PPPoE pode rodar na mesma caixa, em outra interface.

Cada interface que disca:

```
prisma> show pppoe client
  enp3s0  up
    session       1, concentrator 2a:1f:b6:65:8b:b9
    address       100.64.0.10, peer 100.64.0.1
    interface     pppoe-client0, default route at distance 10, preferred
    resolvers     192.0.2.53, 192.0.2.54
    up for        4 s
    username      branch1
    followed by   tun0
```

Quando a sessão não sobe, a tela diz por quê, nas palavras do protocolo: uma senha errada aparece como `last failure  PAP authentication failed`, um concentrador que não responde como `Timeout waiting for PADO packets`. `show interface <nome>` tem uma linha `pppoe`, e `show log kind pppoe-client` registra cada sessão que sobe, cada uma perdida e cada recusa.

## O nome pelo qual o roteamento vê a porta

O dataplane e o sistema operacional são dois mundos, e o roteamento mora no segundo. O que liga os dois é o par: a interface pela qual o kernel, o `ip` e o FRR enxergam a porta do dataplane.

**Toda interface entra no Linux com o próprio nome, sozinha.** Assim que uma interface tem um bloco `interface` - com qualquer coisa dentro, até só um `no shutdown` -, ela aparece no `ip` e no roteamento com o mesmo nome. Isso vale para placa, sub-interface, loopback e placa adicionada com a caixa rodando. A `enp3s0` do dataplane é a `enp3s0` do FRR, e nada disso aparece na configuração: não há linha a escrever.

O nome é do Linux, e as regras dele valem: no máximo 15 caracteres e nenhuma barra. Uma placa que ninguém nomeou fica com a grafia que o dataplane dá a ela, cheia de barras, e essa o Linux não aceita. Para essa, e para quem quer outro nome, existe `linux-name`:

```
interface enp3s0
 linux-name vppwan0
 ipv4 address 200.150.0.1/24
 exit
```

Só nesse caso a linha aparece na configuração: quando diz um nome **diferente** do da interface. Um nome que o Linux não aceita é recusado dizendo por quê:

```
error: linux-name: 'GigabitEthernet0/12/0' cannot be a Linux interface name (15 characters, no '/')
```

O par é **lido de volta** do equipamento, não lembrado pela VTY. Uma configuração salva por uma versão anterior, que traz `linux-name enp3s0` em `interface enp3s0`, é lida normalmente, e o próximo `save` grava o arquivo sem a linha. A caixa continua exatamente igual.

A caixa não toma um nome que o Linux já usa para outra coisa: pedir o par com um nome ocupado falha, e derrubaria o `commit` inteiro.

Uma porta cujo nome o roteamento não aceita - mais de 16 caracteres, que é o que uma placa sem nome recebe do dataplane - é recusada no `commit`, com o limite na frase, antes de qualquer coisa ser aplicada. Numa caixa instalada isso não acontece: toda placa reivindicada leva o nome que tinha.

Os assuntos mais longos de interface têm página própria:

| Página | O que traz |
|--------|------------|
| [Interface: sub-interfaces, VRF, túneis, bundles e loopbacks](/s/wiki/doc/interface-sub-interfaces-vrf-tuneis-bundles-e-loopbacks-gu8S8z2jVH) | VLAN, VRF, túneis GRE e IPIP, bundles LACP e loopbacks |
| [Interface: IPv6, par de caixas, OSPF e IS-IS](/s/wiki/doc/interface-ipv6-par-de-caixas-ospf-e-is-is-UOCJpM87L1) | anúncio de roteador, PREF64, o par de caixas, OSPF e IS-IS |

## Estado administrativo

`shutdown` derruba os dois lados: a interface que encaminha pacotes e o par que o roteamento enxerga. Derrubar só um deixaria o protocolo de roteamento segurando adjacência sobre uma porta que parou de encaminhar — o vizinho acredita que o enlace está bom até o próprio temporizador dele expirar, e o tráfego some nesse meio-tempo.

Num mesmo commit, o que desce é aplicado **antes** das outras mudanças e o que sobe **depois**: uma interface que está sendo derrubada para de carregar tráfego antes de a configuração mudar embaixo dela, e uma que sobe já sobe configurada.

## Removendo um ajuste: `no`

`no ?` dentro da interface lista o que pode ser tirado, e depois da palavra o argumento continua sendo oferecido - `no urpf ?` mostra `strict`, `loose` e `off`.

Tirar um ajuste **não é o mesmo que ajustá-lo para o padrão**: a configuração deixa de dizer aquilo, e a interface fica com o que a caixa já tinha. `mac-address aa:bb:cc:dd:ee:ff` seguido de `no mac-address` devolve a interface ao MAC dela, que é o que se quer de quem digitou e voltou atrás.

A interface carrega dois tipos de linha: as desta caixa - `description`, `shutdown`, `mtu`, `urpf`, `vlan`, `vrf`, `mac-address`, `linux-name`, endereços, `ipv6 nd suppress-ra`, `ipv6 nd nat64`, `cgnat`, `vrrp`, `member`, `lacp`, `load-balance` - e as dos protocolos de roteamento - `ip ospf ...`, `ipv6 ospf6 ...`, `ip router isis`, `isis ...`. `no` funciona nos dois, e em cada caso vai para quem é dono do ajuste.

### `no vlan` não existe, e a caixa diz o que fazer no lugar

Uma sub-interface **é** a tag dela: o nome `enp3s0.700` e a VLAN 700 são a mesma informação, e a caixa recusa criar uma em que os dois discordem. Não existe, portanto, sub-interface sem tag - o que se quer é a sub-interface fora:

Digitar `no vlan 700` dentro da sub-interface é recusado, e a recusa diz o que fazer no lugar:

```
error: vlan cannot be removed
    a sub-interface is named after its tag, so one without a tag is not
    something the dataplane can hold
    remove the sub-interface itself: no interface <name>
```

A recusa vem em linhas próprias, dentro da largura do console: o veredito na primeira, o motivo no meio, e **o que digitar no lugar na última**. Por um tempo ela saía numa frase só, mais larga que a tela, e o terminal a quebrava onde calhasse - o que punha justamente o conselho do fim em qualquer lugar. Agora a última linha é sempre a última linha.

`no vlan`, sem número, recebe a mesma recusa: não há tag a tirar de qualquer forma.

`no interface enp3s0.700`, no nível de cima, remove a sub-interface e tudo o que estava nela.

## Uma interface em detalhe

`show interface` lista todas. Nomeando uma, a resposta muda de tabela para relatório:

```
prisma> show interface enp3s0
  enp3s0
    state       up
    mtu         9000
    addresses   200.150.0.1/24
    linux       tap4096 vppwan0
    vrf         0 (default)
    mac         02:fe:c1:ed:07:aa
    urpf        off
    cgnat       not attached
    counters
      rx bytes                     120
      punt                           2
```

Os contadores são o motivo de o relatório existir. *No ar* e *no ar e descartando quatro por cento do que chega* são idênticos numa tabela, e é o segundo que gera o chamado.

**Numa caixa que faz par, o relatório diz o papel da porta**, logo abaixo do CGNAT:

```
    cgnat       in2out
    vrrp 1      master, holding the address
                100.64.3.254 on 00:00:5e:00:01:01
```

É a primeira coisa que importa sobre uma porta quando existe parceira: se os assinantes estão nesta caixa ou na outra. `show cgnat ha` responde isso para a caixa inteira; aqui é para a porta que você já está olhando.

O que aparece é o **papel em vigor**, lido do dataplane — o que foi *configurado* está em `show this` e no arquivo salvo. Porta sem roteador virtual não mostra linha nenhuma: a maioria não tem, e aviso que aparece sempre é aviso que ninguém lê.

O nome exato tem precedência: pedir `enp3s0` numa caixa que também tem `enp3s0.100` traz o relatório da interface, não a lista das duas.

# Como conferir

* `show interface <nome>` traz o relatório, com estado, endereços, VRF, MAC e contadores;
* `show dhcp client` mostra a concessão de cada interface por DHCP: endereço, roteador, servidor, DNS, quando expira e a distância da rota padrão;
* `show interface terse` traz uma linha por interface com **duas** colunas de estado — `Admin`, que é o que alguém configurou, e `Link`, que é o que o cabo está fazendo: up/down é problema de enlace, down/down é `shutdown`;
* `show interface description` mostra a descrição de todas, ao lado dessas duas colunas;
* `show interface utilization <nome>` amostra os contadores e mostra quanto está passando agora, em bit/s;
* `monitor interface <nome>` mostra o mesmo ao vivo, num gráfico por sentido redesenhado a cada segundo até `q`;
* `show running-config` mostra o bloco da interface como o equipamento o lê de volta — o que está lá é o que está em vigor, não o que foi digitado.

# Ver também

* [Configuração de CGNAT](/s/wiki/doc/configuracao-de-cgnat-EIWRFS6OnJ) — o nível `cgnat`, e o que o lado de cada interface significa
* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — os blocos `router ospf`, `router ospf6` e `router isis`
* [Alta disponibilidade](/s/wiki/doc/alta-disponibilidade-Zc1pBKocic) — o par de caixas e o que o VRRP preserva
* [uRPF e origens forjadas](/s/wiki/doc/urpf-e-origens-forjadas-1Mb4LB6Dhf) — quando usar `strict` e quando `loose`
* [Multi-tenant com VRF](/s/wiki/doc/multi-tenant-com-vrf-3PDsWxfy6D) — quando cada cliente tem a própria tabela
