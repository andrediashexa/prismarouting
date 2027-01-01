# Crescer o pool com parada: commit remap

Esta página traz o procedimento para crescer um pool existente, aceitando que todas as sessões dele caiam.


:::info
**Em poucas palavras:** meça com `commit check`, marque uma janela, aplique com `commit remap` e confirme num assinante real. Os CPEs reconectam sozinhos em segundos, mas conexões longas se perdem.

:::

Aceite este caminho quando o pool é pequeno, a janela está acordada, ou o [segundo pool](/s/wiki/doc/crescer-sem-parada-um-segundo-pool-ngEczHqcpH) não pode ser arranjado.


:::warning
Toda sessão do pool termina, não graciosamente, não após um timeout, mas **no instante do commit**.

:::

# Passo a passo


1. Rode `commit check` (ou `commit`) e leia a contagem. Registre no chamado (veja [Medir antes: commit check](/s/wiki/doc/medir-antes-commit-check-31KKbAlGvr)).
2. Escolha uma janela e avise.
3. Aplique:

   ```
   commit remap
   ```
4. Confirme no pacote, não na configuração:

   ```
   show cgnat subscriber <endereço-que-você-conhece>
   ```

   Verifique que ele segura o bloco que a nova definição prevê.

Os assinantes reconectam sozinhos (um CPE reabre as sessões em segundos), mas o que era longo, como uma VPN, uma sessão SSH ou um download, se foi.

# Numa caixa que forma par com outra


:::info
**Numa caixa que forma par com outra** (um endereço de serviço em `vrrp`), qualquer mudança de mapeamento feita numa só delas deixa as duas mapeando os assinantes de forma diferente, e o `commit` recusa também por isso até ouvir `commit diverge`. É o esperado: as duas caixas não recebem o `commit` no mesmo instante. Faça a mesma mudança na outra logo em seguida e confira com `show cgnat ha`; o procedimento está em [Alta disponibilidade](/s/wiki/doc/alta-disponibilidade-Zc1pBKocic).

:::

# Como saber se deu certo

* `show cgnat subscriber <endereço-que-você-conhece>` mostra o bloco que a nova definição prevê.
* `show cgnat pool` mostra a definição nova.
* `show cgnat history` registra a mudança com o operador que a fez.

# Próximo passo

[Crescer sem parada: um segundo pool](/s/wiki/doc/crescer-sem-parada-um-segundo-pool-ngEczHqcpH)
