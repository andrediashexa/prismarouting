# Diagnóstico: erros de CRC numa porta óptica

Esta página mostra como achar a causa de erros de CRC numa porta óptica, comparando a luz que sai de um lado com a que chega no outro.


:::info
**Em poucas palavras:** erro de **CRC** é quadro que chegou corrompido. Numa porta óptica, quase sempre é a camada física: fibra suja, dobrada ou danificada, conector mal encaixado, ou um módulo no fim da vida, deste lado ou do outro.

:::

Este diagnóstico nasceu de um caso real: uma porta do X520 contando 0,58% dos quadros com erro de CRC, e ninguém conseguia ler a potência óptica do lado da caixa para comparar com a do switch.

# Passo a passo


1. **Veja a nota.** `show interface` mostra a nota quando a taxa passa de 0,01% desde que os contadores começaram.
2. **Leia a luz dos dois lados.** `show interface <nome> transceiver` dá a potência de RX (luz recebida) **deste** lado, e a de TX (luz transmitida). No switch do outro lado:
   * Huawei: `display transceiver interface <porta> verbose`
   * Junos: `show interfaces diagnostics optics <porta>`
3. **Compare.** A RX de um lado deve ser a TX do outro menos a perda do enlace (fibra e conectores, alguns dB num enlace curto).
4. **Veja o estado de cada linha.** Ele diz se o próprio módulo considera o valor fora: `low warn` antes de `low alarm`.

| O que você vê | O que quer dizer | O que fazer |
|---------------|------------------|-------------|
| RX muito abaixo da TX do outro lado | perda no caminho | limpe e reencaixe os conectores, troque o cordão |
| RX normal dos dois lados, e o CRC continua | o problema aponta para um dos módulos | confira os módulos dos dois lados |

# A leitura não para o encaminhamento

Não é preciso devolver a placa ao Linux para usar o `ethtool -m`, que era o único caminho antes da 0.151.15 e derrubava o dataplane. O mesmo valor vai pelo SNMP (`prTransceiver`, com itens e gatilhos no template do Zabbix) e pela API (`ListTransceivers`).

# Como saber se deu certo

Depois da limpeza ou da troca, leia de novo a luz dos dois lados (passo 2). A RX de cada lado deve ser a TX do outro menos a perda do enlace, sem `low warn` nem `low alarm`.

# Ver também

* [Diagnóstico: sintomas conhecidos](/s/wiki/doc/diagnostico-sintomas-conhecidos-FDAuq5SfhV)
* [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb)
