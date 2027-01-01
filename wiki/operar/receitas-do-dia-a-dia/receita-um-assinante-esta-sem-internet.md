# Receita: um assinante está sem internet

Esta receita separa um problema do CGNAT de um problema de rede, planta ou CPE (o roteador do cliente).

# Passo a passo


1. **Pergunte pelo assinante:**

   ```
   show cgnat subscriber 100.64.3.19
   ```
2. **Compare com a tabela:**
   
   | O que respondeu | O que quer dizer | O que fazer |
   |-----------------|------------------|-------------|
   | `not inside any configured pool` | nenhum prefixo de dentro de pool cobre esse IP | confira o prefixo do pool |
   | bloco e portas, com `sessions 0` | traduz, mas nada passa | rode `show cgnat drops` (passo 3) |
   | bloco cheio     | o bloco de portas esgotou | aumente `max-blocks` ou use um `block-size` maior |
   | tudo normal     | o problema não é o CGNAT | olhe roteamento, planta, CPE |
3. **Se nada passa, veja os descartes:**

   ```
   show cgnat drops
   ```
   
   | Descarte | O que quer dizer |
   |----------|------------------|
   | `no pool for source address` | o prefixo de dentro do pool está errado |
   | uRPF     | a origem não roteia de volta (o **uRPF** descarta pacotes cuja origem não tem rota de volta pela mesma interface) |
4. **Cheque o bypass.** Veja se o prefixo dele não caiu numa lista de `bypass source`. Nesse caso ele sai sem tradução e não aparece consumindo bloco.

# Ver também

* [Receita: testar se a caixa alcança um destino](/s/wiki/doc/receita-testar-se-a-caixa-alcanca-um-destino-QmRjkgyMRr)
* [Quando o bloco de um assinante enche](/s/wiki/doc/quando-o-bloco-de-um-assinante-enche-kb1sJTtCKx)
