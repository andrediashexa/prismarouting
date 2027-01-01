# Serviços: quando o dataplane desiste ou demora

Esta página explica o que a caixa faz quando o dataplane não sobe, e por que o boot espera o dataplane antes de aplicar a configuração.

# Quando o dataplane desistiu

O dataplane em container tenta subir cinco vezes. Depois disso, o Docker desiste. A cada 5 segundos, o vigia confere. Achando o dataplane parado, ele:


1. **anota por quê** em `/var/log/prisma-routing/why-the-dataplane-stopped`: o estado do container, o código de saída e as últimas oitenta linhas que o dataplane escreveu;
2. só então devolve a placa ao kernel, uma vez por boot.

O mesmo vigia cuida de dois casos antes desse:

* um dataplane que caiu e que o Docker subiu de novo volta sem configuração nenhuma; o vigia põe nele a configuração em vigor, alguns segundos depois;
* um dataplane que saiu sozinho com status 0, sem ninguém mandar (o Docker não reinicia esse), é iniciado de novo, até cinco vezes por boot.


:::warning
**Leia o arquivo do motivo antes de reiniciar.** Reiniciar a caixa apaga o log do container, e o arquivo existe justamente porque reiniciar é a primeira coisa que qualquer um faz. Quando ele existe, a VTY e o autoteste apontam para ele em vez de mandar consultar o log do container, que naquela caixa está vazio.

:::

O passo a passo do diagnóstico está em [A caixa subiu e não encaminha](/s/wiki/doc/a-caixa-subiu-e-nao-encaminha-MJT8B3E4jW).

# A espera antes de aplicar a configuração

`prisma-routing.service` espera o dataplane **aceitar comandos** antes de aplicar configuração. O motivo:

* o container é criado antes de o VPP dentro dele estar servindo;
* nas units, o systemd considera o `vpp.service` iniciado assim que o processo sobe.

Nos dois casos, o socket da CLI e os plugins demoram mais um pouco, e aplicar antes disso falha de forma intermitente.

Essa espera **se explica no console**, que é onde a pessoa está:

```
waiting for the dataplane to accept commands
(VPP is up; its CLI socket and plugins take a moment longer)
still waiting: 5s of at most 60s
the dataplane answered after 5s
```

| Desfecho | O que o console diz |
|----------|---------------------|
| espera curta o bastante para ninguém notar | nada                |
| espera que termina normalmente | nenhum aviso        |
| estouro de tempo | o que custou: *a configuração de CGNAT NÃO foi aplicada* |


:::info
**O limite de 60 segundos é generoso de propósito.** O VPP responde em 5 a 21 segundos numa VM sem hugepages e com um worker, e uma caixa com 32 GB de hugepages e dezesseis workers demora mais.

:::

# Próximo passo

[Serviços: voltar para as units sem containers](/s/wiki/doc/servicos-voltar-para-as-units-sem-containers-oQJ7WBajQC)
