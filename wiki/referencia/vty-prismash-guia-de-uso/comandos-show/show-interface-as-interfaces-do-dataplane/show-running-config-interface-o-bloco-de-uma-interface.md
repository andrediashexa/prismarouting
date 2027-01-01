# show running-config interface: o bloco de uma interface

Esta página mostra como ver só a configuração de uma interface, sem ler a caixa inteira. Use para conferir uma porta antes e depois de mudar.


:::info
**Em poucas palavras:** `show running-config interface <nome>` lê o que está em efeito; `show configuration interface <nome>` lê a candidata (o que você está editando). O nome completa com TAB.

:::

# Os comandos

```
show running-config interface <nome>
show configuration interface <nome>
```

# Exemplo

```
prisma> show running-config interface ens16.3002
interface ens16.3002
 vlan 3002
 description PUBLICA
 ipv4 address 10.234.10.253/30
 mtu 1500
 cgnat outside
 exit
```

Aqui você vê a sub-interface `ens16.3002`, na VLAN 3002, com um endereço, MTU 1500 e no lado `outside` do CGNAT.

# Como funciona

* **O nome é comparado inteiro.** `ens16` não mostra também o bloco da `ens16.3002`.
* **Os segredos saem mascarados**, exatamente como em `show running-config`.
* **Duas recusas, porque são duas respostas:**
  * uma interface que o dataplane tem e que não tem nada configurado diz `that interface has no configuration block`;
  * um nome que não é interface alguma diz `no such interface`.
* O filtro `| section <nome>` continua funcionando, e continua sendo o jeito de ler qualquer bloco que não seja de interface.

# Ver também

* [show interface: as interfaces do dataplane](/s/wiki/doc/show-interface-as-interfaces-do-dataplane-GCEAZG3SAX) — a visão geral
* [Filtrar e paginar a saída de um show](/s/wiki/doc/filtrar-e-paginar-a-saida-de-um-show-7irrhKPxZv) — o filtro `section`
