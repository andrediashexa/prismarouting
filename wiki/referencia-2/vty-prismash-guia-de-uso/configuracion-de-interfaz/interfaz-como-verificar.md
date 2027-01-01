# Interfaz: cómo verificar

Esta página muestra cómo verificar una interfaz después de configurarla y cómo leer el informe que devuelve el equipo. Es el primer lugar donde mirar cuando un puerto no pasa tráfico.


:::info
**En pocas palabras:** `show interface` lista todas, en una tabla. `show interface <nombre>` trae el informe de una sola, con los contadores, que es donde aparece un puerto levantado pero descartando paquetes.

:::

# El informe de una interfaz

`show interface` lista todas. Si nombra una, la respuesta cambia de tabla a informe:

```
prisma> show interface enp3s0
  enp3s0
    state       up
    mtu         9000
    addresses   200.150.0.1/24
    linux       vppwan0
    vrf         0 (default)
    mac         02:fe:c1:ed:07:aa
    urpf        off
    cgnat       not attached
    counters
      rx bytes                     120
      punt                           2
```

| Línea | Qué significa |
|-------|---------------|
| `state` | Si la interfaz está levantada (`up`) o no |
| `mtu` | El tamaño máximo de paquete vigente |
| `addresses` | Las direcciones de la interfaz |
| `linux` | El nombre del par con el que el enrutamiento ve el puerto |
| `vrf` | La tabla de enrutamiento; `0 (default)` es la principal |
| `mac` | La MAC de la interfaz |
| `urpf` | El filtro de origen vigente |
| `cgnat` | El lado del CGNAT; `not attached` quiere decir que el puerto no está en el CGNAT |
| `counters` | Los contadores de tráfico del puerto |

**Los contadores son la razón de que exista el informe.** "Levantado" y "levantado y descartando el cuatro por ciento de lo que llega" son idénticos en una tabla, y es el segundo caso el que genera el ticket.

El nombre exacto tiene precedencia: pedir `enp3s0` en un equipo que también tiene `enp3s0.100` trae el informe de la interfaz, no la lista de las dos.

## En un equipo que forma par

**En un equipo que forma par, el informe indica el rol del puerto**, justo debajo del CGNAT:

```
    cgnat       in2out
    vrrp 1      master, holding the address
                100.64.3.254 on 00:00:5e:00:01:01
```

Es lo primero que importa de un puerto cuando existe un compañero: si los suscriptores están en este equipo o en el otro. `show cgnat ha` responde eso para el equipo entero; aquí la respuesta es para el puerto que usted ya está mirando.

* Lo que aparece es el **rol vigente**, leído del dataplane. Lo que se *configuró* está en `show this` y en el archivo guardado.
* Un puerto sin router virtual no muestra ninguna línea. La mayoría no lo tiene, y un aviso que aparece siempre es un aviso que nadie lee.

# Los comandos para verificar

| Comando | Qué muestra |
|---------|-------------|
| `show interface <nombre>` | El informe, con estado, direcciones, VRF, MAC y contadores |
| `show dhcp client` | La concesión de cada interfaz por DHCP: dirección, router, servidor, DNS, cuándo expira y la distancia de la ruta por defecto |
| `show interface terse` | Una línea por interfaz, con **dos** columnas de estado: `Admin`, que es lo que alguien configuró, y `Link`, que es lo que está haciendo el cable |
| `show interface description` | La descripción de todas, junto a esas dos columnas |
| `show interface utilization <nombre>` | Toma muestras de los contadores y muestra cuánto está pasando ahora, en bit/s |
| `monitor interface <nombre>` | Lo mismo, en vivo, en un gráfico por sentido que se redibuja cada segundo hasta `q` |
| `show running-config` | El bloque de la interfaz tal como el equipo lo lee de vuelta: lo que está ahí es lo vigente, no lo que se escribió |

**Cómo leer** `**Admin**` **y** `**Link**` **en** `**show interface terse**`**:**

| Admin / Link | Qué indica |
|--------------|------------|
| up/up        | Normal: configurada levantada y con enlace |
| up/down      | Problema de enlace: cable, óptica o el otro lado |
| down/down    | La interfaz está en `shutdown` |

# Ver también

* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) — la visión general y la guía de las páginas
* [show interface: las interfaces del dataplane](/s/wiki-es/doc/show-interface-las-interfaces-del-dataplane-EEaPmRFwie) — la referencia completa de `show interface`
