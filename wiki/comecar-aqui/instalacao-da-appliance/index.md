# Instalação da appliance

Esta página explica como a ISO instala o Prisma Routing num disco, o que ela pergunta e como automatizar. A ISO é um **meio de instalação**, não uma appliance para uso direto: ela dá boot sem credencial nenhuma, roda o produto para inspeção, e oferece um comando que a transforma em uma máquina com dono.


:::info
**Onde a caixa vai rodar?** Antes de instalar, siga o guia do seu caso, em passos curtos: [Servidor físico ou máquina virtual?](/s/wiki/doc/servidor-fisico-ou-maquina-virtual-HbjCzNlRoJ) · [Instalar num servidor físico](/s/wiki/doc/instalar-num-servidor-fisico-hruYN1ZI6p) · [Instalar numa VM no Proxmox](/s/wiki/doc/instalar-numa-vm-no-proxmox-f4UamIfngJ)

:::


:::info
**Em poucas palavras:** baixe a ISO de `latest/` e confira o `sha256`, dê boot por ela, digite `install`, responda às perguntas e confirme com a palavra `yes`. Nenhum byte é escrito antes de **todas** as respostas estarem coletadas e válidas.

:::

# Roteiro

| Página | O que ela responde |
|--------|--------------------|
| [Baixar a ISO e conferir](/s/wiki/doc/baixar-a-iso-e-conferir-3B1CjOR6S6) | Onde fica a ISO, a diferença entre ISO e pacote de atualização, e como conferir |
| [O comando install e a escolha do disco](/s/wiki/doc/o-comando-install-e-a-escolha-do-disco-fBxkzBOCIb) | O boot pela mídia, o console, a lista de discos e a confirmação |
| [O que o instalador pergunta](/s/wiki/doc/o-que-o-instalador-pergunta-e0Bfap2rjk) | Cada pergunta, e quando a resposta é recusada |
| [Instalação: a rede de gerência](/s/wiki/doc/instalacao-a-rede-de-gerencia-CcfLl60rrP) | A rede de gerência e o aviso da mídia antiga |
| [Instalação: registros, espelho em dois discos e instalação não assistida](/s/wiki/doc/instalacao-registros-espelho-em-dois-discos-e-instalacao-nao-assistida-ayo16jsPqX) | O volume de log, o espelho e a instalação sem perguntas |
| [Conferir o primeiro boot](/s/wiki/doc/conferir-o-primeiro-boot-eK5slihrw5) | As linhas do self-test que dizem que a instalação está válida |

# Como saber se deu certo

Depois do primeiro boot sem a mídia, o self-test não mostra nenhuma linha `[FAIL]`, mostra `binary API registered, so pools can be configured`, e `show version` responde. O detalhe de cada linha está em [Conferir o primeiro boot](/s/wiki/doc/conferir-o-primeiro-boot-eK5slihrw5).

# Ver também

* [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U): onde você cai ao entrar, e quem pode o quê
* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s): a máquina e o disco antes de instalar
* [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X): depois de instalada
