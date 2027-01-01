# O comando install e a escolha do disco

Esta página mostra o boot pela mídia, o comando `install` e como o instalador protege você de apagar o disco errado.

# 1. Dê boot pela ISO

O console cai direto na VTY (a linha de comando da caixa), logo abaixo do nome do produto:

```
Prisma Routing VTY <versão>
'?' for help, TAB to complete, 'configure' to edit, 'exit' to leave.

This is the installation medium: nothing here survives a reboot.
Type 'install' to install Prisma Routing onto a disk.

prisma> install
```

**Console serial ou monitor, tanto faz.** O menu do GRUB aparece no vídeo e na porta serial (ttyS0, 115200 8N1). Toda entrada dá boot com `console=tty0 console=ttyS0,115200`, as mesmas palavras que a caixa instalada recebe.

* O relatório do self-test e uma instalação não assistida saem na serial.
* O monitor continua mostrando as mensagens do kernel e a VTY em tty1.
* Até a 0.152.x a mídia não tinha `console=` nenhum, e uma máquina acessada só pela serial ficava muda até alguém editar a linha do GRUB à mão.


:::info
**Numa máquina virtual, o agente do hipervisor já vem instalado.** Desde a 0.156.0 a mídia instala o `qemu-guest-agent`, porque a maioria das caixas roda como VM num Proxmox ou outro KVM. Com o canal do agente ligado na VM (`agent: 1` no Proxmox), o hipervisor consegue desligar a caixa por ele, congelar o disco para um backup e mostrar os endereços dela. O agente só sobe quando esse canal existe, então num servidor físico nada muda.

Uma caixa instalada por mídia anterior e levada à versão nova com `system upgrade` **não** o recebe, porque o pacote de atualização não traz pacotes do sistema. Instale com `apt-get install qemu-guest-agent` num shell de administrador (`start shell`).

:::

O comando `install` existe na VTY **somente quando a máquina está rodando a partir do meio**. Numa appliance já instalada ele não está na árvore de comandos e o instalador se recusa a rodar. Um comando que sobrescreve o disco não deve ficar a um TAB de distância de `interface` num roteador em produção.

# 2. Escolha o disco

Os discos aparecem em lista com letras, **maior primeiro**, com tamanho e modelo. O padrão (Enter) é o maior, porque é o disco que alguém colocou na máquina para segurar o sistema. O pendrive de 32 GB usado no boot não é.

```
Disks on this machine:
  a) /dev/sdb         932G  WD Black 1TB   <- default, the largest
  b) /dev/sda          32G  KINGSTON SA400

Install onto which disk (letter, or a device path) [a]:
```

Duas garantias:

* **O meio de onde o sistema deu boot nunca aparece na lista.** É justamente o disco que alguém com pressa escolhe, e sobrescrevê-lo falha no meio do caminho, deixando os dois sistemas inutilizáveis.
* **Um caminho de dispositivo continua sendo aceito.** Scripts têm caminhos e pessoas têm hábitos.

# 3. Responda às perguntas

O instalador pergunta hostname, fuso, volume de log, espelho, rede de gerência e senha de root. Cada uma está em [O que o instalador pergunta](/s/wiki/doc/o-que-o-instalador-pergunta-e0Bfap2rjk).

# 4. Confirme com `yes`

A confirmação repete o disco com tamanho e modelo, e é respondida com a palavra `yes`:

```
  About to ERASE /dev/sdb  932G WD Black 1TB
  Everything on it is lost. This cannot be undone.
  Type 'yes' to install:
```


:::warning
Enter vazio não é resposta. `y` também não. **Um disco não pode ser destruído segurando a tecla Enter.**

:::

Depois que o instalador escreve no disco, reinicie a máquina sem a mídia.

# Próximo passo

[O que o instalador pergunta](/s/wiki/doc/o-que-o-instalador-pergunta-e0Bfap2rjk)
