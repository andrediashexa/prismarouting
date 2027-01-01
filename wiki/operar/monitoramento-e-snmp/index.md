# Monitoramento e SNMP

Esta página mostra o que a sua NMS enxerga deste CGNAT e como ligar o agente SNMP para que a parte mais útil apareça. É para quem cuida do Zabbix, do LibreNMS ou equivalente.


:::info
**Em poucas palavras:** ligue o agente com `snmp enabled yes`, diga em que endereço ele atende (`snmp listen-address`) e crie uma comunidade v2c ou um usuário v3. O agente é **somente leitura**, responde só em v2c e v3, e fica em silêncio se o dataplane parar, em vez de mostrar números velhos.

:::

Todo provedor já tem uma **NMS** (o sistema de monitoramento de rede, como Zabbix ou LibreNMS), e é lá que alguém de fato olha. Um CGNAT cuja única observabilidade é alguém logado na própria caixa é um CGNAT que ninguém acompanha até o cliente ligar.

# Ligar o agente


1. Configure o agente:

   ```
   configure
    snmp enabled yes
    snmp listen-address 10.0.0.1
    snmp port 161
    snmp enterprise-number 65535
    snmp community <comunidade-somente-leitura>
    snmp-user nms
     auth sha <passphrase>
     priv aes <passphrase>
     exit
    commit
    exit
   save
   ```
2. Confira o que cada linha faz:

| Linha | O que faz por você | Se ficar de fora |
|-------|--------------------|------------------|
| `snmp enabled yes` | liga o agente      | o agente fica desligado, que é o padrão |
| `snmp listen-address` | os endereços em que o agente atende, um ou mais, IPv4 e IPv6, separados por espaço | o agente escuta só em `127.0.0.1`, e nenhuma NMS de fora o alcança |
| `snmp port` | a porta UDP        | `161`            |
| `snmp enterprise-number` | o número sob o qual a MIB do Prisma é servida | vale o número do produto |
| `snmp community` | uma comunidade SNMPv2c, somente leitura | só o v3 consulta |
| `snmp-user` | um usuário SNMPv3, com `auth <sha\|md5>` e `priv <aes\|des>` | só o v2c consulta |

Qualquer uma dessas linhas volta ao padrão com `no` na frente. `no snmp enterprise-number` volta para o número do produto; `no snmp listen-address` volta para `127.0.0.1` (a partir da versão 0.143.2).

O usuário v3 é criado com acesso somente leitura e exige autenticação **e** privacidade: configure as duas linhas, `auth` e `priv`. O `commit` também funciona dentro do bloco `snmp-user`, sem precisar sair dele.


:::info
O `commit` recusa um agente ligado sem nenhuma comunidade e sem nenhum usuário v3: seria um agente que ninguém consegue consultar. Se o agente não subir com a configuração nova, a caixa devolve a anterior e diz isso no `commit`. Detalhes em [O agente SNMP: versões, acesso e segurança](/s/wiki/doc/o-agente-snmp-versoes-acesso-e-seguranca-sOl8kk2nwf).

:::

# As páginas deste assunto

| Página | O que traz |
|--------|------------|
| [O agente SNMP: versões, acesso e segurança](/s/wiki/doc/o-agente-snmp-versoes-acesso-e-seguranca-sOl8kk2nwf) | v1 recusado, quem lê a configuração, somente leitura e o silêncio quando o dataplane para |
| [Avisos: a caixa conta quando algo muda](/s/wiki/doc/avisos-a-caixa-conta-quando-algo-muda-KqLHqdUrjW) | traps e informs, a lista de avisos e o BFD |
| [O que vale colocar em gráfico](/s/wiki/doc/o-que-vale-colocar-em-grafico-9Ms8f2MbUb) | as métricas que antecipam problemas, e o mesmo pela VTY |
| [A MIB do Prisma: o CGNAT, os registros e a caixa](/s/wiki/doc/a-mib-do-prisma-o-cgnat-os-registros-e-a-caixa-Jo8rHSdRER) | os objetos do CGNAT, dos registros de conexão e da caixa |
| [As MIBs padrão que a caixa serve](/s/wiki/doc/as-mibs-padrao-que-a-caixa-serve-LiyNrMmdDb) | a caixa, as portas, BGP, OSPF e IS-IS, NAT, VRRP, LACP, IP-MIB e sensores |
| [Zabbix e o que o agente não serve](/s/wiki/doc/zabbix-e-o-que-o-agente-nao-serve-4iUgt9jGUN) | o template de Zabbix e a lista do que não é servido |

# Como saber se deu certo

Da própria NMS, ou de qualquer máquina que alcance o `listen-address`:

```sh
snmpget -v2c -c <comunidade> <endereço> .1.3.6.1.2.1.123.1.1.1.0
snmpget -v3 -l authPriv -u nms -a SHA -A <passphrase> -x AES -X <passphrase> <endereço> .1.3.6.1.2.1.123.1.1.1.0
```


:::success
O agente respondendo os timeouts da RFC 4008 confirma que ele está de pé. Os contadores da MIB do Prisma, sob `.1.3.6.1.4.1.67033.1`, mostram o CGNAT de onde alguém olha.

:::

## Se o agente não responde

| Sintoma | Causa provável | O que fazer |
|---------|----------------|-------------|
| Nenhuma resposta de fora | `listen-address` ausente (só `127.0.0.1`) ou inalcançável pela NMS | confira se o `listen-address` é um endereço que a NMS alcança |
| Nenhuma resposta, endereço certo | dataplane parado: o silêncio é proposital | confira o dataplane com `show version` |
| Nenhuma resposta com a comunidade certa | consulta em SNMPv1 | use v2c ou v3 |

# Ver também

* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt) — os mesmos números pela VTY
* [Quando o bloco de um assinante enche](/s/wiki/doc/quando-o-bloco-de-um-assinante-enche-kb1sJTtCKx) — o que fazer quando `.4.0` e `.5.0` sobem
* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — a referência dos comandos `snmp`
* [Timeouts e os pisos das RFCs](/s/wiki/doc/timeouts-e-os-pisos-das-rfcs-GvPsvW3hLf) — os valores que a RFC 4008 expõe
* [API de gerência (gRPC) — para quem integra](/s/wiki/doc/api-de-gerencia-grpc-para-quem-integra-TCbE6aUHgs) — leituras tipadas, telemetria e health check para um NMS
