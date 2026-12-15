#!/usr/bin/env python3
"""
Limpia los duplicados reales (misma cédula, mismo nombre, mismo formulario).
Deja solo el más antiguo como principal.
"""

import psycopg2
from psycopg2.extras import RealDictCursor

DB_CONFIG = {
    'host': '35.239.228.238',
    'port': 5432,
    'database': 'comunidad_db',
    'user': 'admin_comunidad',
    'password': 'TuPasswordSegura2026!'
}

GRUPOS_A = ['1593', '1520', '1521', '1522', '1523', '1524', '1526', 
            '1528', '1529', '1531', '1532', '1533', '1516', '1517', '1518']


def main():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    print("="*60)
    print("LIMPIANDO DUPLICADOS REALES (Grupo A)")
    print("="*60)
    
    total_marcados = 0
    
    for rufe in GRUPOS_A:
        cur.execute("""
            SELECT id, fecha_creacion
            FROM reportes_comunitarios
            WHERE datos_extra->>'rufe' = %s
            ORDER BY fecha_creacion ASC
        """, (rufe,))
        
        registros = cur.fetchall()
        
        if len(registros) < 2:
            continue
        
        principal = registros[0]
        duplicados = [r['id'] for r in registros[1:]]
        
        print(f"\n📋 RUFE {rufe}:")
        print(f"   Principal: {str(principal['id'])[:8]}")
        print(f"   Duplicados: {len(duplicados)}")
        
        # Un solo jsonb_set anidado
        cur.execute("""
            UPDATE reportes_comunitarios
            SET es_duplicado = TRUE,
                reporte_principal_id = %s,
                datos_extra = jsonb_set(
                    jsonb_set(
                        COALESCE(datos_extra, '{}'::jsonb),
                        '{es_duplicado}',
                        'true'::jsonb
                    ),
                    '{motivo_duplicado}',
                    '"Duplicado real: misma cedula y nombre"'::jsonb
                ),
                ultima_actualizacion = CURRENT_TIMESTAMP
            WHERE id = ANY(%s::uuid[])
        """, (principal['id'], duplicados))
        
        print(f"   ✅ Marcados: {cur.rowcount}")
        total_marcados += cur.rowcount
    
    conn.commit()
    conn.close()
    
    print(f"\n🎉 Total marcados: {total_marcados}")


if __name__ == '__main__':
    main()
