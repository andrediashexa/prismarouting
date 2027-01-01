# Medir antes: commit check

Esta página mostra como saber, antes de aplicar, quantos assinantes de um pool determinístico uma mudança vai mover.


:::info
**Em poucas palavras:** `commit check` faz a conta exata sem tocar no equipamento. O `commit` comum recusa a mudança mostrando a mesma conta. O primeiro número da conta é o número de clientes que vão ligar: registre no chamado.

:::

# Medir


1. Faça a mudança e, em vez de `commit`, rode `commit check`:

   ```
   configure
    nat
     cgnat
      pool residencial
       prefix-outside 45.170.16.0/26
       exit
      exit
     exit
    commit check
   ```
2. Leia o resultado. O `commit check` mede sem tocar no equipamento: avisa que a mudança re-mapeia assinantes, imprime a conta e até dois assinantes de exemplo, e lembra que o `commit` vai recusar.

O `commit` comum imprime a mesma conta ao **recusar** a mudança, e só aplica quando ela é pedida pelo nome. Os dois funcionam também de dentro do bloco do pool, sem precisar sair dele.

# A conta não é estimativa

O dataplane segura as duas definições e roda a mesma aritmética que rodaria depois. Ele responde:

* quantos assinantes se movem;
* quantos têm estado vivo naquele instante;
* para onde dois deles vão.

Um assinante que a definição nova não atende mais conta como movido. O exemplo diz que ele passa a ser atendido por bloco nenhum: é a mesma parada para o cliente e pior para você, porque nada vai registrá-lo.

# A recusa do commit

Ao `commit` comum, a recusa é esta:

```
error: this change re-maps subscribers that already have mappings
    1024 of 1024 subscribers change public address or port block; 61 hold live
    state right now
    100.64.0.0 moves from 200.150.0.16:1024-1535 to 45.170.16.0:1024-1535
    100.64.0.1 moves from 200.150.0.17:1024-1535 to 45.170.16.1:1024-1535
    every session on this pool ends when it is applied. Past answers stay
    resolvable - the configuration trail records which definition was in force
    - but the subscribers do not.
    if that is what you mean, type: commit remap
```


:::info
A diferença entre um operador que ouve *"isso muda o mapeamento"* e um que lê a linha acima é saber o que está prestes a fazer.

Registre esse primeiro número no chamado de mudança: **é o número de clientes que vão ligar.**

:::

# Próximo passo

[Pool dinâmico: a capacidade é por worker](/s/wiki/doc/pool-dinamico-a-capacidade-e-por-worker-HyZamHyZeh)
