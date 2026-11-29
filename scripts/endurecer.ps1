<#
  Script de REMEDIACIÓN — Laboratorio Odoo "Calmira Distribuciones S.A.S."
  =========================================================================

  ⚠️ NO EJECUTAR durante la fase de pruebas de la auditoría.
  Aplicar estos cambios ANTES de terminar las pruebas de caja negra/gris
  invalidaría los hallazgos esperados (admin/admin, HTTP sin cifrar, etc.).

  Este script se ejecuta DESPUÉS de cerrar los hallazgos, para la demostración
  "antes vs. después" que se sugiere en el informe. Revisar cada sección y
  ejecutar manualmente los pasos que aplique (no está pensado para correr de
  un tirón sin supervisión).

  Requiere: PowerShell como Administrador para los pasos de firewall,
  Docker Desktop corriendo para los pasos de Odoo.
#>

param(
    [switch]$CambiarPasswordAdmin,
    [switch]$BloquearGestorBD,
    [switch]$RestringirFirewall,
    [switch]$GenerarProxyHttps
)

$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")

# -------------------------------------------------------------------------
# 1) Cambiar la contraseña del superadministrador "admin" (A.9.2.4 / A.9.2.3)
# -------------------------------------------------------------------------
# Odoo no ofrece un comando de un solo paso para esto fuera del propio backend,
# así que lo más limpio y auditable es hacerlo desde la UI (deja rastro en el
# log de Odoo) y luego, opcionalmente, desactivar la cuenta genérica:
#   1. Iniciar sesión como admin/admin.
#   2. Ir a Ajustes → Usuarios y compañías → Usuarios → admin.
#   3. Acción → Cambiar contraseña → asignar una contraseña robusta (>= 12
#      caracteres, mayúsculas/minúsculas/números/símbolos) o archivarla y usar
#      solo "auditor.admin" de ahí en adelante.
#   4. Activar la autenticación de dos factores: Ajustes → Usuarios →
#      seleccionar el usuario → pestaña "Autenticación de dos factores".
if ($CambiarPasswordAdmin) {
    Write-Host "Paso manual: cambia la contraseña de 'admin' desde la UI de Odoo (ver comentario arriba)." -ForegroundColor Yellow
}

# -------------------------------------------------------------------------
# 2) Ocultar el gestor de bases de datos (A.9.4.1 — mínimo privilegio)
# -------------------------------------------------------------------------
# Añade list_db = False a config/odoo.conf para que /web/database/manager
# no sea accesible sin conocer el nombre exacto de la base de datos.
if ($BloquearGestorBD) {
    $confPath = "config/odoo.conf"
    if (-not (Test-Path $confPath)) {
        Write-Host "No existe $confPath; copia primero config/odoo.conf.example." -ForegroundColor Red
    }
    elseif ((Get-Content $confPath -Raw) -notmatch "list_db") {
        Add-Content -Path $confPath -Value "list_db = False"
        Write-Host "Añadido 'list_db = False' a $confPath. Reinicia Odoo: docker compose restart odoo" -ForegroundColor Green
    }
    else {
        Write-Host "config/odoo.conf ya tiene 'list_db' configurado; revísalo manualmente." -ForegroundColor Yellow
    }
}

# -------------------------------------------------------------------------
# 3) Restringir el firewall de Windows al puerto 8069 (A.9.1.2 / A.13.1)
# -------------------------------------------------------------------------
# Ajustar la subred (-RemoteAddress) a la real del laboratorio antes de usar.
if ($RestringirFirewall) {
    if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
        Write-Host "Este paso requiere PowerShell como Administrador. Ábrelo de nuevo con 'Ejecutar como administrador'." -ForegroundColor Red
    }
    else {
        New-NetFirewallRule -DisplayName "Odoo LAB 8069 (solo LAN lab)" -Direction Inbound -Protocol TCP `
            -LocalPort 8069 -RemoteAddress 192.168.1.0/24 -Profile Private -Action Allow -ErrorAction SilentlyContinue
        Get-NetFirewallRule -DisplayName "Docker Desktop Backend" -ErrorAction SilentlyContinue | Disable-NetFirewallRule
        Write-Host "Regla de entrada creada y reglas amplias de 'Docker Desktop Backend' desactivadas." -ForegroundColor Green
        Write-Host "Revierte con: Get-NetFirewallRule -DisplayName 'Docker Desktop Backend' | Enable-NetFirewallRule" -ForegroundColor Yellow
    }
}

# -------------------------------------------------------------------------
# 4) Servir Odoo detrás de HTTPS con un proxy local (A.9.4.2 / cifrado)
# -------------------------------------------------------------------------
# Usa Caddy (certificado local autofirmado automático) delante de Odoo.
# Requiere tener Caddy instalado (choco install caddy, o descargarlo de
# caddyserver.com) y añadir proxy_mode = True a config/odoo.conf.
if ($GenerarProxyHttps) {
    $caddyfile = @"
localhost:8443 {
    reverse_proxy 127.0.0.1:8069
}
"@
    $caddyPath = "scripts/Caddyfile.lab"
    Set-Content -Path $caddyPath -Value $caddyfile -Encoding utf8
    Write-Host "Generado $caddyPath. Ejecuta: caddy run --config $caddyPath" -ForegroundColor Green
    Write-Host "Luego entra por https://localhost:8443 y repite la captura en Wireshark (debería verse cifrado)." -ForegroundColor Yellow
    Write-Host "Recuerda añadir 'proxy_mode = True' a config/odoo.conf y reiniciar Odoo." -ForegroundColor Yellow
}

if (-not ($CambiarPasswordAdmin -or $BloquearGestorBD -or $RestringirFirewall -or $GenerarProxyHttps)) {
    Write-Host "No se pasó ningún parámetro. Ejemplos de uso:" -ForegroundColor Cyan
    Write-Host "  .\scripts\endurecer.ps1 -BloquearGestorBD"
    Write-Host "  .\scripts\endurecer.ps1 -RestringirFirewall    # requiere Administrador"
    Write-Host "  .\scripts\endurecer.ps1 -GenerarProxyHttps"
    Write-Host "  .\scripts\endurecer.ps1 -CambiarPasswordAdmin  # solo imprime el paso manual"
}
