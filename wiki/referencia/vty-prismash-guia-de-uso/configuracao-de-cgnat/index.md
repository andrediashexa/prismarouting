# Configuração de CGNAT

Esta página mostra onde fica cada comando de CGNAT na VTY e como andar entre os níveis. É para quem vai criar ou ajustar o CGNAT de uma caixa pela linha de comando.


:::info
**Em poucas palavras:** você entra em `nat`, depois em `cgnat`. Ali ficam os pools, o registro (logging) e os timeouts. O lado de cada porta (`inside` ou `outside`) fica no bloco da própria interface.

:::

# Primeiro, os conceitos

* **CGNAT** é a tradução que põe muitos assinantes com endereço privado atrás de poucos endereços públicos.
* **Pool** é o conjunto que você define: quais endereços privados (os assinantes) saem por quais endereços públicos, e com que regras.
* **Bloco de portas** é uma faixa seguida de portas de um endereço público (por exemplo, 1024 a 1535) entregue a um assinante. Em vez de registrar cada conexão, a caixa registra o bloco.
* **Dataplane** é a parte da caixa que encaminha os pacotes. **Worker** é um núcleo do processador dedicado a esse trabalho.

Os campos de dentro de um pool, e a diferença entre os modos BPA e determinístico, estão em [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6).

# Exemplo completo

Você cria um pool e marca a porta dos assinantes. Repare que o prompt mostra sempre em que nível você está:

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial] prefix-inside 100.64.0.0/22
prisma# [edit nat / cgnat / pool residencial] exit
prisma# [edit nat / cgnat] top
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] cgnat inside
```


1. `configure` entra no modo de configuração.
2. `nat` e depois `cgnat` descem até o nível do CGNAT.
3. `pool residencial` cria o pool (ou entra nele, se já existe).
4. `prefix-inside` diz quem são os assinantes do pool.
5. `exit` volta para `cgnat`; `top` vai direto ao topo.
6. No bloco da interface, `cgnat inside` diz que os assinantes chegam por ela.

`?` e TAB oferecem só o que vale no nível em que você está. Em `nat` aparecem `cgnat` e `nat64`. Em `cgnat` aparecem `pool`, `interface`, `logging`, `timeout` e o resto desta página.

# Andando entre os níveis

| Comando | Onde você vai parar |
|---------|---------------------|
| `exit`  | um nível acima: do pool para `cgnat`, de `cgnat` para `nat`, de `nat` para o topo |
| `up`    | um nível acima, igual a `exit` |
| `up <n>` | `n` níveis acima de uma vez |
| `top` ou `end` | o topo do modo de configuração, de qualquer nível |

* `commit` (com todas as suas variantes) e `show` funcionam em qualquer nível, inclusive dentro de um pool. Você não precisa sair para aplicar. Depois do `commit` você continua no nível em que estava.
* `rollback` funciona em `nat` e em `cgnat`. Dentro de um pool, dê `exit` antes.
* `ping`, `traceroute` e `mtr` também respondem em qualquer nível.

Em `nat` existem só dois níveis: `cgnat`, para os pools com dentro IPv4, e `nat64`, para os pools NAT64 (dentro IPv6). Qualquer outra coisa é recusada:

```
prisma# [edit nat] pool x
error: under 'nat' there is 'cgnat' and 'nat64'
    each enters its level; 'exit' leaves 'nat'
```


:::warning
**A forma de uma linha só não existe mais.** `nat cgnat pool residencial`, `nat cgnat interface enp1s0 inside` e a grafia mais antiga `cgnat pool ...` são recusadas no prompt e também num arquivo salvo:

```
prisma# [edit] nat cgnat pool residencial
error: the one-line CGNAT form is gone
    enter 'nat', then 'cgnat', and type the rest there: 'pool <name>',
    'interface <name> inside', 'logging ...'
```

Uma caixa cujo arquivo salvo ainda tem essa forma recusa o arquivo inteiro no boot. Depois de atualizar, e **antes de reiniciar**, rode `save`: ele grava o que está rodando já na forma nova. [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) explica.

:::

# O que fica em `cgnat`

## Pools e interfaces

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `pool <nome>` | `<word>`  | cria ou edita um pool (entra no pool) |
| `no pool <nome>` |           | remove um pool |
| `interface <if> inside\|outside` |           | habilita CGNAT numa interface, do lado interno ou externo (a forma antiga; hoje se escreve no bloco da interface) |
| `no interface <nome>` |           | desabilita CGNAT na interface (a forma antiga; hoje é `no cgnat` no bloco da interface) |

## Blocos, sessões e memória

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `block-holddown <s>` | `<1-4294967295>` | segundos que um bloco fica reservado depois de ficar ocioso |
| `rebalance enable\|disable` |           | deixa um worker cuja fatia de um pool dinâmico acabou pegar emprestado um bloco da fatia de outro worker; desligado por padrão |
| `session-table buckets <n> memory <MB>` |           | quantos buckets (as "gavetas" da tabela de sessões) a tabela tem; o número de `memory` não dimensiona nada. Vale só antes do primeiro pool: com a tabela já criada, o dataplane recusa |
| `memory` | `<GB>`    | a memória dada às sessões do CGNAT, em GB inteiros; vale a partir do próximo reboot, e `show cgnat memory` diz se já está em vigor |

## Timeouts, registro e identidade

| Comando | O que faz |
|---------|-----------|
| `timeout <tipo> <segundos>` | timeouts globais ([CGNAT: timeouts globais](/s/wiki/doc/cgnat-timeouts-globais-A9WvWc4KXQ)) |
| `logging ...` | exportação dos eventos de bloco (IPFIX ou syslog) |
| `identity ...` | de onde a caixa lê quem estava num endereço privado, para pôr no registro |

# Páginas deste assunto

| Página | O que responde |
|--------|----------------|
| [CGNAT: habilitar na interface e como a caixa grava](/s/wiki/doc/cgnat-habilitar-na-interface-e-como-a-caixa-grava-OklGgxlkyq) | Como marcar a porta dos assinantes e a de saída, e como o bloco aparece no `show running-config` |
| [CGNAT: exportar o registro (IPFIX e syslog)](/s/wiki/doc/cgnat-exportar-o-registro-ipfix-e-syslog-MgSgVHc1E0) | Como mandar os eventos de bloco para um coletor, por UDP, TCP ou syslog |
| [CGNAT: quem estava no endereço (identity)](/s/wiki/doc/cgnat-quem-estava-no-endereco-identity-h2Q5KvmwEg) | Como pôr a identidade do assinante dentro do registro |
| [CGNAT: timeouts globais](/s/wiki/doc/cgnat-timeouts-globais-A9WvWc4KXQ) | Quanto tempo uma sessão parada fica na tabela, e os pisos das RFCs |
| [CGNAT: empréstimo de blocos entre workers (rebalance)](/s/wiki/doc/cgnat-emprestimo-de-blocos-entre-workers-rebalance-WLUAGBp4MT) | Quando ligar o `rebalance` e o que ele custa |

# Ver também

* [Configuração de pool](/s/wiki/doc/configuracao-de-pool-btyS572Ih6) — os campos de dentro do pool
* [Configurar o CGNAT passo a passo](/s/wiki/doc/configurar-o-cgnat-passo-a-passo-WMfuk8C8Q7) — do zero ao primeiro assinante traduzido
* [commit, rollback e save](/s/wiki/doc/commit-rollback-e-save-jqCB7kxPuA) — como aplicar o que foi configurado aqui
