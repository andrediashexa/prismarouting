# A caixa subiu e não encaminha

A caixa ligou, responde na VTY, aceita configuração e não passa pacote. Esta página dá a ordem de diagnóstico para esse caso. É para quem está no console de uma caixa nova ou recém-reiniciada.


:::info
**Em poucas palavras:** uma caixa sem interface de **dataplane** (a parte que encaminha os pacotes) parece uma caixa funcionando. Por isso a própria caixa diz o que decidiu e por quê, em três lugares: o autoteste do boot, as telas `show interface` e `show hardware`, e o arquivo do motivo quando o dataplane desiste. O diagnóstico é ler esses lugares na ordem, consertar a causa e reiniciar o dataplane.

:::

# A ordem do diagnóstico

| Passo | Página | O que ela responde |
|-------|--------|--------------------|
| 1     | [Não encaminha: ler o autoteste do boot](/s/wiki/doc/nao-encaminha-ler-o-autoteste-do-boot-0L6tq5sDxF) | O que cada linha `[warn]` e `[FAIL]` do console quer dizer, e o que fazer |
| 2 e 3 | [Não encaminha: show interface e show hardware](/s/wiki/doc/nao-encaminha-show-interface-e-show-hardware-rqPhabmtcU) | O que o dataplane tem, o que o Linux tem, e por que uma placa não foi tomada |
| 4     | [Não encaminha: o dataplane desistiu](/s/wiki/doc/nao-encaminha-o-dataplane-desistiu-KB0M4HaOKG) | O que o vigia de placa faz e onde fica o arquivo com o motivo |
| 5     | [Não encaminha: as causas e o conserto](/s/wiki/doc/nao-encaminha-as-causas-e-o-conserto-jKCobKzfam) | Hugepages, placa recusada pelo driver, placa não tomada, módulo SFP+, placa ausente |
| 6     | [Não encaminha: nomear a placa e reiniciar o dataplane](/s/wiki/doc/nao-encaminha-nomear-a-placa-e-reiniciar-o-dataplane-ESuABWlPSE) | Como dizer qual placa usar, subir o dataplane de novo e conferir |


:::info
**Que placas a caixa toma.** A caixa toma todas as placas PCI que tem, menos uma reservada ao Linux, e nunca a última. A reservada é a da rede de gerência informada na instalação. Numa caixa de uma placa só, ela toma essa placa, e o endereço de gerência vai junto para o lado Linux da porta.

:::

# Como saber se deu certo

```
show interface
show hardware
```


:::success
`show interface` lista a placa com o estado `up`, e não a frase `the dataplane has no interface to forward on`; `show hardware` diz que o dataplane tem a placa. No boot seguinte, o autoteste mostra `[ ok ]` na linha da placa, `[ ok ] every tuning rule this box can read back is in effect` e nenhum `[FAIL]`.

:::

# Ver também

* [Instalação da appliance](/s/wiki/doc/instalacao-da-appliance-06NmxvBDb5): o que a instalação pergunta, incluindo a rede de gerência que fica com o Linux
* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s): memória, CPU e placas
* [Operação e diagnóstico](/s/wiki/doc/operacao-e-diagnostico-A4fcKDVwZt): por onde começar quando o problema não é a placa
* [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X): quando o conserto é uma versão atual
