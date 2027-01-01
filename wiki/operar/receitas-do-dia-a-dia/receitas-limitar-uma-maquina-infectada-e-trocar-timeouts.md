# Receitas: limitar uma máquina infectada e trocar timeouts

Um host varrendo a internet consome o bloco inteiro e depois pede mais. Esta página mostra como achar o culpado, limitar e encerrar as sessões dele, e como trocar os timeouts do pool. Tudo aqui é **aplicado no lugar**.

# Limitar uma máquina infectada


1. **Ache o culpado:**

   ```
   show cgnat top
   ```

   Ele lista os assinantes mais próximos de encher o bloco, com as portas que cada um segura (por exemplo `3/512`).
2. **Limite as sessões do pool:**

   ```
   configure
    nat
     cgnat
      pool residencial
       max-sessions 2000
       max-session-rate 200
       exit
      exit
     exit
    commit
   ```

   Os limites valem para o que for criado depois: as sessões que o host já tem continuam.
3. **Encerre as sessões que ele já tem**, sem mexer na configuração. Precisa de uma conta `administrator` ou `cgnat-operator`:

   ```
   clear cgnat subscriber 100.64.3.19
   ```

   Todas as sessões daquele assinante terminam, em todos os workers, e a caixa diz quantas encerrou.

Num pool BPA, o bloco não volta na hora: fica parado pelo `block-holddown` e é liberado com o registro de liberação no log, como numa expiração comum.

# Trocar timeouts

```
configure
 nat
  cgnat
   pool residencial
    timeout udp 300
    timeout tcp-established 7440
    timeout port-holddown 120
    exit
   exit
  exit
 commit
```


:::warning
**Cuidado com** `**port-holddown**`**.** É quanto tempo uma porta liberada espera antes de ser reusada. Curto demais faz o registro de quem usava a porta se sobrepor ao do próximo dono.

:::

# Ver também

* [Quando o bloco de um assinante enche](/s/wiki/doc/quando-o-bloco-de-um-assinante-enche-kb1sJTtCKx)
* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6)
