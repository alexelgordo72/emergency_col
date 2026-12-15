class EntregaAyuda {
  final int idEntrega;
  final String? rufe;
  final String? cedulaCiudadano;
  final String? nombreCiudadano;
  final String? materialEntregado;
  final String? cantidad;
  final String? fechaEntrega;
  final String? estadoDocumentacion;
  final String? origenRegistro;
  final DateTime? fechaRegistro;

  EntregaAyuda({
    required this.idEntrega,
    this.rufe,
    this.cedulaCiudadano,
    this.nombreCiudadano,
    this.materialEntregado,
    this.cantidad,
    this.fechaEntrega,
    this.estadoDocumentacion,
    this.origenRegistro,
    this.fechaRegistro,
  });

  factory EntregaAyuda.fromJson(Map<String, dynamic> json) {
    return EntregaAyuda(
      idEntrega: json['id_entrega'] ?? 0,
      rufe: json['rufe']?.toString(),
      cedulaCiudadano: json['cedula_ciudadano']?.toString(),
      nombreCiudadano: json['nombre_ciudadano']?.toString(),
      materialEntregado: json['material_entregado']?.toString(),
      cantidad: json['cantidad']?.toString(),
      fechaEntrega: json['fecha_entrega']?.toString(),
      estadoDocumentacion: json['estado_documentacion']?.toString(),
      origenRegistro: json['origen_registro']?.toString(),
      fechaRegistro: json['fecha_registro'] != null
          ? DateTime.tryParse(json['fecha_registro'].toString())
          : null,
    );
  }
}
