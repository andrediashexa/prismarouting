# Sistema, SSH, hostname, DNS e contas de usuário

Esta página é o mapa da configuração da própria máquina: a placa entregue ao dataplane, o hardware, o registro de eventos, a gerência, o SSH, o nome da caixa, o DNS e as contas. Ela faz parte de [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m).


:::info
**Em poucas palavras:** quase tudo em `system` vale só a partir do **próximo boot** ou do próximo início do dataplane: o `commit` grava a escolha e não reinicia nada. As exceções são `system` > `logging` e `system` > `management`, que valem no `commit`.

:::

# O bloco `system`

O **dataplane** é a parte da caixa que encaminha pacotes. Ele precisa de uma placa de rede só para ele, que você nomeia em `system` > `dataplane`.

## Exemplo: entregar uma placa ao dataplane

```
configure
 system
  dataplane
   interface enp2s0
   exit
  exit
 commit
```


1. `system` > `dataplane` entra no bloco do dataplane.
2. `interface enp2s0` entrega a placa `enp2s0` (o nome que o Linux dá a ela) ao dataplane, no próximo início dele.
3. `commit` grava a escolha. Nada é reiniciado agora.

## Todos os comandos do `system`

| Comando | Onde | O que faz |
|---------|------|-----------|
| `interface <placa>` | `system` > `dataplane` | entrega esta placa, pelo nome que o **Linux** dá a ela, ao dataplane no próximo início dele; um nome que o Linux não tem é recusado com a lista dos que ele tem |
| `no interface` | `system` > `dataplane` | a caixa deixa de pegar placa no próximo início do dataplane |
| `control-plane`, `main-thread`, `workers`, `cgnat-workers` | `system` > `cpu` | os núcleos do processador por papel |
| `control-plane`, `buffers` | `system` > `memory` | a memória por papel |
| `unsupported-sfp allow` | `system` > `hardware` | a placa ixgbe (X520 e família) aceita um módulo SFP+ que a Intel não homologou; `no unsupported-sfp` volta ao padrão, que recusa |
| `rx-ring <n>`, `tx-ring <n>` | `system` > `hardware` | o anel de recepção e o de transmissão de cada fila da placa, em descritores (padrão 1024); a caixa recusa o que a placa instalada não aceita; `no rx-ring` e `no tx-ring` voltam ao padrão |
| `host <endereço> [...]` | `system` > `logging` | manda o registro de eventos da caixa para um syslog; vale **no commit** |
| `vrf <nome>` | `system` > `management` | os serviços da própria caixa passam a viver na VRF de gerência; vale **no commit** |

Todas, menos `logging` e `management`, valem a partir do próximo boot ou do próximo início do dataplane: o `commit` grava a escolha e **não reinicia nada**. `cpu` e `memory` estão explicados em [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s), e a escolha da placa em [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ).

# Páginas deste assunto

| Página | O que responde |
|--------|----------------|
| [Hardware: módulo SFP+ não homologado e anel da placa](/s/wiki/doc/hardware-modulo-sfp-nao-homologado-e-anel-da-placa-XiaITUVSce) | `unsupported-sfp allow`, `rx-ring` e `tx-ring` |
| [Mandar o registro de eventos para um syslog](/s/wiki/doc/mandar-o-registro-de-eventos-para-um-syslog-upsUgczih7) | `system` > `logging`: destinos, opções e como conferir |
| [A gerência numa VRF própria](/s/wiki/doc/a-gerencia-numa-vrf-propria-KpzpCMMQyY) | `system` > `management` > `vrf` |
| [SSH: porta, endereços e login do root](/s/wiki/doc/ssh-porta-enderecos-e-login-do-root-m2rfkOqKvG) | Os ajustes do SSH e as travas contra se trancar fora |
| [Nome da caixa e DNS](/s/wiki/doc/nome-da-caixa-e-dns-4jZfIYYlcv) | `hostname`, `dns server` e o que acontece com um comando por ssh |
| [Contas de usuário e papéis](/s/wiki/doc/contas-de-usuario-e-papeis-ybfcluznxx) | `user`, `role`, `operator`, chaves e senhas |

# Ver também

* [Roteamento, SSH, usuários e SNMP](/s/wiki/doc/roteamento-ssh-usuarios-e-snmp-LoibxwFM5m) — a página que reúne este assunto
