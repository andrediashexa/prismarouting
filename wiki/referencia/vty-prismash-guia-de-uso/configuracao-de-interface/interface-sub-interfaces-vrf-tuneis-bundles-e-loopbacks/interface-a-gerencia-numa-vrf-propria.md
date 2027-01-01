# Interface: a gerência numa VRF própria

Esta página explica como a placa de gerência vai para uma VRF própria e por onde sai cada serviço da caixa depois disso. O passo a passo completo está em [Gerência numa VRF própria](/s/wiki/doc/gerencia-numa-vrf-propria-J762fuX62R).


:::info
**Em poucas palavras:** a placa de gerência entra numa VRF como qualquer interface, com as rotas dela no bloco `vrf` do roteamento. `system` > `management` > `vrf` diz à caixa que os serviços dela moram ali. Assim a tabela principal leva a default dos assinantes, e a gerência continua acessível pelo gateway dela.

:::

# Como fica o tráfego

No diagrama, observe que a caixa passa a ter dois caminhos de saída: o da gerência e o dos assinantes.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    G["Rede de gerência<br/><small>192.0.2.1</small>"]
    subgraph cx["Prisma"]
        M["VRF mgmt (tabela 100)<br/><small>placa enp1s0</small>"]
        T(["<b>Tabela principal</b><br/><small>default dos assinantes</small>"])
    end
    I["Uplink<br/><small>203.0.113.254</small>"]
    G -- "SSH, API, SNMP, prisma-web:<br/>a resposta volta pela gerência" --> M
    M -- "DNS, NTP, upgrade, traps, logs<br/>saem pelas rotas da gerência" --> G
    T -- "tráfego dos assinantes<br/>e IPFIX por UDP" --> I
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class T,M prisma
    class G ext
```

# Exemplo

```
vrf mgmt table 100
interface enp1s0
  vrf 100
  exit
vrf mgmt
 ip route 0.0.0.0/0 192.0.2.1
 ip route 198.51.100.0/24 192.0.2.1
 ipv6 route ::/0 2001:db8:6::1
 exit
router static
 0.0.0.0/0 next-hop 203.0.113.254
 exit
system
 management
  vrf mgmt
  exit
 exit
```

* `vrf mgmt table 100` cria a VRF do Linux `mgmt` na tabela 100.
* `interface enp1s0` com `vrf 100` põe a placa de gerência nela.
* O bloco `vrf mgmt` traz as rotas da gerência: as duas defaults (IPv4 e IPv6) e qualquer outra rede de gerência.
* `router static` é só a tabela principal: aqui, a default dos assinantes. Rota estática de uma VRF vai no bloco `vrf <nome>` dela, fechado com `exit` ou `exit-vrf`.
* `system` > `management` > `vrf mgmt` diz à caixa que os serviços dela moram na VRF `mgmt`.


:::warning
**Faça com** `commit confirmed 10` e confirme com `commit` depois de entrar de novo pelo endereço de gerência, por IPv4 e por IPv6. Se a sessão cair, ninguém confirma e o rollback desfaz tudo: a VRF, as regras e os ajustes do kernel. A caixa volta a responder pela tabela principal.

:::

# Por onde vai cada serviço

| O quê | Por onde vai |
|-------|--------------|
| SSH, API, SNMP e o prisma-web entrando, IPv4 e IPv6 | Pela VRF de gerência; a resposta segue a conexão |
| DNS, NTP, download do `system upgrade`, traps, `system logging`, export do container de log | Pelas rotas da gerência, a menos que a tabela principal tenha uma rota específica para o destino |
| IPFIX por UDP gerado pelo dataplane | Pela tabela principal: o VPP manda por conta própria. Coletor atrás da gerência precisa de rota específica na principal, ou do export por TCP |

# O que `system` > `management` > `vrf` faz

**Sem ele**, a placa fica na VRF e a caixa **não** responde por ela: os serviços escutam na tabela principal, e o snmpd e o sshd que escutam no endereço de gerência nem sobem.

**Com ele**, a caixa:

* liga `tcp_l3mdev_accept`/`udp_l3mdev_accept`, `ip_nonlocal_bind` (IPv4 e IPv6) e `keep_addr_on_down` do IPv6;
* põe duas regras por família para o tráfego dela mesma;
* faz isso no commit e em todo boot, antes de o snmpd, o sshd e a API subirem.

Outros pontos:

* `show system management` mostra o que está configurado e o que está valendo no host.
* `no vrf` dentro de `management` volta tudo para a tabela principal.
* `commit check` recusa uma VRF que a configuração não cria, ou sem nenhuma interface dentro.

## SSH só na gerência

Para o SSH responder só na gerência, IPv4 e IPv6, liste os dois endereços dela em `ssh listen-address` (desde a 0.152.5), como no `snmp` e no `api`: `ssh listen-address 192.0.2.10 2001:db8:6::10`.

Com a gerência na VRF, o `commit` aceita esses endereços mesmo estando na VRF, porque o `ip_nonlocal_bind` deixa o sshd escutar neles. Sem o `vrf` em `management`, recusa.

# Placa de gerência que o dataplane não tem

A partir da 0.155.19. Numa máquina virtual, a placa de gerência costuma ser uma virtio que o Linux guarda ao lado das placas que o dataplane pega, como a `enp1s0` com o endereço que o instalador pôs em `/etc/network/interfaces.d/prisma-routing`.

* Ela entra na VRF do mesmo jeito, com `interface enp1s0` e `vrf 100`.
* A caixa move só o lado Linux, leva junto os endereços e a rota default do instalador, e põe essa default na tabela da VRF como o caminho de volta.
* Um `commit confirmed` que expira a tira de novo, com a default de volta na tabela principal, e o SSH volta a responder por ela.
* Numa placa dessas, o bloco aceita só `vrf`. Endereços, MTU, descrição e protocolos de roteamento ficam no Linux, e o `commit check` os recusa.
* O `commit check` também recusa um nome que nem o dataplane nem o Linux têm, e uma `vrf` cuja tabela nenhum `vrf <nome> table <n>` cria.
* Pelo mesmo caminho, uma interface do Linux posta numa VRF à mão passa a fazer parte da configuração: um `rollback` para uma revisão sem ela a tira da VRF.

# Versões antigas

| Até | O que acontecia | Desde |
|-----|-----------------|-------|
| 0\.152.5 | Logo depois de a placa entrar na VRF, o endereço IPv6 dela podia ficar sem resposta por mais de 20 segundos, às vezes até a caixa falar primeiro com o gateway: o dataplane descartava as solicitações de vizinho que chegavam por multicast para uma interface movida de tabela | 0\.152.6: responde já à primeira, nessa VRF e em qualquer outra |
| 0\.152.6 | Numa caixa ocupada, tirar a VRF (um `commit confirmed` que expirou, por exemplo) e pô-la de volta podia deixar a default IPv6 da VRF fora do Linux até o FRR reiniciar: o zebra ficava com a rota conectada da placa inativa | 0\.152.7: ver abaixo |
| 0\.155.18 | O commit com a placa de gerência que o dataplane não tem passava no `commit check` e falhava ao aplicar (`the dataplane does not have it`). Com a gerência na tabela principal, a default do instalador ganhava da do `router static`, e o dataplane ficava sem default para os assinantes | 0\.155.19 |

Desde a 0.152.7, a caixa troca a placa de VRF sem endereço nenhum nela, espera o zebra (a parte do FRR que cuida das rotas) acompanhar antes de devolver os endereços, e só remove uma VRF depois de o zebra soltá-la. Vale para a gerência e para a VRF de qualquer cliente. Se o zebra demorar mais de 10 segundos, o commit segue e avisa, e o `show log` guarda o que ele ainda tinha.

# Como saber se deu certo

* Entre de novo pelo endereço de gerência, por IPv4 e por IPv6, antes de confirmar o `commit confirmed`.
* `show system management` mostra o que está configurado e o que está valendo no host.

# Ver também

* [Gerência numa VRF própria](/s/wiki/doc/gerencia-numa-vrf-propria-J762fuX62R) — o passo a passo
* [Interface: VRF](/s/wiki/doc/interface-vrf-esAlSj8Pt9) — a VRF numa interface e a VRF do Linux
* [Interface: sub-interfaces, VRF, túneis, bundles e loopbacks](/s/wiki/doc/interface-sub-interfaces-vrf-tuneis-bundles-e-loopbacks-gu8S8z2jVH) — a visão geral destes assuntos
