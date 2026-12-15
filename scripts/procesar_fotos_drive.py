#!/usr/bin/env python3
"""
Script para procesar nombres de carpetas de Google Drive (Fotos SGRD)
y cruzarlos con la base de datos comunidad_db.
"""

import re
import csv
import unicodedata
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime

# =====================================================
# CONFIGURACIÓN
# =====================================================
ARCHIVO_ENTRADA = 'fotos_estructura_completa.txt'
ARCHIVO_SALIDA = f'reporte_fotos_drive_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'

DB_CONFIG = {
    'host': '35.239.228.238',
    'port': 5432,
    'database': 'comunidad_db',
    'user': 'alejandra',
    'password': 'Ab123456*'
}

# =====================================================
# FUNCIONES DE LIMPIEZA
# =====================================================
def limpiar_texto(texto):
    if not texto:
        return ''
    texto = str(texto).strip()
    texto = re.sub(r'[\/\\]', '', texto)
    texto = re.sub(r'\s+', ' ', texto)
    return texto.strip()

def normalizar_numero(numero):
    if not numero:
        return ''
    return re.sub(r'[\s\.\-]', '', str(numero))

def normalizar_nombre(nombre):
    """Normaliza el nombre para búsqueda (sin tildes, mayúsculas)."""
    if not nombre:
        return ''
    nombre = unicodedata.normalize('NFD', str(nombre))
    nombre = ''.join(c for c in nombre if unicodedata.category(c) != 'Mn')
    return nombre.upper().strip()


# =====================================================
# PARSER DE NOMBRES DE CARPETAS
# =====================================================
def parsear_nombre_carpeta(nombre_carpeta):
    resultado = {
        'carpeta_original': nombre_carpeta,
        'nombre': '',
        'cedula': '',
        'telefono': '',
        'direccion': '',
        'es_direccion': False,
        'es_especial': False
    }
    
    nombre_carpeta = limpiar_texto(nombre_carpeta)
    
    # Ignorar carpetas especiales
    carpetas_especiales = [
        'PRIORIDAD-ALTA', 'PRIORIDAD-MEDIA', 'PRIORIDAD-BAJA',
        'Reporte imagenes', 'Afectadas del sismo',
        'En el polideportivo', 'Le habla', 'Hogar Osito',
        'Beneficiariis del futuro', 'Casita Encantada',
        'Casa de', 'Casa Omar', 'Casa Rosalba'
    ]
    for especial in carpetas_especiales:
        if especial.lower() in nombre_carpeta.lower():
            resultado['es_especial'] = True
            return resultado
    
    # Detectar si es solo fecha (carpeta contenedora)
    if re.match(r'^\d{2}[\-\/]\d{2}[\-\/]\d{4}$', nombre_carpeta.replace('／', '/')):
        resultado['es_especial'] = True
        return resultado
    
    # Detectar si es solo dirección
    if re.match(r'^(calle|carrera|cra|cr|av|avenida|km|corregimiento|barrio)\s', nombre_carpeta, re.IGNORECASE):
        # Pero verificar que no tenga cédula o teléfono
        if not re.search(r'\b(?:CC|Cc|cc|Cel|cel)\b', nombre_carpeta):
            resultado['es_direccion'] = True
            resultado['direccion'] = nombre_carpeta
            return resultado
    
    # =====================================================
    # EXTRAER CÉDULA (CC)
    # =====================================================
    cedula_match = re.search(
        r'(?:CC|Cc|cc)[\s\-\.:]*(\d{1,3}[\.\s]?\d{3}[\.\s]?\d{3,4}|\d{6,11})',
        nombre_carpeta
    )
    if cedula_match:
        resultado['cedula'] = normalizar_numero(cedula_match.group(1))
    
    # =====================================================
    # EXTRAER TELÉFONO (Cel)
    # =====================================================
    telefono_match = re.search(
        r'(?:Cel|cel|Celular|celular|Tel|tel)[\s\-\.:]*(\d{3}[\s\-]?\d{3}[\s\-]?\d{4})',
        nombre_carpeta
    )
    if telefono_match:
        resultado['telefono'] = normalizar_numero(telefono_match.group(1))
    
    # =====================================================
    # EXTRAER NOMBRE
    # =====================================================
    # Buscar la posición del primer delimitador (guión normal o largo)
    delimitadores = [' - ', ' – ', '—', '- CC', '-CC', '-Cc', '-cc', '- Cel', '-Cel', '-cel', '-Celular', '-celular']
    
    nombre_final = nombre_carpeta
    for delim in delimitadores:
        if delim in nombre_carpeta:
            nombre_final = nombre_carpeta.split(delim)[0].strip()
            break
    else:
        # Sin delimitadores claros: intentar con guión simple
        if '-' in nombre_carpeta:
            partes = nombre_carpeta.split('-')
            # El nombre es la primera parte si no parece número o dirección
            if not partes[0].strip().isdigit() and len(partes[0].strip()) > 3:
                nombre_final = partes[0].strip()
    
    resultado['nombre'] = limpiar_texto(nombre_final)
    
    # =====================================================
    # EXTRAER DIRECCIÓN
    # =====================================================
    # Lo que está después del último número (cédula o teléfono)
    dir_match = re.search(
        r'(?:Cel|cel|Celular|celular|CC|Cc|cc)[\s\-\.:]*[\d\.\s\-]+[\s\-\.:]*(.+)$',
        nombre_carpeta
    )
    if dir_match:
        resultado['direccion'] = limpiar_texto(dir_match.group(1))
    
    # =====================================================
    # HEURÍSTICA: Si no hay cédula pero hay un número de 10 dígitos, es teléfono
    # Si hay un número de 7-10 dígitos sin prefijo, decidir por longitud
    # =====================================================
    if not resultado['cedula'] and not resultado['telefono']:
        # Buscar todos los números largos en el nombre
        numeros = re.findall(r'\b(\d{7,11})\b', nombre_carpeta)
        for num in numeros:
            if len(num) == 10:
                # 10 dígitos = teléfono (celular colombiano)
                resultado['telefono'] = num
            elif 7 <= len(num) <= 9:
                # 7-9 dígitos = cédula antigua
                resultado['cedula'] = num
    
    # Si solo hay un número de 10 dígitos sin prefijo, es teléfono
    if not resultado['telefono'] and not resultado['cedula']:
        num_match = re.search(r'-(\d{10})$', nombre_carpeta)
        if num_match:
            resultado['telefono'] = num_match.group(1)
    
    return resultado


# =====================================================
# BÚSQUEDA EN BASE DE DATOS
# =====================================================
def buscar_en_bd(conn, persona):
    resultado = {
        'encontrado': False,
        'estado_bd': '', 'rufe_bd': '', 'nombre_bd': '',
        'telefono_bd': '', 'cedula_bd': '', 'barrio_bd': '',
        'direccion_bd': '', 'tipo_registro_bd': ''
    }
    
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    try:
        # 1. Buscar por cédula en reportes_comunitarios
        if persona['cedula']:
            cur.execute("""
                SELECT titulo, estado_actual,
                    datos_extra->>'rufe' AS rufe,
                    datos_extra->>'ciudadano' AS ciudadano,
                    datos_extra->>'telefono' AS telefono,
                    datos_extra->>'cedula' AS cedula,
                    sector_barrio, direccion_referencia, tipo_registro_id
                FROM reportes_comunitarios
                WHERE REPLACE(REPLACE(REPLACE(COALESCE(datos_extra->>'cedula', ''), '.', ''), ' ', ''), '-', '') = %s
                LIMIT 1
            """, (persona['cedula'],))
            row = cur.fetchone()
            if row:
                resultado.update({
                    'encontrado': True,
                    'estado_bd': row['estado_actual'] or '',
                    'rufe_bd': row['rufe'] or '',
                    'nombre_bd': row['ciudadano'] or '',
                    'telefono_bd': row['telefono'] or '',
                    'cedula_bd': row['cedula'] or '',
                    'barrio_bd': row['sector_barrio'] or '',
                    'direccion_bd': row['direccion_referencia'] or '',
                    'tipo_registro_bd': row['tipo_registro_id'] or ''
                })
                return resultado
        
        # 2. Buscar por teléfono
        if persona['telefono']:
            cur.execute("""
                SELECT titulo, estado_actual,
                    datos_extra->>'rufe' AS rufe,
                    datos_extra->>'ciudadano' AS ciudadano,
                    datos_extra->>'telefono' AS telefono,
                    datos_extra->>'cedula' AS cedula,
                    sector_barrio, direccion_referencia, tipo_registro_id
                FROM reportes_comunitarios
                WHERE REPLACE(REPLACE(REPLACE(COALESCE(datos_extra->>'telefono', ''), ' ', ''), '-', ''), '.', '') = %s
                LIMIT 1
            """, (persona['telefono'],))
            row = cur.fetchone()
            if row:
                resultado.update({
                    'encontrado': True,
                    'estado_bd': row['estado_actual'] or '',
                    'rufe_bd': row['rufe'] or '',
                    'nombre_bd': row['ciudadano'] or '',
                    'telefono_bd': row['telefono'] or '',
                    'cedula_bd': row['cedula'] or '',
                    'barrio_bd': row['sector_barrio'] or '',
                    'direccion_bd': row['direccion_referencia'] or '',
                    'tipo_registro_bd': row['tipo_registro_id'] or ''
                })
                return resultado
        
        # 3. Buscar por nombre (primeras 2 palabras)
        if persona['nombre']:
            palabras = persona['nombre'].split()[:2]
            if len(palabras) >= 2:
                patron = f'%{palabras[0]}%{palabras[1]}%'
                cur.execute("""
                    SELECT titulo, estado_actual,
                        datos_extra->>'rufe' AS rufe,
                        datos_extra->>'ciudadano' AS ciudadano,
                        datos_extra->>'telefono' AS telefono,
                        datos_extra->>'cedula' AS cedula,
                        sector_barrio, direccion_referencia, tipo_registro_id
                    FROM reportes_comunitarios
                    WHERE datos_extra->>'ciudadano' ILIKE %s
                    LIMIT 1
                """, (patron,))
                row = cur.fetchone()
                if row:
                    resultado.update({
                        'encontrado': True,
                        'estado_bd': row['estado_actual'] or '',
                        'rufe_bd': row['rufe'] or '',
                        'nombre_bd': row['ciudadano'] or '',
                        'telefono_bd': row['telefono'] or '',
                        'cedula_bd': row['cedula'] or '',
                        'barrio_bd': row['sector_barrio'] or '',
                        'direccion_bd': row['direccion_referencia'] or '',
                        'tipo_registro_bd': row['tipo_registro_id'] or ''
                    })
                    return resultado
    
    except Exception as e:
        print(f"⚠️  Error en búsqueda: {e}")
    finally:
        cur.close()
    
    return resultado


# =====================================================
# MAIN
# =====================================================
def main():
    print("="*60)
    print("PROCESADOR DE FOTOS SGRD")
    print("="*60)
    
    with open(ARCHIVO_ENTRADA, 'r', encoding='utf-8') as f:
        lineas = f.readlines()
    
    print(f"\n📊 Total de líneas: {len(lineas)}")
    
    print("\n🔍 Parseando nombres...")
    personas = []
    ignoradas = 0
    for linea in lineas:
        nombre_carpeta = linea.strip()
        if not nombre_carpeta:
            continue
        
        partes = nombre_carpeta.split('/')
        nombre_carpeta = partes[-1] if partes[-1] else (partes[-2] if len(partes) > 1 else nombre_carpeta)
        
        persona = parsear_nombre_carpeta(nombre_carpeta)
        persona['ruta_completa'] = linea.strip()
        
        if persona['es_especial']:
            ignoradas += 1
            continue
        if not persona['nombre'] and not persona['direccion']:
            ignoradas += 1
            continue
        
        personas.append(persona)
    
    print(f"✅ Personas a procesar: {len(personas)}")
    print(f"⏭️  Carpetas ignoradas: {ignoradas}")
    
    # Mostrar primeros 5 parseados para verificar
    print("\n📋 Primeros 5 parseados (verificación):")
    for p in personas[:5]:
        print(f"   Nombre: {p['nombre']}")
        print(f"   Cédula: {p['cedula']}")
        print(f"   Teléfono: {p['telefono']}")
        print(f"   Dirección: {p['direccion'][:50]}")
        print()
    
    print(f"\n🔌 Conectando a {DB_CONFIG['host']}...")
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        print("✅ Conexión exitosa")
    except Exception as e:
        print(f"❌ Error de conexión: {e}")
        return
    
    print("\n🔎 Cruzando con la base de datos...")
    resultados = []
    encontrados = 0
    no_encontrados = 0
    
    for i, persona in enumerate(personas, 1):
        if i % 20 == 0:
            print(f"   Procesados: {i}/{len(personas)}")
        
        bd = buscar_en_bd(conn, persona)
        
        resultado = {
            'nombre_drive': persona['nombre'],
            'cedula_drive': persona['cedula'],
            'telefono_drive': persona['telefono'],
            'direccion_drive': persona['direccion'],
            'ruta_drive': persona['ruta_completa'],
            'encontrado_bd': 'SÍ' if bd['encontrado'] else 'NO',
            'estado_bd': bd['estado_bd'],
            'rufe_bd': bd['rufe_bd'],
            'nombre_bd': bd['nombre_bd'],
            'cedula_bd': bd['cedula_bd'],
            'telefono_bd': bd['telefono_bd'],
            'barrio_bd': bd['barrio_bd'],
            'direccion_bd': bd['direccion_bd'],
        }
        resultados.append(resultado)
        
        if bd['encontrado']:
            encontrados += 1
        else:
            no_encontrados += 1
    
    conn.close()
    
    print(f"\n💾 Exportando a {ARCHIVO_SALIDA}...")
    with open(ARCHIVO_SALIDA, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=resultados[0].keys())
        writer.writeheader()
        writer.writerows(resultados)
    
    print(f"✅ CSV generado: {ARCHIVO_SALIDA}")
    
    print("\n" + "="*60)
    print("📊 RESUMEN")
    print("="*60)
    print(f"   Total personas procesadas: {len(personas)}")
    print(f"   ✅ Encontradas en BD: {encontrados}")
    print(f"   ❌ No encontradas en BD: {no_encontrados}")
    print(f"   📄 CSV: {ARCHIVO_SALIDA}")
    print("\n🎉 ¡Proceso completado!")


if __name__ == '__main__':
    main()
