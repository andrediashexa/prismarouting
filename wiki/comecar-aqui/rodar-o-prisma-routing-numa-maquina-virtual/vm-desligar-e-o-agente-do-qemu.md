# VM: desligar e o agente do QEMU

Esta página explica como desligar a VM sem perder registros, e o que o agente do QEMU acrescenta.

# O botão Shutdown do hipervisor

O *Shutdown* do hipervisor envia o botão de energia (ACPI). A caixa desliga limpa: fecha os blocos no log de retenção e para os serviços antes de desligar. Medido num Proxmox: 41 segundos, dentro do tempo que o hipervisor espera antes de forçar.


:::warning
**Até a versão 0.139.0 a caixa ignorava esse botão.** Numa caixa nessa versão ou anterior, o *Shutdown* do hipervisor não faz nada. O desligamento forçado que vem depois é o mesmo que tirar o cabo de força: os blocos que o dataplane está segurando não são fechados no log de retenção. Atualize a caixa, ou desligue pela VTY.

:::

# O agente do QEMU

O **agente do QEMU** é um pequeno serviço dentro da VM que conversa com o hipervisor. Desde a 0.156.0 a instalação traz o `qemu-guest-agent`. Com o canal do agente ligado na VM (`agent: 1` no Proxmox), o hipervisor:

* desliga a caixa pelo agente;
* congela o disco antes de um backup;
* mostra os endereços da caixa no painel.

O agente só roda quando esse canal existe.


:::info
Uma caixa instalada por mídia anterior e atualizada com `system upgrade` não recebe o agente, porque o pacote de atualização não traz pacotes do sistema. Instale num shell de administrador com `apt-get install qemu-guest-agent`.

:::

# Desligar pela VTY

Desligue ou reinicie pela VTY (a linha de comando da caixa). Ela diz o custo antes de agir e fecha os blocos no caminho:

```
system shutdown
```

```
system reboot
```

# Próximo passo

[VM: a afinação que a caixa sugere](/s/wiki/doc/vm-a-afinacao-que-a-caixa-sugere-VfsTPU8fIC)
