# Fast Sale — Changelog

## v2.0 — Mejoras Estructurales y Flexibilidad Multi-negocio

### Bugs Críticos Corregidos
- **Tabla `Abonos` creada** en `db_setup.py`. Antes faltaba por completo, causando crash en cualquier operación de abonos/pagos parciales.
- **Contraseñas hasheadas** con SHA-256. Antes se guardaban en texto plano. El proceso de migración actualiza automáticamente la contraseña del admin existente.
- **Función `get_variants` duplicada** eliminada — ahora existe una sola definición.
- **`*.db` añadido a `.gitignore`** — la base de datos ya no se versiona.

### Multi-negocio (Rubro Flexible)
- **Etiqueta de variante configurable**: ya no dice "Talla" en todo el sistema de forma fija. Desde Configuración se puede cambiar a "Tamaño", "Sabor", "Color", etc. Todos los modales y selectores usan este valor dinámico.
- **Productos sin variantes**: nuevo checkbox en "Registrar Producto" permite crear un producto con precio y stock único (sin talla/tamaño). Ideal para cafeterías, papelerías, o cualquier producto simple.
- **Nombre del negocio configurable**: se muestra en el sidebar superior.
- **Migración automática**: columnas nuevas (`tiene_variantes`, `precio_base`, `stock_base`) se agregan a bases de datos existentes sin borrar datos.

### Control de Acceso por Rol
- Los botones del sidebar ahora se muestran u ocultan según el rol del usuario:
  - `Admin`: acceso completo (todo)
  - `Gerente`: sin Configuración
  - `Cajero`: Dashboard, Ventas, Pedidos, Clientes
- El rol se propaga desde el login hasta el `MainLayout` y el `Sidebar`.

### Arquitectura
- `main.py` pasa el `rol` del usuario al `MainLayout` y luego al `Sidebar`.
- `config_view.py` reorganizado con scroll y secciones visuales claras.
- `sidebar.py` muestra el nombre del negocio e indicador de rol activo.
