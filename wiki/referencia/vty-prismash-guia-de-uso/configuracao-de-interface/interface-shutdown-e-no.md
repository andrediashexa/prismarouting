# Interface: shutdown e no

Esta página explica o que acontece quando você derruba uma interface e quando tira um ajuste com `no`. Use antes de uma manutenção ou para desfazer algo que digitou.


:::info
**Em poucas palavras:** `shutdown` derruba a porta e o par que o roteamento enxerga, juntos. `no <ajuste>` não grava o valor padrão: ele faz a configuração deixar de dizer aquilo, e a interface volta ao que a caixa já tinha.

:::

# Derrubar e subir: `shutdown` e `no shutdown`

```
interface enp3s0
 shutdown
 exit
```

`shutdown` derruba os dois lados: a interface que encaminha pacotes e o par que o roteamento enxerga.

**Por que os dois.** Derrubar só um deixaria o protocolo de roteamento segurando a adjacência sobre uma porta que parou de encaminhar. O vizinho acreditaria que o enlace está bom até o próprio temporizador dele expirar, e o tráfego sumiria nesse meio-tempo.

**A ordem num mesmo commit:**

* o que desce é aplicado **antes** das outras mudanças: a interface para de carregar tráfego antes de a configuração mudar embaixo dela;
* o que sobe é aplicado **depois**: a interface já sobe configurada.

# Tirar um ajuste: `no`

`no ?` dentro da interface lista o que pode ser tirado. Depois da palavra, o argumento continua sendo oferecido: `no urpf ?` mostra `strict`, `loose` e `off`.

**Tirar um ajuste não é o mesmo que ajustá-lo para o padrão.** A configuração deixa de dizer aquilo, e a interface fica com o que a caixa já tinha. Exemplo: `mac-address aa:bb:cc:dd:ee:ff` seguido de `no mac-address` devolve a interface ao MAC dela, que é o que quer quem digitou e voltou atrás.

## Quem é dono de cada linha

A interface carrega dois tipos de linha, e `no` funciona nos dois. Em cada caso, o pedido vai para quem é dono do ajuste.

| Tipo | Linhas |
|------|--------|
| Desta caixa | `description`, `shutdown`, `mtu`, `urpf`, `vlan`, `vrf`, `mac-address`, `linux-name`, endereços, `ipv6 nd suppress-ra`, `ipv6 nd nat64`, `cgnat`, `vrrp`, `member`, `lacp`, `load-balance` |
| Dos protocolos de roteamento | `ip ospf ...`, `ipv6 ospf6 ...`, `ip router isis`, `isis ...` |

# `no vlan` não existe

Uma sub-interface **é** a tag dela: o nome `enp3s0.700` e a VLAN 700 são a mesma informação, e a caixa recusa criar uma em que os dois discordem. Não existe, portanto, sub-interface sem tag. O que se quer, nesse caso, é tirar a sub-interface.

Digitar `no vlan 700` dentro da sub-interface é recusado, e a recusa diz o que fazer no lugar:

```
error: vlan cannot be removed
    a sub-interface is named after its tag, so one without a tag is not
    something the dataplane can hold
    remove the sub-interface itself: no interface <name>
```

Como ler a recusa: o veredito vem na primeira linha, o motivo no meio, e **o que digitar no lugar na última**. As linhas cabem na largura do console. Em versões antigas a recusa saía numa frase só, mais larga que a tela, e o terminal a quebrava onde calhasse.

* `no vlan`, sem número, recebe a mesma recusa: não há tag a tirar de qualquer forma.
* `no interface enp3s0.700`, no nível de cima, remove a sub-interface e tudo o que estava nela.

# Como saber se deu certo

* `show interface terse` mostra as colunas `Admin` e `Link`: down/down é `shutdown`.
* `show running-config` mostra o bloco da interface sem a linha que você tirou.

# Próximo passo

* [Interface: como conferir](/s/wiki/doc/interface-como-conferir-HdWdOjMF4I) — ler o relatório de uma interface
