# El ALG de SIP en detalle

Esta página explica lo que hace el ALG de SIP y lo que deja en paz. Es el ALG que más dudas genera en los reclamos de VoIP.


:::info
**En pocas palabras:** el ALG trata solo **SIP sobre UDP, puerto 5060**, y solo reescribe una dirección IPv4 igual a la dirección privada del propio suscriptor. Todo lo demás pasa como entró. SIP sobre TCP y sobre TLS no se trata.

:::

# Por qué importa el detalle

La industria fue en sentido contrario a los ALG: los proveedores de VoIP piden rutinariamente que el cliente **desactive** el SIP ALG del CPE. Un ALG que interpreta mal el SDP produce audio en un solo sentido y registros que se caen, fallas más difíciles de diagnosticar que las que evitaría.

El **SDP** es la parte del mensaje SIP que dice adónde enviar el audio (dirección y puerto de los medios).

# La regla única

El ALG trata SIP **sobre UDP, en el puerto 5060**, y está construido sobre una sola regla: **solo reescribe una dirección IPv4 literal igual a la dirección privada del propio suscriptor.** Todo lo demás sale como entró.

De esa regla salen, gratis, las tres cosas que suelen salir mal:

* **Un teléfono que ya sabe su dirección pública** (hizo STUN, o la aprendió por `rport`) pone la dirección pública en el `Via`, en el `Contact` y en el SDP. Nada de eso coincide con la dirección privada, así que nada se reescribe: los dos cruces de NAT no se pelean. Es exactamente el caso que suele terminar en "el ALG rompió mi teléfono".
* **Una respuesta que envía el suscriptor** lleva el `Via` de quien llamó, no el suyo. La dirección no coincide, así que no se toca.
* **Un mensaje que no puede interpretar entero** pasa **intacto** y se cuenta. Nunca se reescribe a medias.

# Lo que reescribe, a la salida

| Campo | Se convierte en |
|-------|-----------------|
| `Via` (el primero) | dirección pública:puerto público |
| `Contact` | dirección pública:puerto público |
| `c=IN IP4` del SDP | dirección pública |
| `m=` del SDP | un **puerto par reservado**, con el de arriba guardado para RTCP |
| `Content-Length` | recalculado cuando el cuerpo cambió de tamaño |

Reglas de los puertos de medios:

* cada par RTP/RTCP reservado espera el primer paquete durante el timeout `alg-expect` del pool, **60 segundos de forma predeterminada**, y se libera si no llega nada;
* un cuerpo SDP abre como máximo **cuatro flujos de medios**: una oferta con más se rechaza entera, en vez de mapearse a medias;
* los pares se reservan solo en el sentido de salida, así que nada que llegue de afuera puede gastar los puertos de un suscriptor.

A la vuelta, devuelve el `Via` de la **respuesta** exactamente como lo había escrito el teléfono. Sin eso, el propio teléfono descartaría la respuesta de la llamada que él mismo hizo.

# Lo que no toca, a propósito

| Campo | Por qué |
|-------|---------|
| `From`, `To`, `Call-ID` | son identidades, no lugares, y el registro se autentica por ellas |
| `Route`/`Record-Route` | son del proxy |
| `o=` del SDP | identifica la sesión, no es un destino |
| `received=`/`rport=` | son el otro lado diciendo la verdad sobre lo que vio |


:::warning
**SIP sobre TCP no se trata**, y es una decisión, no un olvido. Un mensaje SIP en TCP es un flujo: un analizador que ve un segmento no ve el final del mensaje, y un INVITE con SDP supera un segmento con frecuencia. Una conexión TCP en el puerto 5060 atraviesa el equipo como cualquier otra, sin ningún ALG. SIP sobre TLS (puerto 5061) nadie lo puede tocar.

:::

# Síntoma, causa y qué hacer

| Síntoma | Causa probable | Qué hacer |
|---------|----------------|-----------|
| El VoIP se registra, pero nadie llama al suscriptor, o llamada sin audio | ALG `sip` desactivado, o SIP sobre TCP | revise `show cgnat alg` y el transporte del teléfono |
| `SIP message not understood, left untouched` subiendo en `show cgnat drops` | equipo con un formato que el ALG se niega a tocar | capture el paquete; el ALG no reescribe ante la duda |
| El proveedor de VoIP pide desactivar el ALG | el teléfono ya hace su propio cruce | `alg sip off` en el pool (vea [Protocolos y ALG](/s/wiki-es/doc/protocolos-y-alg-EQ2SXh1xAu)) |

# Ver también

* [Protocolos y ALG](/s/wiki-es/doc/protocolos-y-alg-EQ2SXh1xAu) — la visión general y cómo activar y desactivar
* [Límites por suscriptor](/s/wiki-es/doc/limites-por-suscriptor-z1s3T1NARV) — por qué los límites no rechazan los mapeos de ALG
