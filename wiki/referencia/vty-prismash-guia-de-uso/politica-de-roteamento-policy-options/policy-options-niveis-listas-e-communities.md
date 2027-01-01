# policy-options: níveis, listas e communities

Esta página mostra como se anda dentro de `policy-options` e como criar as listas que os terms citam: prefixos, communities, large e extended communities e expressões de AS-path.


:::info
**Em poucas palavras:** `policy-options` tem três níveis, um dentro do outro: o próprio `policy-options`, a política (`policy-statement`) e o term. As listas ficam no primeiro nível. `exit` sobe um nível, `top` volta para `[edit]`.

:::

# Um exemplo comentado

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list CLIENTES
prisma# [edit policy-options / prefix-list CLIENTES] 203.0.113.0/24
prisma# [edit policy-options / prefix-list CLIENTES] exit
prisma# [edit policy-options] community MARCA members 65000:100
prisma# [edit policy-options] policy-statement SAIDA
prisma# [edit policy-options / policy-statement SAIDA] term 10
```


1. `policy-options` entra no nível.
2. `prefix-list CLIENTES` cria a lista e entra nela; a linha seguinte põe uma rede; `exit` volta.
3. `community MARCA members 65000:100` cria o conjunto de communities numa linha só.
4. `policy-statement SAIDA` cria a política e entra nela; `term 10` cria o term e entra nele.

# Os níveis e os prompts

| Nível | Como se entra | Prompt | O que se digita ali |
|-------|---------------|--------|---------------------|
| `policy-options` | `policy-options` em `[edit]` | `prisma# [edit policy-options]` | Listas, communities, as-paths e políticas |
| lista de prefixos | `prefix-list <nome>` | `prisma# [edit policy-options / prefix-list <nome>]` | Uma rede por linha  |
| política | `policy-statement <nome>` | `prisma# [edit policy-options / policy-statement <nome>]` | Os terms            |
| term  | `term <nome>` dentro da política | `prisma# [edit ...ptions / policy-statement <nome> / term <nome>]` | `from`, `set` e `then` |

* Um prompt maior que 44 caracteres guarda o **fim**, que é onde a próxima linha vai cair. Por isso o do term começa com `...`.
* Entrar num nível com nome já cria o que ele nomeia: uma lista ou um term recém-criado existe antes de ter qualquer coisa dentro.
* Em qualquer nível, `exit` sobe um nível e `top` volta para `[edit]`. `?` e TAB listam o que o nível aceita.

# O nível `policy-options`

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `prefix-list` | `<nome>`  | Cria ou edita uma lista de redes e entra nela. |
| `community` | `<nome> members <asn:valor>...` | Um conjunto nomeado de communities. Cada membro é `ASN:valor`, os dois de 0 a 65535. Digitar o mesmo nome de novo **substitui** o conjunto. |
| `large-community` | `<nome> members <asn:valor:valor>...` | Um conjunto nomeado de large communities (RFC 8092, a community de três números). Cada parte vai de 0 a 4294967295. Digitar o mesmo nome de novo substitui o conjunto. |
| `extended-community` | `<nome> members rt:<asn>:<valor>\|soo:<asn>:<valor>...` | Um conjunto nomeado de extended communities: route target (`rt`) e site of origin (`soo`). Veja os limites abaixo. |
| `as-path` | `<nome> <expressão>` | Uma expressão regular de AS-path com nome. Aspas em volta são tiradas. Digitar o mesmo nome de novo substitui a expressão. |
| `policy-statement` | `<nome>`  | Cria ou edita uma política e entra nela. |
| `no`    | `<declaração>` | Remove uma lista, uma community, um conjunto de large ou extended communities, um as-path ou uma política, com tudo o que ela tem dentro. |

**Extended community.** O primeiro campo é um ASN ou um endereço IPv4. Com ASN de até 65535, o valor vai até 4294967295; com ASN maior ou com endereço, até 65535.

**Nomes.** Um nome, de lista, community, as-path, política ou term, tem letras, números, `.`, `_` e `-`, começa por letra ou número e tem até 32 caracteres.

**Expressão de AS-path.** O `_` é a regra do roteamento: qualquer fronteira (começo, fim, espaço ou vírgula), não um sublinhado. Uma expressão que não compila é recusada na hora.

# Dentro de `prefix-list <nome>`

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `<rede>` | endereço/tamanho | Põe a rede na lista. IPv4 e IPv6 podem ficar na mesma lista. Os bits de host têm de ser zero: `10.0.0.1/8` é recusado. |
| `no`    | `<rede>`  | Tira a rede da lista. |


:::info
**Uma rede numa lista casa só com ela mesma**, com aquele tamanho exato. `203.0.113.0/24` na lista não casa `203.0.113.128/25`. Para casar também os mais específicos, use `from route-filter` no term (veja [policy-options: as condições from](/s/wiki/doc/policy-options-as-condicoes-from-GMkU3BNf1C)).

:::

# Dentro de `policy-statement <nome>`

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `term`  | `<nome>`  | Cria ou edita um term e entra nele. Os terms são avaliados **na ordem em que foram criados**, não pela ordem do nome. |
| `default-action` | `accept` ou `reject` | O que a política faz com a rota que nenhum term decidiu, no lugar do padrão de onde ela é aplicada. Digitar de novo substitui. |
| `no`    | `term <nome>` | Remove o term inteiro. |

# Próximo passo

* [policy-options: as condições from](/s/wiki/doc/policy-options-as-condicoes-from-GMkU3BNf1C) — o que escrever dentro do term
