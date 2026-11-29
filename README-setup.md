# Laboratorio de auditoría — Odoo 18 Community ("Calmira Distribuciones S.A.S.")

Entorno local que sirve como **sistema objetivo** para auditar el dominio **A.9 – Control de acceso** de ISO/IEC 27001:2013.

> Las contraseñas están en `credenciales_prueba.md` (no se suben a repositorios; ver `.gitignore`).

---

## 1. Qué hay desplegado (en términos simples)

- **Odoo** es un ERP: un programa web que agrupa en una sola aplicación las áreas de una empresa (ventas, contabilidad, inventario, empleados…). Cada área es un **módulo** ("app").
- **PostgreSQL** es la base de datos donde Odoo guarda todo (clientes, facturas, usuarios, contraseñas cifradas con hash…).
- **Docker** ejecuta cada programa dentro de un **contenedor**: una "caja" aislada con todo lo que necesita. **docker compose** levanta varios contenedores a la vez según lo descrito en `docker-compose.yml`.

```
Navegador ──HTTP (sin cifrar)──► 127.0.0.1:8069 (Windows) ──► contenedor "odoo" ──red interna Docker──► contenedor "db" (PostgreSQL)
```

| Componente | Imagen | Expuesto al host |
|---|---|---|
| Odoo Community | `odoo:18.0` | Sí: `127.0.0.1:8069` (TCP, HTTP) |
| PostgreSQL | `postgres:16` | **No** (solo accesible desde el contenedor de Odoo) |

Archivos del proyecto:

| Archivo | Para qué sirve |
|---|---|
| `docker-compose.yml` | Define los dos contenedores, el puerto y los volúmenes (datos persistentes) |
| `.env` | Contraseña de PostgreSQL (secreto, no versionar) |
| `config/odoo.conf` | Configuración de Odoo; contiene la contraseña maestra (secreto, no versionar) |
| `scripts/setup_usuarios.py` | Renombra la compañía, crea/actualiza los usuarios, sus permisos y sus fichas de empleado (`hr.employee`) |
| `scripts/verificar_permisos.py` | Genera por XML-RPC (sin modificar datos) la matriz de permisos lectura/escritura por usuario y modelo — evidencia reproducible para A.9.4 |
| `scripts/generar_qr.py` | Genera el código QR que apunta al catálogo digital |
| `scripts/endurecer.ps1` | Script de **remediación** (cambiar password de admin, ocultar el gestor de BD, restringir firewall, proxy HTTPS) — ejecutar solo **después** de cerrar las pruebas |
| `catalogo/index.html` | Catálogo digital estático de productos de Calmira (contexto de negocio, no forma parte del alcance de A.9) |
| `credenciales_prueba.md` | Contraseñas de todas las cuentas (secreto, no versionar) |

---

## 2. Levantar y apagar el entorno

Requisito: **Docker Desktop** abierto (icono de la ballena en la barra de tareas). Abrir PowerShell en esta carpeta.

**Si acabas de clonar el repositorio**, los secretos no vienen incluidos. Créalos a partir de las plantillas, edítalos con contraseñas propias y luego sigue los pasos de "Empezar de cero" (§8):

```powershell
Copy-Item .env.example .env
Copy-Item config\odoo.conf.example config\odoo.conf
```

Comandos del día a día:

```powershell
docker compose up -d        # levantar (en segundo plano)
docker compose ps           # ver estado de los contenedores
docker compose logs -f odoo # ver el log de Odoo en vivo (Ctrl+C para salir)
docker compose stop         # pausar sin borrar nada
docker compose down         # apagar y eliminar contenedores (LOS DATOS SE CONSERVAN en volúmenes)
```

> ⚠️ `docker compose down -v` borra también los volúmenes, es decir **toda la base de datos**. Solo usarlo para empezar de cero (ver §8).

---

## 3. Acceso desde el navegador

1. Ir a **http://localhost:8069**
2. Iniciar sesión con cualquiera de los usuarios del §4 (la base de datos `calmira` se selecciona sola).
3. Interfaz en español (Colombia); zona horaria America/Bogota.

---

## 4. Usuarios y permisos esperados

En Odoo, los permisos se asignan con **grupos**: cada grupo da acceso a modelos (tablas), menús y reglas de registro. Un usuario sin el grupo de un módulo no ve ese módulo en el menú.

| Login | Rol | Grupo(s) asignado(s) | Debería poder… | No debería poder… |
|---|---|---|---|---|
| `auditor.admin` | Administrador (caja blanca) | Mismos grupos que `admin`: Ajustes, y Administrador de Ventas, Contabilidad, Inventario y Empleados | Todo, incluida la gestión de usuarios y la configuración | — |
| `vendedor` | Vendedor | Ventas / Usuario: solo documentos propios | Ver/editar sus oportunidades (CRM) y sus pedidos de venta | Ver Contabilidad, Empleados, Ajustes |
| `contador` | Contador | Contabilidad / Facturación | Crear y gestionar facturas, pagos, clientes | Ver CRM, Empleados, Ajustes |
| `bodega` | Bodega/Inventario | Inventario / Usuario | Gestionar transferencias, recepciones, entregas, stock | Ver Contabilidad, CRM, Empleados, Ajustes |
| `rrhh` | RRHH | Empleados / Encargado: gestionar todos los empleados | Ver y editar fichas de empleados | Ver Ventas, Contabilidad, Inventario, Ajustes |
| `admin` | Superadministrador por defecto | Todos | Todo | — **(debilidad intencional, §5)** |

### Matriz verificada (permiso a nivel de modelo, consultada por XML-RPC)

`RW` = leer y escribir, `R` = solo lectura, `-` = sin acceso.

| Usuario | Pedidos venta | CRM | Facturas | Transferencias inventario | Empleados | Usuarios |
|---|---|---|---|---|---|---|
| admin / auditor.admin | RW | RW | RW | RW | RW | RW |
| vendedor | RW | RW | **R** | **RW** | - | R |
| contador | **RW** | - | RW | **RW** | - | R |
| bodega | **RW** | - | - | RW | - | R |
| rrhh | - | - | - | - | RW | R |

**Observación para el informe (en negrita arriba):** aunque los menús de otros módulos no se muestran, Odoo concede permisos **implícitos entre módulos** a nivel de modelo (p. ej. `bodega` puede escribir pedidos de venta porque el módulo `sale_stock` lo necesita para enlazar entregas con ventas; `contador` puede escribir pedidos de venta para poder facturarlos). Un usuario que llame directamente a la API (XML-RPC/JSON-RPC) podría acceder a esos datos sin pasar por el menú. Es comportamiento estándar de Odoo, pero relevante para el control **A.9.4.1 (Restricción del acceso a la información)** y el principio de mínimo privilegio. Además, en una BD con datos demo todos los usuarios internos reciben el grupo "Características técnicas".

---

## 5. Debilidad intencional (hallazgo esperado)

**Cuenta:** `admin` — **Contraseña:** `admin`

**Qué es:** cuando se crea una base de datos de Odoo desde la línea de comandos, Odoo crea automáticamente el superadministrador con usuario `admin` y contraseña `admin`. **No se cambió a propósito.**

**Por qué se dejó:**
- Es uno de los errores de configuración más comunes y reales: credenciales por defecto que nunca se cambian tras la instalación.
- Es fácilmente verificable por el equipo auditor (probar `admin/admin` en el login) y con evidencia clara.
- Da **control total** del sistema (usuarios, permisos, datos de todos los módulos), así que su impacto es crítico.
- Además, como el puerto es HTTP sin cifrar, al iniciar sesión la contraseña viaja **en texto claro** y puede verse con Wireshark.

**Controles ISO/IEC 27001:2013 que incumple:**
- **A.9.2.4** Gestión de la información secreta de autenticación de los usuarios (contraseña por defecto no cambiada).
- **A.9.2.3** Gestión de derechos de acceso privilegiados (cuenta privilegiada genérica, no nominativa).
- **A.9.4.3** Sistema de gestión de contraseñas (no se exige contraseña robusta).
- **A.9.4.2** Procedimiento de inicio de sesión seguro (combinado con HTTP sin TLS; ante fuerza bruta Odoo solo aplica una pausa de 60 s tras 10 intentos fallidos por IP, sin bloqueo de cuenta).

**Remediación (para el informe, NO aplicarla durante la auditoría):** cambiar la contraseña de `admin` por una robusta o desactivar la cuenta y usar cuentas nominativas (`auditor.admin`); activar 2FA (Ajustes → Usuarios → Autenticación de dos factores); servir Odoo detrás de un proxy con HTTPS.

### Otras debilidades presentes "de fábrica" (también documentables)

| Debilidad | Detalle |
|---|---|
| `demo/demo` y `portal/portal` | Los datos demo crean estas cuentas con contraseñas predecibles. `demo` (Marc Demo) tiene acceso de escritura a ventas, CRM, facturas e inventario. |
| HTTP sin cifrar | Puerto 8069 sin TLS: credenciales y cookie de sesión visibles en la red (a propósito para la prueba con Wireshark). |
| Gestor de BD accesible | `http://localhost:8069/web/database/manager` es accesible sin sesión. Está protegido por la contraseña maestra (robusta), pero exponerlo es una mala práctica (`list_db = False` lo ocultaría). |
| Permisos implícitos entre módulos | Ver §4. |

---

## 6. Puerto y protocolo expuesto

| | |
|---|---|
| Puerto | **8069/TCP** |
| Protocolo | **HTTP sin cifrar** (sin TLS) — intencional |
| Dirección en el host | **127.0.0.1** (solo loopback: únicamente este PC puede conectarse) |
| Proceso que escucha en Windows | `C:\Program Files\Docker\Docker\resources\com.docker.backend.exe` (Docker Desktop reenvía el puerto al contenedor) |
| PostgreSQL (5432) | No expuesto al host |

### Captura con Wireshark

Como el tráfico va a `127.0.0.1`, en Wireshark hay que capturar en la interfaz **"Adapter for loopback traffic capture"** (la instala Npcap, que viene con Wireshark; marcar la opción de loopback al instalar). Filtro útil:

```
tcp.port == 8069 && http.request.method == "POST"
```

Al iniciar sesión se verá la petición `POST /web/login` con `login=...&password=...` en texto claro.

### Exponer Odoo a la red local (opcional)

Si el equipo necesita conectarse desde **otro PC** (o probar el firewall con tráfico real entrante), cambiar en `docker-compose.yml`:

```yaml
      - "0.0.0.0:8069:8069"
```

y ejecutar `docker compose up -d`. ⚠️ Con eso, cualquiera en la misma red podría entrar con `admin/admin`. Hacerlo **solo en una red controlada** y volver a `127.0.0.1` al terminar.

---

## 7. Firewall de Windows (host) y el puerto 8069

El Firewall de Windows filtra conexiones **entrantes al host**. Lo que importa aquí no es el contenedor, sino el proceso de Windows que escucha el puerto: `com.docker.backend.exe`.

Ejecutar en **PowerShell** (los comandos de consulta no requieren administrador; los de modificación sí):

```powershell
# 1) ¿Quién escucha el 8069 y en qué dirección? (127.0.0.1 = solo local; 0.0.0.0 = toda la red)
Get-NetTCPConnection -LocalPort 8069 -State Listen |
  Select LocalAddress, LocalPort, OwningProcess, @{n='Programa';e={(Get-Process -Id $_.OwningProcess).Path}}

# 2) ¿Firewall activo y acción por defecto para entrantes en cada perfil?
Get-NetFirewallProfile | Select Name, Enabled, DefaultInboundAction

# 3) ¿Qué perfil tiene la red actual? (Public / Private / DomainAuthenticated)
Get-NetConnectionProfile | Select Name, InterfaceAlias, NetworkCategory

# 4) Reglas de entrada que mencionan Docker, con puertos, orígenes y programa
Get-NetFirewallRule -Direction Inbound | ? DisplayName -match 'docker' | % {
  $p = $_ | Get-NetFirewallPortFilter; $d = $_ | Get-NetFirewallAddressFilter; $a = $_ | Get-NetFirewallApplicationFilter
  [pscustomobject]@{ Regla=$_.DisplayName; Activa=$_.Enabled; Accion=$_.Action; Perfil=$_.Profile;
                     Proto=$p.Protocol; Puerto=$p.LocalPort; Origen=$d.RemoteAddress; Programa=$a.Program } }

# 5) Reglas de entrada específicas para el puerto 8069
Get-NetFirewallPortFilter -Protocol TCP | ? LocalPort -contains '8069' | Get-NetFirewallRule
```

Equivalente gráfico: `Win + R` → `wf.msc` → **Reglas de entrada** → buscar "Docker" o filtrar por puerto.

### Estado observado en este equipo (24/11/2026)

| Elemento | Valor |
|---|---|
| Firewall | Activo en perfiles Dominio, Privado y Público |
| Acción por defecto entrante | `NotConfigured` (equivale a **Bloquear**) |
| Red actual | Categoría **Pública** |
| Reglas para el puerto 8069 | Ninguna |
| Reglas Docker | 2 reglas **"Docker Desktop Backend"** (TCP y UDP): **Permitir**, perfil **Público**, **cualquier puerto**, **cualquier origen**, programa `com.docker.backend.exe` |

**Interpretación para el informe:** hoy Odoo no es alcanzable desde la red porque escucha solo en `127.0.0.1`. Pero las reglas de Docker (de tipo "Query User", creadas al pulsar "Permitir" en la ventana emergente de Windows al instalar Docker) permiten **todo** el tráfico entrante a ese proceso en redes **públicas**. Si alguien cambiara el puerto a `0.0.0.0`, Odoo (con `admin/admin`) quedaría accesible desde cualquier equipo de la red Wi-Fi pública **sin que el firewall lo impida**. Esto es relevante para **A.9.1.2 (Acceso a redes y servicios de red)** y A.13.1 (seguridad de red).

**Restricción recomendada (ejemplo, ejecutar como Administrador solo si el equipo lo decide):**

```powershell
# Permitir el 8069 solo desde la subred del laboratorio y solo en perfil Privado
New-NetFirewallRule -DisplayName "Odoo LAB 8069 (solo LAN lab)" -Direction Inbound -Protocol TCP `
  -LocalPort 8069 -RemoteAddress 192.168.1.0/24 -Profile Private -Action Allow
# Desactivar las reglas amplias de Docker en perfil Público
Get-NetFirewallRule -DisplayName "Docker Desktop Backend" | Disable-NetFirewallRule
```

(Las reglas de "Bloquear" tienen prioridad sobre las de "Permitir" en Windows; ajustar la subred a la real.)

---

## 8. Mantenimiento

### Recrear usuarios / volver a aplicar permisos

```powershell
docker compose run --rm -T `
  -e PW_ADMIN='...' -e PW_VENDEDOR='...' -e PW_CONTADOR='...' -e PW_BODEGA='...' -e PW_RRHH='...' `
  odoo sh -c 'odoo shell -d calmira --no-http --db_host=$HOST --db_user=$USER --db_password=$PASSWORD < /mnt/scripts/setup_usuarios.py'
```

(Las contraseñas están en `credenciales_prueba.md`. El script es idempotente: si el usuario existe, lo actualiza.)

### Empezar de cero

```powershell
docker compose down -v                       # borra contenedores y datos
docker compose up -d db
docker compose run --rm odoo odoo -d calmira -i base,crm,sale_management,account,stock,hr --load-language=es_CO --stop-after-init
# luego el comando de "Recrear usuarios" y finalmente:
docker compose up -d
```

---

## 9. Evidencia técnica: matriz de permisos por XML-RPC

`scripts/verificar_permisos.py` consulta, para cada usuario, si Odoo permite **leer**
o **escribir** en los modelos clave (`sale.order`, `crm.lead`, `account.move`,
`stock.picking`, `hr.employee`, `res.users`) usando `check_access_rights` — una
llamada de solo consulta, no ejecuta la operación ni modifica datos. Sirve como
evidencia reproducible para el control A.9.4 (y para regenerar la tabla del §4 si
cambian los permisos).

```powershell
$env:PW_SUPERADMIN='admin'
$env:PW_ADMIN='<ver credenciales_prueba.md>'
$env:PW_VENDEDOR='<ver credenciales_prueba.md>'
$env:PW_CONTADOR='<ver credenciales_prueba.md>'
$env:PW_BODEGA='<ver credenciales_prueba.md>'
$env:PW_RRHH='<ver credenciales_prueba.md>'
python scripts/verificar_permisos.py
```

Imprime una tabla en Markdown lista para pegar en el informe.

---

## 10. Catálogo digital con QR

`catalogo/index.html` es un catálogo estático (sin dependencias de Odoo) con los
productos de Calmira Distribuciones. Es solo contexto de negocio: **no forma parte
del alcance de A.9**, salvo que se decida publicarlo con el módulo Website de Odoo,
en cuyo caso abriría una superficie pública nueva que habría que incluir en el
alcance.

```powershell
# 1) Servir el catálogo localmente
cd catalogo
python -m http.server 8080

# 2) En otra terminal, generar el QR (usar la IP de la red local, no "localhost",
#    para que se pueda escanear desde un celular; ver "ipconfig")
python scripts/generar_qr.py http://192.168.1.50:8080
```

El QR se guarda en `catalogo/qr_catalogo.png`.

---

## 11. Remediación (solo después de cerrar las pruebas)

`scripts/endurecer.ps1` agrupa las remediaciones de los hallazgos esperados, para
la comparación "antes/después" en la sustentación. **No ejecutar durante la fase
de pruebas**: aplicarlas invalida los hallazgos (admin/admin, HTTP sin cifrar,
gestor de BD expuesto, firewall permisivo).

```powershell
.\scripts\endurecer.ps1                   # sin parámetros: muestra las opciones
.\scripts\endurecer.ps1 -BloquearGestorBD
.\scripts\endurecer.ps1 -GenerarProxyHttps
.\scripts\endurecer.ps1 -RestringirFirewall   # requiere PowerShell como Administrador
.\scripts\endurecer.ps1 -CambiarPasswordAdmin # imprime el paso manual (se hace desde la UI)
```

La creación por línea de comandos carga datos demo (comportamiento por defecto de Odoo 18) y deja `admin/admin`.
