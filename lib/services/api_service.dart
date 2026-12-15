import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:sgrd_final/config.dart';

class ApiService {
  static const String baseUrl = AppConfig.apiUrl;

  static Future<Map<String, dynamic>> obtenerReportes({
    int limit = 10000,
    int offset = 0,
  }) async {
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/reportes?limit=$limit&offset=$offset'),
        headers: {'Content-Type': 'application/json'},
      );
      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        return {
          'data': data['data'] ?? [],
          'total': data['total'] ?? 0,
        };
      }
      return {'data': [], 'total': 0};
    } catch (e) {
      print('Error en obtenerReportes: $e');
      return {'data': [], 'total': 0};
    }
  }

  static Future<Map<String, dynamic>> obtenerDashboardCompleto() async {
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/dashboard/completo'),
        headers: {'Content-Type': 'application/json'},
      );
      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception('Error al obtener dashboard: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Error: $e');
    }
  }

  static Future<Map<String, dynamic>> obtenerReportePorId(String id) async {
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/reportes/$id'),
        headers: {'Content-Type': 'application/json'},
      );
      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception('Error al obtener reporte: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Error: $e');
    }
  }

  static Future<Map<String, dynamic>> actualizarReporte(
      String id, Map<String, dynamic> data) async {
    try {
      final response = await http.put(
        Uri.parse('$baseUrl/reportes/$id'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode(data),
      );
      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception('Error al actualizar reporte: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Error: $e');
    }
  }

  static Future<Map<String, dynamic>> crearReporte(
      Map<String, dynamic> data) async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/reportes'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode(data),
      );
      if (response.statusCode == 200 || response.statusCode == 201) {
        return json.decode(response.body);
      } else {
        throw Exception(
            'Error al crear reporte: ${response.statusCode} - ${response.body}');
      }
    } catch (e) {
      throw Exception('Error: $e');
    }
  }

  static Future<Map<String, dynamic>> eliminarReporte(String id) async {
    try {
      final response = await http.delete(
        Uri.parse('$baseUrl/reportes/$id'),
        headers: {'Content-Type': 'application/json'},
      );
      if (response.statusCode == 200 || response.statusCode == 204) {
        return {'success': true, 'message': 'Reporte eliminado'};
      } else {
        throw Exception(
            'Error al eliminar reporte: ${response.statusCode} - ${response.body}');
      }
    } catch (e) {
      throw Exception('Error: $e');
    }
  }

  static Future<List<String>> obtenerBarrios() async {
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/barrios'),
        headers: {'Content-Type': 'application/json'},
      );
      if (response.statusCode == 200) {
        final List<dynamic> data = json.decode(response.body);
        return data
            .map((b) => (b['nombre'] ?? b['barrio'] ?? '').toString())
            .where((s) => s.isNotEmpty)
            .toList();
      }
      return [];
    } catch (e) {
      print('Error en obtenerBarrios: $e');
      return [];
    }
  }

  static Future<Map<String, dynamic>> verificarReporte(
      String id, String usuario) async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/verificar/$id'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode({'usuario': usuario}),
      );
      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception(
            'Error al verificar: ${response.statusCode} - ${response.body}');
      }
    } catch (e) {
      throw Exception('Error: $e');
    }
  }

  static Future<Map<String, dynamic>> desverificarReporte(String id) async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/desverificar/$id'),
        headers: {'Content-Type': 'application/json'},
      );
      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception(
            'Error al desverificar: ${response.statusCode} - ${response.body}');
      }
    } catch (e) {
      throw Exception('Error: $e');
    }
  }

  // ============================================================
  // NUEVO: Búsqueda avanzada con los mismos filtros de pgAdmin
  // ============================================================
  static Future<Map<String, dynamic>> buscarReportesAvanzado({
    String buscar = '',
    String buscarFecha = '',
    String campoFecha = 'fecha_creacion',
    String? fechaDesde,
    String? fechaHasta,
  }) async {
    try {
      final body = {
        'buscar': buscar,
        'buscar_fecha': buscarFecha,
        'campo_fecha': campoFecha,
        'fecha_desde': fechaDesde,
        'fecha_hasta': fechaHasta,
      };
      final response = await http.post(
        Uri.parse('$baseUrl/buscar'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode(body),
      );
      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception('Error en búsqueda: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Error: $e');
    }
  }

  // ============================================================
  // NUEVO: Actualizar detalle completo
  // ============================================================
  static Future<Map<String, dynamic>> actualizarDetalleCompleto(
      String id, Map<String, dynamic> data) async {
    try {
      final response = await http.put(
        Uri.parse('$baseUrl/detalle/$id'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode(data),
      );
      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception('Error al actualizar: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Error: $e');
    }
  }

  // ============================================================
  // NUEVO: Obtener detalle completo (reporte + formulario + personas)
  // ============================================================
  static Future<Map<String, dynamic>> obtenerDetalleCompleto(String id) async {
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/detalle/$id'),
        headers: {'Content-Type': 'application/json'},
      );
      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception('Error al obtener detalle: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Error: $e');
    }
  }

  // ============================================================
  // NUEVO: Gestion de usuarios
  // ============================================================
  static Future<List<dynamic>> listarUsuarios() async {
    try {
      final response = await http.get(
        Uri.parse('$baseUrl/usuarios'),
        headers: {'Content-Type': 'application/json'},
      );
      if (response.statusCode == 200) {
        final data = json.decode(response.body);
        return data['data'] ?? [];
      }
      return [];
    } catch (e) {
      print('Error en listarUsuarios: $e');
      return [];
    }
  }

  static Future<Map<String, dynamic>> crearUsuario(Map<String, dynamic> data) async {
    try {
      final response = await http.post(
        Uri.parse('$baseUrl/usuarios'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode(data),
      );
      if (response.statusCode == 200 || response.statusCode == 201) {
        return json.decode(response.body);
      } else {
        throw Exception('Error al crear usuario: ${response.statusCode} - ${response.body}');
      }
    } catch (e) {
      throw Exception('Error: $e');
    }
  }

  static Future<Map<String, dynamic>> actualizarUsuario(int id, Map<String, dynamic> data) async {
    try {
      final response = await http.put(
        Uri.parse('$baseUrl/usuarios/$id'),
        headers: {'Content-Type': 'application/json'},
        body: json.encode(data),
      );
      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception('Error al actualizar usuario: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Error: $e');
    }
  }

  static Future<Map<String, dynamic>> eliminarUsuario(int id) async {
    try {
      final response = await http.delete(
        Uri.parse('$baseUrl/usuarios/$id'),
        headers: {'Content-Type': 'application/json'},
      );
      if (response.statusCode == 200) {
        return json.decode(response.body);
      } else {
        throw Exception('Error al eliminar usuario: ${response.statusCode}');
      }
    } catch (e) {
      throw Exception('Error: $e');
    }
  }
}
