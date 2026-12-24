# Zabbix e o que o agente não serve

O template pronto para o Zabbix, e o que o agente não serve. Esta página faz parte de [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb).

## Zabbix: o template pronto

A partir da versão 0.146.0 a caixa entrega um **template para o Zabbix 7.0** que monitora tudo o que está nesta página: as portas do dataplane, os totais, os pools e os workers do CGNAT, os registros de conexão, o VRRP, o LACP, o BGP, o OSPF, o OSPFv3, o IS-IS, o tamanho da FIB, a CPU, a memória e os discos, o estado da própria caixa (tuning, self-test, commits e trilha, a partir da 0.147.1), os módulos ópticos das portas (a partir da 0.151.15), o PPPoE e os seus servidores RADIUS (a partir da 0.155.3), e os avisos que a caixa envia. Ele sai da própria caixa, já com o número da MIB do Prisma preenchido:

```
show snmp zabbix-template
```

Salve a saída como `prisma-routing-zabbix.json` e importe no Zabbix, em *Coleta de dados* > *Templates* > *Importar*. O arquivo é JSON, que o Zabbix importa do mesmo jeito que YAML. No host, crie uma interface SNMP v2c com uma `snmp community` da caixa, ou v3 com um `snmp user`, e vincule o template **Prisma Routing by SNMP**. SNMPv1 é recusado pela caixa.

Os alarmes já vêm prontos: porta administrativamente ligada e operacionalmente fora, porta acima de 90% da velocidade ou com erros, pool acima de 80% e de 95% dos blocos, assinantes perto de esgotar as portas, portas recusadas, memória do CGNAT acabando, vizinho BGP fora de *established*, vizinho OSPF que não chega a *full*, adjacência IS-IS fora de *up*, troca de estado do VRRP, bundle LACP com menos membros ativos que configurados, a FIB perdendo metade das rotas em uma hora, registros de conexão perdidos ou transporte desconectado, dataplane rodando a versão antiga depois de uma atualização, o dataplane reiniciado sem a caixa e a caixa sem responder SNMP. E o estado da própria caixa: self-test do boot que falhou, caixa saudável sem nada para encaminhar, `commit confirmed` esperando confirmação ou revertido, mudanças sem `save` há uma hora, trilha de configuração que não confere, menos hugepages que o pedido, tuning esperando reboot, caixa reiniciada e accounting RADIUS recusado. Os limites são macros do template, que você ajusta no host: `{$IF.UTIL.MAX}`, `{$PRISMA.POOL.UTIL.WARN}`, `{$PRISMA.POOL.UTIL.CRIT}`, `{$PRISMA.SESSIONS.FIT.WARN}` e as demais. Para uma porta que pode ficar fora sem alarme, use `{$IFCONTROL:"<nome da porta>"}` = 0.

Os módulos ópticos (0.151.15) têm os seus: potência de RX abaixo do aviso baixo ou acima do aviso alto **do próprio módulo**, temperatura alta, e qualquer leitura além de um limite de alarme. `{$PRISMA.XCVR.RX.MIN}` e `{$PRISMA.XCVR.RX.MAX}` (dBm) e `{$PRISMA.XCVR.TEMP.MAX}` (°C) disparam ao lado dos limites do módulo — para vigiar um nível que o módulo não vigia —, e `{$PRISMA.XCVR.CONTROL:"<porta>"}` = 0 silencia uma porta (uma faixa de QSFP é `"<porta> lane <n>"`).

O PPPoE (0.155.3) tem os seus: plano de controle configurado e parado, plano de controle reiniciado sozinho, as sessões no ar caindo abaixo de `{$PRISMA.PPPOE.DROP.PCT}` (50%) do máximo da última hora — só acima de `{$PRISMA.PPPOE.MIN}` (10) sessões —, servidor RADIUS marcado como fora, servidor RADIUS sem responder Access-Request por cinco minutos, e pedidos de CoA ou Disconnect respondidos com nada.

O shaper do PPPoE tem os seus: pacotes descartados por falta de buffers da caixa (`prBngShaperDroppedBoxBuffers`) acima de `{$PRISMA.SHAPER.BOX.DROPS.MAX}` (0) por segundo durante cinco minutos, alarme alto; e as filas ocupando mais de `{$PRISMA.SHAPER.BUFFERS.WARN}` (80%) dos buffers que podem ocupar durante cinco minutos, aviso. O template também coleta o que aplica cada sentido, as sessões com shaper, as filas e os pacotes que passaram, esperaram e foram descartados por segundo.

Três escolhas do template:

* **Sem alarme de CPU.** Os núcleos dos workers do dataplane ficam em 100% o tempo todo, por projeto. A carga de cada núcleo é coletada, mas não gera alarme.
* **Um alarme por evento.** O VRRP e os pools geram alarme pela MIB do Prisma, que dá o nome da interface e do pool. As mesmas informações na VRRPV3-MIB e na NATV2-MIB são só coletadas, e o mesmo vale para os sensores da ENTITY-SENSOR-MIB: os alarmes ópticos são os de `prTransceiver`. Da ENTITY-MIB vem só um aviso informativo, de módulo trocado. O BGP gera alarme pela BGP4-MIB para vizinhos IPv4 e pela BGP4V2-MIB só para os IPv6.
* **Porta desligada pelo operador não é porta caída.** O alarme de porta fora só dispara com a porta administrativamente ligada.

Para receber os **avisos** no Zabbix, aponte a caixa para um servidor ou proxy com o receptor de traps do Zabbix: `snmp trap-host <endereço> community <comunidade>`. Cada aviso da tabela da seção seguinte cai no seu próprio item, e o que não for reconhecido cai em um item de sobra. A partir da 0.152.3, um `bfdSessDown` também abre um alarme, que fecha `{$PRISMA.BFD.TRAP.HOLD}` (10 minutos) depois do último `bfdSessDown` ou à mão. Ele não fecha com o `bfdSessUp`: o Zabbix não sabe de qual sessão é cada aviso, e a volta de uma sessão fecharia a queda de outra. Se a sessão voltou, o item do `bfdSessUp` e o `show bfd peers` da caixa dizem.

O template foi importado no Zabbix 7.0 e testado contra uma caixa de laboratório: as descobertas acharam as portas, os pools, os workers, o VRRP e os bundles, os itens receberam valores, e os avisos `linkDown`, `linkUp` e `vrrpStateChange` chegaram cada um no seu item. O SNMPv3 e as tabelas de roteamento não foram testados contra um Zabbix de verdade. As tabelas de roteamento são conferidas contra os daemons pelos testes do produto.

## O que não é servido

* **Nada por assinante nem por sessão.** Isso significaria percorrer a tabela de sessões a cada consulta.
* **Ventoinhas, fontes e as temperaturas da placa-mãe.** Precisam dos sensores do próprio chassi (IPMI ou `/sys/class/hwmon`), e a única caixa de teste com hardware é uma VM, que não tem nenhum deles: nada pôde ser lido. Ficam para quando houver uma caixa física para medir.
* **As placas de rede como entidades** (modelo, firmware, número de série): o número de série da placa só é legível pelo root, e o agente SNMP não roda como root. A descrição da porta traz o endereço PCI.
* **Se o par de HA concorda com esta caixa** sobre o mapeamento, os forwards e o resultado do self-test: a VTY mostra, em `show cgnat ha` e `show cgnat forward`, e o self-test fala no console a cada boot.


:::info
O SNMPv3 é configurado e o usuário é criado com acesso somente leitura, mas uma consulta autenticada por v3 **não** é verificada de ponta a ponta pelos testes do produto. Confira a sua com o `snmpget` do fim desta página antes de depender dela.

:::

# Ver também

* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb) — a página que reúne este assunto
