#!/usr/bin/env python3
"""
Genera el listado completo del barrio Pizarro con la mayor información posible.
Exporta a CSV y Excel.
"""

import psycopg2
from psycopg2.extras import RealDictCursor
import csv
import pandas as pd
from datetime import datetime

DB_CONFIG = {
    'host': '35.239.228.238',
    'port': 5432,
    'database': 'comunidad_db',
    'user': 'admin_comunidad',
    'password': 'TuPasswordSegura2026!'
}

FECHA = datetime.now().strftime("%Y%m%d_%H%M%S")
ARCHIVO_CSV = f'LISTADO_PIZARRO_{FECHA}.csv'
ARCHIVO_EXCEL = f'LISTADO_PIZARRO_{FECHA}.xlsx'


def limpiar_fechas(df):
    """Convierte columnas datetime con timezone a timezone-naive."""
    for col in df.columns:
        if df[col].dtype == 'object':
            # Verificar si contiene datetimes
            try:
                sample = df[col].dropna().iloc[0] if len(df[col].dropna()) > 0 else None
                if sample and hasattr(sample, 'tzinfo') and sample.tzinfo is not None:
                    df[col] = df[col].dt.tz_localize(None)
            except:
                pass
    return df


def main():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    print("="*60)
    print("GENERANDO LISTADO DE PIZARRO")
    print("="*60)
    
    cur.execute("""
        SELECT 
            r.id,
            r.titulo,
            tr.codigo AS tipo_registro,
            r.estado_actual,
            
            COALESCE(r.datos_extra->>'ciudadano', '') AS ciudadano,
            COALESCE(r.datos_extra->>'cedula', '') AS cedula,
            COALESCE(r.datos_extra->>'telefono', '') AS telefono,
            COALESCE(r.datos_extra->>'celular', '') AS celular,
            COALESCE(r.datos_extra->>'genero', '') AS genero,
            COALESCE(r.datos_extra->>'fecha_nacimiento', '') AS fecha_nacimiento,
            COALESCE(r.datos_extra->>'estado_civil', '') AS estado_civil,
            
            COALESCE(r.sector_barrio, '') AS barrio,
            COALESCE(r.direccion_referencia, '') AS direccion,
            COALESCE(r.comuna::TEXT, '') AS comuna,
            COALESCE(r.datos_extra->>'zona', '') AS zona,
            
            COALESCE(r.datos_extra->>'rufe', '') AS rufe,
            COALESCE(r.datos_extra->>'rufe_asociado', '') AS rufe_asociado,
            COALESCE(r.datos_extra->>'numero_formulario', '') AS numero_formulario,
            COALESCE(r.datos_extra->>'fecha_rufe', '') AS fecha_rufe,
            
            COALESCE(r.datos_extra->>'prioridad', '') AS prioridad,
            COALESCE(r.datos_extra->>'nivel_riesgo_tecnico', '') AS nivel_riesgo,
            COALESCE(r.datos_extra->>'habitabilidad_tecnica', '') AS habitabilidad,
            COALESCE(r.datos_extra->>'tipo_vivienda', '') AS tipo_vivienda,
            COALESCE(r.datos_extra->>'forma_tenencia', '') AS forma_tenencia,
            COALESCE(r.datos_extra->>'estado_bien', '') AS estado_bien,
            COALESCE(r.datos_extra->>'estrato', '') AS estrato,
            
            COALESCE(r.datos_extra->>'total_personas', '') AS total_personas,
            COALESCE(r.datos_extra->>'nucleo_familiar', '') AS nucleo_familiar,
            COALESCE(r.datos_extra->>'personas_detalle', '') AS personas_detalle,
            COALESCE(r.datos_extra->>'animales', '') AS animales,
            COALESCE(r.datos_extra->>'observaciones_animales', '') AS observaciones_animales,
            
            COALESCE(r.descripcion_detallada, '') AS descripcion,
            COALESCE(r.datos_extra->>'observaciones', '') AS observaciones,
            COALESCE(r.datos_extra->>'observacion_jefatura', '') AS observacion_jefatura,
            
            COALESCE(r.datos_extra->>'ingeniero', '') AS ingeniero,
            COALESCE(r.datos_extra->>'ingeniero_evaluador', '') AS ingeniero_evaluador,
            
            r.fecha_creacion
            
        FROM reportes_comunitarios r
        LEFT JOIN tipo_registro tr ON r.tipo_registro_id = tr.id
        WHERE r.sector_barrio ILIKE '%pizarro%'
          AND (r.es_duplicado = FALSE OR r.es_duplicado IS NULL)
        ORDER BY 
            CASE 
                WHEN r.estado_actual LIKE '%Alta%' THEN 1
                WHEN r.estado_actual LIKE '%Media%' THEN 2
                WHEN r.estado_actual LIKE '%Baja%' THEN 3
                WHEN r.estado_actual = 'PENDIENTE' THEN 4
                ELSE 5
            END,
            r.sector_barrio,
            r.datos_extra->>'ciudadano'
    """)
    
    registros = cur.fetchall()
    print(f"\n📊 Total registros: {len(registros)}")
    
    if not registros:
        print("❌ No hay registros en Pizarro")
        return
    
    # 1. Exportar a CSV
    with open(ARCHIVO_CSV, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=registros[0].keys())
        writer.writeheader()
        writer.writerows(registros)
    print(f"✅ CSV: {ARCHIVO_CSV}")
    
    # 2. Convertir a DataFrame
    df = pd.DataFrame(registros)
    
    # Convertir fecha_creacion a string (sin timezone)
    if 'fecha_creacion' in df.columns:
        df['fecha_creacion'] = df['fecha_creacion'].astype(str)
    
    # 3. Exportar a Excel con formato
    with pd.ExcelWriter(ARCHIVO_EXCEL, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Pizarro', index=False)
        
        # Ajustar ancho de columnas
        worksheet = writer.sheets['Pizarro']
        for i, column in enumerate(df.columns, 1):
            column_length = max(df[column].astype(str).map(len).max(), len(column))
            col_letter = chr(64 + i) if i <= 26 else 'A' + chr(64 + i - 26)
            worksheet.column_dimensions[col_letter].width = min(column_length + 2, 50)
    
    print(f"✅ Excel: {ARCHIVO_EXCEL}")
    
    # 4. Estadísticas
    print("\n" + "="*60)
    print("ESTADISTICAS")
    print("="*60)
    
    print(f"\n📊 Total registros: {len(registros)}")
    
    print("\n   Por estado:")
    estados = df['estado_actual'].value_counts()
    for est, total in estados.items():
        print(f"      {est:55} | {total}")
    
    print("\n   Por tipo:")
    tipos = df['tipo_registro'].value_counts()
    for tipo, total in tipos.items():
        print(f"      {tipo:15} | {total}")
    
    con_tel = df[df['telefono'].astype(str).str.strip() != ''].shape[0]
    print(f"\n   📞 Con teléfono: {con_tel}/{len(registros)}")
    
    con_cedula = df[df['cedula'].astype(str).str.strip() != ''].shape[0]
    print(f"   🆔 Con cédula: {con_cedula}/{len(registros)}")
    
    con_rufe = df[(df['rufe'].astype(str).str.strip() != '') & (df['rufe'] != 'Sin RUFE') & (df['rufe'] != '0')].shape[0]
    print(f"   📋 Con RUFE: {con_rufe}/{len(registros)}")
    
    conn.close()
    
    print(f"\n🎉 Listado generado exitosamente")
    print(f"📄 CSV: {ARCHIVO_CSV}")
    print(f"📄 Excel: {ARCHIVO_EXCEL}")
    
    import os
    os.system(f'open "{ARCHIVO_EXCEL}"')


if __name__ == '__main__':
    main()
