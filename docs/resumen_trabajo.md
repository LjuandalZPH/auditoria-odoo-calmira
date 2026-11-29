# Resumen del trabajo realizado

## 1. Qué se completó en el código del laboratorio

El repositorio `auditoria-odoo-calmira` ya traía el laboratorio base (Docker + Odoo 18 + PostgreSQL, usuarios, debilidad intencional `admin/admin`). Se completó lo siguiente:

| Archivo | Cambio |
|---|---|
| `.env`, `config/odoo.conf`, `credenciales_prueba.md` | Secretos del laboratorio (contraseña de PostgreSQL, contraseña maestra de Odoo, credenciales de las 5 cuentas) — no se versionan (`.gitignore`) |
| `scripts/setup_usuarios.py` | Se amplió para crear, además de los usuarios, sus **fichas de empleado** (`hr.employee`) con cargo y departamento, para que el organigrama de Calmira coincida con los roles reales (antes solo existían los empleados demo de Odoo) |
| `scripts/verificar_permisos.py` *(nuevo)* | Genera por XML-RPC, sin modificar datos, la matriz de permisos lectura/escritura por usuario y modelo — evidencia reproducible para A.9.4 |
| `scripts/pruebas_tecnicas.py` *(nuevo)* | Automatiza las pruebas dinámicas de caja gris/negra/blanca (ver §2) |
| `catalogo/index.html` + `scripts/generar_qr.py` *(nuevos)* | Catálogo digital estático de productos y generador del código QR que lo referencia |
| `scripts/endurecer.ps1` *(nuevo)* | Script de remediación (cambiar contraseña de admin, ocultar el gestor de BD, restringir firewall, proxy HTTPS) — para aplicar **después** de cerrar las pruebas, no durante |
| `README-setup.md` | Documenta todo lo anterior (nuevas secciones §9–§11) |

Con el código completo, se levantó el laboratorio de cero: base de datos PostgreSQL, instalación de los 77 módulos de Odoo necesarios (`base, crm, sale_management, account, stock, hr`), creación de los 5 usuarios con sus permisos y fichas de empleado, y arranque persistente de Odoo en `http://localhost:8069`.

## 2. Qué se probó

Con el laboratorio corriendo, se ejecutaron las pruebas técnicas reales (no solo documentadas) de las tres modalidades del alcance original:

- **Caja blanca:** revisión de `config/odoo.conf` (gestor de BD expuesto, sin proxy HTTPS) y del estado de 2FA de las 8 cuentas.
- **Caja gris:** la matriz de permisos por modelo (`verificar_permisos.py`) y tres intentos de escalamiento (horizontal y vertical) con las cuentas de empleados.
- **Caja negra:** credenciales por defecto, enumeración de usuarios, exposición del gestor de bases de datos, atributos de la cookie de sesión, cabeceras HTTP de seguridad, límite de intentos de login fallidos, y una demostración de que las credenciales viajan sin cifrar.

El detalle completo, con la evidencia de cada prueba y su severidad, está en **`docs/resultados_pruebas.md`** (incluido a continuación en este documento). En resumen: se confirmaron los hallazgos esperados por diseño del laboratorio (credenciales por defecto, HTTP sin cifrar, permisos implícitos entre módulos) y se identificaron tres hallazgos adicionales no anticipados en el README original: la **enumeración de usuarios** en el formulario de restablecimiento de contraseña, la **ausencia total de 2FA**, y que el **límite de intentos fallidos es por IP y no por cuenta** (con su correspondiente efecto colateral de disponibilidad).

## 3. Complementos añadidos a la auditoría

El PDF original entregado por el equipo solo cubría el Capítulo 1 (planteamiento del problema, objetivos y alcance). Se redactó el material que completa el informe para los capítulos siguientes, en **`docs/complemento_auditoria.md`** (incluido a continuación): el marco de referencia con los 14 controles de A.9 y su equivalencia en ISO/IEC 27002:2022, la metodología y el programa de auditoría, la escala de calificación de hallazgos, la plantilla de hallazgo con ejemplos ya resueltos, el checklist detallado por control (incluidos los controles que el alcance original no cubría: A.9.2.1/A.9.2.2, A.9.2.5, A.9.2.6 y A.9.4.4/A.9.4.5), un borrador de política de control de acceso de Calmira Distribuciones S.A.S. (necesario para poder calificar A.9.1.1, que no tiene contra qué compararse sin una política escrita), la matriz de roles esperados vs. reales, las limitaciones y exclusiones de la auditoría, una carta/acta de autorización de pruebas, y la bibliografía ampliada en formato APA.

Con este documento, el equipo tiene: (a) el entorno técnico funcionando y validado de punta a punta, (b) evidencia real y reproducible de las tres modalidades de prueba, y (c) el material documental que completa lo que el PDF entregado a la profesora todavía no incluía.
