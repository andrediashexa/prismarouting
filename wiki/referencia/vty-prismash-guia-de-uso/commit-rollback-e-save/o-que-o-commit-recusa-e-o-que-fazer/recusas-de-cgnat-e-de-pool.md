# Recusas de CGNAT e de pool

Estas recusas aparecem quando o CGNAT ou um pool está incompleto ou contraditório. Em todas, nada é aplicado.

# `cgnat logging enable: UDP export has no collector`

**O que quer dizer:** o log está ligado e não há para onde mandar. Uma caixa nesse estado parece registrar tudo e não entrega nada — e o registro é justamente o que precisa existir um ano depois.

**O que fazer:** acrescente `logging udp <coletor> src <origem>` dentro de `nat` > `cgnat`, ou exporte por TCP com `logging tcp <coletor>`, no mesmo nível.

Repare onde isso é recusado: **aqui**, e não no dataplane. Recusado lá, o resto da mudança já teria sido aplicado.

# `pool '<nome>': no prefix-inside` / `no prefix-outside`

**O que quer dizer:** um pool sem um dos dois lados não traduz nada. Não é um ajuste que se completa depois: um pool assim aceito seria um pool que existe e não serve.

**O que fazer:** a recusa diz qual dos dois falta e mostra a instrução que o completa:

```
error: pool 'RFC6598': no prefix-inside and no prefix-outside
    e.g. 'prefix-inside 100.64.0.0/10', 'prefix-outside 203.0.113.0/28'
```

São os **prefixos do pool** — quem chega (`prefix-inside`) e para onde é traduzido (`prefix-outside`) —, não o papel da interface (`interface <nome> inside|outside`), que é outra coisa. Até a versão 0.148.2 a mensagem dizia `inside and outside required`.

# `pool '<nome>' would be refused`

**O que quer dizer:** o dataplane olhou a definição inteira — tamanho de bloco, sobreposição de prefixo, capacidade, e se a faixa pública colide com um endereço local — e disse que não.

**O que fazer:** leia a linha seguinte. Ela traz o motivo do dataplane, nas palavras dele.

# `block-stride applies to bpa pools only, not to pool <nome>`

**O que quer dizer:** o pool está em `mode deterministic` e tem `block-stride`, que só vale em BPA.

O `block-stride` diz a que distância fica o **segundo** bloco de um assinante que encheu o primeiro, contada ao longo dos blocos **mapeados** do endereço público dele. Num pool `deterministic` o bloco a mais não sai dali: sai da **reserva**, que é um conjunto à parte com regra própria de escolha. É um bloco livre da reserva no próprio endereço do assinante, se a fatia daquele worker tiver um; senão, qualquer bloco livre que a fatia daquele worker tenha na reserva, em qualquer endereço (veja [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6)). Esse caminho nunca passa pelos blocos mapeados, e por isso o `block-stride` nunca é lido ali — em nenhum tamanho, e em nenhuma máquina.

**O que fazer:** a recusa mostra as duas linhas em conflito, o `mode` e o `block-stride`. Qualquer uma resolve, e a escolha é sua: tire o `block-stride`, ou ponha o pool em `mode bpa`.

É a mesma simetria da `reserve`, que só existe em pool determinístico: cada um dos dois ajustes pertence a um modo só, e o equipamento prefere dizer isso a guardar um ajuste que nunca teria efeito. Um pool que **era** dinâmico, tinha `block-stride` e passa a `deterministic` cai exatamente aqui. Essa é a hora de ficar sabendo o que ele está perdendo, não meses depois, olhando uma tela que promete uma distribuição que a caixa não faz.

## Arquivo salvo por uma versão anterior

Um arquivo antigo pode ter os dois no mesmo pool, porque a combinação era aceita e o `block-stride` simplesmente nunca valia ali.

* **No boot a caixa não recusa esse arquivo.** Ela sobe o pool sem o `block-stride`, exatamente como ele já rodava, e deixa no log do boot a linha `note: block-stride <n> dropped from pool <nome>`. O próximo `save` grava o arquivo sem a linha.
* **Um** `**rollback**` para uma revisão que ainda tem os dois carrega a revisão na candidata e não aplica nada, como qualquer `rollback`. É o `commit` seguinte que cai na recusa acima.
* Numa caixa que subiu por esse caminho, o pool já está rodando **sem** o `block-stride`. Então o que esse `commit` recusa é a linha acrescentada a um pool que fica onde está, e não um pool novo.

A diferença entre o boot e o prompt é deliberada. No boot ninguém está olhando, e uma caixa que sobe sem pool nenhum por causa de um ajuste que nunca teve efeito é um preço que ninguém pediu para pagar.

# Ver também

* [O que o commit recusa, e o que fazer](/s/wiki/doc/o-que-o-commit-recusa-e-o-que-fazer-TphElCCkRE) — todas as mensagens
