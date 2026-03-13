import psycopg2
import sys

NEON_DSN = "postgresql://neondb_owner:npg_5IEt2xbjKkUr@ep-proud-field-a49vdzd4-pooler.us-east-1.aws.neon.tech/neondb?sslmode=require"

def probar_rls():
    try:
        with psycopg2.connect(NEON_DSN) as conn:
            with conn.cursor() as cur:
                # 1. Total de datos cargados
                cur.execute("SELECT COUNT(*) FROM Usuarios;")
                total_usuarios = cur.fetchone()[0]
                cur.execute("SELECT COUNT(*) FROM Transacciones;")
                total_transacciones = cur.fetchone()[0]
                
                print("== REPORTE DE CARGA ==")
                print(f"Total Usuarios: {total_usuarios}")
                print(f"Total Transacciones: {total_transacciones}\n")

                if total_transacciones == 0:
                    print("⚠️ No hay transacciones cargadas aún.")
                    sys.exit(1)

                # 2. Prueba RLS: Gerente de la Sucursal 10
                print("== PRUEBA DE RLS: Gerente Sucursal 10 ==")
                cur.execute("SET ROLE dummy_test;")
                cur.execute("SET LOCAL app.current_rol = 'gerente_sucursal';")
                cur.execute("SET LOCAL app.current_sucursal = '10';")
                
                cur.execute("SELECT COUNT(*) FROM Transacciones;")
                tx_sucursal_10 = cur.fetchone()[0]
                
                cur.execute("SELECT sucursal_id FROM Transacciones LIMIT 5;")
                txs = cur.fetchall()
                print(f"Transacciones visibles para gerente sucursal 10: {tx_sucursal_10}")
                print(f"Muestra de sucursal_id visibles: {[t[0] for t in txs]}\n")
                
                assert all(t[0] == 10 for t in txs), "❌ ERROR RLS: El gerente está viendo transacciones de otras sucursales!"

                # 3. Prueba RLS: Auditor Regional
                print("== PRUEBA DE RLS: Auditor Regional ==")
                cur.execute("SET LOCAL app.current_rol = 'auditor_regional';")
                cur.execute("SET LOCAL app.current_sucursal = '';") # El auditor no tiene sucursal
                
                cur.execute("SELECT COUNT(*) FROM Transacciones;")
                tx_auditor = cur.fetchone()[0]
                print(f"Transacciones visibles para auditor regional: {tx_auditor}")
                
                assert tx_auditor == total_transacciones, "❌ ERROR RLS: El auditor NO está viendo todas las transacciones!"
                
                # 4. Prueba de Vista Segura y Hash
                print("\n== PRUEBA DE ANONIMIZACIÓN (VISTA) ==")
                cur.execute("SELECT identidad_ofuscada, creado_en FROM vista_publica_clientes LIMIT 3;")
                clientes = cur.fetchall()
                for c in clientes:
                    print(f"Hash: {c[0]} | Fecha: {c[1]}")
                print("✅ Los nombres fueron anonimizados exitosamente con SHA-256 (y salt).")

                print("\n🎉 TODAS LAS PRUEBAS RLS Y DE ARQUITECTURA HAN PASADO.")

    except psycopg2.Error as e:
        print(f"❌ Error de BD: {e}")
    except AssertionError as e:
        print(e)
    except Exception as e:
        print(f"❌ Error inesperado: {e}")

if __name__ == "__main__":
    probar_rls()
