# Placa sem driver no DPDK

Esta página explica os avisos que aparecem quando uma placa não tem driver no DPDK. O **DPDK** é o conjunto de drivers rápidos que o dataplane usa para falar direto com a placa, sem passar pelo Linux.

Nem toda placa tem driver no DPDK. As portas onboard de muitos servidores não têm: as do HP DL360 Gen9 (Broadcom BCM5719), por exemplo. Intel X520, X710 e i350 têm.


:::info
**Em poucas palavras:** a placa sem driver funciona mesmo assim, pelo driver do Linux, mas mais devagar. Para assinantes, use uma placa com driver no DPDK.

:::

# Os avisos

O Prisma avisa no login, no `show interface` e no `show hardware`:

| Aviso | O que quer dizer |
|-------|------------------|
| `NOT LOADED BY DPDK` | A porta encaminha, mas sem a capacidade de comutação do DPDK. O processador copia cada pacote. Serve para teste, gerência e pouco tráfego. |
| `NOT IN THE DATAPLANE (VPP)` | A porta não comuta nem roteia nada. Só o Linux a tem. |

A placa por onde a caixa é acessada continua no Linux.

# Dois outros casos

* **O DPDK tem driver, mas não consegue iniciar a placa.** O aviso diz `which could not start it`. A caixa devolve a placa ao driver do Linux e segue funcionando. A causa pode ser o firmware da placa ou, em servidores HP ProLiant, uma reserva de memória do próprio servidor. `system dataplane restart` tenta de novo pelo DPDK.
* **Nem o Linux tem driver.** A placa não vira interface, e o aviso a mostra pelo endereço PCI.

# Ver também

* [Conferir qual placa o dataplane pegou](/s/wiki/doc/conferir-qual-placa-o-dataplane-pegou-z06WXLSLAH)
* Volte para [A placa do dataplane](/s/wiki/doc/a-placa-do-dataplane-qual-a-caixa-reivindica-e-como-escolher-v3TNpcQhoz)
