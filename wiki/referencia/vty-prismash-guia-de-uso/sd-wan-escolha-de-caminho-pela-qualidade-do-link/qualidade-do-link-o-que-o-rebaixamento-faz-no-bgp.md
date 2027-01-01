# Qualidade do link: o que o rebaixamento faz no BGP

Esta página explica o que muda no roteamento quando um caminho é rebaixado, e por que um roteador de outro fabricante na outra ponta pode precisar de uma linha de política.


:::info
**Em poucas palavras:** as rotas aprendidas pelo caminho rebaixado ganham `local-preference` abaixo de 100; as anunciadas por ele ganham o AS repetido e a comunidade `65535:0`. Assim os dois lados preferem outro caminho, se houver.

:::

`**local-preference**` é o número que o BGP usa para escolher a saída: maior ganha, e o padrão é 100. **Prepend** é repetir o próprio AS no anúncio para o caminho parecer mais longo.

# Os caminhos rebaixados ficam em ordem

Do menos ruim para o pior:

|     | Rotas aprendidas pelo caminho | Rotas anunciadas pelo caminho |
|-----|-------------------------------|-------------------------------|
| o menos ruim | `local-preference 99`         | o AS da caixa repetido uma vez, comunidade `65535:0` |
| o seguinte | 98                            | duas vezes, `65535:0`         |

* Tudo fica abaixo do 100 padrão: um caminho bom ganha de um rebaixado, e entre dois rebaixados ganha o menos ruim.
* **Com todos os caminhos ruins, o tráfego fica no melhor deles.**
* Dois rebaixados só trocam de lugar quando o segundo está melhor que o primeiro por mais que a histerese, durante o tempo de espera.

# A comunidade `65535:0` e a outra ponta

`65535:0` é a comunidade GRACEFUL_SHUTDOWN (RFC 8326), a que pede "prefira outra rota a esta".

| Na outra ponta | O que acontece |
|----------------|----------------|
| uma caixa Prisma, ou qualquer FRR | baixa a rota para `local-preference 0` sozinha |
| outro fabricante | faz o mesmo com uma linha de política |
| um roteador que ignora a comunidade | ainda vê o AS path mais longo |


:::warning
**Um roteador de outro fabricante que ignore as duas coisas pode devolver o tráfego pelo caminho ruim**: cada ponta escolhe o caminho por onde manda.

:::

# Dois limites que você precisa conhecer

* **Num hub que aceita as filiais por uma faixa de escuta**, o rebaixamento vale só para o que o hub aprende: o BGP não tem como mudar o que se anuncia a um vizinho de uma faixa sozinho. A própria filial mede o mesmo caminho e corrige o que o hub manda de volta. A tela diz isso embaixo do caminho.
* **O rebaixamento não é configuração.** Ele é feito com route-maps que a caixa cria e que se leem no roteamento (`show bgp`), mas `show running-config` e `save` nunca os mostram, e um `commit` no meio de um rebaixamento não o desfaz.

# Próximo passo

[Qualidade do link: ver, medir o tempo e conferir](/s/wiki/doc/qualidade-do-link-ver-medir-o-tempo-e-conferir-vqLgfnBTSv)
