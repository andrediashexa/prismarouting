# O que cada mudança move

Esta página lista, ajuste por ajuste, o que acontece com os assinantes de um pool quando você muda a configuração dele. Consulte antes de qualquer mudança em produção.


:::info
**Em poucas palavras:** prefixos, `block-size`, `ports`, `policy`, `mode`, listas de prefixos, `reserve`, `vrf` e `outside-vrf` **reconstroem o pool** e encerram suas sessões. Timeouts, ALGs, `filter`, limites, forwards e afins são aplicados no lugar, sem derrubar ninguém.

:::

# Mudanças que re-mapeiam ou reconstroem o pool

| Mudança | O que se move |
|---------|---------------|
| acrescentar ou remover um prefixo público | o divisor muda: **todos** os assinantes |
| mudar `block-size` | blocos por endereço mudam: quase todos. Ficam parados só os cujo bloco começa na mesma porta |
| mudar `ports` | igual ao tamanho de bloco |
| mudar `policy` | `interleaved` e `blocked` dividem o índice de formas diferentes: **todos** |
| mudar `mode` | `deterministic` e `bpa` não são o mesmo mapeamento (veja o aviso abaixo) |
| acrescentar ou remover prefixo **inside** | muda o índice de todo endereço depois dele |
| trocar a `prefix-list-inside` ou a `prefix-list-outside` do pool, ou mudar uma entrada da lista que ele usa | o mesmo que digitar os prefixos (veja abaixo) |
| mudar `reserve` | a capacidade que a fórmula pode usar muda (veja abaixo) |
| mudar `vrf` ou `outside-vrf` | **nenhum assinante se move**, e mesmo assim toda sessão do pool termina |

Detalhes que importam:

* `**mode**` é a única mudança de mapeamento que o `commit` **não** recusa. A conta só é feita quando o pool em vigor e o novo são os dois determinísticos, então trocar o modo é aplicado sem o aviso de `commit remap`.
* **Listas de prefixos:** o que conta é o conjunto de endereços que a lista resolve. Se ele muda, o pool é reconstruído, e num pool determinístico o `commit` faz a conta e pede `commit remap`. `show configuration compare` mostra, embaixo de cada pool afetado, os conjuntos novos.
* `**reserve**`**:** com `interleaved`, **ninguém se move**: só perdem o bloco os assinantes acima da nova capacidade. Com `blocked`, o divisor é a contagem de blocos, e quase todos se movem. Nos dois casos é mudança de capacidade e pede `commit remap`.
* `**vrf**` **e** `**outside-vrf**`**:** a aritmética não muda, então o `commit` não pede `commit remap`, mas o pool é reconstruído.

# Mudanças aplicadas no lugar

Timeouts, ALGs, `filter`, `max-blocks`, `initial-allocation`, `block-stride`, `tcp-mss`, limites por assinante, `utilisation-alarm`, forwards e bypass: **nada** se move. São ajustes aplicados no lugar, num pool carregando tráfego.

# Em pool dinâmico não existe a recusa


:::warning
**Em pool dinâmico (**`**mode bpa**`**) o** `**commit**` **não avisa.** A contagem de quem se move só faz sentido onde o bloco é uma fórmula. Num pool `mode bpa`, mudar prefixo, tamanho de bloco, faixa de portas, política, VRF ou modo reconstrói o pool do mesmo jeito: toda sessão dele termina no instante do `commit`. Mas o `commit` passa sem pedir `commit remap` e sem imprimir conta nenhuma.

:::

Os blocos que o pool segurava são liberados com um `natEvent 17` cada, carimbado no instante da mudança, então o log continua fechado. Trate a mudança como a parada que ela é:


1. marque uma janela e avise;
2. aplique;
3. rode `show cgnat blocks` para ver os blocos voltando a ser alocados.

# Próximo passo

[Medir antes: commit check](/s/wiki/doc/medir-antes-commit-check-31KKbAlGvr)
