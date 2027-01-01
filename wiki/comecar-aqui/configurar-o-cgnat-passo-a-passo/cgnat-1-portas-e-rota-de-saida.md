# CGNAT 1: portas e rota de saída

Primeiro passo do roteiro de CGNAT: ver as placas que o dataplane tem, dar endereço às duas portas e criar a rota de saída. O CGNAT só funciona sobre um enlace que já funciona.

# 1. Veja as placas que o dataplane tem

O **dataplane** é a parte da caixa que encaminha os pacotes.

```
prisma> show interface terse
```

```
  Interface                  Admin  Link   Proto  Local
  enp1s0                     down   up     -      -
  enp2s0                     down   up     -      -

  2 interface(s) on the dataplane can forward
```

`Link up` é o cabo conectado. `Admin down` é só porque ninguém configurou a porta ainda. O próximo passo resolve isso.

# 2. Enderece as duas portas e a rota de saída

```
prisma> configure
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] description assinantes
prisma# [edit interface enp1s0] ipv4 address 100.64.0.1/22
prisma# [edit interface enp1s0] no shutdown
prisma# [edit interface enp1s0] exit
prisma# [edit] interface enp2s0
prisma# [edit interface enp2s0] description upstream
prisma# [edit interface enp2s0] ipv4 address 198.51.100.2/30
prisma# [edit interface enp2s0] no shutdown
prisma# [edit interface enp2s0] exit
prisma# [edit] router static
prisma# [edit router static] 0.0.0.0/0 next-hop 198.51.100.1 description upstream
prisma# [edit router static] exit
prisma# [edit] commit
```

| Linha | Para quê |
|-------|----------|
| `ipv4 address 100.64.0.1/22` em `enp1s0` | É o gateway que os assinantes usam |
| `ipv4 address 198.51.100.2/30` em `enp2s0` | O enlace com o upstream |
| `0.0.0.0/0 next-hop 198.51.100.1` | A rota default: por onde o tráfego traduzido sai |


:::info
Se os assinantes **não** estão numa rede diretamente conectada, e sim atrás de um BNG que fala com a caixa por um enlace, acrescente também a rota de volta para eles, no mesmo bloco: `100.64.0.0/10 next-hop <endereço-do-BNG>`.

:::

# Como saber se deu certo

```
prisma# [edit] exit
prisma> show interface terse
```

```
  Interface                  Admin  Link   Proto  Local
  enp1s0                     up     up     inet   100.64.0.1/22
  enp2s0                     up     up     inet   198.51.100.2/30

  2 interface(s) on the dataplane can forward
```

E o upstream responde:

```
prisma> ping 198.51.100.1 count 2
```

```
2 packets transmitted, 2 received, 0% packet loss, time 1001ms
```


:::warning
Se o ping não volta, pare aqui. O CGNAT não tem como funcionar sobre um enlace que não funciona.

:::

# Próximo passo

[CGNAT 2: o pool e os lados](/s/wiki/doc/cgnat-2-o-pool-e-os-lados-a79JF7peZU)
