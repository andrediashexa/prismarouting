# IS-IS e a drenagem para manutenção

Esta página lista os comandos do bloco `router isis <nome>` e mostra como drenar a caixa antes de uma manutenção. **IS-IS** é um protocolo de roteamento interno, como o OSPF, comum no núcleo de provedores.


:::info
**Em poucas palavras:** sem `net` a instância não sobe. Para tirar a caixa do caminho de passagem antes de mexer nela, ligue `set-overload-bit`. O risco não é ligar: é **esquecer ligado**. Confira com `show isis adjacency`.

:::

# Exemplo: drenar a caixa

```
configure
 router isis HEXA
  set-overload-bit
  exit
 commit
```

Com o bit ligado, a caixa diz a todo mundo para **não transitar por ela**. O que termina nela continua sendo alcançado, mas ela deixa de ser caminho de passagem — que é o que você quer antes de mexer num equipamento em produção. `no set-overload-bit` tira.

# O que o bloco `router isis <nome>` oferece

## Identidade e níveis

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `net`   | `<49.xxxx.xxxx.xxxx.xxxx.00>` | o endereço NSAP desta caixa; sem ele a instância não sobe |
| `is-type` | `level-1\|level-2-only\|level-1-2` | de quais níveis a caixa participa; o núcleo de um provedor costuma rodar `level-2-only` |
| `metric-style` | `wide\|narrow\|transition` | `narrow` para em 63 e não expressa uma topologia de 10G para cima; `transition` manda os dois durante uma migração |
| `topology ipv6-unicast` |           | um SPF separado para IPv6 (RFC 5120) |
| `set-overload-bit` | `[on-startup <0-86400>]` | diz a todos para não transitarem por esta caixa |

## O que anunciar

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `export` | `<política>` | exporta para o IS-IS o que uma política aceitar; o que nenhum termo aceita não é exportado |
| `redistribute ipv4\|ipv6` | `<origem> level-1\|level-2 [metric <n>] [route-map <nome>]` | injeta rotas de outra origem |
| `default-information originate` | `ipv4\|ipv6 level-1\|level-2 [always] [metric <n>] [route-map <nome>\|policy <política>]` | anuncia uma rota default |

## Autenticação

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `domain-password` | `[clear\|md5] <senha>` | autenticação de nível 2; nunca é mostrada de volta |
| `area-password` | `[clear\|md5] <senha>` | autenticação de nível 1; nunca é mostrada de volta |

## Tempos e tamanhos

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `log-adjacency-changes` |           | registra cada mudança de adjacência |
| `lsp-mtu` | `<128-4352>` | o maior LSP que a caixa gera; maior que a menor MTU das interfaces, eles não saem |
| `lsp-gen-interval` | `<1-120>` | segundos entre regenerações de LSP |
| `spf-interval` | `<1-120>` | segundos entre execuções do SPF |
| `max-lsp-lifetime` | `<350-65535>` | segundos que um LSP vale |

Um **LSP** é o anúncio que cada roteador IS-IS manda com o que ele conhece. `export <política>` recusa uma política que dependa do que só uma rota BGP carrega, como no OSPF. As declarações de IS-IS que vão **na interface** (`ip router isis`, `isis ...`) estão em [Configuração de interface](/s/wiki/doc/configuracao-de-interface-j1q58jKWTQ).

# A drenagem: o bit de sobrecarga

`set-overload-bit on-startup <0-86400>` carrega o bit por esse tanto de segundos depois que o protocolo sobe. Assim a caixa que acabou de reiniciar não atrai tráfego de passagem antes de ter convergido.

O modo de falha desta função não é ligá-la: é **esquecer ligada**. Uma caixa drenada funciona, atende, responde a tudo que você perguntar, e não carrega o tráfego que deveria — por semanas, se ninguém olhar.

# Como saber se deu certo

```
show isis adjacency
```

Com o bit ligado, a tela diz `overload bit set`.


:::info
Essa linha é lida do **LSP que esta caixa está inundando**, não da configuração que pediu o bit. A diferença é o ponto: uma drenagem reportada pelas palavras que a pediram é reportada por uma linha que pode não ter surtido efeito. O que a tela afirma é o que os vizinhos estão recebendo.

Do lado do vizinho, o mesmo fato aparece no `show isis database`, na última coluna `ATT/P/OL` da linha do LSP desta caixa: `OL` é o terceiro dos três, e vale `0/0/1` quando o bit está ligado.

:::

# Próximo passo

* [BFD: a queda do vizinho em milissegundos](/s/wiki/doc/bfd-a-queda-do-vizinho-em-milissegundos-hdtiyIxNR1)
