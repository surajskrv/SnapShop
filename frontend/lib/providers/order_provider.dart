import 'package:flutter/material.dart';
import '../services/api_service.dart';

class OrderProvider extends ChangeNotifier {
  List<Map<String, dynamic>> _orders = [];
  Map<String, dynamic>? _lastOrder;
  Map<String, dynamic>? _orderStatus;
  bool _isLoading = false;
  String? _error;

  List<Map<String, dynamic>> get orders => _orders;
  Map<String, dynamic>? get lastOrder => _lastOrder;
  Map<String, dynamic>? get orderStatus => _orderStatus;
  bool get isLoading => _isLoading;
  String? get error => _error;

  Future<Map<String, dynamic>?> placeOrder() async {
    _isLoading = true;
    _error = null;
    notifyListeners();

    try {
      final data = await apiService.createOrder();
      _lastOrder = data;
      _isLoading = false;
      notifyListeners();
      return data;
    } catch (e) {
      _error = e.toString().replaceFirst('Exception: ', '');
      _isLoading = false;
      notifyListeners();
      return null;
    }
  }

  Future<void> loadOrders() async {
    _isLoading = true;
    notifyListeners();

    try {
      final data = await apiService.getOrders();
      _orders = List<Map<String, dynamic>>.from(data);
      _isLoading = false;
      notifyListeners();
    } catch (e) {
      _error = e.toString();
      _isLoading = false;
      notifyListeners();
    }
  }

  Future<void> loadOrderStatus(String orderId) async {
    _isLoading = true;
    notifyListeners();

    try {
      _orderStatus = await apiService.getOrderStatus(orderId);
      _isLoading = false;
      notifyListeners();
    } catch (e) {
      _error = e.toString();
      _isLoading = false;
      notifyListeners();
    }
  }
}
