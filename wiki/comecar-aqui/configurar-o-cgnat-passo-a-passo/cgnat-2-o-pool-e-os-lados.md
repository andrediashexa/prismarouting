# CGNAT 2: o pool e os lados

Segundo passo do roteiro de CGNAT: criar o pool (quem é traduzido e com quais endereços públicos) e dizer qual porta é de dentro e qual é de fora.

# 3. Crie o pool

Toda a configuração de CGNAT fica dentro de `nat` e, dentro dele, de `cgnat`. Entre nos dois níveis e crie o pool:

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial] prefix-inside 100.64.0.0/22
prisma# [edit nat / cgnat / pool residencial] prefix-outside 203.0.113.0/28
prisma# [edit nat / cgnat / pool residencial] block-size 512
prisma# [edit nat / cgnat / pool residencial] ports 1024 65535
prisma# [edit nat / cgnat / pool residencial] policy interleaved
prisma# [edit nat / cgnat / pool residencial] mode deterministic
prisma# [edit nat / cgnat / pool residencial] tcp-mss auto
prisma# [edit nat / cgnat / pool residencial] exit
```

O `exit` do pool volta para `cgnat`, que é onde o passo seguinte continua. O prompt mostra sempre em que nível você está. `top` volta direto para `[edit]`, e `commit` funciona de dentro do pool também, se você quiser aplicar antes de sair dele.

| Linha | O que decide |
|-------|--------------|
| `prefix-inside` | Quem é traduzido: os endereços dos assinantes |
| `prefix-outside` | Com quais endereços públicos eles saem |
| `block-size 512` | Quantas portas cada assinante ganha |
| `ports 1024 65535` | A faixa usável de cada endereço público. Abaixo de 1024 ficam as portas de serviço |
| `policy interleaved` | Assinantes vizinhos saem por endereços públicos **diferentes**, o que dilui um bloqueio de reputação num IP só |
| `mode deterministic` | O bloco de cada um sai de uma fórmula, sem registro de alocação |
| `tcp-mss auto` | Evita conexões que abrem e travam sem erro nenhum quando há túnel ou PPPoE no caminho |


:::info
Não lembra o que vem depois? **TAB** completa e `?` lista o que vale naquele ponto, com descrição.

:::

# 4. Diga qual porta é de dentro e qual é de fora

O lado do CGNAT é uma propriedade da interface, e se digita no bloco dela:

```
prisma# [edit nat / cgnat] top
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] cgnat inside
prisma# [edit interface enp1s0] exit
prisma# [edit] interface enp2s0
prisma# [edit interface enp2s0] cgnat outside
prisma# [edit interface enp2s0] exit
```

* `inside` é a porta por onde os assinantes chegam.
* `outside` é a porta por onde o tráfego traduzido sai.

# Próximo passo

[CGNAT 3: conferir e aplicar](/s/wiki/doc/cgnat-3-conferir-e-aplicar-iFGgaQ0URd)
