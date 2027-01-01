# Interface: endereço por DHCP

Esta página mostra como a caixa pede o próprio endereço por DHCP, o que é comum num link de filial. Serve também para montar dois links com um de reserva.


:::info
**Em poucas palavras:** `ipv4 address dhcp` faz o dataplane pedir uma **concessão** (o "empréstimo" de um endereço por um prazo) naquela interface. Com ela vêm o endereço, a rota padrão e os servidores DNS. `dhcp default-route distance` decide qual link vence quando há dois.

:::

# Exemplo: dois links por DHCP

```
interface enp3s0
 ipv4 address dhcp
 dhcp default-route distance 10
 exit
interface enp4s0
 ipv4 address dhcp
 dhcp default-route distance 20
 exit
```

* As duas interfaces pedem concessão.
* A `enp3s0` tem distância 10, então a rota padrão dela vence.
* A `enp4s0`, com distância 20, fica de reserva.

# O que vem com a concessão

| O quê | Para onde vai |
|-------|---------------|
| **O endereço** | Para a interface do dataplane e o par dela no Linux. O roteamento o enxerga como uma rede conectada |
| **A rota padrão** | Para o roteador que o servidor indicou, entregue ao roteamento com a distância de `dhcp default-route distance` |
| **Os servidores DNS** | Os da concessão preferida, gravados em `/etc/resolv.conf`, a não ser que `dns server` esteja configurado: ele manda sobre qualquer concessão |

## A distância da rota padrão

A **distância** diz qual rota ganha quando duas levam ao mesmo destino: a menor vence.

* Sem `dhcp default-route distance`, a distância é 254. Qualquer rota configurada (uma estática, o BGP de um túnel) ganha da concessão.
* Com dois links por DHCP, dê uma distância a cada um. A menor vence, e o outro link fica de reserva.
* Quando a concessão do preferido acaba, a rota dele sai e o tráfego passa ao outro sozinho.

# Regras e limites

* O endereço da concessão não aparece em `show running-config` nem vai para o arquivo salvo. O que se configura é `ipv4 address dhcp`.
* Uma interface tem o IPv4 por DHCP ou digitado, não os dois. O `commit check` recusa.
* Loopbacks e túneis não pedem concessão.
* Um túnel pode seguir o endereço que a concessão der: ver `tunnel source <interface>` em [Túneis GRE e IPIP](/s/wiki/doc/tuneis-gre-e-ipip-b6lznoUIcd).

Medido em laboratório:

* a concessão chegou 4,4 a 4,6 segundos depois do `commit`;
* quando o servidor trocou o endereço, a interface ficou 3,1 segundos sem endereço e voltou com o novo;
* quando o servidor sumiu, a concessão expirou no fim do prazo e a rota padrão passou para o outro link.

# Como saber se deu certo

`show dhcp client` mostra a concessão de cada interface:

```
prisma> show dhcp client
  enp3s0  bound
    address       192.0.2.106/24
    router        192.0.2.1, default route at distance 10, preferred
    server        192.0.2.1
    resolvers     192.0.2.53
    lease         120 s, renewed at 60 s, expires in 117 s
    followed by   tun0

  enp4s0  bound
    address       198.51.100.107/24
    router        198.51.100.1, default route at distance 20
    server        198.51.100.1
    resolvers     198.51.100.53
    lease         120 s, renewed at 60 s, expires in 117 s
```

Como ler:

| Campo | O que significa |
|-------|-----------------|
| `bound`, ao lado do nome | A interface tem uma concessão válida |
| `address` | O endereço recebido |
| `router` | O roteador da rota padrão e a distância dela. `preferred` marca a rota que está vencendo |
| `server` | O servidor DHCP que deu a concessão |
| `resolvers` | Os servidores DNS da concessão |
| `lease` | O prazo da concessão, quando ela foi renovada e quando expira |
| `followed by` | Os túneis que seguem o endereço desta interface |

Também ajudam:

* `show interface <nome>` mostra a concessão numa linha `dhcp`;
* `show log kind dhcp` registra uma concessão obtida, um endereço trocado, uma concessão perdida e os túneis que seguiram a troca.

# Próximo passo

* [Interface: endereço por PPPoE](/s/wiki/doc/interface-endereco-por-pppoe-AzLpjqagrE) — quando o provedor entrega o link em PPPoE
