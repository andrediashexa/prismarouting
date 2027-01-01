# VM: pinning vCPUs and memory on the host

This page shows how to give the box the host topology so that it generates the full hypervisor tuning: which host CPU each vCPU sits on, and where the VM's memory lives.

# 1. Paste the host topology

```
prisma> show system tuning advice host-topology
```


1. Paste the output of `lscpu -e=CPU,NODE,SOCKET,CORE` from the host.
2. On a separate line, write `nic-node <n>` with the card's NUMA node (`cat /sys/bus/pci/devices/<pci>/numa_node`).
3. If you want to know where the VM's memory is now, also paste the output of `numastat -p <pid of the VM qemu>`.
4. Finish with an empty line.

# 2. Where the box puts each thing

Notice how each role gets its own place on the card's NUMA node, and what stays outside it:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph no["Card's NUMA node"]
        N1["1st physical core<br/><small>main thread</small>"]
        N1b["HT sibling of the 1st core<br/><small>control plane</small>"]
        W(["<b>Workers</b><br/><small>one physical core each</small>"])
        Q["Last remaining siblings<br/><small>other QEMU threads</small>"]
        M[("VM memory<br/><small>1 GB pages</small>")]
    end
    subgraph outro["Other node"]
        V["Other VMs"]
    end
    W -- "the card's buffers<br/>and DMA live here" --> M
    N1 -. "almost always idle,<br/>so its sibling is the quietest place" .-> N1b
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class W prisma
```

With the topology pasted, the box puts:

* the main thread on the first physical core of the card's node;
* the control plane on that core's HT sibling (the main thread is almost always idle, so it is the quietest place on the node);
* each worker on a core of its own;
* the other QEMU threads on the last remaining siblings;
* the other VMs on the other node.

# 3. Isolate the CPUs on the host kernel command line

Pinning is not enough to keep everything else away from those CPUs. That is why the recommendation also brings the **host kernel command line**: `isolcpus`, `nohz_full` and `rcu_nocbs` on all the host CPUs the VM receives.

| Option | What it does |
|--------|--------------|
| `isolcpus` | The host scheduler never puts another VM, a host service or a kernel thread there, unless it is pinned there. There is nothing else to configure |
| `nohz_full` and `rcu_nocbs` | Remove the timer tick and the RCU callbacks from those cores |


:::warning
Changing the kernel command line requires rebooting the host, and the setting is static. (A cgroup cpuset partition does the same at runtime, but it is not managed by Proxmox.)

:::

# 4. Bind the memory to the card's node

The same line reserves the VM's memory in 1 GB pages on the card's node (`hugepagesz=1G hugepages=<node>:<GB>`). The `qm set` lines bind the memory there: `numa0: cpus=0-<n-1>,hostnodes=<node>,memory=<MB>,policy=bind` with `hugepages: 1024`.

The dataplane buffers and the card's DMA live in that memory. Memory on the other socket costs latency and throughput on every packet.


:::info
`numa: 1` alone binds nothing. On the lab box, the VM had 16.1 GB on node 1 and nothing on node 0: local by first-touch luck, not by binding.

:::

# 5. Use the sizing table

At the end comes a table for VMs from 4 to 32 vCPUs, calculated by the box's own tuning. It shows:

* how many vCPUs go to the control plane;
* whether the main thread is dedicated;
* how many workers that gives;
* how many host threads to reserve.

It is the number for deciding how many vCPUs to give a new VM.

# How to know it worked

Run `show system tuning advice` again with almost zero traffic. The workers should spin close to each other, and the steal on the dataplane CPUs should stay below 1%.

# Next step

[VM: what a throughput measurement measures](/s/wiki-en/doc/vm-what-a-throughput-measurement-measures-0yuOx1zpTG)
