# Comandos do VTY: operacional, configuração e mudança em massa

Esta página é o índice dos comandos da VTY: o que existe no modo operacional, o que existe no modo de configuração e como mudar muitas linhas de uma vez. Faz parte de [VTY prismash — guia de uso](/s/wiki/doc/vty-prismash-guia-de-uso-h6sDAK8Dsh).


:::info
**Em poucas palavras:** no modo operacional (`prisma>`) você olha, testa e reinicia coisas. No modo de configuração (`prisma# [edit]`) você monta a candidata e aplica com `commit`. Para trocar um valor em muitas linhas, use `replace pattern`; para trocar um nome e tudo que aponta para ele, use `rename`.

:::

# Um exemplo comentado

Uma sessão típica passa pelos dois modos:

```
prisma> ping 8.8.8.8
prisma> mtr 8.8.8.8 count 10
```

Primeiro você confere se a caixa alcança o destino (qualquer conta pode). Depois entra em configuração, troca um /30 em toda a candidata e revisa antes de guardar:

```
prisma# [edit] replace pattern "200\.150\.0\.16/30" with 200.150.0.20/30 | compare
```

O `| compare` só mostra o que mudaria. Sem ele, a troca vai para a candidata, e o `commit` aplica.

# As páginas deste assunto

| Página | O que ela responde |
|--------|--------------------|
| [Comandos do modo operacional](/s/wiki/doc/comandos-do-modo-operacional-sUOGteknQT) | Cada comando do `prisma>`: ver, monitorar, testar, limpar sessões, revisões |
| [Comandos de sistema: atualizar, reiniciar e desligar](/s/wiki/doc/comandos-de-sistema-atualizar-reiniciar-e-desligar-pjb98FLbjp) | `system upgrade`, `system dataplane restart`, `system reboot`, `system shutdown`, `start shell`, `install` |
| [Testar alcance: ping, traceroute e mtr](/s/wiki/doc/testar-alcance-ping-traceroute-e-mtr-lwIaLrxdYo) | As três sondas, seus limites e o que é recusado |
| [Comandos do modo de configuração](/s/wiki/doc/comandos-do-modo-de-configuracao-zOvsY0YDfY) | Cada bloco e comando do `[edit]`, e onde está a página de cada um |
| [Declarações que mudaram de lugar](/s/wiki/doc/declaracoes-que-mudaram-de-lugar-VhZy0ad9iO) | As formas antigas do CGNAT, das rotas estáticas, do dataplane, do NAT64 e do RADIUS |
| [replace pattern: trocar um texto em muitas linhas](/s/wiki/doc/replace-pattern-trocar-um-texto-em-muitas-linhas-WGLZXAMygs) | Trocar uma expressão em toda a candidata ou num nível, com ensaio |
| [rename: renomear e seguir as referências](/s/wiki/doc/rename-renomear-e-seguir-as-referencias-QMVyX5QzyW) | Renomear um pool, uma lista, uma route-map, um peer-group ou uma interface |

# Ver também

* [VTY prismash — guia de uso](/s/wiki/doc/vty-prismash-guia-de-uso-h6sDAK8Dsh): a página que reúne este assunto
* [Comandos show](/s/wiki/doc/comandos-show-YlNji1X5W4): tudo que a caixa mostra
