# Route-maps: a política em si

Esta página explica como escrever uma route-map e o que a caixa confere nela. Uma **route-map** é a política que decide quais rotas passam e o que muda nelas.


:::info
**Em poucas palavras:** uma route-map é uma lista de cláusulas numeradas. Cada uma tem `match` (a quais rotas se aplica) e `set` (o que muda). A primeira que casa decide. A caixa recusa `deny` com `set` e `set local-preference` sem número, e avisa `permit` sem `match` e cláusulas que nenhuma rota alcança.

:::

# Exemplo completo

```
ip prefix-list PL-MEUS-BLOCOS seq 10 permit 200.150.8.0/22

route-map RM-TRANSITO-OUT permit 10
 match ip address prefix-list PL-MEUS-BLOCOS
 set as-path prepend 65000 65000
exit
route-map RM-TRANSITO-OUT permit 20
exit

router bgp 65000
 address-family ipv4 unicast
  neighbor 200.150.0.2 route-map RM-TRANSITO-OUT out
 exit-address-family
 exit
```


1. A prefix-list `PL-MEUS-BLOCOS` nomeia o bloco `200.150.8.0/22`.
2. A cláusula 10 casa esse bloco e acrescenta o AS 65000 duas vezes ao caminho (prepend), para torná-lo menos preferido.
3. A cláusula 20 não tem `match`: libera todo o resto, sem mudar nada.
4. O vizinho `200.150.0.2` aplica a route-map no que a caixa anuncia a ele (`out`).

A primeira cláusula que casa decide; as de baixo não são consultadas. `?` e TAB dentro da cláusula listam o que `match` e `set` entendem, e completam nomes que já existem na caixa: prefix-lists, listas de AS-path, listas de comunidade, outras route-maps e vizinhos.

# O que é recusado e o que é apenas dito

| Caso | O que a caixa faz | Por quê |
|------|-------------------|---------|
| cláusula `deny` com `set` | recusa            | o `set` nunca roda — a rota foi negada; é engano toda vez |
| cláusula `permit` sem `match` | avisa             | libera tudo; pode ser o fim proposital da política ou uma política pela metade |
| `set local-preference` com valor que não é número | recusa            | o roteamento aceitaria e não ajustaria nada |
| cláusula que nenhuma rota alcança | avisa             | uma política que parece certa e não faz nada merece uma frase |

## `permit` sem `match`

Liberar tudo é um jeito comum e proposital de terminar uma política — e é também exatamente o que uma política pela metade parece. O equipamento não consegue distinguir, e ninguém consegue depois, então ele fala:

```
warning: no 'match': this permits every route. If that is meant, it is the end
    of the policy; if not, the policy is unfinished
    route-map RM-TRANSITO-OUT permit 20
```

Se era a intenção, o aviso é ruído de uma linha. Se não era, é a diferença entre uma política que filtra e uma que deixa passar tudo.

## `set local-preference` com valor que não é número

A gramática do roteamento para essa cláusula aceita **qualquer palavra**. `set local-preference banana` é aceito no prompt, passa no `commit check` e vai parar na configuração em vigor do BGP — onde não ajusta nada. A cláusula fica lá, com cara de política, sem fazer nada:

```
error: 'banana' is not a local-preference: expected 0-4294967295. FRR takes
    this statement with any word in it and then sets nothing
    set local-preference banana
```

O equipamento recusa aqui porque o roteamento não recusa em lugar nenhum. É o contrário de `maximum-paths` e `set weight`, em que o roteamento é a autoridade e recusa no `commit`: ali o equipamento só informa a faixa e deixa a recusa com quem manda.

A recusa **só sai para o que esta mudança está pedindo**. Um `set local-preference` desses que a caixa já carregava não volta a ser recusado em todo commit. Senão, uma caixa com uma linha dessas na configuração em vigor ficaria com todo commit recusado, inclusive os que não têm nada a ver com route-map — e recusar uma mudança por causa de um estado que já estava lá tranca o operador para fora do próprio equipamento.

## Cláusula que nenhuma rota alcança

Se a cláusula 10 libera tudo, a 20 nunca é consultada. Os números de sequência são seus e o equipamento não renumera nada.

Quem manda na ordem é o **número de sequência**, não a ordem em que as cláusulas foram digitadas. Inserir uma cláusula 5 depois de já existir uma 10 que libera tudo põe a nova na frente — é para isso que os números existem. O equipamento lê na mesma ordem que o roteamento e não avisa nada nesse caso.

`on-match next` e `continue` mudam esse percurso: a cláusula que casa não termina a política, a leitura segue adiante. Numa route-map que tem uma dessas, o equipamento não diz mais quais cláusulas são alcançáveis: para onde a leitura vai depende de a cláusula ter casado ou não, e isso não está na configuração.

# O que não foi conferido aparece marcado

A maior parte de uma route-map continua passando direto para o roteamento. Sem marcação, quem lê a configuração não distingue o que foi conferido do que foi apenas repassado — e acaba lendo garantia nos dois:

```
route-map RM-CLIENTES permit 10
 match ip address prefix-list PL-CLIENTES
 set tag 100  <- not checked
```

A marca é só da exibição: ela não vai para a configuração salva, nem para uma revisão de rollback, nem para o roteamento. Se você copiar a tela para um arquivo e carregar de volta, ela é retirada na leitura — a tela e o arquivo não divergem.

# Como saber se deu certo

* `show running-config` mostra as route-maps como o equipamento as lê de volta, com o que não foi conferido marcado;
* `commit check` mostra os avisos sem tocar na caixa;
* `show route` mostra o que **encaminha** — se a política era para mudar o caminho, é aqui que a mudança aparece.

# Próximo passo

* [Faixa de prefixo (ge/le) e o anúncio do pool](/s/wiki/doc/faixa-de-prefixo-gele-e-o-anuncio-do-pool-wu4sAWJ2iy)
