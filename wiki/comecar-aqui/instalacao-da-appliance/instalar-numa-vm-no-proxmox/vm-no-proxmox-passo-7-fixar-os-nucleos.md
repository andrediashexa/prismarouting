# VM no Proxmox, passo 7: fixar os núcleos

O ajuste que tira os últimos engasgos da VM: prender cada vCPU num núcleo do host. A própria caixa gera tudo pronto para você.

# Por que fazer

Cada worker do Prisma fica 100% do tempo lendo a placa, sem pausa. Se o Proxmox colocar dois workers no mesmo núcleo físico, ou outra VM no núcleo de um worker, esse worker fica mais lento e perde pacotes. O tempo que o host "rouba" da VM aparece como **steal**.

Fixar os núcleos resolve isso: cada vCPU ganha um núcleo do host só para ela.

# 1. Colete dois dados no host

```
lscpu -e=CPU,NODE,SOCKET,CORE
cat /sys/bus/pci/devices/0000:5e:00.0/numa_node
```

O primeiro lista os núcleos do host; o segundo diz em qual processador a placa está.

# 2. Peça o ajuste à caixa

Na VTY do Prisma:

```
prisma> show system tuning advice host-topology
```

Cole a saída do `lscpu`. Numa linha à parte, escreva `nic-node <n>` com o número do segundo comando. Termine com uma linha vazia.

# 3. Aplique o que ela devolve

A caixa devolve três coisas prontas:


1. **Um hookscript**: salve no host em `/var/lib/vz/snippets/prisma-pin.sh` e ligue com `qm set <vmid> --hookscript local:snippets/prisma-pin.sh`.
2. **Linhas** `**qm set**` de memória: rode no shell do host.
3. **Uma linha para o kernel do host** com `isolcpus`: ponha em `/etc/default/grub`, rode `update-grub` e reinicie o host. Ela impede que qualquer outra coisa use os núcleos da VM.

Depois, **desligue e ligue** a VM pelo Proxmox. Reiniciar por dentro não basta para o hookscript valer.

A mesma saída traz uma tabela de 4 a 32 vCPUs dizendo quantos workers cada tamanho rende. Use para dimensionar uma VM nova.

# Próximo passo

[Passo 8: conferir e erros comuns](/s/wiki/doc/vm-no-proxmox-passo-8-conferir-e-erros-comuns-pQ5Xa0Azmy)
