# PPPoE: sesiones, historial y registro

Esta página muestra cómo ver y tirar las sesiones PPPoE activas. Es lo que usted usa en el día a día del NOC: verificar si un suscriptor está conectado, con qué dirección y plan, y cerrar una sesión. Forma parte de [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M).


:::info
**En pocas palabras:** `show pppoe sessions` lista quién está conectado; `show pppoe session <id>` detalla una sesión; `clear pppoe session ...` la tira. El historial de quién tenía cada dirección y el registro del plano de control están en las páginas hijas.

:::

# Un ejemplo

```
prisma> show pppoe summary
```

El resumen indica si el plano de control PPPoE está en ejecución, cuántas sesiones están activas, iniciando y terminando, y cada servidor RADIUS. A partir de él, `show pppoe sessions` lista las sesiones, y el id de la primera columna sirve para `show pppoe session <id>` o `clear pppoe session <id>`.

# Ver las sesiones

| Comando | Qué muestra |
|---------|-------------|
| `show pppoe sessions` | Una línea por sesión: el id, el usuario, la dirección, el límite (download/upload, `-` sin límite) y cuánto tiempo lleva activa. Una sesión que todavía se está autenticando dice `start` en lugar del tiempo. Una sesión con IPv6 tiene debajo una línea `ipv6` con el prefijo de la WAN y una `delegated` con el prefijo delegado. |
| `show pppoe session <id>` | Una sesión completa: los prefijos IPv6, la MAC del CPE, el tráfico y el límite. Vea abajo qué muestra de cada sentido. |
| `show pppoe summary` | Si el plano de control PPPoE está en ejecución, cuántas sesiones están activas, iniciando y terminando, cada servidor RADIUS (con `failed` si el plano de control lo dio por caído) y el resumen de la configuración. |

Lo que `show pppoe session <id>` muestra de cada sentido limitado:

* **por policer** (descarte): cuántos paquetes dejó pasar y cuántos descartó;
* **por shaper** (cola): lo que está en la cola ahora, cuántos paquetes pasaron directo y cuántos esperaron, cuánto esperaron (promedio y máximo) y lo que se descartó: cola llena, CoDel, o buffers del equipo.

# Tirar sesiones

| Comando | Qué hace |
|---------|----------|
| `clear pppoe session <id>` | Cierra una sesión. El id es el de la primera columna de `show pppoe sessions`, el mismo `Acct-Session-Id` que recibió el RADIUS. |
| `clear pppoe session user <nome>` | Cierra las sesiones de un usuario. |
| `clear pppoe session address <A.B.C.D>` | Cierra la sesión que tiene esa dirección interna, encontrada en `show pppoe sessions`. |
| `clear pppoe session all` | Cierra todas. |

Una sesión cerrada envía PADT al CPE (el aviso de fin de sesión del PPPoE) y Accounting-Stop al RADIUS. El CPE vuelve a marcar.

Las interfaces que el dataplane crea para las sesiones nunca entran en la configuración: son suscriptores marcando, no algo que alguien configuró.

# Por la API de gestión

Todo esto también está en la API de gestión (gRPC), con campos tipados:

* las sesiones, una sesión con sus policers, el resumen con los contadores del historial y de los rechazos;
* el historial y la verificación de la cadena;
* el `clear` por id, usuario, dirección o todas.

Los bloques `pppoe` y `aaa` se leen y escriben como campos mediante `GetConfig` y `SetConfig`. Los secretos nunca vuelven en una lectura.

# El resto de este tema

| Página | Qué responde |
|--------|--------------|
| [PPPoE: quién tenía esta dirección (historial de sesiones)](/s/wiki-es/doc/pppoe-quien-tenia-esta-direccion-historial-de-sesiones-gA0cIT4yMR) | Qué suscriptor usaba una dirección en un instante pasado, y cómo probar que el historial no fue editado |
| [PPPoE: dónde acepta PPPoE el equipo](/s/wiki-es/doc/pppoe-donde-acepta-pppoe-el-equipo-0lPIJY8AHY) | Por qué el equipo ignora PPPoE fuera de los puertos de acceso y qué hace con una MAC repetida |
| [PPPoE: el registro del plano de control](/s/wiki-es/doc/pppoe-el-registro-del-plano-de-control-VrNGhnjpjx) | Los arranques, paradas y caídas de RADIUS en el `show log` |

# Ver también

* [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M) — la página que reúne este tema
