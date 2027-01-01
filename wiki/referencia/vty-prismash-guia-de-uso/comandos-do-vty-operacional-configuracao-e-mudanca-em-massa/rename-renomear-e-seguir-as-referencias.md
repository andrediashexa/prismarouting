# rename: renomear e seguir as referências

Esta página mostra como trocar o nome de um pool, de uma lista, de uma route-map, de um peer-group ou de uma interface criada pela configuração, sem deixar nenhuma linha apontando para o nome velho.


:::info
**Em poucas palavras:** `rename` troca o nome onde ele é declarado **e em todo lugar que aponta para ele**. Muda só a candidata; o `commit` aplica. Renomear um pool o recria no dataplane, e as sessões em curso nele caem.

:::

# Exemplo comentado

```
prisma# [edit] rename ip prefix-list CGN-IN to CGN-INSIDE
renamed in 4 place(s)
staged in the candidate; 'show configuration compare' reviews it
```

A caixa diz em quantos lugares trocou o nome. Revise com `show configuration compare` e aplique com `commit`.

# A sintaxe

```
rename <caminho> <nome> to <nome-novo>
```

O caminho é relativo ao nível em que você está, como no Junos:

| Onde você está | Como renomear o pool `lab` |
|----------------|--------------------------|
| no topo        | `rename nat cgnat pool lab to lab-a` |
| dentro de `nat` > `cgnat` | `rename pool lab to lab-a` |

# O que pode ser renomeado, e o que segue junto

| No topo | O que segue |
|---------|-------------|
| `rename nat cgnat pool <nome> to <novo>` / `rename nat nat64 pool ...` | o pool; um nome só entre `cgnat` e `nat64`, como no dataplane |
| `rename ip prefix-list <nome> to <novo>` / `rename ipv6 prefix-list ...` | as entradas (com a descrição de cada uma), o `prefix-list-inside`/`-outside` de um pool, o `match ip address prefix-list` de uma route-map, o `neighbor ... prefix-list` do BGP, o `area ... filter-list prefix` do OSPF |
| `rename route-map <nome> to <novo>` | as entradas e cada `route-map <nome>` que a usa: BGP, `redistribute`, `ip protocol`, `call` |
| `rename router bgp <AS> peer-group <nome> to <novo>` | a declaração e cada `neighbor` daquela instância que o nomeia; de dentro de `router bgp`, `rename peer-group <nome> to <novo>` |
| `rename interface <nome> to <novo>` | uma sub-interface (o pai fica o mesmo), um loopback ou um bundle: o bloco, a estrofe do FRR, a rota estática, o `passive-interface`, o `track` do VRRP |


:::warning
**Renomear um pool o recria no dataplane** com o nome novo. O mapeamento é o mesmo, mas as sessões em curso nele caem, como em qualquer mudança que recria um pool.

:::

**O que fica de fora, por enquanto:** os nomes de `policy-options` (o compilador deriva deles as route-maps `PO-`), VRFs e contas. Uma porta física também: o nome dela é o da placa, não da configuração.

# O que é recusado

O resultado passa pelas mesmas conferências do `replace pattern` (a linha conferida no nível dela e depois o `commit check`), e nada fica na candidata se algo falhar. Além disso, o `rename` recusa:

* um nome que já existe;
* uma linha de roteamento que menciona o nome antigo num lugar que a VTY não sabe ler. Em vez de renomear o resto e deixar aquela linha apontando para nada, ela não renomeia nada.

```
error: rename: that name is taken; nothing renamed
    'CGN-OUT' is already a prefix-list here, or a name it would collide with
error: rename: a reference this VTY cannot follow; nothing renamed
    distribute-list prefix CGN-INSIDE out
    change that statement by hand first, or take the reference out
```

Pela API nada muda: o `ConfigService.Edit` aceita a linha como o prompt, e o `SetConfig` já recebe a candidata inteira.

# Ver também

* [replace pattern: trocar um texto em muitas linhas](/s/wiki/doc/replace-pattern-trocar-um-texto-em-muitas-linhas-WGLZXAMygs)
* [Comandos do VTY: operacional, configuração e mudança em massa](/s/wiki/doc/comandos-do-vty-operacional-configuracao-e-mudanca-em-massa-OGgvClehwA): a visão geral
