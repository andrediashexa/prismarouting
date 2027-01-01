# Serviços: os containers e a VTY

Esta página explica onde roda a VTY, o que ela pode fazer no host e o que a caixa prepara antes de subir os containers.

# A VTY roda no container de gerência

A VTY roda em `prisma-routing_mgmt_1`. O login cai nela com o próprio usuário e os próprios grupos, então o papel de cada conta é o mesmo de antes.

O container só tem uma rede interna própria, que alcança o host e nada além dele. Ele lê do host, só leitura, o que a VTY precisa saber da caixa: as placas, as rotas, os núcleos, se a caixa está na mídia de instalação.

# O que age no host passa pelo host

| Comando | Onde roda |
|---------|-----------|
| `ping`, `traceroute`, `mtr` | saem pela rede do host |
| `install`, `system upgrade`, `system dataplane restart` | rodam na VTY do host, no mesmo terminal. Para uma conta com `operator` que não é root, a atualização e o reinício do dataplane rodam no host como uma unidade própria, e a VTY mostra o que ela escreve |
| `start shell` | abre um shell no host, só para `root` e para contas com o papel `administrator`. Qualquer outra conta recebe a recusa, e um comando que ela passe pelo `ssh` é executado pela VTY, com o papel dela, e não por um shell |


:::info
**Ninguém fica trancado para fora.** Se o container não estiver no ar, a VTY roda no host. Para voltar a VTY para o host numa caixa: `touch /etc/prisma-routing/vty-on-host`.

:::

# O que a unit faz antes de subir os containers

Cada uma destas etapas existe porque uma caixa que a pulou subiu errada:


1. **Carrega as imagens** que a mídia trouxe (`/usr/lib/prisma-routing/images.tar.gz`) e escreve a tag encontrada onde o compose a lê. Sem isso, a caixa pediria uma imagem a um registry, e um appliance não tem rota para nenhum.
2. **Escreve o nó de device da placa** que este boot vinculou, porque qual nó é depende do driver que a caixa conseguiu usar.
3. Depois de subir, **entrega o segmento da API binária ao grupo** `**vpp**`. É o que permite uma conta de operador configurar a caixa.

# Duas decisões que valem entender

* **Nenhuma unit "puxa" um dataplane.** `Requires=` e `Wants=` *iniciam* o que nomeiam: numa caixa em containers, isso subiria um segundo dataplane ao lado do que está rodando. O que existe é `After=`, que só ordena.
* **Não existe** `**ExecStop**` **que apague configuração.** A configuração vive no VPP. Parar o serviço **não** apaga pools de produção: remover um pool é ação do operador, pela VTY.

# Próximo passo

[Serviços: quando o dataplane desiste ou demora](/s/wiki/doc/servicos-quando-o-dataplane-desiste-ou-demora-AL2iWCiH7K)
