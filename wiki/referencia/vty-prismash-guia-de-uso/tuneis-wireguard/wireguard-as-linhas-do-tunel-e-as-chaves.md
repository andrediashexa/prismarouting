# WireGuard: as linhas do túnel e as chaves

Esta página lista cada linha que um túnel WireGuard aceita, com o padrão, e explica como as chaves são criadas, mostradas e guardadas.


:::info
**Em poucas palavras:** obrigatórios são `tunnel mode wireguard`, `tunnel source`, a chave privada e a chave pública do par. Um par por túnel. Mudar qualquer linha reconstrói o túnel.

:::

# Exemplo

```
configure
 interface tun0
  tunnel mode wireguard
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel wireguard private-key generate
  tunnel wireguard peer-public-key 3p7bfXt9wbTTW2HC7OQ1Nz+DQ8hbeGdNrfx+FG+IK08=
  tunnel wireguard keepalive 10
  ipv4 address 10.255.0.1/30
  mtu 1420
  exit
 commit
```

# As linhas do túnel

**Pontas**

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `tunnel mode wireguard` | um túnel WireGuard | nenhum; obrigatório |
| `tunnel source <endereço\|interface>` | o endereço desta ponta, para onde o par envia. Com o nome de uma interface, a origem é o endereço que ela tiver. | nenhum; obrigatório |
| `tunnel destination <endereço>` | o endereço do par | nenhum: a caixa aprende no primeiro handshake do par |
| `tunnel wireguard listen-port <1-65535>` | a porta UDP em que esta ponta escuta | `51820`; um túnel por porta |
| `tunnel wireguard peer-port <1-65535>` | a porta do par, quando há destino | `51820` |

**Chaves**

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `tunnel wireguard private-key <chave>` ou `generate` | a chave desta ponta | nenhuma; obrigatória |
| `tunnel wireguard peer-public-key <chave>` | a chave pública do par | nenhuma; obrigatória |
| `tunnel wireguard preshared-key <chave>` ou `generate` | uma segunda chave opcional, igual nas duas pontas | nenhuma |

**Tráfego e manutenção**

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `tunnel wireguard allowed-prefix <prefixo>` | um prefixo de onde o par pode enviar; pode repetir | qualquer endereço |
| `tunnel wireguard keepalive <1-65535>` | segundos entre keepalives (pacotes pequenos que mantêm o caminho aberto) | desligado |
| `no tunnel wireguard ...` | remove a linha |        |

**Um par por túnel.** Cada túnel é um enlace ponto a ponto com contadores próprios. Um hub com várias filiais tem um túnel por filial, cada um na sua porta.


:::warning
**Mudar qualquer uma dessas linhas reconstrói o túnel** no mesmo `commit`: o par faz o handshake de novo e os contadores do túnel recomeçam do zero.

:::

# As chaves

| Como | O que acontece |
|------|----------------|
| `private-key generate` | digitado no prompt, mostra só a chave pública. O arquivo de configuração guarda a chave em si, para a caixa carregá-la no boot; o arquivo só é legível pelos administradores da caixa |
| `preshared-key generate` | mostra a chave **uma vez**, naquele prompt: o outro lado precisa da mesma chave, e nenhuma tela a mostra de novo |
| chave digitada inteira | 44 caracteres em base64, o formato do `wg genkey` e de outros fabricantes |
| `show tunnel` | dá a chave pública desta ponta a qualquer momento |


:::warning
**A chave privada e a chave pré-compartilhada nunca aparecem.** Toda tela (`show running-config`, `show configuration`, `show this`, `show configuration compare`) escreve `<set, not shown>` no lugar delas, e a API de gerência nunca as devolve: diz só se cada uma está definida e entrega a chave pública. Uma chave trocada no candidato aparece em `show configuration compare` como uma linha `-` e uma `+`, as duas mascaradas.

:::

# Próximo passo

[WireGuard: NAT, DHCP, roteamento e MTU](/s/wiki/doc/wireguard-nat-dhcp-roteamento-e-mtu-TxeaGHyKib)
