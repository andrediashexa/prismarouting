# VM: fixar vCPUs e memória no hospedeiro

Esta página mostra como dar à caixa a topologia do hospedeiro para que ela gere a afinação completa do hipervisor: em que CPU do host fica cada vCPU, e onde fica a memória da VM.

# 1. Cole a topologia do host

```
prisma> show system tuning advice host-topology
```


1. Cole a saída de `lscpu -e=CPU,NODE,SOCKET,CORE` do host.
2. Numa linha à parte, escreva `nic-node <n>` com o nó NUMA da placa (`cat /sys/bus/pci/devices/<pci>/numa_node`).
3. Se quiser saber onde a memória da VM está agora, cole também a saída de `numastat -p <pid do qemu da VM>`.
4. Termine com uma linha vazia.

# 2. Onde a caixa põe cada coisa

Observe como cada papel ganha o seu lugar no nó NUMA da placa, e o que fica fora dele:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph no["Nó NUMA da placa"]
        N1["1º núcleo físico<br/><small>thread principal</small>"]
        N1b["Irmão de HT do 1º núcleo<br/><small>plano de controle</small>"]
        W(["<b>Workers</b><br/><small>um núcleo físico cada</small>"])
        Q["Últimos irmãos que sobram<br/><small>outras threads do QEMU</small>"]
        M[("Memória da VM<br/><small>páginas de 1 GB</small>")]
    end
    subgraph outro["Outro nó"]
        V["Outras VMs"]
    end
    W -- "buffers e DMA<br/>da placa ficam aqui" --> M
    N1 -. "fica quase sempre parada,<br/>então o irmão é o lugar mais quieto" .-> N1b
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class W prisma
```

Com a topologia colada, a caixa põe:

* a thread principal no primeiro núcleo físico do nó da placa;
* o plano de controle no irmão de HT desse núcleo (a thread principal fica quase sempre parada, então é o lugar mais quieto do nó);
* cada worker num núcleo só dele;
* as outras threads do QEMU nos últimos irmãos que sobram;
* as outras VMs no outro nó.

# 3. Isole as CPUs na linha de comando do kernel do host

Fixar não basta para manter o resto longe dessas CPUs. Por isso a recomendação traz também a **linha de comando do kernel do host**: `isolcpus`, `nohz_full` e `rcu_nocbs` em todas as CPUs do host que a VM recebe.

| Opção | O que faz |
|-------|-----------|
| `isolcpus` | O escalonador do host nunca põe ali outra VM, um serviço do host ou uma thread do kernel, a não ser que esteja fixado ali. Não há mais nada a configurar |
| `nohz_full` e `rcu_nocbs` | Tiram desses núcleos o tick do timer e os callbacks de RCU |


:::warning
Mudar a linha de comando do kernel exige reiniciar o host, e o ajuste é estático. (Uma partição de cpuset do cgroup faz o mesmo em tempo de execução, mas não é gerida pelo Proxmox.)

:::

# 4. Amarre a memória ao nó da placa

A mesma linha reserva a memória da VM em páginas de 1 GB no nó da placa (`hugepagesz=1G hugepages=<nó>:<GB>`). As linhas `qm set` amarram a memória ali: `numa0: cpus=0-<n-1>,hostnodes=<nó>,memory=<MB>,policy=bind` com `hugepages: 1024`.

Os buffers do dataplane e o DMA da placa vivem nessa memória. Memória no outro soquete custa latência e vazão em cada pacote.


:::info
`numa: 1` sozinho não amarra nada. Na caixa de laboratório, a VM tinha 16,1 GB no nó 1 e nada no nó 0: local por sorte do primeiro acesso à memória, não por amarração.

:::

# 5. Use a tabela de dimensionamento

No fim vem uma tabela para VMs de 4 a 32 vCPUs, calculada pelo próprio ajuste da caixa. Ela mostra:

* quantos vCPUs ficam com o plano de controle;
* se a thread principal é dedicada;
* quantos workers isso dá;
* quantas threads do host reservar.

É o número para decidir quantos vCPUs dar a uma VM nova.

# Como saber se deu certo

Rode de novo `show system tuning advice` com tráfego quase zero. Os workers devem girar próximos entre si e o steal nas CPUs do dataplane deve ficar abaixo de 1%.

# Próximo passo

[VM: o que uma medição de vazão mede](/s/wiki/doc/vm-o-que-uma-medicao-de-vazao-mede-Z9fISiPvFJ)
