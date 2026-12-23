// Bundled Order example, copied by build.cjs
const sample = {
  "specs": [
    {
      "openapi": "3.0.3",
      "info": {
        "title": "Fictional Order Desk",
        "version": "1.0"
      },
      "paths": {
        "/orders/{id}": {
          "get": {
            "parameters": [
              {
                "in": "path",
                "name": "id",
                "required": true,
                "schema": {
                  "type": "string"
                }
              },
              {
                "in": "query",
                "name": "limit",
                "required": false,
                "schema": {
                  "type": "integer"
                }
              }
            ],
            "responses": {
              "200": {
                "description": "Order",
                "content": {
                  "application/json": {
                    "schema": {
                      "$ref": "#/components/schemas/Order"
                    }
                  }
                }
              }
            }
          },
          "delete": {
            "responses": {
              "204": {
                "description": "Deleted"
              }
            }
          }
        },
        "/orders": {
          "post": {
            "requestBody": {
              "content": {
                "application/json": {
                  "schema": {
                    "type": "object",
                    "properties": {
                      "status": {
                        "type": "string",
                        "enum": [
                          "open",
                          "paid",
                          "cancelled"
                        ]
                      }
                    }
                  }
                }
              }
            },
            "responses": {
              "201": {
                "description": "Created"
              }
            }
          }
        }
      },
      "components": {
        "schemas": {
          "Order": {
            "type": "object",
            "required": [
              "id",
              "order_id"
            ],
            "properties": {
              "id": {
                "type": "string"
              },
              "order_id": {
                "type": "string"
              },
              "customer": {
                "type": "string"
              }
            }
          }
        }
      }
    },
    {
      "openapi": "3.0.3",
      "info": {
        "title": "Fictional Order Desk",
        "version": "2.0"
      },
      "paths": {
        "/orders/{id}": {
          "get": {
            "parameters": [
              {
                "in": "path",
                "name": "id",
                "required": true,
                "schema": {
                  "type": "string"
                }
              },
              {
                "in": "query",
                "name": "limit",
                "required": true,
                "schema": {
                  "type": "integer"
                }
              }
            ],
            "responses": {
              "200": {
                "description": "Order",
                "content": {
                  "application/json": {
                    "schema": {
                      "$ref": "#/components/schemas/Order"
                    }
                  }
                }
              }
            }
          }
        },
        "/orders": {
          "post": {
            "requestBody": {
              "content": {
                "application/json": {
                  "schema": {
                    "type": "object",
                    "properties": {
                      "status": {
                        "type": "string",
                        "enum": [
                          "open",
                          "paid"
                        ]
                      }
                    }
                  }
                }
              }
            },
            "responses": {
              "201": {
                "description": "Created"
              }
            }
          }
        }
      },
      "components": {
        "schemas": {
          "Order": {
            "type": "object",
            "required": [
              "id",
              "orderId"
            ],
            "properties": {
              "id": {
                "type": "integer"
              },
              "orderId": {
                "type": "string"
              },
              "customer": {
                "type": "string"
              }
            }
          }
        }
      }
    }
  ],
  "files": [
    {
      "name": "lib/models/order_model.dart",
      "source": "// Fictional client written against v1.\nclass OrderModel {\n  final String id;\n  final String order_id;\n\n  OrderModel(this.id, this.order_id);\n\n  factory OrderModel.fromJson(Map<String, dynamic> json) {\n    return OrderModel(json['id'] as String, json['order_id'] as String);\n  }\n}\n\nMap<String, dynamic> orderQuery(int limit) => {'limit': limit};\nMap<String, dynamic> cancelOrder() => {'status': 'cancelled'};\n"
    },
    {
      "name": "src/order.ts",
      "source": "// Fictional client written against v1.\nexport interface OrderResponse {\n  id: string;\n  order_id: string;\n  customer?: string;\n}\n\nexport const displayOrder = (order: OrderResponse): string => order.order_id;\nexport const orderQuery = { limit: 20 };\nexport const cancellation = { status: 'cancelled' };\n"
    }
  ]
};
