#!/usr/bin/env python3
"""
Genera el Excel consolidado de PERSONAS para el Hospital.
- Para RUFEs: trae TODAS las personas de rufe_personas.
- Para SOLICITUDES: trae al ciudadano de reportes_comunitarios.
- Una fila por persona.
- ORDENADO por RUFE (agrupado) y dentro por Jefe de Hogar.
"""
import psycopg2
from psycopg2.extras import RealDictCursor
import pandas as pd
from datetime import datetime
import os

DB_CONFIG = {
    'host': '35.239.228.238',
    'port': 5432,
    'database': 'comunidad_db',
    'user': 'admin_comunidad',
    'password': 'TuPasswordSegura2026!'
}

FECHA = datetime.now().strftime("%Y%m%d_%H%M%S")
ARCHIVO_EXCEL = f'LISTADO_PERSONAS_HOSPITAL_{FECHA}.xlsx'

def main():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)

    print("="*60)
    print("GENERANDO EXCEL DE PERSONAS PARA EL HOSPITAL (v2)")
    print("="*60)

    # --- CONSULTA UNIFICADA CON ORDER BY ---
    # Usamos una UNION ALL para combinar RUFEs y SOLICITUDES.
    # Luego ordenamos por RUFE (agrupando) y dentro por Jefe de Hogar.
    print("\n📊 Extrayendo personas de RUFEs y SOLICITUDES...")
    
    cur.execute("""
        WITH personas_unificadas AS (
            -- PARTE 1: Personas de RUFEs
            SELECT 
                rp.nombre_completo AS nombre_persona,
                rp.documento_identidad AS cedula_persona,
                rp.telefono AS telefono_persona,
                rp.sexo AS genero_persona,
                rp.edad AS edad_persona,
                rp.parentesco AS parentesco,
                rp.es_jefe_hogar AS es_jefe_hogar,
                
                r.id AS reporte_id,
                r.titulo,
                r.estado_actual,
                r.sector_barrio,
                r.direccion_referencia,
                r.datos_extra->>'rufe' AS rufe,
                r.datos_extra->>'prioridad' AS prioridad,
                r.datos_extra->>'observacion_jefatura' AS observacion_jefatura,
                rf.numero_formulario,
                rf.corregimiento,
                rf.observaciones_evaluador,
                tr.codigo AS tipo_registro,
                
                r.fecha_creacion,
                r.ultima_actualizacion,
                
                -- Para ordenar: si es RUFE, usar el número; si no, usar el barrio
                COALESCE(r.datos_extra->>'rufe', 'ZZZZ') AS orden_rufe,
                1 AS orden_tipo -- RUFEs primero
            FROM reportes_comunitarios r
            JOIN tipo_registro tr ON r.tipo_registro_id = tr.id
            JOIN rufe_formularios rf ON r.id = rf.reporte_id
            JOIN rufe_personas rp ON rf.id = rp.rufe_formulario_id
            WHERE tr.codigo = 'RUFE'
              AND (r.es_duplicado = FALSE OR r.es_duplicado IS NULL)
              AND r.datos_extra->>'rufe' IS NOT NULL
              AND r.datos_extra->>'rufe' != '0'
              AND r.datos_extra->>'rufe' != 'Sin RUFE'
            
            UNION ALL
            
            -- PARTE 2: Ciudadanos de SOLICITUDES
            SELECT 
                COALESCE(r.datos_extra->>'ciudadano', 'Sin nombre') AS nombre_persona,
                COALESCE(r.datos_extra->>'cedula', '') AS cedula_persona,
                COALESCE(r.datos_extra->>'telefono', '') AS telefono_persona,
                COALESCE(r.datos_extra->>'genero', '') AS genero_persona,
                NULL AS edad_persona,
                NULL AS parentesco,
                FALSE AS es_jefe_hogar,
                
                r.id AS reporte_id,
                r.titulo,
                r.estado_actual,
                r.sector_barrio,
                r.direccion_referencia,
                r.datos_extra->>'rufe' AS rufe,
                r.datos_extra->>'prioridad' AS prioridad,
                r.datos_extra->>'observacion_jefatura' AS observacion_jefatura,
                NULL AS numero_formulario,
                NULL AS corregimiento,
                r.descripcion_detallada AS observaciones_evaluador,
                tr.codigo AS tipo_registro,
                
                r.fecha_creacion,
                r.ultima_actualizacion,
                
                COALESCE(r.sector_barrio, 'ZZZZ') AS orden_rufe,
                2 AS orden_tipo -- Solicitudes después
            FROM reportes_comunitarios r
            JOIN tipo_registro tr ON r.tipo_registro_id = tr.id
            WHERE tr.codigo = 'SOLICITUD'
              AND (r.es_duplicado = FALSE OR r.es_duplicado IS NULL)
              AND r.datos_extra->>'ciudadano' IS NOT NULL
              AND r.datos_extra->>'ciudadano' != ''
              AND r.datos_extra->>'ciudadano' != 'Sin Nombre'
        )
        SELECT * FROM personas_unificadas
        ORDER BY 
            orden_tipo ASC,           -- RUFEs primero (1), luego SOLICITUDES (2)
            orden_rufe ASC,           -- Agrupa por número de RUFE (o barrio para solicitudes)
            es_jefe_hogar DESC,       -- Jefe de hogar primero dentro del grupo
            nombre_persona ASC        -- Luego alfabéticamente
    """)

    personas = cur.fetchall()
    print(f"   ✅ {len(personas)} personas encontradas.")

    if not personas:
        print("❌ No se encontraron personas.")
        return

    # Convertir a DataFrame
    df = pd.DataFrame(personas)
    df = df.fillna('')

    # Eliminar columnas de orden (no son necesarias en el Excel final)
    df = df.drop(columns=['orden_rufe', 'orden_tipo'], errors='ignore')

    # Convertir fechas a string sin timezone
    for col in ['fecha_creacion', 'ultima_actualizacion']:
        if col in df.columns:
            df[col] = df[col].astype(str).str.replace('+00:00', '')

    # Exportar a Excel
    with pd.ExcelWriter(ARCHIVO_EXCEL, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Personas', index=False)

        # Ajustar ancho de columnas
        worksheet = writer.sheets['Personas']
        for i, column in enumerate(df.columns, 1):
            column_length = max(df[column].astype(str).map(len).max(), len(column))
            col_letter = chr(64 + i) if i <= 26 else 'A' + chr(64 + i - 26)
            worksheet.column_dimensions[col_letter].width = min(column_length + 2, 50)

    print(f"\n✅ Excel generado: {ARCHIVO_EXCEL}")

    # Abrir Excel
    os.system(f'open "{ARCHIVO_EXCEL}"')

    conn.close()

if __name__ == '__main__':
    main()
