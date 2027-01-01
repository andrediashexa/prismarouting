# Zabbix e o que o agente não serve

Esta página mostra como colocar a caixa no Zabbix com o template pronto, e lista o que o agente SNMP não serve. Faz parte de [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb).


:::info
**Em poucas palavras:** `show snmp zabbix-template` gera o template para o Zabbix 7.0, já com o número da MIB do Prisma preenchido. Importe, vincule ao host e os alarmes vêm prontos. Nada por assinante ou por sessão é servido.

:::

# O template pronto

A partir da versão 0.146.0, a caixa entrega um **template para o Zabbix 7.0**. Ele monitora:

* as portas do dataplane, os totais, os pools e os workers do CGNAT, os registros de conexão;
* VRRP, LACP, BGP, OSPF, OSPFv3, IS-IS e o tamanho da FIB;
* CPU, memória e discos;
* o estado da própria caixa: tuning, self-test, commits e trilha (a partir da 0.147.1);
* os módulos ópticos das portas (a partir da 0.151.15);
* o PPPoE e os seus servidores RADIUS (a partir da 0.155.3);
* os avisos que a caixa envia.

## Importar


1. Gere o template na própria caixa:

   ```
   show snmp zabbix-template
   ```
2. Salve a saída como `prisma-routing-zabbix.json`. O arquivo é JSON, que o Zabbix importa do mesmo jeito que YAML.
3. No Zabbix, importe em *Coleta de dados* > *Templates* > *Importar*.
4. No host, crie uma interface SNMP v2c com uma `snmp community` da caixa, ou v3 com um `snmp user`. SNMPv1 é recusado pela caixa.
5. Vincule o template **Prisma Routing by SNMP**.

Os alarmes que vêm prontos e as macros que ajustam os limites estão em [Os alarmes do template de Zabbix](/s/wiki/doc/os-alarmes-do-template-de-zabbix-X1zzMbwvBg).

## Três escolhas do template

* **Sem alarme de CPU.** Os núcleos dos workers do dataplane ficam em 100% o tempo todo, por projeto. A carga de cada núcleo é coletada, mas não gera alarme.
* **Um alarme por evento.** O VRRP e os pools geram alarme pela MIB do Prisma, que dá o nome da interface e do pool. As mesmas informações na VRRPV3-MIB e na NATV2-MIB são só coletadas, e o mesmo vale para os sensores da ENTITY-SENSOR-MIB: os alarmes ópticos são os de `prTransceiver`. Da ENTITY-MIB vem só um aviso informativo, de módulo trocado. O BGP gera alarme pela BGP4-MIB para vizinhos IPv4 e pela BGP4V2-MIB só para os IPv6.
* **Porta desligada pelo operador não é porta caída.** O alarme de porta fora só dispara com a porta administrativamente ligada.

## Receber os avisos no Zabbix

Aponte a caixa para um servidor ou proxy com o receptor de traps do Zabbix:

```
snmp trap-host <endereço> community <comunidade>
```

Cada aviso da [lista de avisos](/s/wiki/doc/avisos-a-caixa-conta-quando-algo-muda-KqLHqdUrjW) cai no seu próprio item, e o que não for reconhecido cai em um item de sobra.

A partir da 0.152.3, um `bfdSessDown` também abre um alarme, que fecha `{$PRISMA.BFD.TRAP.HOLD}` (10 minutos) depois do último `bfdSessDown`, ou à mão. Ele **não** fecha com o `bfdSessUp`: o Zabbix não sabe de qual sessão é cada aviso, e a volta de uma sessão fecharia a queda de outra. Se a sessão voltou, o item do `bfdSessUp` e o `show bfd peers` da caixa dizem.

## O que foi testado

O template foi importado no Zabbix 7.0 e testado contra uma caixa de laboratório: as descobertas acharam as portas, os pools, os workers, o VRRP e os bundles, os itens receberam valores, e os avisos `linkDown`, `linkUp` e `vrrpStateChange` chegaram cada um no seu item.

O SNMPv3 e as tabelas de roteamento não foram testados contra um Zabbix de verdade. As tabelas de roteamento são conferidas contra os daemons pelos testes do produto.

# O que não é servido

| O quê | Por quê | Onde ver em vez disso |
|-------|---------|-----------------------|
| **Nada por assinante nem por sessão** | significaria percorrer a tabela de sessões a cada consulta | `show cgnat subscriber`, `show cgnat top` |
| **Ventoinhas, fontes e as temperaturas da placa-mãe** | precisam dos sensores do próprio chassi (IPMI ou `/sys/class/hwmon`), e a única caixa de teste com hardware é uma VM, que não tem nenhum deles: nada pôde ser lido. Ficam para quando houver uma caixa física para medir | —                     |
| **As placas de rede como entidades** (modelo, firmware, número de série) | o número de série da placa só é legível pelo root, e o agente SNMP não roda como root | a descrição da porta traz o endereço PCI |
| **Se o par de HA concorda com esta caixa** sobre o mapeamento, os forwards e o resultado do self-test | —       | `show cgnat ha` e `show cgnat forward` na VTY; o self-test fala no console a cada boot |


:::info
O SNMPv3 é configurado e o usuário é criado com acesso somente leitura, mas uma consulta autenticada por v3 **não** é verificada de ponta a ponta pelos testes do produto. Confira a sua com o `snmpget` de [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb) antes de depender dela.

:::

# Como saber se deu certo

No Zabbix, as descobertas do host acham as portas, os pools e os workers, e os itens começam a receber valores. Derrubar e religar uma porta de teste faz `linkDown` e `linkUp` chegarem cada um no seu item.

# Ver também

* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb) — a página que reúne este assunto
