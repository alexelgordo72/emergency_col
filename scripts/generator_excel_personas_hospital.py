#!/usr/bin/env python3
"""
Genera el Excel consolidado de PERSONAS para el Hospital.
- Para RUFEs: trae TODAS las personas de rufe_personas (deduplicadas por cédula).
- Para SOLICITUDES: trae al ciudadano de reportes_comunitarios.
- Una fila por persona única.
- ORDENADO por RUFE (agrupado) y dentro por Jefe de Hogar.
- Usa el RUFE del reporte (no el numero_formulario).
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
    print("GENERANDO EXCEL DE PERSONAS PARA EL HOSPITAL (v4 - DEDUPLICADO)")
    print("="*60)

    cur.execute("""
        WITH personas_rufe AS (
            -- Personas de RUFEs, deduplicadas por cédula dentro de cada formulario
            SELECT DISTINCT ON (rf.id, rp.documento_identidad)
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
                CAST(
                    CASE
                        WHEN r.datos_extra->>'rufe' ~ '^[0-9]+$'
                        THEN LPAD(r.datos_extra->>'rufe', 6, '0')
                        ELSE 'ZZZZZZ'
                    END AS TEXT
                ) AS orden_rufe,
                CAST(1 AS INTEGER) AS orden_tipo
            FROM reportes_comunitarios r
            JOIN tipo_registro tr ON r.tipo_registro_id = tr.id
            JOIN rufe_formularios rf ON r.id = rf.reporte_id
            JOIN rufe_personas rp ON rf.id = rp.rufe_formulario_id
            WHERE tr.codigo = 'RUFE'
              AND (r.es_duplicado = FALSE OR r.es_duplicado IS NULL)
              AND r.datos_extra->>'rufe' IS NOT NULL
              AND r.datos_extra->>'rufe' != '0'
              AND r.datos_extra->>'rufe' != 'Sin RUFE'
              AND rp.documento_identidad IS NOT NULL
              AND rp.documento_identidad != ''
            ORDER BY
                rf.id,
                rp.documento_identidad,
                rp.es_jefe_hogar DESC NULLS LAST,
                (CASE WHEN rp.edad IS NOT NULL THEN 1 ELSE 0 END) DESC,
                (CASE WHEN rp.parentesco IS NOT NULL AND rp.parentesco != '' THEN 1 ELSE 0 END) DESC,
                (CASE WHEN rp.telefono IS NOT NULL AND rp.telefono != '' THEN 1 ELSE 0 END) DESC,
                rp.id ASC
        ),
        personas_solicitud AS (
            -- Ciudadanos de SOLICITUDES (sin RUFE)
            SELECT
                CAST(COALESCE(r.datos_extra->>'ciudadano', 'Sin nombre') AS TEXT) AS nombre_persona,
                CAST(COALESCE(r.datos_extra->>'cedula', '') AS TEXT) AS cedula_persona,
                CAST(COALESCE(r.datos_extra->>'telefono', '') AS TEXT) AS telefono_persona,
                CAST(COALESCE(r.datos_extra->>'genero', '') AS TEXT) AS genero_persona,
                CAST(NULL AS INTEGER) AS edad_persona,
                CAST(NULL AS TEXT) AS parentesco,
                CAST(FALSE AS BOOLEAN) AS es_jefe_hogar,
                r.id AS reporte_id,
                r.titulo,
                r.estado_actual,
                r.sector_barrio,
                r.direccion_referencia,
                r.datos_extra->>'rufe' AS rufe,
                r.datos_extra->>'prioridad' AS prioridad,
                r.datos_extra->>'observacion_jefatura' AS observacion_jefatura,
                CAST(NULL AS TEXT) AS numero_formulario,
                CAST(NULL AS TEXT) AS corregimiento,
                r.descripcion_detallada AS observaciones_evaluador,
                tr.codigo AS tipo_registro,
                r.fecha_creacion,
                r.ultima_actualizacion,
                CAST(COALESCE(r.sector_barrio, 'ZZZZZZ') AS TEXT) AS orden_rufe,
                CAST(2 AS INTEGER) AS orden_tipo
            FROM reportes_comunitarios r
            JOIN tipo_registro tr ON r.tipo_registro_id = tr.id
            WHERE tr.codigo = 'SOLICITUD'
              AND (r.es_duplicado = FALSE OR r.es_duplicado IS NULL)
              AND r.datos_extra->>'ciudadano' IS NOT NULL
              AND r.datos_extra->>'ciudadano' != ''
              AND r.datos_extra->>'ciudadano' != 'Sin Nombre'
        )
        SELECT
            nombre_persona,
            cedula_persona,
            telefono_persona,
            genero_persona,
            edad_persona,
            parentesco,
            es_jefe_hogar,
            reporte_id,
            titulo,
            estado_actual,
            sector_barrio,
            direccion_referencia,
            rufe,
            prioridad,
            observacion_jefatura,
            numero_formulario,
            corregimiento,
            observaciones_evaluador,
            tipo_registro,
            fecha_creacion,
            ultima_actualizacion,
            orden_rufe,
            orden_tipo
        FROM personas_rufe
        UNION ALL
        SELECT
            nombre_persona,
            cedula_persona,
            telefono_persona,
            genero_persona,
            edad_persona,
            parentesco,
            es_jefe_hogar,
            reporte_id,
            titulo,
            estado_actual,
            sector_barrio,
            direccion_referencia,
            rufe,
            prioridad,
            observacion_jefatura,
            numero_formulario,
            corregimiento,
            observaciones_evaluador,
            tipo_registro,
            fecha_creacion,
            ultima_actualizacion,
            orden_rufe,
            orden_tipo
        FROM personas_solicitud
        ORDER BY
            orden_tipo ASC,
            orden_rufe ASC,
            es_jefe_hogar DESC,
            nombre_persona ASC
    """)

    personas = cur.fetchall()
    print(f"\n{len(personas)} personas únicas encontradas.")

    if not personas:
        print("X No se encontraron personas.")
        return

    df = pd.DataFrame(personas)
    df = df.fillna('')
    df = df.drop(columns=['orden_rufe', 'orden_tipo'], errors='ignore')

    for col in ['fecha_creacion', 'ultima_actualizacion']:
        if col in df.columns:
            df[col] = df[col].astype(str).str.replace('+00:00', '')

    with pd.ExcelWriter(ARCHIVO_EXCEL, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Personas', index=False)
        worksheet = writer.sheets['Personas']
        for i, column in enumerate(df.columns, 1):
            column_length = max(df[column].astype(str).map(len).max(), len(column))
            col_letter = chr(64 + i) if i <= 26 else 'A' + chr(64 + i - 26)
            worksheet.column_dimensions[col_letter].width = min(column_length + 2, 50)

    print(f"\nExcel generado: {ARCHIVO_EXCEL}")
    os.system(f'open "{ARCHIVO_EXCEL}"')
    conn.close()

if __name__ == '__main__':
    main()
