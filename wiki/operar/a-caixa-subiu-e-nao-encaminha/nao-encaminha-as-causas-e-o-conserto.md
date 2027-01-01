# Não encaminha: as causas e o conserto

Esta página lista as causas conhecidas de uma caixa que não encaminha, com o conserto de cada uma.

# Resumo

| Sintoma | Causa | O que fazer |
|---------|-------|-------------|
| primeiro boot, ou `requested and NOT in effect:` com regra de hugepages | falta a reserva de hugepages | reinicie; em VM, confira a memória |
| porta em `error`, autoteste com `its driver refused to start:` | o driver recusou a porta, normalmente por MTU | baixe o `mtu` daquela interface |
| `[FAIL] the dataplane has no interface, and one is named` | a placa foi entregue e não tomada | veja o driver na linha seguinte |
| placa ixgbe some de `show hardware` | o kernel recusou o módulo SFP+ | `unsupported-sfp allow` e reinicie |
| o nome configurado não recebeu placa | nome errado | confira em `show hardware` e nomeie de novo |
| linhas da configuração esperando | uma placa salva não estava lá no boot | `show configuration pending` |

# Hugepages

O dataplane precisa de memória reservada em páginas grandes: de 1 GB quando a CPU oferece esse tamanho, de 2 MB quando não oferece. Este é o caso de muitas máquinas virtuais com o modelo de CPU padrão do hipervisor. O ajuste escolhe o tamanho sozinho e grava a reserva para o próximo boot.

* No primeiro boot a reserva ainda não existe: reinicie.
* Se o autoteste diz `requested and NOT in effect:` com uma regra de hugepages, o kernel não fez a reserva pedida. A linha de baixo diz o que fazer.
* Em máquina virtual, confira a memória dada à máquina: 8 GB é o piso a usar. Uma máquina de 6 GB não subiu o dataplane.
* Se o arquivo do motivo termina em `rte_eal_init failed: Cannot allocate memory (12)` ou em `Invalid argument (22)` numa caixa de páginas de 2 MB, é o defeito corrigido nas versões 0.119 e 0.120: leve a caixa para uma versão atual.

# Uma placa que o driver recusou

A porta aparece em `show interface` em estado `error`, e o autoteste diz `the dataplane holds interface(s) its driver refused to start:`. Tudo o mais (driver, par com o Linux, endereço) parece certo, e a porta não passa pacote.

* A causa conhecida é **MTU** (o tamanho máximo de pacote). A caixa inicia cada porta no menor MTU máximo entre as placas que tomou. Uma porta em `error` depois de um `mtu` configurado é um valor que a placa não carrega. Baixe o `mtu` daquela interface.
* O motivo do driver fica no journal do dataplane; `show interface` e o autoteste indicam onde.

# Uma placa entregue e não tomada

O autoteste diz `[FAIL] the dataplane has no interface, and one is named`, e a linha seguinte diz a situação:

| A linha seguinte diz | O que significa |
|----------------------|-----------------|
| que ela está num driver que o DPDK usa | a entrega foi feita; o motivo está no journal do dataplane |
| que ela está num driver do kernel | o DPDK não consegue tomar a placa por ele |
| que nenhum driver está preso a ela | a placa ficou sem dono |
| que nenhum driver que o DPDK usa está carregado | nem `vfio-pci`, nem `uio_pci_generic`, nem `igb_uio` |

Numa caixa que toma várias placas, uma placa que não pôde ser entregue fica de fora, e o dataplane sobe com as outras.

# Uma placa ixgbe que o kernel recusou pelo módulo SFP+

A placa não aparece em `show hardware`, e o journal do boot (`journalctl -b | grep ixgbe`) diz `unsupported SFP+ or QSFP module type was detected`. O driver recusou o módulo, não a placa.

Ligue `unsupported-sfp allow` em `system` > `hardware` e reinicie a caixa. Veja [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m).

# A placa nomeada não existe

Se `show interface` diz que o nome configurado não recebeu placa, confira o nome em `show hardware` e [nomeie de novo](/s/wiki/doc/nao-encaminha-nomear-a-placa-e-reiniciar-o-dataplane-ESuABWlPSE).

# Uma placa que a configuração salva usa não estava lá no boot

A caixa não recusa a configuração inteira por isso. Ela aplica todo o resto, deixa de fora o que depende daquela placa (o bloco dela, as sub-interfaces, o que a nomeia no roteamento) e diz isso no console.

* `show configuration pending` mostra o que está esperando.
* Enquanto houver pendência, `save` é recusado, para o arquivo não perder essas linhas.
* Quando a placa aparece, a caixa aplica o que faltava sozinha.
* `clear configuration pending` é você desistindo dela.

# Próximo passo

[Não encaminha: nomear a placa e reiniciar o dataplane](/s/wiki/doc/nao-encaminha-nomear-a-placa-e-reiniciar-o-dataplane-ESuABWlPSE)
