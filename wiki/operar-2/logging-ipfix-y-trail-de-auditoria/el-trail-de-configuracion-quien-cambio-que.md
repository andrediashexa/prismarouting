# El trail de configuración: quién cambió qué

Esta página explica el **trail de configuración**: el registro, dentro del equipo, de cada definición de pool y de cada cambio, con quién lo hizo. Es el que sostiene la respuesta de un pool determinístico.


:::info
**En pocas palabras:** el trail solo crece, graba en disco en cada entrada, guarda la definición entera (no un diff) y nombra al operador. Léalo con `show cgnat history`. Quien no pudo ser identificado aparece como `unattributed`.

:::

# Lo que garantiza el trail

Propiedades que no son accidentales:

* **Solo agrega (append-only):** nada se reescribe.
* `**fsync**` **en cada entrada:** cada entrada se fuerza al disco en el momento, así que sobrevive a un corte de energía.
* **Lleva la definición entera, no un diff.** Reconstruir el estado de una fecha sumando diffs desde el principio es frágil; guardar el estado completo no lo es.
* **Registra el operador que hizo el cambio**, capturado en el instante en que se aplica el cambio.
* **No solo la definición del pool:** cada forward agregado o eliminado, y cada interfaz conectada o desconectada del CGNAT, con el lado (`inside` u `outside`) en la línea. Los pools dicen *cómo* traducir y las interfaces dicen *dónde*; un trail que omitiera lo segundo describiría un mapeo que tal vez ni siquiera estaba vigente.
* **Cada entrada termina con un número de secuencia y un resumen SHA-256**, que es lo que permite probar que no fue editada (vea [Verificar que el trail no fue adulterado](/s/wiki-es/doc/verificar-que-el-trail-no-fue-adulterado-Zps9Gdd5Kx)).

# Cómo nombra el trail al operador

Cada entrada nombra a quien hizo el cambio en uno de estos formatos:

| En la línea | Qué quiere decir |
|-------------|------------------|
| `by marina uid 1001 via api` | la VTY sabía el nombre de la cuenta y el uid con el que actuaba |
| `by marina uid 0 via api` | marina, **actuando como root**, lo que ninguno de los dos campos dice por sí solo |
| `by uid 1001 via api` | el sistema no logró nombrar la cuenta; el número es lo que se sabe |
| `by unattributed via cli` | escrito directamente en el dataplane, donde no hay sesión a quien preguntar |
| `by unattributed via api` | un cliente de la API que no envió ninguna identidad |

Una entrada que no se pueda atribuir a alguien **lo dice**, con la palabra `unattributed`. Omitir el campo sería indistinguible de una entrada en la que nadie fue responsable. Un pedido sin nombre y sin uid se registra como no atribuido, nunca se le acredita a root.


:::info
**Lo que es la atribución, y lo que no es.** Es el registro de qué operador hizo qué entre las personas que ya tienen acceso al equipo, que es lo que es un trail de auditoría. No es una prueba contra quien tiene acceso: el cliente declara su propia identidad, y quien alcanza la API ya puede reconfigurar el equipo.

:::

# Leer el trail

```
show cgnat history
```

En el trail, un pool BPA aparece como `mode dynamic`, la palabra de antes de la 0.151.0. Una entrada nunca se reescribe, y las nuevas usan la misma palabra que las antiguas.

# Ver también

* [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — la visión general
* [Verificar que el trail no fue adulterado](/s/wiki-es/doc/verificar-que-el-trail-no-fue-adulterado-Zps9Gdd5Kx)
