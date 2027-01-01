# PPPoE: dónde acepta PPPoE el equipo

Esta página explica dos protecciones del dataplane: el equipo solo atiende PPPoE en los puertos de acceso, y una MAC queda atada al puerto donde ya tiene sesión. Léala cuando un CPE no recibe respuesta o cuando hay CPE con MAC repetida.


:::info
**En pocas palabras:** el PPPoE que llega por el uplink o por un puerto `inside` se descarta en silencio y se cuenta. Una MAC que ya tiene sesión en un puerto se rechaza en los demás hasta que la sesión termine.

:::

# Solo en las interfaces de acceso

Un PADI (la primera solicitud del CPE que busca un concentrador), o cualquier trama PPPoE, que llega por una interfaz que no está en el bloque `pppoe` se descarta en el dataplane y se cuenta. Ejemplos: el uplink, un puerto `inside` del CGNAT. Nadie responde.

Antes de esta protección, un CPE del lado equivocado del equipo recibía PADO y podía abrir sesión.

# Una MAC pertenece al puerto donde está su sesión

Si la misma MAC aparece en dos interfaces de acceso (un CPE clonado, o dos OLT con la misma dirección), el equipo **mantiene la sesión que ya existe**. Rechaza, y cuenta, el descubrimiento y el control de esa MAC que vienen del otro puerto mientras la sesión esté viva.

El otro puerto puede marcar cuando:

* el suscriptor se desconecta en el primer puerto (su PADT); o
* pasan 60 s desde la última señal de vida de la sesión (el mismo tiempo en que el plano de control la daría por muerta).

Sin esto, las dos sesiones existían juntas y cada trama de control iba al puerto que había hablado por último: un suscriptor recibía el control de la sesión del otro.


:::info
Dos suscriptores **diferentes** con la misma MAC en dos puertos no se atienden al mismo tiempo: el dataplane identifica la sesión por la MAC y por el número de sesión, sin el puerto. El primero se queda; el segundo espera.

:::

# Cómo ver lo rechazado

```
prisma> show pppoe summary
```

Lo rechazado está en el `show bpa pppoe-access` del dataplane, en dos líneas, `discovery` y `session`, cada una con:

* cuántas tramas pasaron;
* cuántas llegaron por una interfaz que no es de acceso (`not-access`);
* cuántas traían una MAC que pertenece a otro puerto (`held`).

# Ver también

* [PPPoE: sesiones, historial y registro](/s/wiki-es/doc/pppoe-sesiones-historial-y-registro-GbLU5TFIXq) — la página que reúne este tema
* [PPPoE: las declaraciones del bloque pppoe](/s/wiki-es/doc/pppoe-las-declaraciones-del-bloque-pppoe-ECtxMf9osv) — cómo declarar las interfaces de acceso
