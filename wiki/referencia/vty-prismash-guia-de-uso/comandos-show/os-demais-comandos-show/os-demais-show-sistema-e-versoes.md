# Os demais show: sistema e versões

Esta página lista os `show` que descrevem a máquina: CPU, memória, placas, gerência, carga, tempo no ar e versões. Use para conferir se a caixa está ajustada como você configurou e o que está valendo neste boot.


:::info
**Em poucas palavras:** vários destes comandos mostram duas coisas lado a lado: **o configurado** (o que vale a partir do próximo boot) e **o que está em vigor** neste boot. Quando os dois diferem, é porque falta um boot.

:::

# Exemplo

```
prisma> show system uptime
```

Mostra desde quando a caixa, o dataplane (VPP) e o roteamento (FRR) estão no ar, e por que o dataplane partiu pela última vez, na linha `started by:`.

# CPU, memória e placas

| Comando | Mostra |
|---------|--------|
| `show system cpu` | Quais núcleos fazem o quê: o configurado e o que está em vigor |
| `show system cpu cores` | Cada CPU lógica, uma por linha: soquete, núcleo, nó NUMA, irmãos de HT, o plano que ela serve neste boot (plano de controle, thread principal, worker N ou nenhum) e quanto ela está ocupada, com o steal à parte, medido em um segundo |
| `show system memory` | A RAM por papel: o configurado e o que está em vigor |
| `show system hardware` | Os ajustes das placas: os módulos SFP+ que o `ixgbe` não lista e o anel de recepção e de transmissão, com o que a placa instalada aceita; o configurado, que vale a partir do próximo boot, e o que este boot tem |

**Como ler** `**show system cpu cores**`**:** uma CPU onde uma thread do VPP faz polling marca `polling`. Ela aparece perto de 100% ocupada não importa o que encaminhe. Num worker, o busy do próprio VPP aparece ao lado, e essa é a carga de verdade.

Alguns termos: um **worker** é uma thread do dataplane que encaminha pacotes. **Polling** é o worker perguntar à placa o tempo todo se chegou pacote, por isso a CPU parece sempre cheia. O **steal** é o tempo que o hypervisor tirou da máquina virtual.

# Carga e ajuste

| Comando | Mostra |
|---------|--------|
| `show system load [seconds <1-60>]` | Quão carregado está o encaminhamento, por worker do dataplane, numa janela de alguns segundos (5 por padrão). Ver [show system load](/s/wiki/doc/show-system-load-quanto-falta-para-o-limite-ozeZ199q7L) |
| `show system tuning advice [seconds <1-60>] [host-topology]` | O ajuste desta caixa julgado pelo que ela tem e mede numa janela de alguns segundos (5 por padrão): cada achado com a medida, o limite e o porquê, e o que mudar, na caixa e, numa máquina virtual, no host. Não muda nada |
| `show traffic by-set` | O tráfego contado por conjunto de prefixos que o cliente da API definiu. Ver [show traffic by-set](/s/wiki/doc/show-traffic-by-set-o-trafego-por-conteudo-v9AxZpEUhZ) |

# Gerência e registro

| Comando | Mostra |
|---------|--------|
| `show system management` | Em qual VRF está a gerência da caixa: o configurado e o que o host tem em vigor (as regras, os serviços que atendem naquela VRF e as interfaces nela). O passo a passo está em [Gerência numa VRF própria](/s/wiki/doc/gerencia-numa-vrf-propria-J762fuX62R) |
| `show system logging` | Para onde vai o registro de eventos da caixa: cada destino syslog configurado em `system` > `logging` e se o vigia está conseguindo entregar (`sending`, `not reached: <motivo>`), com quantos eventos já mandou |

# Tempo no ar, versões e licença

| Comando | Mostra |
|---------|--------|
| `show system uptime` | Desde quando a caixa, o dataplane (VPP) e o roteamento (FRR) estão no ar, o motivo do último boot quando foi registrado (`system reboot by <conta>`; senão `not recorded`) e quando a versão foi instalada |
| `show version` | As versões do Prisma Routing, do VPP e do FRR, **qual build o dataplane carregado é**, **quais daemons de roteamento estão rodando** e uma linha `uptime` com o tempo da caixa e do dataplane. Ver [show hardware e show version](/s/wiki/doc/show-hardware-e-show-version-as-placas-e-as-versoes-eyMXe5we3m) |
| `show license` | A licença do software: livre (GPL-3.0-or-later), sem chave a comprar nem licença para rodar, onde está o código e o link para quem quiser fazer uma doação ao mantenedor |

**Como ler** `**show system uptime**`**:** um dataplane mais novo que a caixa aparece como `restarted after the boot`. Desde a 0.151.14, a linha `started by:` diz **por quê**, como a caixa registrou:

* o boot;
* um `system dataplane restart`;
* uma atualização;
* ou `nothing recorded: unexpected`, quando nada na caixa pediu. Esse é o caso a investigar.

# Ver também

* [Os demais comandos show](/s/wiki/doc/os-demais-comandos-show-b6vWjcm9Gh) — o roteiro destas páginas
