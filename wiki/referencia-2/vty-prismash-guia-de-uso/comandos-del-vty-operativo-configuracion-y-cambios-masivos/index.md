# Comandos del VTY: operativo, configuración y cambios masivos

Esta página es el índice de los comandos de la VTY: qué existe en el modo operacional, qué existe en el modo de configuración y cómo cambiar muchas líneas a la vez. Forma parte de [VTY prismash — guía de uso](/s/wiki-es/doc/vty-prismash-guia-de-uso-gPIR8ZKwdC).


:::info
**En pocas palabras:** en el modo operacional (`prisma>`) usted mira, prueba y reinicia cosas. En el modo de configuración (`prisma# [edit]`) usted arma la candidata y la aplica con `commit`. Para cambiar un valor en muchas líneas, use `replace pattern`; para cambiar un nombre y todo lo que apunta a él, use `rename`.

:::

# Un ejemplo comentado

Una sesión típica pasa por los dos modos:

```
prisma> ping 8.8.8.8
prisma> mtr 8.8.8.8 count 10
```

Primero usted verifica si el equipo alcanza el destino (cualquier cuenta puede). Después entra en configuración, cambia un /30 en toda la candidata y revisa antes de guardar:

```
prisma# [edit] replace pattern "200\.150\.0\.16/30" with 200.150.0.20/30 | compare
```

El `| compare` solo muestra lo que cambiaría. Sin él, el cambio va a la candidata, y el `commit` lo aplica.

# Las páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [Comandos del modo operacional](/s/wiki-es/doc/comandos-del-modo-operacional-4dTZ9ARVg9) | Cada comando de `prisma>`: ver, monitorear, probar, limpiar sesiones, revisiones |
| [Comandos de sistema: actualizar, reiniciar y apagar](/s/wiki-es/doc/comandos-de-sistema-actualizar-reiniciar-y-apagar-1Q7bcDsq1u) | `system upgrade`, `system dataplane restart`, `system reboot`, `system shutdown`, `start shell`, `install` |
| [Probar el alcance: ping, traceroute y mtr](/s/wiki-es/doc/probar-el-alcance-ping-traceroute-y-mtr-c7JmboQq4c) | Las tres sondas, sus límites y lo que se rechaza |
| [Comandos del modo de configuración](/s/wiki-es/doc/comandos-del-modo-de-configuracion-TgWovFjAVy) | Cada bloque y comando de `[edit]`, y dónde está la página de cada uno |
| [Declaraciones que cambiaron de lugar](/s/wiki-es/doc/declaraciones-que-cambiaron-de-lugar-r0nVzhz2BK) | Las formas antiguas del CGNAT, de las rutas estáticas, del dataplane, de NAT64 y de RADIUS |
| [replace pattern: cambiar un texto en muchas líneas](/s/wiki-es/doc/replace-pattern-cambiar-un-texto-en-muchas-lineas-9fTnMQTU0u) | Cambiar una expresión en toda la candidata o en un nivel, con ensayo |
| [rename: renombrar y seguir las referencias](/s/wiki-es/doc/rename-renombrar-y-seguir-las-referencias-OWzcXPzbgg) | Renombrar un pool, una lista, una route-map, un peer-group o una interfaz |

# Ver también

* [VTY prismash — guía de uso](/s/wiki-es/doc/vty-prismash-guia-de-uso-gPIR8ZKwdC): la página que reúne este tema
* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX): todo lo que muestra el equipo
