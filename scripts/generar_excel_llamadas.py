#!/usr/bin/env python3
"""
Genera un archivo Excel (.xlsx) profesional con el reporte de llamadas.
Con formato, colores, filtros y hojas separadas por prioridad.
"""

import csv
import glob
import os
from datetime import datetime
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# =====================================================
# BUSCAR EL ÚLTIMO REPORTE CSV
# =====================================================
archivos = glob.glob('REPORTE_FINAL_LLAMADAS_*.csv')
if not archivos:
    print("❌ No se encontró el reporte. Ejecuta primero consolidar_reporte_final.py")
    exit(1)

archivo_csv = sorted(archivos)[-1]
print(f"📄 Leyendo: {archivo_csv}")

# =====================================================
# LEER LOS DATOS
# =====================================================
with open(archivo_csv, 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    registros = list(reader)

print(f"📊 Total registros: {len(registros)}")

# =====================================================
# CREAR EXCEL
# =====================================================
wb = Workbook()

# =====================================================
# ESTILOS
# =====================================================
# Colores
COLOR_HEADER = PatternFill(start_color='C62828', end_color='C62828', fill_type='solid')
COLOR_ALTA = PatternFill(start_color='FFEBEE', end_color='FFEBEE', fill_type='solid')
COLOR_MEDIA = PatternFill(start_color='FFF8E1', end_color='FFF8E1', fill_type='solid')
COLOR_BAJA = PatternFill(start_color='E8F5E9', end_color='E8F5E9', fill_type='solid')
COLOR_PENDIENTE = PatternFill(start_color='E3F2FD', end_color='E3F2FD', fill_type='solid')
COLOR_VERDE = PatternFill(start_color='C8E6C9', end_color='C8E6C9', fill_type='solid')
COLOR_ROJO = PatternFill(start_color='FFCDD2', end_color='FFCDD2', fill_type='solid')
COLOR_AMARILLO = PatternFill(start_color='FFF9C4', end_color='FFF9C4', fill_type='solid')

# Fuentes
FONT_HEADER = Font(name='Calibri', size=11, bold=True, color='FFFFFF')
FONT_TITULO = Font(name='Calibri', size=16, bold=True, color='C62828')
FONT_SUBTITULO = Font(name='Calibri', size=12, bold=True, color='424242')
FONT_NORMAL = Font(name='Calibri', size=10)
FONT_TELEFONO = Font(name='Calibri', size=11, bold=True, color='1976D2')
FONT_BOLD = Font(name='Calibri', size=10, bold=True)

# Bordes
BORDE = Border(
    left=Side(style='thin', color='DDDDDD'),
    right=Side(style='thin', color='DDDDDD'),
    top=Side(style='thin', color='DDDDDD'),
    bottom=Side(style='thin', color='DDDDDD')
)

# Alineación
ALINEACION_CENTRO = Alignment(horizontal='center', vertical='center', wrap_text=True)
ALINEACION_IZQ = Alignment(horizontal='left', vertical='center', wrap_text=True)

# =====================================================
# COLUMNAS DEL REPORTE
# =====================================================
columnas = [
    ('Prioridad', 14),
    ('Llamar', 12),
    ('Nombre', 35),
    ('Teléfono', 14),
    ('Cédula', 13),
    ('Barrio', 22),
    ('Dirección', 35),
    ('Estado BD', 28),
    ('RUFE', 10),
    ('Nombre BD', 30),
    ('Teléfono BD', 14),
    ('Cédula BD', 13),
    ('Barrio BD', 22),
    ('Dirección BD', 35),
    ('Link Drive', 12),
]

# =====================================================
# FUNCIÓN PARA CREAR HOJA
# =====================================================
def crear_hoja(ws, titulo, datos, color_titulo='C62828'):
    """Crea una hoja formateada con los datos."""
    
    # Título
    ws.merge_cells('A1:O1')
    celda_titulo = ws['A1']
    celda_titulo.value = titulo
    celda_titulo.font = FONT_TITULO
    celda_titulo.alignment = ALINEACION_CENTRO
    ws.row_dimensions[1].height = 30
    
    # Subtítulo con estadísticas
    ws.merge_cells('A2:O2')
    celda_sub = ws['A2']
    con_tel = sum(1 for r in datos if r.get('telefono_contacto', '').strip())
    celda_sub.value = f"Total: {len(datos)} registros | Con teléfono: {con_tel} | Sin teléfono: {len(datos) - con_tel}"
    celda_sub.font = FONT_SUBTITULO
    celda_sub.alignment = ALINEACION_CENTRO
    ws.row_dimensions[2].height = 22
    
    # Fecha de generación
    ws.merge_cells('A3:O3')
    ws['A3'].value = f"Generado: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    ws['A3'].font = Font(name='Calibri', size=9, italic=True, color='757575')
    ws['A3'].alignment = ALINEACION_CENTRO
    ws.row_dimensions[3].height = 18
    
    # Encabezados (fila 5)
    for col_idx, (nombre, ancho) in enumerate(columnas, 1):
        celda = ws.cell(row=5, column=col_idx, value=nombre)
        celda.font = FONT_HEADER
        celda.fill = COLOR_HEADER
        celda.alignment = ALINEACION_CENTRO
        celda.border = BORDE
        ws.column_dimensions[get_column_letter(col_idx)].width = ancho
    ws.row_dimensions[5].height = 25
    
    # Datos (desde fila 6)
    for row_idx, r in enumerate(datos, 6):
        # Determinar color según prioridad
        prioridad = r.get('prioridad', '')
        if 'ALTA' in prioridad:
            color_fila = COLOR_ALTA
        elif 'MEDIA' in prioridad:
            color_fila = COLOR_MEDIA
        elif 'BAJA' in prioridad:
            color_fila = COLOR_BAJA
        else:
            color_fila = COLOR_PENDIENTE
        
        # Preparar valores
        tel = r.get('telefono_contacto', '').strip()
        listo = '✅ SÍ' if tel else '❌ NO'
        link = r.get('link_drive', '')
        
        valores = [
            prioridad,
            listo,
            r.get('nombre_contacto', ''),
            tel if tel else '— SIN TELÉFONO —',
            r.get('cedula_contacto', ''),
            r.get('barrio_contacto', ''),
            r.get('direccion_contacto', ''),
            r.get('estado_bd', ''),
            r.get('rufe_bd', ''),
            r.get('nombre_bd', ''),
            r.get('telefono_bd', ''),
            r.get('cedula_bd', ''),
            r.get('barrio_bd', ''),
            r.get('direccion_bd', ''),
            'Ver carpeta' if link else '—',
        ]
        
        for col_idx, valor in enumerate(valores, 1):
            celda = ws.cell(row=row_idx, column=col_idx, value=str(valor) if valor else '')
            celda.fill = color_fila
            celda.border = BORDE
            celda.font = FONT_NORMAL
            celda.alignment = ALINEACION_IZQ
            
            # Estilo especial para teléfono
            if col_idx == 4:  # Columna de teléfono
                if tel:
                    celda.font = FONT_TELEFONO
                    celda.alignment = ALINEACION_CENTRO
                else:
                    celda.font = Font(name='Calibri', size=10, italic=True, color='9E9E9E')
                    celda.alignment = ALINEACION_CENTRO
            
            # Estilo especial para "Llamar"
            if col_idx == 2:
                celda.alignment = ALINEACION_CENTRO
                if tel:
                    celda.fill = COLOR_VERDE
                else:
                    celda.fill = COLOR_ROJO
            
            # Estilo especial para prioridad
            if col_idx == 1:
                celda.alignment = ALINEACION_CENTRO
                celda.font = FONT_BOLD
            
            # Hyperlink para Drive
            if col_idx == 15 and link:
                celda.hyperlink = link
                celda.font = Font(name='Calibri', size=10, color='1976D2', underline='single')
                celda.alignment = ALINEACION_CENTRO
        
        ws.row_dimensions[row_idx].height = 22
    
    # Congelar paneles (encabezados fijos)
    ws.freeze_panes = 'A6'
    
    # Agregar autofiltro
    ws.auto_filter.ref = f"A5:O{5 + len(datos)}"


# =====================================================
# HOJA 1: TODOS LOS REGISTROS
# =====================================================
print("\n📝 Creando hoja: TODOS")
ws1 = wb.active
ws1.title = "Todos"
crear_hoja(ws1, "📞 REPORTE COMPLETO DE LLAMADAS SGRD", registros)

# =====================================================
# HOJA 2: PRIORIDAD ALTA
# =====================================================
print("📝 Creando hoja: Prioridad ALTA")
alta = [r for r in registros if 'ALTA' in r.get('prioridad', '')]
if alta:
    ws2 = wb.create_sheet("🔴 ALTA")
    crear_hoja(ws2, f"🔴 PRIORIDAD ALTA ({len(alta)} registros)", alta)

# =====================================================
# HOJA 3: PRIORIDAD MEDIA
# =====================================================
print("📝 Creando hoja: Prioridad MEDIA")
media = [r for r in registros if 'MEDIA' in r.get('prioridad', '')]
if media:
    ws3 = wb.create_sheet("🟡 MEDIA")
    crear_hoja(ws3, f"🟡 PRIORIDAD MEDIA ({len(media)} registros)", media)

# =====================================================
# HOJA 4: PRIORIDAD BAJA
# =====================================================
print("📝 Creando hoja: Prioridad BAJA")
baja = [r for r in registros if 'BAJA' in r.get('prioridad', '')]
if baja:
    ws4 = wb.create_sheet("🟢 BAJA")
    crear_hoja(ws4, f"🟢 PRIORIDAD BAJA ({len(baja)} registros)", baja)

# =====================================================
# HOJA 5: SIN TELÉFONO
# =====================================================
print("📝 Creando hoja: Sin Teléfono")
sin_tel = [r for r in registros if not r.get('telefono_contacto', '').strip()]
if sin_tel:
    ws5 = wb.create_sheet("❌ SIN TELÉFONO")
    crear_hoja(ws5, f"❌ SIN TELÉFONO ({len(sin_tel)} registros)", sin_tel)

# =====================================================
# GUARDAR
# =====================================================
nombre_salida = f'REPORTE_LLAMADAS_SGRD_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
wb.save(nombre_salida)
print(f"\n✅ Excel generado: {nombre_salida}")

# =====================================================
# RESUMEN
# =====================================================
print("\n" + "="*60)
print("📊 RESUMEN DEL REPORTE")
print("="*60)
print(f"   Total registros: {len(registros)}")
print(f"   🔴 Prioridad ALTA: {len(alta)}")
print(f"   🟡 Prioridad MEDIA: {len(media)}")
print(f"   🟢 Prioridad BAJA: {len(baja)}")
print(f"   ❌ Sin teléfono: {len(sin_tel)}")
print(f"   📞 Con teléfono: {len(registros) - len(sin_tel)}")
print(f"\n📄 Archivo: {nombre_salida}")

# Abrir en Excel automáticamente
try:
    os.system(f'open "{nombre_salida}"')
except:
    pass
