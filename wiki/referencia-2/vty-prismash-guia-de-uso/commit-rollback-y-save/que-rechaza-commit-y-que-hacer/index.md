# Qué rechaza commit, y qué hacer

Esta página le ayuda a encontrar el rechazo del `commit` que tiene en pantalla y a saber qué hacer. Forma parte de [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3).


:::info
**En pocas palabras:** casi todo rechazo se decide **antes** de que el equipo toque nada: no se aplica nada y la candidata queda como está. Hay dos mensajes que son la excepción: los del enrutamiento que se descubren **después** de aplicar. En ellos, el resto del commit **sí** está en vigor.

:::

# Por qué el `commit` rechaza

Rechazar es lo más fuerte que hace este equipo. Conoce al mismo tiempo el estado del equipo y el cambio, y hay casos en los que aplicar significa perder el equipo.

En los rechazos comunes **no se aplica nada**: la candidata queda como está y usted sigue en la sesión.


:::warning
**Hay dos mensajes que no funcionan así:** `FRR accepted <n> statement(s) of this commit and did not keep them` y `the routing half of this commit reached FRR and changed nothing`. Los dos se descubren después de que el enrutamiento ya recibió la configuración, y en ellos el resto del commit está aplicado. Antes de salir de un error creyendo que el equipo está intacto, lea el mensaje: dice cuál de los dos casos tiene en pantalla.

:::

Los mensajes aparecen en inglés, porque es lo que imprime el equipo. Están aquí para que usted encuentre el suyo.

# Encuentre su mensaje

| Mensaje | Dónde se explica |
|---------|------------------|
| `this change locks everybody out` | [Rechazos de acceso: SSH y cuentas](/s/wiki-es/doc/rechazos-de-acceso-ssh-y-cuentas-z3klTPNAfe) |
| `this change leaves nobody able to configure the box` | [Rechazos de acceso: SSH y cuentas](/s/wiki-es/doc/rechazos-de-acceso-ssh-y-cuentas-z3klTPNAfe) |
| `cgnat logging enable: UDP export has no collector` | [Rechazos de CGNAT y de pool](/s/wiki-es/doc/rechazos-de-cgnat-y-de-pool-J9R7aRBTOt) |
| `pool '<nombre>': no prefix-inside` / `no prefix-outside` | [Rechazos de CGNAT y de pool](/s/wiki-es/doc/rechazos-de-cgnat-y-de-pool-J9R7aRBTOt) |
| `pool '<nombre>' would be refused` | [Rechazos de CGNAT y de pool](/s/wiki-es/doc/rechazos-de-cgnat-y-de-pool-J9R7aRBTOt) |
| `block-stride applies to bpa pools only, not to pool <nombre>` | [Rechazos de CGNAT y de pool](/s/wiki-es/doc/rechazos-de-cgnat-y-de-pool-J9R7aRBTOt) |
| `this box has no interface <nombre>` y `interface <nombre>: this box has no such interface` | [Rechazos de interfaz, bundle, ruta y dataplane](/s/wiki-es/doc/rechazos-de-interfaz-bundle-ruta-y-dataplane-de7SrSn1Om) |
| `a bundle member this box does not have`, `a port in two bundles`, `a bundle member with config of its own` | [Rechazos de interfaz, bundle, ruta y dataplane](/s/wiki-es/doc/rechazos-de-interfaz-bundle-ruta-y-dataplane-de7SrSn1Om) |
| `this next hop is on no connected network: <próximo salto>` | [Rechazos de interfaz, bundle, ruta y dataplane](/s/wiki-es/doc/rechazos-de-interfaz-bundle-ruta-y-dataplane-de7SrSn1Om) |
| `cannot reach the dataplane: <motivo>` | [Rechazos de interfaz, bundle, ruta y dataplane](/s/wiki-es/doc/rechazos-de-interfaz-bundle-ruta-y-dataplane-de7SrSn1Om) |
| `routing is configured and FRR is not answering` | [Rechazos del enrutamiento (FRR)](/s/wiki-es/doc/rechazos-del-enrutamiento-frr-66CdvzWDj7) |
| `FRR accepted <n> statement(s) of this commit and did not keep them` | [Rechazos del enrutamiento (FRR)](/s/wiki-es/doc/rechazos-del-enrutamiento-frr-66CdvzWDj7) — **aplicado en parte** |
| `the routing half of this commit reached FRR and changed nothing` | [Rechazos del enrutamiento (FRR)](/s/wiki-es/doc/rechazos-del-enrutamiento-frr-66CdvzWDj7) — **aplicado en parte** |

# Y las dos que no son rechazo, sino pedido explícito

`commit remap` y `commit cutoff` existen porque son las dos peores cosas que se pueden hacer aquí sin querer:

* `**commit remap**`: remapear suscriptores (cambiar la dirección pública y el bloque de quien ya está conectado).
* `**commit cutoff**`: retirar el anuncio del prefijo que lleva su propia sesión.

Estos cambios **se pueden** hacer; lo que no se puede es hacerlos por accidente. Los dos se describen en [commit y sus variantes](/s/wiki-es/doc/commit-y-sus-variantes-g3gL92zPl9).

Son palabras distintas a propósito: una mueve a los suscriptores, la otra cuesta la sesión en la que usted está escribiendo, y quien reconoció una no fue avisado de la otra.

# Ver también

* [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3) — la página que reúne este tema
