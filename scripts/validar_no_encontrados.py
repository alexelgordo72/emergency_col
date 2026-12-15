#!/usr/bin/env python3
"""
Validación flexible para registros NO encontrados.
Usa múltiples estrategias de búsqueda.
"""

import re
import csv
import unicodedata
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime

ARCHIVO_ENTRADA = 'no_encontrados.csv'
ARCHIVO_SALIDA = f'no_encontrados_validados_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'

DB_CONFIG = {
    'host': '35.239.228.238',
    'port': 5432,
    'database': 'comunidad_db',
    'user': 'alejandra',
    'password': 'Ab123456*'
}

def normalizar(texto):
    if not texto:
        return ''
    texto = unicodedata.normalize('NFD', str(texto))
    texto = ''.join(c for c in texto if unicodedata.category(c) != 'Mn')
    return texto.upper().strip()

def limpiar_numero(numero):
    """Quita puntos, espacios y guiones de un número."""
    if not numero:
        return ''
    return re.sub(r'[\s\.\-]', '', str(numero))


def buscar_flexible(conn, persona):
    resultado = {
        'encontrado': False, 'estrategia': '',
        'nombre_bd': '', 'cedula_bd': '', 'telefono_bd': '',
        'estado_bd': '', 'rufe_bd': '', 'barrio_bd': '',
        'direccion_bd': ''
    }
    
    cur = conn.cursor(cursor_factory=RealDictCursor)
    nombre = persona.get('nombre_drive', '').strip()
    cedula = persona.get('cedula_drive', '').strip()
    telefono = persona.get('telefono_drive', '').strip()
    
    try:
        # Estrategia 1: Cédula (limpiando puntos, espacios, guiones)
        if cedula:
            cedula_limpia = limpiar_numero(cedula)
            if len(cedula_limpia) >= 6:
                cur.execute("""
                    SELECT titulo, estado_actual,
                        datos_extra->>'rufe' AS rufe,
                        datos_extra->>'ciudadano' AS ciudadano,
                        datos_extra->>'telefono' AS telefono,
                        datos_extra->>'cedula' AS cedula,
                        sector_barrio, direccion_referencia
                    FROM reportes_comunitarios
                    WHERE REPLACE(REPLACE(REPLACE(COALESCE(datos_extra->>'cedula', ''), '.', ''), ' ', ''), '-', '') 
                          = %s
                    LIMIT 1
                """, (cedula_limpia,))
                row = cur.fetchone()
                if row:
                    resultado.update({
                        'encontrado': True, 'estrategia': 'cédula exacta',
                        'nombre_bd': row['ciudadano'] or '',
                        'cedula_bd': row['cedula'] or '',
                        'telefono_bd': row['telefono'] or '',
                        'estado_bd': row['estado_actual'] or '',
                        'rufe_bd': row['rufe'] or '',
                        'barrio_bd': row['sector_barrio'] or '',
                        'direccion_bd': row['direccion_referencia'] or ''
                    })
                    return resultado
        
        # Estrategia 2: Teléfono (limpiando)
        if telefono:
            tel_limpio = limpiar_numero(telefono)
            if len(tel_limpio) >= 7:
                cur.execute("""
                    SELECT titulo, estado_actual,
                        datos_extra->>'rufe' AS rufe,
                        datos_extra->>'ciudadano' AS ciudadano,
                        datos_extra->>'telefono' AS telefono,
                        datos_extra->>'cedula' AS cedula,
                        sector_barrio, direccion_referencia
                    FROM reportes_comunitarios
                    WHERE REPLACE(REPLACE(REPLACE(COALESCE(datos_extra->>'telefono', ''), ' ', ''), '-', ''), '.', '') 
                          = %s
                    LIMIT 1
                """, (tel_limpio,))
                row = cur.fetchone()
                if row:
                    resultado.update({
                        'encontrado': True, 'estrategia': 'teléfono exacto',
                        'nombre_bd': row['ciudadano'] or '',
                        'cedula_bd': row['cedula'] or '',
                        'telefono_bd': row['telefono'] or '',
                        'estado_bd': row['estado_actual'] or '',
                        'rufe_bd': row['rufe'] or '',
                        'barrio_bd': row['sector_barrio'] or '',
                        'direccion_bd': row['direccion_referencia'] or ''
                    })
                    return resultado
        
        # Estrategia 3: Nombre por palabra clave
        if nombre:
            palabras = [p for p in nombre.split() if len(p) >= 4]
            palabras_ordenadas = sorted(palabras, key=len, reverse=True)
            
            for palabra in palabras_ordenadas[:3]:
                palabra_norm = normalizar(palabra)
                if len(palabra_norm) < 4:
                    continue
                cur.execute("""
                    SELECT titulo, estado_actual,
                        datos_extra->>'rufe' AS rufe,
                        datos_extra->>'ciudadano' AS ciudadano,
                        datos_extra->>'telefono' AS telefono,
                        datos_extra->>'cedula' AS cedula,
                        sector_barrio, direccion_referencia
                    FROM reportes_comunitarios
                    WHERE UPPER(TRANSLATE(COALESCE(datos_extra->>'ciudadano', ''), 'áéíóúÁÉÍÓÚñÑ', 'aeiouAEIOUnN')) 
                          LIKE %s
                    LIMIT 1
                """, (f'%{palabra_norm}%',))
                row = cur.fetchone()
                if row:
                    resultado.update({
                        'encontrado': True, 'estrategia': f'nombre ({palabra})',
                        'nombre_bd': row['ciudadano'] or '',
                        'cedula_bd': row['cedula'] or '',
                        'telefono_bd': row['telefono'] or '',
                        'estado_bd': row['estado_actual'] or '',
                        'rufe_bd': row['rufe'] or '',
                        'barrio_bd': row['sector_barrio'] or '',
                        'direccion_bd': row['direccion_referencia'] or ''
                    })
                    return resultado
        
        # Estrategia 4: rufe_personas
        if cedula or nombre:
            cedula_query = '%XX%'
            if cedula:
                cedula_limpia = limpiar_numero(cedula)
                cedula_query = f'%{cedula_limpia}%'
            
            nombre_query = '%XX%'
            if nombre:
                palabras_nombre = normalizar(nombre).split()
                if palabras_nombre:
                    nombre_query = f'%{palabras_nombre[0]}%'
            
            cur.execute("""
                SELECT rp.nombre_completo AS ciudadano, 
                       rp.documento_identidad AS cedula,
                       rp.telefono, 
                       rf.numero_formulario AS rufe
                FROM rufe_personas rp
                LEFT JOIN rufe_formularios rf ON rp.rufe_formulario_id = rf.id
                WHERE rp.documento_identidad LIKE %s
                   OR UPPER(TRANSLATE(COALESCE(rp.nombre_completo, ''), 'áéíóúÁÉÍÓÚñÑ', 'aeiouAEIOUnN')) LIKE %s
                LIMIT 1
            """, (cedula_query, nombre_query))
            row = cur.fetchone()
            if row:
                resultado.update({
                    'encontrado': True, 'estrategia': 'rufe_personas',
                    'nombre_bd': row['ciudadano'] or '',
                    'cedula_bd': row['cedula'] or '',
                    'telefono_bd': row['telefono'] or '',
                    'rufe_bd': row['rufe'] or '',
                    'estado_bd': 'Encontrado en rufe_personas'
                })
                return resultado
    
    except Exception as e:
        print(f"⚠️ Error: {e}")
    finally:
        cur.close()
    
    return resultado


def main():
    print("="*60)
    print("VALIDACIÓN FLEXIBLE DE NO ENCONTRADOS")
    print("="*60)
    
    with open(ARCHIVO_ENTRADA, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        personas = list(reader)
    
    print(f"\n📊 Total a validar: {len(personas)}")
    
    print(f"\n🔌 Conectando a {DB_CONFIG['host']}...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("✅ Conexión exitosa")
    except Exception as e:
        print(f"❌ Error de conexión: {e}")
        return
    
    print("\n🔎 Aplicando búsqueda flexible...")
    resultados = []
    encontrados_nuevos = 0
    
    for i, persona in enumerate(personas, 1):
        if i % 20 == 0:
            print(f"   Procesados: {i}/{len(personas)}")
        
        busqueda = buscar_flexible(conn, persona)
        
        resultado = {
            'nombre_drive': persona.get('nombre_drive', ''),
            'cedula_drive': persona.get('cedula_drive', ''),
            'telefono_drive': persona.get('telefono_drive', ''),
            'direccion_drive': persona.get('direccion_drive', ''),
            'encontrado_ahora': 'SÍ' if busqueda['encontrado'] else 'NO',
            'estrategia': busqueda['estrategia'],
            'nombre_bd': busqueda['nombre_bd'],
            'cedula_bd': busqueda['cedula_bd'],
            'telefono_bd': busqueda['telefono_bd'],
            'estado_bd': busqueda['estado_bd'],
            'rufe_bd': busqueda['rufe_bd'],
            'barrio_bd': busqueda['barrio_bd'],
            'direccion_bd': busqueda['direccion_bd'],
        }
        resultados.append(resultado)
        
        if busqueda['encontrado']:
            encontrados_nuevos += 1
            print(f"   ✅ {persona.get('nombre_drive', 'Sin nombre')[:40]} → {busqueda['estrategia']}")
    
    conn.close()
    
    print(f"\n💾 Exportando a {ARCHIVO_SALIDA}...")
    with open(ARCHIVO_SALIDA, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=resultados[0].keys())
        writer.writeheader()
        writer.writerows(resultados)
    
    print("\n" + "="*60)
    print("📊 RESUMEN")
    print("="*60)
    print(f"   Total validados: {len(personas)}")
    print(f"   ✅ Nuevos encontrados: {encontrados_nuevos}")
    print(f"   ❌ Aún sin encontrar: {len(personas) - encontrados_nuevos}")
    print(f"   📄 CSV: {ARCHIVO_SALIDA}")


if __name__ == '__main__':
    main()
