# Interface: as placas do dataplane

Esta página explica qual placa física o dataplane recebe e o que acontece com uma placa adicionada com a caixa no ar. Use numa caixa nova, sem placa de dados ainda, ou depois de adicionar uma placa no hypervisor.


:::info
**Em poucas palavras:** `interface <nome>` configura uma interface que o dataplane **já tem**. Para entregar uma placa ao dataplane, use `system` > `dataplane` > `interface <placa>`. Uma placa adicionada com a caixa rodando entra na hora pelo AF_XDP, e passa para o DPDK no próximo `system dataplane restart` ou reboot.

:::

# Entregar uma placa ao dataplane

Qual placa física o dataplane recebe é outra decisão, um nível abaixo de `interface <nome>`. Ela mora no topo do modo de configuração:

```
prisma> configure
prisma# [edit] system
prisma# [edit system] dataplane
prisma# [edit system / dataplane] interface enp2s0
prisma# [edit system / dataplane] commit
```

**Por que fica num lugar separado.** Numa caixa que ainda não recebeu placa nenhuma, o dataplane não tem interface alguma. Não há `interface <nome>` para entrar, e `show interface` está vazio justamente na hora em que você precisa escolher. Por isso o nome aqui é o que o **Linux** dá à placa, e quem lista os candidatos é o próprio `?`.

| Comando | Argumento | O que faz |
|---------|-----------|-----------|
| `interface`, em `system` > `dataplane` | `<placa>` | Entrega esta placa ao dataplane no próximo início dele |
| `no interface`, no mesmo nível |           | A caixa deixa de pegar placa: estado seguro, alcançável por rede |


:::warning
O `commit` guarda a escolha, recalcula o ajuste de boot e **não reinicia o dataplane**. A entrega derruba todas as sessões da caixa, inclusive a sua, então a janela é sua.

:::

* Um nome que o Linux não tem é recusado na hora em que você digita, com a lista das placas que ele tem. O caso, com o que a caixa imprime, está em [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7).
* A placa que carrega a rota default **não** é recusada. Uma caixa nova é configurada no console, e é o ajuste de boot que, no boot que entrega a placa, lê o caminho de volta por ela e recusa a placa se não conseguir lê-lo.
* `system dataplane restart`, no modo operacional, é outra coisa: reinicia o dataplane que já existe, sem trocar de placa.

# Placa adicionada com a caixa rodando

O dataplane só pega placas pelo **DPDK** (o modo rápido, em que o dataplane fala direto com a placa) quando **inicia**. Para uma placa adicionada no hypervisor com a caixa no ar, a caixa não espera o próximo boot. Ela também não reinicia o dataplane sozinha: um reinício derruba o CGNAT inteiro, com o bloco de portas e as sessões de todos os assinantes.

Em vez disso, ela **anexa a placa ao dataplane em funcionamento pelo AF_XDP**, que lê a placa pelo driver do kernel. A placa encaminha na hora, e ninguém perde sessão.

## O que a caixa faz sozinha

Segundos depois de a placa aparecer, a caixa:

* confere se a regra do boot pegaria essa placa. A placa reservada para gerência, o `PRISMA_DATAPLANE_IF` e a placa que tem endereço ou a rota default continuam sendo do Linux, exatamente como no boot;
* anexa a placa com o **mesmo nome** que o Linux deu a ela (`enp5s0`, por exemplo) e com o MAC dela mesma.

## O que você faz

Configure a placa como qualquer outra: `interface enp5s0`, o endereço e `no shutdown`. Ela entra no Linux e no roteamento com o próprio nome, como as outras.

O `show interface` avisa, embaixo da contagem, que ela está no AF_XDP e o que a leva para o DPDK.

## Passar a placa para o DPDK

Essa é uma decisão sua, na janela que você escolher:

```
prisma> system dataplane restart
```


:::warning
**Dê** `save` **antes.** O que volta depois do reinício é a configuração **salva**, e o comando avisa se houver algo confirmado e não salvo.

:::

O comando diz o que custa e reinicia o dataplane. A placa volta pelo DPDK, com o mesmo nome e a mesma configuração, junto com as outras placas de dados. Medido numa VM: o encaminhamento parou por 18 segundos e voltou sem perda. Um reboot faz o mesmo.


:::info
**O custo do AF_XDP é velocidade, não correção.** Numa placa virtio com uma fila só, o próprio kernel avisa que o envio fica num modo mais lento. Para uma placa que vai carregar assinantes em volume, deixe no AF_XDP só até a próxima janela.

:::

# Como saber se deu certo

* `show interface` lista a placa. Enquanto ela estiver no AF_XDP, o aviso embaixo da contagem diz isso e o que a leva para o DPDK.

# Ver também

* [Interface: IPv6, par de caixas, OSPF e IS-IS](/s/wiki/doc/interface-ipv6-par-de-caixas-ospf-e-is-is-UOCJpM87L1) — a visão geral destes assuntos
* [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7) — a primeira placa de uma caixa nova
