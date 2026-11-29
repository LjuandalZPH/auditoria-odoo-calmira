"""Genera la matriz de permisos (lectura/escritura) por usuario y modelo vía XML-RPC.

Es la evidencia técnica y reproducible para el control A.9.4 (restricción del acceso
a la información): compara, para cada usuario del laboratorio, si Odoo le permite
leer o escribir en cada modelo clave, sin importar qué menú le muestre la interfaz.

No modifica datos: usa `check_access_rights(... raise_exception=False)`, que solo
consulta las reglas de acceso (ir.model.access / grupos), nunca ejecuta la operación.

Uso (PowerShell), con las contraseñas de `credenciales_prueba.md`:

    $env:PW_SUPERADMIN='admin'
    $env:PW_ADMIN='Calmira#Admin-7429'
    $env:PW_VENDEDOR='Ventas.Calmira-3816'
    $env:PW_CONTADOR='Conta.Calmira-5207'
    $env:PW_BODEGA='Bodega.Calmira-9143'
    $env:PW_RRHH='Rrhh.Calmira-6684'
    python scripts/verificar_permisos.py

Variables opcionales: ODOO_URL (por defecto http://localhost:8069),
ODOO_DB (por defecto calmira).
"""
import os
import sys
import xmlrpc.client

URL = os.environ.get("ODOO_URL", "http://localhost:8069")
DB = os.environ.get("ODOO_DB", "calmira")

# login, variable de entorno con la contraseña
USUARIOS = [
    ("admin", "PW_SUPERADMIN"),
    ("auditor.admin", "PW_ADMIN"),
    ("vendedor", "PW_VENDEDOR"),
    ("contador", "PW_CONTADOR"),
    ("bodega", "PW_BODEGA"),
    ("rrhh", "PW_RRHH"),
]

# modelo técnico, etiqueta para la tabla
MODELOS = [
    ("sale.order", "Pedidos venta"),
    ("crm.lead", "CRM"),
    ("account.move", "Facturas"),
    ("stock.picking", "Transf. inventario"),
    ("hr.employee", "Empleados"),
    ("res.users", "Usuarios"),
]

OPERACIONES = [("read", "R"), ("write", "W")]


def main() -> int:
    common = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common")
    models = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object")

    try:
        version = common.version()
        print(f"Conectado a Odoo {version.get('server_version')} en {URL} (BD: {DB})\n")
    except Exception as exc:  # conexión rechazada, Odoo caído, etc.
        print(f"[ERROR] No se pudo contactar a Odoo en {URL}: {exc}", file=sys.stderr)
        return 1

    filas = []
    for login, pw_var in USUARIOS:
        password = os.environ.get(pw_var)
        if not password:
            print(f"[AVISO] {pw_var} no está definida; se omite el usuario '{login}'.")
            continue

        uid = common.authenticate(DB, login, password, {})
        if not uid:
            print(f"[ERROR] Autenticación fallida para '{login}' (revisar contraseña).")
            continue

        fila = {"Usuario": login}
        for modelo, etiqueta in MODELOS:
            permisos = ""
            for operacion, letra in OPERACIONES:
                try:
                    permitido = models.execute_kw(
                        DB, uid, password,
                        modelo, "check_access_rights",
                        [operacion],
                        {"raise_exception": False},
                    )
                except Exception as exc:
                    permitido = False
                    print(f"[AVISO] {login}/{modelo}/{operacion}: {exc}")
                if permitido:
                    permisos += letra
            fila[etiqueta] = permisos or "-"
        filas.append(fila)

    if not filas:
        print("No se obtuvo ningún resultado (¿faltan las variables de entorno con las contraseñas?).")
        return 1

    # --- tabla markdown, lista para pegar en el informe ---
    columnas = ["Usuario"] + [etq for _, etq in MODELOS]
    print("\n| " + " | ".join(columnas) + " |")
    print("|" + "|".join(["---"] * len(columnas)) + "|")
    for fila in filas:
        print("| " + " | ".join(fila[c] for c in columnas) + " |")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
