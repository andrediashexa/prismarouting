# Memória do CGNAT: como a caixa calcula

Esta página explica quanta memória o CGNAT recebe, como escolher esse número e a conta que a caixa faz a cada boot para reservar as hugepages.


:::info
**Em poucas palavras:** o que decide a memória é o número de sessões abertas ao mesmo tempo, não o de assinantes. Cerca de 300 bytes por sessão: 20 milhões de sessões pedem uns 6 GB.

:::

# Onde fica a memória do CGNAT

A cada boot, o `prisma-routing-tune` decide quantas páginas de 1 GB (hugepages) o kernel reserva para o VPP (o motor do dataplane). É memória que sai do Linux e fica dedicada ao dataplane.

Dentro dela fica o **heap principal**, que é a memória do CGNAT: todas as sessões, as duas tabelas de sessão e os registros de assinante moram ali.

# Dando ao CGNAT uma memória sua

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] memory 8
prisma# [edit nat / cgnat] exit
prisma# [edit nat] exit
prisma# [edit] commit
```

O `commit` diz quantas sessões esse número comporta e que ele **vale a partir do próximo reboot**: a memória é reservada pela linha de comando do kernel, e até lá o dataplane tem a que tinha no boot. Dê `save` e reinicie na sua janela. `no memory` volta para a estimativa.

## Como escolher o número

O que decide é o número de **sessões** abertas ao mesmo tempo, não o de assinantes. Medido: cerca de 300 bytes por sessão com milhões delas, e menos de 1 KB por assinante.

* 200 mil assinantes com 100 sessões cada são 20 milhões de sessões: uns **6 GB**.
* Com 300 sessões cada: uns 17 GB.

`show cgnat memory` mostra o tamanho do heap, quanto está em uso, quantas sessões ainda cabem, quantas foram recusadas por falta de memória e se o número dado já está em vigor.

# A conta das hugepages


1. **A memória do CGNAT.** O número que você deu. Sem ele, uma estimativa: `PRISMA_SUBSCRIBERS` × 13,5 KB, arredondado para GB, no mínimo 1. Com o padrão de 200000 dá **3 GB**, umas 45 sessões por assinante.
2. **Buffers de pacote.** 1 GB para cada 4 workers, arredondando para cima, no mínimo 1. Numa máquina de 8 núcleos, 1 fica para o sistema e 7 viram workers: **2 GB**.
3. **Folga.** **1 GB**, fixo, para o resto da memória física do VPP.
4. **O desejado** é a soma. Com 8 GB dados: 8 + 2 + 1 = **11 GB**.
5. **O teto pela RAM da máquina.** O Linux, o Docker e o FRR ficam fora das hugepages, com `máx(2, RAM ÷ 4)` GB. A RAM entra em GB inteiros, arredondada para baixo: uma VM de "16 GB" mostra uns 15,6, que viram 15. Então ficam 3 GB para o sistema, o teto é 12, e a caixa reserva **mín(11, 12) = 11 GB**.
6. **O heap** é o reservado, menos os buffers, menos a folga: 11 − 2 − 1 = **8 GB**, exatamente o que foi dado.

**Não há mais teto de 2 GB no heap.** Esse teto segurava qualquer caixa em uns 10 milhões de sessões, fosse qual fosse a RAM.

| RAM da VM | Memória do CGNAT pedida | Reservado | Heap do CGNAT | Sessões, cerca de |
|-----------|-------------------------|-----------|---------------|-------------------|
| 8 GB      | estimativa (3 GB)       | 5 GB      | 2 GB          | 6 milhões         |
| 16 GB     | 8 GB                    | 11 GB     | 8 GB          | 27 milhões        |
| 32 GB     | 16 GB                   | 19 GB     | 16 GB         | 56 milhões        |

Quando o teto corta o desejado, o log do ajuste avisa quantos GB faltaram. Abaixo de 2 GB a caixa não reserva nada e sobe no perfil conservador, que funciona mas não tem desempenho.

# Memória por estrutura

| Estrutura | Dimensionamento | Ordem de grandeza |
|-----------|-----------------|-------------------|
| Bitmap de portas | `block-size` bits por assinante ativo | 64 bytes com blocos de 512 → \~13 MB para 200 mil assinantes |
| Sessões   | Um pool e duas tabelas por worker | \~300 bytes por sessão, medido com 2 milhões de sessões |
| Posse de bloco (modo dinâmico) | 4 bytes por bloco, por fatia de worker |                   |

A tabela de sessões é ajustada com:

```
nat
 cgnat
  session-table buckets <n> memory <MB>
  exit
 exit
```

O padrão é 16 mil buckets. **O número de** `**memory**` **não dimensiona nada:** as tabelas, como todas as sessões, ficam no heap principal do dataplane, e é esse heap que enche.

# Quando o heap enche

A caixa **recusa a sessão nova e conta**, e o dataplane continua de pé: as sessões que já existem seguem traduzindo. O contador aparece como `no memory for a new session`. Antes disso o dataplane caía inteiro, levando todos os assinantes junto.

# Como saber se deu certo

Depois do reboot, `show cgnat memory` diz que o número dado já está em vigor e mostra quantas sessões ainda cabem.

# Ver também

* Volte para [Núcleos e memória: o que o dataplane usa](/s/wiki/doc/nucleos-e-memoria-o-que-o-dataplane-usa-qUuifj8ydO)
