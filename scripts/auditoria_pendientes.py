import pandas as pd
from sqlalchemy import create_engine, text

# 1. Configuración de conexión directa a PostgreSQL con tus credenciales
DB_USER = "admin_comunidad"
DB_PASSWORD = "TuPasswordSegura2026!"
DB_HOST = "35.225.251.6"
DB_PORT = "5432"
DB_NAME = "comunidad_db"

DATABASE_URL = f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(DATABASE_URL)

def ejecutar_auditoria():
    print("🔄 Conectando a la base de datos de la SGRD Yumbo...")
    
    with engine.connect() as conn:
        # 2. Cargar solicitudes pendientes reales usando ejecución nativa text()
        query_pendientes = text("""
            SELECT 
                id,
                titulo,
                sector_barrio,
                direccion_referencia,
                estado_actual,
                COALESCE(datos_extra->>'ciudadano', datos_extra->>'nombre', 'No Registrado') AS ciudadano,
                COALESCE(datos_extra->>'documento', datos_extra->>'cedula', 'No Informa') AS cedula,
                COALESCE(datos_extra->>'telefono', 'No Informa') AS telefono,
                fecha_creacion
            FROM public.solicitudes
            WHERE activo = true
              AND estado_actual NOT ILIKE '%visitado%'
              AND estado_actual NOT ILIKE '%anulado%'
              AND estado_actual NOT ILIKE '%limpieza%'
        """)
        result_pend = conn.execute(query_pendientes)
        df_pendientes = pd.DataFrame(result_pend.fetchall(), columns=result_pend.keys())
        print(f"📋 Total de solicitudes pendientes cargadas: {len(df_pendientes)}")

        # 3. Cargar el universo consolidado de RUFEs y personas censadas
        query_rufes = text("""
            SELECT DISTINCT
                r.id AS registro_id,
                COALESCE(r.titulo, 'RUFE RDE-' || r.numero_rufe) AS titulo_rufe,
                r.sector_barrio AS barrio_rufe,
                COALESCE(r.direccion_referencia, rf.direccion_predio, r.sector_barrio) AS direccion_rufe,
                COALESCE(r.datos_extra->>'rufe', r.datos_extra->>'numero_formulario', r.numero_rufe::text) AS num_rufe,
                COALESCE(p.nombre_completo, r.datos_extra->>'ciudadano', r.datos_extra->>'nombre', 'No Registrado') AS ciudadano_rufe,
                COALESCE(p.documento_identidad, r.datos_extra->>'documento', r.datos_extra->>'cedula', 'No Informa') AS cedula_rufe,
                COALESCE(p.telefono, r.datos_extra->>'telefono', 'No Informa') AS telefono_rufe
            FROM public.rufes r
            LEFT JOIN public.rufe_formularios rf ON r.id = rf.rufe_id
            LEFT JOIN public.rufe_personas p ON p.rufe_formulario_id = rf.id
            WHERE r.activo = true
        """)
        result_rufes = conn.execute(query_rufes)
        df_rufes = pd.DataFrame(result_rufes.fetchall(), columns=result_rufes.keys())
        print(f"🗂️ Total de registros en RUFEs y personas censadas: {len(df_rufes)}")

    # 4. Validar fila por fila aplicando la jerarquía estricta
    verdaderos_pendientes = []
    atendidos_count = 0

    print("🔍 Analizando y cruzando registro por registro...")
    for idx, row in df_pendientes.iterrows():
        s_ciudadano = str(row['ciudadano']).strip().upper()
        s_cedula = str(row['cedula']).strip()
        s_telefono = str(row['telefono']).strip()
        s_direccion = str(row['direccion_referencia']).strip().upper()

        encontrado = False

        # Criterio 1: Cédula válida (mínimo 5 dígitos, excluyendo ceros o 'No Informa')
        if s_cedula not in ['No Informa', '0', ''] and len(s_cedula) >= 5:
            if not df_rufes[df_rufes['cedula_rufe'] == s_cedula].empty:
                encontrado = True

        # Criterio 2: Teléfono válido (mínimo 7 dígitos, excluyendo 'No Informa' / 'No registra')
        if not encontrado and s_telefono not in ['No Informa', 'N/A', ''] and 'registra' not in s_telefono.lower() and len(s_telefono) >= 7:
            if not df_rufes[df_rufes['telefono_rufe'] == s_telefono].empty:
                encontrado = True

        # Criterio 3: Nombre de ciudadano estricto
        if not encontrado and s_ciudadano not in ['NO REGISTRADO', 'SIN NOMBRE'] and len(s_ciudadano) >= 4:
            if not df_rufes[df_rufes['ciudadano_rufe'].str.upper().str.strip() == s_ciudadano].empty:
                encontrado = True

        # Criterio 4 (Último caso): Dirección exacta o muy similar
        if not encontrado and s_direccion not in ['NAN', '', 'SIN DIRECCION'] and len(s_direccion) >= 6:
            if not df_rufes[df_rufes['direccion_rufe'].str.upper().str.strip() == s_direccion].empty:
                encontrado = True

        if encontrado:
            atendidos_count += 1
        else:
            verdaderos_pendientes.append(row)

    # 5. Generar archivo CSV acumulativo con los verdaderos pendientes
    df_resultado = pd.DataFrame(verdaderos_pendientes)
    output_filename = "pendientes_reales_verificados.csv"
    df_resultado.to_csv(output_filename, index=False, encoding='utf-8-sig', sep=';')

    print("\n" + "="*50)
    print("🎯 AUDITORÍA FORENSE FINALIZADA")
    print(f"📊 Solicitudes analizadas: {len(df_pendientes)}")
    print(f"✅ Falsos pendientes descartados (Ya tenían RUFE): {atendidos_count}")
    print(f"🚨 Pendientes reales confirmados por visitar: {len(df_resultado)}")
    print(f"💾 Archivo exportado exitosamente: {output_filename}")
    print("="*50)

if __name__ == "__main__":
    ejecutar_auditoria()
