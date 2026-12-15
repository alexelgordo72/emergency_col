#!/usr/bin/env python3
"""
Crea los reportes faltantes para los 33 formularios huérfanos.
"""

import psycopg2
from psycopg2.extras import RealDictCursor
import uuid
import json

DB_CONFIG = {
    'host': '35.239.228.238',
    'port': 5432,
    'database': 'comunidad_db',
    'user': 'admin_comunidad',
    'password': 'TuPasswordSegura2026!'
}

def main():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    print("="*60)
    print("CREANDO REPORTES PARA LOS 33 FORMULARIOS HUERFANOS")
    print("="*60)
    
    # Obtener los 33 formularios
    cur.execute("""
        SELECT 
            rf.id,
            rf.numero_formulario,
            rf.corregimiento,
            rf.prioridad,
            rf.observaciones_evaluador,
            rf.ingeniero_evaluador
        FROM rufe_formularios rf
        WHERE rf.reporte_id = 'c24a6a45-5d04-4a11-a8c2-21dbcdf55380'
        ORDER BY rf.numero_formulario
    """)
    
    formularios = cur.fetchall()
    print(f"Formularios a procesar: {len(formularios)}")
    
    creados = 0
    
    for f in formularios:
        num = f['numero_formulario']
        
        # Determinar si es RDE o RUFE
        es_rde = num in ['1060', '1561', '1660', '1661', '1662', '1663', '1664', 
                         '1665', '1667', '1668', '1669', '1681', '1683']
        
        tipo_id = 11 if es_rde else 1
        tipo_nombre = 'RDE' if es_rde else 'RUFE'
        
        # Obtener el jefe de hogar
        cur.execute("""
            SELECT nombre_completo, documento_identidad, telefono
            FROM rufe_personas
            WHERE rufe_formulario_id = %s
              AND es_jefe_hogar = TRUE
            LIMIT 1
        """, (f['id'],))
        jefe = cur.fetchone()
        
        if jefe:
            ciudadano = jefe['nombre_completo']
            cedula = jefe['documento_identidad']
            telefono = jefe['telefono']
        else:
            ciudadano = f'Sin nombre (Formulario {num})'
            cedula = ''
            telefono = ''
        
        # Crear el reporte
        reporte_id = str(uuid.uuid4())
        
        datos_extra = {
            'rufe': num,
            'ciudadano': ciudadano,
            'cedula': cedula,
            'telefono': telefono,
            'fuente_origen': f'Formulario {tipo_nombre} {num}',
            'requiere_revision': True
        }
        
        cur.execute("""
            INSERT INTO reportes_comunitarios (
                id, titulo, estado_actual, sector_barrio,
                datos_extra, descripcion_detallada,
                tipo_registro_id,
                fecha_creacion, ultima_actualizacion
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
        """, (
            reporte_id,
            f'{tipo_nombre} #{num} - {ciudadano}',
            'PENDIENTE',
            f['corregimiento'] or 'Sin barrio',
            json.dumps(datos_extra, ensure_ascii=False),
            f['observaciones_evaluador'] or '',
            tipo_id
        ))
        
        # Actualizar el formulario con el nuevo reporte_id
        cur.execute("""
            UPDATE rufe_formularios
            SET reporte_id = %s
            WHERE id = %s
        """, (reporte_id, f['id']))
        
        creados += 1
        print(f"   ✅ {tipo_nombre} #{num} → {ciudadano[:40]}")
    
    conn.commit()
    conn.close()
    
    print(f"\n🎉 Total reportes creados: {creados}")


if __name__ == '__main__':
    main()
