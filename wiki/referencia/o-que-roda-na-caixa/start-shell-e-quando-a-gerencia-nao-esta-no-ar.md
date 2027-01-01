# start shell e quando a gerência não está no ar

Esta página diz onde o `start shell` cai, para onde vai o login quando o contêiner de gerência não está no ar, e como voltar às unidades antigas do systemd.


:::info
**Em poucas palavras:** o `start shell` abre um shell **no sistema**, só para `root` e `prisma-admin`. Se o contêiner de gerência cair, o login cai na VTY do sistema e a caixa continua acessível.

:::

# `start shell`

|     |     |
|-----|-----|
| Onde cai | **No sistema**, nunca dentro de um contêiner. Quem abre o shell é o processo que segura o seu terminal, não a VTY |
| Quem pode | `root` e contas do grupo `prisma-admin`. A VTY confere o papel, e o sistema confere de novo pelos próprios grupos antes de abrir; qualquer outra conta é recusada pelo nome do papel |
| Como volta | `exit` no shell volta para a VTY, com a configuração candidata intacta |

# Quando o plano de gerência não está no ar

Uma caixa cujo contêiner de gerência caiu **continua acessível**: o login cai na VTY do próprio sistema, como antes da versão 0.138. O mesmo acontece quando o serviço de portas não está rodando.

| Situação | Onde o login cai |
|----------|------------------|
| Normal   | Na VTY do contêiner de gerência, como a própria conta |
| Contêiner de gerência parado, ou serviço de portas fora do ar | Na VTY do sistema |
| O arquivo `/etc/prisma-routing/vty-on-host` existe | Na VTY do sistema, sempre |

Para pôr os logins de uma caixa de volta na VTY do sistema, num shell do sistema:

```
touch /etc/prisma-routing/vty-on-host
```

Apagar o arquivo devolve os logins ao contêiner de gerência no login seguinte.

# Voltar às unidades do systemd

Os contêineres substituem as unidades `vpp.service` e `frr.service`, que continuam instaladas. As três não podem rodar juntas, porque usam as mesmas placas, as mesmas hugepages e os mesmos sockets.


:::warning
Os dois comandos abaixo param o dataplane: o encaminhamento para e o bloco de portas e as sessões de todos os assinantes são descartados. Faça numa janela.

:::

O caminho de volta são dois comandos, num shell do sistema:

```
systemctl disable --now prisma-routing-containers.service
systemctl enable --now vpp.service frr.service
```

Uma caixa de volta às unidades continua respondendo pela placa que o dataplane segura, a configuração salva continua sendo aplicada no boot, e o autoteste deixa de falar em contêiner.

# Próximo passo

* [O kernel da caixa](/s/wiki/doc/o-kernel-da-caixa-D7IKiXGdT5)
