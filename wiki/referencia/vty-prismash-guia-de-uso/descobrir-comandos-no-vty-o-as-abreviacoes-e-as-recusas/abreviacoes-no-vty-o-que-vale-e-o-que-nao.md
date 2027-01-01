# Abreviações no VTY: o que vale e o que não

Esta página explica quando você pode digitar só o começo de uma palavra e quando precisa escrevê-la inteira. Use para digitar mais rápido sem cair numa declaração errada.


:::info
**Em poucas palavras:** uma abreviação que serve a uma única declaração vale pela declaração inteira. Se serve a mais de uma, é recusada com a lista dos candidatos. Nomes seus, linhas do FRR, pools, contas, usuários SNMP e arquivos de configuração não se abreviam.

:::

# Exemplo

```
prisma# [edit] interf enp1s0
prisma# [edit interface enp1s0] no shut
prisma# [edit interface enp1s0] descr uplink da transito
prisma# [edit interface enp1s0] mt 9000
```

É exatamente o mesmo que `interface enp1s0`, `no shutdown`, `description uplink da transito` e `mtu 9000`. A caixa completa a palavra antes de ler a linha.

As palavras aceitas são as mesmas que o `?` e o TAB oferecem naquele ponto. Assim, o que a caixa aceita e o que ela oferece nunca discordam.

# O que fica guardado é a palavra inteira

A abreviação existe para os seus dedos, não para o arquivo. `show this`, `show configuration` e o arquivo que o `save` grava nunca mostram `no shut`:

* `mt 9000` aparece como `mtu 9000`;
* uma interface ligada com `no shut` simplesmente deixa de ter a linha `shutdown`. A caixa só escreve `shutdown` quando a interface está desligada.

# Abreviação ambígua: recusada, com os candidatos

```
prisma# [edit interface enp1s0] i 1
error: an ambiguous abbreviation
    'i' begins 4 statements here: ip, ipv4, ipv6, isis
    type enough of one to tell them apart, or '?' to read what each does
```

A caixa não escolhe por você. `ipv address 10.0.0.1/24` também é recusada: são duas famílias de endereço, e adivinhar poria o endereço na errada.

# O que **não** se abrevia

| O quê | Por quê |
|-------|---------|
| **Nomes que são seus**, e não da caixa: o nome de uma interface, de um pool, de uma conta | `show interface Te` procura uma interface chamada `Te`; não vira `show interface terse` |
| **As declarações do FRR** dentro de um bloco de roteamento (`router bgp`, `route-map`, `router ospf`) | ali vale a sintaxe do FRR inteira, e a VTY modela só uma parte dela; abreviar contra um modelo parcial trocaria uma declaração que o roteamento ia executar por outra |
| **As declarações dentro de um pool, de uma conta (**`**user**`**) e de um usuário SNMP (**`**snmp-user**`**)** | nesses três blocos a palavra vai inteira |
| **Um arquivo de configuração** editado à mão | o arquivo é lido a cada boot, sem ninguém olhando; uma abreviação lá é recusada com a lista do que a interface entende. Grave sempre a palavra inteira, como o `save` faz |

Dentro de `interface`, ao contrário, a abreviação vale: `no shut` é `no shutdown`, e `bandwidth`, `link-detect` e as demais palavras do FRR seguem intactas para ele.

# Ver também

* [Descobrir comandos no VTY: o ?, as abreviações e as recusas](/s/wiki/doc/descobrir-comandos-no-vty-o-as-abreviacoes-e-as-recusas-tcggHYcsz1): a visão geral
* [O ? e o TAB: completar comandos, nomes e endereços](/s/wiki/doc/o-e-o-tab-completar-comandos-nomes-e-enderecos-Bp7Mz52iK7)
