# Inventário e sensores

Esta página mostra como o chassi, as portas com gaiola e os módulos ópticos aparecem na ENTITY-MIB e na ENTITY-SENSOR-MIB, e como ler os sensores.


:::info
**Em poucas palavras:** cada porta com gaiola, o módulo dentro dela e o diagnóstico do módulo (DDM) aparecem como entidades e sensores. O índice vem do ifIndex da porta e não muda com reboot. A potência óptica sai em watts, como manda a RFC; em dBm, use a MIB do Prisma.

:::

# O que é servido

A caixa serve a **ENTITY-MIB** (RFC 6933, `.1.3.6.1.2.1.47`) e a **ENTITY-SENSOR-MIB** (RFC 3433, `.1.3.6.1.2.1.99`), que toda NMS lê sem template: o chassi, cada porta que tem gaiola, o módulo dentro dela e o **diagnóstico (DDM)** do módulo como sensores. O DDM é a leitura que o próprio módulo faz de temperatura, tensão e potência de luz.

São as mesmas leituras de `prTransceiver` e de `show interface transceiver`, decodificadas pelo mesmo código.

# O índice de cada entidade

O índice (`entPhysicalIndex`) sai do **ifIndex da porta na IF-MIB**, que não muda com reboot nem com placa nova. Então o histórico de um sensor na NMS também não se perde.

| O quê | `entPhysicalIndex` |
|-------|------------------|
| o chassi | 1                |
| a porta | ifIndex × 1000   |
| o módulo na porta | ifIndex × 1000 + 1 |
| temperatura e tensão do módulo | \+ 2 e + 3       |
| bias, TX e RX da faixa *n* | \+ 10*n* + 1, + 2 e + 3 |

Exemplo, numa porta de ifIndex 1: porta 1000, módulo 1001, temperatura 1002, tensão 1003, bias 1011, TX 1012 e RX 1013.

O módulo traz fabricante, modelo (*part number*), número de série, revisão e data de fabricação (`entPhysicalMfgName`, `entPhysicalModelName`, `entPhysicalSerialNum`, `entPhysicalHardwareRev`, `entPhysicalMfgDate`). `entAliasMappingIdentifier` liga cada porta ao seu ifIndex.

# As unidades dos sensores

Os sensores usam as unidades da RFC:

| Sensor | Unidade |
|--------|---------|
| temperatura | centésimos de grau |
| tensão | décimos de milivolt |
| bias   | microampères |
| **potência óptica** | **watts**, em décimos de microwatt (a resolução do próprio módulo) |

A RFC 3433 não tem dBm (o `dBm` que algumas NMS conhecem é de uma MIB da Cisco). Em dBm, a potência continua em `prXcvrLaneRxPower` e `prXcvrLaneTxPower`.

## Os limites do módulo

Os **limites do próprio módulo** ficam na MIB do Prisma, em `prSensorThresholdTable` (`.1.21`), com o mesmo índice e a mesma unidade do sensor. `prSensorLevel` diz onde a leitura está em relação a eles.

A RFC 3433 não tem limites: ela manda a NMS gravar os seus. Esta caixa é somente leitura, e os limites são os gravados no módulo.

# O que aparece e o que não aparece

* **Uma placa que não lê módulo não aparece** (virtio, uma TAP): não há gaiola para mostrar.
* Uma gaiola vazia aparece como porta sem módulo.
* Um módulo sem DDM, ou de cobre, aparece sem sensores.
* Quando um módulo entra, sai ou é trocado (outro número de série na mesma gaiola), `entLastChangeTime` muda e a caixa envia o aviso `entConfigChange` da própria ENTITY-MIB.

# Ver também

* [As MIBs padrão que a caixa serve](/s/wiki/doc/as-mibs-padrao-que-a-caixa-serve-LiyNrMmdDb) — a visão geral
* [A MIB do Prisma: o CGNAT, os registros e a caixa](/s/wiki/doc/a-mib-do-prisma-o-cgnat-os-registros-e-a-caixa-Jo8rHSdRER) — `prTransceiver`, em dBm
