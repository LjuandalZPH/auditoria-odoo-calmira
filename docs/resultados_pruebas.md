# Resultados de las pruebas ejecutadas — Laboratorio Odoo "Calmira Distribuciones S.A.S."

> Pruebas ejecutadas el 29/11/2026 contra el laboratorio local (`http://localhost:8069`, Docker). Todas las pruebas se realizaron sobre el propio entorno de laboratorio de los auditores; ninguna se dirigió a un sistema de terceros. Las de caja negra se limitaron a accesos de lectura y a un número acotado de intentos fallidos de login (sin alterar datos ni usar la contraseña maestra del gestor de bases de datos). Herramientas: `scripts/verificar_permisos.py`, `scripts/pruebas_tecnicas.py` (ambos en el repositorio, reproducibles) y una demostración puntual con sockets TCP crudos equivalente a lo que mostraría una captura de Wireshark.

---

## 1. Caja blanca (administrador)

| Prueba | Resultado |
|---|---|
| `config/odoo.conf` define `list_db = False` (oculta `/web/database/manager`) | **No** — queda expuesto por defecto |
| `config/odoo.conf` define `proxy_mode = True` (necesario detrás de HTTPS) | No definido — consistente con que hoy no hay proxy HTTPS delante de Odoo |
| Cuentas con autenticación de dos factores (2FA) activada | **0 de 8** (`admin`, `auditor.admin`, `vendedor`, `contador`, `bodega`, `rrhh`, `demo`, `portal`) |
| Política de complejidad de contraseñas | Odoo Community no incluye el módulo de política de contraseñas (es de Enterprise); no hay longitud mínima ni expiración configurada |

**Hallazgo (A.9.4.3 / A.9.2.4):** ninguna cuenta tiene 2FA activo, incluida la de administrador. Combinado con `admin/admin`, un atacante con esa contraseña obtiene control total sin ninguna segunda barrera.

---

## 2. Caja gris (cuentas de empleados, vía XML-RPC)

### 2.1 Matriz de permisos por modelo (`verificar_permisos.py`)

Se ejecutó contra el laboratorio real y **coincide exactamente** con lo documentado en `README-setup.md` §4:

| Usuario | Pedidos venta | CRM | Facturas | Transf. inventario | Empleados | Usuarios |
|---|---|---|---|---|---|---|
| admin / auditor.admin | RW | RW | RW | RW | RW | RW |
| vendedor | RW | RW | R | RW | - | R |
| contador | RW | - | RW | RW | - | R |
| bodega | RW | - | - | RW | - | R |
| rrhh | - | - | - | - | RW | R |

Confirma el hallazgo ya anticipado en el README: **bodega y contador tienen escritura en `sale.order`** (pedidos de venta) aunque no lo necesiten para su función principal — permiso implícito entre módulos (`sale_stock`, facturación), relevante para A.9.4.1 (mínimo privilegio).

### 2.2 Pruebas de escalamiento (`pruebas_tecnicas.py`)

| Prueba | Resultado |
|---|---|
| `bodega` intenta crear un registro en `crm.lead` (fuera de su rol) | **Rechazado correctamente** — Odoo exige el grupo Ventas/Administrador o Ventas/Usuario |
| `vendedor` intenta auto-asignarse el grupo "Administración/Ajustes" (escalamiento vertical) | **Rechazado correctamente** — requiere el grupo "Administración/Derechos de acceso" |
| `rrhh` intenta listar `account.move` (Facturas, fuera de su rol) | **Rechazado correctamente** — requiere el grupo Facturación/Administrador |

**Conclusión caja gris:** a nivel de *modelo completo* los controles de acceso de Odoo funcionan correctamente (niegan lo que no corresponde). El hallazgo real de A.9.4.1 no es una falla de aplicación del control, sino un **diseño de permisos demasiado amplio** en los módulos instalados (ver §2.1): el principio de mínimo privilegio no se ajustó para Calmira, se dejó el comportamiento por defecto de Odoo.

---

## 3. Caja negra (atacante externo, sin credenciales previas)

| Prueba | Resultado | Severidad |
|---|---|---|
| Login con `admin/admin` | **Acceso concedido** (control total) | **Crítico** |
| Login con `demo/demo` | **Acceso concedido** (escritura en ventas, CRM, facturas, inventario) | Alto |
| Login con `portal/portal` | **Acceso concedido** (portal de cliente) | Medio |
| Formulario "restablecer contraseña" revela si un login existe | **Sí** — mensaje distinto: *"Enviamos las instrucciones..."* vs. *"No se encontró una cuenta..."* | Medio (facilita enumerar usuarios válidos antes de un ataque de fuerza bruta dirigido) |
| `/web/database/manager` accesible sin sesión | **Sí** (solo se comprobó que carga; no se usó la contraseña maestra ni se creó/eliminó ninguna base de datos) | Medio — mala práctica aunque esté protegido por contraseña maestra |
| Atributos de la cookie `session_id` | `HttpOnly`: sí · `Secure`: **no** · `SameSite`: **no definido** | Medio |
| Cabeceras HTTP de seguridad | `X-Frame-Options`, `Content-Security-Policy` y `X-Content-Type-Options` sí están presentes en las páginas renderizadas; **`Strict-Transport-Security` está ausente** (sin TLS, tampoco tendría efecto) | Bajo (consecuencia directa de no usar HTTPS) |
| 12 intentos fallidos seguidos contra `rrhh` | **Rate-limit por IP activo desde el intento #11** (mensaje "Demasiados intentos de inicio de sesión erróneos") | — (control presente, ver nota) |
| Comunicación en texto claro | Confirmado con una petición TCP cruda al puerto 8069: la petición `POST /web/login` con `login=admin&password=admin` viaja sin ningún cifrado — equivalente a lo que se vería con Wireshark (`tcp.port == 8069`) | **Crítico** |

**Nota sobre el límite de intentos (A.9.4.2):** el control sí existe, pero es un contador **por dirección IP**, no por cuenta. Esto tiene dos lecturas para el informe:
- Positivo: mitiga la fuerza bruta automatizada desde un mismo origen.
- Negativo: (a) un atacante distribuido (varias IPs) no se ve afectado; (b) el límite compartido por IP puede dejar sin acceso temporalmente a usuarios legítimos que comparten la misma IP (p. ej. toda una oficina detrás de un NAT) ante los intentos fallidos de un tercero — un efecto colateral de disponibilidad a considerar.

---

## 4. Resumen de severidad (para la matriz de hallazgos)

| # | Hallazgo | Control A.9 | Severidad |
|---|---|---|---|
| 1 | Cuenta `admin/admin` sin cambiar | A.9.2.3 / A.9.2.4 | Crítico |
| 2 | Comunicación HTTP sin cifrar (credenciales y cookie de sesión en claro) | A.9.4.2 | Crítico |
| 3 | Cuentas demo (`demo/demo`, `portal/portal`) activas con acceso de escritura | A.9.2.4 / A.9.2.5 | Alto |
| 4 | Ninguna cuenta tiene 2FA activo | A.9.4.3 | Alto |
| 5 | Permisos implícitos entre módulos (bodega/contador con escritura en `sale.order`) | A.9.4.1 | Medio |
| 6 | Enumeración de usuarios vía "restablecer contraseña" | A.9.4.2 | Medio |
| 7 | Gestor de bases de datos (`/web/database/manager`) expuesto sin `list_db = False` | A.9.4.1 / A.9.4.4 | Medio |
| 8 | Cookie de sesión sin `Secure` ni `SameSite` | A.9.4.2 | Medio |
| 9 | Rate-limit de login por IP (no por cuenta); posible efecto colateral de disponibilidad | A.9.4.2 | Bajo / informativo |

(Escala de severidad y formato de hallazgo completo: ver `docs/complemento_auditoria.md` §3–4.)

---

## 5. Cómo reproducir estas pruebas

```powershell
docker compose up -d

$env:PW_SUPERADMIN='admin'
$env:PW_ADMIN='<ver credenciales_prueba.md>'
$env:PW_VENDEDOR='<ver credenciales_prueba.md>'
$env:PW_CONTADOR='<ver credenciales_prueba.md>'
$env:PW_BODEGA='<ver credenciales_prueba.md>'
$env:PW_RRHH='<ver credenciales_prueba.md>'

python scripts/verificar_permisos.py
python scripts/pruebas_tecnicas.py
```

Para la evidencia de tráfico sin cifrar con Wireshark (en vez del socket crudo usado aquí): capturar en la interfaz **"Adapter for loopback traffic capture"** con el filtro `tcp.port == 8069 && http.request.method == "POST"` mientras se repite un login desde el navegador (ver `README-setup.md` §6).
