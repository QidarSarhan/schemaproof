# Example posts

Public repository: `QidarSarhan/schemaproof`

## Short description

Breaking-change check for OpenAPI specs and their clients

## Forum title

Show HN: SchemaProof - Breaking-change check for OpenAPI specs and their clients

## Short post

SchemaProof: Breaking-change check for OpenAPI specs and their clients Open source, Apache-2.0. github.com/QidarSarhan/schemaproof

## English overview

An API change that looks harmless in review can crash an installed mobile app whose users have not updated.

A spec diff shows which fields changed. To assess the impact, you also need to find where clients use those fields.

SchemaProof: schemaproof gives your agent 1 standard-library script with 13 rules and text matches for potentially affected client lines.

Facts: 1 standard-library script; 13 rules (9 error, 2 warn, 2 info); 0 runtime dependencies. Apache-2.0, open source.

github.com/QidarSarhan/schemaproof

## نبذة بالعربية

تغيير في الـ API يبدو بسيطًا وقت المراجعة قد يُسقط تطبيق جوال مثبّتًا لم يحدّثه مستخدموه بعد.

توضح مقارنة المواصفات الحقول التي تغيّرت. ولتقدير أثر التغيير، تحتاج أيضًا إلى معرفة مواضع استخدام تلك الحقول في شيفرة العميل.

يوفر schemaproof لوكيلك سكربتًا واحدًا يعتمد على المكتبة القياسية ويضم 13 قاعدة، ويستخدم المطابقة النصية لتحديد أسطر شيفرة العميل التي قد تتأثر.

أصدر التغيير، لا تقرير الانهيار.

github.com/QidarSarhan/schemaproof

## What you can check

- **Breaks found before release**: Removed response fields, type changes and narrowed request enums show up in review.
- **Client lines named**: Dart and TypeScript files and line numbers, ready to read.
- **Optional additions are reported as info**: Optional additions are info only, and unsure matches are marked as possible.

## Examples and limits

[English](../README.md) · [العربية](../README.ar.md) · [Skill instructions](../skills/schemaproof/SKILL.md)
