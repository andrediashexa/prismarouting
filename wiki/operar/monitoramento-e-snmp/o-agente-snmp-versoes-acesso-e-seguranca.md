# O agente SNMP: versões, acesso e segurança

Esta página explica como o agente SNMP se comporta: quais versões ele aceita, quem pode ver e mudar a configuração dele, por que ele nunca aceita escrita e o que ele responde quando o dataplane para.


:::info
**Em poucas palavras:** só SNMPv2c e SNMPv3 (desde a 0.144.1). Só leitura, em duas camadas. Senhas nunca aparecem no `show running-config`. Com o dataplane parado, o agente responde nada, de propósito.

:::

# Como a caixa confere o agente

O agente é conferido pelo **efeito**: o arquivo é escrito, o serviço reinicia, e se ele não subir com a configuração nova a caixa devolve a anterior e diz isso no `commit`.

No **boot** é diferente. O agente que não sobe (um `listen-address` que só existe depois que as interfaces sobem, por exemplo) vira um aviso, o resto da configuração é aplicado e o SNMP é tentado de novo com as interfaces de pé. Uma caixa não deixa de subir por causa do SNMP.

# Só v2c e v3

A partir da versão 0.144.1, a caixa responde **só em SNMPv2c e SNMPv3**. Uma consulta em SNMPv1, mesmo com a comunidade certa, fica sem resposta. O v1 não carrega contadores de 64 bits, então as portas do dataplane e os contadores da MIB do Prisma nem apareceriam para ele.

# Quem lê a configuração do SNMP

A configuração do SNMP carrega as comunidades, então só o **root** a lê.

A partir da versão 0.147.4, uma sessão que não consegue lê-la (um administrador que não é root, por exemplo) avisa embaixo do `show running-config` que as linhas `snmp` são as da última configuração salva, e não as da caixa. Essa sessão não altera o SNMP e só grava um `save` com o SNMP da configuração salva, nunca desligado.


:::warning
Antes da 0.147.4, um `save` feito na VTY desligava o SNMP no boot seguinte e apagava a comunidade.

:::

A comunidade e as frases secretas do v3 são senhas que trafegam na rede, e são tratadas como tal: `show running-config` mostra `<set, not shown>` no lugar delas.

# Somente leitura, duas vezes


1. O arquivo de configuração do agente que a caixa gera contém só `rocommunity` e `rouser`, e **nunca** `rwcommunity`.
2. Além disso, o próprio agente responde a todo SET com `not-writable`.

Configuração pertence à VTY, onde é validada, commitada e reversível. Um SET SNMP que reconfigura um CGNAT é uma parada a um erro de digitação de distância.

# Sem números velhos

Se o dataplane não está respondendo, o agente serve **nada**, em vez dos valores que viu por último.


:::info
Um sistema de monitoramento que continua reportando os números de ontem durante uma pane **esconde** a pane; um que reporta uma lacuna a mostra. Por isso a verificação de vida roda a **cada** consulta, antes de o cache ser consultado. Os números em si ficam em cache por dez segundos: consultar mais rápido que isso devolve o mesmo valor.

:::

# Próximo passo

[Avisos: a caixa conta quando algo muda](/s/wiki/doc/avisos-a-caixa-conta-quando-algo-muda-KqLHqdUrjW)
