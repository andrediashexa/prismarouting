# De dónde viene el nombre del suscriptor

Esta página muestra cómo hacer que el equipo ponga el nombre del suscriptor (login PPPoE, hostname, MAC) en el propio registro de conexión, a partir de un archivo, de los leases del DHCP o de la contabilidad RADIUS.


:::info
**En pocas palabras:** tres fuentes: `identity file` (un mapa escrito por su aprovisionamiento), `identity dhcp-leases` (el archivo de leases del ISC dhcpd) o `identity radius` (el equipo como segundo destino de la contabilidad del BNG). `show cgnat identity` muestra cuántas entradas existen, nunca su contenido.

:::

# Por qué existe esto

Una orden judicial nombra a una persona. El registro nombra una dirección privada en un instante. Unir las dos cosas exigía un segundo sistema y un paso manual, hecho bajo presión por quien está de guardia, que es exactamente la condición en la que se envía la respuesta equivocada. El equipo pasa a llevar la identidad en el propio registro.

# Fuente 1: un archivo de mapa

```
nat
 cgnat
  identity file /etc/prisma-routing/subscribers.map
  identity none
  exit
 exit
```

El archivo tiene un suscriptor por línea, escrito por su sistema de aprovisionamiento:

```
# los comentarios y las líneas en blanco se ignoran
100.64.0.5   joao.silva@isp
100.64.0.6   pppoe-4471
```

Reglas de lectura:

* **El archivo se lee entero o se rechaza entero.** Una línea que no es comentario ni `<dirección> <identidad>` se rechaza indicando qué línea, y la tabla vigente no cambia. Un aprovisionamiento que escribió una línea mal pudo haber escrito otra, y una tabla a la que le falta un suscriptor en silencio es justamente la falla que esto existe para evitar.
* **Una dirección repetida se rechaza.** Dos identidades para una dirección son dos respuestas a la pregunta que hace el juez, y elegir una sería el equipo decidiendo a qué suscriptor nombrar.
* **Un nombre con más de 31 caracteres** se lleva en parte, y `show cgnat identity` cuenta cuántos se cortaron: el suscriptor existe, y un nombre parcial es mejor que ningún registro.

# Fuente 2: los leases del DHCP

Si usted usa IPoE y ya tiene la respuesta en el archivo de leases de su DHCP:

```
nat
 cgnat
  identity dhcp-leases /var/lib/dhcp/dhcpd.leases
  exit
 exit
```

* La gramática es la del ISC dhcpd.
* La identidad es el `client-hostname` cuando el lease tiene uno, y la dirección `hardware ethernet` cuando no. El primero es el que reconoce el soporte; el segundo es el que siempre existe.
* Un lease sin ninguno de los dos no se convierte en entrada, y esa dirección queda como `unknown` en vez de recibir algo inventado.
* **Solo cuenta el lease** `**active**`**.** El archivo guarda todo lease que el servidor escribió alguna vez, y uno `free` todavía lleva el nombre del último cliente. Nombrar a un suscriptor a partir de uno de esos sería dar la respuesta equivocada a una orden judicial, con apariencia de correcta.
* Una dirección renovada aparece varias veces y **gana la última**, lo contrario de la regla del mapa estático. Por eso son dos comandos, y no uno que adivina por el comienzo del archivo.

# Fuente 3: la contabilidad RADIUS del BNG

Si la autenticación es PPPoE y la respuesta ya existe en un RADIUS:

```
nat
 cgnat
  identity radius secret <secreto compartido> [port <n>]
  identity radius disable
  exit
 exit
```

* Sin `port`, el equipo escucha en el 1813, el puerto de contabilidad de RADIUS.
* `identity radius disable` cierra el listener.

Aquí el equipo **no es el servidor RADIUS**: no autentica a nadie y no responde Access-Request. Es un segundo destino de la contabilidad, y lee de ella una sola cosa: qué suscriptor está en qué dirección.

| Mensaje de contabilidad | Qué hace el equipo |
|-------------------------|--------------------|
| `Start` o `Interim` con dirección y nombre | registra quién está ahí |
| `Stop`                  | quita el nombre    |
| `Interim` sin dirección | nada; adivinar de qué dirección hablaba es la forma en que un suscriptor termina nombrado en el registro de otro |

**El secreto es obligatorio y se verifica en todo paquete**, y el paquete que no coincide se descarta sin respuesta. Sin esa verificación, cualquiera que alcance el puerto nombraría a cualquier suscriptor en cualquier dirección, y el log de compliance pasaría a aceptar dictados.

Los dos rechazos se cuentan por separado. Un autenticador malo es el equipo de otro (o el secreto de este está mal); un paquete malformado es el cliente roto de alguien:

```
prisma> show cgnat identity
identity table: 3 entry(s), read 2026-09-18T06:41:02Z
radius accounting: listening on port 1813
  packets    2 received, 1 applied, 1 answered
  refused    1 bad authenticator, 0 malformed
```

**El secreto no vuelve en ninguna pantalla.** `show configuration` imprime `secret <set, not shown>`, y el archivo guardado conserva el valor real, porque el equipo necesita levantar su propio listener después de un reboot. Es el mismo tratamiento que ya tiene la community SNMP.

# Cómo saber si salió bien

```
show cgnat identity
```

La tabla muestra cuántas entradas existen y cuándo se leyó. Con RADIUS, `applied` sube con cada contabilidad aceptada y `bad authenticator` queda en cero.

| Síntoma | Causa probable | Qué hacer |
|---------|----------------|-----------|
| `bad authenticator` subiendo | secreto diferente entre el BNG y el equipo, o paquete de otro equipo | revise el secreto en los dos lados |
| `malformed` subiendo | cliente RADIUS roto | verifique quién está enviando |
| archivo de mapa rechazado | línea fuera de formato o dirección repetida | corrija la línea que indica el mensaje; la tabla anterior sigue vigente |

# Próximo paso

[Cómo llega el nombre al registro](/s/wiki-es/doc/como-llega-el-nombre-al-registro-iljE89WDOa)
