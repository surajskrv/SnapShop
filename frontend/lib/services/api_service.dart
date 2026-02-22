import 'dart:convert';
import 'package:http/http.dart' as http;
import '../config/api_config.dart';

class ApiService {
  String? _token;

  void setToken(String token) {
    _token = token;
  }

  void clearToken() {
    _token = null;
  }

  Map<String, String> get _headers {
    final headers = {'Content-Type': 'application/json'};
    if (_token != null) {
      headers['Authorization'] = 'Bearer $_token';
    }
    return headers;
  }

  // ── User Service ────────────────────────────────

  Future<Map<String, dynamic>> register(String name, String email, String password) async {
    final response = await http.post(
      Uri.parse('${ApiConfig.userServiceUrl}/register'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({
        'name': name,
        'email': email,
        'password': password,
        'otp': '1234',
      }),
    );
    if (response.statusCode == 201) {
      return jsonDecode(response.body);
    }
    throw Exception(jsonDecode(response.body)['detail'] ?? 'Registration failed');
  }

  Future<Map<String, dynamic>> login(String email, String password) async {
    final response = await http.post(
      Uri.parse('${ApiConfig.userServiceUrl}/login'),
      headers: {'Content-Type': 'application/json'},
      body: jsonEncode({'email': email, 'password': password}),
    );
    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);
      _token = data['access_token'];
      return data;
    }
    throw Exception(jsonDecode(response.body)['detail'] ?? 'Login failed');
  }

  Future<Map<String, dynamic>> getProfile() async {
    final response = await http.get(
      Uri.parse('${ApiConfig.userServiceUrl}/profile'),
      headers: _headers,
    );
    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    }
    throw Exception('Failed to fetch profile');
  }

  // ── Product Service ─────────────────────────────

  Future<List<dynamic>> getProducts({String? category}) async {
    String url = '${ApiConfig.productServiceUrl}/products';
    if (category != null) {
      url += '?category=${Uri.encodeComponent(category)}';
    }
    final response = await http.get(Uri.parse(url));
    if (response.statusCode == 200) {
      return jsonDecode(response.body)['products'];
    }
    throw Exception('Failed to fetch products');
  }

  Future<Map<String, dynamic>> getProduct(String productId) async {
    final response = await http.get(
      Uri.parse('${ApiConfig.productServiceUrl}/products/$productId'),
    );
    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    }
    throw Exception('Failed to fetch product');
  }

  Future<List<String>> getCategories() async {
    final response = await http.get(
      Uri.parse('${ApiConfig.productServiceUrl}/categories'),
    );
    if (response.statusCode == 200) {
      final data = jsonDecode(response.body);
      return List<String>.from(data['categories']);
    }
    throw Exception('Failed to fetch categories');
  }

  // ── Cart & Order Service ────────────────────────

  Future<void> addToCart(String productId, int quantity) async {
    final response = await http.post(
      Uri.parse('${ApiConfig.cartOrderServiceUrl}/cart/add'),
      headers: _headers,
      body: jsonEncode({'product_id': productId, 'quantity': quantity}),
    );
    if (response.statusCode != 200) {
      throw Exception(jsonDecode(response.body)['detail'] ?? 'Failed to add to cart');
    }
  }

  Future<void> removeFromCart(String productId) async {
    final response = await http.post(
      Uri.parse('${ApiConfig.cartOrderServiceUrl}/cart/remove'),
      headers: _headers,
      body: jsonEncode({'product_id': productId}),
    );
    if (response.statusCode != 200) {
      throw Exception('Failed to remove from cart');
    }
  }

  Future<Map<String, dynamic>> getCart() async {
    final response = await http.get(
      Uri.parse('${ApiConfig.cartOrderServiceUrl}/cart'),
      headers: _headers,
    );
    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    }
    throw Exception('Failed to fetch cart');
  }

  Future<Map<String, dynamic>> createOrder() async {
    final response = await http.post(
      Uri.parse('${ApiConfig.cartOrderServiceUrl}/order/create'),
      headers: _headers,
    );
    if (response.statusCode == 201) {
      return jsonDecode(response.body);
    }
    throw Exception(jsonDecode(response.body)['detail'] ?? 'Failed to place order');
  }

  Future<List<dynamic>> getOrders() async {
    final response = await http.get(
      Uri.parse('${ApiConfig.cartOrderServiceUrl}/orders'),
      headers: _headers,
    );
    if (response.statusCode == 200) {
      return jsonDecode(response.body)['orders'];
    }
    throw Exception('Failed to fetch orders');
  }

  // ── Delivery Service ────────────────────────────

  Future<Map<String, dynamic>> getOrderStatus(String orderId) async {
    final response = await http.get(
      Uri.parse('${ApiConfig.deliveryServiceUrl}/order/$orderId/status'),
      headers: _headers,
    );
    if (response.statusCode == 200) {
      return jsonDecode(response.body);
    }
    throw Exception('Failed to fetch order status');
  }
}

// Singleton instance
final apiService = ApiService();
