# Recetas: limitar una máquina infectada y cambiar timeouts

Un host que escanea internet consume el bloque entero y después pide más. Esta página muestra cómo encontrar al culpable, limitarlo y cerrar sus sesiones, y cómo cambiar los timeouts del pool. Todo aquí se **aplica en el lugar**.

# Limitar una máquina infectada


1. **Encuentre al culpable:**

   ```
   show cgnat top
   ```

   Lista los suscriptores más cerca de llenar el bloque, con los puertos que tiene cada uno (por ejemplo `3/512`).
2. **Limite las sesiones del pool:**

   ```
   configure
    nat
     cgnat
      pool residencial
       max-sessions 2000
       max-session-rate 200
       exit
      exit
     exit
    commit
   ```

   Los límites valen para lo que se cree después: las sesiones que el host ya tiene continúan.
3. **Cierre las sesiones que ya tiene**, sin tocar la configuración. Necesita una cuenta `administrator` o `cgnat-operator`:

   ```
   clear cgnat subscriber 100.64.3.19
   ```

   Todas las sesiones de ese suscriptor terminan, en todos los workers, y el equipo dice cuántas cerró.

En un pool BPA, el bloque no vuelve en el momento: queda retenido por el `block-holddown` y se libera con el registro de liberación en el log, como en una expiración común.

# Cambiar timeouts

```
configure
 nat
  cgnat
   pool residencial
    timeout udp 300
    timeout tcp-established 7440
    timeout port-holddown 120
    exit
   exit
  exit
 commit
```


:::warning
**Cuidado con** `**port-holddown**`**.** Es cuánto tiempo espera un puerto liberado antes de reutilizarse. Demasiado corto hace que el registro de quién usaba el puerto se superponga con el del próximo dueño.

:::

# Ver también

* [Cuando se llena el bloque de un suscriptor](/s/wiki-es/doc/cuando-se-llena-el-bloque-de-un-suscriptor-LJuUIMODBQ)
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA)
