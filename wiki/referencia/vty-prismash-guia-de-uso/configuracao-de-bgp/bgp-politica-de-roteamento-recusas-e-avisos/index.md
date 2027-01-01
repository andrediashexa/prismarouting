# BGP: política de roteamento, recusas e avisos

Esta página reúne o que decide o que uma sessão BGP carrega (a política de roteamento) e o que a caixa recusa ou avisa antes de mandar a configuração para o roteamento. Ela faz parte de [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ).


:::info
**Em poucas palavras:** escreva a política em `policy-options` e aplique com `neighbor <vizinho> import` ou `export`. As route-maps do próprio roteamento também são aceitas. A caixa **recusa** o que deixaria uma sessão muda em silêncio (vizinho sem AS, route-map que não existe) e **avisa** o que é arriscado mas pode ser de propósito (eBGP sem `maximum-prefix`).

:::

# Um exemplo completo

Rejeitar, na entrada do trânsito, um prefixo de outro AS:

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list OUTRO-AS
prisma# [edit policy-options / prefix-list OUTRO-AS] 198.51.100.0/24
prisma# [edit policy-options / prefix-list OUTRO-AS] exit
prisma# [edit policy-options] community NOSSA members 65000:100
prisma# [edit policy-options] policy-statement DO-TRANSITO
prisma# [edit policy-options / policy-statement DO-TRANSITO] term sem-outro-as
prisma# [edit policy-options / policy-statement DO-TRANSITO / term sem-outro-as] from prefix-list OUTRO-AS
prisma# [edit policy-options / policy-statement DO-TRANSITO / term sem-outro-as] then reject
```

E aplicar na família de endereço:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export PARA-O-TRANSITO
 exit-address-family
```

O term `sem-outro-as` rejeita `198.51.100.0/24`; todo o resto que nenhum term decide é **aceito**, como no Junos.

# Onde está cada assunto

| Página | O que ela responde |
|--------|--------------------|
| [BGP: policy-options numa sessão](/s/wiki/doc/bgp-policy-options-numa-sessao-EQbGptPWUD) | O resumo de `policy-options` para o BGP, como aplicar e como conferir |
| [BGP: a mesma política exportada para OSPF e IS-IS](/s/wiki/doc/bgp-a-mesma-politica-exportada-para-ospf-e-is-is-neyFS1SHSl) | Usar `policy-options` para redistribuir no IGP |
| [BGP: route-maps e listas do roteamento](/s/wiki/doc/bgp-route-maps-e-listas-do-roteamento-lWsFWPBkOH) | A forma do próprio roteamento, e o que o `prismash` confere nela |
| [BGP: o que é recusado antes do roteamento](/s/wiki/doc/bgp-o-que-e-recusado-antes-do-roteamento-jckVLsnrky) | Vizinho sem AS, grupo inexistente, route-map que não existe |
| [BGP: aviso de sessão eBGP sem maximum-prefix](/s/wiki/doc/bgp-aviso-de-sessao-ebgp-sem-maximum-prefix-aeLyySgqNh) | Por que a caixa avisa, e quando o aviso não sai |

# Ver também

* [Configuração de BGP](/s/wiki/doc/configuracao-de-bgp-9wJnuicEDZ) — a página que reúne este assunto
* [Política de roteamento](/s/wiki/doc/politica-de-roteamento-policy-options-DULDDxEALE) — a referência completa de `policy-options`
