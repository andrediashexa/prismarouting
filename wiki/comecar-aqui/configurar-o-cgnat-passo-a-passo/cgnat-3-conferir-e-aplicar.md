# CGNAT 3: conferir e aplicar

Terceiro passo do roteiro de CGNAT: ver o que vai mudar, pedir à caixa que valide sem aplicar, e aplicar.

# 5. Confira o que vai mudar, antes de mudar

```
prisma# [edit] show configuration compare
```

```
+nat
+ cgnat
+  pool residencial
+   prefix-inside 100.64.0.0/22
+   prefix-outside 203.0.113.0/28
+   block-size 512
+   ports 1024 65535
+   policy interleaved
+   mode deterministic
+   tcp-mss auto
+   exit
+  exit
+ exit
 interface enp1s0
  ipv4 address 100.64.0.1/22
+ cgnat inside
  exit
```

E, mais abaixo, a mesma linha `+ cgnat outside` no bloco da `enp2s0`. Tudo com `+` é o que entra.

Depois peça à caixa para validar, sem aplicar nada:

```
prisma# [edit] commit check
```

```
configuration check succeeds for CGNAT and the box's own configuration
  routing statements are checked for structure only; FRR validates them at
  commit, and can still refuse one
```

A segunda linha aparece porque a rota default do passo 2 é configuração de roteamento. A VTY confere a forma dela, e quem a valida de fato é o roteamento (FRR), no `commit`.

## A recusa mais comum num pool novo

O `commit check` recusa aqui o que não daria certo, e diz por quê. A recusa que mais aparece é a de um endereço público que também está numa interface da caixa:

```
error: pool 'errado': public address 198.51.100.2 is configured on enp2s0
    interface enp2s0 / ipv4 address 198.51.100.2/30
    nat / cgnat / pool errado / prefix-outside 198.51.100.0/30
    cgnat would translate the box's own control-plane traffic on that address:
    bpa-out2in runs before the box decides a packet is for itself, so the BGP
    session or OSPF adjacency on it drops for no apparent reason
    take the address off the interface, or narrow the pool's public range so
    that it does not contain it
```

Ela existe porque o CGNAT olha o pacote antes de a caixa decidir se ele é para ela mesma. Um endereço de enlace dentro do pool faz a sessão BGP daquele enlace cair sem motivo aparente. Corrija o `prefix-outside` para um prefixo que não esteja em interface nenhuma.

# 6. Aplique

```
prisma# [edit] commit comment "pool residencial inicial"
```

```
commit complete
```

O comentário fica na trilha de configuração, junto com a definição do pool. É o que você vai ler daqui a um ano, quando alguém perguntar desde quando o mapeamento é esse.


:::info
**Mexendo de longe?** `commit confirmed 5` aplica agora e desfaz sozinho em cinco minutos se você não digitar `commit` de novo. Se a mudança cortar o seu acesso, a caixa volta ao que era.

:::

# Próximo passo

[CGNAT 4: anunciar o pool e gravar](/s/wiki/doc/cgnat-4-anunciar-o-pool-e-gravar-zOa8krZcCl)
