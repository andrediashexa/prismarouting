# NAT64: PREF64 e DNS64 para os assinantes

Com o pool no ar, o assinante ainda precisa descobrir qual é o prefixo NAT64. Esta página mostra os dois jeitos: o anúncio de roteador da caixa (PREF64) e o seu resolvedor DNS64.


:::info
**Em poucas palavras:** a caixa anuncia o prefixo aos CLATs com `ipv6 nd nat64`. O DNS64 fica no **seu** resolvedor, não na caixa. Os dois precisam usar o mesmo prefixo que o pool traduz.

:::

# Passo a passo


1. **Anuncie o prefixo NAT64 aos CLATs (PREF64).** No 464XLAT, o CLAT do assinante precisa saber o prefixo NAT64. Numa caixa com mais de um pool, ou com um prefixo que não é o bem conhecido, ele não tem como adivinhar. A caixa coloca o prefixo nos **anúncios de roteador** (as mensagens IPv6 com que o roteador se apresenta à rede), pela opção PREF64 (RFC 8781), na interface dos assinantes:

   ```
   configure
    interface enp2s0
     no ipv6 nd suppress-ra
     ipv6 nd nat64 64:ff9b:1::/48
     exit
    commit
   ```
   * `ipv6 nd nat64` sem prefixo anuncia `64:ff9b::/96`.
   * A linha pode se repetir, um prefixo por linha.
   * O `commit check` recusa a linha numa interface que não anuncia.
   * Ele também recusa um prefixo que nenhum pool NAT64 da caixa traduz. Um CLAT que aprendesse esse prefixo mandaria o IPv4 dele para um lugar onde a caixa descarta.
2. **Configure o DNS64 no seu resolvedor, com o mesmo prefixo.** O **DNS64** inventa uma resposta IPv6 (AAAA) para um nome que só tem IPv4, escrevendo o IPv4 dentro do prefixo NAT64. A caixa não é o resolvedor do assinante: ela não sintetiza AAAA nem responde `ipv4only.arpa` (RFC 7050).

   O resolvedor DNS64 que você opera precisa sintetizar com o mesmo prefixo que o pool traduz e que a caixa anuncia.


:::warning
**Prefixos diferentes no DNS64 e no PREF64 confundem o assinante.** Os dois métodos de descoberta discordam, e alguns CLATs preferem a resposta do DNS.

:::

# Como saber se deu certo

Do lado do assinante:

* um CLAT que ouve os anúncios da interface deve aprender o prefixo NAT64 pela opção PREF64;
* uma consulta AAAA de um nome só IPv4 ao seu resolvedor deve voltar dentro do mesmo prefixo.

# Próximo passo

[NAT64: registros e consultas](/s/wiki/doc/nat64-registros-e-consultas-7gdEb1KfCF), para conferir a tradução de um assinante.
