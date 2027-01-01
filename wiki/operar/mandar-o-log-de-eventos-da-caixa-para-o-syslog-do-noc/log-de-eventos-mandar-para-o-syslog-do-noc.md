# Log de eventos: mandar para o syslog do NOC

Esta página configura os destinos syslog do registro de eventos, ajuda a escolher entre UDP e TCP e mostra como conferir que os eventos estão chegando.


:::info
**Em poucas palavras:** `host <endereço> protocol tcp` em `system` > `logging`, `commit`, `save`. Vale na hora, sem reiniciar nada. Confira com `show system logging`.

:::

# 1. Configure os destinos

Você precisa de uma conta com `role administrator`. Em modo de configuração:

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

A forma completa é `host <endereço> [port <n>] [protocol udp|tcp] [severity <nível>] [source-address <endereço>] [vrf <nome>]`:

| Opção | Se nada for dito | O que faz por você |
|-------|------------------|--------------------|
| `<endereço>` | —                | o coletor, IPv4 ou IPv6. **Endereço, nunca nome**: a caixa cujo DNS caiu é justamente a que mais precisa mandar os eventos |
| `protocol udp\|tcp` | `udp`            | UDP: um datagrama por evento. TCP: um fluxo com enquadramento por contagem de octetos (RFC 6587), e nada se perde enquanto o coletor está fora |
| `port <n>` | 514 em UDP, 601 em TCP | a porta do coletor |
| `severity error\|warning\|notice\|info` | `info` (tudo)    | o nível mínimo mandado: aquele e os mais graves |
| `source-address <endereço>` | o que a rota escolher | o endereço de origem que o coletor vê; da mesma família do coletor |
| `vrf <nome>` | as rotas do Linux da caixa | a VRF por onde o evento sai; tem de ser um `vrf <nome> table <n>` da configuração, senão o `commit check` recusa |

* São até quatro destinos, um por endereço.
* Um segundo `host` para o mesmo endereço substitui o primeiro.
* `no host <endereço>` para de mandar para ele.
* `show this`, dentro de `logging`, mostra o que está configurado.

**Vale no** `**commit**`**, sem reiniciar nada.** O commit diz quantos destinos ficaram (`logging: 2 remote syslog destination(s)`), o registro ganha um evento `settings`, e o vigia passa a mandar em até um segundo. Rode `save` para a configuração sobreviver ao boot.


:::info
**Um destino novo começa do agora.** O que já estava no registro antes do commit não é mandado; para o passado, use `show log`. Daí em diante, cada destino guarda até onde já recebeu.

:::

# 2. Escolha UDP ou TCP

Quem manda é o próprio vigia de eventos, e a fila dele é o próprio registro. Cada destino guarda a sua posição, que só avança depois de um envio que deu certo. Essa posição sobrevive a um reinício do vigia e a um reboot.

|     | TCP | UDP |
|-----|-----|-----|
| Coletor fora do ar | a caixa tenta de novo a cada 30 s e, quando ele volta, manda o que esperou, na ordem | a caixa só percebe a falha se o sistema disser (porta inalcançável respondida, rota que não existe) |
| O que se perde | nada, enquanto o registro cobrir o tempo fora (cerca de 3000 eventos). Um coletor fora por mais tempo perde o que já saiu do registro | um coletor que simplesmente some não é percebido, e o que foi mandado nesse tempo se perde |
| Repetição | uma conexão que cai no meio de um envio pode fazer o coletor ver um evento repetido, nunca um buraco | —   |

Para o NOC que precisa da linha do tempo inteira, use TCP.


:::info
**Com PPPoE, a cabeça da trilha de sessões sai por aqui, em nível** `**info**`**.** É a cópia fora da caixa com que `show pppoe history verify` compara a trilha. Um destino com `severity notice` ou mais grave não a recebe: deixe pelo menos um coletor em `info`.

:::

# 3. Gerência numa VRF: por onde o evento sai

Uma **VRF** é uma tabela de rotas separada dentro da mesma caixa.

* **Destino sem** `**vrf**`**:** sai pelas rotas do Linux da caixa. Com a gerência numa VRF própria (`system` > `management` > `vrf <nome>`), o que a própria caixa origina, incluindo estes eventos, sai pelas rotas da gerência, **a não ser** que a tabela principal tenha uma rota específica para o coletor.
* **Destino com** `**vrf <nome>**`**:** sai sempre por aquela VRF, tenha a tabela principal a rota que tiver.

```
configure
 system
  logging
   host 2001:db8:100::10 protocol tcp source-address 2001:db8:100::2 vrf mgmt
   exit
  exit
 commit
```

Use `vrf` quando quiser que o caminho não dependa do que a tabela principal aprender. Use `source-address` quando o coletor ou o firewall dele filtram pela origem. A gerência em VRF está em [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) e em [Gerência numa VRF própria](/s/wiki/doc/gerencia-numa-vrf-propria-J762fuX62R).

# Como saber se deu certo


1. **Veja se a caixa está entregando.** Qualquer conta pode rodar:

   ```
   prisma> show system logging
   ```

   Sai uma linha por destino, com o endereço, a porta, o protocolo e o nível mínimo. Embaixo vem o que o vigia disse dele:

   ```
   192.0.2.10:514 udp  info and above
     sending
     sent 12 event(s) since the watcher started, the last at 2026-10-07 14:02:11
   [2001:db8:100::10]:601 tcp  warning and above  from 2001:db8:100::2  vrf mgmt
     ready
     sent 0 event(s) since the watcher started
   ```
2. **Provoque um evento.** Abra uma sessão SSH nova na caixa: em até 10 s o registro ganha um `login` em nível `notice`. Para um destino com `severity warning`, uma tentativa com a senha errada gera um `login` em nível `warning`. Na caixa:

   ```
   prisma> show log kind login last 5
   ```
3. **Veja os dois lados.** No coletor deve chegar a mesma linha, com APP-NAME `prisma-routing` e MSGID `LOGIN`. Na caixa, `show system logging` passa a `sending` e o contador sobe.

| O que aparece em `show system logging` | O que quer dizer | O que fazer |
|--------------------------------------|------------------|-------------|
| `ready`                              | o destino foi lido e ainda não houve evento do nível dele para mandar | provoque um evento do nível dele (passo 2) |
| `sending`                            | o último envio deu certo | nada        |
| `not reached: <reason>; tried again every 30 s` | o coletor não foi alcançado, com o motivo que o sistema deu (`connection refused`, por exemplo); em TCP, nada que esperava se perdeu | confira o coletor, a porta e a rota até ele |
| `not forwarding yet: the watcher (prisma-routing-events-watch) has not said` | o vigia ainda não passou desde o commit, ou está parado há mais de um minuto | espere alguns segundos; se não mudar, o vigia está parado |
| `no remote syslog destination: the record stays on the box ('show log')` | nada configurado em `system` > `logging` | configure um `host` (passo 1 da configuração) |


:::success
`sending` no `show system logging`, o mesmo evento no `show log` e no coletor: o registro de eventos da caixa está saindo para o NOC.

:::

# Próximo passo

[Log de eventos: o que chega ao coletor](/s/wiki/doc/log-de-eventos-o-que-chega-ao-coletor-bUZnfRtEYf)
