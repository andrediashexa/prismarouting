# Instalação da appliance

A ISO é um **meio de instalação**, não uma appliance para uso direto. Ela dá boot sem credencial nenhuma, roda o produto para inspeção, e oferece um comando que a transforma em uma máquina com dono.


:::info
**Onde a caixa vai rodar?** Antes de instalar, siga o guia do seu caso, em passos curtos: [Servidor físico ou máquina virtual?](/s/wiki/doc/servidor-fisico-ou-maquina-virtual-HbjCzNlRoJ) · [Instalar num servidor físico](/s/wiki/doc/instalar-num-servidor-fisico-hruYN1ZI6p) · [Instalar numa VM no Proxmox](/s/wiki/doc/instalar-numa-vm-no-proxmox-f4UamIfngJ)

:::

A ISO fica em <https://prismarouting.com.br/releases/>, na pasta da versão, com o `sha256` ao lado. Nem toda versão traz ISO: as que só trazem o pacote de atualização são correções que se aplicam por cima de uma caixa já instalada. Por isso a pasta <https://prismarouting.com.br/releases/latest/> oferece **duas** coisas, cada uma com o seu `sha256`: a **ISO mais nova** (`prisma-routing-<versão>.iso`), que é a que se grava para uma máquina nova, e o **pacote de atualização mais novo** (`prisma-routing-<versão>-upgrade.tar.gz`), que é o que se aplica depois. Depois de uma versão só de correção as duas têm números diferentes, e isso é o esperado: a ISO é da última versão completa e o pacote é da correção mais recente.

Para uma máquina nova, baixe a ISO de `latest/` e confira antes de gravar: `sha256sum -c prisma-routing-<versão>.iso.sha256` tem que responder `OK`. Depois de instalada, leve a caixa para a versão mais nova pela própria VTY:

```
prisma> system upgrade
prisma> system upgrade <versão>
```

Sem versão, ele só diz qual versão a caixa roda e qual é a mais nova publicada. Com versão, baixa o pacote do diretório público, recusa o pacote se ele não bater com o `sha256` e aplica. O resto, inclusive o `save` antes do próximo reboot, está em [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X).

```mermaid
flowchart TD
    A["boot pela ISO"] --> B["VTY do meio de instalação"]
    B --> C["digitar <code>install</code>"]
    C --> D["escolher o disco<br/><i>menu por letras, maior primeiro<br/>o disco de boot nunca aparece</i>"]
    D --> E["hostname · fuso · volume de log<br/>espelho · rede de gerência · senha de root"]
    E --> F{"confirmar com a palavra<br/><code>yes</code>"}
    F -->|"Enter ou y não valem"| F
    F -->|yes| G["escreve no disco"]
    G --> H["reiniciar sem a mídia"]
```


:::info
Nenhum byte é escrito antes de **todas** as respostas estarem coletadas e válidas.

:::

## Instalando

Dê boot pela ISO. O console cai direto na VTY, logo abaixo do nome do produto:

```
Prisma Routing VTY <versão>
'?' for help, TAB to complete, 'configure' to edit, 'exit' to leave.

This is the installation medium: nothing here survives a reboot.
Type 'install' to install Prisma Routing onto a disk.

prisma> install
```

**Console serial ou monitor, tanto faz.** O menu do GRUB aparece no vídeo e na porta serial (ttyS0, 115200 8N1), e toda entrada dá boot com `console=tty0 console=ttyS0,115200` - as mesmas palavras que a caixa instalada recebe. O relatório do self-test e uma instalação não assistida saem na serial; o monitor continua mostrando as mensagens do kernel e a VTY em tty1. Até a 0.152.x a mídia não tinha `console=` nenhum, e uma máquina acessada só pela serial ficava muda até alguém editar a linha do GRUB à mão.

**Numa máquina virtual, o agente do hipervisor já vem instalado.** Desde a 0.156.0 a mídia instala o `qemu-guest-agent`, porque a maioria das caixas roda como VM num Proxmox ou outro KVM: com o canal do agente ligado na VM (`agent: 1` no Proxmox), o hipervisor consegue desligar a caixa por ele, congelar o disco para um backup e mostrar os endereços dela. O agente só sobe quando esse canal existe, então num servidor físico nada muda. Uma caixa instalada por mídia anterior e levada à versão nova com `system upgrade` **não** o recebe, porque o pacote de atualização não traz pacotes do sistema: instale com `apt-get install qemu-guest-agent` num shell de administrador (`start shell`).

O comando `install` existe na VTY **somente quando a máquina está rodando a partir do meio**. Em uma appliance já instalada ele não está na árvore de comandos e o instalador se recusa a rodar — um comando que sobrescreve o disco não deve ficar a um TAB de distância de `interface` num roteador em produção.

## Escolha do disco

Os discos aparecem em lista com letras, **maior primeiro**, com tamanho e modelo. O padrão (Enter) é o maior, porque é o disco que alguém colocou na máquina para segurar o sistema — o pendrive de 32 GB usado no boot não é.

```
Disks on this machine:
  a) /dev/sdb         932G  WD Black 1TB   <- default, the largest
  b) /dev/sda          32G  KINGSTON SA400

Install onto which disk (letter, or a device path) [a]:
```

Duas garantias:

* **O meio de onde o sistema deu boot nunca aparece na lista.** É justamente o disco que alguém com pressa escolhe, e sobrescrevê-lo falha no meio do caminho deixando os dois sistemas inutilizáveis.
* **Um caminho de dispositivo continua sendo aceito.** Scripts têm caminhos e pessoas têm hábitos.

A confirmação repete o disco com tamanho e modelo, e é respondida com a palavra `yes`:

```
  About to ERASE /dev/sdb  932G WD Black 1TB
  Everything on it is lost. This cannot be undone.
  Type 'yes' to install:
```

Enter vazio não é resposta. `y` também não. **Um disco não pode ser destruído segurando a tecla Enter.**

A rede e os registros da instalação têm página própria:

| Página | O que traz |
|--------|------------|
| [Instalação: a rede de gerência](/s/wiki/doc/instalacao-a-rede-de-gerencia-CcfLl60rrP) | a rede de gerência e o aviso da mídia antiga |
| [Instalação: registros, espelho em dois discos e instalação não assistida](/s/wiki/doc/instalacao-registros-espelho-em-dois-discos-e-instalacao-nao-assistida-ayo16jsPqX) | o volume de log, o espelho e a instalação sem perguntas |

## Tudo é perguntado antes de qualquer escrita

| Pergunta | Recusada quando |
|----------|-----------------|
| Disco alvo | não é dispositivo de bloco, ou é o meio de onde o sistema deu boot |
| Hostname | contém caracteres que um hostname não pode ter |
| Fuso horário | não existe essa zona em `/usr/share/zoneinfo` |
| Gigabytes do volume de log | não é número inteiro, é menor que 1 GB, ou deixaria o sistema com menos de 8 GB |
| Disco do espelho | é o disco alvo, a mídia de boot, uma partição, ou é pequeno demais para o volume de log |
| Placa de gerência | esta máquina não tem placa com esse nome |
| Endereço de gerência | não é `dhcp`, não é `none` e não é endereço com prefixo entre 1 e 32 |
| Gateway  | não é endereço, não está na sub-rede do endereço, ou veio junto com `dhcp` |
| Senha de root | está vazia, ou as duas digitações não conferem |

Nenhum byte é escrito no disco antes de todas as respostas estarem coletadas e válidas.

# Como conferir

Depois do primeiro boot sem a mídia:

* o console mostra o relatório do self-test, **sem nenhuma linha** `**[FAIL]**`;
* entre elas, `binary API registered, so pools can be configured` — sem ela a caixa roteia e responde, e nenhum pool pode ser criado;
* se você respondeu uma placa de gerência, uma linha `managed on <placa>` com o endereço embaixo dela - é por ali que você chega na caixa sem voltar ao console; se respondeu `none`, a linha `[info] no management network was asked for at install time`;
* `the dataplane runs in a container on this box` e `backplane: 128.0.0.0/8 in VRF prisma-bp, out of the main table` — a caixa instalada roda em containers o dataplane, o roteamento, o plano de gerência (onde fica a VTY) e o exportador de registros do CGNAT; o plano de gerência fala com o sistema por uma rede interna em `128.0.0.0/8` que fica numa tabela de rotas própria: os endereços reais em `128.x` continuam alcançáveis, pela caixa e pelos assinantes;
* `show version` responde com a versão do Prisma Routing, do dataplane e do roteamento;
* você consegue entrar com a senha definida durante a instalação.

A mídia de cada versão é instalada em disco e bootada sem a mídia antes de ser publicada: bootar a imagem live prova que ela dá boot, não que ela produz uma appliance que funciona.


:::success
Self-test **sem** `**[FAIL]**` e `show version` respondendo: a instalação está válida. "Pronto" sozinho não basta: é a linha da API binária que diz que um pool pode ser criado. O próximo passo é [Primeiros passos](/s/wiki/doc/primeiros-passos-TAWDdSrYG7).

:::

# Ver também

* [Acesso, login e papéis](/s/wiki/doc/acesso-login-e-papeis-VcE7gIbI1U) — onde você cai ao entrar, e quem pode o quê
* [Dimensionamento e requisitos](/s/wiki/doc/dimensionamento-e-requisitos-f42dC4k45s) — a máquina e o disco antes de instalar
* [Levar a caixa para uma versão nova](/s/wiki/doc/levar-a-caixa-para-uma-versao-nova-C09kO2kU8X) — depois de instalada
