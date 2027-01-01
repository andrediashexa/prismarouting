# Os módulos ópticos: prTransceiver

Esta página descreve `prTransceiver`, a parte da MIB do Prisma com o módulo óptico de cada porta, em dBm, a mesma unidade que o switch do outro lado mostra.


:::info
**Em poucas palavras:** desde a 0.151.15. Uma tabela por módulo e uma por faixa óptica, indexadas pelo ifIndex da porta. Sem luz aparece como `-4000` (-40,00 dBm). Até a 0.155.2, o GET destas tabelas não respondia; atualize para a 0.155.3 ou mais nova.

:::

# O que é servido

`prTransceiver` traz o módulo de cada porta, o que `show interface transceiver` mostra, decodificado pelo mesmo código. São duas tabelas, sob o **ifIndex da porta na IF-MIB**:

* uma por módulo;
* uma por faixa óptica (uma num SFP, quatro num QSFP).

| Objeto | O que traz |
|--------|------------|
| `prXcvrStatus` | `ddm` (módulo com diagnóstico), `noDdm`, `copper`, `absent` (gaiola vazia) ou `unreadable` (o driver não lê módulo) |
| `prXcvrVendor`, `prXcvrPartNumber`, `prXcvrSerialNumber`, `prXcvrWavelength` | a identidade. Um número de série novo é um módulo trocado |
| `prXcvrTemperature`, `prXcvrVoltage` | em centésimos de grau e em milivolts, com os quatro limites do módulo ao lado |
| `prXcvrState` | o pior nível de qualquer leitura do módulo: `normal`, `warning`, `alarm`, ou `unknown` quando ele não grava limites |
| `prXcvrLaneRxPower`, `prXcvrLaneTxPower` | em centésimos de dBm, com os limites ao lado e o nível de cada uma (`prXcvrLaneRxLevel`). **Sem luz (0 mW) é -4000**, ou -40,00 dBm |
| `prXcvrLaneBias` | a corrente do laser, em microampères |

Um valor que o módulo não dá, e os limites de quem não tem limites, **não aparecem**. Eles não aparecem zerados.

Os mesmos módulos estão também na ENTITY-MIB e na ENTITY-SENSOR-MIB (veja [Inventário e sensores](/s/wiki/doc/inventario-e-sensores-SezLgGhJsx)). Esta tabela fica em dBm, e é nela que estão os alarmes ópticos do template do Zabbix.

# Versões antigas: o GET não respondia


:::warning
Até a versão 0.155.2, um `snmpget` desta tabela e de `prSensorThresholdTable` respondia *No Such Instance*, embora o `snmpwalk` funcionasse. O Zabbix consulta com GET, então os itens ópticos do template ficavam sem valor. A partir da 0.155.3, os dois respondem ao GET; a atualização ajusta o `snmpd.conf` e reinicia o snmpd sozinha.

:::

# Próximo passo

[PPPoE e o shaper: prBng](/s/wiki/doc/pppoe-e-o-shaper-prbng-80jCQYtCNH)
