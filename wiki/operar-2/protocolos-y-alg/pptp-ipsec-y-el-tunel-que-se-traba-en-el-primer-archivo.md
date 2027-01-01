# PPTP, IPsec y el túnel que se traba en el primer archivo

Esta página explica cómo trata Prisma las VPN PPTP e IPsec, dónde están los límites, y su síntoma más engañoso: el túnel que conecta y se traba en el primer archivo grande.


:::info
**En pocas palabras:** PPTP usa el Call ID en lugar del puerto; las llamadas entrantes y el GRE fragmentado no se tratan. El túnel que se traba en el archivo grande es **PMTUD roto**; el equipo entrega el aviso ICMP, siempre que el túnel se haya levantado a través de él.

:::

# PPTP: el Call ID hace el papel del puerto

PPTP lleva los datos en **GRE**, un protocolo de túnel que no tiene puertos. Por eso el **Call ID** (el número que identifica la llamada) tiene que hacer el papel que haría el puerto.


:::info
La reescritura no cambia ningún tamaño, ningún número de secuencia se mueve, y cada mensaje se verifica con un *magic cookie* de 32 bits y con su propio campo de longitud antes de tocar un solo byte.

:::

Dos límites de PPTP que conviene conocer:

* **Las llamadas entrantes no se tratan.** El suscriptor que recibe llamadas, como concentrador, no tiene mapeo hasta que llega la llamada, y la llamada nunca llega.
* **El GRE fragmentado se descarta**, porque el fragmento no trae los campos que identifican la llamada.

# El túnel que conecta y se traba en el primer archivo

Conviene conocer este síntoma porque no parece un problema de CGNAT. El suscriptor lo va a describir de una forma que manda el diagnóstico hacia el lado equivocado:

> "La VPN conecta normal, navego en la intranet, pero cuando abro un archivo grande se traba."

Lo que está pasando es **PMTUD roto**. Cuando un router en el camino no puede llevar un paquete grande, devuelve un ICMP *fragmentation needed* que dice el tamaño que cabría.

Para TCP común existe una segunda red de protección: el *MSS clamp*, que usted activa con `tcp-mss` en el pool. Dentro de un túnel **no existe MSS que ajustar**: el ICMP es el único aviso que tiene el suscriptor. Si se pierde, los paquetes pequeños pasan, los grandes desaparecen, y nada en ninguna parte se queja.

El equipo entrega ese ICMP de vuelta al suscriptor, tanto para PPTP como para IPsec. También reescribe el paquete citado dentro de él, que es la mitad que importa: por ese paquete citado la máquina del suscriptor reconoce de qué conexión habla el aviso.

## Lo que esto le exige a usted

El túnel tiene que haberse establecido **a través de este equipo**. El aviso se ata a la llamada PPTP en el momento en que el servidor la acepta, y desaparece cuando la llamada se desconecta.

Un túnel que se levantó antes de que el equipo entrara en el camino no tiene ese vínculo hasta que se reconecta. En la práctica: después de poner el equipo en el camino, pídale al suscriptor que reconecte la VPN.

## Un límite honesto, solo de IPsec

Dos suscriptores detrás de la **misma dirección pública**, con túneles IPsec hacia el **mismo gateway**, no se pueden distinguir: ningún campo en la red los separa. El primero se queda con el vínculo; el segundo no.

Con PPTP esto no pasa, porque el Call ID que entrega el servidor separa las dos llamadas. Quien cae en este caso de IPsec se resuelve con **NAT-T** (IPsec dentro de UDP), que es lo que el CPE moderno hace solo.

# Síntoma, causa y qué hacer

| Síntoma | Causa probable | Qué hacer |
|---------|----------------|-----------|
| La VPN PPTP no conecta de ninguna manera | ALG `pptp` desactivado | revise `show cgnat alg` |
| El suscriptor no recibe llamadas PPTP desde afuera | las llamadas entrantes no se tratan | límite del producto |
| La VPN conecta y se traba en el archivo grande | PMTUD dentro del túnel, túnel anterior al equipo | pida que se reconecte el túnel |
| Un segundo suscriptor de la misma dirección pública no logra cerrar IPsec con el mismo gateway | límite de IPsec sin NAT-T | use NAT-T en el CPE |

# Ver también

* [Protocolos y ALG](/s/wiki-es/doc/protocolos-y-alg-EQ2SXh1xAu) — la visión general
* [Fragmentos y errores ICMP](/s/wiki-es/doc/fragmentos-y-errores-icmp-vcGfOhBZR7) — el PMTUD fuera de los túneles
