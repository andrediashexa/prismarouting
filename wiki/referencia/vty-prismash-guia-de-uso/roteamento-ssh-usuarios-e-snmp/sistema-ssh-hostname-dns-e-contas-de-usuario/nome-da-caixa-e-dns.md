# Nome da caixa e DNS

Esta página mostra como dar nome à caixa e escolher os servidores DNS que ela consulta, sem editar arquivos do sistema à mão.


:::info
**Em poucas palavras:** `hostname <nome>` muda o nome do Linux, o `sysName` do SNMP e o prompt. `dns server <endereço>` define até três servidores DNS; enquanto houver um, o DHCP para de mexer no DNS.

:::

# Nome da caixa (hostname)

```
configure
 hostname cgnat-sp1
 commit
```

O nome da caixa fica num lugar só: o do Linux (o que `hostname` responde, o `/etc/hostname` e a linha `127.0.1.1` do `/etc/hosts`) e o `sysName` que o SNMP responde. Antes da versão 0.145.0, mudar o nome era editar esses arquivos à mão.

| Comando | O que faz |
|---------|-----------|
| `hostname <nome>` | dá o nome à caixa |
| `no hostname` | volta ao nome padrão da instalação, `prisma-routing` |

**As regras do nome:** letras, dígitos e hífens, com pontos separando as partes, até 64 caracteres, e **começando por letra** — o FRR recusa qualquer outro.

* `show running-config` mostra o nome que a caixa tem agora.
* Uma configuração salva antes da 0.145.0 não tem essa linha e não muda o nome da caixa ao carregar; o primeiro `save` depois do upgrade passa a gravá-la.
* Os daemons do FRR recebem o nome no `commit`, mas continuam mostrando o nome com que foram iniciados.

## O prompt mostra o nome

A partir da versão 0.148.0, **o prompt mostra o nome da caixa**: `cgnat-sp1>` no modo operacional e `cgnat-sp1# [edit]` no de configuração.

* Ele muda logo depois do `commit` que renomeia a caixa, na mesma sessão.
* Uma caixa com o nome padrão da instalação (`prisma-routing`) continua mostrando `prisma>`, como nas telas deste guia.
* Um nome com mais de 20 caracteres aparece cortado, com um `~` no fim.

# DNS

```
configure
 dns server 1.1.1.1
 dns server 2606:4700::1111
 commit
```

Os servidores DNS que a caixa consulta, sem editar `/etc/resolv.conf` à mão.

| Comando | O que faz |
|---------|-----------|
| `dns server <endereço>` | acrescenta um servidor; até três, consultados na ordem em que foram digitados |
| `no dns server <endereço>` | remove um |

* Um quarto servidor é recusado, porque o sistema só consulta os três primeiros, e um quarto apareceria na configuração sem nunca ser usado.
* **Numa caixa com gerência por DHCP, o DHCP para de mexer no DNS enquanto houver** `**dns server**` **configurado.** Sem isso, a próxima renovação do lease colocaria de volta os servidores do DHCP, sem aviso. Removido o último `dns server`, a caixa volta a usar o que o DHCP (ou a instalação) tinha definido.
* `show running-config` mostra os `dns server` que foram configurados pela VTY. Os servidores recebidos do DHCP não aparecem ali, porque não são uma configuração sua.

# Comando por ssh cai no VTY

`ssh <conta>@<caixa> "show cgnat pool"` é executado pelo VTY, com o papel da conta.

* Só root e administradores (`prisma-admin`) recebem um shell do sistema, seja por comando direto, por `scp`/`rsync` ou quando o VTY falha.
* Uma conta de CGNAT ou somente leitura que tenta um comando do sistema recebe uma explicação, e a sessão termina.

# Como saber se deu certo

Depois do `commit`, o prompt mostra o nome novo, e `show running-config` mostra o `hostname` e os `dns server`.

# Próximo passo

* [Contas de usuário e papéis](/s/wiki/doc/contas-de-usuario-e-papeis-ybfcluznxx)
