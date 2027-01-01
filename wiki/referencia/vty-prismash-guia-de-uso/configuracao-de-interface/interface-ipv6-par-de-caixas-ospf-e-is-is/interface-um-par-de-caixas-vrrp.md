# Interface: um par de caixas (VRRP)

Esta página mostra como duas caixas dividem um mesmo endereço de gateway, para que o assinante não perceba quando uma delas sai do ar. Use ao montar um par ativo/reserva.


:::info
**Em poucas palavras:** as duas caixas têm o mesmo `vrrp <vrid> address`. A de maior `priority` fica com o endereço. `track` faz a prioridade cair quando o uplink cai, para a outra assumir. Configure um roteador virtual em cada lado (assinantes e uplink).

:::

# Como funciona

O **VRRP** (RFC 5798) é uma eleição entre duas caixas por um endereço de serviço. O assinante aponta para esse endereço, e não para qualquer uma das duas. Aqui ele roda **na interface do dataplane**, que é onde os pacotes chegam.

No diagrama, observe que o CPE do assinante sempre manda para o mesmo MAC virtual: quem muda é a caixa que responde por ele.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph ass["Assinantes"]
        C["CPE<br/><small>gateway 100.64.3.254</small>"]
    end
    subgraph par["Par de caixas"]
        A(["<b>Prisma A</b><br/><small>priority 200<br/>master</small>"])
        B(["<b>Prisma B</b><br/><small>priority 100<br/>backup</small>"])
    end
    U["Uplink"]
    C -- "manda para o MAC virtual<br/>00:00:5e:00:01:01" --> A
    A -- "anuncia: estou com o endereço" --> B
    C -. "A caiu ou perdeu o uplink:<br/>B assume o MAC e manda ARP gratuito" .-> B
    A -- "track enp4s0" --> U
    B --> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class A,B prisma
```

# Exemplo: as duas caixas

Na caixa A, a preferida:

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

# O que cada parte faz

| Parte | O que faz e por quê |
|-------|---------------------|
| `vrid` (o número depois de `vrrp`) | **Tem que ser o mesmo nas duas caixas**, e diferente do de qualquer outro par no mesmo domínio de broadcast. É ele que diz de qual eleição cada anúncio fala, e é dele que sai o MAC virtual (`00:00:5e:00:01:<vrid>`) |
| MAC virtual | **É o que faz o assinante não precisar saber de nada.** Quem assume o endereço assume também esse MAC e manda um ARP gratuito. O CPE que estava com aquele endereço na tabela ARP continua mandando para o mesmo MAC, e o quadro passa a chegar na outra caixa, sem ninguém limpar cache em lugar nenhum |
| `priority` | **É a sua afirmação de quem deve ficar com o serviço.** Maior ganha, e a caixa que volta de uma manutenção **retoma** o endereço, porque é isso que a configuração diz. 255 é recusado: a RFC reserva esse valor para quem é dono do endereço, e uma caixa que divide o endereço com outra não é |
| `track` | **É a falha que o resto não cobre.** Uma caixa com o uplink arrancado continua viva e continua anunciando: ela segura o endereço do gateway e não alcança nada. Com `track`, a prioridade dela cai pelo decremento e o par assume |

**Escolha o decremento** de forma que a queda leve a prioridade **abaixo** da do outro: 200 com decremento 150 vira 50, contra os 100 do par.

**Cada lado quer o seu.** Um endereço que se move no lado do assinante e nada no lado do uplink é um failover que o tráfego de volta não acompanha. Configure um roteador virtual em cada lado, com `vrid` diferente.

# IPv6 no mesmo `vrid`

**O mesmo** `vrid` **serve o IPv6** (a partir da versão 0.153.1). Um endereço IPv6 no mesmo `vrrp <vrid>` cria o roteador virtual IPv6 (VRRPv3, RFC 5798) ao lado do IPv4, com a mesma prioridade, o mesmo `track` e o mesmo preempt. Assim o gateway IPv6 dos assinantes muda de caixa junto com o lado IPv4:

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

* O roteador IPv6 precisa de **um** endereço link-local (`fe80::...`). É o primeiro que ele anuncia e o gateway para onde os assinantes apontam (RFC 5798, seção 5.2.9).
* O `commit check` recusa um roteador IPv6 sem link-local, e um segundo link-local é recusado na hora.
* O MAC virtual do IPv6 é `00:00:5e:00:02:<vrid>`, e quem assume manda um Neighbor Advertisement não solicitado.
* O `show cgnat ha` mostra os dois roteadores do mesmo `vrid`, o IPv6 marcado `ipv6`.

**O** `track` **vale para a família do roteador.** O dataplane só considera "de pé" uma interface rastreada que tem endereço da família do roteador.

* A caixa liga o IPv6 (só o link-local, sem anúncio de roteador) na interface que um roteador IPv6 rastreia.
* Para o roteador IPv4, a interface rastreada precisa de um endereço IPv4, e o `commit check` avisa quando não tem. Um lado dos assinantes só IPv6, rastreado pelo roteador IPv4 do uplink, nunca seria visto de pé.

# O que é recusado na hora em que você digita

* Um endereço com máscara (`100.64.3.254/22`): o endereço virtual é um dos endereços da sub-rede da interface, não uma sub-rede.
* Prioridade 255.
* Uma interface rastreando a si mesma: uma porta que caiu já parou de anunciar, e o que vale rastrear é o **outro** lado.

# O que o endereço virtual não faz

**Ele não responde ping.** Quem não é dono do endereço não responde ICMP por ele, que é o comportamento padrão da RFC 5798 (seção 6.4.3), e é o que esta caixa faz.

* O monitoramento deve pingar o endereço **próprio** de cada caixa: é ele que diz se aquela caixa está viva.
* O endereço virtual só diz qual das duas está com ele.
* Encaminhar **através** dele funciona normalmente, e é para isso que ele existe.

**Ele não sincroniza sessão nenhuma.** Conexões em curso caem no failover, como caem em qualquer NAT. O que não muda é o endereço público do assinante, porque em modo determinístico o mapeamento é função da configuração. A página [Alta disponibilidade](/s/wiki/doc/alta-disponibilidade-Zc1pBKocic) explica o que isso preserva e o que não preserva.

# Como saber se deu certo

`show cgnat ha` mostra o papel de cada caixa:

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

| Linha | O que significa |
|-------|-----------------|
| `mapping fingerprint` | A marca do mapeamento do CGNAT desta caixa |
| `pools` | Os pools desta caixa |
| `enp3s0 vrrp 1` | O papel da porta nesse roteador virtual. `master, holding the address` quer dizer que esta caixa está com o endereço |
| `address(es)` | Os endereços virtuais |
| `virtual mac` | O MAC virtual   |
| `priority` | A prioridade anunciada |

**Quando alguma porta rastreada está fora**, a linha da prioridade diz as duas coisas: o que está sendo anunciado e o que foi configurado. Uma caixa anunciando menos do que foi configurado é uma caixa com um cabo fora, e não um problema de VRRP.

`show interface <nome>` mostra o mesmo papel para uma porta só, na linha `vrrp`.

# Ver também

* [Interface: IPv6, par de caixas, OSPF e IS-IS](/s/wiki/doc/interface-ipv6-par-de-caixas-ospf-e-is-is-UOCJpM87L1) — a visão geral destes assuntos
* [Alta disponibilidade](/s/wiki/doc/alta-disponibilidade-Zc1pBKocic) — o par de caixas e o que o VRRP preserva
