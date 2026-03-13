import psycopg2
from psycopg2.extras import execute_values
import uuid
import random
import time

# Configuración de base de datos Neon (Connection String de psycopg2)
NEON_DSN = "postgresql://neondb_owner:npg_5IEt2xbjKkUr@ep-proud-field-a49vdzd4-pooler.us-east-1.aws.neon.tech/neondb?sslmode=require"

def generar_datos_falsos(cantidad=10000):
    usuarios = []
    # Generamos la mitad de la meta en usuarios y el resto en transacciones
    for i in range(cantidad // 2): 
        user_id = str(uuid.uuid4())
        # Probabilidades ponderadas para roles
        rol = random.choices(
            ['cliente', 'cajero', 'gerente_sucursal', 'auditor_regional'], 
            weights=[0.8, 0.15, 0.04, 0.01]
        )[0]
        
        # Auditor regional no tiene sucursal
        sucursal_id = None if rol == 'auditor_regional' else random.randint(1, 50)
        
        usuarios.append((
            user_id,
            f"Usuario_{i}",
            f"usuario_{i}@example.com",
            rol,
            sucursal_id
        ))
        
    transacciones = []
    clientes_ids = [u[0] for u in usuarios if u[3] == 'cliente']
    
    if len(clientes_ids) >= 2:
        for _ in range(cantidad):
            origen = random.choice(clientes_ids)
            destino = random.choice(clientes_ids)
            while origen == destino:
                destino = random.choice(clientes_ids)
                
            transacciones.append((
                str(uuid.uuid4()),
                origen,
                destino,
                round(random.uniform(10.0, 5000.0), 2),
                random.randint(1, 50) # Sucursal donde se hizo la transacción
            ))
            
    return usuarios, transacciones

def cargar_datos_masivos():
    try:
        print("🚀 Iniciando conexión a la base de datos...")
        # El bloque 'with psycopg2.connect' asegura que la conexión se cierre al salir
        # pero, el manejo de transacciones es vital. De forma predeterminada psycopg2 abre una transacción.
        with psycopg2.connect(NEON_DSN) as conn:
            
            # Usando el bloque `with conn.cursor()` también
            with conn.cursor() as cur:
                print("⏳ Generando datos en memoria...")
                usuarios, transacciones = generar_datos_falsos(10000)
                
                print(f"📦 Insertando {len(usuarios)} usuarios mediante ejecución batch masiva...")
                # execute_values es la forma óptima de insertar de forma masiva en PostgreSQL
                execute_values(
                    cur,
                    "INSERT INTO Usuarios (id, nombre, email, rol, sucursal_id) VALUES %s",
                    usuarios
                )
                
                print(f"💸 Insertando {len(transacciones)} transacciones de forma segura...")
                # El lote completo se trata como una única transacción atómica SQL
                execute_values(
                    cur,
                    "INSERT INTO Transacciones (id, usuario_origen_id, usuario_destino_id, monto, sucursal_id) VALUES %s",
                    transacciones
                )
                
            # 🔥 IMPORTANTE: Aquí se ejecuta el COMMIT explícito al salir exitosamente del bloque conn() context
            # Si hubiese fallado cualquier consulta, Python levantaría una excepción y psycopg2 
            # ejecutaría automáticamente un ROLLBACK previniendo corrupción.
            
        print("✅ Carga masiva completada exitosamente. Datos seguros en DB (Atomicity garantizada).")
    
    except psycopg2.Error as e:
        print(f"❌ Error Estructural o de BD: La transacción fue cancelada y revertida (ROLLBACK). Detalles: {e}")
    except Exception as e:
        print(f"❌ Error inesperado: {e}")

if __name__ == "__main__":
    start_time = time.time()
    cargar_datos_masivos()
    print(f"Tiempo de ejecución total: {time.time() - start_time:.2f} segundos")
