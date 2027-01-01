# Recusas de interface, bundle, rota e dataplane

Estas recusas aparecem quando a configuração cita uma porta, um bundle ou um próximo salto que não existe nesta caixa, ou quando a VTY não alcança o dataplane. Em todas, nada é aplicado.

# `this box has no interface <nome>` e `interface <nome>: this box has no such interface`

**O que quer dizer:** um comando nomeia uma interface que não existe aqui.

* A primeira forma vem de uma linha de roteamento ou de CGNAT que aponta para ela.
* A segunda vem de entrar num bloco `interface` que a caixa não tem.

**O que fazer:** `show interface` lista os nomes que a caixa tem, e é dali que o nome deve sair. Inventar um é como o problema começa.

## No boot é diferente: uma placa que sumiu não derruba o resto

Se o arquivo salvo cita uma placa que o dataplane não tem quando a caixa sobe — um módulo SFP que o driver recusou, uma placa tirada do servidor —, a caixa aplica tudo o que não depende dela. Fica de fora só o que depende:

* o bloco da própria placa e as sub-interfaces dela;
* um bundle que ficou sem nenhum membro;
* um `track` de VRRP nela;
* o bloco do FRR e qualquer linha de roteamento que a cite.

A gerência, as rotas e os outros pools sobem normalmente. O console e o journal avisam com `warning: this box does not have: <placa>`, e o que ficou de fora aparece em:

```
show configuration pending
```

* Enquanto houver algo pendente, o `save` é recusado (`save: refused, nothing was written`). A configuração em uso está sem as linhas da placa, e gravar seria a forma de o arquivo perdê-las.
* Quando a placa aparece, a caixa aplica sozinha o que esperava por ela — o mesmo que um boot com a placa faria.
* Se alguém fez `commit` depois do boot, ela não passa o arquivo por cima: avisa uma vez e deixa a decisão com você.
* Pela API, o serviço de health `prisma.v1.Configuration` fica `NOT_SERVING` enquanto houver algo pendente.

Para abrir mão do que está pendente e voltar a poder gravar:

```
clear configuration pending
```

# Recusas de bundle LACP

Um **bundle** (`interface ae<n>`) junta várias portas físicas num enlace só, pelo protocolo LACP. São três recusas, cada uma com o nome da porta no fim:

```
error: a bundle member this box does not have: ens29
error: a port in two bundles: enp2s0
error: a bundle member with config of its own: enp2s0
```

| Recusa | O que quer dizer | O que fazer |
|--------|------------------|-------------|
| `a bundle member this box does not have` | um `member` com uma porta que o dataplane não tem, quase sempre erro de digitação | corrija o nome da porta |
| `a port in two bundles` | a mesma porta em dois bundles; uma porta só pode pertencer a um | tire a porta de um deles |
| `a bundle member with config of its own` | um membro com endereço ou lado de CGNAT próprio; um membro deixa de encaminhar sozinho | tire a configuração da porta e ponha no `ae<n>` |

# `this next hop is on no connected network: <próximo salto>`

**O que quer dizer:** uma rota estática cujo próximo salto não está em nenhuma rede conectada desta caixa. Ela seria aceita e nunca encaminharia nada, porque não há interface por onde alcançar aquele endereço.

**O que fazer:** confira o endereço, ou configure a interface que deveria carregá-lo.

# `cannot reach the dataplane: <motivo>`

**O que quer dizer:** a VTY não conseguiu falar com o dataplane, então ela não pode nem aplicar nem conferir. Não é uma recusa sobre a sua mudança: é a caixa dizendo que metade dela não está respondendo.

**O que fazer:** `show version` diz quais serviços estão de pé.

# Ver também

* [O que o commit recusa, e o que fazer](/s/wiki/doc/o-que-o-commit-recusa-e-o-que-fazer-TphElCCkRE) — todas as mensagens
