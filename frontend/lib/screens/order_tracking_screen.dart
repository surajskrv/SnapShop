import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../providers/order_provider.dart';

class OrderTrackingScreen extends StatefulWidget {
  final String orderId;

  const OrderTrackingScreen({super.key, required this.orderId});

  @override
  State<OrderTrackingScreen> createState() => _OrderTrackingScreenState();
}

class _OrderTrackingScreenState extends State<OrderTrackingScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      context.read<OrderProvider>().loadOrderStatus(widget.orderId);
    });
  }

  static const _statusSteps = ['PLACED', 'PACKED', 'OUT_FOR_DELIVERY', 'DELIVERED'];
  static const _statusIcons = [
    Icons.receipt_long,
    Icons.inventory_2,
    Icons.local_shipping,
    Icons.check_circle,
  ];
  static const _statusLabels = [
    'Order Placed',
    'Packed',
    'Out for Delivery',
    'Delivered',
  ];

  int _getCurrentStepIndex(String? status) {
    if (status == null) return 0;
    final idx = _statusSteps.indexOf(status);
    return idx >= 0 ? idx : 0;
  }

  @override
  Widget build(BuildContext context) {
    final orderProvider = context.watch<OrderProvider>();
    final status = orderProvider.orderStatus;

    return Scaffold(
      appBar: AppBar(
        title: const Text('Track Order'),
      ),
      body: orderProvider.isLoading
          ? const Center(child: CircularProgressIndicator())
          : status == null
              ? const Center(child: Text('Unable to load status'))
              : SingleChildScrollView(
                  padding: const EdgeInsets.all(20),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      // Order info card
                      Card(
                        child: Padding(
                          padding: const EdgeInsets.all(16),
                          child: Column(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              Row(
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  const Text(
                                    'Order Status',
                                    style: TextStyle(
                                      fontSize: 18,
                                      fontWeight: FontWeight.bold,
                                    ),
                                  ),
                                  Container(
                                    padding: const EdgeInsets.symmetric(
                                      horizontal: 12,
                                      vertical: 6,
                                    ),
                                    decoration: BoxDecoration(
                                      color: _getStatusColor(status['status']).withOpacity(0.1),
                                      borderRadius: BorderRadius.circular(20),
                                    ),
                                    child: Text(
                                      status['status'] ?? 'UNKNOWN',
                                      style: TextStyle(
                                        color: _getStatusColor(status['status']),
                                        fontWeight: FontWeight.bold,
                                        fontSize: 12,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                              const SizedBox(height: 8),
                              Text(
                                'Ref: ${status['reference_id'] ?? ''}',
                                style: TextStyle(color: Colors.grey.shade600, fontSize: 13),
                              ),
                            ],
                          ),
                        ),
                      ),
                      const SizedBox(height: 24),
                      // Status timeline
                      ...List.generate(_statusSteps.length, (index) {
                        final currentStep = _getCurrentStepIndex(status['status']);
                        final isActive = index <= currentStep;
                        final isCurrent = index == currentStep;

                        return Column(
                          children: [
                            Row(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                // Timeline line + icon
                                Column(
                                  children: [
                                    Container(
                                      width: 40,
                                      height: 40,
                                      decoration: BoxDecoration(
                                        color: isActive
                                            ? const Color(0xFF0C831F)
                                            : Colors.grey.shade300,
                                        shape: BoxShape.circle,
                                        boxShadow: isCurrent
                                            ? [
                                                BoxShadow(
                                                  color: const Color(0xFF0C831F).withOpacity(0.3),
                                                  blurRadius: 8,
                                                  spreadRadius: 2,
                                                ),
                                              ]
                                            : null,
                                      ),
                                      child: Icon(
                                        _statusIcons[index],
                                        color: isActive ? Colors.white : Colors.grey,
                                        size: 20,
                                      ),
                                    ),
                                    if (index < _statusSteps.length - 1)
                                      Container(
                                        width: 3,
                                        height: 40,
                                        color: isActive && index < currentStep
                                            ? const Color(0xFF0C831F)
                                            : Colors.grey.shade300,
                                      ),
                                  ],
                                ),
                                const SizedBox(width: 16),
                                // Status text
                                Expanded(
                                  child: Padding(
                                    padding: const EdgeInsets.only(top: 8),
                                    child: Column(
                                      crossAxisAlignment: CrossAxisAlignment.start,
                                      children: [
                                        Text(
                                          _statusLabels[index],
                                          style: TextStyle(
                                            fontWeight: isCurrent ? FontWeight.bold : FontWeight.w500,
                                            fontSize: isCurrent ? 16 : 14,
                                            color: isActive ? Colors.black87 : Colors.grey,
                                          ),
                                        ),
                                        if (isActive)
                                          Padding(
                                            padding: const EdgeInsets.only(top: 2),
                                            child: Text(
                                              _getTimestamp(status, _statusSteps[index]),
                                              style: TextStyle(
                                                fontSize: 12,
                                                color: Colors.grey.shade500,
                                              ),
                                            ),
                                          ),
                                      ],
                                    ),
                                  ),
                                ),
                              ],
                            ),
                          ],
                        );
                      }),
                      const SizedBox(height: 32),
                      // Refresh button
                      SizedBox(
                        width: double.infinity,
                        child: OutlinedButton.icon(
                          onPressed: () {
                            context.read<OrderProvider>().loadOrderStatus(widget.orderId);
                          },
                          icon: const Icon(Icons.refresh),
                          label: const Text('Refresh Status'),
                          style: OutlinedButton.styleFrom(
                            side: const BorderSide(color: Color(0xFF0C831F)),
                            shape: RoundedRectangleBorder(
                              borderRadius: BorderRadius.circular(12),
                            ),
                            padding: const EdgeInsets.symmetric(vertical: 14),
                          ),
                        ),
                      ),
                      const SizedBox(height: 12),
                      SizedBox(
                        width: double.infinity,
                        child: ElevatedButton(
                          onPressed: () {
                            Navigator.pushNamedAndRemoveUntil(context, '/home', (route) => false);
                          },
                          child: const Text('Back to Home'),
                        ),
                      ),
                    ],
                  ),
                ),
    );
  }

  Color _getStatusColor(String? status) {
    switch (status) {
      case 'PLACED':
        return Colors.blue;
      case 'PACKED':
        return Colors.orange;
      case 'OUT_FOR_DELIVERY':
        return Colors.purple;
      case 'DELIVERED':
        return const Color(0xFF0C831F);
      default:
        return Colors.grey;
    }
  }

  String _getTimestamp(Map<String, dynamic> status, String step) {
    final history = status['status_history'] as List<dynamic>?;
    if (history == null) return '';
    for (final entry in history) {
      if (entry['status'] == step) {
        final timestamp = entry['timestamp'] ?? '';
        return timestamp.length > 16 ? timestamp.substring(0, 16).replaceAll('T', ' ') : timestamp;
      }
    }
    return '';
  }
}
