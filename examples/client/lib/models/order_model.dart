// Fictional client written against v1.
class OrderModel {
  final String id;
  final String order_id;

  OrderModel(this.id, this.order_id);

  factory OrderModel.fromJson(Map<String, dynamic> json) {
    return OrderModel(json['id'] as String, json['order_id'] as String);
  }
}

Map<String, dynamic> orderQuery(int limit) => {'limit': limit};
Map<String, dynamic> cancelOrder() => {'status': 'cancelled'};
