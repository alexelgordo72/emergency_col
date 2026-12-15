#!/usr/bin/env python3
"""
Genera el Excel consolidado para el Hospital.
- Una fila por RUFE (vivienda).
- Trae los datos del Jefe de Hogar (o el primer miembro si no hay jefe marcado).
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
ARCHIVO_EXCEL = f'LISTADO_HOSPITAL_{FECHA}.xlsx'

def main():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)

    print("="*60)
    print("GENERANDO EXCEL CONSOLIDADO PARA EL HOSPITAL (v2)")
    print("="*60)

    # Consulta principal: RUFEs (viviendas) con sus personas
    # Usamos DISTINCT ON (r.id) para asegurar una sola fila por reporte.
    # El ORDER BY interno prioriza al jefe de hogar (es_jefe_hogar DESC) y luego por id.
    cur.execute("""
        SELECT DISTINCT ON (r.id)
            -- Datos del Reporte
            r.id AS reporte_id,
            r.titulo,
            r.estado_actual,
            r.sector_barrio,
            r.direccion_referencia,
            r.datos_extra->>'rufe' AS rufe,
            r.datos_extra->>'prioridad' AS prioridad,
            r.datos_extra->>'observacion_jefatura' AS observacion_jefatura,
            r.datos_extra->>'personas_detalle' AS personas_detalle,
            
            -- Datos del Formulario RUFE
            rf.numero_formulario,
            rf.corregimiento,
            rf.observaciones_evaluador,
            
            -- Datos de la Persona (Jefe de Hogar o primer miembro)
            rp.nombre_completo AS jefe_nombre,
            rp.documento_identidad AS jefe_cedula,
            rp.telefono AS jefe_telefono,
            rp.sexo AS jefe_sexo,
            rp.edad AS jefe_edad,
            
            -- Fechas
            r.fecha_creacion,
            r.ultima_actualizacion
            
        FROM reportes_comunitarios r
        JOIN tipo_registro tr ON r.tipo_registro_id = tr.id
        LEFT JOIN rufe_formularios rf ON r.id = rf.reporte_id
        LEFT JOIN rufe_personas rp ON rf.id = rp.rufe_formulario_id
        WHERE tr.codigo = 'RUFE'
          AND (r.es_duplicado = FALSE OR r.es_duplicado IS NULL)
          AND r.datos_extra->>'rufe' IS NOT NULL
          AND r.datos_extra->>'rufe' != '0'
          AND r.datos_extra->>'rufe' != 'Sin RUFE'
        ORDER BY 
            r.id, -- Necesario para DISTINCT ON
            rp.es_jefe_hogar DESC NULLS LAST, -- Prioriza jefe de hogar
            rp.id ASC -- Si hay varios, toma el primero
    """)

    registros = cur.fetchall()
    print(f"\n📊 Total RUFEs encontrados: {len(registros)}")

    if not registros:
        print("❌ No se encontraron RUFEs válidos.")
        return

    # Convertir a DataFrame
    df = pd.DataFrame(registros)

    # Rellenar valores nulos con cadena vacía para evitar errores de tipo
    df = df.fillna('')

    # Convertir fechas a string sin timezone
    for col in ['fecha_creacion', 'ultima_actualizacion']:
        if col in df.columns:
            df[col] = df[col].astype(str).str.replace('+00:00', '')

    # Exportar a Excel
    with pd.ExcelWriter(ARCHIVO_EXCEL, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Hospital', index=False)

        # Ajustar ancho de columnas
        worksheet = writer.sheets['Hospital']
        for i, column in enumerate(df.columns, 1):
            column_length = max(df[column].astype(str).map(len).max(), len(column))
            col_letter = chr(64 + i) if i <= 26 else 'A' + chr(64 + i - 26)
            worksheet.column_dimensions[col_letter].width = min(column_length + 2, 50)

    print(f"✅ Excel generado: {ARCHIVO_EXCEL}")

    # Abrir Excel
    os.system(f'open "{ARCHIVO_EXCEL}"')

    conn.close()

if __name__ == '__main__':
    main()
