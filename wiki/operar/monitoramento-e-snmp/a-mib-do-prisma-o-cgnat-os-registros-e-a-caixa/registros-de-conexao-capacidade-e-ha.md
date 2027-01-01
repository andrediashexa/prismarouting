# Registros de conexão, capacidade e HA

Esta página descreve os objetos da MIB do Prisma para os registros de conexão, a versão do dataplane, a memória do CGNAT, os workers, o HA, o LACP, a tabela de identidade e o accounting RADIUS.


:::info
**Em poucas palavras:** alerte em transporte de registros **não conectado** ou com registros **perdidos**, em `prSystemDataplaneCurrent` falso, em `prSessionsFit` perto de zero e no **menor** `prWorkerBlocksFree`.

:::

# Os registros de conexão e a caixa

| Objeto | O que traz |
|--------|------------|
| `prLogIpfixEnabled`, `prLogIpfixRecords`, `prLogIpfixDropped` | o IPFIX por UDP: ligado, registros emitidos, e eventos sem coletor para onde ir |
| `prLogTransportTable` (`.11.10`) | os fluxos confiáveis, IPFIX por TCP (1) e syslog (2): ligado, **conectado**, registros, enviados, derramados no arquivo de spill, **perdidos**, e quantas vezes reconectou |
| `prSystemRelease`, `prSystemDataplaneBuild` | a versão instalada e a do dataplane que está rodando |
| `prSystemDataplaneCurrent` | se as duas são a mesma (veja abaixo) |
| `prSystemDataplaneUptime` | há quanto tempo o dataplane roda. Mais novo que o uptime da caixa é um dataplane que reiniciou sem ela |


:::warning
`prSystemDataplaneCurrent` fica **falso depois de uma atualização, até o próximo reboot ou** `**system dataplane restart**`. Nesse intervalo, a caixa segue encaminhando com a versão antiga, e um `commit` que precisa da nova é recusado.

:::

# Capacidade, workers, HA, LACP e identidade

A partir da versão 0.143.1:

| Objeto | O que traz |
|--------|------------|
| `prSessionsFit` | quantas sessões ainda cabem na memória do CGNAT, o mesmo número de `show cgnat memory`. Em zero, sessões novas são recusadas |
| `prWorkerTable` | assinantes, sessões e portas de cada thread do dataplane, e em `prWorkerBlocksFree` os blocos que ainda restam na fatia daquele worker |
| `prBlocksFree`, `prPortsFree` | os mesmos dois números de livres, somados sobre todos os pools |
| `prVrrpTable` | cada roteador VRRP: interface, VR ID, a prioridade anunciada agora e o estado (`master`, `backup`, `init`). Mudança de estado é uma troca de papel |
| `prBundleTable` | cada bundle LACP: quantos membros configurados e quantos **carregando tráfego** |
| `prIdentityEntries`, `prIdentityReadAt` | quantos assinantes a tabela de identidade nomeia, e quando ela foi lida |
| `prRadiusReceived`, `prRadiusApplied`, `prRadiusRefused` | o accounting RADIUS vindo do BNG. Recusa costuma ser segredo diferente entre o BNG e a caixa |


:::info
O assinante só tira bloco da fatia do seu worker. Então um worker em zero recusa os seus assinantes mesmo com `prPoolBlocksFree` positivo. Configure o alarme no **menor** `prWorkerBlocksFree`, não na soma.

:::

# Próximo passo

[O estado da caixa: tuning, self-test, commits e trilha](/s/wiki/doc/o-estado-da-caixa-tuning-self-test-commits-e-trilha-9V9b15gvJG)
