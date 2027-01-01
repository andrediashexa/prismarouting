# Tres trampas de enrutamiento

Esta página reúne tres problemas de enrutamiento que no dan un error obvio en ningún lado. Léala cuando una adyacencia no sube o una sesión BGP se cae sin motivo aparente.

# 1. La MTU heredada traba el OSPF

La **MTU** es el paquete más grande que acepta una interfaz. El TAP del `linux_cp` (la copia del puerto que ven Linux y el FRR) viene con la MTU de la interfaz del dataplane: 1500, el valor por defecto del equipo desde la 0.152.1, o 9000 en un equipo instalado antes de ella.

Una interfaz que hereda ese valor sin que el otro lado coincida deja la adyacencia OSPF detenida en Exchange.

**Qué hacer:** ajústela con `mtu` dentro del bloque `interface`. Cambia la interfaz del dataplane **y** su TAP, juntos.

Vale igual para el OSPFv3: también compara la MTU antes de cerrar la adyacencia, y se traba de la misma forma, sin ningún log que diga por qué. El `commit check` avisa cuando las dos mitades de la interfaz no coinciden. `ipv6 ospf6 mtu-ignore` es la salida cuando no se pueden igualar los dos lados.

# 2. IS-IS no va sobre IP

IS-IS corre directo sobre el enlace, no sobre IP. Eso cambia lo que tiene que estar bien para que suba la adyacencia, y un diagnóstico hecho por dirección IP no ve el problema.

# 3. El CGNAT comiéndose el propio plano de control

El **plano de control** es el tráfico del propio equipo: sesiones BGP, adyacencias OSPF e IS-IS.


:::warning
**Si un pool público contiene una dirección de peering, la sesión BGP se cae de forma intermitente sin nada obvio en ningún lado.**

Las sesiones BGP y las adyacencias OSPF/IS-IS terminan en las direcciones **del propio equipo**. El `bpa-out2in` corre en el arco `ip4-unicast`, antes del `ip4-lookup` y por lo tanto antes de que el `ip4-local` decida que el paquete es local — es decir, el CGNAT ve primero el paquete del BGP.

:::

Dos defensas, ambas obligatorias en el producto:


1. La creación del pool **se rechaza** cuando el conjunto público contiene una dirección configurada en una interfaz local. El error nombra la dirección y la interfaz.
2. Una dirección configurada **después** del pool no hay forma de rechazarla. Se informa con nivel de error en `show logging` — el operador lee eso, no el stderr del proceso del VPP.

En la práctica, las direcciones de pool normalmente **no** son direcciones de interfaz: llegan al equipo por una ruta del upstream, no por configuración local.

# Ver también

* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — la visión general
* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) — `mtu` y las líneas de OSPF e IS-IS en el puerto
