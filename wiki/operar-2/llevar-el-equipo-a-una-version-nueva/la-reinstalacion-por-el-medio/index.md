# La reinstalación por el medio

Esta página muestra cómo llevar el equipo a una versión nueva reinstalando desde el medio de instalación, cuando el paquete de actualización rechaza. Forma parte de [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF).


:::info
**En pocas palabras:** reinstalar **borra el disco entero**. Antes, saque la configuración del equipo, verifique que los registros ya están en el colector y que el trail tiene copia remota, y decida las contraseñas y comunidades nuevas. Después, instale, escriba la configuración de vuelta, `commit`, `save`, y recree cuentas y comunidades.

:::


:::warning
**Reinstalar borra el disco entero, incluso el volumen de log.** Ese volumen guarda:

* el **trail de configuración**, que permite decir qué definición de pool estaba vigente en un instante pasado. Sin él, la respuesta a una orden judicial sobre el mes pasado deja de ser sostenible;
* el **spill del exportador**, registros que el colector todavía no recibió;
* en un equipo que es el BNG, el **historial de sesiones PPPoE**, que dice quién tenía cada dirección interna.

Los registros de bloque en sí no están aquí: el equipo los exporta. Lo que está en el volumen muere en la reinstalación y **ningún comando de este producto lo trae de vuelta**. Un equipo reinstalado sigue respondiendo por el año de retención que ya corría.

:::

# Lo que no sobrevive

| Qué | ¿Sobrevive a la reinstalación? |
|-----|--------------------------------|
| La configuración vigente | **No.** Usted tiene que sacarla del equipo y escribirla de vuelta |
| Las contraseñas de las cuentas y las comunidades SNMP | **No**, y no se pueden copiar de la pantalla: el equipo las enmascara al imprimir la configuración |
| Las revisiones de rollback | **No**                         |
| El trail de configuración, el spill del exportador y el historial de sesiones PPPoE | **No**                         |
| Lo que ya se exportó a un colector IPFIX | **Sí**: está fuera del equipo, y la reinstalación no lo alcanza |
| Lo que ya se copió a un syslog remoto | **Sí**, por el mismo motivo    |

Las dos últimas líneas son la razón del orden de los pasos de abajo: lo que sobrevive es exactamente lo que ya estaba fuera del equipo antes de que alguien escribiera `yes`.


:::info
**¿Viene de HexaRouting?** El paquete de Prisma Routing siempre rechaza ese equipo, y hay dos cuidados más antes del `yes`. Vea [Si viene de HexaRouting: cuentas y el volumen de los registros](/s/wiki-es/doc/si-viene-de-hexarouting-cuentas-y-el-volumen-de-los-registros-1E6glahZDP).

:::

# Paso a paso

## 1. Anote la versión que está ejecutando

```
prisma> show version
```

Guarde la salida entera en el ticket de cambio.

## 2. Saque la configuración del equipo

```
prisma> show running-config
```

Es lo que está vigente en este instante. Copie la salida entera fuera de la sesión: está escrita para volver a escribirse en el prompt, una línea a la vez, y es el único formato de exportación que existe.


:::warning
**Las contraseñas y las comunidades SNMP salen enmascaradas.** El equipo no imprime hashes de contraseña ni comunidades SNMP en la pantalla, a propósito: un hash que aparece en una pantalla compartida durante un incidente es un hash que salió de la empresa.

La consecuencia es que la copia que usted sacó **no restaura ningún acceso**. Después de la reinstalación, las cuentas y las comunidades se definen de nuevo, a mano. Decida cuáles van a ser **antes** de la ventana.

:::

## 3. Verifique que los registros ya están fuera del equipo

**Modo BPA.** Los eventos de asignación van al colector IPFIX mientras el equipo trabaja, y lo que ya llegó al colector no se ve afectado. Lo que muere es lo que existe solo en el volumen del equipo. Si la exportación está detenida o atrasada, el hueco entre el colector y el equipo es lo que usted va a perder. Verifique con `show cgnat logging` que no hay spill pendiente.

**Modo determinístico.** No hay asignaciones que exportar: la prueba es el algoritmo más la configuración que estaba vigente, y es el trail el que dice cuál era. Verifique el trail y compare el resumen de arriba con la copia en su syslog remoto:

```
show cgnat history verify
  7 entries checked, chain intact
  head  seq 7 sha256 4e98de83…81f4
```


:::warning
Si no hay copia remota del trail, **deténgase aquí**. No se puede reconstruir después.

:::

## 4. Instale desde el medio nuevo

El procedimiento es el de [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM) y no cambia. Hay tres puntos diferentes cuando la máquina no es nueva:

* **El disco de destino es el mismo de antes**, con todo lo que tiene, y la confirmación con la palabra `yes` borra el disco entero.
* **La pregunta sobre cuántos gigabytes se quedan para el volumen de log se vuelve a hacer.** Responda al menos el mismo número de antes. Responder menos deja menos espacio para el trail, para el spill del exportador y, en un equipo que es el BNG, para el historial de sesiones PPPoE, sin que nada avise.
* **Si el equipo tenía espejo de registros en dos discos**, se vuelve a preguntar por el segundo disco y lo borra el mismo `yes`.

## 5. Escriba la configuración de vuelta

Entre con la contraseña definida durante la instalación y escriba, en modo de configuración, la configuración que sacó en el paso 2.

`commit` la hace valer ahora; `save` la hace sobrevivir al próximo arranque. Son cosas diferentes y las dos son necesarias: un equipo que recibió la configuración y no la guardó vuelve vacío en el primer reboot.


:::warning
**Un cambio remoto va con** `**commit confirmed**`**.** Un equipo recién instalado es un equipo en el que nadie verificó todavía qué interfaz es cuál, y es exactamente donde una dirección en el lugar equivocado corta el propio acceso de quien está escribiendo.

:::

## 6. Defina de nuevo lo que salió enmascarado

Recree las cuentas y sus contraseñas, y las comunidades SNMP. Nada de eso vino en la copia del paso 2, y un equipo que enruta sin que su NMS lo vea es un equipo del que nadie va a notar que se está enfermando.

# Cómo saber si salió bien

* El autotest del primer arranque sale **sin ninguna línea** `**[FAIL]**`.
* `show version` responde con la versión nueva, y la línea `plugin` coincide con ella.
* `show running-config` trae de vuelta lo que usted escribió, comparable línea por línea con la copia del paso 2, menos los valores enmascarados.
* Un suscriptor real navega, y `show cgnat subscriber` con su IP responde con la dirección pública y el rango de puertos.
* La NMS vuelve a consultar el equipo por SNMP.

# Ver también

* [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) — la página que reúne este tema
