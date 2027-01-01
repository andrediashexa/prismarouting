# BGP: cuando el validador RPKI se cae

Esta página explica qué pasa con las rutas cuando el validador RPKI queda fuera de servicio, y cómo avisa el equipo. Por eso la política recomendada niega `invalid` y no desconfía de `notfound`.


:::info
**En pocas palabras:** la validación no se detiene de inmediato. El equipo sigue usando lo que el cache ya envió hasta el `expire_interval` (7200 segundos por defecto); después, toda ruta pasa a ser `notfound`. El `show bgp summary` le dice las dos cosas.

:::

# Por qué negar solo `invalid`


:::warning
Un validador que se cayó termina marcando **todo** como `notfound`. Una política que niega `invalid` sigue funcionando en ese estado. Una política que trata `notfound` como sospechoso pasa a degradar todas las rutas del equipo el día en que el cache quede fuera de servicio, y un cache fuera de servicio es algo ordinario, no una catástrofe.

:::

La primera falla cerrada para lo que el validador reprueba; la segunda falla cerrada para internet entera.

# Lo que dice el equipo

Con el cache activo, el resumen de BGP dice así:

```
  RPKI: 1 of 1 cache(s) connected
```

Y cuando desaparece:

```
  RPKI: 1 cache(s) configured, NONE connected
        validation is running on data the caches already sent, which expires;
        after that every route is notfound
```

Las dos mitades de la segunda frase importan:

* **La validación no se detiene de inmediato.** La tabla de prefijos que ya envió el cache sigue vigente, y solo expira después del `expire_interval` del propio enrutamiento: 7200 segundos por defecto.
* **Pero va a expirar.** Decir "nada está validado" lo mandaría a buscar un incidente que todavía no empezó; decir solo "cache fuera de servicio" ocultaría que va a empezar.

# Verificar a mano


:::info
En `show rpki cache-connection`, la línea de encabezado **Connected to group 1** sigue allí mientras el cache esté configurado. Medido setenta segundos después de que se mató el validador, todavía decía *Connected*. Quien dice la verdad es el marcador **(connected)** de cada cache, que desaparece en menos de un segundo. Todo en este producto lee el marcador; al verificar a mano, lea también el marcador.

:::

# Ver también

* [BGP: validación de origen (RPKI) y operar la sesión](/s/wiki-es/doc/bgp-validacion-de-origen-rpki-y-operar-la-sesion-hKd8B2WxC8): la página que reúne este tema
* [BGP: validación de origen (RPKI)](/s/wiki-es/doc/bgp-validacion-de-origen-rpki-nI5ucJ9ESw): el bloque `rpki` y el `expire_interval`
