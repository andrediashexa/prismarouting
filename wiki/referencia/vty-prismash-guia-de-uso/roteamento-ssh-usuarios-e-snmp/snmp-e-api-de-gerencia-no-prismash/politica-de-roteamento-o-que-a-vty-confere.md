# Política de roteamento: o que a VTY confere

Esta página explica o que a VTY confere quando você escreve prefix-lists e route-maps, e o que quer dizer `commit complete` depois de uma mudança de roteamento.


:::info
**Em poucas palavras:** prefix-lists e route-maps são guardadas pelo roteamento (FRR). Se os daemons dele estão parados, ele aceita a linha e não guarda nada — por isso o `commit` recusa. Depois de aplicar, a caixa lê de volta o que o FRR está rodando; `commit complete` só aparece se tudo o que você escreveu está lá.

:::

# A VTY completa os nomes que existem

Prefix-lists e route-maps são escritas na sintaxe do roteamento e guardadas por ele. A VTY completa os nomes que a caixa já tem:

```
prisma# [edit] ip ?
  prefix-list  a named list of prefixes, for matching in policy
prisma# [edit] ip prefix-list <TAB>
  PL-CLIENTES   ip prefix-list
```

A completação sai da mesma fonte que o `show running-config` responde, então ela não oferece um nome que a caixa não tem.

# O que a caixa acrescenta a uma prefix-list

Três coisas de uma prefix-list são da caixa, por cima da sintaxe do roteamento:

| Comando | O que faz |
|---------|-----------|
| `... description <texto>` no fim de uma entrada | uma descrição por entrada, guardada pela caixa porque o roteamento não tem descrição por entrada |
| `ip prefix-list <lista> insert seq <n> before\|after seq <m>` | muda uma entrada de lugar, à moda do Junos |
| `ip prefix-list <lista> resequence` | renumera a lista de 10 em 10 |

As descrições acompanham as entradas nos dois casos. Para trocar o nome de uma prefix-list, de uma route-map ou de um peer group BGP em todo lugar que o cita, use `rename` no modo de configuração.

# A política precisa dos daemons de roteamento de pé


:::warning
**Prefix-list e route-map não pertencem a nenhum protocolo**, então não é o `bgpd` que as guarda. Com o daemon dono parado, o roteamento **aceita a linha e não guarda nada**, sem erro.

:::

O `commit` recusa nesse caso e diz qual daemon falta e o que fazer:

```
error: 2 policy statement(s) need mgmtd, which is not running
    first one: ip prefix-list PL-CLIENTES seq 10 permit 200.150.0.0/24
    they would commit and store nothing. mgmtd is started by frr itself, not
    listed in /etc/frr/daemons - so frr did not finish starting. 'systemctl
    restart frr' and read its journal
```

O conselho é **diferente** do que sai para `bgpd`, de propósito. `zebra`, `mgmtd` e `staticd` não estão em `/etc/frr/daemons`: quem os sobe é o próprio `frr`. Se um deles não está de pé, não há linha para habilitar — o que houve foi o `frr` não terminar de subir, e a resposta está no journal dele. As estáticas respondem com a mesma frase, trocando `staticd` por `mgmtd`.

Uma estrofe `router bgp` que não vai a lugar nenhum se percebe: nenhuma sessão sobe. Uma prefix-list que não vai a lugar nenhum é invisível até o tráfego que devia ser filtrado não ser.

# Avisos do roteamento chegam até você

Avisos do roteamento chegam ao operador mesmo quando o `commit` tem sucesso:

```
frr: The route-map 'RM-CLIENTES' does not exist.
commit complete
```

Antes essa linha era descartada, e a pessoa saía com uma política apontando para nada.

# O que `commit complete` passou a significar

Depois de aplicar, a caixa **lê de volta a configuração que o FRR está rodando** e compara com o que você escreveu. Se uma declaração que este commit introduziu não estiver lá, ele recusa e diz quais.

Isso existe porque a ferramenta que aplica a configuração pode terminar com sucesso tendo descartado uma linha. O sintoma é o pior que existe: você sai da janela de manutenção achando que aplicou, e o problema aparece dias depois, sem ninguém ligar uma coisa à outra.


:::info
**Nem tudo que o FRR aceita ele guarda, e isso não é erro.** Três formas, todas medidas nesta caixa e não deduzidas:

* **Ele omite.** `ip ospf hello-interval 10` é o padrão dele, então ele aceita e não grava. Mas `ip ospf dead-interval 40` também é o padrão e esse ele grava — ou seja, **não dá para prever pelo valor**, é declaração por declaração.
* **Ele reescreve.** `passive-interface vppwan0` volta como `ip ospf passive`, dentro da estrofe da interface e não da do roteador. `continue 20` volta como `on-match goto 20`. O próprio FRR avisa quando você digita a primeira.
* **Ele já tinha ligado.** `neighbor 10.0.0.2 activate` numa família ipv4-unicast é implícito, então ele aceita e não grava nada.

A caixa conhece essas formas e não reclama delas. Você não precisa mudar como escreve.

:::

**Route-map e prefix-list têm tratamento mais rigoroso.** Se o roteamento aceitou a sintaxe e o daemon que aplica a política recusou a linha, o `commit` diz `FRR refused <n> line(s) of your route-maps and lists`, lista as linhas e **volta ao estado anterior**. Uma cláusula que perdeu um `set` ou um `match` continua rodando, fazendo o que ninguém escreveu; por isso a caixa desfaz em vez de só avisar.

Se aparecer uma recusa de leitura de volta, a leitura é: **o que esta caixa guarda e o que o FRR está rodando não são a mesma coisa.** `show configuration` mostra a desta caixa; `start shell` e depois `vtysh -c "show running-config"` mostra a do FRR. Veja [Recusas do roteamento (FRR)](/s/wiki/doc/recusas-do-roteamento-frr-AVn3y06gEh).

# Próximo passo

* [API de gerência: como ligar](/s/wiki/doc/api-de-gerencia-como-ligar-YPqoOyhGcw)
