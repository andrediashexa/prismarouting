# Núcleos por papel

Esta página mostra como dividir os núcleos entre o plano de controle, a thread principal do dataplane e os workers, em `system` > `cpu`.

# A ordem da divisão

Os núcleos físicos do processador que atende a placa são distribuídos nesta ordem:


1. primeiro os do **plano de controle**;
2. depois, se pedido, um só para a **thread principal do dataplane**;
3. o resto vira **worker**.

Veja como fica uma caixa de 4 núcleos com a configuração do exemplo abaixo (`control-plane 2` e `main-thread dedicated`):

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph linux["Com o Linux"]
        C["Núcleos 0 e 1<br/><small>plano de controle:<br/>sistema, roteamento, SSH, VTY</small>"]
    end
    subgraph iso["Isolados para o dataplane"]
        M["Núcleo 2<br/><small>thread principal</small>"]
        W(["<b>Núcleo 3</b><br/><small>worker</small>"])
    end
    M -- "uma vez por segundo<br/>para os workers e expira sessões" --> W
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class W prisma
```

# Os comandos

```
prisma# [edit] system
prisma# [edit system] cpu
prisma# [edit system / cpu] control-plane 2
prisma# [edit system / cpu] main-thread dedicated
prisma# [edit system / cpu] commit
```

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `control-plane <n>` | Quantos núcleos físicos ficam com o sistema, o roteamento, o SSH, a VTY e os containers | `1`    |
| `main-thread shared` | A thread principal do dataplane divide o primeiro núcleo do plano de controle | sim    |
| `main-thread dedicated` | A thread principal ganha um núcleo só dela, isolado como o de um worker. Custa um worker | não    |
| `workers <n>` | No máximo `n` workers. Os núcleos que sobram ficam com o Linux, sem ser isolados | um worker por núcleo restante |
| `cgnat-workers <n>` | Quantos workers traduzem. Os outros só recebem da placa e entregam ao worker dono do assinante | todos fazem as duas coisas |
| `no control-plane`, `no main-thread`, `no workers`, `no cgnat-workers` | Volta ao padrão |        |

# Por que dar um núcleo à thread principal

Uma vez por segundo ela para os workers para expirar sessões, e o encaminhamento espera enquanto ela não roda. Dividindo núcleo com o roteamento, ela espera o roteamento: numa tabela BGP cheia convergindo, isso aparece. Num núcleo só dela, não espera ninguém.

# Workers de RX e workers de CGNAT

Por padrão, todo worker recebe pacotes da placa (RX) e também traduz. Com `cgnat-workers <n>`:

* os últimos `n` workers ficam só com a tradução;
* os outros só recebem e entregam cada pacote ao worker dono daquele assinante.

Isso custa uma entrega entre workers por pacote. Se compensa depende do tráfego e da máquina, e é exatamente o que um benchmark mede comparando os dois jeitos.

Medido num laboratório com três workers e o 0 só recebendo: todo pacote entrou pelo worker 0, a tradução aconteceu só nos workers 1 e 2, e o pool dinâmico ficou dividido entre esses dois.

Pedir tantos workers de CGNAT quanto a caixa tem não separa nada: pelo menos um precisa receber, e a caixa diz isso no relatório de boot.

# O worker vem primeiro

Numa caixa pequena demais para o que foi pedido, a caixa mantém pelo menos um worker. Ela abre mão primeiro do núcleo dedicado e depois de núcleos do plano de controle, e diz isso no relatório de boot com uma linha `WARNING`.

# Quando a mudança vale

A mudança vai para `tune.env` (`PRISMA_CONTROL_PLANE_CORES`, `PRISMA_MAIN_THREAD` e `PRISMA_CGNAT_WORKERS`) e **vale no boot seguinte**, como tudo o que é isolamento de núcleo.


:::warning
Vale a mesma regra de [Núcleos: quantos encaminham e quantos sobram](/s/wiki/doc/nucleos-quantos-encaminham-e-quantos-sobram-t5kBWxMDzO): tirar núcleos do plano de controle isola núcleos que não estavam isolados, e isso passa por um boot em modo conservador antes do plano completo.

:::

# Como saber se deu certo

`show system cpu` mostra lado a lado o que está configurado e o que este boot está rodando:

```
prisma> show system cpu
configured, in effect from the next reboot:
  control-plane cores   2
  VPP main thread       dedicated
  VPP workers at most   every core left
  CGNAT workers         all, each also receiving
this boot:
  VPP main thread       core 0
  VPP workers           1-3
  translating workers   all of them
  isolated from Linux   1-3
  control plane held to 0
```

`show system tuning advice` diz se o layout que está rodando é o que a caixa deveria ter (workers desiguais, filas que não batem, thread principal sobrando ou faltando), com a linha da VTY que muda isso. Ele traz também uma tabela de 4 a 32 vCPUs com a divisão recomendada e os workers que o ajuste da caixa tira de cada uma. Numa VM, traz ainda a fixação de CPUs para o hipervisor: veja [Rodar o Prisma Routing numa máquina virtual](/s/wiki/doc/rodar-o-prisma-routing-numa-maquina-virtual-4l9Vu3QoL5).

# Próximo passo

[Memória por papel](/s/wiki/doc/memoria-por-papel-O7Rwct3GMu)
