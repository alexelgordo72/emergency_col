#!/usr/bin/env python3
"""
OCR usando el framework Vision de macOS (más preciso que Tesseract).
Requiere: pip install pyobjc-framework-Vision
"""

import sys
import os
from Foundation import NSURL
from Vision import VNRecognizeTextRequest, VNImageRequestHandler
import Quartz

def ocr_imagen(ruta_imagen):
    """Aplica OCR a una imagen usando Vision de macOS."""
    url = NSURL.fileURLWithPath_(ruta_imagen)
    handler = VNImageRequestHandler.alloc().initWithURL_options_(url, {})
    
    request = VNRecognizeTextRequest.alloc().init()
    request.setRecognitionLevel_(1)  # 1 = Accurate
    request.setRecognitionLanguages_(["es-ES", "en-US"])
    request.setUsesLanguageCorrection_(True)
    
    success, error = handler.performRequests_error_([request], None)
    
    if not success:
        print(f"❌ Error: {error}")
        return ""
    
    resultados = []
    for observation in request.results():
        texto = observation.topCandidates_(1)[0].string()
        resultados.append(texto)
    
    return "\n".join(resultados)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Uso: python3 ocr_macos.py <imagen.png>")
        sys.exit(1)
    
    ruta = sys.argv[1]
    print(f"📄 Procesando: {ruta}")
    
    texto = ocr_imagen(ruta)
    
    # Guardar resultado
    salida = os.path.splitext(ruta)[0] + "_vision.txt"
    with open(salida, 'w', encoding='utf-8') as f:
        f.write(texto)
    
    print(f"✅ Guardado: {salida}")
    print(f"\n{'='*60}")
    print(texto)
