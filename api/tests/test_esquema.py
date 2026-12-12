"""Salud del esquema de la base de datos.

Revisa en el catálogo de PostgreSQL reglas que valen para todas las tablas,
de modo que una tabla nueva que no las cumpla haga fallar las pruebas.
"""

# Llaves foráneas sin un índice cuyas primeras columnas sean las de la llave.
# Es la misma revisión que hace el asesor de rendimiento de Supabase
# ("unindexed foreign keys").
LLAVES_SIN_INDICE = """
    SELECT c.conrelid::regclass::text AS tabla, c.conname AS llave
    FROM pg_constraint c
    WHERE c.contype = 'f'
      AND c.connamespace::regnamespace::text NOT IN ('pg_catalog', 'information_schema')
      AND NOT EXISTS (
          SELECT 1 FROM pg_index i
          WHERE i.indrelid = c.conrelid
            AND (i.indkey::int2[])[0:array_length(c.conkey, 1) - 1] = c.conkey::int2[])
    ORDER BY 1, 2
"""


def test_toda_llave_foranea_tiene_indice(admin_db):
    """Sin índice, buscar por la llave o borrar la fila referenciada recorre la tabla completa
    (ver db/init/16_indices_llaves_foraneas.sql)."""
    assert admin_db.execute(LLAVES_SIN_INDICE).fetchall() == []
