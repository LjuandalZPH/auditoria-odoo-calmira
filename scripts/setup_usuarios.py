# Se ejecuta dentro de "odoo shell" (la variable `env` la provee Odoo).
# Uso: ver README-setup.md, sección "Recrear usuarios".
# Las contraseñas se leen de variables de entorno para no dejarlas en este archivo.
import os

company = env.ref("base.main_company")
company.write({"name": "Calmira Distribuciones S.A.S.", "country_id": env.ref("base.co").id})

base_groups = [env.ref("base.group_user").id]  # "Usuario interno": requisito para entrar al backend
admin = env.ref("base.user_admin")              # login "admin" creado por Odoo al crear la BD

USUARIOS = [
    # login, nombre, variable de entorno con la contraseña, grupos (xml id), cargo, departamento
    ("auditor.admin", "Andrés Auditor (Administrador)", "PW_ADMIN", None, "Administrador de sistemas", "Gestión"),
    ("vendedor", "Laura Gómez (Ventas)", "PW_VENDEDOR", ["sales_team.group_sale_salesman"], "Vendedora", "Ventas"),
    ("contador", "Carlos Rincón (Contabilidad)", "PW_CONTADOR", ["account.group_account_invoice"], "Contador", "Contabilidad"),
    ("bodega", "Miguel Torres (Bodega)", "PW_BODEGA", ["stock.group_stock_user"], "Auxiliar de bodega", "Inventario"),
    ("rrhh", "Diana Rojas (RRHH)", "PW_RRHH", ["hr.group_hr_user"], "Analista de RRHH", "Talento Humano"),
]

Users = env["res.users"].with_context(no_reset_password=True)
Departments = env["hr.department"]
Employees = env["hr.employee"].with_context(no_reset_password=True)

for login, name, pw_var, xmlids, cargo, departamento in USUARIOS:
    password = os.environ[pw_var]  # falla explícitamente si falta la variable
    if xmlids is None:
        group_ids = admin.groups_id.ids  # mismos permisos que el admin: acceso total
    else:
        group_ids = base_groups + [env.ref(x).id for x in xmlids]
    vals = {
        "name": name,
        "login": login,
        "password": password,
        "groups_id": [(6, 0, group_ids)],
        "company_id": company.id,
        "company_ids": [(6, 0, [company.id])],
        "lang": "es_CO",
        "tz": "America/Bogota",
    }
    user = Users.search([("login", "=", login)])
    if user:
        user.write(vals)
    else:
        user = Users.create(vals)
    print("OK", login, "->", ", ".join(user.groups_id.mapped("full_name"))[:300])

    # Ficha de empleado (hr.employee) vinculada al usuario, para que el organigrama,
    # los cargos y los departamentos de Calmira coincidan con la matriz de roles del
    # informe (y no se confundan con los empleados demo de Odoo).
    dept = Departments.search([("name", "=", departamento), ("company_id", "=", company.id)], limit=1)
    if not dept:
        dept = Departments.create({"name": departamento, "company_id": company.id})
    emp_vals = {
        "name": name,
        "job_title": cargo,
        "department_id": dept.id,
        "work_email": f"{login}@calmira-distribuciones.test",
        "user_id": user.id,
        "company_id": company.id,
    }
    employee = Employees.search([("user_id", "=", user.id)], limit=1)
    if employee:
        employee.write(emp_vals)
    else:
        Employees.create(emp_vals)
    print("   Empleado:", name, "-", cargo, f"({departamento})")

# DEBILIDAD INTENCIONAL (hallazgo esperado): se deja la cuenta por defecto "admin"
# con la contraseña por defecto "admin". NO se cambia a propósito.
admin.write({"lang": "es_CO", "tz": "America/Bogota"})

env.cr.commit()
print("Compañía:", company.name)
