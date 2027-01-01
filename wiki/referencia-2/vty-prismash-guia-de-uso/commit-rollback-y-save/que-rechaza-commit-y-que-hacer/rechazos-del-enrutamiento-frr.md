# Rechazos del enrutamiento (FRR)

Estos rechazos vienen del enrutamiento, que corre en el **FRR** (el conjunto de programas de enrutamiento del equipo: BGP, OSPF, IS-IS, rutas estáticas). Atención: dos de ellos se descubren **después** de aplicar, y en ellos el resto del commit ya está en vigor.

| Mensaje | ¿Se aplicó algo? |
|---------|------------------|
| `routing is configured and FRR is not answering` | no               |
| `FRR accepted <n> statement(s) of this commit and did not keep them` | **sí, el resto del commit** |
| `the routing half of this commit reached FRR and changed nothing` | **sí, el CGNAT y la configuración del propio equipo** |

# `routing is configured and FRR is not answering`

**Qué significa:** hay configuración de enrutamiento en la candidata y el enrutamiento no responde. Aplicar ahora significaría perder en silencio todo lo que es de enrutamiento. El rechazo viene en tres líneas, y la segunda y la tercera dicen hacia dónde **no** mirar:

```
error: routing is configured and FRR is not answering
    'systemctl status frr' and its journal say why; blaming the configuration
    for a daemon that is not running sends somebody to debug the wrong thing
```

**Qué hacer:** vea `systemctl status frr` y su journal. La configuración no es el problema. Un daemon que no está en pie no rechaza nada, no responde nada y no deja ningún log en la candidata; quien busque el error en la configuración va a buscar mucho tiempo.

# `FRR accepted <n> statement(s) of this commit and did not keep them`

**Este es el rechazo distinto.** No se decide antes de aplicar. El equipo entregó la configuración al enrutamiento, leyó de vuelta lo que este guardó, y descubrió que una parte no está. El descubrimiento solo existe después de aplicar.

```
error: FRR accepted 1 statement(s) of this commit and did not keep them
    router static / 203.0.113.0/24 next-hop blackhole
    this commit is NOT in effect as written, and nothing was rolled back: the
    rest of it is applied. 'rollback 1' puts the box back
    the configuration this box holds and the one FRR is running are not the
    same; 'show configuration' is this box's, 'start shell' then 'vtysh -c
    "show running-config"' is FRR's
```


:::warning
**No se deshizo nada, y el resto del commit está en vigor.** Esto contradice lo que vale para todos los demás rechazos. El CGNAT y la configuración del propio equipo están aplicados. Quien salga de aquí creyendo que el equipo está como estaba va a diagnosticar el equipo equivocado.

:::

* Las sentencias rechazadas aparecen una por línea, con el bloque al que pertenecen.
* Las marcadas con `<- not checked` son las que este equipo pasó sin leer: no tienen gramática aquí, fueron al enrutamiento palabra por palabra, y son las que el enrutamiento tiene más probabilidad de haber descartado.

**Qué hacer:**


1. `rollback 1` carga la revisión anterior en la candidata; usted la aplica con `commit`, como cualquier otra.
2. Para comparar las dos configuraciones que divergieron: `show configuration` muestra la de este equipo; `start shell` y después `vtysh -c "show running-config"` muestra la del FRR.

# `the routing half of this commit reached FRR and changed nothing`

La hermana de la anterior, también descubierta **después** de aplicar. El CGNAT y la configuración del propio equipo están en vigor, y ninguna de las sentencias nuevas de enrutamiento se aplicó. El equipo lista hasta cinco de ellas y dice las dos causas probables:

```
error: the routing half of this commit reached FRR and changed nothing
    all 2 new statement(s) are still outstanding
```

**Las causas:**

* La común es un daemon de enrutamiento detenido: `show version` dice cuáles están en pie.
* La otra es inofensiva: sentencias que repiten el valor por defecto del propio enrutamiento, que este no guarda.

En los dos casos el equipo no escribe `commit complete`, porque esa es la frase sobre la que se construye todo diagnóstico siguiente.

# Ver también

* [Lo que el commit rechaza, y qué hacer](/s/wiki-es/doc/que-rechaza-commit-y-que-hacer-4CZedKOFk7) — todos los mensajes
* [Política de enrutamiento: lo que la VTY verifica](/s/wiki-es/doc/politica-de-enrutamiento-que-verifica-la-vty-fyxP9Hx1go) — lo que `commit complete` pasó a significar
