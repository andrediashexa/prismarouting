# Ejemplos de configuración

Configuraciones completas, una por escenario, para copiar y ajustar: la topología, el bloque entero, qué cambiar para su caso y cómo comprobar que funcionó.

Cada ejemplo es una situación que un proveedor encuentra, de principio a fin. La explicación de cada comando, paso a paso, está en las páginas de *Comenzar aquí* y de *Referencia*; aquí está el resultado final.

| Escenario | Qué arma usted | Cuándo es su caso |
|-----------|----------------|-------------------|
| [CGNAT determinístico con un upstream en BGP](/s/wiki/doc/cgnat-deterministico-con-un-upstream-en-bgp-8uslYPA7NE) | Dos lados, pool por fórmula, la ruta default y el anuncio del pool | Hay dirección pública para todos los suscriptores al mismo tiempo, y usted quiere cero log de asignación |
| [CGNAT BPA con colector IPFIX](/s/wiki/doc/cgnat-bpa-con-colector-ipfix-dlYdhGaijx) | El mismo diseño con pool dinámico, bloques bajo demanda y la exportación de los registros | Hay más suscriptores que direcciones, y usted acepta guardar un registro por bloque |
| [Dos upstreams en BGP, uno primario y uno de reserva](/s/wiki/doc/dos-upstreams-en-bgp-uno-primario-y-uno-de-reserva-03N6VIcnZY) | Dos enlaces de tránsito, salida por el primario, retorno preferido por el primario | Usted tiene dos enlaces y quiere que la caída de uno no tumbe la red |
| [BNG PPPoE con RADIUS y CGNAT](/s/wiki/doc/bng-pppoe-con-radius-y-cgnat-RpOuyATKRM) | El equipo como concentrador PPPoE, autenticando en su RADIUS, con plan de ancho de banda y CGNAT | Los suscriptores marcan, y el equipo reemplaza al concentrador |
| [Par activo/standby con VRRP](/s/wiki/doc/par-activostandby-con-vrrp-r9D8RD4ix0) | Dos equipos con la misma dirección de servicio, uno activo y otro de reserva | La caída de un equipo no puede detener a los suscriptores |
| [NAT64: suscriptores solo IPv6 saliendo por el IPv4 público](/s/wiki/doc/nat64-suscriptores-solo-ipv6-saliendo-por-el-ipv4-publico-2omdNhhYEI) | Un pool NAT64 en el espacio público del CGNAT, con PREF64 para los CLAT | Los suscriptores reciben solo IPv6 y necesitan alcanzar destinos IPv4 |
| [Gestión en una VRF propia](/s/wiki/doc/gestion-en-una-vrf-propia-PwwDBIYtrb) | La placa de gestión y sus rutas en una VRF, la default de los suscriptores sola en la tabla principal | El equipo va a producción y la gestión no puede disputar la ruta default |
| [SD-WAN: casa matriz y sucursal por túneles GRE con BGP y BFD](/s/wiki/doc/sd-wan-matriz-y-sucursal-por-tuneles-gre-con-bgp-y-bfd-51spjORsN1) | Dos hubs y una sucursal, eBGP y BFD en cada túnel, con la política que separa lo de dentro y lo de fuera | Usted conecta una casa matriz y sucursales por túneles |

Cada página abre con la topología, trae la configuración entera en un bloque que el equipo carga, dice qué cambiar para su caso y cierra con cómo comprobar. Cada bloque fue leído por la propia VTY antes de publicar la página.

# Ver también

* [Configurar el CGNAT paso a paso](/s/wiki/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt) — el primer ejemplo, con la pantalla que muestra el equipo en cada paso
* [Configuración de pool](/s/wiki/doc/configuracion-de-pool-Y3cACG9QHA) — cada campo del pool
* [Recetas del día a día](/s/wiki/doc/recetas-del-dia-a-dia-maiZboGbqY) — tareas después de que el equipo está en el aire
