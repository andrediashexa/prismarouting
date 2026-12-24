# Logging IPFIX y trail de auditoría

Dos cosas diferentes con el mismo objetivo — poder responder *"¿quién estaba usando esta IP pública, en este puerto, en este instante?"* — y que se aplican a modos diferentes.

```mermaid
flowchart TD
    P["Pregunta: ¿quién usaba<br/>esta IP:puerto en esa fecha?"] --> M{"Modo del pool"}
    M -->|deterministic| A["la aritmética responde<br/>+<br/>show cgnat history prueba<br/>qué config estaba vigente"]
    M -->|bpa| B["los registros IPFIX o syslog<br/>en el colector responden"]
```


:::info
**El equipo no guarda los registros de conexión: los exporta, y quien guarda el año de retención es su colector.** El volumen de log del equipo tiene solo dos cosas: el trail de configuración y el spill (desborde) del exportador, los registros que un colector caído todavía no recibió. El spill de cada transporte se detiene en un techo tomado del tamaño de ese volumen — en los 30 GB por defecto, cerca de 267 días de IPFIX sobre TCP a 200 mil suscriptores — o en 256 MB cuando el spill no está en un volumen propio: ese techo es lo que dice cuánto tiempo aguanta el equipo exportando hacia un colector inalcanzable, y nada ahí es historial.

:::

# Modo determinístico: la configuración **es** el log

No existen eventos de asignación por suscriptor, así que no hay nada que exportar. La prueba ofrecida a una autoridad es:

> el algoritmo, más la configuración que estaba vigente en ese instante

Eso solo se sostiene mientras se sepa **qué** configuración estaba vigente. Para eso existe el **trail de configuración**.

**Una excepción: la** `**reserve**`**.** Un pool determinístico con `reserve` guarda bloques fuera de la fórmula para entregarlos a quien llena su propio bloque. Esos son justamente los bloques que la fórmula **no** produce, así que cada uno sale como `natEvent 16` al entregarse y `natEvent 17` al volver, igual que un bloque de un pool BPA — y un pool así necesita la exportación activada como un pool BPA.

## El trail de configuración

Propiedades que no son accidentales:

* **Append-only** — nada se reescribe.
* `**fsync**` **en cada entrada** — sobrevive a un corte de energía.
* **Lleva la definición entera, no un diff** — reconstruir el estado de una fecha sumando diffs desde el comienzo es frágil; guardar el estado completo no lo es.
* **Registra al operador que hizo el cambio**, capturado en el instante en que se aplica el cambio.
* **No solo la definición del pool**: cada forward agregado o eliminado, y cada interfaz activada o desactivada del CGNAT, con el lado (`inside` u `outside`) en la línea. Los pools dicen *cómo* traducir y las interfaces dicen *dónde*; un trail que omitiera lo segundo describiría un mapeo que tal vez ni siquiera estaba vigente.
* **Cada entrada termina con un número de secuencia y un resumen SHA-256**, que es lo que permite probar que no fue editada (más abajo).

Cada entrada nombra a quien hizo el cambio en uno de estos formatos:

| En la línea | Qué quiere decir |
|-------------|------------------|
| `by marina uid 1001 via api` | la VTY conocía el nombre de la cuenta y el uid con que actuaba |
| `by marina uid 0 via api` | marina, **actuando como root** — lo que ninguno de los dos campos dice por sí solo |
| `by uid 1001 via api` | el sistema no pudo nombrar la cuenta; el número es lo que se sabe |
| `by unattributed via cli` | escrito directamente en el dataplane, donde no hay sesión a la que preguntar |
| `by unattributed via api` | un cliente de la API que no envió ninguna identidad |

Una entrada que no puede atribuirse a alguien **lo dice**, con la palabra `unattributed`. Omitir el campo sería indistinguible de una entrada en la que nadie fue responsable — y un pedido sin nombre y sin uid se registra como no atribuido, nunca se le acredita a root.


:::info
**Lo que la atribución es, y lo que no es.** Es el registro de qué operador hizo qué entre las personas que ya tienen acceso al equipo — que es lo que es un trail de auditoría. No es una prueba contra quien tiene acceso: el cliente declara su propia identidad, y quien alcanza la API ya puede reconfigurar el equipo.

:::

```
show cgnat history
```

En el trail, un pool BPA aparece como `mode dynamic`, la palabra de antes de la 0.151.0: una entrada nunca se reescribe, y las nuevas usan la misma palabra que las antiguas.

El resto del logging tiene página propia:

| Página | Qué trae |
|--------|----------|
| [Modo BPA: IPFIX por bloque, el nombre del suscriptor y el syslog](/s/wiki/doc/modo-bpa-ipfix-por-bloque-el-nombre-del-suscriptor-y-el-syslog-zz3Rgj9j6c) | el IPFIX por bloque, el suscriptor en el registro y el syslog |
| [El formato del registro, las fallas y la verificación del trail](/s/wiki/doc/el-formato-del-registro-las-fallas-y-la-verificacion-del-trail-aNbZJRjheA) | el formato RFC 8158, las fallas y la verificación |

# Ver también

* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — cómo leer `show cgnat translation` y qué prueba
* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY) — el procedimiento para atender una orden judicial
* [Reenvío de puertos (port forward)](/s/wiki-es/doc/reenvio-de-puertos-port-forward-Px7qrbVWaq) — el bloque retenido por un forward, y por qué es una asignación
* [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) — qué guarda el volumen de log, y qué borra una reinstalación
* [Enviar el log de eventos del equipo al syslog del NOC](/s/wiki-es/doc/enviar-el-log-de-eventos-del-equipo-al-syslog-del-noc-CUCA15bcYb) — el log de eventos del propio equipo (commits, enlaces, logins) es otro flujo
