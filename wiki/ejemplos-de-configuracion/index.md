# Ejemplos de configuración

Aquí están configuraciones completas, una por escenario, para copiar y ajustar. Cada página trae el escenario, el bloque entero, qué cambiar para su caso y cómo comprobar que funcionó.


:::info
**En pocas palabras:** cada ejemplo es una situación que un proveedor encuentra, de principio a fin. La explicación de cada comando, paso a paso, está en las páginas de *Comenzar aquí* y de *Referencia*; aquí está el resultado final.

:::

# Elija su escenario

| Escenario | Qué arma usted | Cuándo es su caso |
|-----------|----------------|-------------------|
| [CGNAT determinístico con un upstream en BGP](/s/wiki-es/doc/cgnat-deterministico-con-un-upstream-en-bgp-8uslYPA7NE) | Dos lados, pool por fórmula, la ruta default y el anuncio del pool | Hay dirección pública para todos los suscriptores al mismo tiempo, y usted quiere cero log de asignación |
| [CGNAT BPA con colector IPFIX](/s/wiki-es/doc/cgnat-bpa-con-colector-ipfix-dlYdhGaijx) | El mismo diseño con pool dinámico, bloques bajo demanda y la exportación de los registros | Hay más suscriptores que direcciones, y usted acepta guardar un registro por bloque |
| [Dos upstreams en BGP, uno primario y uno de reserva](/s/wiki-es/doc/dos-upstreams-en-bgp-uno-primario-y-uno-de-reserva-03N6VIcnZY) | Dos enlaces de tránsito, salida por el primario, retorno preferido por el primario | Usted tiene dos enlaces y quiere que la caída de uno no tumbe la red |
| [BNG PPPoE con RADIUS y CGNAT](/s/wiki-es/doc/bng-pppoe-con-radius-y-cgnat-RpOuyATKRM) | El equipo como concentrador PPPoE, autenticando en su RADIUS, con plan de ancho de banda y CGNAT | Los suscriptores marcan, y el equipo reemplaza al concentrador |
| [Par activo/standby con VRRP](/s/wiki-es/doc/par-activostandby-con-vrrp-r9D8RD4ix0) | Dos equipos con la misma dirección de servicio, uno activo y otro de reserva | La caída de un equipo no puede detener a los suscriptores |
| [NAT64: suscriptores solo IPv6 saliendo por el IPv4 público](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-saliendo-por-el-ipv4-publico-2omdNhhYEI) | Un pool NAT64 en el espacio público del CGNAT, con PREF64 para los CLAT | Los suscriptores reciben solo IPv6 y necesitan alcanzar destinos IPv4 |
| [Gestión en una VRF propia](/s/wiki-es/doc/gestion-en-una-vrf-propia-PwwDBIYtrb) | La placa de gestión y sus rutas en una VRF, la default de los suscriptores sola en la tabla principal | El equipo va a producción y la gestión no puede disputar la ruta default |
| [SD-WAN: casa matriz y sucursal por túneles GRE con BGP y BFD](/s/wiki-es/doc/sd-wan-matriz-y-sucursal-por-tuneles-gre-con-bgp-y-bfd-51spjORsN1) | Dos hubs y una sucursal, eBGP y BFD en cada túnel, con la política que separa lo de dentro y lo de fuera | Usted conecta una casa matriz y sucursales por túneles |

# Cómo está organizada cada página


1. **El escenario**: quién se conecta con quién, en un diagrama.
2. **La configuración entera**, en un bloque que el equipo carga.
3. **Qué hace cada bloque**, en lenguaje sencillo.
4. **Qué cambiar** para su caso.
5. **Cómo aplicar** y **cómo comprobar**.

Cada bloque fue leído por la propia VTY antes de publicar la página.


:::info
Para pegar un bloque: entre en `configure`, pegue, ejecute `commit check` (señala lo que falta antes de aplicar) y solo entonces `commit`. Con acceso remoto, prefiera `commit confirmed`, que deshace solo si usted pierde el equipo.

:::

# Ver también

* [Configurar el CGNAT paso a paso](/s/wiki-es/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt) — el primer ejemplo, con la pantalla que muestra el equipo en cada paso
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — cada campo del pool
* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY) — tareas después de que el equipo está en el aire
