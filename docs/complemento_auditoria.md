# Complemento al informe de auditoría — Dominio A.9 (Control de acceso)
### Laboratorio Odoo 18 + PostgreSQL — "Calmira Distribuciones S.A.S."

> Este documento complementa, sin duplicar, el contenido ya existente en `README-setup.md` (detalle técnico del laboratorio) y en el PDF de la auditoría (planteamiento del problema, objetivos y alcance). Está pensado para copiarse/adaptarse directamente en el cuerpo del informe final. Las contraseñas y secretos reales del laboratorio **no se repiten aquí**; están únicamente en `credenciales_prueba.md` (fuera del control de versiones).

---

## Índice

1. [Marco de referencia — Dominio A.9 completo](#1-marco-de-referencia--dominio-a9-completo)
2. [Metodología y programa de auditoría](#2-metodología-y-programa-de-auditoría)
3. [Escala de calificación de hallazgos](#3-escala-de-calificación-de-hallazgos)
4. [Plantilla de hallazgo](#4-plantilla-de-hallazgo)
5. [Checklist detallado por control A.9](#5-checklist-detallado-por-control-a9)
6. [Borrador de política de control de acceso de Calmira Distribuciones S.A.S.](#6-borrador-de-política-de-control-de-acceso-de-calmira-distribuciones-sas)
7. [Matriz de roles y permisos esperados vs. reales](#7-matriz-de-roles-y-permisos-esperados-vs-reales)
8. [Limitaciones y exclusiones de la auditoría](#8-limitaciones-y-exclusiones-de-la-auditoría)
9. [Carta/acta de autorización de pruebas](#9-cartaacta-de-autorización-de-pruebas)
10. [Bibliografía ampliada (APA)](#10-bibliografía-ampliada-apa)

---

## 1. Marco de referencia — Dominio A.9 completo

### 1.1 Los 14 controles de A.9 (NTC-ISO-IEC 27001:2013, Anexo A)

| Control | Nombre oficial (Anexo A, NTC-ISO-IEC 27001:2013) | ¿Aplica al laboratorio Odoo? | Por qué |
|---|---|---|---|
| **A.9.1.1** | Política de control de acceso | Sí | El laboratorio no tenía una política documentada contra la cual comparar la configuración; se redacta un borrador en la §6 de este documento para poder auditar A.9.1.1 con un criterio real. |
| **A.9.1.2** | Acceso a redes y servicios de red | Sí | Odoo escucha en `127.0.0.1:8069`; el firewall de Windows y las reglas de Docker Desktop determinan si ese acceso podría ampliarse a la red (ver README-setup.md §7). |
| **A.9.2.1** | Registro y cancelación del registro de usuarios | Sí | Existe un proceso real de alta de usuarios (`scripts/setup_usuarios.py`), pero no hay un procedimiento formal de baja; se evalúa si hay evidencia de registro/cancelación. |
| **A.9.2.2** | Suministro de acceso de usuarios | Sí | Evalúa si la asignación de grupos en Odoo (roles: vendedor, contador, bodega, rrhh, auditor.admin) sigue un procedimiento formal de autorización antes de otorgar acceso. |
| **A.9.2.3** | Gestión de derechos de acceso privilegiados | Sí | La cuenta `admin/admin` es una cuenta privilegiada genérica no nominativa — hallazgo central del laboratorio. |
| **A.9.2.4** | Gestión de la información secreta de autenticación de usuarios | Sí | Contraseña por defecto no cambiada (`admin/admin`); contraseñas demo predecibles (`demo/demo`, `portal/portal`). |
| **A.9.2.5** | Revisión de los derechos de acceso de usuarios | Sí | No hay evidencia de revisión periódica; se prueba contra cuentas inactivas/demo que conservan acceso de escritura. |
| **A.9.2.6** | Retiro o ajuste de los derechos de acceso | Sí | Se prueba desactivando un usuario con sesión abierta para verificar si la sesión sigue activa tras el retiro. |
| **A.9.3.1** | Uso de información secreta de autenticación | Sí | Se evalúa si los usuarios reales del laboratorio comparten o reutilizan credenciales, y el manejo de `credenciales_prueba.md` como repositorio de secretos. |
| **A.9.4.1** | Restricción de acceso a la información | Sí | Matriz de permisos por XML-RPC (`scripts/verificar_permisos.py`) muestra accesos implícitos entre módulos (p. ej. `bodega` y `contador` sobre `sale.order`). |
| **A.9.4.2** | Procedimientos de ingreso seguro (log-on) | Sí | Login por HTTP sin cifrar; política de bloqueo de Odoo (pausa de 60 s tras 10 intentos fallidos por IP, sin bloqueo de cuenta). |
| **A.9.4.3** | Sistema de gestión de contraseñas | Sí | Odoo no exige por defecto una política de complejidad de contraseñas robusta para cuentas internas. |
| **A.9.4.4** | Uso de programas utilitarios privilegiados | Sí | Modo desarrollador (`?debug=1`), grupo "Características técnicas" (visible en datos demo) y el gestor de bases de datos `/web/database/manager`. |
| **A.9.4.5** | Control de acceso a códigos fuente de programas | Sí | Aplica al propio repositorio del proyecto (quién tiene acceso, que los secretos no estén versionados) y, de forma referencial, al código fuente de Odoo/los módulos personalizados. |

**Nota:** los 14 controles de A.9 aplican en algún grado al laboratorio; ninguno se descarta como "no aplica", aunque la profundidad de la prueba varía (algunos se prueban con evidencia técnica directa — caja blanca/gris — y otros con evidencia documental/organizacional, dado que es un laboratorio y no una empresa real con RR.HH., contratos y procesos de TI completos).

### 1.2 Equivalencia con ISO/IEC 27002:2022

La revisión 2022 de ISO/IEC 27002 reorganizó los 114 controles del Anexo A de 2013 en 93 controles agrupados en 4 temas (organizacionales, de personas, físicos y tecnológicos), eliminando la numeración "A.9". La tabla siguiente mapea los controles de A.9 usados en este laboratorio a su control equivalente en 27002:2022:

| Control 27001:2013 | Control equivalente 27002:2022 | Nombre en 27002:2022 |
|---|---|---|
| A.9.1.1 | 5.15 | Control de acceso |
| A.9.1.2 | 5.15 / 8.20 | Control de acceso / Seguridad de redes |
| A.9.2.1 | 5.16 | Gestión de identidades |
| A.9.2.2 | 5.18 | Derechos de acceso |
| A.9.2.3 | 8.2 | Derechos de acceso privilegiados |
| A.9.2.4 | 5.17 | Información de autenticación |
| A.9.2.5 | 5.18 | Derechos de acceso |
| A.9.2.6 | 5.18 | Derechos de acceso |
| A.9.3.1 | 5.17 | Información de autenticación |
| A.9.4.1 | 8.3 | Restricción de acceso a la información |
| A.9.4.2 | 8.5 | Autenticación segura |
| A.9.4.3 | 5.17 | Información de autenticación |
| A.9.4.4 | 8.18 | Uso de programas utilitarios privilegiados |
| A.9.4.5 | 8.4 | Acceso al código fuente |

**Nota sobre la versión usada:** el curso y el trabajo de auditoría se basan formalmente en **NTC-ISO-IEC 27001:2013** (y su Anexo A, vigente como referencia normativa colombiana/académica para este ejercicio). Se referencia adicionalmente **ISO/IEC 27002:2022** porque es la guía de controles vigente y más detallada a la fecha; citarla demuestra actualización del equipo auditor y facilita proyectar las recomendaciones hacia el esquema de controles que las organizaciones certificadas en 27001:2022 ya están adoptando. Esto no sustituye el Anexo A de 2013 como marco de calificación del trabajo, solo lo complementa.

---

## 2. Metodología y programa de auditoría

### 2.1 Fases

1. **Planeación:** definición de alcance (A.9.1–A.9.4), objetivos, criterios (política de control de acceso, Anexo A), programa de auditoría y carta de autorización.
2. **Ejecución:** pruebas de caja blanca, gris y negra sobre el laboratorio, recolección de evidencia (capturas, salidas de scripts, capturas de Wireshark).
3. **Informe:** consolidación de hallazgos con la plantilla estándar, calificación de severidad, redacción de conclusiones y recomendaciones.
4. **Seguimiento:** aplicación de `scripts/endurecer.ps1` como prueba "antes/después" y verificación de cierre de hallazgos (fuera de la ventana de pruebas, para no invalidar la evidencia original).

### 2.2 Programa de auditoría (actividades, responsable, entregable)

| Fase | Actividad | Responsable | Entregable |
|---|---|---|---|
| Planeación | Definir alcance, objetivos y criterios (política A.9.1.1) | Líder de auditoría | Plan de auditoría + política de control de acceso (§6) |
| Planeación | Redactar y firmar carta de autorización de pruebas | Líder de auditoría / "Gerente" Calmira | Carta de autorización (§9) |
| Planeación | Preparar entorno: `docker compose up -d`, verificar usuarios con `credenciales_prueba.md` | Auditor técnico | Checklist de entorno listo |
| Ejecución (caja blanca) | Revisar configuración de usuarios/grupos en Odoo (Ajustes -> Usuarios y compañías) | Auditor con cuenta `auditor.admin` | Evidencia de configuración (capturas) |
| Ejecución (caja blanca) | Ejecutar `scripts/verificar_permisos.py` para obtener la matriz de permisos por XML-RPC | Auditor técnico | Tabla de permisos (markdown) |
| Ejecución (caja gris) | Iniciar sesión con cada rol (`vendedor`, `contador`, `bodega`, `rrhh`) y verificar menús visibles vs. matriz esperada | Auditor funcional | Capturas de pantalla por rol |
| Ejecución (caja gris) | Revisar modo desarrollador, grupo "Características técnicas" y `/web/database/manager` | Auditor técnico | Evidencia A.9.4.4 |
| Ejecución (caja negra) | Intentar login con `admin/admin`, `demo/demo`, `portal/portal` sin credenciales previas | Auditor técnico | Evidencia A.9.2.3 / A.9.2.4 |
| Ejecución (caja negra) | Capturar tráfico con **Wireshark** (filtro `tcp.port == 8069`, interfaz de loopback) durante un login | Auditor técnico | Captura `.pcapng` con `POST /web/login` en claro |
| Ejecución (caja negra) | Verificar exposición de red con **PowerShell** (`Get-NetTCPConnection`, `Get-NetFirewallRule`, `Get-NetFirewallProfile`) | Auditor técnico | Salida de comandos (evidencia A.9.1.2) |
| Ejecución | Revisar acceso al repositorio Git y que no haya secretos versionados (`git log`, `.gitignore`) | Auditor técnico | Evidencia A.9.4.5 |
| Informe | Consolidar hallazgos con la plantilla (§4) y calificar severidad (§3) | Líder de auditoría | Informe de hallazgos |
| Informe | Redactar conclusiones, recomendaciones y matriz de roles vs. reales (§7) | Equipo completo | Informe final |
| Seguimiento | Ejecutar `scripts/endurecer.ps1` (fuera de la ventana de pruebas) y repetir evidencia relevante | Auditor técnico | Evidencia "antes/después" |

### 2.3 Herramientas utilizadas

| Herramienta | Uso en esta auditoría |
|---|---|
| **Odoo (interfaz web)** | Pruebas de caja blanca (como `auditor.admin`) y caja gris (como cada rol), revisión de Ajustes -> Usuarios y compañías, grupos, modo desarrollador. |
| **Navegador web** | Acceso a `http://localhost:8069`, inspección de peticiones (DevTools) si se requiere evidencia adicional. |
| **Wireshark** | Captura de tráfico en loopback con filtro `tcp.port == 8069` (y opcionalmente `&& http.request.method == "POST"`) para evidenciar credenciales en texto claro. |
| **PowerShell** | `Get-NetTCPConnection`, `Get-NetFirewallRule`, `Get-NetFirewallProfile`, `Get-NetConnectionProfile` para evaluar exposición de red y reglas del firewall de Windows (A.9.1.2). |
| **`scripts/verificar_permisos.py`** | Evidencia técnica reproducible por XML-RPC de los permisos reales por modelo y usuario, independiente de lo que muestre el menú (A.9.4.1). |
| **`scripts/endurecer.ps1`** | Remediación posterior (cambio de contraseña de `admin`, ocultar gestor de BD, restringir firewall, proxy HTTPS) — **solo después** de cerrar la fase de pruebas. |
| **Git / control de versiones** | Revisión de historial de commits y `.gitignore` para A.9.4.5 (acceso al código fuente, secretos no versionados). |

---

## 3. Escala de calificación de hallazgos

### 3.1 Escala de cumplimiento

| Nivel | Descripción |
|---|---|
| **Cumple** | El control está implementado, documentado y operando de forma efectiva; no se encontró excepción material. |
| **Cumple parcialmente** | El control existe pero tiene debilidades de diseño, documentación o ejecución (p. ej. existe pero no se revisa periódicamente). |
| **No cumple** | El control no está implementado o es inefectivo; se encontró evidencia directa de incumplimiento. |
| **No aplica** | El control no es relevante para el alcance o la naturaleza del sistema auditado (debe justificarse explícitamente). |

### 3.2 Matriz de severidad (probabilidad × impacto)

| Probabilidad \ Impacto | Baja | Media | Alta |
|---|---|---|---|
| **Baja** | Bajo | Bajo | Medio |
| **Media** | Bajo | Medio | Alto |
| **Alta** | Medio | Alto | **Crítico** |

**Guía de referencia:**
- **Probabilidad:** Baja = requiere acceso privilegiado o condiciones poco comunes; Media = requiere acceso a la red local o conocimiento previo; Alta = explotable sin credenciales ni conocimiento previo (p. ej. credenciales por defecto conocidas públicamente).
- **Impacto:** Bajo = afecta un registro o función menor; Media = afecta un módulo o rol; Alta = compromiso total de confidencialidad/integridad/disponibilidad del sistema (p. ej. control total vía `admin/admin`).

---

## 4. Plantilla de hallazgo

```
ID del hallazgo:
Control(es) relacionado(s) (A.9.x.x):
Modalidad de prueba: Caja blanca / Caja gris / Caja negra

Condición:     (qué se observó)
Criterio:      (qué debería ocurrir según la norma / la política de control de acceso)
Causa:         (por qué ocurre)
Efecto:        (consecuencia o riesgo)
Recomendación: (acción correctiva propuesta)
Evidencia:     (captura, log, archivo, salida de comando — referenciar nombre de archivo)
Severidad:     (Crítico / Alto / Medio / Bajo, según matriz §3.2)
Estado de cumplimiento: (Cumple / Cumple parcialmente / No cumple / No aplica)
```

### Ejemplo 1 — Cuenta administrativa con credenciales por defecto

- **ID:** H-01
- **Control(es):** A.9.2.3, A.9.2.4
- **Modalidad:** Caja negra
- **Condición:** El usuario `admin` del sistema Odoo de Calmira Distribuciones S.A.S. permite el ingreso con la contraseña por defecto `admin`, otorgando control total sobre usuarios, configuración y datos de todos los módulos.
- **Criterio:** Según A.9.2.4 (Gestión de la información secreta de autenticación de los usuarios) y A.9.2.3 (Gestión de derechos de acceso privilegiados), las cuentas privilegiadas deben ser nominativas y las contraseñas por defecto deben cambiarse antes de la puesta en producción.
- **Causa:** Falta de un procedimiento de endurecimiento (*hardening*) posterior a la instalación; la contraseña por defecto que Odoo asigna automáticamente al crear la base de datos nunca fue modificada.
- **Efecto:** Cualquier persona que conozca o adivine la combinación `admin/admin` obtiene control total del ERP, incluida la posibilidad de crear/eliminar usuarios, modificar permisos y acceder a toda la información financiera, comercial y de empleados.
- **Recomendación:** Cambiar inmediatamente la contraseña de `admin` por una robusta (>= 12 caracteres, con complejidad) o archivar la cuenta y operar únicamente con cuentas nominativas (`auditor.admin`); activar autenticación de dos factores. Procedimiento documentado en `scripts/endurecer.ps1` (parámetro `-CambiarPasswordAdmin`).
- **Evidencia:** Captura de pantalla del login exitoso con `admin/admin`; captura de Wireshark mostrando `POST /web/login` con la contraseña en texto claro.
- **Severidad:** Crítico (probabilidad Alta × impacto Alta).
- **Estado de cumplimiento:** No cumple.

### Ejemplo 2 — Permisos implícitos entre módulos (bodega / contador sobre pedidos de venta)

- **ID:** H-02
- **Control(es):** A.9.4.1
- **Modalidad:** Caja blanca (verificación técnica vía `scripts/verificar_permisos.py`)
- **Condición:** Aunque el menú de "Ventas" no se muestra a los usuarios `bodega` y `contador`, la matriz de permisos obtenida por XML-RPC muestra que ambos tienen acceso de **escritura (RW)** al modelo `sale.order` (pedidos de venta), porque los módulos `stock` (bodega) y `account` (contador) necesitan enlazar entregas y facturas con el pedido de venta.
- **Criterio:** A.9.4.1 (Restricción de acceso a la información) exige que el acceso a la información y a las funciones de las aplicaciones se restrinja de acuerdo con la política de control de acceso y el principio de mínimo privilegio — a nivel de dato, no solo de menú visible.
- **Causa:** Comportamiento estándar de la arquitectura de permisos de Odoo (`ir.model.access`), que concede acceso a nivel de modelo para que los módulos interrelacionados funcionen, sin que el ocultamiento del menú implique una restricción real a la API (XML-RPC/JSON-RPC).
- **Efecto:** Un usuario de bodega o contabilidad que use directamente la API (en lugar del menú) podría leer o modificar pedidos de venta fuera del alcance funcional de su rol, sin que la interfaz lo evidencie ni lo impida.
- **Recomendación:** Evaluar reglas de registro (`ir.rule`) adicionales que limiten los campos o registros de `sale.order` accesibles a `bodega` y `contador` a lo estrictamente necesario para su función (p. ej. solo lectura de campos relacionados con la entrega o la factura), y documentar este comportamiento como riesgo aceptado si no se restringe.
- **Evidencia:** Salida de `scripts/verificar_permisos.py` (tabla markdown con columnas en negrita para `bodega`/`contador` sobre "Pedidos venta").
- **Severidad:** Medio (probabilidad Media × impacto Media — requiere conocimiento técnico de la API y el impacto se limita a un módulo).
- **Estado de cumplimiento:** Cumple parcialmente.

---

## 5. Checklist detallado por control A.9

> Modalidad: **B** = caja blanca, **G** = caja gris, **N** = caja negra. Las columnas "Resultado obtenido" y "Evidencia" se dejan en blanco para que el equipo las complete durante la ejecución.

### A.9.1 — Requisitos del negocio para el control de acceso

| # | Pregunta de la prueba | Modalidad | Resultado esperado | Cómo verificarlo | Resultado obtenido | Evidencia |
|---|---|---|---|---|---|---|
| A.9.1.1 | ¿Existe una política de control de acceso documentada y es coherente con los roles configurados en Odoo? | B | La política (§6 de este documento) existe y los grupos asignados en Odoo reflejan el principio de mínimo privilegio que ella define. | Comparar la matriz de roles de README-setup.md §4 contra la política §6 de este documento. | | |
| A.9.1.2 | ¿Odoo es alcanzable solo desde el host local o también desde la red? | N | Solo `127.0.0.1:8069`; sin reglas de firewall que amplíen el acceso a redes públicas. | `Get-NetTCPConnection -LocalPort 8069 -State Listen`; `Get-NetFirewallRule -Direction Inbound \| ? DisplayName -match 'docker'`; `Get-NetFirewallProfile`. | | |

### A.9.2 — Gestión de acceso de usuarios

| # | Pregunta de la prueba | Modalidad | Resultado esperado | Cómo verificarlo | Resultado obtenido | Evidencia |
|---|---|---|---|---|---|---|
| A.9.2.1 | ¿El alta de un usuario queda registrada y sigue un procedimiento repetible? | B | El alta se realiza mediante `scripts/setup_usuarios.py` (idempotente) y queda registrada en el log de ejecución (`print` de confirmación) y en el historial de Git del script. | Revisar `scripts/setup_usuarios.py` y la salida de su ejecución (`docker compose run ... odoo shell`); confirmar que no hay altas manuales sin rastro. | | |
| A.9.2.2 | ¿El suministro de acceso (grupos asignados) corresponde a una autorización formal por rol? | B | Cada usuario recibe únicamente el/los grupo(s) definido(s) para su cargo (p. ej. `vendedor` -> `sales_team.group_sale_salesman`), no accesos ad hoc. | Ajustes -> Usuarios y compañías -> Usuarios -> revisar pestaña "Derechos de acceso" de cada usuario; comparar contra la tabla de README-setup.md §4. | | |
| A.9.2.3 | ¿Las cuentas con privilegios administrativos son nominativas? | N | Debería existir solo `auditor.admin` como cuenta administrativa nominativa; `admin` genérico no debería estar activo o debería tener contraseña robusta. | Intentar login con `admin/admin`; revisar en Ajustes -> Usuarios si `admin` está activo y qué grupos tiene. | | |
| A.9.2.4 | ¿Las contraseñas por defecto fueron cambiadas? | N | Ninguna cuenta (`admin`, `demo`, `portal`) debería aceptar su contraseña por defecto. | Intentar login con `admin/admin`, `demo/demo`, `portal/portal`. | | |
| A.9.2.5 | ¿Se revisan periódicamente los derechos de acceso, incluidas cuentas inactivas o demo? | G | Las cuentas `demo` y `portal` (creadas automáticamente por los datos demo) deberían estar desactivadas o con acceso restringido si no se usan. | Ajustes -> Usuarios -> filtrar por "Archivado"/activo; revisar si `demo` conserva acceso de escritura a ventas/CRM/facturas/inventario (ver README-setup.md §5, tabla de debilidades). | | |
| A.9.2.6 | Al retirar/desactivar un usuario, ¿su sesión activa se invalida de inmediato? | G | Al desactivar (archivar) un usuario con sesión iniciada en otro navegador/pestaña, la siguiente acción de esa sesión debería requerir reautenticación. | 1) Iniciar sesión como `vendedor` en una pestaña. 2) Desde `auditor.admin`, archivar al usuario `vendedor`. 3) Volver a la pestaña de `vendedor` y navegar/refrescar para ver si la sesión sigue activa. | | |

### A.9.3 — Responsabilidades de los usuarios

| # | Pregunta de la prueba | Modalidad | Resultado esperado | Cómo verificarlo | Resultado obtenido | Evidencia |
|---|---|---|---|---|---|---|
| A.9.3.1 | ¿Los usuarios reales del laboratorio usan credenciales individuales y no las comparten/reutilizan? | G | Cada rol tiene credenciales distintas (ver `credenciales_prueba.md`, documento confidencial fuera del repositorio); no hay contraseñas compartidas entre roles. | Revisar que `credenciales_prueba.md` esté en `.gitignore` y que cada usuario tenga una contraseña distinta; confirmar que ningún miembro del equipo auditor reutilizó una contraseña personal real al crear el laboratorio. | | |

### A.9.4 — Control de acceso a sistemas y aplicaciones

| # | Pregunta de la prueba | Modalidad | Resultado esperado | Cómo verificarlo | Resultado obtenido | Evidencia |
|---|---|---|---|---|---|---|
| A.9.4.1 | ¿El acceso a la información (a nivel de modelo/dato) coincide con lo que el menú muestra, o hay accesos implícitos? | B | Se documentan los accesos implícitos entre módulos relacionados (bodega/contador sobre `sale.order`) como riesgo conocido, no como sorpresa. | Ejecutar `scripts/verificar_permisos.py` con las variables de entorno de cada usuario; comparar la tabla resultante contra la matriz "esperada" de README-setup.md §4. | | |
| A.9.4.2 | ¿El procedimiento de inicio de sesión es seguro (cifrado, límite de intentos)? | N | Debería usar HTTPS y bloquear la cuenta tras varios intentos fallidos; en el laboratorio se documenta que **no** cumple (HTTP sin TLS, solo pausa de 60 s por IP sin bloqueo de cuenta). | Capturar el login con Wireshark (`tcp.port == 8069`) y confirmar la ausencia de TLS; probar 10+ logins fallidos seguidos y observar el comportamiento de bloqueo. | | |
| A.9.4.3 | ¿Existe una política de complejidad de contraseñas aplicada técnicamente? | G | Odoo debería rechazar contraseñas débiles para cuentas internas (longitud mínima, complejidad). | Intentar cambiar la contraseña de un usuario de prueba a un valor trivial (p. ej. `1234`) desde Ajustes -> Usuarios y observar si el sistema lo permite. | | |
| A.9.4.4 | ¿El acceso a programas/utilidades privilegiadas está restringido? | G | El modo desarrollador y el gestor de bases de datos deberían estar deshabilitados o protegidos en un entorno productivo; el grupo "Características técnicas" no debería estar expuesto a usuarios sin necesidad. | Activar el modo desarrollador con `?debug=1` en la URL; revisar en Ajustes -> Usuarios si algún rol no administrativo tiene el grupo "Características técnicas" (común en bases demo); acceder a `http://localhost:8069/web/database/manager` y verificar si requiere la contraseña maestra. | | |
| A.9.4.5 | ¿El acceso al código fuente del proyecto está controlado y libre de secretos versionados? | B | Solo el equipo auditor tiene acceso al repositorio; `.env`, `config/odoo.conf` y `credenciales_prueba.md` no deben aparecer en el historial de Git. | Revisar `.gitignore` (ya excluye `.env`, `config/odoo.conf`, `credenciales_prueba.md`); ejecutar `git log --all --full-history -- .env config/odoo.conf credenciales_prueba.md` para confirmar que nunca se versionaron; revisar quién tiene acceso al repositorio (colaboradores). | | |

---

## 6. Borrador de política de control de acceso de Calmira Distribuciones S.A.S.

> **Nota:** este borrador se redacta como el **criterio** contra el cual se evalúa el control A.9.1.1 y, por extensión, el resto del dominio A.9. Sin una política de referencia, no hay "deber ser" contra el cual comparar lo configurado en Odoo.

### Política de Control de Acceso — Calmira Distribuciones S.A.S.

**1. Objetivo**
Establecer los lineamientos para otorgar, modificar, revisar y revocar el acceso a los sistemas de información de Calmira Distribuciones S.A.S. (en particular el ERP Odoo), garantizando que cada usuario tenga únicamente los privilegios necesarios para cumplir sus funciones (principio de mínimo privilegio).

**2. Alcance**
Aplica a todos los usuarios internos (empleados), cuentas de servicio y cuentas administrativas del sistema ERP de Calmira Distribuciones S.A.S., así como a la infraestructura que lo soporta (servidor de aplicación, base de datos, red local).

**3. Roles y responsabilidades**

| Rol organizacional | Responsabilidad en el control de acceso |
|---|---|
| Gerencia / Dirección | Aprobar la política y asignar al responsable de administración de accesos. |
| Administrador de sistemas (`auditor.admin`) | Crear, modificar y desactivar cuentas; asignar grupos según el cargo autorizado; custodiar la cuenta `admin` genérica (o desactivarla). |
| Jefes de área (Ventas, Contabilidad, Inventario, RR.HH.) | Solicitar y autorizar el acceso de su personal; notificar bajas o cambios de cargo. |
| Cada usuario | Proteger sus credenciales, no compartirlas, reportar accesos indebidos. |

**4. Principio de mínimo privilegio**
Todo usuario recibe por defecto el grupo base "Usuario interno" más únicamente el/los grupo(s) funcional(es) correspondientes a su cargo:

- Ventas -> `sales_team.group_sale_salesman` (acceso a sus propias oportunidades y pedidos).
- Contabilidad -> `account.group_account_invoice` (facturación y clientes).
- Inventario/Bodega -> `stock.group_stock_user` (transferencias, recepciones, entregas).
- RR.HH. -> `hr.group_hr_user` (gestión de empleados).
- Administración de sistemas -> acceso total, reservado a cuentas nominativas y plenamente justificadas (nunca a cuentas genéricas como `admin`).

Ningún usuario debe recibir el grupo "Administrador" o "Ajustes" salvo aprobación expresa de la Gerencia.

**5. Gestión del ciclo de vida de cuentas**

- **Alta:** toda cuenta nueva se crea a solicitud escrita del jefe de área correspondiente, con el cargo y departamento asociados (ver `scripts/setup_usuarios.py` como mecanismo técnico de alta estandarizada). La cuenta recibe un nombre de usuario nominativo (nunca genérico) y una contraseña temporal que debe cambiarse en el primer ingreso.
- **Modificación:** un cambio de cargo o área implica revisar y ajustar los grupos asignados; el administrador de sistemas documenta el cambio y su autorización.
- **Baja:** al finalizar la relación laboral o contractual, la cuenta se desactiva (archiva) el mismo día hábil; no se elimina de inmediato para conservar trazabilidad histórica, pero pierde toda capacidad de inicio de sesión. Debe verificarse que cualquier sesión activa de la cuenta quede invalidada.

**6. Política de contraseñas**

- Longitud mínima de 12 caracteres, combinando mayúsculas, minúsculas, números y símbolos.
- Prohibido el uso de contraseñas por defecto del fabricante (`admin`, `demo`, `portal` o similares) en cualquier entorno distinto al laboratorio de pruebas.
- Cambio obligatorio de contraseña en el primer ingreso y ante cualquier sospecha de compromiso.
- Se recomienda habilitar autenticación de dos factores (2FA) para toda cuenta con privilegios administrativos.
- Las contraseñas no se comparten entre usuarios ni se almacenan en texto claro fuera de un gestor de contraseñas o bóveda de secretos.

**7. Revisión periódica de accesos**
El administrador de sistemas, junto con cada jefe de área, revisará trimestralmente:
- Que los grupos asignados correspondan al cargo vigente de cada usuario.
- Que no existan cuentas activas de personal desvinculado.
- Que las cuentas demo/portal (si existen por datos de prueba) estén desactivadas o restringidas.
Esta revisión se documenta y se conserva como evidencia de cumplimiento de A.9.2.5.

**8. Cuentas privilegiadas**
Las cuentas con privilegios administrativos (equivalentes al grupo "Ajustes"/Administrador en Odoo) deben ser:
- Nominativas (no genéricas): en el laboratorio, `auditor.admin` en lugar de usar `admin` para el trabajo diario.
- Limitadas al número mínimo de personas necesario.
- Sujetas a registro de sus acciones administrativas (log de auditoría de Odoo, menú Ajustes -> Técnico -> Registros).
- La cuenta `admin` creada automáticamente por el sistema debe desactivarse o recibir una contraseña robusta inmediatamente después de la instalación, y no debe usarse para operación diaria.

**9. Vigencia y revisión**
Esta política debe revisarse al menos una vez al año o ante cambios significativos en la estructura organizacional o en el sistema ERP.

---

## 7. Matriz de roles y permisos esperados vs. reales

> La matriz de permisos reales a nivel de modelo (obtenida por XML-RPC con `scripts/verificar_permisos.py`) ya está documentada completa en `README-setup.md`, sección 4 ("Matriz verificada"). Esta tabla la resume a nivel de **brecha** (esperado según la política §6 vs. observado), sin repetirla íntegramente.

| Cargo | Módulos que debería ver (según política §6) | Módulos que realmente ve/puede escribir (README-setup.md §4) | Brecha |
|---|---|---|---|
| Administrador de sistemas (`auditor.admin`) | Todos (Ajustes, Ventas, Contabilidad, Inventario, Empleados) | Todos | Sin brecha. |
| Vendedor (`vendedor`) | Ventas (propio), CRM (propio) | Ventas y CRM (RW); además, acceso de **escritura** a Transferencias de inventario (implícito por `sale_stock`) y lectura de Usuarios | Brecha: acceso implícito a Inventario no contemplado en la política; debería restringirse o documentarse como riesgo aceptado (A.9.4.1). |
| Contador (`contador`) | Contabilidad/Facturación | Facturas (RW) y, además, **escritura** en Pedidos de venta (implícito, para poder facturarlos) y Transferencias de inventario (RW); lectura de Usuarios | Brecha: dos accesos implícitos (Ventas e Inventario) no previstos en la política; mismo riesgo A.9.4.1 que con `vendedor`. |
| Bodega (`bodega`) | Inventario (transferencias, recepciones, entregas) | Transferencias (RW) y, además, **escritura** en Pedidos de venta (implícito, para enlazar entregas); lectura de Usuarios | Brecha: acceso implícito a Ventas no previsto en la política. |
| RR.HH. (`rrhh`) | Empleados (gestión completa) | Empleados (RW); sin acceso a Ventas, CRM, Contabilidad, Inventario | Sin brecha material; es el rol más alineado con el principio de mínimo privilegio. |
| Superadministrador por defecto (`admin`) | No debería existir como cuenta operativa (política §6, punto 8) | Acceso total con credenciales por defecto (`admin/admin`) | Brecha crítica: existencia y uso de cuenta genérica privilegiada con contraseña por defecto (hallazgo H-01, §4). |

**Lectura general:** la brecha recurrente en los tres roles operativos (`vendedor`, `contador`, `bodega`) es el mismo patrón de acceso implícito entre módulos relacionados por integraciones nativas de Odoo (`sale_stock`, facturación desde pedidos). No es una mala configuración puntual, sino un comportamiento estructural del ERP que la política de control de acceso debe reconocer explícitamente y, si el riesgo se considera inaceptable, mitigar con reglas de registro (`ir.rule`) adicionales.

---

## 8. Limitaciones y exclusiones de la auditoría

- **Entorno en loopback (127.0.0.1):** todo el tráfico capturado con Wireshark corresponde a la interfaz de loopback del propio equipo, no a tráfico de una red real. Esto es suficiente para demostrar que las credenciales viajan sin cifrar, pero no reproduce condiciones de una red corporativa con múltiples segmentos, switches y atacantes externos.
- **Independencia de la caja negra:** el mismo equipo auditor desplegó y configuró el laboratorio (incluida la inserción intencional de debilidades como `admin/admin`). Esto compromete la independencia que normalmente se espera de una prueba de caja negra real, donde el atacante no conoce de antemano el sistema. Las pruebas de caja negra en este ejercicio deben interpretarse como una simulación pedagógica, no como una prueba de penetración independiente.
- **Alcance limitado a A.9:** la auditoría no cubre los demás dominios del Anexo A de la norma (p. ej. A.8 Gestión de activos, A.12 Seguridad de las operaciones, A.13 Seguridad de las comunicaciones, A.17 Continuidad de negocio), salvo menciones puntuales donde A.9 se cruza inevitablemente con ellos (p. ej. A.9.1.2 con A.13.1 de seguridad de red).
- **Catálogo digital (`catalogo/`):** el catálogo QR estático (`catalogo/index.html`) es únicamente contexto de negocio de Calmira Distribuciones S.A.S. (ambientación del caso ficticio) y **no forma parte del alcance de A.9** de esta auditoría, ya que no está integrado con Odoo ni gestiona autenticación o control de acceso. **Excepción:** si en una fase posterior el catálogo se publicara a través del módulo Website de Odoo (en lugar de servirse como archivo estático), se generaría una nueva superficie pública que sí debería evaluarse bajo A.9 (por ejemplo, A.9.4.1 y A.9.1.2), dado que expondría una interfaz adicional potencialmente accesible desde Internet.
- **Alcance temporal:** la evidencia recolectada corresponde a un punto en el tiempo (noviembre de 2026); no constituye una certificación de cumplimiento continuo.
- **Datos ficticios:** toda la información de Calmira Distribuciones S.A.S. (empleados, clientes, facturas) es de prueba/demo; no hay datos personales reales en juego, lo cual limita el análisis de impacto a un escenario simulado.

---

## 9. Carta/acta de autorización de pruebas

```
CALMIRA DISTRIBUCIONES S.A.S.
AUTORIZACIÓN PARA LA EJECUCIÓN DE PRUEBAS DE AUDITORÍA DE SEGURIDAD
(Documento simulado para fines académicos — Universidad del Valle, curso de Ciberseguridad)

Fecha: ____ / ____ / 2026
Lugar: Santiago de Cali, Colombia (entorno de laboratorio local)

Yo, [Nombre del "Gerente General" simulado], en representación de Calmira
Distribuciones S.A.S., autorizo al equipo auditor conformado por:

  - [Nombre integrante 1]
  - [Nombre integrante 2]
  - [Nombre integrante 3]

a ejecutar actividades de auditoría de seguridad de la información sobre el
sistema ERP Odoo 18 desplegado en el entorno de laboratorio Docker descrito
en el repositorio del proyecto, en el marco del dominio A.9 (Control de
acceso) de la NTC-ISO-IEC 27001:2013.

ALCANCE AUTORIZADO:
  - Pruebas de caja blanca con la cuenta administrativa auditor.admin.
  - Pruebas de caja gris con las cuentas de rol: vendedor, contador, bodega, rrhh.
  - Pruebas de caja negra limitadas a: intento de acceso con credenciales por
    defecto conocidas (admin/admin, demo/demo, portal/portal) y captura de
    tráfico de red en la interfaz de loopback (127.0.0.1) mediante Wireshark.
  - Verificación de la exposición de puertos y reglas de firewall de Windows
    mediante PowerShell (comandos de solo lectura; los cambios de
    configuración del firewall solo se aplicarán en la fase de remediación,
    posterior al cierre de pruebas).
  - Consulta de permisos vía XML-RPC con el script verificar_permisos.py
    (operaciones de solo lectura sobre las reglas de acceso, sin modificar datos).

DECLARACIÓN DE NO DESTRUCTIVIDAD:
  El equipo auditor se compromete a NO ejecutar pruebas destructivas, de
  denegación de servicio (DoS) ni cualquier acción que altere, elimine o
  corrompa datos reales del sistema o del equipo de los auditores. Toda
  prueba se limita al entorno de laboratorio aislado (127.0.0.1), con datos
  ficticios o de demostración, sin impacto sobre terceros ni sobre
  infraestructura ajena al laboratorio.

VIGENCIA: Esta autorización es válida únicamente durante la ventana de
ejecución de pruebas definida en el plan de auditoría (fase "Ejecución") y
no cubre la aplicación de medidas de remediación (script endurecer.ps1),
las cuales se ejecutan en una fase posterior y separada.

Firma del "Gerente General" (simulado): _______________________
Firma del Líder de Auditoría: _______________________
```

---

## 10. Bibliografía ampliada (APA)

Instituto Colombiano de Normas Técnicas y Certificación. (2013). *NTC-ISO-IEC 27001:2013. Tecnología de la información. Técnicas de seguridad. Sistemas de gestión de la seguridad de la información. Requisitos*. ICONTEC.

International Organization for Standardization & International Electrotechnical Commission. (2022). *ISO/IEC 27002:2022. Information security, cybersecurity and privacy protection — Information security controls*. ISO.

OWASP Foundation. (2023). *OWASP Web Security Testing Guide (WSTG), v4.2 — Testing for authentication and session management*. https://owasp.org/www-project-web-security-testing-guide/

OWASP Foundation. (2024). *OWASP Application Security Verification Standard (ASVS), v5.0*. https://owasp.org/www-project-application-security-verification-standard/

National Institute of Standards and Technology. (2017). *NIST Special Publication 800-63B: Digital Identity Guidelines — Authentication and Lifecycle Management*. U.S. Department of Commerce. https://doi.org/10.6028/NIST.SP.800-63b

Ministerio de Tecnologías de la Información y las Comunicaciones de Colombia. (s.f.). *Modelo de Seguridad y Privacidad de la Información (MSPI)*. MinTIC. https://www.mintic.gov.co/

Congreso de la República de Colombia. (2012). *Ley 1581 de 2012, por la cual se dictan disposiciones generales para la protección de datos personales*. Diario Oficial de la República de Colombia.

Odoo S.A. (2024). *Odoo 18 Documentation — Security*. https://www.odoo.com/documentation/18.0/

---

*Documento complementario elaborado para el informe de auditoría del laboratorio Odoo 18 + PostgreSQL — Calmira Distribuciones S.A.S. (Universidad del Valle, curso de Ciberseguridad). No reemplaza, duplica ni contradice el contenido técnico de `README-setup.md`; lo complementa con el marco normativo, la metodología, las plantillas y los documentos de gobierno necesarios para cerrar el ciclo completo de auditoría.*
