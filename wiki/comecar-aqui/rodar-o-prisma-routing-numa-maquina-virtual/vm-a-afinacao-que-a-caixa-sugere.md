# VM: a afinação que a caixa sugere

Esta página mostra como pedir à caixa um diagnóstico da afinação de CPU e memória numa VM, e o que ela recomenda. Nada é alterado sozinho: aplicar é com você.


:::info
**Em poucas palavras:** `show system tuning advice` mede alguns segundos, aponta o que está errado com o número medido e devolve as linhas exatas para a caixa e para o hipervisor.

:::

# Por que uma VM precisa de afinação

Numa VM, cada vCPU (processador virtual) é uma thread do hipervisor. Um worker do dataplane (o núcleo que processa pacotes) nunca solta a CPU dele. Dois problemas podem deixar um worker mais lento que os outros:

* dois vCPUs de workers caem no mesmo núcleo físico (dois "irmãos" de HT, os dois lados de um núcleo com hyper-threading);
* outra VM divide a thread com um deles.

O tempo que o hipervisor tira da VM aparece como **steal** ("roubado").

Foi o que aconteceu numa caixa de laboratório. Com tráfego quase zero, os cinco workers giravam entre 2,41 e 3,29 milhões de voltas por segundo, com 7,7% de steal. Fixando cada vCPU numa thread do host, no nó NUMA da placa, um núcleo físico por worker, eles passaram a 3,21–3,30 milhões, e o steal ficou só no plano de controle. (**NUMA** é a divisão da máquina em nós, cada um com seus núcleos e sua memória; acessar a memória de outro nó é mais lento.)

# O comando

```
prisma> show system tuning advice
prisma> show system tuning advice seconds 10
```

## O que a caixa mostra

* O que tem: CPUs, se é VM e de quem, memória e hugepages, cada placa do dataplane com suas filas e o worker de cada uma, o layout, MTU e `tcp-mss`.
* Uma medição de alguns segundos (5 por padrão), sem zerar nenhum contador.
* O que está errado, sempre com o número medido, o limite e o porquê.

## O que ela aponta

| Problema | Limite |
|----------|--------|
| Workers desiguais | Um worker mais de 15% abaixo da mediana, sem tráfego |
| Steal nas CPUs do dataplane | Acima de 1% |
| Filas que não batem com os workers | Só nas placas por onde o dataplane encaminha (veja abaixo) |
| Worker fora do nó NUMA da placa |        |
| Hugepages a menos do que a caixa pediu |        |
| Thread principal | Dedicada numa caixa ociosa, ou compartilhada com um plano de controle ocupado |

Sobre as filas: a placa de gerência na VRF de gerência, uma placa desligada ou uma sem endereço e sem lado de CGNAT aparecem como verificadas, com o motivo. Elas não pedem filas no host nem reinício do dataplane.

## O que fazer

A recomendação vem em duas partes:

* **Na caixa:** as linhas exatas da VTY, e se cada uma pede reinício do dataplane ou reboot.
* **No hipervisor**, quando é uma VM: o princípio, um *hookscript* do Proxmox (`/var/lib/vz/snippets/prisma-pin.sh`), as linhas `qm set` e um bloco `<cputune>` do libvirt, gerados a partir do papel de cada vCPU desta caixa.

Os números das CPUs do host vêm como `HOST_*`, e o script se recusa a rodar enquanto sobrar um. Para que a caixa preencha esses números, cole a topologia do host, como explica a página seguinte.

# Próximo passo

[VM: fixar vCPUs e memória no hospedeiro](/s/wiki/doc/vm-fixar-vcpus-e-memoria-no-hospedeiro-bh5oxgtvO8)
