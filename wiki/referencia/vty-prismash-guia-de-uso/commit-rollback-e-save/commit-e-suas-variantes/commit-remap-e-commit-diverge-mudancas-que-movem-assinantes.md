# commit remap e commit diverge: mudanças que movem assinantes

Esta página explica as duas travas do `commit` ligadas ao mapeamento de assinantes: `commit remap` (a mudança move quem já está conectado) e `commit diverge` (a mudança deixa esta caixa diferente do par de HA). As duas transformam um acidente silencioso numa decisão explícita.


:::info
**Em poucas palavras:** o `commit` comum recusa uma mudança que move assinantes e mostra quantos. Se é isso mesmo, digite `commit remap`. Numa caixa com `vrrp`, o `commit` também recusa ficar diferente do par; se é uma etapa da sua mudança, digite `commit diverge`.

:::

# `commit remap` — a trava contra o desastre silencioso

Um `commit` comum **recusa** mudanças que alterem o mapeamento de assinantes existentes (o endereço público e o bloco de portas de cada um). Elas precisam ser pedidas pelo nome, com `commit remap`.

O motivo: esse é o pior tipo de falha possível neste equipamento. Acrescentar um prefixo público derruba **toda** a base de assinantes ao mesmo tempo, e a máquina não reporta nada de anormal — porque, do ponto de vista dela, nada de anormal aconteceu.

## Exemplo: a recusa e os números

O dataplane segura as duas definições e roda a mesma aritmética que rodaria depois. A conta é exata, não uma estimativa, e vem com dois assinantes de exemplo, de onde para onde:

```
error: this change re-maps subscribers that already have mappings
    1024 of 1024 subscribers change public address or port block; 512 hold live
    state right now
    100.64.0.5 moves from 200.150.0.17:1536-2047 to 200.150.0.33:2048-2559
    100.64.0.9 moves from 200.150.0.17:2048-2559 to 200.150.0.34:1536-2047
    every session on this pool ends when it is applied. Past answers stay
    resolvable - the configuration trail records which definition was in force
    - but the subscribers do not.
    if that is what you mean, type: commit remap
```

Registre esse primeiro número no chamado de mudança: é quantos clientes vão ligar.

Quais campos do pool remapeiam está em [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6).

# `commit diverge` — quando a caixa faz par com outra

Numa caixa que **sustenta um endereço de serviço com um par** — quer dizer, que tem `vrrp` numa interface —, o `commit` confere a candidata contra a configuração do par, aquela que você copiou para `/etc/prisma-routing/peer.conf`. Ele **recusa** uma mudança que faria as duas mapearem assinantes de formas diferentes:

```
error: this change maps subscribers differently from the peer
    this box stands for a service address with another one, so a takeover would
    translate them there
error: pool 'business' is on this box and not on the peer, so after a failover
    its subscribers are translated by nothing at all
    nat / cgnat / pool business
    a takeover would put subscribers on blocks the other box never used, and
    neither box would log anything unusual, because nothing unusual happened to
    either of them
    if that is what you mean, type: commit diverge
```

**Por que é recusa e não aviso.** Em modo determinístico o mapeamento é função da configuração. Duas caixas com o mesmo pool concordam sem trocar um byte. Duas caixas com pools diferentes **falham em silêncio**: o failover passa a mapear assinantes para blocos que a outra caixa nunca usou, e as duas registram um dia perfeitamente normal. Não existe sintoma para notar depois.

**Por que existe a palavra que passa por cima.** Duas caixas não se commitam no mesmo instante. Toda ampliação de capacidade correta diverge o par entre o primeiro commit e o segundo. Uma recusa sem saída dispararia em todo procedimento certo, e a saída viraria "parar de copiar a configuração do par", que remove a conferência em vez da divergência. `commit diverge` é você dizendo que sabe, e o commit segue.

**Numa caixa que não faz par, nada disso acontece.** Sem `vrrp` em interface nenhuma, um `peer.conf` ali é material de comparação e nada mais: a caixa **avisa** sobre a diferença e aplica, como sempre fez. Nenhum arquivo em `/etc` cria um relacionamento que a configuração não declara.

# Próximo passo

* [commit cutoff: o prefixo que carrega a sua sessão](/s/wiki/doc/commit-cutoff-o-prefixo-que-carrega-a-sua-sessao-Ntx9Q6orD4)
