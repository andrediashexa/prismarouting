# Serviços: voltar para as units sem containers

Esta página mostra como tirar os containers e voltar às units `vpp.service` e `frr.service`. São dois comandos, e a caixa continua respondendo pela placa depois deles.

# Os comandos

```sh
systemctl disable --now prisma-routing-containers.service
systemctl enable --now vpp.service frr.service
```

O primeiro desliga os containers; o segundo liga as units. Os três não podem rodar juntos, porque disputam os mesmos sockets, as mesmas hugepages e a mesma placa.

# Por que confiar neste caminho

Esses dois comandos são percorridos a cada release, numa caixa instalada de verdade, que depois é conferida: ela volta a responder pela placa e volta a aplicar a configuração salva no boot. Um caminho de volta que ninguém percorreu não é um caminho de volta.

# Como saber se deu certo

A caixa responde pela placa e, no boot seguinte, aplica a configuração salva. Nas units, `prisma-routing.service` também espera o dataplane aceitar comandos antes de aplicar (veja [quando o dataplane desiste ou demora](/s/wiki/doc/servicos-quando-o-dataplane-desiste-ou-demora-AL2iWCiH7K)).

# Próximo passo

[Autoteste: as filas de recepção](/s/wiki/doc/autoteste-as-filas-de-recepcao-Ul3h3v8zqa)
