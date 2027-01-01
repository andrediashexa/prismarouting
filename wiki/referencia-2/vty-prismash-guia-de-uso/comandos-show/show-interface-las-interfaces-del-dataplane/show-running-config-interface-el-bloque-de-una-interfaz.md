# show running-config interface: el bloque de una interfaz

Esta página muestra cómo ver solo la configuración de una interfaz, sin leer el equipo entero. Úsela para verificar un puerto antes y después de cambiarlo.


:::info
**En pocas palabras:** `show running-config interface <nombre>` lee lo que está en efecto; `show configuration interface <nombre>` lee la candidata (lo que usted está editando). El nombre se completa con TAB.

:::

# Los comandos

```
show running-config interface <nome>
show configuration interface <nome>
```

# Ejemplo

```
prisma> show running-config interface ens16.3002
interface ens16.3002
 vlan 3002
 description PUBLICA
 ipv4 address 10.234.10.253/30
 mtu 1500
 cgnat outside
 exit
```

Aquí usted ve la subinterfaz `ens16.3002`, en la VLAN 3002, con una dirección, MTU 1500 y en el lado `outside` del CGNAT.

# Cómo funciona

* **El nombre se compara completo.** `ens16` no muestra también el bloque de `ens16.3002`.
* **Los secretos salen enmascarados**, exactamente como en `show running-config`.
* **Dos rechazos, porque son dos respuestas:**
  * una interfaz que tiene el dataplane y que no tiene nada configurado dice `that interface has no configuration block`;
  * un nombre que no es ninguna interfaz dice `no such interface`.
* El filtro `| section <nombre>` sigue funcionando, y sigue siendo la forma de leer cualquier bloque que no sea de interfaz.

# Ver también

* [show interface: las interfaces del dataplane](/s/wiki-es/doc/show-interface-las-interfaces-del-dataplane-EEaPmRFwie) — la visión general
* [Filtrar y paginar la salida de un show](/s/wiki-es/doc/filtrar-y-paginar-la-salida-de-un-show-fJxxFh8dVk) — el filtro `section`
