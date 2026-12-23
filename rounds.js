const rounds = [
  {
    "v1": "openapi: 3.0.0\ninfo:\n  title: User API\n  version: 1.0.0\npaths:\n  /users:\n    get:\n      responses:\n        '200':\n          description: OK",
    "v2": "openapi: 3.0.0\ninfo:\n  title: User API\n  version: 1.1.0\npaths:\n  /users:\n    get:\n      responses:\n        '200':\n          description: OK\n        '404':\n          description: Not Found",
    "diffs": [
      {
        "v1Line": 3,
        "v2Line": 3,
        "type": "changed",
        "desc": "version 1.0.0 → 1.1.0",
        "severity": "WARN"
      },
      {
        "v1Line": 10,
        "v2Line": 10,
        "type": "added",
        "desc": "added 404 response",
        "severity": "SAFE"
      }
    ]
  },
  {
    "v1": "openapi: 3.0.0\ninfo:\n  title: Order API\n  version: 2.3.1\npaths:\n  /orders:\n    post:\n      requestBody:\n        content:\n          application/json:\n            schema:\n              $ref: '#/components/schemas/Order'\n      responses:\n        '201':\n          description: Created",
    "v2": "openapi: 3.0.0\ninfo:\n  title: Order API\n  version: 3.0.0\npaths:\n  /orders:\n    post:\n      requestBody:\n        content:\n          application/json:\n            schema:\n              $ref: '#/components/schemas/OrderV2'\n      responses:\n        '201':\n          description: Created\n        '400':\n          description: Invalid payload",
    "diffs": [
      {
        "v1Line": 3,
        "v2Line": 3,
        "type": "changed",
        "desc": "version 2.3.1 → 3.0.0",
        "severity": "BREAKING"
      },
      {
        "v1Line": 11,
        "v2Line": 11,
        "type": "changed",
        "desc": "Order → OrderV2 ref",
        "severity": "BREAKING"
      },
      {
        "v1Line": 15,
        "v2Line": 15,
        "type": "added",
        "desc": "added 400 response",
        "severity": "SAFE"
      }
    ]
  },
  {
    "v1": "openapi: 3.0.0\ninfo:\n  title: Product Catalog\n  version: 1.4.0\ncomponents:\n  schemas:\n    Product:\n      type: object\n      required: [id, name]\n      properties:\n        id:\n          type: integer\n        name:\n          type: string\n        tags:\n          type: array\n          items:\n            type: string",
    "v2": "openapi: 3.0.0\ninfo:\n  title: Product Catalog\n  version: 1.4.1\ncomponents:\n  schemas:\n    Product:\n      type: object\n      required: [id, name, sku]\n      properties:\n        id:\n          type: integer\n        name:\n          type: string\n        sku:\n          type: string\n          pattern: '^SKU-[0-9]{6}$'\n        tags:\n          type: array\n          items:\n            type: string\n            enum: [electronics, clothing, home]",
    "diffs": [
      {
        "v1Line": 3,
        "v2Line": 3,
        "type": "changed",
        "desc": "version 1.4.0 → 1.4.1",
        "severity": "SAFE"
      },
      {
        "v1Line": 9,
        "v2Line": 9,
        "type": "changed",
        "desc": "required added sku",
        "severity": "BREAKING"
      },
      {
        "v1Line": 13,
        "v2Line": 13,
        "type": "added",
        "desc": "added sku property",
        "severity": "BREAKING"
      },
      {
        "v1Line": 18,
        "v2Line": 18,
        "type": "changed",
        "desc": "tags items added enum",
        "severity": "WARN"
      }
    ]
  },
  {
    "v1": "openapi: 3.0.0\ninfo:\n  title: Auth Service\n  version: 2.0.0\npaths:\n  /login:\n    post:\n      responses:\n        '200':\n          description: Token\n          content:\n            application/json:\n              schema:\n                type: object\n                properties:\n                  token:\n                    type: string\n                  expires_in:\n                    type: integer",
    "v2": "openapi: 3.0.0\ninfo:\n  title: Auth Service\n  version: 2.1.0\npaths:\n  /login:\n    post:\n      responses:\n        '200':\n          description: Token\n          content:\n            application/json:\n              schema:\n                type: object\n                properties:\n                  token:\n                    type: string\n                  expires_in:\n                    type: integer\n                  refresh_token:\n                    type: string\n        '429':\n          description: Too Many Requests",
    "diffs": [
      {
        "v1Line": 3,
        "v2Line": 3,
        "type": "changed",
        "desc": "version 2.0.0 → 2.1.0",
        "severity": "WARN"
      },
      {
        "v1Line": 17,
        "v2Line": 17,
        "type": "added",
        "desc": "added refresh_token",
        "severity": "SAFE"
      },
      {
        "v1Line": 20,
        "v2Line": 20,
        "type": "added",
        "desc": "added 429 response",
        "severity": "SAFE"
      }
    ]
  },
  {
    "v1": "openapi: 3.0.0\ninfo:\n  title: Payment Gateway\n  version: 1.0.0\ncomponents:\n  schemas:\n    Charge:\n      type: object\n      required: [amount, currency]\n      properties:\n        amount:\n          type: integer\n          minimum: 1\n        currency:\n          type: string\n          enum: [USD, EUR]\n        capture:\n          type: boolean\n          default: true",
    "v2": "openapi: 3.0.0\ninfo:\n  title: Payment Gateway\n  version: 2.0.0\ncomponents:\n  schemas:\n    Charge:\n      type: object\n      required: [amount, currency, source]\n      properties:\n        amount:\n          type: integer\n          minimum: 100\n        currency:\n          type: string\n          enum: [USD, EUR, GBP]\n        capture:\n          type: boolean\n          default: true\n        source:\n          type: string\n          minLength: 1",
    "diffs": [
      {
        "v1Line": 3,
        "v2Line": 3,
        "type": "changed",
        "desc": "version 1.0.0 → 2.0.0",
        "severity": "BREAKING"
      },
      {
        "v1Line": 9,
        "v2Line": 9,
        "type": "changed",
        "desc": "required added source",
        "severity": "BREAKING"
      },
      {
        "v1Line": 13,
        "v2Line": 13,
        "type": "changed",
        "desc": "minimum 1 → 100",
        "severity": "BREAKING"
      },
      {
        "v1Line": 15,
        "v2Line": 15,
        "type": "changed",
        "desc": "enum added GBP",
        "severity": "WARN"
      },
      {
        "v1Line": 19,
        "v2Line": 19,
        "type": "added",
        "desc": "added source property",
        "severity": "BREAKING"
      }
    ]
  }
];
