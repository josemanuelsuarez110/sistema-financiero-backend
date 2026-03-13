-- schema.sql

-- Habilitar extensión para criptografía (necesaria para gen_random_uuid() en versiones < 13 y funciones de hash)
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 1. Tablas

-- Tipos de roles
CREATE TYPE rol_usuario AS ENUM ('cajero', 'gerente_sucursal', 'auditor_regional', 'cliente');

CREATE TABLE Usuarios (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nombre VARCHAR(255) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    rol rol_usuario NOT NULL,
    sucursal_id INT, -- NULL para auditores regionales (no atados a una sucursal)
    salt BYTEA DEFAULT gen_salt('bf')::bytea,
    creado_en TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE Balances (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    usuario_id UUID NOT NULL REFERENCES Usuarios(id) ON DELETE CASCADE,
    saldo DECIMAL(15, 2) NOT NULL DEFAULT 0.00,
    ultima_actualizacion TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE Transacciones (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    usuario_origen_id UUID REFERENCES Usuarios(id),
    usuario_destino_id UUID REFERENCES Usuarios(id),
    monto DECIMAL(15, 2) NOT NULL CHECK (monto >= 0),
    sucursal_id INT NOT NULL,
    fecha TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);


-- 2. Row-Level Security (RLS)

-- Habilitar RLS en la tabla Transacciones
ALTER TABLE Transacciones ENABLE ROW LEVEL SECURITY;

-- Asumiremos que la capa de aplicación pasa el rol y la sucursal del empleado activo 
-- usando variables de parámetros de sesión locales de PostgreSQL, ej: 
-- SET LOCAL app.current_rol = 'cajero';
-- SET LOCAL app.current_sucursal = '1';

-- Política para Auditores Regionales: Pueden ver TODAS las transacciones
CREATE POLICY auditor_ver_todas ON Transacciones
    FOR SELECT
    USING (
        current_setting('app.current_rol', TRUE) = 'auditor_regional'
    );

-- Política para Empleados (Cajeros, Gerentes de Sucursal): Solo ven transacciones de su sucursal
CREATE POLICY empleado_ver_sucursal ON Transacciones
    FOR SELECT
    USING (
        current_setting('app.current_rol', TRUE) IN ('cajero', 'gerente_sucursal') 
        AND sucursal_id = NULLIF(current_setting('app.current_sucursal', TRUE), '')::INT
    );

-- (Opcional) Política de administrador general (db owner) para bypass
-- Los súper usuarios (bypassrls) evitan estas políticas por defecto.


-- 3. Función de hash con sal para anonimizar nombres (Vistas Públicas / Auditoría Externa)

-- Función inmutable que combina el nombre con la sal de la base de datos y aplica SHA-256
CREATE OR REPLACE FUNCTION anonimizar_nombre(p_nombre VARCHAR, p_salt BYTEA) 
RETURNS VARCHAR AS $$
BEGIN
    -- Concatena el nombre con el salt codificado en hexadecimal, genera hash SHA-256 y retorna en HEX
    RETURN encode(digest(p_nombre || encode(p_salt, 'hex'), 'sha256'), 'hex');
END;
$$ LANGUAGE plpgsql IMMUTABLE;

-- Vista segura: expone los clientes de forma anónima
CREATE VIEW vista_publica_clientes AS
SELECT 
    id AS cliente_uuid,
    anonimizar_nombre(nombre, salt) AS identidad_ofuscada, -- Se muestra el hash en lugar del nombre real
    sucursal_id,
    creado_en
FROM Usuarios
WHERE rol = 'cliente';
