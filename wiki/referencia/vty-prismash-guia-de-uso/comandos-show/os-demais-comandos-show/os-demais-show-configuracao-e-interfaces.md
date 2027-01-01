# Os demais show: configuração e interfaces

Esta página lista os `show` de configuração e de interfaces que não têm página própria. Use para conferir o que está configurado, o que vai mudar e como estão as portas.


:::info
**Em poucas palavras:** a **candidata** é a configuração que você está editando; a **em vigor** é a que a caixa está usando. `show configuration` mostra a primeira, `show running-config` a segunda, e `show configuration compare` a diferença.

:::

# Exemplo

```
prisma> show running-config interface ens16.3002
```

Mostra só o bloco da interface `ens16.3002`, como está em vigor. A saída completa está em [show interface: as interfaces do dataplane](/s/wiki/doc/show-interface-as-interfaces-do-dataplane-GCEAZG3SAX).

# Configuração

| Comando | Mostra |
|---------|--------|
| `show configuration` | A configuração candidata; no modo operacional, onde não há candidata, a que está em vigor |
| `show configuration compare` | As diferenças da candidata contra a configuração em vigor, ou `no differences` |
| `show configuration pending` | O que o arquivo salvo tem para uma placa que a caixa não tinha no boot, e que ficou esperando por ela (ver *Commit, rollback e save*) |
| `show running-config` (ou `show run`) | A configuração em efeito, CGNAT e roteamento |
| `show running-config interface <nome>`, `show configuration interface <nome>` | Só o bloco de uma interface, no que está em efeito ou na candidata |
| `show this` | A configuração do nível em que você está. Ver [show this e show configuration](/s/wiki/doc/show-this-e-show-configuration-o-que-esta-configurado-YfN7s6PKYv) |
| `show rollback` | As revisões commitadas disponíveis, com data e comentário |

# Interfaces e placas

| Comando | Mostra |
|---------|--------|
| `show interface [<nome>]` (ou `show interfaces`) | As interfaces do dataplane; com o nome, uma interface em detalhe, com os contadores |
| `show interface terse`, `description`, `utilization` | As três leituras de interface: estado administrativo e de enlace, descrição, e quanto está passando agora |
| `show interface drops` | Por que cada interface descartou o que descartou, com o que nenhum contador explica |
| `show interface transceiver`, `show interface <nome> transceiver` | O módulo de cada porta: identidade, temperatura, tensão, bias, potências de TX e RX e os limites do módulo |
| `show hardware` | As placas de rede físicas da caixa, com endereço PCI, driver, enlace e **qual delas carrega a rota padrão** |
| `show lacp` | Os bundles LACP: cada membro e se ele está no bundle |
| `show tunnel [<túnel>]` | Os túneis: tipo, pontas, tabelas, MTU, MSS, e se cifram. GRE e IPIP aparecem como `NOT ENCRYPTED` |

Os comandos de interface estão explicados em [show interface: as interfaces do dataplane](/s/wiki/doc/show-interface-as-interfaces-do-dataplane-GCEAZG3SAX), e o `show hardware` em [show hardware e show version](/s/wiki/doc/show-hardware-e-show-version-as-placas-e-as-versoes-eyMXe5we3m).

# Ver também

* [Os demais comandos show](/s/wiki/doc/os-demais-comandos-show-b6vWjcm9Gh) — o roteiro destas páginas
