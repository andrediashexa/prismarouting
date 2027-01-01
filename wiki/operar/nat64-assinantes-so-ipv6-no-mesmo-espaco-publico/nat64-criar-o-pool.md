# NAT64: criar o pool

Esta página põe um pool NAT64 no ar, do zero ao `save`. Os exemplos usam endereços de documentação: troque pelos seus.


:::warning
**Antes de atualizar uma caixa que tem pool NAT64 dentro de** `**cgnat**`**.** A forma antiga (pool NAT64 escrito dentro de `nat` > `cgnat`) é recusada no `commit check` e quando o arquivo salvo é carregado. A recusa nomeia a forma nova, e nada move o pool sozinho. Reescreva o pool em `nat` > `nat64` **antes** da atualização, ou a caixa sobe sem aceitar esse arquivo.

:::

# Antes de começar

Tenha três coisas definidas:

| O quê | Exemplo nesta página | Por quê |
|-------|----------------------|---------|
| Os prefixos IPv6 dos assinantes e o tamanho que cada um recebe | `2001:db8:1200::/48`, cada assinante um /56 | são o lado de dentro do pool |
| O prefixo público IPv4 | `203.0.113.0/29`     | é o lado de fora, como num pool IPv4 |
| O prefixo NAT64 (RFC 6052) | `64:ff9b:1::/48`     | é para onde o assinante manda o tráfego destinado a IPv4 |

O **prefixo NAT64** é uma faixa IPv6 que "representa" a internet IPv4: o endereço IPv4 de destino vai escrito dentro dele. O comprimento é 32, 40, 48, 56, 64 ou 96.

Sem `nat64-prefix`, o pool usa o prefixo bem conhecido `64:ff9b::/96`. Sob ele, endereços IPv4 que não são globais (privados, compartilhados, loopback, documentação e afins) nunca são alcançados, como manda a RFC 6052.

# Passo a passo


1. **Marque a interface dos assinantes como lado de dentro.** É a mesma marcação de um pool IPv4. A tradução NAT64 roda nas interfaces `cgnat inside`, e só enquanto existe um pool NAT64.

   ```
   configure
    interface enp2s0
     ipv6 address 2001:db8:ffff::1/64
     cgnat inside
     exit
   ```

   A interface pública continua com `cgnat outside`, como em qualquer pool.
2. **Crie o pool em** `**nat**` **>** `**nat64**`**.** O que faz dele um pool NAT64 é um prefixo IPv6 em `prefix-inside`.

   ```
    nat
     nat64
      pool v6
       prefix-inside 2001:db8:1200::/48
       subscriber-length 56
       nat64-prefix 64:ff9b:1::/48
       prefix-outside 203.0.113.0/29
       block-size 1024
       exit
      exit
     exit
   ```

   A conta de capacidade é a de um pool IPv4:
   * um /48 cortado em /56 dá 256 assinantes;
   * 8 endereços públicos, cada um com 63 blocos de 1024 portas (portas 1024 a 65535), dão 504 lugares.

   Um pool aceita até 2^28 assinantes. Com IPv6 essa recusa acontece de verdade: `2001:db8::/32` em /56 cabe; em /64, não.
3. **Dê à rede as duas rotas que o pool precisa.** O prefixo NAT64 precisa chegar a esta caixa pelo lado IPv6. Os prefixos dos assinantes precisam de rota de volta, como os assinantes IPv4 atrás de um BNG.

   ```
    router static
     64:ff9b:1::/48 next-hop blackhole
     2001:db8:1200::/48 next-hop 2001:db8:ffff::2
     exit
   ```

   A rota `blackhole` não prende tráfego de assinante nenhum: a tradução acontece antes da consulta de rota. Ela só dá ao BGP algo para anunciar.

   Se a caixa tem BGP, anuncie o prefixo NAT64 na família IPv6 (`network 64:ff9b:1::/48` sob `address-family ipv6 unicast`). Quando nada o anuncia, o `commit check` avisa, e o aviso já traz as duas linhas que resolvem. O prefixo público IPv4 é anunciado como o de qualquer pool.
4. **Confira e aplique.**

   ```
    commit check
    commit
    exit
   save
   ```

   O `commit check` recusa, pelo nome, o que um pool NAT64 não aceita (veja [NAT64: limites](/s/wiki/doc/nat64-limites-FaVsECqaB0)). Ele também recusa o pool escrito no lugar antigo, dentro de `cgnat`.

# Como saber se deu certo

```
show nat64 pool
```

O pool deve aparecer com a linha `inside6`. Se a resposta é `no NAT64 pools configured`, o pool não chegou ao dataplane: volte ao `commit check`.

# Próximo passo

[NAT64: PREF64 e DNS64 para os assinantes](/s/wiki/doc/nat64-pref64-e-dns64-para-os-assinantes-MhIOxo5ifd)
