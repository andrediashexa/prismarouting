# Interface: endereço por PPPoE

Esta página mostra como a caixa disca uma sessão PPPoE num link de provedor. É o caso de uma ONT ou de um modem em modo bridge na frente da caixa.


:::info
**Em poucas palavras:** `ipv4 address pppoe`, mais usuário e senha, faz a caixa discar sozinha naquela interface. A sessão traz o endereço, a rota padrão e os servidores DNS, como uma concessão DHCP. A caixa redisca sozinha quando a sessão cai.

:::

# Exemplo

```
interface enp3s0
 no shutdown
 ipv4 address pppoe
 pppoe username branch1
 pppoe password <a senha que o provedor deu>
 pppoe default-route distance 10
 exit
```

* `ipv4 address pppoe` liga a discagem nesta interface.
* `pppoe username` e `pppoe password` são o login que o provedor deu.
* `pppoe default-route distance 10` dá à rota padrão da sessão a distância 10.

# Os comandos

| Comando | O que faz | Padrão |
|---------|-----------|--------|
| `ipv4 address pppoe` | O IPv4 da interface, a rota padrão e os servidores DNS da caixa vêm de uma sessão PPPoE que a caixa disca nela | nenhum |
| `pppoe username <nome>` | O nome que o concentrador autentica (PAP ou CHAP, o que ele pedir) | nenhum; obrigatório |
| `pppoe password <senha>` | A senha. Nunca mais aparece, em tela nenhuma | nenhum; obrigatório |
| `pppoe service-name <nome>` | Disca só num concentrador que ofereça esse serviço | qualquer |
| `pppoe default-route distance <1-255>` | A distância da rota padrão que a sessão dá, contra qualquer outra rota para 0.0.0.0/0 | 254: qualquer rota configurada ganha |
| `no ipv4 address pppoe` | Para de discar e tira todas as linhas `pppoe` da interface |        |

O **concentrador** é o equipamento do provedor que atende a sessão PPPoE.

# O que a sessão traz

| O quê | Como fica |
|-------|-----------|
| **O endereço** | Numa interface de sessão da própria caixa (`pppoe-client0`), e no par dela no Linux, para o roteamento enxergar |
| **A rota padrão** | Por essa interface, com a distância de `pppoe default-route distance`. Com um segundo link por DHCP ou PPPoE numa distância maior, o tráfego passa a ele sozinho enquanto a sessão está fora, e volta quando ela volta |
| **Os servidores DNS** | Os que o concentrador deu, quando essa rota é a preferida e `dns server` não está configurado |

A caixa redisca sozinha: depois que o concentrador reinicia, quando a sessão cai e a cada boot.

# A senha e o que é salvo

* A senha é guardada como uma chave IPsec. `show running-config` mostra `pppoe password <set, not shown>`.
* O arquivo salvo tem a senha, para a caixa discar de novo depois de um reboot.
* O endereço da sessão não é configuração e não é salvo.
* Um túnel pode seguir esse endereço: `tunnel source enp3s0` toma o endereço que a sessão deu.

# O que o commit recusa

O `commit check` recusa:

* uma interface que disca e também tem IPv4 digitado ou por DHCP;
* uma interface sem usuário ou sem senha;
* uma interface que é também interface de acesso do servidor PPPoE (`pppoe` > `interface`);
* uma interface numa VRF.

```
error: no pppoe password
    interface enp3s0: the concentrator asks for a username and a password;
    'pppoe password <...>' gives it
```

O servidor PPPoE pode rodar na mesma caixa, em outra interface.

# O que foi medido

Em laboratório, contra um concentrador PPPoE, com PAP e com CHAP:

* a sessão levou tráfego 9 a 11 segundos depois do `commit`;
* com o concentrador reiniciado, a caixa discou de novo sozinha, e o tráfego voltou 9 a 12 segundos depois que ele caiu;
* com o concentrador fora, a rota padrão passou ao link DHCP em menos de 2 segundos, e voltou para a sessão quando o concentrador voltou: em 4 segundos, ou até uns 20 quando a caixa estava entre duas tentativas.

# Como saber se deu certo

`show pppoe client` mostra cada interface que disca:

```
prisma> show pppoe client
  enp3s0  up
    session       1, concentrator 2a:1f:b6:65:8b:b9
    address       100.64.0.10, peer 100.64.0.1
    interface     pppoe-client0, default route at distance 10, preferred
    resolvers     192.0.2.53, 192.0.2.54
    up for        4 s
    username      branch1
    followed by   tun0
```

| Campo | O que significa |
|-------|-----------------|
| `up`, ao lado do nome | A sessão está no ar |
| `session` | O número da sessão e o MAC do concentrador |
| `address` | O endereço que a caixa recebeu e o do outro lado (`peer`) |
| `interface` | A interface de sessão, a distância da rota padrão e se ela é a preferida (`preferred`) |
| `resolvers` | Os servidores DNS que o concentrador deu |
| `up for` | Há quanto tempo a sessão está no ar |
| `username` | O usuário que discou |
| `followed by` | Os túneis que seguem o endereço da sessão |

**Quando a sessão não sobe, a tela diz por quê**, nas palavras do protocolo:

* senha errada aparece como `last failure  PAP authentication failed`;
* um concentrador que não responde aparece como `Timeout waiting for PADO packets`.

Também ajudam:

* `show interface <nome>` tem uma linha `pppoe`;
* `show log kind pppoe-client` registra cada sessão que sobe, cada uma perdida e cada recusa.

# Próximo passo

* [Interface: o nome no Linux (linux-name)](/s/wiki/doc/interface-o-nome-no-linux-linux-name-sCqdA3ArTz) — como o roteamento enxerga cada porta
