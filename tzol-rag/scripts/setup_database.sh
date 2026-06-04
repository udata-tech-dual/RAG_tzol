#!/bin/bash
# =============================================================
# TZOL RAG — Setup completo de PostgreSQL
# Uso: sudo bash scripts/setup_database.sh
# Requiere correr como usuario con acceso sudo
# =============================================================

set -e  # Salir si algún comando falla

echo "=== TZOL RAG: Setup de PostgreSQL ==="

# ---------------------------------------------------------------------------
# PASO 1: Crear usuario tzol_ai
# ---------------------------------------------------------------------------
echo ""
echo "[1/4] Creando usuario tzol_ai..."
sudo -u postgres psql -c "
DO \$\$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'tzol_ai') THEN
        CREATE ROLE tzol_ai WITH LOGIN PASSWORD 'tzol_ai_pwd';
        RAISE NOTICE '  ✓ Usuario tzol_ai creado.';
    ELSE
        ALTER ROLE tzol_ai WITH PASSWORD 'tzol_ai_pwd';
        RAISE NOTICE '  ✓ Usuario tzol_ai ya existía (contraseña confirmada).';
    END IF;
END
\$\$;
"

# ---------------------------------------------------------------------------
# PASO 2: Crear base de datos tzol_ai_db
# ---------------------------------------------------------------------------
echo ""
echo "[2/4] Creando base de datos tzol_ai_db..."

DB_EXISTS=$(sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='tzol_ai_db';")
if [ "$DB_EXISTS" = "1" ]; then
    echo "  ✓ tzol_ai_db ya existe, se omite creación."
else
    sudo -u postgres psql -c "CREATE DATABASE tzol_ai_db OWNER tzol_ai;"
    echo "  ✓ Base de datos tzol_ai_db creada."
fi

# ---------------------------------------------------------------------------
# PASO 3: Habilitar extensión pgvector en tzol_ai_db
# ---------------------------------------------------------------------------
echo ""
echo "[3/4] Habilitando extensión pgvector..."
sudo -u postgres psql -d tzol_ai_db -c "CREATE EXTENSION IF NOT EXISTS vector;"
echo "  ✓ Extensión pgvector activa."

# Verificar versión de pgvector
PGVECTOR_VERSION=$(sudo -u postgres psql -d tzol_ai_db -tAc "SELECT extversion FROM pg_extension WHERE extname='vector';")
echo "  → Versión pgvector: $PGVECTOR_VERSION"

# ---------------------------------------------------------------------------
# PASO 4: Permisos para tzol_ai sobre tzol_ai_db
# ---------------------------------------------------------------------------
echo ""
echo "[4/4] Configurando permisos..."
sudo -u postgres psql -d tzol_ai_db -c "
    -- Permisos sobre el schema public
    GRANT USAGE ON SCHEMA public TO tzol_ai;
    GRANT CREATE ON SCHEMA public TO tzol_ai;

    -- Permisos sobre tablas existentes y futuras
    GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO tzol_ai;
    GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO tzol_ai;
    ALTER DEFAULT PRIVILEGES IN SCHEMA public
        GRANT ALL ON TABLES TO tzol_ai;
    ALTER DEFAULT PRIVILEGES IN SCHEMA public
        GRANT ALL ON SEQUENCES TO tzol_ai;
"
echo "  ✓ Permisos configurados."

# ---------------------------------------------------------------------------
# VALIDACIÓN FINAL
# ---------------------------------------------------------------------------
echo ""
echo "=== Validación final ==="

# Verificar que tzol_ai puede conectarse
PGPASSWORD=tzol_ai_pwd psql -h localhost -U tzol_ai -d tzol_ai_db -c "
SELECT
    current_user AS usuario,
    current_database() AS base_de_datos,
    version() AS postgres_version;
" 2>&1 | grep -E "(usuario|base_de_datos|tzol|PostgreSQL)" || true

# Verificar pgvector disponible para tzol_ai
PGPASSWORD=tzol_ai_pwd psql -h localhost -U tzol_ai -d tzol_ai_db -c "
SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';
" 2>&1

echo ""
echo "=== Setup completado exitosamente ==="
echo ""
echo "Puedes conectarte con:"
echo "  PGPASSWORD=tzol_ai_pwd psql -h localhost -U tzol_ai -d tzol_ai_db"
echo ""
