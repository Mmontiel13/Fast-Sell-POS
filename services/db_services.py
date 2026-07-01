import sqlite3
import os
import shutil
import hashlib

from database.db_setup import APP_DATA_DIR, DB_PATH

# BASE_DIR: carpeta base donde viven los datos del usuario (BD + imágenes
# de productos). foto_ruta se guarda como ruta relativa ('assets/products/x.jpg')
# y se resuelve siempre contra BASE_DIR, así que ambos deben apuntar al
# mismo lugar: la carpeta de datos del usuario, NO el directorio de instalación.
BASE_DIR = APP_DATA_DIR
PRODUCTS_IMG_DIR = os.path.join(BASE_DIR, 'assets', 'products')

if not os.path.exists(PRODUCTS_IMG_DIR):
    os.makedirs(PRODUCTS_IMG_DIR)

_OLD_PRODUCTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), 'assets', 'products')
if os.path.exists(_OLD_PRODUCTS_DIR) and os.path.abspath(_OLD_PRODUCTS_DIR) != os.path.abspath(PRODUCTS_IMG_DIR):
    for _fname in os.listdir(_OLD_PRODUCTS_DIR):
        _src = os.path.join(_OLD_PRODUCTS_DIR, _fname)
        _dst = os.path.join(PRODUCTS_IMG_DIR, _fname)
        if os.path.isfile(_src) and not os.path.exists(_dst):
            try:
                shutil.move(_src, _dst)
            except Exception:
                pass


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode('utf-8')).hexdigest()


def get_connection():
    """Retorna una conexión a la base de datos SQLite."""
    return sqlite3.connect(DB_PATH)


# ==================== AUTENTICACIÓN ====================

def authenticate_user(username, password):
    """Verifica usuario y contraseña (con hash SHA-256)."""
    conn = get_connection()
    cursor = conn.cursor()
    hashed = hash_password(password)
    cursor.execute(
        "SELECT id_usuario, rol FROM Usuarios WHERE nombre_usuario = ? AND password = ? AND estado = 'Activo'",
        (username, hashed)
    )
    user = cursor.fetchone()
    conn.close()
    return user


# ==================== PRODUCTOS ====================

def get_modo_stock() -> str:
    """Retorna el modo de control de stock global: 'estandar' | 'sin_stock' | 'hibrido'."""
    return get_config('modo_stock') or 'estandar'


def producto_usa_stock(controla_stock_producto=1) -> bool:
    """
    Determina si UN producto específico debe verificar/descontar stock,
    combinando el modo global con su bandera individual:
      - 'estandar' -> siempre True (todos controlan stock)
      - 'sin_stock' -> siempre False (ninguno controla stock)
      - 'hibrido'   -> según la bandera individual del producto
    """
    modo = get_modo_stock()
    if modo == 'estandar':
        return True
    if modo == 'sin_stock':
        return False
    return bool(controla_stock_producto)


def get_products(search_query=""):
    """
    Obtiene la lista de productos base con sus agregados.
    Retorna: (id, nombre, tipo, cat1, cat2, foto_ruta, total_stock, total_variants,
              tiene_variantes, precio_base, stock_base, controla_stock)
    """
    conn = get_connection()
    cursor = conn.cursor()
    sql = '''
        SELECT 
            pb.id_producto_base, pb.nombre, pb.tipo, pb.cat1, pb.cat2, pb.foto_ruta,
            CASE WHEN COUNT(vs.id_variante) > 0 THEN COALESCE(SUM(vs.cantidad_stock), 0) ELSE pb.stock_base END as total_stock,
            COUNT(vs.id_variante) as total_variants,
            pb.tiene_variantes,
            pb.precio_base,
            pb.stock_base,
            COALESCE(pb.controla_stock, 1) as controla_stock
        FROM Productos_Base pb
        LEFT JOIN Variantes_Stock vs ON pb.id_producto_base = vs.id_producto_base
        WHERE pb.nombre LIKE ?
        GROUP BY pb.id_producto_base
    '''
    cursor.execute(sql, (f'%{search_query}%',))
    products = cursor.fetchall()
    conn.close()
    return products


def get_variants(product_id):
    """Obtiene las variantes: (id, talla, precio, stock, stock_min_activo, stock_min_cantidad)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id_variante, talla, precio, cantidad_stock, "
        "COALESCE(stock_min_activo,0), COALESCE(stock_min_cantidad,0) "
        "FROM Variantes_Stock WHERE id_producto_base = ?",
        (product_id,)
    )
    variants = cursor.fetchall()
    conn.close()
    return variants


def add_base_product(nombre, tipo, cat1, cat2, foto_origen="", tiene_variantes=True,
                     precio_base=0.0, stock_base=0, controla_stock=1):
    """Inserta un nuevo producto base."""
    conn = get_connection()
    cursor = conn.cursor()
    foto_ruta = ""
    if foto_origen:
        filename = os.path.basename(foto_origen)
        foto_ruta = os.path.join('assets/products', filename)
        try:
            shutil.copy(foto_origen, os.path.join(PRODUCTS_IMG_DIR, filename))
        except shutil.SameFileError:
            pass
    cursor.execute('''
        INSERT INTO Productos_Base
            (nombre, tipo, cat1, cat2, foto_ruta, tiene_variantes, precio_base, stock_base, controla_stock)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (nombre, tipo, cat1, cat2, foto_ruta, 1 if tiene_variantes else 0, precio_base, stock_base,
          1 if controla_stock else 0))
    last_id = cursor.lastrowid
    # Productos sin variantes: crear automáticamente una variante "U" (Única)
    # Esto garantiza que el flujo de ventas siempre trabaje con Variantes_Stock.
    if not tiene_variantes and precio_base > 0:
        cursor.execute('''
            INSERT INTO Variantes_Stock
                (id_producto_base, talla, precio, cantidad_stock)
            VALUES (?, ?, ?, ?)
        ''', (last_id, "U", precio_base, stock_base))
    conn.commit()
    conn.close()
    return last_id


def update_product(product_id, nombre, tipo, cat1, cat2, foto_ruta, tiene_variantes=True,
                   precio_base=0.0, stock_base=0, controla_stock=1):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE Productos_Base
        SET nombre = ?, tipo = ?, cat1 = ?, cat2 = ?, foto_ruta = ?,
            tiene_variantes = ?, precio_base = ?, stock_base = ?, controla_stock = ?
        WHERE id_producto_base = ?
    """, (nombre, tipo, cat1, cat2, foto_ruta, 1 if tiene_variantes else 0, precio_base, stock_base,
          1 if controla_stock else 0, product_id))
    # Mantener sincronizada la variante "U" si es producto sin variantes
    if not tiene_variantes and precio_base > 0:
        cursor.execute(
            "SELECT id_variante FROM Variantes_Stock WHERE id_producto_base=? AND talla='U'",
            (product_id,))
        row = cursor.fetchone()
        if row:
            cursor.execute(
                "UPDATE Variantes_Stock SET precio=?, cantidad_stock=? WHERE id_variante=?",
                (precio_base, stock_base, row[0]))
        else:
            cursor.execute(
                "INSERT INTO Variantes_Stock (id_producto_base, talla, precio, cantidad_stock)"
                " VALUES (?,?,?,?)",
                (product_id, "U", precio_base, stock_base))
    conn.commit()
    conn.close()


def delete_product(product_id):
    conn = get_connection()
    cursor = conn.cursor()
    # Recuperar ruta de imagen antes de borrar
    cursor.execute("SELECT foto_ruta FROM Productos_Base WHERE id_producto_base=?", (product_id,))
    row = cursor.fetchone()
    if row and row[0]:
        import os as _os
        img_path = _os.path.join(BASE_DIR, row[0])
        if _os.path.exists(img_path):
            try:
                _os.remove(img_path)
            except Exception:
                pass
    cursor.execute("DELETE FROM Variantes_Stock WHERE id_producto_base = ?", (product_id,))
    cursor.execute("DELETE FROM Productos_Base WHERE id_producto_base = ?", (product_id,))
    conn.commit()
    conn.close()


def get_full_image_path(relative_path):
    if not relative_path:
        return ""
    return os.path.join(BASE_DIR, relative_path)


# ==================== VARIANTES ====================

def add_variant(product_id, talla, precio, stock,
                stock_min_activo=0, stock_min_cantidad=0):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO Variantes_Stock
            (id_producto_base, talla, precio, cantidad_stock,
             stock_min_activo, stock_min_cantidad)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (product_id, talla, precio, stock, stock_min_activo, stock_min_cantidad))
    conn.commit()
    conn.close()


def variant_exists(product_id, talla):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT 1 FROM Variantes_Stock WHERE id_producto_base = ? AND talla = ?',
        (product_id, talla)
    )
    exists = cursor.fetchone() is not None
    conn.close()
    return exists


def delete_variant(variant_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Variantes_Stock WHERE id_variante = ?", (variant_id,))
    conn.commit()
    conn.close()


def update_variant(variant_id, talla, precio, stock,
                   stock_min_activo=0, stock_min_cantidad=0):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE Variantes_Stock
        SET talla=?, precio=?, cantidad_stock=?,
            stock_min_activo=?, stock_min_cantidad=?
        WHERE id_variante=?
    """, (talla, precio, stock, stock_min_activo, stock_min_cantidad, variant_id))
    conn.commit()
    conn.close()


def update_stock(variant_id, amount):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE Variantes_Stock 
        SET cantidad_stock = cantidad_stock + ?
        WHERE id_variante = ?
    ''', (amount, variant_id))
    conn.commit()
    conn.close()


def update_simple_stock(product_id, amount):
    """Actualiza el stock de un producto sin variantes."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE Productos_Base
        SET stock_base = stock_base + ?
        WHERE id_producto_base = ?
    ''', (amount, product_id))
    conn.commit()
    conn.close()


# ==================== CLIENTES ====================

def get_clients(search_query=""):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id_cliente, nombre, telefono FROM Clientes WHERE nombre LIKE ? OR telefono LIKE ? ORDER BY id_cliente DESC",
        (f'%{search_query}%', f'%{search_query}%')
    )
    clients = cursor.fetchall()
    conn.close()
    return clients


def add_client(nombre, telefono=""):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('INSERT INTO Clientes (nombre, telefono) VALUES (?, ?)', (nombre, telefono))
    conn.commit()
    conn.close()


def update_client(client_id, nombre, telefono=""):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        'UPDATE Clientes SET nombre = ?, telefono = ? WHERE id_cliente = ?',
        (nombre, telefono, client_id)
    )
    conn.commit()
    conn.close()


def delete_client(client_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Clientes WHERE id_cliente = ?", (client_id,))
    conn.commit()
    conn.close()


# ==================== VENTAS Y PEDIDOS ====================

def get_orders(search_query="", status="Todos"):
    conn = get_connection()
    cursor = conn.cursor()
    sql = '''
        SELECT 
            v.id_venta,
            COALESCE(c.nombre, 'Cliente General') AS cliente,
            GROUP_CONCAT(pb.nombre, ', ') AS productos,
            COALESCE(v.estado_pedido, 'En Fabricación') AS estado,
            v.fecha,
            v.total_venta
        FROM Ventas v
        LEFT JOIN Clientes c ON v.id_cliente = c.id_cliente
        LEFT JOIN Detalle_Venta dv ON v.id_venta = dv.id_venta
        LEFT JOIN Variantes_Stock vs ON dv.id_variante = vs.id_variante
        LEFT JOIN Productos_Base pb ON vs.id_producto_base = pb.id_producto_base
        WHERE 1 = 1
    '''
    params = []
    if status and status != "Todos":
        sql += " AND v.estado_pedido = ?"
        params.append(status)
    if search_query:
        sql += " AND (c.nombre LIKE ? OR pb.nombre LIKE ? OR CAST(v.id_venta AS TEXT) LIKE ? OR v.estado_pedido LIKE ?)"
        query = f'%{search_query}%'
        params.extend([query, query, query, query])
    sql += " GROUP BY v.id_venta ORDER BY v.fecha DESC"
    cursor.execute(sql, params)
    orders = cursor.fetchall()
    conn.close()
    return orders


def update_order_status(order_id, new_status):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('UPDATE Ventas SET estado_pedido = ? WHERE id_venta = ?', (new_status, order_id))
    conn.commit()
    conn.close()


def get_orders_by_client(client_id):
    conn = get_connection()
    cursor = conn.cursor()
    sql = '''
        SELECT v.id_venta, COALESCE(c.nombre, 'Cliente General'),
               GROUP_CONCAT(pb.nombre, ', '),
               COALESCE(v.estado_pedido, 'Pendiente'), v.fecha, v.total_venta
        FROM Ventas v
        LEFT JOIN Clientes c ON v.id_cliente = c.id_cliente
        LEFT JOIN Detalle_Venta dv ON v.id_venta = dv.id_venta
        LEFT JOIN Variantes_Stock vs ON dv.id_variante = vs.id_variante
        LEFT JOIN Productos_Base pb ON vs.id_producto_base = pb.id_producto_base
        WHERE v.id_cliente = ?
        GROUP BY v.id_venta ORDER BY v.fecha DESC
    '''
    cursor.execute(sql, (client_id,))
    orders = cursor.fetchall()
    conn.close()
    return orders


def add_payment(order_id, amount, date):
    conn = get_connection()
    cursor = conn.cursor()
    if date is None:
        cursor.execute("SELECT date('now')")
        date = cursor.fetchone()[0]
    cursor.execute('INSERT INTO Abonos (id_venta, monto, fecha) VALUES (?, ?, ?)', (order_id, amount, date))
    # Verificar si ya está pagado completamente
    cursor.execute('SELECT total_venta FROM Ventas WHERE id_venta = ?', (order_id,))
    total = cursor.fetchone()[0]
    cursor.execute('SELECT IFNULL(SUM(monto), 0) FROM Abonos WHERE id_venta = ?', (order_id,))
    paid = cursor.fetchone()[0] or 0
    if paid >= total:
        cursor.execute("UPDATE Ventas SET estado_pedido = 'Pagado' WHERE id_venta = ?", (order_id,))
    conn.commit()
    conn.close()


def cancel_order(order_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE Ventas SET estado_pedido = 'Cancelado' WHERE id_venta = ?", (order_id,))
    conn.commit()
    conn.close()


def create_sale(fecha=None, tipo_venta='Venta', id_cliente=None, estado_pedido='Entregado', total_venta=0.0):
    conn = get_connection()
    cursor = conn.cursor()
    if fecha is None:
        cursor.execute("SELECT date('now')")
        fecha = cursor.fetchone()[0]
    cursor.execute('''
        INSERT INTO Ventas (fecha, tipo_venta, id_cliente, estado_pedido, total_venta)
        VALUES (?, ?, ?, ?, ?)
    ''', (fecha, tipo_venta, id_cliente, estado_pedido, total_venta))
    sale_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return sale_id


def add_sale_detail(id_venta, id_variante, cantidad, precio_unitario):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO Detalle_Venta (id_venta, id_variante, cantidad, precio_unitario)
        VALUES (?, ?, ?, ?)
    ''', (id_venta, id_variante, cantidad, precio_unitario))
    conn.commit()
    conn.close()


def get_order_details(order_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT v.id_venta, COALESCE(c.nombre, 'Cliente General'), v.estado_pedido, v.fecha, v.total_venta,
               pb.nombre, vs.talla, dv.cantidad, dv.precio_unitario
        FROM Ventas v
        LEFT JOIN Clientes c ON v.id_cliente = c.id_cliente
        LEFT JOIN Detalle_Venta dv ON v.id_venta = dv.id_venta
        LEFT JOIN Variantes_Stock vs ON dv.id_variante = vs.id_variante
        LEFT JOIN Productos_Base pb ON vs.id_producto_base = pb.id_producto_base
        WHERE v.id_venta = ?
    ''', (order_id,))
    rows = cursor.fetchall()
    conn.close()
    return [{'pedido_id': r[0], 'cliente': r[1], 'estado': r[2], 'fecha': r[3],
             'total_venta': r[4], 'producto': r[5], 'talla': r[6],
             'cantidad': r[7], 'precio_unitario': r[8]} for r in rows]


def get_order_payments(order_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id_abono, monto, fecha FROM Abonos WHERE id_venta = ? ORDER BY fecha DESC', (order_id,))
    payments = cursor.fetchall()
    cursor.execute('SELECT IFNULL(SUM(monto), 0) FROM Abonos WHERE id_venta = ?', (order_id,))
    total_abonos = cursor.fetchone()[0] or 0
    conn.close()
    return {'total_abonos': total_abonos, 'payments': payments}


# ==================== DASHBOARD ====================

def get_products_count():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM Productos_Base")
    count = cursor.fetchone()[0]
    conn.close()
    return count


def get_clients_count():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM Clientes")
    count = cursor.fetchone()[0]
    conn.close()
    return count


def get_orders_count(status=None):
    """Cuenta solo pedidos reales (tipo_venta='Pedido'), no ventas rápidas."""
    conn = get_connection()
    cursor = conn.cursor()
    if status:
        cursor.execute(
            "SELECT COUNT(*) FROM Ventas WHERE tipo_venta='Pedido' AND estado_pedido = ?",
            (status,))
    else:
        cursor.execute("SELECT COUNT(*) FROM Ventas WHERE tipo_venta='Pedido'")
    count = cursor.fetchone()[0]
    conn.close()
    return count


def get_total_sales_today():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT IFNULL(SUM(total_venta), 0) FROM Ventas WHERE fecha = date('now')")
    total = cursor.fetchone()[0] or 0
    conn.close()
    return total


def get_weekly_sales_data():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT fecha, IFNULL(SUM(total_venta), 0)
        FROM Ventas WHERE fecha >= date('now', '-6 days')
        GROUP BY fecha ORDER BY fecha
    ''')
    rows = cursor.fetchall()
    conn.close()
    return {row[0]: row[1] for row in rows}


def get_recent_activity(limit=4):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT v.fecha, COALESCE(c.nombre, 'Cliente General'), v.estado_pedido, v.total_venta
        FROM Ventas v LEFT JOIN Clientes c ON v.id_cliente = c.id_cliente
        ORDER BY v.fecha DESC LIMIT ?
    ''', (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [f"Venta {row[0]} - {row[1]} - {row[2]} - ${row[3]:.2f}" for row in rows]


# ==================== REPORTES ====================

def get_daily_sales_summary(days=30):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT fecha, IFNULL(SUM(total_venta), 0) FROM Ventas
        WHERE fecha >= date('now', ?) GROUP BY fecha ORDER BY fecha DESC
    ''', (f'-{days - 1} days',))
    rows = cursor.fetchall()
    conn.close()
    return [{'fecha': row[0], 'total_venta': row[1]} for row in rows]


def get_cash_closure():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT IFNULL(SUM(total_venta), 0), COUNT(*), IFNULL(AVG(total_venta), 0) FROM Ventas WHERE fecha = date('now')")
    total_ventas, pedidos_hoy, promedio_ticket = cursor.fetchone()
    conn.close()
    return {'total_ventas': total_ventas or 0, 'pedidos_hoy': pedidos_hoy or 0, 'promedio_ticket': promedio_ticket or 0}


def get_monthly_sales_report():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT strftime('%Y-%m-%d', fecha), IFNULL(SUM(total_venta), 0) FROM Ventas
        WHERE fecha >= date('now', 'start of month') GROUP BY fecha ORDER BY fecha
    ''')
    rows = cursor.fetchall()
    conn.close()
    return [{'fecha': row[0], 'total_venta': row[1]} for row in rows]


def get_income_breakdown(date_str=None):
    conn = get_connection()
    cursor = conn.cursor()
    if date_str is None:
        cursor.execute("SELECT date('now')")
        date_str = cursor.fetchone()[0]
    cursor.execute("SELECT IFNULL(SUM(total_venta), 0) FROM Ventas WHERE fecha = ? AND tipo_venta = 'Venta'", (date_str,))
    rapid_sales = cursor.fetchone()[0] or 0
    cursor.execute('''
        SELECT IFNULL(SUM(a.monto), 0) FROM Abonos a
        JOIN Ventas v ON a.id_venta = v.id_venta
        WHERE a.fecha = ? AND v.tipo_venta = 'Pedido'
    ''', (date_str,))
    order_payments = cursor.fetchone()[0] or 0
    conn.close()
    return {'rapid_sales': rapid_sales, 'order_payments': order_payments, 'total_income': rapid_sales + order_payments}


def get_critical_stock_products(threshold=3):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT pb.nombre, vs.talla, vs.cantidad_stock, vs.id_variante
        FROM Variantes_Stock vs
        JOIN Productos_Base pb ON vs.id_producto_base = pb.id_producto_base
        WHERE vs.cantidad_stock < ?
        ORDER BY vs.cantidad_stock ASC, pb.nombre ASC
    ''', (threshold,))
    products = cursor.fetchall()
    conn.close()
    return products


def get_pending_orders_balance():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT v.id_venta, COALESCE(c.nombre, 'Cliente General'),
               v.total_venta, IFNULL(SUM(a.monto), 0),
               v.total_venta - IFNULL(SUM(a.monto), 0) AS saldo_pendiente
        FROM Ventas v
        LEFT JOIN Clientes c ON v.id_cliente = c.id_cliente
        LEFT JOIN Abonos a ON v.id_venta = a.id_venta
        WHERE v.tipo_venta = 'Pedido' AND v.estado_pedido != 'Pagado' AND v.estado_pedido != 'Cancelado'
        GROUP BY v.id_venta ORDER BY saldo_pendiente DESC
    ''')
    orders = cursor.fetchall()
    conn.close()
    return orders


def get_monthly_income_breakdown(year=None, month=None):
    import datetime
    conn = get_connection()
    cursor = conn.cursor()
    if year is None or month is None:
        today = datetime.date.today()
        year, month = today.year, today.month
    month_start = f"{year}-{month:02d}-01"
    month_end = f"{year + 1}-01-01" if month == 12 else f"{year}-{month + 1:02d}-01"
    cursor.execute("SELECT IFNULL(SUM(total_venta), 0) FROM Ventas WHERE fecha >= ? AND fecha < ? AND tipo_venta = 'Venta'", (month_start, month_end))
    rapid_sales = cursor.fetchone()[0] or 0
    cursor.execute('''
        SELECT IFNULL(SUM(a.monto), 0) FROM Abonos a
        JOIN Ventas v ON a.id_venta = v.id_venta
        WHERE a.fecha >= ? AND a.fecha < ? AND v.tipo_venta = 'Pedido'
    ''', (month_start, month_end))
    order_payments = cursor.fetchone()[0] or 0
    conn.close()
    return {'rapid_sales': rapid_sales, 'order_payments': order_payments, 'total_income': rapid_sales + order_payments, 'month': f"{year}-{month:02d}"}


def get_daily_payments_details(days=30):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT a.fecha, a.monto, v.tipo_venta, v.id_cliente, c.nombre,
               GROUP_CONCAT(p.nombre || ' (' || dv.cantidad || ')', ', ')
        FROM Abonos a
        JOIN Ventas v ON a.id_venta = v.id_venta
        LEFT JOIN Clientes c ON v.id_cliente = c.id_cliente
        LEFT JOIN Detalle_Venta dv ON v.id_venta = dv.id_venta
        LEFT JOIN Variantes_Stock vs ON dv.id_variante = vs.id_variante
        LEFT JOIN Productos_Base p ON vs.id_producto_base = p.id_producto_base
        WHERE a.fecha >= date('now', ?)
        GROUP BY a.id_abono ORDER BY a.fecha DESC
    ''', (f'-{days - 1} days',))
    rows = cursor.fetchall()
    conn.close()
    return [{'fecha': r[0], 'monto': r[1], 'tipo': r[2], 'cliente': r[4] or 'Cliente General', 'productos': r[5]} for r in rows]


def get_cash_closure_income():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT IFNULL(SUM(monto), 0), COUNT(*), IFNULL(AVG(monto), 0) FROM Abonos WHERE fecha = date('now')")
    total_ingresos, transacciones_hoy, promedio_transaccion = cursor.fetchone()
    conn.close()
    return {'total_ingresos': total_ingresos or 0, 'transacciones_hoy': transacciones_hoy or 0, 'promedio_transaccion': promedio_transaccion or 0}


def get_daily_income_summary(days=30):
    """Obtiene un resumen diario de ingresos totales (ventas + pagos)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT fecha, IFNULL(SUM(total_venta), 0) as total_ingresos FROM Ventas
        WHERE fecha >= date('now', ?) GROUP BY fecha ORDER BY fecha DESC
    ''', (f'-{days - 1} days',))
    rows = cursor.fetchall()
    conn.close()
    return [{'fecha': row[0], 'total_ingresos': row[1]} for row in rows]


def get_monthly_payments_report():
    """Obtiene un reporte mensual de ingresos."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT strftime('%Y-%m-%d', fecha), IFNULL(SUM(total_venta), 0) as total_ingresos FROM Ventas
        WHERE fecha >= date('now', 'start of month') GROUP BY fecha ORDER BY fecha
    ''')
    rows = cursor.fetchall()
    conn.close()
    return [{'fecha': row[0], 'total_ingresos': row[1]} for row in rows]


# ==================== USUARIOS ====================

def get_users(search_query=""):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id_usuario, nombre_usuario, rol, estado FROM Usuarios WHERE nombre_usuario LIKE ? ORDER BY id_usuario ASC",
        (f'%{search_query}%',)
    )
    users = cursor.fetchall()
    conn.close()
    return users


def add_user(username, password, role, estado='Activo'):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO Usuarios (nombre_usuario, password, rol, estado) VALUES (?, ?, ?, ?)',
        (username, hash_password(password), role, estado)
    )
    conn.commit()
    conn.close()


def update_user(user_id, username, password, role, estado='Activo'):
    conn = get_connection()
    cursor = conn.cursor()
    if password:
        cursor.execute(
            'UPDATE Usuarios SET nombre_usuario = ?, password = ?, rol = ?, estado = ? WHERE id_usuario = ?',
            (username, hash_password(password), role, estado, user_id)
        )
    else:
        cursor.execute(
            'UPDATE Usuarios SET nombre_usuario = ?, rol = ?, estado = ? WHERE id_usuario = ?',
            (username, role, estado, user_id)
        )
    conn.commit()
    conn.close()


def delete_user(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Usuarios WHERE id_usuario = ?", (user_id,))
    conn.commit()
    conn.close()


# ==================== CONFIGURACIONES ====================

def get_config(clave):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT valor FROM Configuraciones WHERE clave = ?", (clave,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None


def update_config(clave, valor):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT OR REPLACE INTO Configuraciones (clave, valor) VALUES (?, ?)", (clave, valor))
    conn.commit()
    conn.close()


# ==================== LICENCIAS ====================

def get_license_info():
    """Obtiene el estado actual de la licencia."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT clave, valor FROM Configuraciones WHERE clave IN ('licencia_key', 'licencia_estado', 'licencia_expira')")
    rows = cursor.fetchall()
    conn.close()
    info = {row[0]: row[1] for row in rows}
    return {
        'key': info.get('licencia_key', ''),
        'estado': info.get('licencia_estado', 'trial'),
        'expira': info.get('licencia_expira', ''),
    }


def activate_license(license_key: str):
    """
    Valida y activa una licencia.
    Formato de clave demo: FAST-XXXX-XXXX-XXXX
    """
    import re
    import datetime
    key = license_key.strip().upper()
    pattern = r'^FAST-[A-Z0-9]{4}-[A-Z0-9]{4}-[A-Z0-9]{4}$'
    if not re.match(pattern, key):
        return False, "Formato inválido. Usa: FAST-XXXX-XXXX-XXXX"

    expiry = (datetime.date.today() + datetime.timedelta(days=365)).isoformat()
    update_config('licencia_key', key)
    update_config('licencia_estado', 'activa')
    update_config('licencia_expira', expiry)
    return True, f"Licencia activada. Válida hasta {expiry}."


def check_license_active():
    """Verifica si la licencia está activa. Retorna True si puede operar."""
    import datetime
    info = get_license_info()
    if info['estado'] == 'activa':
        if info['expira']:
            try:
                expiry = datetime.date.fromisoformat(info['expira'])
                return expiry >= datetime.date.today()
            except ValueError:
                return False
        return True
    return True


# ==================== REPORTES MEJORADOS ====================

def get_daily_report_full(date_str=None):
    """
    Reporte diario completo: ventas del día con detalle por venta,
    abonos de pedidos del día, y resumen de pedidos pendientes.
    """
    import datetime
    conn = get_connection()
    cursor = conn.cursor()
    if date_str is None:
        cursor.execute("SELECT date('now')")
        date_str = cursor.fetchone()[0]

    # Ventas rápidas del día
    cursor.execute('''
        SELECT v.id_venta, v.fecha,
               COALESCE(c.nombre, 'Cliente General') as cliente,
               v.tipo_venta, v.estado_pedido, v.total_venta,
               GROUP_CONCAT(pb.nombre || ' x' || dv.cantidad, ' | ') as articulos,
               COUNT(dv.id_detalle) as num_articulos
        FROM Ventas v
        LEFT JOIN Clientes c ON v.id_cliente = c.id_cliente
        LEFT JOIN Detalle_Venta dv ON v.id_venta = dv.id_venta
        LEFT JOIN Variantes_Stock vs ON dv.id_variante = vs.id_variante
        LEFT JOIN Productos_Base pb ON vs.id_producto_base = pb.id_producto_base
        WHERE v.fecha = ? AND v.tipo_venta = 'Venta'
        GROUP BY v.id_venta
        ORDER BY v.id_venta
    ''', (date_str,))
    ventas = [dict(zip(['id_venta','fecha','cliente','tipo','estado','total','articulos','num_articulos'], r))
              for r in cursor.fetchall()]

    # Abonos de pedidos cobrados ese día
    cursor.execute('''
        SELECT a.id_abono, a.fecha, a.monto,
               COALESCE(c.nombre, 'Cliente General') as cliente,
               v.id_venta,
               GROUP_CONCAT(pb.nombre || ' x' || dv.cantidad, ' | ') as articulos
        FROM Abonos a
        JOIN Ventas v ON a.id_venta = v.id_venta AND v.tipo_venta = 'Pedido'
        LEFT JOIN Clientes c ON v.id_cliente = c.id_cliente
        LEFT JOIN Detalle_Venta dv ON v.id_venta = dv.id_venta
        LEFT JOIN Variantes_Stock vs ON dv.id_variante = vs.id_variante
        LEFT JOIN Productos_Base pb ON vs.id_producto_base = pb.id_producto_base
        WHERE a.fecha = ?
        GROUP BY a.id_abono
        ORDER BY a.id_abono
    ''', (date_str,))
    abonos = [dict(zip(['id_abono','fecha','monto','cliente','id_venta','articulos'], r))
              for r in cursor.fetchall()]

    # Totales del día
    total_ventas_rapidas = sum(v['total'] or 0 for v in ventas)
    total_abonos = sum(a['monto'] or 0 for a in abonos)
    num_ventas = len(ventas)
    num_abonos = len(abonos)

    conn.close()
    return {
        'fecha': date_str,
        'ventas': ventas,
        'abonos_pedidos': abonos,
        'total_ventas_rapidas': total_ventas_rapidas,
        'total_abonos': total_abonos,
        'total_ingresos': total_ventas_rapidas + total_abonos,
        'num_ventas': num_ventas,
        'num_abonos': num_abonos,
    }


def get_monthly_report_full(year=None, month=None):
    """
    Reporte mensual completo: resumen por día del mes y resumen global.
    """
    import datetime
    conn = get_connection()
    cursor = conn.cursor()
    if year is None or month is None:
        today = datetime.date.today()
        year, month = today.year, today.month

    month_start = f"{year}-{month:02d}-01"
    month_end = f"{year + 1}-01-01" if month == 12 else f"{year}-{month + 1:02d}-01"

    # Ventas rápidas por día
    cursor.execute('''
        SELECT v.fecha,
               COUNT(DISTINCT v.id_venta) as num_ventas,
               IFNULL(SUM(v.total_venta), 0) as total_dia,
               IFNULL(SUM(dv.cantidad), 0) as articulos_vendidos
        FROM Ventas v
        LEFT JOIN Detalle_Venta dv ON v.id_venta = dv.id_venta
        WHERE v.fecha >= ? AND v.fecha < ? AND v.tipo_venta = 'Venta'
        GROUP BY v.fecha ORDER BY v.fecha
    ''', (month_start, month_end))
    dias_ventas = {r[0]: {'num_ventas': r[1], 'total_ventas': r[2], 'articulos': r[3]}
                   for r in cursor.fetchall()}

    # Abonos de pedidos por día
    cursor.execute('''
        SELECT a.fecha, IFNULL(SUM(a.monto), 0) as total_abonos, COUNT(*) as num_abonos
        FROM Abonos a
        JOIN Ventas v ON a.id_venta = v.id_venta AND v.tipo_venta = 'Pedido'
        WHERE a.fecha >= ? AND a.fecha < ?
        GROUP BY a.fecha ORDER BY a.fecha
    ''', (month_start, month_end))
    dias_abonos = {r[0]: {'total_abonos': r[1], 'num_abonos': r[2]}
                   for r in cursor.fetchall()}

    # Merge por día
    all_dates = sorted(set(list(dias_ventas.keys()) + list(dias_abonos.keys())))
    dias = []
    for d in all_dates:
        v = dias_ventas.get(d, {'num_ventas': 0, 'total_ventas': 0, 'articulos': 0})
        a = dias_abonos.get(d, {'total_abonos': 0, 'num_abonos': 0})
        dias.append({
            'fecha': d,
            'num_ventas': v['num_ventas'],
            'total_ventas': v['total_ventas'],
            'articulos': v['articulos'],
            'total_abonos': a['total_abonos'],
            'total_dia': v['total_ventas'] + a['total_abonos'],
        })

    # Resumen de pedidos al día actual
    cursor.execute('''
        SELECT COUNT(*) FROM Ventas
        WHERE tipo_venta = 'Pedido' AND estado_pedido NOT IN ('Cancelado', 'Entregado')
        AND fecha >= ? AND fecha < ?
    ''', (month_start, month_end))
    pedidos_activos = cursor.fetchone()[0]

    cursor.execute('''
        SELECT IFNULL(SUM(v.total_venta - IFNULL(ab.total_ab,0)), 0)
        FROM Ventas v
        LEFT JOIN (SELECT id_venta, SUM(monto) as total_ab FROM Abonos GROUP BY id_venta) ab
            ON v.id_venta = ab.id_venta
        WHERE v.tipo_venta = 'Pedido' AND v.estado_pedido NOT IN ('Cancelado','Pagado','Entregado')
        AND v.fecha >= ? AND v.fecha < ?
    ''', (month_start, month_end))
    adeudos = cursor.fetchone()[0] or 0

    cursor.execute('''
        SELECT COUNT(*) FROM Ventas
        WHERE tipo_venta = 'Pedido' AND estado_pedido = 'Pagado'
        AND fecha >= ? AND fecha < ?
    ''', (month_start, month_end))
    pedidos_pagados = cursor.fetchone()[0]

    cursor.execute('''
        SELECT COUNT(*) FROM Ventas
        WHERE tipo_venta = 'Pedido' AND estado_pedido = 'Entregado'
        AND fecha >= ? AND fecha < ?
    ''', (month_start, month_end))
    pedidos_entregados = cursor.fetchone()[0]

    conn.close()
    total_mes = sum(d['total_dia'] for d in dias)
    return {
        'year': year, 'month': month,
        'month_label': f"{year}-{month:02d}",
        'dias': dias,
        'total_mes': total_mes,
        'num_dias': len(dias),
        'pedidos_activos': pedidos_activos,
        'adeudos': adeudos,
        'pedidos_pagados': pedidos_pagados,
        'pedidos_entregados': pedidos_entregados,
    }


def get_full_daily_sales_for_report(date_str=None):
    """Ventas del día con timestamp para reporte."""
    conn = get_connection()
    cursor = conn.cursor()
    if date_str is None:
        cursor.execute("SELECT date('now')")
        date_str = cursor.fetchone()[0]
    cursor.execute('''
        SELECT v.id_venta, v.fecha,
               COALESCE(c.nombre,'Cliente General') as cliente,
               COUNT(DISTINCT dv.id_detalle) as num_articulos,
               v.total_venta
        FROM Ventas v
        LEFT JOIN Clientes c ON v.id_cliente = c.id_cliente
        LEFT JOIN Detalle_Venta dv ON v.id_venta = dv.id_venta
        WHERE v.fecha = ?
        GROUP BY v.id_venta ORDER BY v.id_venta
    ''', (date_str,))
    rows = cursor.fetchall()
    conn.close()
    return rows


# ==================== FIDELIZACIÓN ====================

def get_promociones(solo_activas=False):
    conn = get_connection()
    cursor = conn.cursor()
    if solo_activas:
        cursor.execute(
            "SELECT id_promo,nombre,descripcion,tipo,meta,premio,activa,fecha_inicio,fecha_fin "
            "FROM Promociones WHERE activa=1 ORDER BY id_promo")
    else:
        cursor.execute(
            "SELECT id_promo,nombre,descripcion,tipo,meta,premio,activa,fecha_inicio,fecha_fin "
            "FROM Promociones ORDER BY id_promo")
    rows = cursor.fetchall()
    conn.close()
    return rows


def add_promocion(nombre, descripcion, tipo, meta, premio, fecha_inicio='', fecha_fin=''):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO Promociones (nombre,descripcion,tipo,meta,premio,activa,fecha_inicio,fecha_fin) "
        "VALUES (?,?,?,?,?,1,?,?)",
        (nombre, descripcion, tipo, meta, premio, fecha_inicio, fecha_fin))
    conn.commit(); conn.close()


def update_promocion(id_promo, nombre, descripcion, tipo, meta, premio,
                     activa, fecha_inicio='', fecha_fin=''):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE Promociones SET nombre=?,descripcion=?,tipo=?,meta=?,premio=?,"
        "activa=?,fecha_inicio=?,fecha_fin=? WHERE id_promo=?",
        (nombre, descripcion, tipo, meta, premio, activa, fecha_inicio, fecha_fin, id_promo))
    conn.commit(); conn.close()


def delete_promocion(id_promo):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM Progreso_Fidelizacion WHERE id_promo=?", (id_promo,))
    cursor.execute("DELETE FROM Promociones WHERE id_promo=?", (id_promo,))
    conn.commit(); conn.close()


def get_progreso_cliente(id_cliente):
    """Retorna el progreso de un cliente en todas las promociones activas."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT p.id_promo, p.nombre, p.tipo, p.meta, p.premio,
               COALESCE(pf.progreso_actual, 0) as progreso,
               COALESCE(pf.completado, 0) as completado,
               pf.fecha_ultima
        FROM Promociones p
        LEFT JOIN Progreso_Fidelizacion pf
            ON p.id_promo = pf.id_promo AND pf.id_cliente = ?
        WHERE p.activa = 1
        ORDER BY p.id_promo
    ''', (id_cliente,))
    rows = cursor.fetchall()
    conn.close()
    return [{'id_promo': r[0], 'nombre': r[1], 'tipo': r[2], 'meta': r[3],
             'premio': r[4], 'progreso': r[5], 'completado': r[6],
             'fecha_ultima': r[7]} for r in rows]


def registrar_visita_fidelizacion(id_cliente, monto_venta=0):
    """
    Llama tras cada venta para actualizar el progreso del cliente
    en todas las promociones activas.
    Retorna lista de promociones completadas en esta visita.
    """
    import datetime
    conn = get_connection()
    cursor = conn.cursor()
    today = datetime.date.today().isoformat()

    cursor.execute(
        "SELECT id_promo, tipo, meta FROM Promociones WHERE activa=1", )
    promos = cursor.fetchall()

    completadas = []
    for id_promo, tipo, meta in promos:
        # Obtener o crear registro de progreso
        cursor.execute(
            "SELECT id_progreso, progreso_actual, completado "
            "FROM Progreso_Fidelizacion WHERE id_cliente=? AND id_promo=?",
            (id_cliente, id_promo))
        row = cursor.fetchone()

        if row:
            id_prog, progreso, ya_completado = row
            if ya_completado:
                continue  # ya ganó este premio, no sumar más
            nuevo_progreso = progreso + (1 if tipo == 'visitas' else monto_venta)
            completado = 1 if nuevo_progreso >= meta else 0
            cursor.execute(
                "UPDATE Progreso_Fidelizacion SET progreso_actual=?,completado=?,fecha_ultima=? "
                "WHERE id_progreso=?",
                (nuevo_progreso, completado, today, id_prog))
        else:
            nuevo_progreso = 1 if tipo == 'visitas' else monto_venta
            completado = 1 if nuevo_progreso >= meta else 0
            cursor.execute(
                "INSERT INTO Progreso_Fidelizacion (id_cliente,id_promo,progreso_actual,completado,fecha_ultima) "
                "VALUES (?,?,?,?,?)",
                (id_cliente, id_promo, nuevo_progreso, completado, today))

        if completado:
            cursor.execute(
                "SELECT nombre, premio FROM Promociones WHERE id_promo=?", (id_promo,))
            promo_info = cursor.fetchone()
            if promo_info:
                completadas.append({'nombre': promo_info[0], 'premio': promo_info[1]})

    conn.commit()
    conn.close()
    return completadas


def reset_progreso_cliente(id_cliente, id_promo):
    """Reinicia el progreso de un cliente en una promoción (después de entregar el premio)."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE Progreso_Fidelizacion SET progreso_actual=0, completado=0 "
        "WHERE id_cliente=? AND id_promo=?",
        (id_cliente, id_promo))
    conn.commit(); conn.close()


def get_ranking_fidelizacion():
    """Top clientes por total de puntos/visitas acumuladas en todas las promociones."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT c.id_cliente, c.nombre, c.telefono,
               COUNT(DISTINCT pf.id_promo) as promos_activas,
               SUM(pf.progreso_actual) as total_progreso,
               SUM(pf.completado) as premios_ganados
        FROM Clientes c
        LEFT JOIN Progreso_Fidelizacion pf ON c.id_cliente = pf.id_cliente
        GROUP BY c.id_cliente
        ORDER BY premios_ganados DESC, total_progreso DESC
    ''')
    rows = cursor.fetchall()
    conn.close()
    return rows


def get_dashboard_extra():
    """KPIs adicionales para el dashboard."""
    conn = get_connection()
    cursor = conn.cursor()
    # Ventas del mes actual
    cursor.execute('''
        SELECT IFNULL(SUM(total_venta), 0) FROM Ventas
        WHERE strftime('%Y-%m', fecha) = strftime('%Y-%m', date('now'))
        AND tipo_venta = 'Venta'
    ''')
    ventas_mes = cursor.fetchone()[0] or 0
    # Pedidos pendientes (en fabricación / apartados)
    cursor.execute('''
        SELECT COUNT(*) FROM Ventas
        WHERE tipo_venta='Pedido' AND estado_pedido NOT IN ('Pagado','Cancelado','Entregado')
    ''')
    pedidos_pendientes = cursor.fetchone()[0] or 0
    # Ticket promedio hoy
    cursor.execute('''
        SELECT IFNULL(AVG(total_venta), 0) FROM Ventas WHERE fecha = date('now')
    ''')
    ticket_promedio = cursor.fetchone()[0] or 0
    # Stock crítico
    cursor.execute(
        'SELECT COUNT(*) FROM Variantes_Stock '
        'WHERE stock_min_activo=1 AND cantidad_stock < stock_min_cantidad')
    stock_critico = cursor.fetchone()[0] or 0
    conn.close()
    return {
        'ventas_mes': ventas_mes,
        'pedidos_pendientes': pedidos_pendientes,
        'ticket_promedio': ticket_promedio,
        'stock_critico': stock_critico,
    }


def get_low_stock_variants():
    """Variantes con stock_min_activo=1 y stock < mínimo configurado."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute('''
        SELECT pb.nombre, vs.talla, vs.cantidad_stock, vs.stock_min_cantidad, vs.id_variante
        FROM Variantes_Stock vs
        JOIN Productos_Base pb ON vs.id_producto_base = pb.id_producto_base
        WHERE vs.stock_min_activo = 1 AND vs.cantidad_stock < vs.stock_min_cantidad
        ORDER BY vs.cantidad_stock ASC
    ''')
    rows = cursor.fetchall()
    conn.close()
    return rows


# ==================== BACKUP / RESTORE / APP SIZE ====================

import shutil as _shutil

def get_backup_info():
    """Retorna info del último backup guardada en Configuraciones."""
    return {
        'ultimo_backup': get_config('ultimo_backup') or 'Nunca',
        'ultima_exportacion': get_config('ultima_exportacion') or 'Nunca',
    }


def backup_database(dest_path: str) -> bool:
    """Copia la BD a dest_path. Retorna True si fue exitoso."""
    import datetime
    try:
        _shutil.copy2(DB_PATH, dest_path)
        ts = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
        update_config('ultimo_backup', ts)
        return True
    except Exception:
        return False


def restore_database(src_path: str) -> bool:
    """Restaura la BD desde src_path (reemplaza la actual)."""
    try:
        _shutil.copy2(src_path, DB_PATH)
        return True
    except Exception:
        return False


def export_app_data(dest_zip: str) -> bool:
    """
    Exporta: BD + imágenes de productos en un ZIP.
    Retorna True si fue exitoso.
    """
    import zipfile, datetime
    try:
        with zipfile.ZipFile(dest_zip, 'w', zipfile.ZIP_DEFLATED) as zf:
            # Base de datos
            zf.write(DB_PATH, 'fast_sale_data/fast_sale.db')
            # Imágenes de productos
            import os as _os
            products_dir = _os.path.join(BASE_DIR, 'assets', 'products')
            if _os.path.exists(products_dir):
                for fname in _os.listdir(products_dir):
                    fpath = _os.path.join(products_dir, fname)
                    if _os.path.isfile(fpath):
                        zf.write(fpath, f'fast_sale_data/products/{fname}')
        ts = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')
        update_config('ultima_exportacion', ts)
        return True
    except Exception:
        return False


def import_app_data(src_zip: str) -> tuple:
    """
    Importa datos desde un ZIP exportado previamente.
    Retorna (True, mensaje) o (False, error).
    """
    import zipfile, os as _os
    try:
        with zipfile.ZipFile(src_zip, 'r') as zf:
            names = zf.namelist()
            if 'fast_sale_data/fast_sale.db' not in names:
                return False, "El archivo no es un respaldo válido de Fast Sale."
            # Restaurar BD
            with zf.open('fast_sale_data/fast_sale.db') as src:
                with open(DB_PATH, 'wb') as dst:
                    dst.write(src.read())
            # Restaurar imágenes
            products_dir = _os.path.join(BASE_DIR, 'assets', 'products')
            _os.makedirs(products_dir, exist_ok=True)
            for name in names:
                if name.startswith('fast_sale_data/products/'):
                    fname = _os.path.basename(name)
                    if fname:
                        with zf.open(name) as src:
                            with open(_os.path.join(products_dir, fname), 'wb') as dst:
                                dst.write(src.read())
        return True, "Datos importados correctamente. Reinicia la app."
    except Exception as e:
        return False, f"Error al importar: {e}"


def get_app_size_info() -> dict:
    """
    Retorna el desglose del espacio utilizado por los datos de la app:
    base de datos, imágenes de productos y otros recursos (logos, iconos, qss).
    El total es la SUMA de estas tres categorías (no de todo el proyecto:
    se excluyen .git, código fuente, __pycache__ y documentos de desarrollo,
    que no existen en una build instalada).
    """
    import os as _os

    def folder_size(path, exclude_dirs=None):
        total = 0
        exclude_dirs = exclude_dirs or set()
        if _os.path.exists(path):
            for dirpath, dirnames, files in _os.walk(path):
                dirnames[:] = [d for d in dirnames if d not in exclude_dirs]
                for f in files:
                    try:
                        total += _os.path.getsize(_os.path.join(dirpath, f))
                    except Exception:
                        pass
        return total

    assets_dir   = _os.path.join(BASE_DIR, 'assets')
    products_dir = _os.path.join(assets_dir, 'products')

    db_size       = _os.path.getsize(DB_PATH) if _os.path.exists(DB_PATH) else 0
    products_size = folder_size(products_dir)
    # "Otros recursos" = todo lo de assets/ excepto la carpeta products/
    assets_total  = folder_size(assets_dir)
    otros_size    = max(0, assets_total - products_size)

    total_size = db_size + products_size + otros_size

    def fmt(b):
        for unit in ('B', 'KB', 'MB', 'GB'):
            if b < 1024:
                return f"{b:.1f} {unit}"
            b /= 1024
        return f"{b:.1f} GB"

    return {
        'db':       fmt(db_size),
        'imagenes': fmt(products_size),
        'otros':    fmt(otros_size),
        'total':    fmt(total_size),
        'db_bytes': db_size,
    }
