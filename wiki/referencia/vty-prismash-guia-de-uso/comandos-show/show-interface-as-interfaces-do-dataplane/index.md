# show interface: as interfaces do dataplane

Esta página mostra o que `show interface` diz de cada porta do dataplane e como ler. É o primeiro comando para saber se uma porta está no ar, com qual endereço e com qual nome o roteamento a enxerga. Ela faz parte de [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4).


:::info
**Em poucas palavras:** `show interface` responde pelo **dataplane** (a parte que encaminha os pacotes), com estado, MTU, endereços e o nome no Linux. Com o nome de uma interface, traz o relatório dela, com os contadores. Cada leitura especializada (`terse`, `description`, `utilization`, `drops`, `transceiver`) tem página própria.

:::

# Exemplo

```
prisma> show interface
  Interface                  State  MTU    Address             Linux
  enp1s0                     up     9000   203.0.113.1/24      enp1s0
  enp2s0                     up     1500   -                   -

  2 interface(s) on the dataplane can forward
```

# Como ler

| Coluna | O que significa |
|--------|-----------------|
| `Interface` | O nome da interface no dataplane |
| `State` | Se ela está no ar |
| `MTU`  | O tamanho máximo de pacote |
| `Address` | Os endereços; `-` quando não tem |
| `Linux` | O nome do par no Linux, que é o nome que o FRR e o `ip` usam; `-` é uma interface sem par |

* A coluna `Linux` está ao lado porque quem transita entre o `prismash` e as ferramentas do Linux precisa dos dois nomes lado a lado.
* **O número no fim da lista** é o de interfaces que encaminham. É o número a comparar com as placas que você instalou.
* A visão do FRR continua em `show ip interface`.

Para o relatório de uma interface só (`show interface <nome>`), veja [Interface: como conferir](/s/wiki/doc/interface-como-conferir-HdWdOjMF4I).

## O nome de cada placa

**A placa aparece com o nome que o Linux dava a ela.** A caixa reivindica as placas sozinha e batiza cada uma, no dataplane, com o nome que ela tinha no Linux: a `enp1s0` continua sendo `enp1s0`, e é assim que ela aparece aqui, no prompt e no roteamento.

* Uma placa com bloco `interface` entra no Linux com esse mesmo nome, e é ele que a coluna **Linux** mostra. `linux-name` só é preciso para escolher outro.
* Uma porta cujo nome tem barras é uma placa que ninguém nomeou. O roteamento recusa nomes acima de 16 caracteres, e o `commit` diz isso antes de tentar.


:::warning
Este comando já foi repassado ao `vtysh`, que enxerga apenas o que o `linux_cp` espelhou. Numa caixa com uma `GigabitEthernet0/12/0` configurada, a resposta era `lo`: a lista sem as interfaces que carregam o tráfego.

É a mesma armadilha do `show ip route`: a pergunta respondida pelo lado errado.

:::

## O que entra na lista

**A lista é do que você configurou:** placas, sub-interfaces de VLAN e loopbacks.

* O `local0` não aparece: é a interface nula do VPP e não configura nada.
* O `tap` do par `linux_cp` também não: ele é criado e destruído por este produto. O nome dele também saiu da coluna **Linux**, que traz só o nome que o Linux conhece.
* Um `tap` **nomeado explicitamente** ainda responde: `show interface tap4096` mostra o que existe numa caixa com o par quebrado.

Até a 0.103.0, os dois apareciam. O preço era uma conta errada pelo número de placas: cada uma contada duas vezes, uma como ela mesma e outra como o `tap` dela.

# Roteiro das páginas

| Página | O que ela responde |
|--------|--------------------|
| [show running-config interface: o bloco de uma interface](/s/wiki/doc/show-running-config-interface-o-bloco-de-uma-interface-8S6Zh98tTf) | Como ver só a configuração de uma interface |
| [show interface terse e description](/s/wiki/doc/show-interface-terse-e-description-ZbSwhi6jhr) | Se a porta caiu ou alguém deu `shutdown`, e para que cada porta serve |
| [show interface utilization e monitor interface](/s/wiki/doc/show-interface-utilization-e-monitor-interface-qRwjjBvvRi) | Quanto está passando agora, numa amostra ou ao vivo |
| [show interface drops: por que a interface descartou](/s/wiki/doc/show-interface-drops-por-que-a-interface-descartou-iZlaxhBSnv) | De que é feito o contador de descartes de cada interface |
| [show interface transceiver: o módulo óptico](/s/wiki/doc/show-interface-transceiver-o-modulo-optico-PPHSQYHnuy) | A luz que chega, a temperatura e os limites do módulo, e as notas de RX e CRC |

# Ver também

* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4) — a página que reúne este assunto
* [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ) — como configurar o que estas telas mostram
