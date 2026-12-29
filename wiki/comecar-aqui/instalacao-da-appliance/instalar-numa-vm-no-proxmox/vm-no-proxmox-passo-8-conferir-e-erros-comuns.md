# VM no Proxmox, passo 8: conferir e erros comuns

A checagem final: confirma que cada passo anterior funcionou e, se algo ficou para trás, diz onde corrigir.

# Confira

**Na caixa:**

| Comando | O que você deve ver |
|---------|---------------------|
| mensagens do boot | nenhuma linha `[FAIL]` |
| `show hardware` | a placa de tráfego com o driver `vfio-pci` |
| `show system tuning advice` | steal abaixo de 1% e nenhum aviso |

**No host:**

| Comando | O que você deve ver |
|---------|---------------------|
| `qm config <vmid>` | `cpu: host`, `balloon: 0`, `hugepages: 1024` |
| `numastat -p $(cat /var/run/qemu-server/<vmid>.pid)` | toda a memória da VM no nó da placa |

# Erros comuns

| Sintoma | Causa provável |
|---------|----------------|
| o encaminhamento não inicia | tipo de CPU `qemu64`, sem SSE4.2: use `cpu: host` |
| a caixa usa páginas de 2 MB, não de 1 GB | tipo de CPU padrão do Proxmox: use `cpu: host` |
| a VF não aparece no `show interface` | falta a IOMMU virtual (`viommu=intel`) |
| o par ativo/standby não troca direito | VF sem `trust on` e `spoofchk off` |
| um worker sempre mais lento | núcleos não fixados, ou outra VM nos mesmos núcleos |
| desempenho baixo com virtio | placa com uma fila só: use `queues` igual ao número de workers |
| alta disponibilidade por migração a quente | não funciona com placa entregue: use um [par ativo/standby](/s/wiki/doc/alta-disponibilidade-Zc1pBKocic) em dois hosts |

Pronto. O próximo passo é configurar: [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7).
