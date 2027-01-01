# policy-options: dónde se aplica una política y cómo comprobarla

Una política escrita no hace nada hasta que se aplica en algún lugar. Esta página muestra todos los lugares donde se puede usar una política y las herramientas para comprobar lo que hace antes y después del `commit`. Forma parte de [Política de enrutamiento (policy-options)](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN).


:::info
**En pocas palabras:** el uso más común es `import` y `export` en un vecino BGP. La misma política también sirve para exportar a OSPF e IS-IS, filtrar lo que se instala (`fib-policy`) y pasar rutas entre VRF (`vrf-import`). Para comprobar: `show policy` dice dónde está aplicada, `test policy` simula, `show policy route` explica una ruta que tiene el equipo.

:::

# Un ejemplo completo

Aplicar dos políticas en un vecino BGP y comprobar:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export SAIDA
 exit-address-family
 exit
```

```
prisma> show policy
policy-statement SAIDA
  terms: 2
  applied: neighbor 10.0.0.2 export, ospf export
```

El `import` filtra lo que llega del vecino; el `export`, lo que se le anuncia. Después del `commit`, `show policy` confirma dónde está vigente cada política.

# Los lugares donde se aplica una política

| Dónde | Comando | Para qué |
|-------|---------|----------|
| Vecino BGP | `neighbor <vecino> import\|export <política>` | Filtrar y modificar lo que entra y lo que sale de la sesión |
| IGP   | `export <política>` en `router ospf` o `router isis <nombre>` | Elegir qué se redistribuye a OSPF o a IS-IS |
| BGP, además del vecino | `default-originate`, `network`, `aggregate-address`, `advertise`, `table-policy` | Originar, agregar, anunciar bajo condición, decidir qué se instala |
| Tabla de reenvío | `fib-policy <protocolo> <política>` | Decidir qué de cada protocolo va al reenvío |
| Default del IGP | `default-information originate ... policy` | Decidir cuándo OSPF o IS-IS originan la ruta default |
| Entre VRF | `vrf-import <vrf>\|default policy <política>` | Pasar rutas de una VRF a otra |

# Dónde está cada tema

| Página | Qué responde |
|--------|--------------|
| [policy-options: aplicar en BGP](/s/wiki-es/doc/policy-options-aplicar-en-bgp-ZMKtoNvblO) | `import`, `export`, cadenas, default, network, agregado, anuncio condicional y `table-policy` |
| [policy-options: aplicar en OSPF, en IS-IS y en la FIB](/s/wiki-es/doc/policy-options-aplicar-en-ospf-en-is-is-y-en-la-fib-riwCVcNQS9) | `export` hacia el IGP, `fib-policy` y el default de OSPF y de IS-IS |
| [policy-options: rutas entre VRF (vrf-import)](/s/wiki-es/doc/policy-options-rutas-entre-vrf-vrf-import-hmLfUXNcuK) | Importar rutas de otra VRF o de la tabla default |
| [policy-options: show policy y los contadores](/s/wiki-es/doc/policy-options-show-policy-y-los-contadores-syaIHiarO2) | Dónde está la política, y cuántas rutas coincidieron con cada term |
| [policy-options: simular con test policy](/s/wiki-es/doc/policy-options-simular-con-test-policy-QTZFaGnKQ4) | Qué haría la política con un prefijo, con una ruta descrita o con una ruta del equipo |
| [policy-options: qué política decidió esta ruta](/s/wiki-es/doc/policy-options-que-politica-decidio-esta-ruta-AQ4bU118qZ) | `show policy route`: cada lugar por donde pasó una ruta |

# Ver también

* [Política de enrutamiento (policy-options)](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN) — la página que reúne este tema
* [policy-options: qué se rechaza](/s/wiki-es/doc/policy-options-que-se-rechaza-HrmZmDACf6) — lo que no acepta cada lugar
