# policy-options: rotas entre VRFs (vrf-import)

Esta página mostra como uma VRF recebe rotas de outra VRF, ou da tabela default, filtradas por uma política. Uma **VRF** é uma tabela de rotas separada dentro da mesma caixa, como um roteador virtual para um cliente ou um serviço.


:::info
**Em poucas palavras:** `vrf-import <vrf> policy <política>` dentro do `router bgp ... vrf <nome>`. Só entra o que um term aceitou. Uma política por família de endereço; para tratar cada origem de um jeito, use `from source-vrf`.

:::

# Um exemplo comentado

Dentro do `router bgp <asn> vrf <vrf>` (ou do `router bgp <asn>`, que é a tabela default), na família de endereço:

```
router bgp 65000 vrf red
 address-family ipv4 unicast
  vrf-import svc policy LEAK
  vrf-import default policy LEAK
 exit-address-family
 exit
```

A VRF `red` passa a receber as rotas BGP da VRF `svc` e da tabela default que a política `LEAK` aceita, com os `set` dela.

# Os comandos

| Comando | O que faz |
|---------|-----------|
| `vrf-import <vrf>\|default policy <política>` | A VRF recebe as rotas que a política aceita, com os `set` dela. O que nenhum term aceitou fica de fora. |
| `vrf-import <vrf>\|default` | Importa tudo, sem política, numa família que ainda não tem política. |
| `no vrf-import <vrf>\|default` | Desfaz. A política sai junto com a última importação da família. |

# Regras

**Uma política por família de endereço.** O roteamento aplica a mesma política a todas as VRFs que uma família importa. Por isso é recusada uma segunda política na mesma família, e também uma importação sem política numa família que já tem uma. Para tratar cada origem de um jeito, use `from source-vrf` nos terms. Vale para IPv4 e IPv6, cada família com a sua.

**O que a política pode mudar.**

* Aceita: `set local-preference`, `set community`, `set large-community`, `set med`, `set metric`, `set origin` e `set weight`.
* Recusa `set next-hop`: o próximo salto é o da VRF de origem, e é por ele que o tráfego vai.
* Recusa `set extended-community`: os route targets são o que o próprio roteamento usa para importar.
* Recusa `from neighbor`: a rota importada vem de uma VRF, não de um vizinho; quem diz qual é a VRF é `from source-vrf`.

**Nada de** `**rd**` **nem** `**route-target**`**.** O roteamento os escolhe sozinho para esse tipo de importação.

**A VRF do Linux vem de** `**vrf <nome> table <n>**`**.** A VRF do roteamento precisa de uma VRF do Linux com o mesmo nome. Declare-a com `vrf red table 10`, na mesma tabela do `vrf 10` das interfaces dela (veja [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ)).

**As VRFs da própria caixa.** A `prisma-bp`, e qualquer VRF cujo nome comece por `prisma-`, é da própria caixa: nenhuma rota entra nela nem sai dela, nem por `vrf-import` nem pelo `import vrf` do roteamento digitado à mão.

# A sub-rede conectada também atravessa

Quando a VRF de origem tem `redistribute connected` e a outra a importa, o roteamento instala essa rota no Linux apontando para a própria VRF de origem, sem próximo salto. Desde a 0.149.0, a caixa leva essa rota para o plano de dados por conta própria: a VRF que importa passa a procurar o destino na tabela da VRF de origem.

Não há nada a configurar. Cada rota levada aparece uma vez no journal, com o nome das VRFs:

```
prisma-routing-leaks: 10.10.0.0/24 in svc, through red (VPP table 30, a lookup in table 10): installed
```

Ela sai sozinha quando a importação é desfeita, e volta sozinha depois de um reinício do plano de dados.


:::info
Até a 0.148.16, a rota existia no BGP e no Linux, mas não no plano de dados, e um host da sub-rede conectada não era alcançado pela outra VRF.

:::

# Como saber se deu certo

* `show policy` mostra `vrf-import` na linha `applied:` da política.
* `test policy <política> rib <prefixo> vrf <origem> at vrf-import` simula a importação de uma rota que a caixa tem (veja [policy-options: simular com test policy](/s/wiki/doc/policy-options-simular-com-test-policy-ne6lFB4zDz)).

# Ver também

* [policy-options: onde a política é aplicada e como conferir](/s/wiki/doc/policy-options-onde-a-politica-e-aplicada-e-como-conferir-JXcsifDmJc) — a página que reúne este assunto
* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — o BGP numa VRF
