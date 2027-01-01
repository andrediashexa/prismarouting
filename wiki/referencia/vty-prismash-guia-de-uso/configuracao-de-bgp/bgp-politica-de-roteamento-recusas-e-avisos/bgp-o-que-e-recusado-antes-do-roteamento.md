# BGP: o que é recusado antes do roteamento

Esta página lista o que a caixa recusa no BGP antes de mandar para o roteamento. São recusas de **forma**, não de funcionamento: se o vizinho vai responder não está na configuração, e a caixa não finge saber. Todas evitam a mesma coisa: uma sessão que parece certa e fica muda.


:::info
**Em poucas palavras:** sem `remote-as`, sem peer group declarado, interface que não existe ou route-map que não existe, a caixa recusa e diz o que falta. Um `call` para route-map inexistente é só aviso, porque não é perigoso.

:::

# Um exemplo

```
error: no route-map called 'RM-TRANSITO-IN' is defined, and FRR denies
    everything this statement governs until one is; define it, or write
    'route-map RM-TRANSITO-IN permit 10' to let everything through
    neighbor 200.150.0.2 route-map RM-TRANSITO-IN in
```

O motivo vem primeiro; a sentença recusada vem na última linha, inteira. A mensagem nomeia a route-map que falta e dá as duas saídas: definir a política, ou escrever a cláusula que deixa tudo passar.

# As recusas de forma

| O que você escreveu | Por que a caixa recusa |
|---------------------|------------------------|
| Um vizinho sem `remote-as` | O FRR recusa qualquer outra sentença dele. Numa sessão sem endereço o FRR aceita e deixa o vizinho parado em Idle com AS 0 para sempre, que é pior; então a recusa vale para as duas formas. |
| Uma sessão sem endereço apontada para uma interface que a caixa não tem | O FRR aceita, o vizinho fica em Idle e nada mais é dito sobre ele. |
| Um peer group que ninguém declarou | `neighbor X peer-group IX` sem o `neighbor IX peer-group` que cria o grupo. |
| Um membro cujo grupo também não tem AS | O membro herda o AS do grupo, então um vizinho sem AS próprio está certo quando o grupo tem um. O que não pode é nenhum dos dois ter. |
| `update-source` apontando para uma interface que a caixa não tem | O FRR aceita, a sessão sai de lugar nenhum e nunca sobe, e a configuração continua lendo bem. |

# Uma route-map citada e nunca definida

Esta é a recusa que evita a **sessão silenciosa**. O roteamento aceita apontar um vizinho para uma route-map que não existe: a sessão sobe, fica Established, e não carrega rota nenhuma. Três semanas depois, `show bgp summary` mostra uma sessão de pé com zero prefixos, e a configuração continua lendo perfeitamente bem: a política está lá, escrita, apontando para o nada.

A recusa vale para as três formas que foram medidas negando tudo:

* `neighbor <endereço> route-map`
* `redistribute ... route-map`
* `network <prefixo> route-map`

## O que é só aviso


:::info
`call` para uma route-map inexistente **não** é recusado, e a diferença foi medida e não deduzida: o roteamento pula uma chamada que não resolve e a cláusula segue adiante, então o prefixo continua sendo anunciado. É uma linha morta, não uma linha perigosa:

```
warning: no route-map called 'RM-COMUNIDADES' is defined; FRR skips a call it
    cannot resolve, so this line does nothing
    call RM-COMUNIDADES
```

O contrário, uma route-map definida que ninguém usa, também é só aviso. Configuração morta é desarrumação, não perigo, e é exatamente o que fica na caixa entre dois commits de quem monta a política pela política primeiro.

:::

## Numa caixa que já tem a referência


:::info
Numa caixa que **já está** nesse estado, a sentença sai como aviso e o commit passa. É de propósito: a mesma verificação roda quando a caixa carrega a configuração salva no boot, e ali ela recusaria o arquivo **inteiro**; uma caixa cuja configuração guardada tem a referência subiria sem nada. A caixa recusa o commit que **introduz** a referência; a caixa que já a tem continua podendo ser trabalhada.

:::

# Ver também

* [BGP: política de roteamento, recusas e avisos](/s/wiki/doc/bgp-politica-de-roteamento-recusas-e-avisos-8ZxM1AwphI) — a página que reúne este assunto
* [BGP: peer groups e faixas de escuta](/s/wiki/doc/bgp-peer-groups-e-faixas-de-escuta-8MiSz6rPRO) — as recusas das faixas de escuta e do `no neighbor`
