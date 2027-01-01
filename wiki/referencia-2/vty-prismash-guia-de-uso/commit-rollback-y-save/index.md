# commit, rollback y save

Esta página explica cómo un cambio pasa a valer en el equipo: usted edita un borrador, lo revisa, lo aplica y lo graba. Es para todos los que configuran por la VTY.


:::info
**En pocas palabras:** nada de lo que usted escribe llega al equipo antes del `commit`. `commit` hace que valga ahora; `save` hace que siga valiendo después del reinicio. Son dos pasos, y olvidar el segundo es el error más común.

:::

# El modelo: candidata, en vigor y guardada

El modelo es el de Juniper. Usted edita una **configuración candidata** (un borrador), la revisa, y solo entonces la aplica.

Observe en el diagrama que `commit` y `save` son flechas distintas: una cambia lo que vale ahora, la otra lo que está en el disco.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    E["Usted escribe<br/><small>en el modo configure</small>"]
    C["Candidata<br/><small>borrador, todavía no vale</small>"]
    R(["<b>En vigor</b><br/><small>lo que el equipo hace ahora</small>"])
    D[("Archivo guardado<br/><small>prisma-routing.conf</small>")]
    V["Configuración anterior<br/><small>vuelve a valer</small>"]
    E -- "cada línea entra<br/>en el borrador" --> C
    C -- "commit:<br/>pasa a valer" --> R
    R -- "save:<br/>graba en el disco" --> D
    R -- "rollback N: una revisión<br/>vuelve a ser borrador" --> C
    R -. "commit confirmed<br/>sin confirmación" .-> V
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class R prisma
```

# Ejemplo completo

El final del ejemplo de [Pool: quitar un ajuste y el ejemplo completo](/s/wiki-es/doc/pool-quitar-un-ajuste-y-el-ejemplo-completo-Y5U94za08d), después de escribir las líneas del pool dentro de `configure`:

```
 show configuration compare
 commit check
 commit comment "pool residencial inicial"
 exit
save
```


1. Hasta aquí, las líneas escritas solo cambiaron la candidata. Todavía no cambió nada en el equipo.
2. `show configuration compare` muestra solo lo que va a cambiar respecto de lo que está vigente.
3. `commit check` valida sin tocar el equipo.
4. `commit comment` aplica — el cambio pasa a valer — y deja una nota en la revisión.
5. `exit` vuelve al modo operacional.
6. `save` graba en el disco, para sobrevivir al reinicio.

# Revisar antes de aplicar

| Comando | Qué muestra |
|---------|-------------|
| `show configuration` | la candidata completa |
| `show configuration compare` | solo lo que cambia respecto de lo que está vigente |
| `commit check` | valida sin tocar el equipo |

* `show configuration compare` responde `no differences` cuando la candidata es igual a lo que está vigente. Es la forma de saber, antes de salir, si queda algo por aplicar.
* Quién sería remapeado aparece en el `commit check` y, con los mismos números, en el rechazo del `commit` común que pide `commit remap`.
* Un cambio en muchas líneas se puede ver antes de que entre en la candidata: `replace pattern <regex> with <sustituto> | compare` muestra la diferencia y dice si el resultado pasaría, sin guardar nada.
* `replace pattern` y `rename` cambian solo la candidata. Por eso todo lo de esta página — `show configuration compare`, `commit check`, `commit confirmed`, `rollback 0` — vale para el resultado igual que para líneas escritas. Los dos están en [VTY prismash — guía de uso](/s/wiki-es/doc/vty-prismash-guia-de-uso-gPIR8ZKwdC).

# Salir sin aplicar

`exit` en el nivel superior del modo de configuración vuelve al modo operacional y **descarta** la candidata. Si tenía algo sin aplicar, el equipo avisa al salir — y lo que se descartó no vuelve:

```
warning: uncommitted changes were discarded (use 'commit' to apply them)
```

Después de un `commit` que aplicó todo, este aviso no aparece.

# Páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [commit y sus variantes](/s/wiki-es/doc/commit-y-sus-variantes-g3gL92zPl9) | Las formas del `commit` (`check`, `confirmed`, `remap`, `at`...) y qué hace cada una |
| [Qué rechaza commit, y qué hacer](/s/wiki-es/doc/que-rechaza-commit-y-que-hacer-4CZedKOFk7) | Cada rechazo del `commit` y la salida para él |
| [rollback: volver a una configuración anterior](/s/wiki-es/doc/rollback-volver-a-una-configuracion-anterior-cJ3dcAJ5oc) | Cómo cargar una revisión antigua y aplicarla |
| [save: grabar para sobrevivir al reinicio](/s/wiki-es/doc/save-grabar-para-sobrevivir-al-reinicio-5CVDU4nykX) | Qué graba `save`, dónde, y el cuidado con `commit confirmed` |
| [Qué pasa en el arranque](/s/wiki-es/doc/que-pasa-en-el-arranque-Ecgxc2B5Er) | Cómo el equipo carga el archivo guardado y qué rechaza o tolera |

# Ver también

* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — qué cambios exigen `commit remap`
* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I) — el orden de arranque que aplica lo que se guardó
