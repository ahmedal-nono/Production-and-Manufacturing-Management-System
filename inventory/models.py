from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone


class Warehouse(models.Model):
    """A physical or logical stock location."""

    name = models.CharField(max_length=255)
    name_ar = models.CharField(max_length=255, blank=True, default='')
    code = models.CharField(max_length=50, unique=True)
    location = models.CharField(max_length=255, blank=True, default='')
    location_ar = models.CharField(max_length=255, blank=True, default='')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['code', 'name']
        indexes = [models.Index(fields=['code'])]

    def __str__(self):
        return f'{self.code} - {self.name}'


class Material(models.Model):
    """A stocked item: raw material, component, packaging or consumable."""

    CATEGORY_CHOICES = [
        ('raw', 'Raw material'),
        ('component', 'Component'),
        ('packaging', 'Packaging'),
        ('consumable', 'Consumable'),
    ]

    name = models.CharField(max_length=255)
    name_ar = models.CharField(max_length=255, blank=True, default='')
    code = models.CharField(max_length=64, unique=True)
    category = models.CharField(
        max_length=20, choices=CATEGORY_CHOICES, default='raw')
    unit = models.CharField(max_length=20, default='pcs')
    unit_cost = models.DecimalField(
        max_digits=14, decimal_places=2, default=Decimal('0'))
    reorder_point = models.DecimalField(
        max_digits=14, decimal_places=3, default=Decimal('0'),
        help_text='Alert when the total on-hand quantity falls to this level.')
    safety_stock = models.DecimalField(
        max_digits=14, decimal_places=3, default=Decimal('0'))
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True, default='')
    notes_ar = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['code', 'name']
        indexes = [
            models.Index(fields=['code']),
            models.Index(fields=['category']),
            models.Index(fields=['is_active']),
        ]

    def __str__(self):
        return f'{self.code} - {self.name}'

    def save(self, *args, **kwargs):
        self.updated_at = timezone.now()
        super().save(*args, **kwargs)

    @property
    def on_hand(self):
        if hasattr(self, 'on_hand_total'):
            return self.on_hand_total or Decimal('0')
        return (self.balances.aggregate(total=models.Sum('quantity'))
                .get('total') or Decimal('0'))

    @property
    def is_low_stock(self):
        return (self.reorder_point > 0 and
                self.on_hand <= self.reorder_point)

    @property
    def stock_value(self):
        return (self.on_hand * self.unit_cost).quantize(Decimal('0.01'))


class StockBalance(models.Model):
    """On-hand quantity for one material in one warehouse."""

    material = models.ForeignKey(
        Material, on_delete=models.CASCADE, related_name='balances')
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.CASCADE, related_name='balances')
    quantity = models.DecimalField(
        max_digits=14, decimal_places=3, default=Decimal('0'))
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['material__code', 'warehouse__code']
        unique_together = [('material', 'warehouse')]
        indexes = [
            models.Index(fields=['warehouse', 'material']),
        ]

    def __str__(self):
        return f'{self.material.code} @ {self.warehouse.code}: {self.quantity}'

    @property
    def value(self):
        return (self.quantity * self.material.unit_cost).quantize(
            Decimal('0.01'))


class StockMovement(models.Model):
    """An immutable stock transaction. Deleting it reverses the balance."""

    TYPE_CHOICES = [
        ('receipt', 'Receipt'),
        ('issue', 'Issue'),
        ('return', 'Return'),
        ('adjustment', 'Adjustment'),
    ]

    material = models.ForeignKey(
        Material, on_delete=models.PROTECT, related_name='movements')
    warehouse = models.ForeignKey(
        Warehouse, on_delete=models.PROTECT, related_name='movements')
    movement_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    unit_cost = models.DecimalField(
        max_digits=14, decimal_places=2, null=True, blank=True)
    production_order = models.ForeignKey(
        'workflow.ProductionOrder', on_delete=models.SET_NULL, null=True,
        blank=True, related_name='material_movements')
    work_order = models.ForeignKey(
        'work_instructions.WorkOrder', on_delete=models.SET_NULL, null=True,
        blank=True, related_name='material_movements')
    stage_execution = models.ForeignKey(
        'workflow.ProductionOrderStage', on_delete=models.SET_NULL, null=True,
        blank=True, related_name='material_movements')
    reference = models.CharField(max_length=120, blank=True, default='')
    notes = models.TextField(blank=True, default='')
    notes_ar = models.TextField(blank=True, default='')
    # Both legs of a warehouse-to-warehouse transfer share this UUID so the
    # pair can be deleted (and reversed) together.
    transfer_group = models.UUIDField(
        null=True, blank=True, editable=False, db_index=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True,
        blank=True, related_name='stock_movements')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at', '-id']
        indexes = [
            models.Index(fields=['material', '-created_at']),
            models.Index(fields=['warehouse', '-created_at']),
            models.Index(fields=['movement_type', '-created_at']),
            models.Index(fields=['production_order', '-created_at']),
        ]

    def __str__(self):
        return f'{self.get_movement_type_display()} {self.quantity} ' \
               f'{self.material.unit} of {self.material.name}'

    @property
    def signed_quantity(self):
        """The change this movement applies to the on-hand balance."""
        if self.movement_type == 'issue':
            return -self.quantity
        return self.quantity

    def clean(self):
        if self.quantity is None or self.quantity == 0:
            raise ValidationError({'quantity': 'Quantity cannot be zero.'})
        if self.movement_type != 'adjustment' and self.quantity < 0:
            raise ValidationError(
                {'quantity': 'Quantity must be positive for this movement.'})
        if self.stage_execution_id and not self.production_order_id:
            self.production_order_id = (
                self.stage_execution.production_order_id)
        if (self.stage_execution_id and self.production_order_id and
                self.stage_execution.production_order_id !=
                self.production_order_id):
            raise ValidationError({
                'stage_execution':
                    'The stage does not belong to the selected order.'})

    def _apply_balance(self, delta):
        balance, _ = StockBalance.objects.select_for_update().get_or_create(
            material=self.material,
            warehouse=self.warehouse,
            defaults={'quantity': Decimal('0')},
        )
        new_quantity = balance.quantity + delta
        if new_quantity < 0:
            raise ValidationError({
                'quantity':
                    f'Insufficient stock for {self.material.name} in '
                    f'{self.warehouse.name}. On hand: {balance.quantity} '
                    f'{self.material.unit}.',
            })
        balance.quantity = new_quantity
        balance.save(update_fields=['quantity', 'updated_at'])

    def save(self, *args, **kwargs):
        if not self._state.adding:
            raise ValidationError(
                'Stock movements cannot be edited. Delete and re-record it.')
        self.clean()
        with transaction.atomic():
            self._apply_balance(self.signed_quantity)
            super().save(*args, **kwargs)
            OrderMaterial.sync_for(
                self.production_order_id, self.material_id)

    def delete(self, *args, **kwargs):
        order_id = self.production_order_id
        material_id = self.material_id
        with transaction.atomic():
            siblings = []
            if self.transfer_group:
                siblings = list(
                    StockMovement.objects.select_for_update()
                    .filter(transfer_group=self.transfer_group)
                    .exclude(pk=self.pk))
            for movement in [self, *siblings]:
                movement._apply_balance(-movement.signed_quantity)
                super(StockMovement, movement).delete()
            OrderMaterial.sync_for(order_id, material_id)


class OrderMaterial(models.Model):
    """Material requirement for a production order (from the BOM or manual)."""

    production_order = models.ForeignKey(
        'workflow.ProductionOrder', on_delete=models.CASCADE,
        related_name='material_requirements')
    material = models.ForeignKey(
        Material, on_delete=models.PROTECT,
        related_name='order_requirements')
    required_quantity = models.DecimalField(
        max_digits=14, decimal_places=3, default=Decimal('0'))
    issued_quantity = models.DecimalField(
        max_digits=14, decimal_places=3, default=Decimal('0'))
    notes = models.TextField(blank=True, default='')
    notes_ar = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['material__code']
        unique_together = [('production_order', 'material')]
        indexes = [
            models.Index(fields=['production_order', 'material']),
        ]

    def __str__(self):
        return f'{self.production_order} - {self.material.code}'

    @property
    def remaining_quantity(self):
        remaining = self.required_quantity - self.issued_quantity
        return remaining if remaining > 0 else Decimal('0')

    @property
    def shortage_quantity(self):
        return max(self.remaining_quantity, Decimal('0'))

    @property
    def progress_percent(self):
        if not self.required_quantity:
            return 0
        percent = self.issued_quantity * 100 / self.required_quantity
        return round(min(float(percent), 100), 1)

    @property
    def is_complete(self):
        return self.issued_quantity >= self.required_quantity

    @classmethod
    def sync_for(cls, production_order_id, material_id):
        """Recompute issued quantity from the issue/return movements."""
        if not production_order_id or not material_id:
            return
        totals = StockMovement.objects.filter(
            production_order_id=production_order_id,
            material_id=material_id,
        ).aggregate(
            issued=models.Sum(
                'quantity', filter=models.Q(movement_type='issue')),
            returned=models.Sum(
                'quantity', filter=models.Q(movement_type='return')),
        )
        issued = (totals['issued'] or Decimal('0')) - (
            totals['returned'] or Decimal('0'))
        if issued < 0:
            issued = Decimal('0')
        cls.objects.filter(
            production_order_id=production_order_id,
            material_id=material_id,
        ).update(issued_quantity=issued, updated_at=timezone.now())
