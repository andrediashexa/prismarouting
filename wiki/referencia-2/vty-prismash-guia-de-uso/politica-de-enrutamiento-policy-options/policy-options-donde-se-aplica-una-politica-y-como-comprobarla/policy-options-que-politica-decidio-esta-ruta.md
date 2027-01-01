# policy-options: qué política decidió esta ruta

Esta página muestra el `show policy route`: para una ruta que tiene el equipo, indica en cada lugar por donde pasó qué term la decidió y qué hizo de verdad el enrutamiento. Úselo cuando una ruta no llegó adonde debía y usted quiere saber en qué punto se detuvo.


:::info
**En pocas palabras:** el enrutamiento no guarda qué term decidió cada ruta, solo cuántas rutas coincidieron con cada term. Por eso la respuesta es **simulada**, como en el `test policy ... rib`, y se muestra junto a lo que hizo el enrutamiento. Si los dos no coinciden, vale el enrutamiento.

:::

# Un ejemplo

```
prisma> show policy route 203.0.113.0/24
route 203.0.113.0/24
  neighbor 10.0.0.2 import: UP+TAIL
    simulated: accept, by UP term cust
    FRR: the path from 10.0.0.2 is in the BGP table: accepted
  table-policy: TBL
    simulated: accept, by no term: the default of the use
    FRR: zebra holds it from BGP
  fib-policy bgp: FIB
    simulated: accept, by term c
    FRR: zebra installed it
  ospf export, from bgp: OEXP
    simulated: accept, by term c
    FRR: ospfd originates it, as external
  neighbor 10.2.0.2 export: DN
    simulated: accept, by term mine
    FRR: advertised to 10.2.0.2
```

Léalo de arriba hacia abajo, como el camino de la ruta: entró por el `import` de `10.0.0.2`, pasó por la `table-policy` y por la `fib-policy`, se exportó a OSPF y se anunció a `10.2.0.2`. En cada punto:

* `simulated:` es el term que la simulación dice que decidió;
* `FRR:` es lo que hizo el enrutamiento: el camino en la tabla de BGP, el anuncio al vecino, la ruta en la tabla del enrutamiento y en el reenvío, el LSA externo de OSPF.

# El comando

| Comando | Modo | Qué muestra |
|---------|------|-------------|
| `show policy route <prefijo> [vrf <nombre>]` | operativo y configuración | Qué política decidió la ruta en cada lugar por donde pasó, junto a lo que hizo el enrutamiento. |

# Cómo leer los casos especiales

* **La simulación y el enrutamiento no coinciden:** la línea lo dice.
* **La simulación tuvo que suponer algo que no sabía:** también dice que la respuesta del enrutamiento es la que vale.
* **Ruta con el propio AS del equipo en el camino:** BGP la descarta antes de cualquier política, y aparece así, y no como rechazo de la política.
* **Origen del default, anuncio condicional y supresión de agregado:** no tratan de una ruta, y no aparecen aquí. Los contadores del `show policy <política>` indican con qué coincidieron (vea [policy-options: show policy y los contadores](/s/wiki-es/doc/policy-options-show-policy-y-los-contadores-syaIHiarO2)).

# Ver también

* [policy-options: dónde se aplica una política y cómo comprobarla](/s/wiki-es/doc/policy-options-donde-se-aplica-una-politica-y-como-comprobarla-LMa6HJU2md) — la página que reúne este tema
