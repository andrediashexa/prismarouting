# show bgp, ospf e isis: la adyacencia y lo que llegó a reenviarse

Esta página muestra cómo verificar las sesiones BGP, OSPF e IS-IS y si sus rutas llegaron al dataplane. Úsela cuando una adyacencia no levanta o cuando el enrutamiento parece sano y el tráfico no pasa.


:::info
**En pocas palabras:** son cinco comandos: `show bgp summary`, `show ospf neighbor`, `show ospf interface`, `show isis adjacency` y `show isis interface`. Lo que agregan a lo que el enrutamiento ya responde es la **última línea**: cuántos prefijos de ese protocolo están en la tabla que realmente reenvía.

:::

**Por qué importa la última línea.** Una ruta que tiene el enrutamiento y que el dataplane nunca recibió es invisible en cualquier comando que responda por el enrutamiento. Miradas por separado, las dos mitades parecen sanas.

# Ejemplo: `show ospf neighbor`

```
prisma> show ospf neighbor
  Neighbour         Interface      State            Dead       Up
  10.0.0.2          vppwan0        Full/DR          38         00:12:41

  1 adjacency(ies), 1 full
  all 3 OSPF prefix(es) are in the forwarding table
```

| Columna | Qué significa |
|---------|---------------|
| `Neighbour` | El vecino     |
| `Interface` | La interfaz, con el nombre que ve el enrutamiento |
| `State` | El estado de la adyacencia; `Full` es la adyacencia completa |
| `Dead`  | Segundos hasta dar al vecino por caído, si no llega nada |
| `Up`    | Cuánto tiempo lleva levantada la adyacencia |

**Lo normal:** el conteo de adyacencias coincide con el de `full`, y la última línea dice `all ... prefix(es) are in the forwarding table`.

**Lo que indica un problema:** cuando algún prefijo no llegó, la línea dice **cuántos** y nombra hasta cinco:

```
  2 of 7 OSPF prefix(es) are NOT in the forwarding table
    10.20.0.0/24
    10.20.1.0/24
    'show route verbose' compares the two tables in full
```

# `show bgp summary`

Trae una línea por sesión: vecino, AS, estado, prefijos recibidos y cuánto tiempo lleva levantada. Después vienen el conteo de sesiones establecidas y la misma última línea sobre la tabla que reenvía. El resto de `show bgp` se transmite al enrutamiento sin cambios.

# La adyacencia que se detiene en `Exchange`

`show ospf neighbor` es donde el equipo dice algo que el enrutamiento no dice: **una adyacencia que no sale de** `**Exchange**` **casi siempre es MTU**.

* OSPF lleva la MTU de la interfaz dentro de los paquetes de descripción de la base.
* Quien los recibe descarta los que anuncian una MTU mayor que la suya **sin registrar nada, en los dos lados**.
* Es la falla que cuesta una tarde en lugar de un minuto.

El equipo no tiene cómo saber la MTU del otro lado, pero sabe lo que **él** está anunciando, y ese es el número que hay que comparar. En este equipo, quien anuncia es la interfaz del lado del sistema, que empieza en la MTU de la interfaz del dataplane: 1500 desde la 0.152.1, 9000 en un equipo instalado antes. Verifique los dos lados antes que nada. Si no puede igualarlos, `ip ospf mtu-ignore` en la interfaz es la salida.

# `show ospf interface` y `show isis interface`

Muestran lo que cada protocolo cree sobre cada interfaz, junto a lo que tiene el dataplane.

```
prisma> show isis interface
  Interface      Area       Circuit   State      Level   Metric   Neighbours
  vppwan0        CORE       0x1       Up         L2      10       0
```

En IS-IS, esa pantalla responde una pregunta específica: un circuito `Up` con **cero** vecinos, y por qué.

**Cero vecinos en un circuito** `**Up**` es el síntoma de que IS-IS no se está entregando al sistema. Las tramas de IS-IS no viajan sobre IP: viajan directamente sobre el enlace, y hay que entregarlas explícitamente. Sin eso, el equipo arranca, hace commit sin errores, el proceso de IS-IS levanta, la configuración se lee de vuelta correcta **y la adyacencia nunca se forma**. La pantalla lo dice, en lugar de dejarlo a usted con un contador.

`show isis adjacency` es la misma lectura por vecino, con la misma última línea sobre la tabla que reenvía.

# Ver también

* [show route: la tabla que reenvía](/s/wiki-es/doc/show-route-la-tabla-que-reenvia-v36RQy6civ) — `show route verbose` compara las dos tablas completas
* [Interfaz: OSPF e IS-IS en el puerto](/s/wiki-es/doc/interfaz-ospf-e-is-is-en-el-puerto-Sk7UlPl04r) — las líneas de OSPF e IS-IS en la interfaz
* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — la visión general y la guía
