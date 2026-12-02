"""Seed one month of feed-mill production for demos.

Creates the feed product catalogue (poultry and concentrate feeds), raw
materials, BOMs, routings, three production lines, a full month of production
orders with shift logs, work orders/job cards, quality inspections, downtime,
stock receipts/issues/returns and month-end counts.

Usage:
    python manage.py seed_feed_demo
    python manage.py seed_feed_demo --days 30 --end-date 2026-12-01
    python manage.py seed_feed_demo --reset   # rebuild the demo rows

The command is all-or-nothing (one transaction) and refuses to run twice
unless ``--reset`` is passed, so demo data never duplicates.
"""

from datetime import datetime, time, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from administration.models import Role, User
from inventory.models import (
    Material,
    OrderMaterial,
    StockBalance,
    StockMovement,
    Warehouse,
)
from quality_control.models import (
    Inspection,
    InspectionChecklist,
    ReworkRequest,
)
from work_instructions.models import JobCard, WorkInstruction, WorkOrder
from workcentre.models import WorkCenter
from workflow.models import (
    BOM,
    Component,
    DowntimeEvent,
    ProductionLine,
    ProductionLog,
    ProductionOrder,
    ProductionOrderStage,
    Product,
    Shift,
    Stage,
    Workflow,
)

DEMO_PREFIX = 'FF-'
PASSWORD = 'fpms1234'
ORDER_SHIFT_HOURS = 16
LOOKAHEAD_DAYS = 15
STOCK_BUFFER = Decimal('1.30')

WAREHOUSES = [
    ('FF-RAW', 'Feed raw materials store', 'مخزن المواد الخام',
     'Feed mill silos', 'صوامع مصنع الأعلاف'),
    ('FF-ADD', 'Premix and additives store', 'مخزن البريمكسات والإضافات',
     'Controlled additives room', 'غرفة الإضافات المراقبة'),
    ('FF-PACK', 'Packaging store', 'مخزن العبوات',
     'Bagging hall', 'صالة التعبئة'),
]

WORK_CENTERS = [
    ('FF-WC-GRIND', 'Hammer mill grinding', 'طحن المواد بالطاحونة',
     'Feed mill - grinding bay', 'مصنع الأعلاف - منطقة الطحن'),
    ('FF-WC-MIX', 'Batching and mixing', 'التوزين والخلط',
     'Feed mill - mixing tower', 'مصنع الأعلاف - برج الخلط'),
    ('FF-WC-PELLET', 'Pellet mill', 'مكابس التحبيب',
     'Feed mill - pellet hall', 'مصنع الأعلاف - صالة التحبيب'),
    ('FF-WC-COOL', 'Cooler', 'المبرد',
     'Feed mill - cooling deck', 'مصنع الأعلاف - منصة التبريد'),
    ('FF-WC-CRUMBLE', 'Crumbler', 'ماكينة التفتيت',
     'Feed mill - crumble line', 'مصنع الأعلاف - خط التفتيت'),
    ('FF-WC-PACK', 'Bagging line', 'خط التعبئة',
     'Feed mill - bagging hall', 'مصنع الأعلاف - صالة التعبئة'),
    ('FF-WC-LAB', 'Quality laboratory', 'مختبر الجودة',
     'Feed mill - laboratory', 'مصنع الأعلاف - المختبر'),
]

# code -> (name, name_ar, category, unit, unit_cost, warehouse,
#          reorder_days, safety_days, notes, notes_ar)
MATERIALS = [
    ('FF-CORN', 'Yellow corn', 'ذرة صفراء', 'raw', 'kg', '0.42', 'FF-RAW',
     '2.5', '1.5',
     'Plant-based energy source; no animal protein.',
     'مصدر طاقة نباتي خالٍ من البروتين الحيواني.'),
    ('FF-SBM', 'Soybean meal 46%', 'كسب فول الصويا 46%', 'raw', 'kg',
     '0.62', 'FF-RAW', '2.5', '1.5',
     'High-protein plant source for poultry and cattle feed.',
     'مصدر بروتين نباتي عالي البروتين لأعلاف الدواجن والمواشي.'),
    ('FF-WHEAT-BRAN', 'Wheat bran', 'نخالة القمح', 'raw', 'kg', '0.28',
     'FF-RAW', '2.5', '1.5',
     'Fibre carrier that improves pellet texture.',
     'حامل ألياف يحسن قوام الحبيبات.'),
    ('FF-LIMESTONE', 'Limestone', 'حجر جيري', 'raw', 'kg', '0.06',
     'FF-RAW', '2.5', '1.5',
     'Calcium source for bone development and shell quality.',
     'مصدر كالسيوم لنمو العظام وجودة القشرة.'),
    ('FF-DCP', 'Dicalcium phosphate', 'فوسفات ثنائي الكالسيوم', 'raw', 'kg',
     '0.75', 'FF-RAW', '2.5', '1.5',
     'Phosphorus and calcium source.',
     'مصدر فوسفور وكالسيوم.'),
    ('FF-SALT', 'Feed salt', 'ملح أعلاف', 'raw', 'kg', '0.05', 'FF-RAW',
     '2.5', '1.5', 'Sodium and chloride for electrolyte balance.',
     'صوديوم وكلوريد لتوازن الأملاح.'),
    ('FF-SOY-OIL', 'Soybean oil', 'زيت فول الصويا', 'raw', 'kg', '1.30',
     'FF-RAW', '2.5', '1.5',
     'Energy source and dust binder.',
     'مصدر طاقة ورابط للغبار.'),
    ('FF-MOLASSES', 'Cane molasses', 'مولاس القصب', 'raw', 'kg', '0.30',
     'FF-RAW', '2.5', '1.5',
     'Palatability and energy for cattle rations.',
     'محسن استساغة وطاقة لعلائق المواشي.'),
    ('FF-COTTONSEED', 'Cottonseed meal', 'كسب بذرة القطن', 'raw', 'kg',
     '0.45', 'FF-RAW', '2.5', '1.5',
     'Plant protein and fibre for ruminant concentrates.',
     'بروتين نباتي وألياف لمركزات المجترات.'),
    ('FF-PREMIX-BROILER', 'Broiler premix (DSM)', 'بريمكس لاحم (DSM)',
     'component', 'kg', '4.50', 'FF-ADD', '2.5', '1.5',
     'Imported DSM vitamins, minerals and trace elements for broilers.',
     'فيتامينات ومعادن وعناصر نادرة من DSM للدواجن اللاحمة.'),
    ('FF-PREMIX-LAYER', 'Layer premix (DSM)', 'بريمكس بياض (DSM)',
     'component', 'kg', '4.20', 'FF-ADD', '2.5', '1.5',
     'Imported DSM premix for laying hens.',
     'بريمكس DSM مستورد للدواجن البياضة.'),
    ('FF-PREMIX-CATTLE', 'Cattle premix (DSM)', 'بريمكس مواشي (DSM)',
     'component', 'kg', '3.80', 'FF-ADD', '2.5', '1.5',
     'Imported DSM premix for cattle and calf concentrates.',
     'بريمكس DSM مستورد لمركزات المواشي والعجول.'),
    ('FF-TOXIN-BINDER', 'Mycotoxin binder', 'مضاد سموم فطرية', 'component',
     'kg', '2.20', 'FF-ADD', '2.5', '1.5',
     'Binds aflatoxins and other mycotoxins in every formula.',
     'يربط الأفلاتوكسينات والسموم الفطرية في كل التركيبات.'),
    ('FF-ANTICOCCIDIAL', 'Anticoccidial', 'مضاد كوكسيديا', 'component',
     'kg', '6.50', 'FF-ADD', '7', '4',
     'Preventive anticoccidial for poultry grow-out feeds.',
     'مضاد كوكسيديا وقائي لأعلاف نمو الدواجن.'),
    ('FF-ANTIOXIDANT', 'Antioxidant', 'مضاد أكسدة', 'component', 'kg',
     '3.00', 'FF-ADD', '2.5', '1.5',
     'Protects oils and vitamins from oxidation.',
     'يحمي الزيوت والفيتامينات من الأكسدة.'),
    ('FF-GUT-HEALTH', 'Gut health additive', 'محسن صحة الأمعاء', 'component',
     'kg', '4.00', 'FF-ADD', '7', '4',
     'Plant-based additive supporting intestinal health.',
     'إضافة نباتية تدعم صحة الأمعاء.'),
    ('FF-LYSINE', 'L-Lysine', 'لايسين', 'component', 'kg', '2.20', 'FF-ADD',
     '2.5', '1.5', 'Essential amino acid for layer rations.',
     'حمض أميني أساسي لعلائق البياض.'),
    ('FF-METHIONINE', 'DL-Methionine', 'ميثيونين', 'component', 'kg', '4.00',
     'FF-ADD', '2.5', '1.5',
     'First limiting amino acid in poultry feed.',
     'أول حمض أميني محدود في أعلاف الدواجن.'),
    ('FF-BAG-50', '50 kg woven bag', 'عبوة منسوجة 50 كجم', 'packaging',
     'pcs', '0.18', 'FF-PACK', '2.5', '1.5',
     'Printed 50 kg bag for finished feed.',
     'عبوة مطبوعة سعة 50 كجم للعلف النهائي.'),
]

# key -> product definition. recipes are kg per tonne and sum to 1000.
PRODUCTS = [
    {
        'key': 'BR-STARTER', 'sku': 'FG-FF-BR-STARTER',
        'name': 'Broiler starter crumble',
        'name_ar': 'علف بادي لاحم مفتت',
        'form': 'crumble',
        'specs': ('Plant-based crumble for broiler chicks, 50 kg bags. '
                  'DSM premix, mycotoxin binder and anticoccidial.'),
        'specs_ar': ('علف مفتت نباتي لكتاكيت التسمين، عبوات 50 كجم. '
                     'بريمكس DSM ومضاد سموم فطرية ومضاد كوكسيديا.'),
        'recipe': {'FF-CORN': 558, 'FF-SBM': 350, 'FF-WHEAT-BRAN': 30,
                   'FF-LIMESTONE': 12, 'FF-DCP': 14, 'FF-SOY-OIL': 25,
                   'FF-PREMIX-BROILER': 5, 'FF-TOXIN-BINDER': 1,
                   'FF-SALT': 3, 'FF-ANTICOCCIDIAL': 1,
                   'FF-ANTIOXIDANT': 1},
    },
    {
        'key': 'BR-GROWER', 'sku': 'FG-FF-BR-GROWER',
        'name': 'Broiler grower pellet',
        'name_ar': 'علف نامي لاحم محبب',
        'form': 'pellet',
        'specs': ('Pelleted plant-based grower feed for broilers, 50 kg '
                  'bags. DSM premix, toxin binder, anticoccidial and '
                  'antioxidant.'),
        'specs_ar': ('علف نامي محبب نباتي للتسمين، عبوات 50 كجم. بريمكس DSM '
                     'ومضاد سموم ومضاد كوكسيديا ومضاد أكسدة.'),
        'recipe': {'FF-CORN': 604, 'FF-SBM': 280, 'FF-WHEAT-BRAN': 50,
                   'FF-LIMESTONE': 13, 'FF-DCP': 12, 'FF-SOY-OIL': 30,
                   'FF-PREMIX-BROILER': 4, 'FF-TOXIN-BINDER': 1,
                   'FF-SALT': 3, 'FF-ANTICOCCIDIAL': 1,
                   'FF-ANTIOXIDANT': 1, 'FF-GUT-HEALTH': 1},
    },
    {
        'key': 'BR-SUPER', 'sku': 'FG-FF-BR-SUPER',
        'name': 'Broiler super grower pellet',
        'name_ar': 'علف نامي سوبر لاحم محبب',
        'form': 'pellet',
        'specs': ('High-energy super grower pellet for feed conversion, '
                  '50 kg bags. Plant-based with DSM premix.'),
        'specs_ar': ('علف نامي سوبر محبب عالي الطاقة لتحسين معامل التحويل، '
                     'عبوات 50 كجم. نباتي مع بريمكس DSM.'),
        'recipe': {'FF-CORN': 621, 'FF-SBM': 250, 'FF-WHEAT-BRAN': 60,
                   'FF-LIMESTONE': 13, 'FF-DCP': 10, 'FF-SOY-OIL': 35,
                   'FF-PREMIX-BROILER': 4, 'FF-TOXIN-BINDER': 2,
                   'FF-SALT': 3, 'FF-ANTICOCCIDIAL': 1,
                   'FF-ANTIOXIDANT': 1},
    },
    {
        'key': 'BR-FINISHER', 'sku': 'FG-FF-BR-FINISHER',
        'name': 'Broiler finisher pellet',
        'name_ar': 'علف ناهي لاحم محبب',
        'form': 'pellet',
        'specs': ('Finisher pellet for the last broiler stage, 50 kg bags. '
                  'Plant-based, salmonella-free, with toxin binder.'),
        'specs_ar': ('علف ناهي محبب للمرحلة الأخيرة للتسمين، عبوات 50 كجم. '
                     'نباتي خالٍ من السالمونيلا مع مضاد سموم.'),
        'recipe': {'FF-CORN': 649, 'FF-SBM': 200, 'FF-WHEAT-BRAN': 80,
                   'FF-LIMESTONE': 14, 'FF-DCP': 8, 'FF-SOY-OIL': 40,
                   'FF-PREMIX-BROILER': 3, 'FF-TOXIN-BINDER': 2,
                   'FF-SALT': 3, 'FF-ANTIOXIDANT': 1},
    },
    {
        'key': 'LY-STARTER', 'sku': 'FG-FF-LY-STARTER',
        'name': 'Layer starter crumble',
        'name_ar': 'علف بادي بياض مفتت',
        'form': 'crumble',
        'specs': ('Layer starter crumble for pullets, 50 kg bags. DSM '
                  'premix, lysine and methionine balanced.'),
        'specs_ar': ('علف بادي مفتت لتربية البياض، عبوات 50 كجم. بريمكس '
                     'DSM متوازن باللايسين والميثيونين.'),
        'recipe': {'FF-CORN': 590, 'FF-SBM': 300, 'FF-WHEAT-BRAN': 50,
                   'FF-LIMESTONE': 15, 'FF-DCP': 14, 'FF-SOY-OIL': 20,
                   'FF-PREMIX-LAYER': 5, 'FF-TOXIN-BINDER': 1,
                   'FF-SALT': 3, 'FF-ANTIOXIDANT': 1, 'FF-METHIONINE': 1},
    },
    {
        'key': 'LY-GROWER', 'sku': 'FG-FF-LY-GROWER',
        'name': 'Layer grower pellet',
        'name_ar': 'علف نامي بياض محبب',
        'form': 'pellet',
        'specs': ('Layer grower pellet with stepped calcium for pullet '
                  'development, 50 kg bags.'),
        'specs_ar': ('علف نامي محبب بتركيبة كالسيوم متدرجة لتطوير البياض، '
                     'عبوات 50 كجم.'),
        'recipe': {'FF-CORN': 592, 'FF-SBM': 240, 'FF-WHEAT-BRAN': 70,
                   'FF-LIMESTONE': 55, 'FF-DCP': 12, 'FF-SOY-OIL': 20,
                   'FF-PREMIX-LAYER': 5, 'FF-TOXIN-BINDER': 1,
                   'FF-SALT': 3, 'FF-ANTIOXIDANT': 1, 'FF-METHIONINE': 1},
    },
    {
        'key': 'LY-PRODUCTION', 'sku': 'FG-FF-LY-PRODUCTION',
        'name': 'Layer production pellet',
        'name_ar': 'علف إنتاج بياض محبب',
        'form': 'pellet',
        'specs': ('Layer production pellet with high limestone for shell '
                  'quality, 50 kg bags. DSM premix.'),
        'specs_ar': ('علف إنتاج محبب عالي الكالسيوم لجودة القشرة، عبوات '
                     '50 كجم. بريمكس DSM.'),
        'recipe': {'FF-CORN': 580, 'FF-SBM': 220, 'FF-WHEAT-BRAN': 60,
                   'FF-LIMESTONE': 90, 'FF-DCP': 14, 'FF-SOY-OIL': 25,
                   'FF-PREMIX-LAYER': 5, 'FF-TOXIN-BINDER': 1,
                   'FF-SALT': 3, 'FF-ANTIOXIDANT': 1, 'FF-METHIONINE': 1},
    },
    {
        'key': 'CT-CONC', 'sku': 'FG-FF-CT-CONC',
        'name': 'Cattle concentrate',
        'name_ar': 'علف مركز مواشي',
        'form': 'meal',
        'specs': ('Concentrate for cattle and buffalo, 50 kg bags. '
                  'Plant-based with molasses, DSM premix and toxin binder.'),
        'specs_ar': ('علف مركز للمواشي والجاموس، عبوات 50 كجم. نباتي مع '
                     'مولاس وبريمكس DSM ومضاد سموم.'),
        'recipe': {'FF-CORN': 360, 'FF-SBM': 150, 'FF-WHEAT-BRAN': 200,
                   'FF-MOLASSES': 100, 'FF-COTTONSEED': 120,
                   'FF-LIMESTONE': 30, 'FF-DCP': 10, 'FF-SALT': 10,
                   'FF-PREMIX-CATTLE': 10, 'FF-TOXIN-BINDER': 5,
                   'FF-ANTIOXIDANT': 2, 'FF-GUT-HEALTH': 3},
    },
    {
        'key': 'DY-CONC', 'sku': 'FG-FF-DY-CONC',
        'name': 'Dairy concentrate',
        'name_ar': 'علف مركز أبقار حلوب',
        'form': 'meal',
        'specs': ('Dairy cow concentrate supporting milk yield, 50 kg bags. '
                  'Plant-based, FAO-supported formula style.'),
        'specs_ar': ('علف مركز للأبقار الحلوب لدعم إنتاج الحليب، عبوات 50 '
                     'كجم. نباتي بنمط التركيبات المدعومة من الفاو.'),
        'recipe': {'FF-CORN': 323, 'FF-SBM': 180, 'FF-WHEAT-BRAN': 220,
                   'FF-MOLASSES': 120, 'FF-COTTONSEED': 80,
                   'FF-LIMESTONE': 35, 'FF-DCP': 12, 'FF-SALT': 10,
                   'FF-PREMIX-CATTLE': 10, 'FF-TOXIN-BINDER': 5,
                   'FF-ANTIOXIDANT': 2, 'FF-GUT-HEALTH': 3},
    },
    {
        'key': 'CF-CONC', 'sku': 'FG-FF-CF-CONC',
        'name': 'Calf fattening concentrate',
        'name_ar': 'علف مركز عجول تسمين',
        'form': 'meal',
        'specs': ('Calf fattening concentrate for accelerated weight gain, '
                  '50 kg bags. Plant-based with DSM premix.'),
        'specs_ar': ('علف مركز لعجول التسمين لزيادة الوزن، عبوات 50 كجم. '
                     'نباتي مع بريمكس DSM.'),
        'recipe': {'FF-CORN': 415, 'FF-SBM': 220, 'FF-WHEAT-BRAN': 150,
                   'FF-MOLASSES': 100, 'FF-COTTONSEED': 40,
                   'FF-LIMESTONE': 30, 'FF-DCP': 15, 'FF-SALT': 8,
                   'FF-PREMIX-CATTLE': 10, 'FF-TOXIN-BINDER': 5,
                   'FF-ANTIOXIDANT': 2, 'FF-GUT-HEALTH': 5},
    },
]

LINES = {
    'L1': {
        'name': 'FF Pellet Line 1', 'name_ar': 'خط الحبيبات 1',
        'capacity_limit': 400, 'units_per_hour': 25, 'oee_target': 85,
        'quantity': 400,
        'products': ['BR-GROWER', 'BR-SUPER', 'BR-FINISHER',
                     'LY-PRODUCTION'],
    },
    'L2': {
        'name': 'FF Pellet Line 2', 'name_ar': 'خط الحبيبات 2',
        'capacity_limit': 480, 'units_per_hour': 30, 'oee_target': 88,
        'quantity': 480,
        'products': ['BR-GROWER', 'LY-GROWER', 'CT-CONC', 'DY-CONC'],
    },
    'L3': {
        'name': 'FF Mash and Crumble Line', 'name_ar': 'خط الطحن والتفتيت',
        'capacity_limit': 240, 'units_per_hour': 15, 'oee_target': 82,
        'quantity': 240,
        'products': ['BR-STARTER', 'LY-STARTER', 'CF-CONC', 'CT-CONC'],
    },
}

STAGES = [
    ('Grinding', 'الطحن', 120, 'FF-WC-GRIND',
     'Grind raw ingredients to the target particle size.',
     'طحن المواد الخام إلى الحجم المستهدف.'),
    ('Mixing', 'الخلط', 90, 'FF-WC-MIX',
     'Batch and mix ingredients with premix and additives.',
     'توزين وخلط المكونات مع البريمكس والإضافات.'),
    ('Pelleting', 'التحبيب', 180, 'FF-WC-PELLET',
     'Condition and press the mash into pellets.',
     'تكييف العلف وكبسه إلى حبيبات.'),
    ('Cooling', 'التبريد', 60, 'FF-WC-COOL',
     'Cool pellets to ambient temperature.',
     'تبريد الحبيبات إلى درجة حرارة الغرفة.'),
    ('Bagging', 'التعبئة', 90, 'FF-WC-PACK',
     'Weigh, bag and palletise finished feed.',
     'توزين وتعبئة العلف النهائي على منصات.'),
]
CRUMBLE_STAGE = ('Crumbling', 'التفتيت', 60, 'FF-WC-CRUMBLE',
                 'Crumble pellets for young birds.',
                 'تفتيت الحبيبات لتناسب الطيور الصغيرة.')

INSTRUCTIONS = [
    ('FF Feed grinding and batching', 'طحن وتوزين الأعلاف',
     'Grind, weigh and mix raw materials according to the approved formula.',
     'طحن وتوزين وخلط المواد الخام حسب التركيبة المعتمدة.',
     'Hammer mill, batching scale, mixer',
     'طاحونة، ميزان توزين، خلاط'),
    ('FF Pelleting and cooling', 'التحبيب والتبريد',
     'Condition, pellet and cool the mixed feed to the target durability.',
     'تكييف وكبس وتبريد العلف المخلوط للوصول إلى المتانة المستهدفة.',
     'Pellet mill, conditioner, cooler',
     'مكبس حبيبات، مكيف، مبرد'),
    ('FF Bagging and palletising', 'التعبئة والتستيف',
     'Weigh 50 kg bags, sew, label and palletise finished feed.',
     'توزين عبوات 50 كجم وخياطتها ووسمها وتستيفها.',
     'Bagging scale, sewing machine, pallet jack',
     'ميزان تعبئة، ماكينة خياطة، رافعة منصات'),
]


class Command(BaseCommand):
    help = ('Seed a demo feed mill: products, BOMs, materials and one month '
            'of production, quality and stock data.')

    def add_arguments(self, parser):
        parser.add_argument(
            '--days', type=int, default=30,
            help='Number of production days to generate (1-90).')
        parser.add_argument(
            '--end-date', default=None,
            help='Last production day as YYYY-MM-DD (default: today).')
        parser.add_argument(
            '--reset', action='store_true',
            help='Delete the existing feed demo rows before seeding again.')

    def handle(self, *args, **options):
        days = options['days']
        if not 1 <= days <= 90:
            raise CommandError('--days must be between 1 and 90.')

        end_date = timezone.localdate()
        if options['end_date']:
            try:
                end_date = datetime.strptime(
                    options['end_date'], '%Y-%m-%d').date()
            except ValueError:
                raise CommandError('Use --end-date YYYY-MM-DD.')
        start_date = end_date - timedelta(days=days - 1)

        existing = ProductionOrder.objects.filter(
            order_number__startswith=DEMO_PREFIX).count()
        if existing and not options['reset']:
            self.stdout.write(self.style.WARNING(
                f'{existing} feed demo order(s) already exist. '
                'Use --reset to delete and rebuild them.'))
            return

        self.counters = {
            'orders': 0, 'logs': 0, 'movements': 0, 'inspections': 0,
            'work_orders': 0, 'downtime': 0,
        }
        self.movements = []
        self.logs = []
        self.inspections = []
        self.downtimes = []
        self.rework_orders = set()
        if days >= 7:
            day = start_date + timedelta(days=days - 6)
            self.rework_orders.add(f'FF-{day:%Y%m%d}-L1')
        if days >= 10:
            day = start_date + timedelta(days=days - 9)
            self.rework_orders.add(f'FF-{day:%Y%m%d}-L2')

        with transaction.atomic():
            if options['reset']:
                self._reset()
            self._seed(start_date, end_date, days)

        self._report(start_date, end_date)

    # -- reset -----------------------------------------------------------
    def _reset(self):
        """Delete only rows owned by this demo (all have FF prefixes)."""
        orders = ProductionOrder.objects.filter(
            order_number__startswith=DEMO_PREFIX)
        Inspection.objects.filter(
            work_order__production_order__in=orders).delete()
        WorkOrder.objects.filter(production_order__in=orders).delete()
        DowntimeEvent.objects.filter(production_order__in=orders).delete()
        StockMovement.objects.filter(
            Q(reference__startswith=DEMO_PREFIX) |
            Q(production_order__in=orders),
        ).delete()
        orders.delete()
        Product.objects.filter(sku__startswith='FG-FF-').delete()
        BOM.objects.filter(product_code__startswith='FG-FF-').delete()
        StockBalance.objects.filter(
            Q(material__code__startswith=DEMO_PREFIX) |
            Q(warehouse__code__startswith=DEMO_PREFIX),
        ).delete()
        Material.objects.filter(code__startswith=DEMO_PREFIX).delete()
        ProductionLine.objects.filter(
            line_name__startswith='FF ').delete()
        WorkCenter.objects.filter(code__startswith=DEMO_PREFIX).delete()
        Warehouse.objects.filter(code__startswith=DEMO_PREFIX).delete()

    # -- master data -----------------------------------------------------
    def _users(self):
        users = {}
        for role_name in (
                'admin', 'production_manager', 'production_planner',
                'supervisor', 'operator', 'quality_control_manager',
                'quality_control_inspector'):
            role, _ = Role.objects.get_or_create(name=role_name)
            existing = User.objects.filter(role=role).first()
            if existing is None:
                existing = User.objects.filter(
                    email=f'{role_name}@fpms.local').first()
            if existing is None:
                existing = User.objects.create_user(
                    email=f'{role_name.replace("_", ".")}@fpms.local',
                    full_name=role.get_name_display(),
                    password=PASSWORD,
                    role=role,
                    preferred_language='ar',
                )
            elif existing.role_id != role.id:
                existing.role = role
                existing.save(update_fields=['role'])
            users[role_name] = existing
        return users

    def _warehouses(self):
        result = {}
        for code, name, name_ar, location, location_ar in WAREHOUSES:
            warehouse, _ = Warehouse.objects.get_or_create(
                code=code,
                defaults={
                    'name': name, 'name_ar': name_ar,
                    'location': location, 'location_ar': location_ar,
                },
            )
            result[code] = warehouse
        return result

    def _work_centers(self):
        result = {}
        for code, name, name_ar, location, location_ar in WORK_CENTERS:
            center, _ = WorkCenter.objects.get_or_create(
                code=code,
                defaults={
                    'name': name, 'name_ar': name_ar,
                    'location': location, 'location_ar': location_ar,
                },
            )
            result[code] = center
        return result

    def _lines(self):
        result = {}
        for key, spec in LINES.items():
            line, _ = ProductionLine.objects.get_or_create(
                line_name=spec['name'],
                defaults={
                    'line_name_ar': spec['name_ar'],
                    'capacity_limit': spec['capacity_limit'],
                    'oee_target': spec['oee_target'],
                    'units_per_hour': spec['units_per_hour'],
                    'status': 'Active',
                    'maintenance_schedule': 'Weekly',
                    'maintenance_schedule_ar': 'أسبوعي',
                    'preferred_shift': 'Day',
                    'preferred_shift_ar': 'الصباحية',
                },
            )
            line.work_centers.set([
                self.work_centers['FF-WC-GRIND'],
                self.work_centers['FF-WC-MIX'],
                self.work_centers['FF-WC-PELLET'],
                self.work_centers['FF-WC-COOL'],
                self.work_centers['FF-WC-PACK'],
            ])
            result[key] = line
        return result

    def _shifts(self):
        result = {}
        defaults = (
            ('Day', 'الصباحية', time(6, 0), time(14, 0), 1),
            ('Evening', 'المسائية', time(14, 0), time(22, 0), 2),
            ('Night', 'الليلية', time(22, 0), time(6, 0), 3),
        )
        for name, name_ar, start, end, sequence in defaults:
            shift, _ = Shift.objects.get_or_create(
                name=name,
                defaults={
                    'name_ar': name_ar, 'start_time': start,
                    'end_time': end, 'sequence': sequence,
                },
            )
            result[name] = shift
        return result

    def _seed(self, start_date, end_date, days):
        self.users = self._users()
        self.warehouses = self._warehouses()
        self.work_centers = self._work_centers()
        self.lines = self._lines()
        self.shifts = self._shifts()

        plan, daily_need = self._plan(start_date, days)
        self.plan = plan
        self.daily_need = daily_need
        self.day_count = days
        self.materials = self._materials(daily_need, days)
        self.products = self._products()
        self.instructions = self._instructions()
        self.stock = self._stock_snapshot()

        self._execute_plan(start_date)
        self._returns(plan)
        self._stocktakes(end_date)
        self._flush_timestamps()

    # -- planning and catalogue -----------------------------------------
    @staticmethod
    def _aware(day, hour=0, minute=0):
        return timezone.make_aware(datetime.combine(
            day, time(hour, minute)))

    def _plan(self, start_date, days):
        products = {spec['key']: spec for spec in PRODUCTS}
        today = timezone.localdate()
        now = timezone.now()
        daily_need = {spec[0]: [Decimal('0')] * days for spec in MATERIALS}
        plan = []

        for offset in range(days):
            day = start_date + timedelta(days=offset)
            for line_key, line_spec in LINES.items():
                product_key = line_spec['products'][
                    offset % len(line_spec['products'])]
                status = 'Completed'
                progress = Decimal('1')

                if day == today:
                    elapsed = (
                        now - self._aware(day, 6)).total_seconds() / 3600
                    hours = min(ORDER_SHIFT_HOURS, max(0.0, elapsed))
                    progress = Decimal(str(round(
                        hours / ORDER_SHIFT_HOURS, 4)))
                    if progress >= 1:
                        status = 'Completed'
                    elif progress <= 0:
                        status = 'Pending'
                    else:
                        status = 'In Progress'
                elif days > 12 and offset == 9 and line_key == 'L3':
                    status, progress = 'Cancelled', Decimal('0')
                elif offset == days - 2 and line_key == 'L2':
                    status, progress = 'On Hold', Decimal('0.65')

                plan.append({
                    'day': day,
                    'offset': offset,
                    'line': line_key,
                    'product': product_key,
                    'quantity': line_spec['quantity'],
                    'order_number': f'FF-{day:%Y%m%d}-{line_key}',
                    'progress': progress,
                    'status': status,
                })

                if status == 'Cancelled':
                    continue
                recipe = products[product_key]['recipe']
                for code, kg in recipe.items():
                    daily_need[code][offset] += (
                        Decimal(kg) * line_spec['quantity'])
                daily_need['FF-BAG-50'][offset] += (
                    Decimal(20) * line_spec['quantity'])
        return plan, daily_need

    def _materials(self, daily_need, days):
        result = {}
        self.material_specs = {spec[0]: spec for spec in MATERIALS}
        for spec in MATERIALS:
            code, name, name_ar, category, unit, cost, warehouse = spec[:7]
            average = sum(daily_need[code]) / days
            reorder = (average * Decimal(spec[7])).quantize(
                Decimal('0.001'))
            safety = (average * Decimal(spec[8])).quantize(
                Decimal('0.001'))
            material, _ = Material.objects.get_or_create(
                code=code,
                defaults={
                    'name': name, 'name_ar': name_ar,
                    'category': category, 'unit': unit,
                    'unit_cost': Decimal(cost),
                    'reorder_point': reorder,
                    'safety_stock': safety,
                    'notes': spec[9], 'notes_ar': spec[10],
                },
            )
            material.reorder_point = reorder
            material.safety_stock = safety
            material.save(update_fields=[
                'reorder_point', 'safety_stock', 'updated_at'])
            result[code] = material
        return result

    def _products(self):
        result = {}
        for spec in PRODUCTS:
            bom, _ = BOM.objects.get_or_create(
                product_code=spec['sku'], version='1.0',
                defaults={
                    'name': f"FF {spec['name']} BOM",
                    'name_ar': f"تركيبة {spec['name_ar']}",
                    'status': 'Approved',
                },
            )
            product, _ = Product.objects.get_or_create(
                sku=spec['sku'],
                defaults={
                    'name': spec['name'], 'name_ar': spec['name_ar'],
                    'category': 'Food',
                    'specifications': spec['specs'],
                    'specifications_ar': spec['specs_ar'],
                    'bom': bom,
                },
            )
            changed = []
            if product.bom_id != bom.id:
                product.bom = bom
                changed.append('bom')
            if changed:
                product.save(update_fields=changed)

            workflow, _ = Workflow.objects.get_or_create(
                product=product, name=f"FF {spec['name']} routing",
                defaults={
                    'description': ('Grinding, mixing, pelleting, cooling '
                                    'and bagging.'),
                    'description_ar': ('طحن وخلط وتحبيب وتبريد وتعبئة.'),
                    'name_ar': f"مسار {spec['name_ar']}",
                },
            )
            if product.workflow_id != workflow.id:
                product.workflow = workflow
                product.save(update_fields=['workflow'])

            stages = list(STAGES)
            if spec['form'] == 'crumble':
                stages.insert(4, CRUMBLE_STAGE)
            for name, name_ar, duration, wc_code, desc, desc_ar in stages:
                Stage.objects.get_or_create(
                    workflow=workflow, name=name,
                    defaults={
                        'name_ar': name_ar, 'description': desc,
                        'description_ar': desc_ar, 'duration': duration,
                        'assigned_work_center': self.work_centers[wc_code],
                    },
                )

            for code, quantity in spec['recipe'].items():
                material = self.materials[code]
                Component.objects.update_or_create(
                    bom=bom, part_number=code,
                    defaults={
                        'name': material.name, 'name_ar': material.name_ar,
                        'quantity': quantity, 'unit': material.unit,
                        'unit_cost': material.unit_cost,
                        'material': material,
                    },
                )
            bag = self.materials['FF-BAG-50']
            Component.objects.update_or_create(
                bom=bom, part_number='FF-BAG-50',
                defaults={
                    'name': bag.name, 'name_ar': bag.name_ar,
                    'quantity': 20, 'unit': bag.unit,
                    'unit_cost': bag.unit_cost, 'material': bag,
                },
            )
            result[spec['key']] = product
        return result

    def _instructions(self):
        result = {}
        for title, title_ar, steps, steps_ar, tools, tools_ar in INSTRUCTIONS:
            instruction, _ = WorkInstruction.objects.get_or_create(
                title=title,
                defaults={
                    'task_steps': steps, 'task_steps_ar': steps_ar,
                    'tools_required': tools, 'tools_required_ar': tools_ar,
                    'materials_required': 'Feed ingredients and premix',
                    'materials_required_ar': 'مواد العلف والبريمكس',
                    'step_description': steps,
                    'step_description_ar': steps_ar,
                    'title_ar': title_ar, 'status': 'Completed',
                },
            )
            result[title] = instruction
        return result

    def _stock_snapshot(self):
        stock = {spec[0]: Decimal('0') for spec in MATERIALS}
        rows = StockBalance.objects.filter(
            material__code__in=stock).select_related('material')
        for row in rows:
            stock[row.material.code] += row.quantity
        return stock

    # -- execution -------------------------------------------------------
    def _execute_plan(self, start_date):
        by_day = {}
        for item in self.plan:
            by_day.setdefault(item['day'], []).append(item)

        for day in sorted(by_day):
            offset = (day - start_date).days
            self._receipts(day, offset)
            orders = []
            for item in by_day[day]:
                order = self._order(item)
                if order is not None:
                    orders.append((item['line'], order))
            self._downtime(day, offset, orders)

    def _receipts(self, day, offset):
        for spec in MATERIALS:
            code = spec[0]
            future = sum(
                self.daily_need[code][offset:offset + LOOKAHEAD_DAYS])
            target = (future * STOCK_BUFFER).quantize(Decimal('0.001'))
            shortfall = target - self.stock[code]
            if shortfall <= 0:
                continue
            reference = f'FF-GRN-{day:%Y%m%d}-{code}'
            if StockMovement.objects.filter(reference=reference).exists():
                continue
            material = self.materials[code]
            quantity = shortfall.quantize(Decimal('0.001'))
            movement = StockMovement.objects.create(
                material=material,
                warehouse=self.warehouses[spec[6]],
                movement_type='receipt',
                quantity=quantity,
                unit_cost=material.unit_cost,
                reference=reference,
                notes='Feed mill replenishment.',
                notes_ar='توريد مواد لمصنع الأعلاف.',
                created_by=self.users['production_manager'],
            )
            self._track_movement(movement, self._aware(day, 5, 30))
            self.stock[code] += quantity

    def _order(self, item):
        if ProductionOrder.objects.filter(
                order_number=item['order_number']).exists():
            return None
        product = self.products[item['product']]
        line = self.lines[item['line']]
        start = self._aware(item['day'], 6)
        end = self._aware(item['day'], 22)
        priorities = ['Medium', 'High', 'Medium', 'Low', 'Urgent']
        priority = priorities[item['offset'] % len(priorities)]
        order = ProductionOrder.objects.create(
            order_number=item['order_number'],
            order_name=f"{product.name} - {item['quantity']} t",
            order_name_ar=f"{product.name_ar} - {item['quantity']} طن",
            priority=priority,
            product=product,
            quantity=item['quantity'],
            start_date=start,
            end_date=end,
            production_line=line,
            status='Pending',
            notes='Feed mill demo order.',
            notes_ar='أمر إنتاج تجريبي لمصنع الأعلاف.',
            created_by=self.users['production_planner'],
            created_at=start - timedelta(days=2, hours=-4),
            updated_at=start - timedelta(days=2, hours=-4),
        )
        order.sync_stage_executions()
        stages = list(order.stage_executions.order_by('sequence'))

        if item['status'] == 'Cancelled':
            ProductionOrderStage.objects.filter(
                production_order=order).update(status='Cancelled')
            ProductionOrder.objects.filter(pk=order.pk).update(
                status='Cancelled', updated_at=start)
            self.counters['orders'] += 1
            return order

        progress = item['progress']
        work_order = None
        if progress > 0:
            work_order = self._work_order(item, order, stages, progress)
        self._logs(item, order, work_order, stages, progress)
        self._stages(item, order, stages, progress)
        order.recalculate_execution()

        ProductionOrder.objects.filter(pk=order.pk).update(
            status=item['status'],
            actual_start=start if progress > 0 else None,
            actual_end=end if progress >= 1 else None,
            updated_at=end if progress >= 1 else timezone.now(),
        )
        self._requirements_and_issues(item, order, stages, progress)
        if item['status'] == 'Completed':
            self._inspection(item, order, work_order, stages)
        self.counters['orders'] += 1
        return order

    def _work_order(self, item, order, stages, progress):
        form = next(spec['form'] for spec in PRODUCTS
                    if spec['key'] == item['product'])
        instruction_title = {
            'crumble': 'FF Bagging and palletising',
            'pellet': 'FF Pelleting and cooling',
            'meal': 'FF Feed grinding and batching',
        }[form]
        start = order.start_date
        end = order.end_date
        work_order = WorkOrder.objects.create(
            number=f"FF-WO-{order.order_number}",
            name=f"{order.order_name} work order",
            name_ar=f"أمر عمل {order.order_name_ar}",
            quantity_required=order.quantity,
            due_date=end,
            priority=order.priority,
            status='Pending',
            work_instruction=self.instructions[instruction_title],
            production_line=order.production_line,
            production_order=order,
            assigned_supervisor=self.users['supervisor'],
            notes='Feed mill demo work order.',
            notes_ar='أمر عمل تجريبي لمصنع الأعلاف.',
            created_by=self.users['production_planner'],
            created_at=start - timedelta(days=1),
            updated_at=start - timedelta(days=1),
        )
        limit = min(len(stages) - 1, int(progress * len(stages)))
        for index, stage in enumerate(stages, start=1):
            if progress >= 1 or index - 1 < limit:
                card_status = 'Completed'
            elif index - 1 == limit:
                card_status = ('On Hold' if item['status'] == 'On Hold'
                               else 'In Progress')
            else:
                card_status = 'Not Started'
            JobCard.objects.create(
                work_order=work_order,
                sequence=index,
                task_name=stage.stage_name,
                task_name_ar=stage.stage_name_ar,
                required_tools='Standard feed mill equipment',
                required_tools_ar='معدات مصنع الأعلاف القياسية',
                required_materials='Ingredients per approved formula',
                required_materials_ar='مكونات حسب التركيبة المعتمدة',
                status=card_status,
                assigned_to=stage.assigned_work_center,
                operator=self.users['operator'],
                planned_start=stage.planned_start,
                planned_end=stage.planned_end,
                actual_start=(
                    stage.planned_start if card_status == 'Completed'
                    else None),
                actual_end=(
                    stage.planned_end if card_status == 'Completed'
                    else None),
                quantity_completed=(
                    order.quantity if card_status == 'Completed' else 0),
                created_at=start - timedelta(days=1),
                updated_at=start - timedelta(days=1),
            )
        if progress >= 1:
            status = 'Completed'
        elif item['status'] == 'On Hold':
            status = 'On Hold'
        else:
            status = 'In Progress'
        WorkOrder.objects.filter(pk=work_order.pk).update(
            status=status,
            released_at=start - timedelta(days=1),
            started_at=start if progress > 0 else None,
            completed_at=end if progress >= 1 else None,
            updated_at=end if progress >= 1 else timezone.now(),
        )
        self.counters['work_orders'] += 1
        return work_order

    def _logs(self, item, order, work_order, stages, progress):
        fractions = []
        if progress >= 1:
            fractions = [('Day', Decimal('0.5')), ('Evening', Decimal('0.5'))]
        elif item['status'] == 'On Hold':
            fractions = [('Day', Decimal('0.5')),
                         ('Evening', Decimal('0.15'))]
        else:
            now = timezone.now()
            day_hours = min(8.0, max(
                0.0, (now - self._aware(item['day'], 6)).total_seconds()
                / 3600))
            evening_hours = min(8.0, max(
                0.0, (now - self._aware(item['day'], 14)).total_seconds()
                / 3600))
            fractions = [('Day', Decimal(str(round(day_hours / 16, 4)))),
                         ('Evening', Decimal(str(round(
                             evening_hours / 16, 4))))]

        stage = stages[min(len(stages) - 1, int(progress * len(stages)))]
        for shift_name, fraction in fractions:
            if fraction <= 0:
                continue
            planned = int(round(order.quantity * fraction))
            if planned <= 0:
                continue
            scrap = max(1, int(round(planned * 0.004))) if planned >= 20 else 0
            rework = (max(1, int(round(planned * 0.002)))
                      if planned >= 50 else 0)
            good = planned - scrap - rework
            if good <= 0:
                continue
            hours = float(fraction) * 16
            log = ProductionLog.objects.create(
                date=item['day'],
                shift=self.shifts[shift_name],
                production_line=order.production_line,
                production_order=order,
                work_order=work_order,
                stage_execution=stage,
                operator=self.users['operator'],
                quantity_good=good,
                quantity_scrapped=scrap,
                quantity_reworked=rework,
                notes=f'{shift_name} shift output.',
                notes_ar=f'إنتاج الوردية {shift_name}.',
                created_by=self.users['supervisor'],
            )
            shift_start = self._aware(
                item['day'], 6 if shift_name == 'Day' else 14)
            log.created_at = shift_start + timedelta(hours=min(hours, 8))
            self.logs.append(log)
            self.counters['logs'] += 1

    def _stages(self, item, order, stages, progress):
        if progress <= 0:
            return
        if progress >= 1:
            limit = len(stages)
        else:
            limit = min(len(stages) - 1, int(progress * len(stages)))
        for index, stage in enumerate(stages):
            if index < limit or (progress >= 1):
                status = 'Completed'
            elif index == limit:
                status = ('On Hold' if item['status'] == 'On Hold'
                          else 'In Progress')
            else:
                status = 'Pending'
            stage.status = status
            if status in ('Completed', 'In Progress', 'On Hold'):
                stage.actual_start = stage.planned_start
            if status == 'Completed':
                stage.actual_end = stage.planned_end
                stage.quantity_in = order.quantity
                stage.quantity_out = order.quantity
            elif status in ('In Progress', 'On Hold'):
                stage.quantity_in = order.quantity
                stage.quantity_out = int(round(
                    order.quantity * (
                        progress - Decimal(index) / Decimal(len(stages)))))
            else:
                stage.actual_start = None
                stage.actual_end = None
                stage.quantity_in = 0
                stage.quantity_out = 0
            stage.save()

    def _track_movement(self, movement, created_at):
        movement.created_at = created_at
        self.movements.append(movement)
        self.counters['movements'] += 1

    def _requirements_and_issues(self, item, order, stages, progress):
        bom = order.product.bom
        if bom is None:
            return
        components = list(
            bom.components.select_related('material').filter(
                material__isnull=False))
        requirements = [
            OrderMaterial(
                production_order=order,
                material=component.material,
                required_quantity=(
                    Decimal(component.quantity) * order.quantity
                ).quantize(Decimal('0.001')),
            )
            for component in components
        ]
        OrderMaterial.objects.bulk_create(
            requirements, ignore_conflicts=True)
        if progress <= 0:
            return

        stage = stages[-1] if progress >= 1 else stages[
            min(len(stages) - 1, int(progress * len(stages)))]
        for component in components:
            material = component.material
            required = Decimal(component.quantity) * order.quantity
            issued = (required * progress).quantize(Decimal('0.001'))
            if issued <= 0:
                continue
            if self.stock[material.code] < issued:
                raise CommandError(
                    f'Stock shortfall for {material.code} on '
                    f'{order.order_number}: need {issued}, have '
                    f'{self.stock[material.code]}.')
            movement = StockMovement.objects.create(
                material=material,
                warehouse=self.warehouses[
                    self.material_specs[material.code][6]],
                movement_type='issue',
                quantity=issued,
                unit_cost=material.unit_cost,
                production_order=order,
                stage_execution=stage,
                reference=f"FF-MO-{order.order_number}",
                notes='Issued to the feed mill.',
                notes_ar='صرف لمصنع الأعلاف.',
                created_by=self.users['supervisor'],
            )
            self._track_movement(
                movement, order.start_date - timedelta(minutes=15))
            self.stock[material.code] -= issued

    def _inspection(self, item, order, work_order, stages):
        if work_order is None:
            return
        cards = list(work_order.job_cards.order_by('sequence'))
        rework = order.order_number in self.rework_orders
        scrap = sum(
            log.quantity_scrapped
            for log in order.production_logs.all())
        defect = max(1, min(20, scrap)) if rework else 0
        inspection = Inspection.objects.create(
            work_order=work_order,
            stage_execution=stages[-1],
            inspected_quantity=order.quantity,
            sample_size=20,
            defect_quantity=defect,
            lot_number=f"LOT-{order.order_number}",
            final_decision='rework' if rework else 'approve',
            defect_type='moisture' if rework else '',
            defect_type_ar='رطوبة' if rework else '',
            severity='major' if rework else '',
            affected_component='Pellet' if rework else '',
            affected_component_ar='حبيبات' if rework else '',
            description=(
                'Moisture above the finished-feed specification.'
                if rework else
                'Finished feed released after laboratory approval.'),
            description_ar=(
                'الرطوبة أعلى من مواصفة العلف النهائي.'
                if rework else
                'أُفرج عن العلف النهائي بعد اعتماد المختبر.'),
            inspector=self.users['quality_control_inspector'],
            approved_by=(
                None if rework
                else self.users['quality_control_manager']),
            approved_at=(
                None if rework else order.end_date + timedelta(hours=2)),
            ncr_number=(
                f"FF-NCR-{item['day']:%Y%m%d}-{item['line']}"
                if rework else None),
        )
        inspection.created_at = order.end_date + timedelta(hours=1)
        self.inspections.append(inspection)
        self.counters['inspections'] += 1

        measurements = {
            'Grinding': 'Particle size 1.2 mm',
            'Mixing': 'Crude protein 21.4%',
            'Pelleting': 'Pellet durability 96%',
            'Cooling': 'Moisture 11.8%',
            'Crumbling': 'Fines 2.1%',
            'Bagging': 'Bag weight 50.0 kg',
        }
        for card in cards:
            failed = rework and card.task_name in ('Cooling', 'Bagging')
            InspectionChecklist.objects.create(
                inspection=inspection,
                job_card=card,
                state='fail' if failed else 'pass',
                measured_value=(
                    'Moisture 13.6%' if failed
                    else measurements.get(card.task_name, 'Within spec')),
                note_ar=('خارج المواصفة' if failed else 'مطابق للمواصفة'),
            )
        if rework:
            ReworkRequest.objects.create(
                inspection=inspection,
                status='completed',
                assigned_to=self.users['supervisor'],
                due_date=item['day'] + timedelta(days=3),
                quantity=defect,
                notes='Re-dry and re-test the affected lot.',
                notes_ar='إعادة التجفيف واختبار الدفعة المتأثرة.',
                completed_by=self.users['operator'],
                completed_at=order.end_date + timedelta(days=1),
            )

    def _downtime(self, day, offset, orders):
        reasons = ['breakdown', 'setup', 'material_shortage', 'utility',
                   'quality']
        for index, (line_key, order) in enumerate(orders):
            if order.status == 'Cancelled':
                continue
            if offset % 4 != index:
                continue
            start = self._aware(day, 10 + index)
            if start >= timezone.now():
                continue
            duration = 30 + (offset * 7 + index * 13) % 90
            stage = order.stage_executions.order_by('sequence').first()
            event = DowntimeEvent.objects.create(
                production_line=order.production_line,
                production_order=order,
                stage_execution=stage,
                started_at=start,
                ended_at=start + timedelta(minutes=duration),
                reason=reasons[offset % len(reasons)],
                notes='Feed mill demo downtime.',
                notes_ar='توقف تجريبي في مصنع الأعلاف.',
                created_by=self.users['supervisor'],
            )
            event.created_at = start
            self.downtimes.append(event)
            self.counters['downtime'] += 1

    # -- closing stock events -------------------------------------------
    def _returns(self, plan):
        picks = []
        for item in reversed(plan):
            if item['status'] == 'Completed' and item['line'] in (
                    'L1', 'L2'):
                picks.append(item)
                if len(picks) == 2:
                    break
        for item, code, quantity in zip(
                picks, ('FF-CORN', 'FF-SBM'),
                (Decimal('800'), Decimal('400'))):
            material = self.materials[code]
            movement = StockMovement.objects.create(
                material=material,
                warehouse=self.warehouses[
                    self.material_specs[code][6]],
                movement_type='return',
                quantity=quantity,
                unit_cost=material.unit_cost,
                reference=f"FF-RET-{item['order_number']}",
                notes='Unused material returned to store.',
                notes_ar='إرجاع مواد غير مستخدمة إلى المخزن.',
                created_by=self.users['supervisor'],
            )
            self._track_movement(
                movement, self._aware(item['day'], 21))
            self.stock[code] += quantity

    def _stocktakes(self, end_date):
        counts = (
            ('FF-CORN', Decimal('0.0015')),
            ('FF-SBM', Decimal('-0.0012')),
            ('FF-WHEAT-BRAN', Decimal('0.0020')),
            ('FF-BAG-50', Decimal('-0.0010')),
        )
        for code, factor in counts:
            difference = (self.stock[code] * factor).quantize(
                Decimal('0.001'))
            if difference == 0:
                continue
            movement = StockMovement.objects.create(
                material=self.materials[code],
                warehouse=self.warehouses[
                    self.material_specs[code][6]],
                movement_type='adjustment',
                quantity=difference,
                unit_cost=self.materials[code].unit_cost,
                reference=f'FF-COUNT-{end_date:%Y%m%d}-{code}',
                notes='Month-end physical count adjustment.',
                notes_ar='تسوية الجرد الفعلي آخر الشهر.',
                created_by=self.users['production_manager'],
            )
            self._track_movement(
                movement, self._aware(end_date, 20))
            self.stock[code] += difference

    def _flush_timestamps(self):
        if self.movements:
            StockMovement.objects.bulk_update(
                self.movements, ['created_at'], batch_size=500)
        if self.logs:
            ProductionLog.objects.bulk_update(
                self.logs, ['created_at'], batch_size=500)
        if self.inspections:
            Inspection.objects.bulk_update(
                self.inspections, ['created_at'], batch_size=500)
        if self.downtimes:
            DowntimeEvent.objects.bulk_update(
                self.downtimes, ['created_at'], batch_size=500)

    def _report(self, start_date, end_date):
        orders = ProductionOrder.objects.filter(
            order_number__startswith=DEMO_PREFIX)
        active = orders.exclude(status='Cancelled')
        total_tons = sum(active.values_list('quantity', flat=True))
        good = sum(ProductionLog.objects.filter(
            production_order__in=orders).values_list(
            'quantity_good', flat=True))
        self.stdout.write(self.style.SUCCESS(
            f'Feed demo ready: {start_date:%Y-%m-%d} to '
            f'{end_date:%Y-%m-%d}'))
        self.stdout.write(
            f'  orders: {self.counters["orders"]} '
            f'({total_tons:,} planned tonnes, {good:,} good tonnes)')
        self.stdout.write(
            f'  shift logs: {self.counters["logs"]}, '
            f'work orders: {self.counters["work_orders"]}, '
            f'inspections: {self.counters["inspections"]}, '
            f'downtime: {self.counters["downtime"]}')
        self.stdout.write(
            f'  stock movements: {self.counters["movements"]} '
            f'(receipts, issues, returns and counts)')
        self.stdout.write(
            f'  users: 7 demo roles at *@fpms.local '
            f'(password {PASSWORD})')
        self.stdout.write(
            '  reset with: python manage.py seed_feed_demo --reset')
