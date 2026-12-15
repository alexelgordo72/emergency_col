#!/usr/bin/env python3
"""
Auditoría forense del reporte de Pizarro.
Compara los datos del Excel vs la base de datos.
"""

import pandas as pd
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime
import re

ARCHIVO_ENTRADA = 'pizarro_datos.csv'
ARCHIVO_SALIDA = f'AUDITORIA_PIZARRO_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'

DB_CONFIG = {
    'host': '35.239.228.238',
    'port': 5432,
    'database': 'comunidad_db',
    'user': 'alejandra',
    'password': 'Ab123456*'
}

def normalizar(texto):
    if pd.isna(texto) or not texto:
        return ''
    return str(texto).strip().upper()

def normalizar_numero(numero):
    if pd.isna(numero) or not numero:
        return ''
    return ''.join(c for c in str(numero) if c.isdigit())

def limpiar_rufe(rufe):
    if pd.isna(rufe) or not rufe:
        return ''
    match = re.search(r'RUFE\s*#?\s*(\d+)', str(rufe), re.IGNORECASE)
    if match:
        return match.group(1)
    if 'sin rufe' in str(rufe).lower():
        return ''
    return str(rufe).strip()

def consultar_bd_por_rufe(conn, rufe):
    if not rufe:
        return None
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute("""
            SELECT id, titulo, estado_actual,
                datos_extra->>'rufe' AS rufe,
                datos_extra->>'prioridad' AS prioridad,
                direccion_referencia, sector_barrio,
                datos_extra->>'ciudadano' AS ciudadano,
                datos_extra->>'cedula' AS cedula,
                datos_extra->>'telefono' AS telefono,
                datos_extra->>'genero' AS genero,
                datos_extra->>'forma_tenencia' AS forma_tenencia,
                descripcion_detallada,
                fecha_creacion
            FROM reportes_comunitarios
            WHERE datos_extra->>'rufe' = %s
            LIMIT 1
        """, (rufe,))
        return cur.fetchone()
    finally:
        cur.close()

def consultar_bd_por_cedula(conn, cedula):
    if not cedula:
        return None
    cedula_limpia = normalizar_numero(cedula)
    if len(cedula_limpia) < 6:
        return None
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute("""
            SELECT id, titulo, estado_actual,
                datos_extra->>'rufe' AS rufe,
                datos_extra->>'prioridad' AS prioridad,
                direccion_referencia, sector_barrio,
                datos_extra->>'ciudadano' AS ciudadano,
                datos_extra->>'cedula' AS cedula,
                datos_extra->>'telefono' AS telefono,
                datos_extra->>'genero' AS genero,
                datos_extra->>'forma_tenencia' AS forma_tenencia,
                descripcion_detallada,
                fecha_creacion
            FROM reportes_comunitarios
            WHERE REPLACE(REPLACE(REPLACE(COALESCE(datos_extra->>'cedula', ''), '.', ''), ' ', ''), '-', '') = %s
            LIMIT 1
        """, (cedula_limpia,))
        return cur.fetchone()
    finally:
        cur.close()

def consultar_bd_por_nombre(conn, nombre):
    if not nombre or len(str(nombre)) < 4:
        return None
    palabras = [p for p in normalizar(nombre).split() if len(p) >= 4]
    if not palabras:
        return None
    palabra = max(palabras, key=len)
    cur = conn.cursor(cursor_factory=RealDictCursor)
    try:
        cur.execute("""
            SELECT id, titulo, estado_actual,
                datos_extra->>'rufe' AS rufe,
                datos_extra->>'prioridad' AS prioridad,
                direccion_referencia, sector_barrio,
                datos_extra->>'ciudadano' AS ciudadano,
                datos_extra->>'cedula' AS cedula,
                datos_extra->>'telefono' AS telefono,
                datos_extra->>'genero' AS genero,
                datos_extra->>'forma_tenencia' AS forma_tenencia,
                descripcion_detallada,
                fecha_creacion
            FROM reportes_comunitarios
            WHERE UPPER(TRANSLATE(COALESCE(datos_extra->>'ciudadano', ''), 'áéíóúÁÉÍÓÚñÑ', 'aeiouAEIOUnN')) LIKE %s
            LIMIT 1
        """, (f'%{palabra}%',))
        return cur.fetchone()
    finally:
        cur.close()

def main():
    print("="*60)
    print("AUDITORÍA FORENSE - REPORTE PIZARRO")
    print("="*60)
    
    df = pd.read_csv(ARCHIVO_ENTRADA, encoding='utf-8')
    print(f"\n📊 Total registros: {len(df)}")
    
    print(f"\n🔌 Conectando a BD...")
    conn = psycopg2.connect(**DB_CONFIG)
    print("✅ Conexión exitosa")
    
    print("\n🔍 Auditando registros...")
    resultados = []
    
    for idx, row in df.iterrows():
        titulo = row.get('Título', '')
        estado_excel = row.get('Estado Actual', '')
        rufe_excel = limpiar_rufe(row.get('N° RUFE', ''))
        prioridad_excel = row.get('Prioridad', '')
        direccion_excel = row.get('Dirección', '')
        barrio_excel = row.get('Barrio / Sector', '')
        ciudadano_excel = row.get('Ciudadano (Jefe de Hogar)', '')
        cedula_excel = row.get('Cédula', '')
        telefono_excel = row.get('Teléfono', '')
        genero_excel = row.get('Género', '')
        
        bd_data = None
        metodo_busqueda = ''
        
        if rufe_excel:
            bd_data = consultar_bd_por_rufe(conn, rufe_excel)
            if bd_data:
                metodo_busqueda = f'RUFE {rufe_excel}'
        
        if not bd_data and cedula_excel and str(cedula_excel) != 'No Informa':
            bd_data = consultar_bd_por_cedula(conn, cedula_excel)
            if bd_data:
                metodo_busqueda = f'Cédula {cedula_excel}'
        
        if not bd_data and ciudadano_excel:
            bd_data = consultar_bd_por_nombre(conn, ciudadano_excel)
            if bd_data:
                metodo_busqueda = f'Nombre'
        
        if bd_data:
            discrepancias = []
            
            estado_bd = bd_data.get('estado_actual', '') or ''
            if normalizar(estado_excel) != normalizar(estado_bd):
                discrepancias.append(f"Estado: '{estado_excel}' vs '{estado_bd}'")
            
            rufe_bd = bd_data.get('rufe', '') or ''
            if rufe_excel and str(rufe_excel) != str(rufe_bd):
                discrepancias.append(f"RUFE: '{rufe_excel}' vs '{rufe_bd}'")
            
            prioridad_bd = bd_data.get('prioridad', '') or ''
            if prioridad_excel and normalizar(prioridad_excel) != normalizar(prioridad_bd):
                discrepancias.append(f"Prioridad: '{prioridad_excel}' vs '{prioridad_bd}'")
            
            cedula_bd = bd_data.get('cedula', '') or ''
            if cedula_excel and str(cedula_excel) != 'No Informa':
                if normalizar_numero(cedula_excel) != normalizar_numero(cedula_bd):
                    discrepancias.append(f"Cédula: '{cedula_excel}' vs '{cedula_bd}'")
            
            telefono_bd = bd_data.get('telefono', '') or ''
            if telefono_excel and telefono_excel != 'No Informa' and telefono_bd:
                if normalizar_numero(telefono_excel) != normalizar_numero(telefono_bd):
                    discrepancias.append(f"Teléfono: '{telefono_excel}' vs '{telefono_bd}'")
            
            ciudadano_bd = bd_data.get('ciudadano', '') or ''
            if ciudadano_excel and normalizar(ciudadano_excel) != normalizar(ciudadano_bd):
                discrepancias.append(f"Ciudadano: '{str(ciudadano_excel)[:25]}' vs '{str(ciudadano_bd)[:25]}'")
            
            barrio_bd = bd_data.get('sector_barrio', '') or ''
            if barrio_excel and normalizar(barrio_excel) != normalizar(barrio_bd):
                discrepancias.append(f"Barrio: '{barrio_excel}' vs '{barrio_bd}'")
            
            resultado = {
                'titulo_excel': titulo,
                'rufe_excel': rufe_excel,
                'estado_excel': estado_excel,
                'prioridad_excel': prioridad_excel,
                'barrio_excel': barrio_excel,
                'ciudadano_excel': ciudadano_excel,
                'cedula_excel': cedula_excel,
                'telefono_excel': telefono_excel,
                'genero_excel': genero_excel,
                'encontrado_bd': 'SÍ',
                'metodo_busqueda': metodo_busqueda,
                'rufe_bd': rufe_bd,
                'estado_bd': estado_bd,
                'prioridad_bd': prioridad_bd,
                'barrio_bd': barrio_bd,
                'ciudadano_bd': ciudadano_bd,
                'cedula_bd': cedula_bd,
                'telefono_bd': telefono_bd,
                'total_discrepancias': len(discrepancias),
                'discrepancias': ' | '.join(discrepancias[:3]) if discrepancias else '✅ OK'
            }
        else:
            resultado = {
                'titulo_excel': titulo, 'rufe_excel': rufe_excel,
                'estado_excel': estado_excel, 'prioridad_excel': prioridad_excel,
                'barrio_excel': barrio_excel, 'ciudadano_excel': ciudadano_excel,
                'cedula_excel': cedula_excel, 'telefono_excel': telefono_excel,
                'genero_excel': genero_excel,
                'encontrado_bd': 'NO', 'metodo_busqueda': 'No encontrado',
                'rufe_bd': '', 'estado_bd': '', 'prioridad_bd': '',
                'barrio_bd': '', 'ciudadano_bd': '', 'cedula_bd': '',
                'telefono_bd': '',
                'total_discrepancias': 0,
                'discrepancias': '❌ NO ENCONTRADO'
            }
        
        resultados.append(resultado)
        
        if (idx + 1) % 20 == 0:
            print(f"   Procesados: {idx + 1}/{len(df)}")
    
    conn.close()
    
    df_resultado = pd.DataFrame(resultados)
    
    encontrados = len(df_resultado[df_resultado['encontrado_bd'] == 'SÍ'])
    no_encontrados = len(df_resultado[df_resultado['encontrado_bd'] == 'NO'])
    sin_discrepancias = len(df_resultado[
        (df_resultado['encontrado_bd'] == 'SÍ') & 
        (df_resultado['total_discrepancias'] == 0)
    ])
    con_discrepancias = encontrados - sin_discrepancias
    
    print(f"\n💾 Guardando auditoría...")
    
    with pd.ExcelWriter(ARCHIVO_SALIDA, engine='openpyxl') as writer:
        resumen = pd.DataFrame({
            'Métrica': ['Total registros Excel', 'Encontrados en BD', 'NO encontrados', 
                       '✅ Sin discrepancias', '⚠️ Con discrepancias'],
            'Valor': [len(df), encontrados, no_encontrados, sin_discrepancias, con_discrepancias]
        })
        resumen.to_excel(writer, sheet_name='Resumen', index=False)
        df_resultado.to_excel(writer, sheet_name='Auditoria_Completa', index=False)
        
        df_disc = df_resultado[df_resultado['total_discrepancias'] > 0]
        if len(df_disc) > 0:
            df_disc.to_excel(writer, sheet_name='Con_Discrepancias', index=False)
        
        df_no_enc = df_resultado[df_resultado['encontrado_bd'] == 'NO']
        if len(df_no_enc) > 0:
            df_no_enc.to_excel(writer, sheet_name='No_Encontrados', index=False)
    
    print(f"✅ Guardado: {ARCHIVO_SALIDA}")
    
    print("\n" + "="*60)
    print("📊 RESUMEN")
    print("="*60)
    print(f"   Total Excel: {len(df)}")
    print(f"   ✅ Encontrados: {encontrados}")
    print(f"   ❌ No encontrados: {no_encontrados}")
    print(f"   ✅ Sin discrepancias: {sin_discrepancias}")
    print(f"   ⚠️ Con discrepancias: {con_discrepancias}")

if __name__ == '__main__':
    main()
