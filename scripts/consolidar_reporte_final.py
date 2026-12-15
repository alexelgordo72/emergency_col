#!/usr/bin/env python3
"""
Consolida los 2 reportes en uno solo con toda la información útil para llamadas.
"""

import csv
import re
from datetime import datetime

# Archivos de entrada
ARCHIVO_ENCONTRADOS = 'reporte_fotos_drive_20260925_170401.csv'
ARCHIVO_VALIDADOS = 'no_encontrados_validados_20260925_171239.csv'
ARCHIVO_SALIDA = f'REPORTE_FINAL_LLAMADAS_{datetime.now().strftime("%Y%m%d_%H%M%S")}.csv'

def limpiar_fecha(fecha):
    """Limpia saltos de línea de fechas."""
    if not fecha:
        return ''
    return str(fecha).replace('\n', ' ').replace('\r', '').strip()

def clasificar_prioridad(estado):
    """Clasifica la prioridad según el estado."""
    if not estado:
        return '⚪ SIN CLASIFICAR'
    estado_upper = estado.upper()
    if 'ALTA' in estado_upper:
        return '🔴 ALTA'
    elif 'MEDIA' in estado_upper:
        return '🟡 MEDIA'
    elif 'BAJA' in estado_upper:
        return '🟢 BAJA'
    elif 'AYUDA_ENTREGADA' in estado_upper:
        return '✅ AYUDA ENTREGADA'
    elif 'PENDIENTE' in estado_upper:
        return '⏳ PENDIENTE'
    else:
        return f'⚪ {estado}'

def generar_link_drive(ruta):
    """Genera un link de búsqueda en Drive."""
    if not ruta:
        return ''
    # Extraer el nombre de la carpeta
    partes = ruta.strip('/').split('/')
    nombre_carpeta = partes[-1] if partes else ''
    # URL de búsqueda en Drive
    return f'https://drive.google.com/drive/search?q={nombre_carpeta}'


def main():
    print("="*60)
    print("CONSOLIDACIÓN FINAL DE REPORTES")
    print("="*60)
    
    # Leer ambos archivos
    print(f"\n📂 Leyendo archivos...")
    
    registros = []
    procesados = set()  # Para evitar duplicados
    
    # 1. Leer encontrados originales
    with open(ARCHIVO_ENCONTRADOS, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # Solo incluir los que SÍ se encontraron
            if row.get('encontrado_bd') == 'SÍ':
                clave = (row.get('nombre_drive', ''), row.get('telefono_drive', ''))
                if clave not in procesados:
                    registros.append({
                        'nombre_drive': row.get('nombre_drive', ''),
                        'cedula_drive': row.get('cedula_drive', ''),
                        'telefono_drive': row.get('telefono_drive', ''),
                        'direccion_drive': row.get('direccion_drive', ''),
                        'ruta_drive': row.get('ruta_drive', ''),
                        'estado_bd': row.get('estado_bd', ''),
                        'rufe_bd': row.get('rufe_bd', ''),
                        'nombre_bd': row.get('nombre_bd', ''),
                        'cedula_bd': row.get('cedula_bd', ''),
                        'telefono_bd': row.get('telefono_bd', ''),
                        'barrio_bd': row.get('barrio_bd', ''),
                        'direccion_bd': row.get('direccion_bd', ''),
                        'fuente': 'original'
                    })
                    procesados.add(clave)
    
    print(f"   ✅ Encontrados originales: {len(registros)}")
    
    # 2. Leer validados nuevos
    with open(ARCHIVO_VALIDADOS, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        nuevos = 0
        for row in reader:
            if row.get('encontrado_ahora') == 'SÍ':
                clave = (row.get('nombre_drive', ''), row.get('telefono_drive', ''))
                if clave not in procesados:
                    registros.append({
                        'nombre_drive': row.get('nombre_drive', ''),
                        'cedula_drive': row.get('cedula_drive', ''),
                        'telefono_drive': row.get('telefono_drive', ''),
                        'direccion_drive': row.get('direccion_drive', ''),
                        'ruta_drive': row.get('ruta_drive', ''),
                        'estado_bd': row.get('estado_bd', ''),
                        'rufe_bd': row.get('rufe_bd', ''),
                        'nombre_bd': row.get('nombre_bd', ''),
                        'cedula_bd': row.get('cedula_bd', ''),
                        'telefono_bd': row.get('telefono_bd', ''),
                        'barrio_bd': row.get('barrio_bd', ''),
                        'direccion_bd': row.get('direccion_bd', ''),
                        'fuente': 'validado'
                    })
                    procesados.add(clave)
                    nuevos += 1
    
    print(f"   ✅ Nuevos validados: {nuevos}")
    print(f"   📊 Total consolidado: {len(registros)}")
    
    # 3. Enriquecer y ordenar
    print(f"\n🔄 Enriqueciendo datos...")
    
    for r in registros:
        # Prioridad
        r['prioridad'] = clasificar_prioridad(r['estado_bd'])
        
        # Mejor teléfono (Drive o BD)
        tel_drive = r['telefono_drive'].strip()
        tel_bd = r['telefono_bd'].strip()
        r['telefono_contacto'] = tel_drive or tel_bd or ''
        
        # Mejor cédula
        ced_drive = r['cedula_drive'].strip()
        ced_bd = r['cedula_bd'].strip()
        r['cedula_contacto'] = ced_drive or ced_bd or ''
        
        # Mejor nombre
        nombre_d = r['nombre_drive'].strip()
        nombre_b = r['nombre_bd'].strip()
        r['nombre_contacto'] = nombre_d or nombre_b or 'Sin nombre'
        
        # Mejor dirección
        dir_d = r['direccion_drive'].strip()
        dir_b = r['direccion_bd'].strip()
        r['direccion_contacto'] = dir_d or dir_b or ''
        
        # Mejor barrio
        barrio_d = r['direccion_drive'].strip()
        barrio_b = r['barrio_bd'].strip()
        r['barrio_contacto'] = barrio_b or barrio_d or ''
        
        # Link a Drive
        r['link_drive'] = generar_link_drive(r['ruta_drive'])
        
        # Limpiar fechas
        r['fecha_entrega'] = limpiar_fecha(r.get('fecha_entrega', ''))
        
        # ¿Está listo para llamar?
        r['listo_para_llamar'] = '✅ SÍ' if r['telefono_contacto'] else '❌ SIN TELÉFONO'
    
    # 4. Ordenar por prioridad (ALTA primero, luego MEDIA, BAJA)
    def ordenar_por_prioridad(r):
        p = r['prioridad']
        if 'ALTA' in p: return 1
        if 'MEDIA' in p: return 2
        if 'PENDIENTE' in p: return 3
        if 'BAJA' in p: return 4
        if 'AYUDA' in p: return 5
        return 6
    
    registros.sort(key=ordenar_por_prioridad)
    
    # 5. Exportar reporte consolidado
    print(f"\n💾 Exportando reporte consolidado...")
    
    columnas_salida = [
        'prioridad',
        'listo_para_llamar',
        'nombre_contacto',
        'telefono_contacto',
        'cedula_contacto',
        'barrio_contacto',
        'direccion_contacto',
        'estado_bd',
        'rufe_bd',
        'nombre_bd',
        'cedula_bd',
        'telefono_bd',
        'barrio_bd',
        'direccion_bd',
        'nombre_drive',
        'cedula_drive',
        'telefono_drive',
        'direccion_drive',
        'link_drive',
        'ruta_drive',
        'fuente'
    ]
    
    with open(ARCHIVO_SALIDA, 'w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=columnas_salida, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(registros)
    
    # 6. Reporte de resumen
    print("\n" + "="*60)
    print("📊 RESUMEN FINAL")
    print("="*60)
    print(f"   📄 Archivo: {ARCHIVO_SALIDA}")
    print(f"   📊 Total registros: {len(registros)}")
    print()
    
    # Contar por prioridad
    prioridades = {}
    for r in registros:
        p = r['prioridad']
        prioridades[p] = prioridades.get(p, 0) + 1
    
    print(f"   📋 Por prioridad:")
    for p, count in sorted(prioridades.items()):
        print(f"      {p}: {count}")
    
    # Con teléfono
    con_tel = sum(1 for r in registros if r['telefono_contacto'])
    sin_tel = len(registros) - con_tel
    print(f"\n   📞 Con teléfono: {con_tel}")
    print(f"   ❌ Sin teléfono: {sin_tel}")
    
    print("\n🎉 ¡Reporte consolidado listo!")


if __name__ == '__main__':
    main()
