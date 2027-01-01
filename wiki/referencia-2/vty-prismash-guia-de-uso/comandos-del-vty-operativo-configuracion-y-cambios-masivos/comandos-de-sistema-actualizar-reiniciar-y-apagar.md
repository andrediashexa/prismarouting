# Comandos de sistema: actualizar, reiniciar y apagar

Esta página reúne los comandos del modo operacional que actúan sobre la máquina completa: actualizar la versión, reiniciar el dataplane, reiniciar o apagar el equipo, abrir un shell e instalar desde la ISO.


:::info
**En pocas palabras:** casi todos exigen `root` o una cuenta con `operator`. Los que interrumpen el tráfico advierten el costo antes de actuar. `system upgrade` sin versión solo consulta, sin cambiar nada.

:::

# Ejemplo

```
prisma> system upgrade
```

Sin versión, el equipo indica qué versión ejecuta y cuál es la más nueva publicada. Con la versión (`system upgrade <versión>`), descarga el paquete, verifica el `sha256` y actualiza.

# Los comandos

| Comando | Qué hace | Quién puede |
|---------|----------|-------------|
| `system upgrade [<versión>]` | sin versión, indica qué versión ejecuta el equipo y cuál es la más nueva publicada, sin cambiar nada; con versión, descarga el paquete, lo rechaza si el `sha256` no coincide y ejecuta la actualización mostrando lo que ella dice. La versión en uso y las anteriores se rechazan | solo `root` o una cuenta con `operator`, como `system reboot` |
| `system dataplane restart` | detiene y vuelve a levantar el dataplane. Es lo que lleva a DPDK una placa agregada con el equipo en funcionamiento. Indica lo que cuesta antes de actuar | solo `root` o una cuenta con `operator`, como `system reboot` |
| `system reboot` | reinicia el equipo (advertencias abajo) | solo `root` o una cuenta con `operator` |
| `system shutdown` | apaga el equipo (advertencias abajo) | solo `root` o una cuenta con `operator` |
| `start shell` | abre un shell como proceso hijo; `exit` vuelve a la VTY | solo administradores: un shell en este equipo es toda la capacidad de una vez |
| `install` | instala Prisma Routing en un disco de esta máquina. **Solo existe al ejecutarse desde la ISO** |             |


:::warning
`**system dataplane restart**` **deja de reenviar y descarta el bloque de puertos de todos los suscriptores.**

:::

# `system reboot` y `system shutdown`

**Quién puede:** solo `root` o una cuenta con `operator` (el grupo `prisma-operator`, desde la 0.149.26). Ser `administrator` no basta: quien no tiene `operator` es rechazado antes de que ocurra cualquier cosa.

Antes de actuar, el equipo advierte lo que cuesta:

* todas las sesiones en este equipo terminan;
* el dataplane se detiene;
* **si hay algo vigente que el arranque no repone y no se guardó, eso se pierde en el arranque** (`save` lo conserva). Las cuentas, SSH y SNMP quedan en el equipo y no cuentan; por eso un appliance recién instalado, sin nada guardado, no recibe la advertencia;
* **si hay un** `**commit confirmed**` **sin confirmar, el equipo vuelve revertido** (`commit` lo confirma).

Las dos últimas advertencias se miden en el momento y solo aparecen cuando son verdaderas.

| Comando | Después |
|---------|---------|
| `system reboot` | el equipo vuelve solo tomando su placa; no hace falta escribir nada en su consola |
| `system shutdown` | el equipo queda apagado hasta que alguien lo vuelva a encender, y solo entonces vuelve tomando la placa por sí solo |

# Ver también

* [Comandos del modo operacional](/s/wiki-es/doc/comandos-del-modo-operacional-4dTZ9ARVg9)
* [Commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3): el `save` y el `commit confirmed` que mencionan las advertencias
