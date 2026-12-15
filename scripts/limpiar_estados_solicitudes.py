#!/usr/bin/env python3
"""
Limpia los estados de las SOLICITUDES:
1. Busca RUFE asociado por cédula, nombre, teléfono, barrio.
2. Si encuentra RUFE → actualiza estado al del RUFE.
3. Si NO encuentra → cambia a PENDIENTE.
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


def buscar_rufe_asociado(cur, solicitud):
    """Busca un RUFE asociado por cédula, nombre, teléfono o barrio."""
    cedula = (solicitud['cedula'] or '').replace('.', '').replace('-', '').strip()
    nombre = solicitud['ciudadano'] or ''
    telefono = (solicitud['telefono'] or '').replace(' ', '').replace('-', '').strip()
    barrio = solicitud['sector_barrio'] or ''
    
    # 1. Buscar por cédula (más confiable)
    if cedula and len(cedula) >= 6:
        cur.execute("""
            SELECT r.id, r.datos_extra->>'rufe' AS rufe, r.estado_actual,
                   r.datos_extra->>'ciudadano' AS ciudadano
            FROM reportes_comunitarios r
            JOIN tipo_registro tr ON r.tipo_registro_id = tr.id
            WHERE tr.codigo = 'RUFE'
              AND REPLACE(REPLACE(COALESCE(r.datos_extra->>'cedula', ''), '.', ''), '-', '') = %s
              AND r.datos_extra->>'rufe' IS NOT NULL
              AND r.datos_extra->>'rufe' != ''
              AND r.datos_extra->>'rufe' != 'Sin_Asignar'
              AND r.datos_extra->>'rufe' != 'Sin RUFE'
              AND r.datos_extra->>'rufe' != '0'
            LIMIT 1
        """, (cedula,))
        row = cur.fetchone()
        if row:
            return row
    
    # 2. Buscar por nombre
    if nombre and len(nombre) > 5:
        cur.execute("""
            SELECT r.id, r.datos_extra->>'rufe' AS rufe, r.estado_actual,
                   r.datos_extra->>'ciudadano' AS ciudadano
            FROM reportes_comunitarios r
            JOIN tipo_registro tr ON r.tipo_registro_id = tr.id
            WHERE tr.codigo = 'RUFE'
              AND UPPER(r.datos_extra->>'ciudadano') LIKE UPPER(%s)
              AND r.datos_extra->>'rufe' IS NOT NULL
              AND r.datos_extra->>'rufe' != ''
              AND r.datos_extra->>'rufe' != 'Sin_Asignar'
              AND r.datos_extra->>'rufe' != 'Sin RUFE'
              AND r.datos_extra->>'rufe' != '0'
            LIMIT 1
        """, (f'%{nombre[:20]}%',))
        row = cur.fetchone()
        if row:
            return row
    
    # 3. Buscar por teléfono
    if telefono and len(telefono) >= 7:
        cur.execute("""
            SELECT r.id, r.datos_extra->>'rufe' AS rufe, r.estado_actual,
                   r.datos_extra->>'ciudadano' AS ciudadano
            FROM reportes_comunitarios r
            JOIN tipo_registro tr ON r.tipo_registro_id = tr.id
            WHERE tr.codigo = 'RUFE'
              AND REPLACE(REPLACE(COALESCE(r.datos_extra->>'telefono', ''), ' ', ''), '-', '') LIKE %s
              AND r.datos_extra->>'rufe' IS NOT NULL
              AND r.datos_extra->>'rufe' != ''
              AND r.datos_extra->>'rufe' != 'Sin_Asignar'
            LIMIT 1
        """, (f'%{telefono}%',))
        row = cur.fetchone()
        if row:
            return row
    
    return None


def main():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    print("="*60)
    print("LIMPIANDO ESTADOS DE SOLICITUDES")
    print("="*60)
    
    # Obtener TODAS las solicitudes con estado Visitado-DE-*
    cur.execute("""
        SELECT 
            r.id,
            r.titulo,
            r.estado_actual,
            r.datos_extra->>'ciudadano' AS ciudadano,
            r.datos_extra->>'cedula' AS cedula,
            r.datos_extra->>'telefono' AS telefono,
            r.sector_barrio,
            r.datos_extra->>'rufe' AS rufe_campo
        FROM reportes_comunitarios r
        JOIN tipo_registro tr ON r.tipo_registro_id = tr.id
        WHERE tr.codigo = 'SOLICITUD'
          AND r.estado_actual LIKE 'Visitado-DE-%'
        ORDER BY r.titulo
    """)
    
    solicitudes = cur.fetchall()
    print(f"\n📊 Total solicitudes con estado Visitado-DE-*: {len(solicitudes)}")
    
    # Contadores
    actualizadas_rufe = 0
    cambiadas_pendiente = 0
    errores = 0
    
    for s in solicitudes:
        try:
            # Buscar RUFE asociado
            rufe = buscar_rufe_asociado(cur, s)
            
            if rufe:
                # Actualizar estado al del RUFE
                cur.execute("""
                    UPDATE reportes_comunitarios
                    SET estado_actual = %s,
                        datos_extra = jsonb_set(
                            COALESCE(datos_extra, '{}'::jsonb),
                            '{rufe_asociado}',
                            to_jsonb(%s::text)
                        ),
                        ultima_actualizacion = CURRENT_TIMESTAMP
                    WHERE id = %s
                """, (rufe['estado_actual'], rufe['rufe'], s['id']))
                actualizadas_rufe += 1
                print(f"✅ [{str(s['id'])[:8]}] {s['titulo'][:40]} → RUFE {rufe['rufe']} ({rufe['estado_actual']})")
            else:
                # Cambiar a PENDIENTE
                cur.execute("""
                    UPDATE reportes_comunitarios
                    SET estado_actual = 'PENDIENTE',
                        ultima_actualizacion = CURRENT_TIMESTAMP
                    WHERE id = %s
                """, (s['id'],))
                cambiadas_pendiente += 1
                print(f"⚠️  [{str(s['id'])[:8]}] {s['titulo'][:40]} → PENDIENTE (sin RUFE)")
        except Exception as e:
            errores += 1
            print(f"❌ Error en {s['id']}: {e}")
    
    conn.commit()
    conn.close()
    
    print(f"\n{'='*60}")
    print("RESUMEN")
    print(f"{'='*60}")
    print(f"✅ Actualizadas con estado de RUFE: {actualizadas_rufe}")
    print(f"⚠️  Cambiadas a PENDIENTE: {cambiadas_pendiente}")
    print(f"❌ Errores: {errores}")


if __name__ == '__main__':
    main()
