import 'package:flutter/material.dart';
import '../services/api_service.dart';

class CartProvider extends ChangeNotifier {
  List<Map<String, dynamic>> _items = [];
  double _total = 0;
  bool _isLoading = false;
  String? _error;

  List<Map<String, dynamic>> get items => _items;
  double get total => _total;
  bool get isLoading => _isLoading;
  int get itemCount => _items.length;
  String? get error => _error;

  Future<void> loadCart() async {
    _isLoading = true;
    notifyListeners();

    try {
      final data = await apiService.getCart();
      _items = List<Map<String, dynamic>>.from(data['items'] ?? []);
      _total = (data['total'] ?? 0).toDouble();
      _isLoading = false;
      notifyListeners();
    } catch (e) {
      _error = e.toString();
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<bool> addToCart(String productId, {int quantity = 1}) async {
    try {
      await apiService.addToCart(productId, quantity);
      await loadCart();
      return true;
    } catch (e) {
      _error = e.toString();
      notifyListeners();
      return false;
    }
  }

  Future<bool> removeFromCart(String productId) async {
    try {
      await apiService.removeFromCart(productId);
      await loadCart();
      return true;
    } catch (e) {
      _error = e.toString();
      notifyListeners();
      return false;
    }
  }

  void clearLocalCart() {
    _items = [];
    _total = 0;
    notifyListeners();
  }
}
