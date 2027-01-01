# Configurar el CGNAT paso a paso

Esta guía lo lleva desde el equipo instalado hasta el primer suscriptor navegando traducido, en un orden que se puede seguir en la consola. Cada paso trae qué escribir, qué responde el equipo y cómo saber que salió bien antes de pasar al siguiente. Las pantallas se tomaron de un equipo que ejecuta esta versión, con un suscriptor real detrás.

El **CGNAT** hace que muchos suscriptores con dirección privada salgan a internet compartiendo pocas direcciones públicas. Cada suscriptor recibe un **bloque de puertos** en una dirección pública: un pedazo exclusivo del rango de puertos.


:::info
**En pocas palabras:** asigne direcciones a los puertos, cree el pool, indique qué puerto es el interno y cuál el externo, aplique, anuncie el prefijo público y guarde. En el modo dinámico, configure también el colector de logs.

:::

# La topología del ejemplo

Observe por dónde entra el suscriptor, dónde se cambia la dirección y por dónde sale:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Su red"]
        S["Suscriptor<br/><small>100.64.0.5</small>"]
    end
    P(["<b>Prisma</b><br/><small>pool residencial<br/>203.0.113.0/28</small>"])
    subgraph inet["Internet"]
        U["Upstream<br/><small>198.51.100.1</small>"]
    end
    S -- "dirección privada<br/>entra por enp1s0 (inside)" --> P
    P -- "sale como 203.0.113.x<br/>por enp2s0 (outside)" --> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

Reemplace los números del ejemplo por los suyos:

| Qué | En el ejemplo | En su caso |
|-----|---------------|------------|
| Red de los suscriptores (detrás del equipo) | `100.64.0.0/22` | Lo que entrega su BNG/OLT. `100.64.0.0/10` es el espacio reservado para eso |
| Direcciones públicas del pool | `203.0.113.0/28` | Un prefijo suyo, que **no** está configurado en ninguna interfaz |
| Puerto de los suscriptores | `enp1s0`      | La placa orientada hacia el BNG |
| Puerto de salida | `enp2s0`, con `198.51.100.2/30` | La placa orientada hacia el upstream |

# Antes de empezar: tres decisiones

**1. Determinístico o dinámico.** Es la decisión que cambia lo que usted le deberá a la justicia después.

* **¿Tiene direcciones públicas para todos los suscriptores al mismo tiempo?** Use `mode deterministic`. El bloque de cada uno sale de una fórmula, y la prueba de quién usaba un puerto es la propia configuración.
* **¿No las tiene?** Use `mode bpa`. El bloque se entrega bajo demanda. Exige un colector IPFIX (el servidor que recibe los registros de asignación): sin él, no hay forma de decir quién usaba el puerto.

**2. Cuántos puertos recibe cada suscriptor** (`block-size`, potencia de dos). 512 es un buen comienzo para residencial. Menos que eso se llena con una consola de juegos y un televisor encendidos. Más que eso gasta direcciones públicas.

**3. Cuántas direcciones públicas necesita.** En el determinístico, cada dirección pública atiende `puertos ÷ block-size` suscriptores. Con `ports 1024 65535` son 64.512 puertos: bloques de 512 dan **126 suscriptores por dirección pública**. El `/28` del ejemplo tiene 16 direcciones, así que admite 2.016 suscriptores, y la red interna de `/22` tiene 1.024. Sobra.

| Suscriptores | block-size | Direcciones públicas | Prefijo |
|--------------|------------|----------------------|---------|
| 1\.000       | 512        | 8                    | `/29`   |
| 10\.000      | 512        | 80                   | `/25`   |
| 200\.000     | 512        | 1\.588               | `/21`   |


:::warning
**La interfaz de gestión nunca entra en el CGNAT**, ni como `inside` ni como `outside`. Si administra el equipo por la red, anote ahora por cuál placa, y no la use en ningún paso de esta guía.

:::

# Hoja de ruta

| Paso | Página | Qué hace usted |
|------|--------|----------------|
| 1    | [CGNAT 1: puertos y ruta de salida](/s/wiki-es/doc/cgnat-1-puertos-y-ruta-de-salida-aQ9QtU43hU) | Ve las placas, asigna direcciones a los dos puertos y crea la ruta por defecto |
| 2    | [CGNAT 2: el pool y los lados](/s/wiki-es/doc/cgnat-2-el-pool-y-los-lados-NU7Be6efm8) | Crea el pool e indica qué puerto es `inside` y cuál es `outside` |
| 3    | [CGNAT 3: revisar y aplicar](/s/wiki-es/doc/cgnat-3-revisar-y-aplicar-f7YYxCfH5t) | Revisa el cambio, lo valida con `commit check` y lo aplica |
| 4    | [CGNAT 4: anunciar el pool y guardar](/s/wiki-es/doc/cgnat-4-anunciar-el-pool-y-guardar-E8KOTT49Br) | Hace que internet sepa volver al pool y guarda en disco |
| 5    | [CGNAT 5: el colector IPFIX](/s/wiki-es/doc/cgnat-5-el-colector-ipfix-LRoFMCdHje) | Solo en modo dinámico: exporta los registros de asignación |
| 6    | [CGNAT 6: verificar con un suscriptor](/s/wiki-es/doc/cgnat-6-verificar-con-un-suscriptor-IeAcAhK8Hf) | Ve el pool, el suscriptor y responde "quién usaba este puerto" |

# Cómo saber si salió bien

Antes de dar el CGNAT por listo:

- [ ] `show interface terse` muestra los dos puertos `up up`, con las direcciones correctas
- [ ] el upstream responde al `ping`
- [ ] `commit check` pasa sin error, y sin el aviso de prefijo no anunciado (o usted sabe quién lo anuncia)
- [ ] el puerto de gestión **no** aparece como `interface` dentro de `nat` > `cgnat`
- [ ] `show cgnat pool` muestra `usable` menor o igual que `capacity`
- [ ] `show cgnat subscriber <ip-de-prueba>` muestra bloque y sesiones después de que el suscriptor navega
- [ ] `show cgnat translation <ip-pública> <puerto>` devuelve el suscriptor
- [ ] en el modo dinámico: `show cgnat logging` dice `state enabled` y el colector está recibiendo
- [ ] se ejecutó `save`


:::success
Con todos los puntos marcados, el suscriptor sale a internet con la dirección pública del pool, y cualquier puerto que haya usado se puede rastrear hasta él.

:::

# Ver también

* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA): cada campo del pool, uno por uno
* [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5): interfaces, timeouts globales y logging
* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY): abrir un puerto, limitar un suscriptor, ampliar el pool
* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I): cuando algo no funcione
* [Poner suscriptores PPPoE en el aire, paso a paso](/s/wiki-es/doc/poner-suscriptores-pppoe-en-el-aire-paso-a-paso-LS7Pm8pSyB): cuando los suscriptores llegan por PPPoE y el equipo es el BNG
