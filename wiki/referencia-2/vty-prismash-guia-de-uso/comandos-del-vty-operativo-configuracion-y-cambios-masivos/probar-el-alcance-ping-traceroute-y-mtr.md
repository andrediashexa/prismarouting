# Probar el alcance: ping, traceroute y mtr

Esta página muestra cómo probar, desde dentro de la VTY, si el equipo alcanza un destino. Sirve para cualquier cuenta, incluso una de solo lectura.


:::info
**En pocas palabras:** `ping`, `traceroute` y `mtr` funcionan en los dos modos y en cualquier nivel. Toda sonda termina sola: 5 paquetes por defecto, 100 como máximo, y un plazo de 300 segundos.

:::

# Ejemplo

```
prisma> ping 8.8.8.8
PING 8.8.8.8 (8.8.8.8) 56(84) bytes of data.
64 bytes from 8.8.8.8: icmp_seq=1 ttl=117 time=8.44 ms
...
--- 8.8.8.8 ping statistics ---
5 packets transmitted, 5 received, 0% packet loss, time 4006ms

prisma> traceroute 8.8.8.8 source 200.0.113.10
prisma> mtr 8.8.8.8 count 10
```

# Las tres sondas

| Comando | Qué hace | `count <n>` significa |
|---------|----------|---------------------|
| `ping <host>` | envía echo requests y muestra lo que volvió | cuántos paquetes    |
| `traceroute <host>` | el camino hasta un host, una línea por salto | tope de saltos      |
| `mtr <host>` | hace ping a todos los saltos del camino e imprime un reporte | cuántos ciclos      |

Las tres aceptan también `source <dirección>`, la dirección de origen.

**Cualquier cuenta puede ejecutarlas.** No cambian nada en el equipo, y quien es llamado para decir si el equipo alcanza un destino no siempre es quien puede configurarlo. Antes, el único camino era `start shell`, que es solo para administradores y entrega toda la capacidad de una vez.

# Toda sonda termina sola

* El valor por defecto son 5 paquetes; el máximo que acepta `count` es 100.
* Un plazo de 300 segundos interrumpe la herramienta que se trabe.
* Ctrl-C también vuelve al prompt, sin cerrar la sesión.

Esto es a propósito: una sonda que solo se detiene cuando alguien la interrumpe, escrita en la consola serial de un equipo en el rack por alguien que después se fue, dejaría esa consola inutilizable hasta que alguien volviera.

El `mtr` se ejecuta en **modo reporte**, no en pantalla completa: una pantalla curses en una consola serial a 115200 es ilegible.

# Lo que se rechaza en el prompt

| Usted escribió | El equipo dice |
|----------------|----------------|
| `ping`         | `ping: no host`, con la forma de uso |
| `ping 1.1.1.1 count` | `not an option of this statement`: la opción vino sin valor |
| `ping x;rm`    | `not a host`: un nombre es letra, dígito y guion en etiquetas separadas por punto |
| `ping 1.1.1.1 count 0` | `count out of range`: es un entero de 1 a 100 |
| `traceroute 1.1.1.1 source nome` | `not a source address`: el origen es una dirección, no un nombre |
| `mtr ...` en un equipo sin `mtr` | `this box has no mtr`, indicando el paquete que lo trae |

Nada de lo que usted escribe llega a un shell: el equipo arma la lista de argumentos y ejecuta el programa directamente.

# Ver también

* [Comandos del modo operacional](/s/wiki-es/doc/comandos-del-modo-operacional-4dTZ9ARVg9)
* [Comandos del VTY: operativo, configuración y cambios masivos](/s/wiki-es/doc/comandos-del-vty-operativo-configuracion-y-cambios-masivos-Sm7TjEZzzS): la visión general
