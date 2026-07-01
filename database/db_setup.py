import sqlite3
import os
import sys
import shutil
import hashlib


def _get_app_data_dir() -> str:
    """Carpeta de datos del usuario, fuera del directorio de instalacion.
    Windows : %%LOCALAPPDATA%%\\FastSalePOS
    macOS   : ~/Library/Application Support/FastSalePOS
    Linux   : ~/.local/share/FastSalePOS
    """
    app_name = "FastSalePOS"
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    path = os.path.join(base, app_name)
    os.makedirs(path, exist_ok=True)
    return path


APP_DATA_DIR = _get_app_data_dir()
DB_PATH = os.path.join(APP_DATA_DIR, 'fast_sale.db')

_OLD_DB_PATH = os.path.join(os.path.dirname(__file__), 'fast_sale.db')
if os.path.exists(_OLD_DB_PATH) and not os.path.exists(DB_PATH):
    try:
        shutil.move(_OLD_DB_PATH, DB_PATH)
    except Exception:
        pass


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode('utf-8')).hexdigest()


def initialize_database():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Usuarios
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Usuarios (
            id_usuario   INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre_usuario TEXT UNIQUE NOT NULL,
            password     TEXT NOT NULL,
            rol          TEXT NOT NULL,
            estado       TEXT DEFAULT 'Activo'
        )
    ''')
    _ensure_col(cursor, 'Usuarios', 'estado', 'TEXT DEFAULT "Activo"')

    # Productos_Base  (cat1/cat2)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Productos_Base (
            id_producto_base INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre      TEXT NOT NULL,
            tipo        TEXT NOT NULL,
            cat1        TEXT,
            cat2        TEXT,
            foto_ruta   TEXT,
            tiene_variantes INTEGER DEFAULT 1,
            precio_base REAL    DEFAULT 0.0,
            stock_base  INTEGER DEFAULT 0
        )
    ''')
    cursor.execute("PRAGMA table_info(Productos_Base)")
    cols = [r[1] for r in cursor.fetchall()]
    if 'escuela' in cols and 'cat1' not in cols:
        cursor.execute("ALTER TABLE Productos_Base RENAME COLUMN escuela TO cat1")
    if 'rango' in cols and 'cat2' not in cols:
        cursor.execute("ALTER TABLE Productos_Base RENAME COLUMN rango TO cat2")
    for col, definition in [
        ('tiene_variantes', 'INTEGER DEFAULT 1'),
        ('precio_base',     'REAL DEFAULT 0.0'),
        ('stock_base',      'INTEGER DEFAULT 0'),
        ('cat1',            'TEXT'),
        ('cat2',            'TEXT'),
        # Control de stock por producto (usado en modo_stock = 'hibrido')
        ('controla_stock',  'INTEGER DEFAULT 1'),
    ]:
        _ensure_col(cursor, 'Productos_Base', col, definition)

    # Variantes_Stock
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Variantes_Stock (
            id_variante      INTEGER PRIMARY KEY AUTOINCREMENT,
            id_producto_base INTEGER,
            talla            TEXT NOT NULL,
            precio           REAL NOT NULL,
            cantidad_stock   INTEGER NOT NULL,
            FOREIGN KEY(id_producto_base) REFERENCES Productos_Base(id_producto_base)
        )
    ''')
    # Stock mínimo por variante (opcional)
    _ensure_col(cursor, 'Variantes_Stock', 'stock_min_activo', 'INTEGER DEFAULT 0')
    _ensure_col(cursor, 'Variantes_Stock', 'stock_min_cantidad', 'INTEGER DEFAULT 0')

    # Clientes
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Clientes (
            id_cliente INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre     TEXT NOT NULL,
            telefono   TEXT
        )
    ''')

    # Ventas
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Ventas (
            id_venta     INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha        TEXT NOT NULL,
            tipo_venta   TEXT NOT NULL,
            id_cliente   INTEGER,
            estado_pedido TEXT,
            total_venta  REAL NOT NULL,
            FOREIGN KEY(id_cliente) REFERENCES Clientes(id_cliente)
        )
    ''')

    # Detalle_Venta
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Detalle_Venta (
            id_detalle     INTEGER PRIMARY KEY AUTOINCREMENT,
            id_venta       INTEGER,
            id_variante    INTEGER,
            cantidad       INTEGER NOT NULL,
            precio_unitario REAL NOT NULL,
            FOREIGN KEY(id_venta)    REFERENCES Ventas(id_venta),
            FOREIGN KEY(id_variante) REFERENCES Variantes_Stock(id_variante)
        )
    ''')

    # Abonos
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Abonos (
            id_abono INTEGER PRIMARY KEY AUTOINCREMENT,
            id_venta INTEGER NOT NULL,
            monto    REAL NOT NULL,
            fecha    TEXT NOT NULL,
            FOREIGN KEY(id_venta) REFERENCES Ventas(id_venta)
        )
    ''')

    # Configuraciones
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Configuraciones (
            clave TEXT PRIMARY KEY,
            valor TEXT NOT NULL
        )
    ''')

    # Valores por defecto
    defaults = [
        ('nombre_negocio',   'Fast Sale'),
        ('etiqueta_variante','Talla'),
        # Categorías configurables: etiqueta + valores
        ('usa_cat1',         '0'),          # ¿activar categoría 1?
        ('etiqueta_cat1',    'Categoría 1'),# nombre del campo (ej. Escuela, Origen, Campus...)
        ('valores_cat1',     ''),           # lista separada por coma
        ('usa_cat2',         '0'),          # ¿activar categoría 2?
        ('etiqueta_cat2',    'Categoría 2'),# nombre del campo (ej. Nivel, Grado, Tamaño...)
        ('valores_cat2',     ''),
        # Tipos de productos
        ('tipos_productos',  ''),
        # Sistema
        ('moneda',           'MXN'),
        ('licencia_key',     ''),
        ('licencia_estado',  'trial'),
        ('licencia_expira',  ''),
        ('setup_completado', ''),
        ('ultimo_backup',     ''),
        ('ultima_exportacion',''),
        ('usa_fidelizacion', '0'),  # Módulo de fidelización activado
        ('modo_stock',       'estandar'),  # 'estandar' | 'sin_stock' | 'hibrido'

    ]
    for clave, valor in defaults:
        cursor.execute('INSERT OR IGNORE INTO Configuraciones (clave, valor) VALUES (?, ?)',
                       (clave, valor))

    cursor.execute("SELECT valor FROM Configuraciones WHERE clave = 'escuelas'")
    row = cursor.fetchone()
    if row and row[0]:
        cursor.execute("INSERT OR IGNORE INTO Configuraciones (clave, valor) VALUES ('etiqueta_cat1', 'Escuela')")
        cursor.execute("INSERT OR REPLACE INTO Configuraciones (clave, valor) VALUES ('valores_cat1', ?)", (row[0],))
        cursor.execute("INSERT OR REPLACE INTO Configuraciones (clave, valor) VALUES ('usa_cat1', '1')")
        cursor.execute("DELETE FROM Configuraciones WHERE clave = 'escuelas'")

    cursor.execute("SELECT valor FROM Configuraciones WHERE clave = 'rangos'")
    row = cursor.fetchone()
    if row and row[0]:
        cursor.execute("INSERT OR IGNORE INTO Configuraciones (clave, valor) VALUES ('etiqueta_cat2', 'Rango')")
        cursor.execute("INSERT OR REPLACE INTO Configuraciones (clave, valor) VALUES ('valores_cat2', ?)", (row[0],))
        cursor.execute("INSERT OR REPLACE INTO Configuraciones (clave, valor) VALUES ('usa_cat2', '1')")
        cursor.execute("DELETE FROM Configuraciones WHERE clave = 'rangos'")


    # Migración: usa_sin_stock (booleano viejo) -> modo_stock (estandar|sin_stock|hibrido)
    cursor.execute("SELECT valor FROM Configuraciones WHERE clave = 'usa_sin_stock'")
    row = cursor.fetchone()
    if row is not None:
        nuevo_modo = 'sin_stock' if row[0] == '1' else 'estandar'
        cursor.execute(
            "INSERT OR REPLACE INTO Configuraciones (clave, valor) VALUES ('modo_stock', ?)",
            (nuevo_modo,))
        cursor.execute("DELETE FROM Configuraciones WHERE clave = 'usa_sin_stock'")

    # Tabla de Promociones de Fidelización
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Promociones (
            id_promo        INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre          TEXT NOT NULL,
            descripcion     TEXT,
            tipo            TEXT NOT NULL,  -- 'visitas' | 'monto'
            meta            INTEGER NOT NULL, -- num visitas o monto acumulado
            premio          TEXT NOT NULL,
            activa          INTEGER DEFAULT 1,
            fecha_inicio    TEXT,
            fecha_fin       TEXT
        )
    ''')

    # Tabla de Progreso por Cliente
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS Progreso_Fidelizacion (
            id_progreso     INTEGER PRIMARY KEY AUTOINCREMENT,
            id_cliente      INTEGER NOT NULL,
            id_promo        INTEGER NOT NULL,
            progreso_actual INTEGER DEFAULT 0,
            completado      INTEGER DEFAULT 0,
            fecha_ultima    TEXT,
            FOREIGN KEY(id_cliente) REFERENCES Clientes(id_cliente),
            FOREIGN KEY(id_promo)   REFERENCES Promociones(id_promo)
        )
    ''')

    conn.commit()
    conn.close()
    print("Base de datos inicializada correctamente.")


def _ensure_col(cursor, table, col, definition):
    cursor.execute(f"PRAGMA table_info({table})")
    cols = [r[1] for r in cursor.fetchall()]
    if col not in cols:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {col} {definition}")


def create_admin():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO Usuarios (nombre_usuario, password, rol) VALUES (?, ?, ?)",
            ('admin', hash_password('admin123'), 'Admin')
        )
        conn.commit()
        print("Usuario admin creado: admin / admin123")
    except sqlite3.IntegrityError:
        pass
    conn.close()


if __name__ == "__main__":
    initialize_database()
    create_admin()