# Fast Sale POS

> Punto de venta de escritorio, gratuito y de código abierto, para pequeños negocios.

[![Descargas](https://img.shields.io/github/downloads/Mmontiel13/Fast-Sell-POS/total?label=descargas)](https://github.com/Mmontiel13/Fast-Sell-POS/releases/latest)
[![Última versión](https://img.shields.io/github/v/release/Mmontiel13/Fast-Sell-POS?label=versi%C3%B3n)](https://github.com/Mmontiel13/Fast-Sell-POS/releases/latest)
[![Licencia](https://img.shields.io/github/license/Mmontiel13/Fast-Sell-POS)](LICENSE)

Fast Sale POS es una aplicación de punto de venta pensada para tiendas de
ropa, cafeterías, farmacias y negocios similares que necesitan llevar
ventas, inventario, clientes y pedidos sin pagar una suscripción mensual.

<!-- 
TODO: agregar 2–3 screenshots proximamente:
![Dashboard](docs/screenshots/dashboard.png)
![Ventas](docs/screenshots/ventas.png)
-->

## Características

- **Ventas rápidas y pedidos** — flujo de carrito con selección de variantes (talla, color, etc.) y pedidos con anticipo/abonos.
- **Inventario con variantes** — productos con o sin variantes, fotos, categorías configurables por el usuario.
- **Control de stock flexible** — modo estándar, "sin stock" (producción bajo pedido) o híbrido (configurable por producto), con alertas de stock mínimo.
- **Clientes y fidelización** — historial de compras por cliente y promociones por visitas o monto acumulado.
- **Reportes** — reportes diarios y mensuales con desglose por día, exportables a PDF.
- **Multiusuario** — roles de Admin y Vendedor.
- **Copias de seguridad** — backup/restauración de la base de datos, y exportación/importación completa (BD + imágenes) para mover la app a otro equipo.
- **100% local** — toda la información se guarda en tu propio equipo, sin necesidad de internet ni servidores externos.

## Instalación (Windows)

1. Descarga el instalador más reciente desde la página de [**Releases**](https://github.com/Mmontiel13/Fast-Sell-POS.git/releases/latest) (`FastSalePOS-Setup.exe`).
2. Ejecuta el instalador y sigue el asistente.
3. Al finalizar la instalación verás las credenciales del usuario administrador por defecto:
   - **Usuario:** `admin`
   - **Contraseña:** `admin123`
4. Te recomendamos cambiar la contraseña desde *Configuración → Gestión de Usuarios* en tu primer inicio de sesión.

### Actualizar a una versión nueva

Simplemente descarga e instala el instalador más reciente sobre la instalación
existente. Tus datos (ventas, productos, clientes, etc.) se guardan fuera de
la carpeta de instalación y **no se pierden** al actualizar.

## Construir desde el código fuente

Requisitos: Python 3.10+ y Windows (para generar el `.exe`; el código en sí es multiplataforma).

```bash
git clone https://github.com/Mmontiel13/Fast-Sell-POS.git
cd TU_REPO
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

### Generar el instalador (.exe)

```bash
pip install pyinstaller
pyinstaller build.spec
```

Esto genera `dist/FastSalePOS/`. Luego, con [Inno Setup](https://jrsoftware.org/isinfo.php)
instalado, compila `installer/installer.iss` para obtener
`installer/Output/FastSalePOS-Setup.exe`.

> El repositorio incluye un workflow de GitHub Actions
> (`.github/workflows/release.yml`) que automatiza este proceso: al subir un
> tag `vX.Y.Z`, se construye el instalador y se publica automáticamente como
> GitHub Release.

## Stack técnico

- Python 3
- PyQt5 (interfaz gráfica)
- SQLite (base de datos local)
- ReportLab (exportación de reportes a PDF)

## Licencia

Este proyecto está disponible bajo la licencia [**MIT**](LICENSE) — puedes usarlo, modificarlo y distribuirlo libremente siempre que mantengas el aviso de copyright original.

## Apoyar el proyecto

Si Fast Sale POS te resulta útil, puedes invitarme un café en
[ko-fi.com/xheliodev](https://ko-fi.com/xheliodev). ☕

## Contribuir

Los issues y pull requests son bienvenidos. Si encuentras un bug o tienes una
idea de mejora, abre un issue describiendo el caso.
