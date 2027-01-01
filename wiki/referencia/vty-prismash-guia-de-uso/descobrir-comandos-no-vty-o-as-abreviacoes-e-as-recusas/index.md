# Descobrir comandos no VTY: o ?, as abreviações e as recusas

Esta página mostra como a VTY ajuda você a achar o comando certo e o que ela recusa na hora em que você digita. Faz parte de [VTY prismash — guia de uso](/s/wiki/doc/vty-prismash-guia-de-uso-h6sDAK8Dsh).


:::info
**Em poucas palavras:** `?` lista o que vale naquele ponto, com uma descrição. TAB completa a palavra. Abreviações valem quando só servem a uma declaração. Um erro de digitação que commitaria sem fazer nada (como um nome de interface que não existe) é recusado, com a lista do que a caixa tem.

:::

# Um exemplo rápido

Você quer configurar uma interface, mas não lembra o nome. O `?` lista as que a caixa tem, com o estado de cada uma:

```
prisma# [edit] interface ?
  enp1s0  interface (up)
  enp2s0  interface (up)
  <interface>, or a name that creates one
```

Depois, dentro dela, você pode abreviar:

```
prisma# [edit] interf enp1s0
prisma# [edit interface enp1s0] no shut
prisma# [edit interface enp1s0] descr uplink da transito
prisma# [edit interface enp1s0] mt 9000
```

# As páginas deste assunto

| Página | O que ela responde |
|--------|--------------------|
| [O ? e o TAB: completar comandos, nomes e endereços](/s/wiki/doc/o-e-o-tab-completar-comandos-nomes-e-enderecos-Bp7Mz52iK7) | Como completar uma palavra, um nome, um endereço, e o que remover com `no` |
| [O que o ? lista em cada nível](/s/wiki/doc/o-que-o-lista-em-cada-nivel-KtPWtXLCSE) | A lista dentro de uma interface, as palavras que todo nível tem e os blocos do roteamento |
| [Abreviações no VTY: o que vale e o que não](/s/wiki/doc/abreviacoes-no-vty-o-que-vale-e-o-que-nao-sJU4O3PsLZ) | Quando uma abreviação é aceita, quando é recusada e onde a palavra vai inteira |
| [Recusas na hora: interface que não existe e linha do FRR](/s/wiki/doc/recusas-na-hora-interface-que-nao-existe-e-linha-do-frr-8gha4oAZJO) | O que a caixa confere enquanto você digita e no `commit`, e o que acontece no boot |

# Ver também

* [VTY prismash — guia de uso](/s/wiki/doc/vty-prismash-guia-de-uso-h6sDAK8Dsh): a página que reúne este assunto
* [Modos e prompts da VTY](/s/wiki/doc/modos-e-prompts-da-vty-oAlqKgpCd6): onde você está quando digita
