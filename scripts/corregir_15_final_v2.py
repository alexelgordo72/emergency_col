#!/usr/bin/env python3
"""
Corrige las 15 solicitudes VERIFICADO RUFE sin rufe_asociado.
- Si el RUFE en campo realmente existe en rufe_formularios Y el barrio coincide → asignar
- Si no → cambiar a PENDIENTE y limpiar el campo rufe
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


def main():
    conn = psycopg2.connect(**DB_CONFIG)
    cur = conn.cursor(cursor_factory=RealDictCursor)
    
    print("="*60)
    print("CORRIGIENDO 15 SOLICITUDES VERIFICADO RUFE (v2)")
    print("="*60)
    
    cur.execute("""
        SELECT 
            r.id, r.titulo,
            r.sector_barrio,
            r.datos_extra->>'rufe' AS rufe_campo
        FROM reportes_comunitarios r
        JOIN tipo_registro tr ON r.tipo_registro_id = tr.id
        WHERE tr.codigo = 'SOLICITUD'
          AND r.estado_actual = 'VERIFICADO RUFE'
          AND (r.datos_extra->>'rufe_asociado' IS NULL 
               OR r.datos_extra->>'rufe_asociado' = ''
               OR r.datos_extra->>'rufe_asociado' = 'None')
        ORDER BY r.titulo
    """)
    
    solicitudes = cur.fetchall()
    print(f"\n📊 Total: {len(solicitudes)}\n")
    
    corregidos = 0
    cambiados_pendiente = 0
    
    for s in solicitudes:
        rufe_campo = (s['rufe_campo'] or '').strip()
        barrio_solicitud = (s['sector_barrio'] or '').strip().upper()
        
        rufe_valido = None
        
        # Buscar el RUFE en rufe_formularios y verificar que el barrio coincida
        if rufe_campo and rufe_campo not in ['0', 'Sin RUFE', 'Sin_Asignar', 'None', '']:
            cur.execute("""
                SELECT rf.numero_formulario, rf.reporte_id, rf.corregimiento,
                       rc.estado_actual, rc.sector_barrio AS rufe_barrio,
                       rc.datos_extra->>'ciudadano' AS ciudadano
                FROM rufe_formularios rf
                LEFT JOIN reportes_comunitarios rc ON rf.reporte_id = rc.id
                WHERE rf.numero_formulario = %s
            """, (rufe_campo,))
            rf = cur.fetchone()
            
            if rf:
                barrio_rufe = (rf['rufe_barrio'] or '').strip().upper()
                # Verificar que el barrio coincida (o al menos el corregimiento)
                if barrio_solicitud and barrio_rufe and (
                    barrio_solicitud in barrio_rufe or barrio_rufe in barrio_solicitud
                ):
                    rufe_valido = rf
                else:
                    # Verificar por corregimiento
                    corr = (rf['corregimiento'] or '').strip().upper()
                    if barrio_solicitud and corr and (
                        barrio_solicitud in corr or corr in barrio_solicitud
                    ):
                        rufe_valido = rf
        
        if rufe_valido:
            cur.execute("""
                UPDATE reportes_comunitarios
                SET datos_extra = jsonb_set(
                    COALESCE(datos_extra, '{}'::jsonb),
                    '{rufe_asociado}',
                    to_jsonb(%s::text)
                ),
                estado_actual = COALESCE(%s, 'Visitado_DE'),
                ultima_actualizacion = CURRENT_TIMESTAMP
                WHERE id = %s
            """, (rufe_campo, rufe_valido['estado_actual'], s['id']))
            corregidos += 1
            print(f"✅ [{str(s['id'])[:8]}] {s['titulo'][:40]}")
            print(f"   → RUFE {rufe_campo} (Barrio coincide: {barrio_solicitud})")
        else:
            # NO hay RUFE válido → limpiar campo rufe y cambiar a PENDIENTE
            cur.execute("""
                UPDATE reportes_comunitarios
                SET estado_actual = 'PENDIENTE',
                    datos_extra = datos_extra - 'rufe',
                    ultima_actualizacion = CURRENT_TIMESTAMP
                WHERE id = %s
            """, (s['id'],))
            cambiados_pendiente += 1
            print(f"⚠️  [{str(s['id'])[:8]}] {s['titulo'][:40]}")
            print(f"   → PENDIENTE (sin RUFE válido)")
    
    conn.commit()
    conn.close()
    
    print(f"\n{'='*60}")
    print("RESUMEN")
    print(f"{'='*60}")
    print(f"✅ Corregidos con RUFE: {corregidos}")
    print(f"⚠️  Cambiados a PENDIENTE: {cambiados_pendiente}")


if __name__ == '__main__':
    main()
