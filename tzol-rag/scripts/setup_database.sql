-- =============================================================
-- TZOL RAG — Setup inicial de base de datos
-- Paso 1: Ejecutar como superusuario en la base 'postgres':
--   sudo -u postgres psql -f scripts/setup_database.sql
-- Paso 2: Ejecutar en tzol_ai_db (ver setup_pgvector.sql)
-- =============================================================

-- Crear usuario tzol_ai (si no existe)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'tzol_ai') THEN
        CREATE ROLE tzol_ai WITH LOGIN PASSWORD 'tzol_ai_pwd';
        RAISE NOTICE 'Usuario tzol_ai creado correctamente.';
    ELSE
        -- Actualizar contraseña por si cambió
        ALTER ROLE tzol_ai WITH PASSWORD 'tzol_ai_pwd';
        RAISE NOTICE 'Usuario tzol_ai ya existía, contraseña actualizada.';
    END IF;
END
$$;

-- Crear base de datos tzol_ai_db (si no existe)
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'tzol_ai_db') THEN
        RAISE NOTICE 'Creando base de datos tzol_ai_db...';
    END IF;
END
$$;
