// Fictional client written against v1.
export interface OrderResponse {
  id: string;
  order_id: string;
  customer?: string;
}

export const displayOrder = (order: OrderResponse): string => order.order_id;
export const orderQuery = { limit: 20 };
export const cancellation = { status: 'cancelled' };
