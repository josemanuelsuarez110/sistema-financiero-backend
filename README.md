# Arquitectura de Backend Financiero en PostgreSQL

Este directorio incluye el esquema de la base de datos y un script de ingesta (Data Ingestion) seguros para un sistema financiero diseñado en PostgreSQL.

## Archivos Incluidos

- `schema.sql`: 
  - Define las tablas `Usuarios`, `Transacciones` y `Balances`.
  - Implementa **Row-Level Security (RLS)** asegurando que los gerentes y cajeros vean sólo transacciones de la sucursal asignada a su sesión (`app.current_sucursal`), mientras que el rol `auditor_regional` puede auditar todas.
  - Genera una vista de solo lectura (`vista_publica_clientes`) aplicando la función inmutable de base de datos con PostgreSQL `digest(...)` (extensión `pgcrypto`) anonimizando cada nombre con un "salt" generado para mayor privacidad.

- `seed.py`: 
  - Simula y guarda masiva y concurrentemente 10,000 registros ficticios de transacciones y perfiles en la base de datos usando `psycopg2`. Utiliza los bloques `with...` de Context Managers para asegurar al 100% las propiedades ACID previniendo anomalías parciales a través de *atomic commits & rollbacks*.

## Asegurando la Conexión de Power BI a PostgreSQL con TLS 1.3

Para que los analistas y auditores se conecten desde Power BI Desktop utilizando TLS 1.3, debes configurar tanto el servidor PostgreSQL como las conexiones criptográficas del cliente (ODBC/Npgsql):

### 1. Configuración del Servidor (PostgreSQL)

Edita el archivo de configuración `postgresql.conf` en el servidor y asegúrate de forzar la versión criptográfica mínima:

```ini
# Habilitar conexiones cifradas
ssl = on

# Rutas a los certificados autofirmados o por CA de Let's Encrypt / DigiCert
ssl_cert_file = '/path/to/server.crt'
ssl_key_file = '/path/to/server.key'

# Requerir estrictamente TLS 1.3
ssl_min_protocol_version = 'TLSv1.3'
```

Luego, en `pg_hba.conf`, fuerza a que todos los clientes de reportes externos requieran hostssl:

```text
# Conexiones externas por IPv4 (Ajustar IP/Rango según política de la nube)
hostssl    all             all             0.0.0.0/0               scram-sha-256
```

Reinicia PostgreSQL para aplicar cambios.

### 2. Configuración en Power BI Desktop (Npgsql / ODBC)

Power BI en Windows utiliza el conector Npgsql. Asegúrate de instalar la versión moderna del mismo y añadir en Power BI el siguiente parámetro avanzado dentro del servidor para la capa de transporte:

En Power BI, al abrir la opción **Obtener Datos -> Base de Datos PostgreSQL**, se recomienda habilitar:

- **Modo de Encriptación**: `Require` o `Verify-Full` (si posees un Root CA distribuido en la máquina Windows). 
- Power BI delegará al OS (Schannel) la negociación del protocolo criptográfico. Dado que PostgreSQL sólo acepta mínimo `TLSv1.3`, el *handshake* se realizará obligatoriamente en 1.3 evitando vulnerabilidades anteriores de TLS 1.2 o 1.1 y asegurando *Perfect Forward Secrecy* ante atacantes MITM.
