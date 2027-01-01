# show traffic by-set: o tráfego por conteúdo

Esta página mostra como ver quanto do tráfego é de cada conteúdo (YouTube, Netflix e outros). Use para planejar cache, peering ou trânsito.


:::info
**Em poucas palavras:** o cliente da API define os conjuntos de prefixos (`SetPrefixSets`). A caixa soma os bytes de download e de upload de cada conjunto, nas interfaces do CGNAT, antes da tradução. O que não está em nenhum conjunto aparece como `other`, e as partes somam 100%.

:::

# Exemplo

```
prisma> show traffic by-set
traffic by set (CGNAT interfaces, counted before translation)
  set                      prefixes        down   share          up   share
  YouTube                      3200      3.0 TB   71.4%      1.0 GB    8.7%
  Netflix                      2100      1.0 TB   23.8%    500.0 MB    4.3%
  other                                200.0 GB    4.8%     10.0 GB   87.0%
  down = the packet's source is in the set, up = its destination is;
  bytes from the IP header on, since the sets were loaded
```

# Como ler

| Coluna | O que significa |
|--------|-----------------|
| `set`  | O nome do conjunto; `other` é o que não está em nenhum |
| `prefixes` | Quantos prefixos o conjunto tem |
| `down` | Bytes de download: a **origem** do pacote está no conjunto |
| `up`   | Bytes de upload: o **destino** do pacote está no conjunto |
| `share` | A parte daquele conjunto no total de cada sentido |

Os bytes contam a partir do cabeçalho IP, desde que os conjuntos foram carregados.

# Como a caixa conta

* Cada conjunto tem um nome e seus prefixos IPv4 e IPv6.
* Para cada pacote que passa pelas interfaces onde o CGNAT roda, a caixa vê em qual conjunto está o endereço **do outro lado**: a origem para o que chega (download), o destino para o que sai (upload). Depois soma os bytes.
* A conta acontece antes de o CGNAT trocar um endereço.
* Quando dois conjuntos se sobrepõem, vale o prefixo mais longo.

# O que é guardado

* A caixa **guarda o último envio aceito** e o recarrega sozinha depois de um restart do dataplane ou de um reboot, e registra um evento (`prefix sets restored ...`).
* Um `SetPrefixSets` vazio desliga a contagem e apaga o que foi guardado.
* Os contadores só crescem desde que os conjuntos foram carregados. As taxas e as janelas (1 h, 24 h, 7 dias) são de quem lê.
* A caixa **não** guarda nada por assinante, nem registro de fluxo.
* Os conjuntos ficam na memória do dataplane: um reinício do dataplane os perde, e quem os enviou precisa enviar de novo.
* Sem conjuntos carregados, a caixa diz `no prefix sets loaded`, e nenhum pacote passa por esse trabalho.

# Ver também

* [Os demais comandos show](/s/wiki/doc/os-demais-comandos-show-b6vWjcm9Gh) — o roteiro destas páginas
