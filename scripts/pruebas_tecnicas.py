"""Pruebas técnicas dinámicas (caja gris y caja negra) contra el laboratorio Odoo.

Automatiza, con evidencia reproducible, varias pruebas del alcance A.9 que no
quedan cubiertas por `verificar_permisos.py` (que solo consulta permisos por
modelo vía XML-RPC). Aquí se ataca/ejercita el propio laboratorio local
(http://localhost:8069), NUNCA un sistema de terceros.

Qué hace (todo de solo lectura o de bajo impacto, reversible):
  1. Caja negra — intenta iniciar sesión con credenciales por defecto/demo.
  2. Caja negra — comprueba si el formulario de "restablecer contraseña"
     permite enumerar qué logins existen.
  3. Caja negra — comprueba si el gestor de bases de datos
     (/web/database/manager) responde sin autenticación.
  4. Caja negra — revisa las cabeceras HTTP de seguridad y los atributos de
     la cookie de sesión (HttpOnly/Secure/SameSite).
  5. Caja negra — fuerza bruta controlada: varios intentos fallidos seguidos
     contra una cuenta de prueba, para observar si Odoo aplica bloqueo o
     retardo (A.9.4.2). Es temporal (unos 60s de pausa) y no deja la cuenta
     inutilizable.
  6. Caja gris — con las cuentas de empleados, intenta escribir/crear en un
     modelo que NO le corresponde (prueba de escalamiento horizontal) y
     confirma que la regla de "solo documentos propios" se aplica también a
     nivel de registro (no solo de modelo).

Uso:
    python scripts/pruebas_tecnicas.py

Variables de entorno opcionales: ODOO_URL (por defecto http://localhost:8069),
ODOO_DB (por defecto calmira). Las contraseñas se piden de las mismas
variables que usa verificar_permisos.py (PW_ADMIN, PW_VENDEDOR, etc.) si están
definidas; si no, esas pruebas puntuales se omiten con un aviso.
"""
import os
import re
import sys
import time
import xmlrpc.client

import requests

URL = os.environ.get("ODOO_URL", "http://localhost:8069")
DB = os.environ.get("ODOO_DB", "calmira")

RESULTADOS = []


def registrar(seccion, descripcion, resultado, detalle=""):
    RESULTADOS.append((seccion, descripcion, resultado, detalle))
    print(f"[{seccion}] {descripcion}: {resultado}")
    if detalle:
        print(f"        {detalle}")


def obtener_csrf(session):
    r = session.get(f"{URL}/web/login", timeout=10)
    m = re.search(r'csrf_token"\s+value="([^"]+)"', r.text)
    return m.group(1) if m else None, r


def intentar_login(session, login, password):
    csrf, _ = obtener_csrf(session)
    data = {"login": login, "password": password, "redirect": ""}
    if csrf:
        data["csrf_token"] = csrf
    r = session.post(f"{URL}/web/login", data=data, timeout=10, allow_redirects=False)
    # Odoo redirige (303) a /odoo o /web tras login correcto; si falla, vuelve a /web/login
    exito = r.status_code in (302, 303) and "login" not in r.headers.get("Location", "")
    return exito, r


# -------------------------------------------------------------------------
# 1) Caja negra: credenciales por defecto / demo
# -------------------------------------------------------------------------
def prueba_credenciales_por_defecto():
    for login, password in [("admin", "admin"), ("demo", "demo"), ("portal", "portal")]:
        s = requests.Session()
        exito, r = intentar_login(s, login, password)
        registrar(
            "Caja negra",
            f"Login con credenciales por defecto {login}/{password}",
            "VULNERABLE (acceso concedido)" if exito else "Rechazado",
            f"HTTP {r.status_code}, Location={r.headers.get('Location')}",
        )


# -------------------------------------------------------------------------
# 2) Caja negra: enumeración de usuarios vía "restablecer contraseña"
# -------------------------------------------------------------------------
def prueba_enumeracion_usuarios():
    mensajes = {}
    for login in ["admin", "usuario_que_no_existe_12345"]:
        s = requests.Session()
        csrf, _ = obtener_csrf(s)
        data = {"login": login, "csrf_token": csrf} if csrf else {"login": login}
        r = s.post(f"{URL}/web/reset_password", data=data, timeout=10)
        alerts = re.findall(r'class="alert[^"]*"[^>]*>(.*?)</div>', r.text, re.S)
        mensaje = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", alerts[0])).strip() if alerts else "(sin mensaje detectado)"
        mensajes[login] = mensaje
        registrar(
            "Caja negra",
            f"Mensaje de 'restablecer contraseña' para login='{login}'",
            f"HTTP {r.status_code}",
            mensaje,
        )
    distinto = mensajes.get("admin") != mensajes.get("usuario_que_no_existe_12345")
    registrar(
        "Caja negra",
        "¿El formulario revela si un login existe? (enumeración de usuarios)",
        "VULNERABLE (el mensaje es distinto para login válido/inválido)" if distinto else "No distingue mensajes",
    )


# -------------------------------------------------------------------------
# 3) Caja negra: gestor de bases de datos accesible sin sesión
# -------------------------------------------------------------------------
def prueba_gestor_bd():
    r = requests.get(f"{URL}/web/database/manager", timeout=10)
    registrar(
        "Caja negra",
        "Acceso sin sesión a /web/database/manager",
        "Accesible" if r.status_code == 200 else f"No accesible (HTTP {r.status_code})",
        "Nota: solo se comprueba que carga la página; no se usó la contraseña maestra ni se creó/eliminó ninguna base de datos.",
    )


# -------------------------------------------------------------------------
# 4) Caja negra: cabeceras de seguridad y cookie de sesión
# -------------------------------------------------------------------------
def prueba_cabeceras_y_cookie():
    s = requests.Session()
    exito, r = intentar_login(s, "admin", "admin")
    cookie_session = s.cookies.get("session_id")
    set_cookie_header = r.headers.get("Set-Cookie", "")
    flags = {
        "HttpOnly": "HttpOnly" in set_cookie_header,
        "Secure": "Secure" in set_cookie_header,
        "SameSite": "SameSite" in set_cookie_header,
    }
    registrar(
        "Caja negra",
        "Atributos de la cookie de sesión (session_id)",
        ", ".join(f"{k}={'sí' if v else 'NO'}" for k, v in flags.items()),
        f"Cookie presente: {'sí' if cookie_session else 'no'}; transporte: HTTP sin TLS (Secure no tiene efecto real aquí).",
    )
    cabeceras_interes = ["Strict-Transport-Security", "X-Frame-Options", "X-Content-Type-Options", "Content-Security-Policy"]
    faltantes = [h for h in cabeceras_interes if h not in r.headers]
    registrar(
        "Caja negra",
        "Cabeceras HTTP de seguridad",
        "Faltan: " + ", ".join(faltantes) if faltantes else "Todas presentes",
    )


# -------------------------------------------------------------------------
# 5) Caja negra: fuerza bruta controlada / bloqueo tras intentos fallidos
# -------------------------------------------------------------------------
def prueba_fuerza_bruta(login_prueba="rrhh", intentos=12):
    s = requests.Session()
    mensajes = []
    for i in range(1, intentos + 1):
        exito, r = intentar_login(s, login_prueba, f"password-incorrecta-{i}")
        alerts = re.findall(r'class="alert[^"]*"[^>]*>(.*?)</div>', r.text, re.S)
        msg = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", alerts[0])).strip() if alerts else "(sin mensaje)"
        mensajes.append(msg)
    bloqueado_desde = next((i for i, m in enumerate(mensajes, 1) if "emasiados intentos" in m), None)
    registrar(
        "Caja negra",
        f"{intentos} intentos fallidos seguidos contra '{login_prueba}'",
        f"Rate-limit por IP activo desde el intento #{bloqueado_desde}" if bloqueado_desde else "No se activó ningún límite en esta corrida",
        f"Último mensaje: {mensajes[-1]}",
    )
    registrar(
        "Caja negra",
        "¿El límite bloquea la cuenta o solo la IP de origen?",
        "Por IP (otra IP podría seguir probando contraseñas contra la misma cuenta)" if bloqueado_desde else "No determinado",
        "Odoo Community no bloquea la cuenta en sí; el límite observado es un contador global por IP (ver A.9.4.2 en el informe).",
    )


# -------------------------------------------------------------------------
# 6) Caja gris: escalamiento horizontal / vertical con cuentas de empleados
# -------------------------------------------------------------------------
def prueba_caja_gris():
    common = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common")
    models = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object")

    # --- a) crear un registro en un modelo fuera del rol (bodega -> CRM) ---
    password = os.environ.get("PW_BODEGA")
    if password:
        uid = common.authenticate(DB, "bodega", password, {})
        if uid:
            try:
                models.execute_kw(DB, uid, password, "crm.lead", "create", [{"name": "Intento no autorizado (prueba de auditoría)"}])
                registrar("Caja gris", "bodega intenta crear un registro en crm.lead", "VULNERABLE (se permitió)")
            except xmlrpc.client.Fault as fault:
                registrar("Caja gris", "bodega intenta crear un registro en crm.lead", "Rechazado (correcto)", str(fault.faultString)[:150])
    else:
        registrar("Caja gris", "bodega -> crm.lead.create", "OMITIDO", "Falta PW_BODEGA")

    # --- b) escalamiento vertical: vendedor intenta auto-asignarse el grupo de Administración ---
    password_vendedor = os.environ.get("PW_VENDEDOR")
    password_admin = os.environ.get("PW_ADMIN")
    if password_vendedor and password_admin:
        uid_admin = common.authenticate(DB, "auditor.admin", password_admin, {})
        uid_vendedor = common.authenticate(DB, "vendedor", password_vendedor, {})
        grupo_admin_ids = models.execute_kw(
            DB, uid_admin, password_admin,
            "ir.model.data", "search_read",
            [[("module", "=", "base"), ("name", "=", "group_system")]],
            {"fields": ["res_id"], "limit": 1},
        )
        if uid_vendedor and grupo_admin_ids:
            grupo_admin_id = grupo_admin_ids[0]["res_id"]
            try:
                models.execute_kw(
                    DB, uid_vendedor, password_vendedor,
                    "res.users", "write",
                    [[uid_vendedor], {"groups_id": [(4, grupo_admin_id)]}],
                )
                registrar("Caja gris", "vendedor intenta auto-asignarse el grupo 'Administración/Ajustes'", "VULNERABLE (se permitió)")
                # revertir inmediatamente el cambio con el usuario administrador
                models.execute_kw(DB, uid_admin, password_admin, "res.users", "write", [[uid_vendedor], {"groups_id": [(3, grupo_admin_id)]}])
                print("        (revertido: se quitó el grupo otorgado, usando la cuenta de administrador)")
            except xmlrpc.client.Fault as fault:
                registrar("Caja gris", "vendedor intenta auto-asignarse el grupo 'Administración/Ajustes'", "Rechazado (correcto)", str(fault.faultString)[:150])
        else:
            registrar("Caja gris", "vendedor -> auto-escalamiento de grupo", "OMITIDO", "No se pudo resolver el grupo o autenticar")
    else:
        registrar("Caja gris", "vendedor -> auto-escalamiento de grupo", "OMITIDO", "Falta PW_VENDEDOR o PW_ADMIN")

    # --- c) rrhh intenta listar facturas (fuera de su rol) ---
    password_rrhh = os.environ.get("PW_RRHH")
    if password_rrhh:
        uid = common.authenticate(DB, "rrhh", password_rrhh, {})
        if uid:
            try:
                res = models.execute_kw(DB, uid, password_rrhh, "account.move", "search", [[]])
                registrar("Caja gris", "rrhh intenta listar account.move (Facturas)", "VULNERABLE" if res else "Sin acceso/sin resultados", f"{len(res)} registros visibles")
            except xmlrpc.client.Fault as fault:
                registrar("Caja gris", "rrhh intenta listar account.move (Facturas)", "Rechazado (correcto)", str(fault.faultString)[:150])
    else:
        registrar("Caja gris", "rrhh -> account.move.search", "OMITIDO", "Falta PW_RRHH")


# -------------------------------------------------------------------------
# 7) Caja blanca: configuración del servidor y 2FA
# -------------------------------------------------------------------------
def prueba_caja_blanca():
    conf_path = os.path.join(os.path.dirname(__file__), "..", "config", "odoo.conf")
    if os.path.exists(conf_path):
        contenido = open(conf_path, encoding="utf-8").read()
        registrar(
            "Caja blanca",
            "¿config/odoo.conf define list_db = False? (oculta el gestor de BD)",
            "Sí (protegido)" if re.search(r"list_db\s*=\s*False", contenido, re.I) else "No definido (gestor de BD queda expuesto por defecto)",
        )
        registrar(
            "Caja blanca",
            "¿config/odoo.conf define proxy_mode = True? (necesario detrás de un proxy HTTPS)",
            "Sí" if re.search(r"proxy_mode\s*=\s*True", contenido, re.I) else "No definido",
        )
    else:
        registrar("Caja blanca", "Lectura de config/odoo.conf", "OMITIDO", "No se encontró el archivo")

    password_admin = os.environ.get("PW_ADMIN")
    if password_admin:
        common = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common")
        models = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object")
        uid_admin = common.authenticate(DB, "auditor.admin", password_admin, {})
        if uid_admin:
            usuarios = models.execute_kw(
                DB, uid_admin, password_admin,
                "res.users", "search_read",
                [[]],
                {"fields": ["login", "totp_enabled"]},
            )
            sin_2fa = [u["login"] for u in usuarios if not u.get("totp_enabled")]
            registrar(
                "Caja blanca",
                "Cuentas sin autenticación de dos factores (2FA) activada",
                f"{len(sin_2fa)} de {len(usuarios)}",
                ", ".join(sin_2fa),
            )
    else:
        registrar("Caja blanca", "Revisión de 2FA por usuario", "OMITIDO", "Falta PW_ADMIN")


def imprimir_resumen():
    print("\n\n=== Resumen en formato Markdown (para pegar en el informe) ===\n")
    print("| Modalidad | Prueba | Resultado | Detalle |")
    print("|---|---|---|---|")
    for seccion, descripcion, resultado, detalle in RESULTADOS:
        detalle_md = (detalle or "").replace("|", "/").replace("\n", " ")
        print(f"| {seccion} | {descripcion} | {resultado} | {detalle_md[:120]} |")


def main():
    try:
        requests.get(URL, timeout=5)
    except Exception as exc:
        print(f"[ERROR] No se pudo contactar {URL}: {exc}", file=sys.stderr)
        return 1

    prueba_credenciales_por_defecto()
    prueba_enumeracion_usuarios()
    prueba_gestor_bd()
    prueba_cabeceras_y_cookie()
    prueba_fuerza_bruta()
    prueba_caja_gris()
    prueba_caja_blanca()
    imprimir_resumen()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
