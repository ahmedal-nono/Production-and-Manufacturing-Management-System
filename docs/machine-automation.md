# تكامل الآلات والأتمتة L0–L4

هذا المستند يشرح كيف يتعامل نظام FPMS مع الآلات في مراحل الإنتاج، والعقد الذي
تتبعه البوابة (Gateway) عند إرسال الأحداث، وما يحدث لكل مستوى.

## 1. المستويات

| المستوى | المعنى | ما يسمح به النظام |
|---|---|---|
| L0 | إدخال يدوي | لا أحداث آلية؛ المشغّل يسجّل كل شيء من الواجهة. |
| L1 | إدخال موجّه | محطة أو باركود يوجّه المشغّل؛ لا أحداث آلية. |
| L2 | مراقبة الآلة | عدّ وتالف ونبضات وتوقف تُسجَّل تلقائيًا، دون تغيير حالة المرحلة. |
| L3 | تحكم بالمرحلة | بدء المرحلة آليًا، وإغلاقها كميًا ينتقل إلى «بانتظار الاعتماد» حتى يعتمد المشرف. |
| L4 | جودة مغلقة | كل ما في L3 + إرسال نتيجة جودة تُنشئ فحصًا بحالة `pending`، ولا تُعتمد إلا بمصادقة مشرف/مدير الجودة. |

يحدد مدير الإنتاج أو الأدمن مستوى كل آلة من صفحة «الآلات»، ويُسجَّل كل تغيير في
`MachineLevelChange` وسجل النشاط، ويُطبَّق فورًا على الأحداث التالية.

## 2. الكيانات

| الكيان | التطبيق | الغرض |
|---|---|---|
| `Machine` | workcentre | هوية الآلة، مستوى الأتمتة، البروتوكول، مركز العمل، حساب الخدمة، حدود النبضة والمعدل. |
| `MachineLevelChange` | workcentre | سجل تاريخي لكل تغيير مستوى (من/إلى/متى/بواسطة/السبب). |
| `MachineEvent` | workcentre | السجل الخام لكل حدث، مع قيد فريد `(machine, event_id)` يمنع الاحتساب المزدوج. |
| `Stage.machine` | workflow | ربط مرحلة في المسار (routing) بآلة. |
| `ProductionOrderStage.machine/approval_required/approved_*` | workflow | لقطة التنفيذ: الآلة التي تتحكم بالمرحلة، وحالة الاعتماد واعتماده. |
| `ProductionLog.source/machine` | workflow | تمييز السجل الآلي عن اليدوي ومصدره. |
| `DowntimeEvent.source/machine` | workflow | تمييز التوقف الآلي. |
| `Inspection.source/machine/countersign_required` | quality_control | تمييز الفحص الآلي وإلزام المصادقة البشرية. |

## 3. المصادقة

- لكل آلة حساب خدمة بدور `machine` ورمز API قابل للتدوير (DRF authtoken).
- إنشاء/تدوير الرمز:

```bat
python manage.py machine_token --machine FM-HAMMER-01
python manage.py machine_token --machine FM-HAMMER-01 --rotate
```

- الرمز يُطبع مرة واحدة على الطرفية، ويُخزَّن في بوابة الآلة لا في المستودع.
- الترويسة:

```
Authorization: Token <machine-api-token>
```

- الرمز مقبول فقط على نقاط الآلة:
  `POST /api/workcentre/machine-events/ingest/` و`GET /api/workcentre/machine/me/`.
  بقية واجهات النظام لا تقبل هذا النوع من المصادقة إطلاقًا.
- معدل الأحداث محدود لكل آلة عبر `max_events_per_minute` (افتراضي 600/دقيقة)، والزائد يُرفض ويُسجَّل.

## 4. عقد الحدث

```http
POST /api/workcentre/machine-events/ingest/
Authorization: Token <machine-api-token>
Content-Type: application/json

{
  "event_id": "hammer-20261212-0001",
  "event_type": "count",
  "stage_execution": 452,
  "quantity": "12",
  "occurred_at": "2026-12-12T08:15:00+03:00",
  "payload": {"reason": "breakdown"}
}
```

| الحقل | مطلوب | الوصف |
|---|---|---|
| `event_id` | نعم | فريد لكل آلة؛ إعادة إرساله لا تعيد الاحتساب. |
| `event_type` | نعم | `start`، `count`، `scrap`، `stop`، `alarm`، `heartbeat`، `quality`. |
| `stage_execution` | اختياري | معرّف مرحلة التنفيذ. إن غاب يبحث النظام عن مرحلة نشطة للآلة. |
| `quantity` | حسب النوع | عدد صحيح موجب لأحداث `count` و`scrap`. |
| `occurred_at` | اختياري | وقت الحدث (افتراضيًا الآن). يجب ضبط ساعة الآلة (NTP). |
| `payload` | اختياري | بيانات إضافية: `reason` للتوقف، `inspected_quantity` و`sample_size` و`defect_quantity` و`lot_number` للجودة. |

### الردود

| الحالة | المعنى |
|---|---|
| 201 | عولج الحدث وطُبّق. |
| 200 | مكرر (`duplicate: true`)؛ لم يتغير شيء. |
| 202 | سُجّل الحدث لكنه مرفوض منطقيًا (`status: rejected` و`reject_reason`). |
| 400 | حمولة غير صالحة أو آلة غير مرتبطة بالرمز. |
| 401/403 | رمز غير صالح أو غير مسموح لهذه النقطة. |

أسباب الرفض الشائعة: `level_too_low`، `stage_not_running`، `no_active_stage`،
`quantity_exceeded`، `stage_bound_to_another_machine`، `rate_limited`،
`no_active_shift`، `previous_stage_open`، `requires_l3` (للبدء من L2)،
`requires_l4` (للجودة من L3).

## 5. قواعد المعالجة

- **الوردية** تُحسب من وقت الحدث (`current_shift`)؛ إن لم توجد وردية مغطية يُرفض الحدث.
- **العدّ** ينشئ `ProductionLog` مربوطة بالآلة والوردية والمرحلة، ثم يحدّث كميات المرحلة والأمر.
- **التجاوز** يُرفض إذا كان مجموع المنتج والتالف سيتجاوز `quantity_in` للمرحلة.
- **التسلسل**: لا تُبدأ مرحلة قبل اكتمال المراحل السابقة في نفس الأمر.
- **التوقف/الإنذار** يفتحان `DowntimeEvent` واحدة لكل آلة (لا يتكرر)، ويُغلقها بدء جديد لاحقًا أو تدخل بشري.
- **النبضة** تُغلق توقف «الصمت» فقط، ولا تُغلق توقفًا سببَه المشغّل أو عطل مسجّل.
- **اكتمال الكمية عند L3** ينقل المرحلة إلى `Awaiting Approval`، ولا تُغلق ولا يكتمل أمر الإنتاج حتى يعتمد المشرف.
- **اعتماد المشرف**: `POST /api/production-order-stages/{id}/approve/` من مشرف أو مدير إنتاج أو أدمن.
- **الجودة عند L4**: تُنشأ `Inspection` بحالة `pending`؛ اعتمادها (`approve`) يتطلب `quality_control_manager` أو `admin`، ولا يكفي المفتش. واعتماد المرحلة محجوب طالما يوجد فحص آلي معلّق عليها.

## 6. مراقبة الصمت (Heartbeat Watchdog)

- كل آلة متكاملة (L2+) ترسل `heartbeat` دوريًا.
- إذا انقضت `heartbeat_timeout_s` (افتراضي 300) بلا نبضة، تُفتح وثيقة توقف واحدة تحمل الوسم `auto:silent` وتُسجَّل في سجل النشاط.
- عودة النبضة تُغلقها تلقائيًا.
- التشغيل: عامل خلفي مسجَّل (`machines.heartbeat_watchdog`) أو:

```bat
python manage.py check_machine_heartbeats --dry-run
python manage.py check_machine_heartbeats
```

## 7. الصلاحيات

| الفعل | من يملكه |
|---|---|
| قراءة الآلات والأحداث والحالة | أي مستخدم مسجَّل |
| إنشاء/تعديل/حذف آلة | مدير الإنتاج والأدمن |
| تغيير مستوى الأتمتة | مدير الإنتاج والأدمن |
| ربط المراحل بالآلة | مدير الإنتاج والأدمن |
| إرسال أحداث الآلة | حساب الآلة (`machine`) أو الأدمن |
| اعتماد مرحلة آلية | المشرف، مدير الإنتاج، الأدمن |
| مصادقة فحص آلي | مدير الجودة، الأدمن |

## 8. العزل والبيانات التجريبية

- الأوامر والاختبارات التي تُنشئ أحداثًا أو إعدادًا تستخدم قاعدة `fpms_load` المعزولة،
  و`simulate_machine_events` يرفض العمل على أي قاعدة لا تنتهي بـ `_load`.
- الزرع التجريبي:

```bat
python manage.py seed_machines_demo --plant feed
python manage.py seed_machines_demo --plant water --bind-stages
python manage.py seed_machines_demo --reset
```

- الآلات النموذجية تمثل معدات شائعة في مصانع الأعلاف وتعبئة المياه، وليست قائمة موثّقة
  لمصنع بعينه، وتُستبدل بالسجل الحقيقي عند توفره.

## 9. التشغيل

```bat
python manage.py run_worker                  REM heartbeat watchdog + prune
python manage.py check_machine_heartbeats    REM أو من cron كل دقيقة
python manage.py prune_machine_events --days 90
python manage.py simulate_machine_events --machine FM-HAMMER-01 --events 20
```

جدولة مقترحة: فحص النبضات كل دقيقة، وتنظيف الأحداث يوميًا، والنسخ الاحتياطي اليومي
(يشمل الجداول الجديدة تلقائيًا).

## 10. البوابة (Gateway)

التكامل مع بروتوكولات الآلات يتم في خدمة مستقلة خارج Django في
[`machine-gateway/`](../machine-gateway/README.md): محوّلات OPC-UA / Modbus / MQTT /
محاكي، ترسل العقد الموحّد أعلاه عبر HTTP. المحاكي مُختبر فعليًا، أما محوّلات
البروتوكولات فتحتاج أجهزة حقيقية للتحقق منها.

## 11. الحدود الحالية

- البوابة الفعلية للـ PLC/OPC-UA/MQTT ليست ضمن Django؛ النظام يستقبل أحداثًا موحّدة
  عبر HTTP فقط.
- فحص الجودة الآلي لا يعتمد نفسه أبدًا، وهذا مقصود.
- لا تُغلق أوامر الإنتاج من الآلة.
- لوحة الحالة الحيّة تعتمد على polling (بدون WebSocket).
- كثافة استقبال الأحداث تُقاس بسيناريو `machine_ingest` في `load-testing/`
  (محاكي أجهزة حقيقية عبر البوابة أعلاه).
