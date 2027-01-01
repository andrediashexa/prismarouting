# API de gestión: qué ofrece

Esta página resume qué lee, escribe y sigue en vivo la API de gestión gRPC, y en qué versión llegó cada cosa. Para los detalles de quien escribe el cliente, vea [API de gestión (gRPC) — para quien integra](/s/wiki-es/doc/api-de-gestion-grpc-para-quien-integra-rPfqyevXTu).

# Configurar

Abrir una copia de la configuración (el candidato), editarla con las líneas de la VTY, comparar, validar, aplicar (incluso con confirmación), confirmar, volver a una revisión y guardar.

Si alguien cambia la configuración mientras su candidato está abierto, el commit de usted se rechaza mostrando la diferencia, en lugar de pasar por encima.

# Leer y seguir

* Leer interfaces, pools, suscriptores, BGP, OSPF, IS-IS, VRRP y bundles.
* Ejecutar cualquier `show`.
* Recibir en vivo los contadores de las interfaces y los totales del CGNAT.

## Desde la 0.149.2

* **lista la tabla de rutas** ya separada en campos (VRF, prefijo, próximos saltos, protocolo, distancia, métrica, si fue la elegida), en páginas, con filtro por VRF, familia, prefijo y protocolo. Pensada para la tabla completa: la primera página llega mientras el resto todavía se está leyendo, y la lista entera es una sola fotografía, sin rutas repetidas ni faltantes aunque la tabla cambie en el medio. Y da el conteo por VRF y protocolo;
* dice la **memoria** del equipo en números y la **carga de cada worker** del plano de datos — paquetes por llamada y la fracción del tiempo dedicada a paquetes, porque la CPU de un worker que hace polling está siempre al 100%;
* dice la **velocidad del enlace** de cada interfaz, para calcular la utilización en %;
* guarda **24 horas de historial** de los contadores, una muestra por minuto, que sobrevive a un reinicio de la API (una actualización, por ejemplo): el gráfico de la interfaz web no vuelve a empezar de cero;
* pone la **revisión** y el **comentario** en el aviso de cada commit, para que el cliente sepa qué commits fueron suyos;
* responde al **health check** estándar de gRPC, con el mismo certificado de cliente;
* le dice a quien llama **qué cuenta es y su rol** (administrador, operador de CGNAT o solo lectura), sin abrir un candidato.

## Las pantallas del CGNAT, en campos

* quién estaba detrás de una dirección pública y un puerto, y si la respuesta vale para cualquier instante (el pool determinístico, por la fórmula) o solo para ahora (un bloque dinámico o de reserva, que ya fue de otro);
* los suscriptores más cerca de agotar los bloques;
* los descartes;
* la memoria y cuántas sesiones caben todavía;
* los bloques de cada worker;
* cuántas identidades tiene el equipo (nunca una identidad);
* la verificación del registro de configuración;
* los ALGs activados en cada pool;
* los reenvíos de puertos;
* si este equipo y el par de HA mapean a los suscriptores de la misma forma.

En un pool NAT64 el suscriptor viene como su prefijo IPv6. Cada respuesta trae también la pantalla de la VTY, igual a lo que muestra la terminal, porque es la misma lectura.

## Las otras pantallas, en campos

* el `show ospf interface`: cada interfaz con el área, el estado, el costo, los vecinos, el MTU que anuncia OSPF junto al MTU del dataplane, y si los dos traban la adyacencia;
* el `show isis interface`: los circuitos, los que están sin vecino y si el dataplane está entregando el IS-IS al sistema;
* el `show hardware`: las placas que tiene Linux, cuál lleva la ruta por defecto y qué tomó ya el dataplane;
* el `show logging`: la configuración de log de cada daemon de enrutamiento;
* desde la 0.151.14, el `show log` — el registro de lo que pasó en el equipo, con los mismos filtros —, y el `GetSystem` dice por qué el dataplane y el enrutamiento arrancaron por última vez (`boot`, `operator`, `upgrade` o `unexpected`), para que la interfaz web no tenga que adivinar "se reinició solo";
* desde la 0.152.2, sigue el registro en vivo (`WatchEvents`, el `monitor log` de la API), configura los destinos syslog de `system` > `logging` y lee, en el `GetSystem`, si cada uno está llegando.

El `show snmp mib` y el template de Zabbix vienen **como archivo**, ya con el número de empresa del equipo, para importar directo en el NMS.

# Pruebas de red: ping, traceroute y mtr

El `ping`, el `traceroute` y el `mtr` llegan **línea por línea, mientras corren**, cada respuesta o salto ya en campos y un resumen al final. Valen las mismas reglas de la VTY: la misma dirección, el mismo conteo (hasta 100), el mismo límite de 300 segundos, y el equipo rechaza con las mismas palabras. Si quien llamó desiste en el medio, el equipo detiene la prueba.

# Ver también

* [SNMP y API de gestión en el prismash](/s/wiki-es/doc/snmp-y-api-de-gestion-en-prismash-NRJVSns9ES) — la visión general
* [API de gestión (gRPC) — para quien integra](/s/wiki-es/doc/api-de-gestion-grpc-para-quien-integra-rPfqyevXTu) — roles, servicios, límites y health check
