from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import (
    Material,
    OrderMaterial,
    StockBalance,
    StockMovement,
    Warehouse,
)


class WarehouseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Warehouse
        fields = [
            'id', 'name', 'name_ar', 'code', 'location', 'location_ar',
            'is_active', 'created_at',
        ]
        read_only_fields = ['created_at']


class MaterialSerializer(serializers.ModelSerializer):
    on_hand = serializers.DecimalField(
        max_digits=14, decimal_places=3, read_only=True)
    is_low_stock = serializers.SerializerMethodField()
    stock_value = serializers.SerializerMethodField()

    class Meta:
        model = Material
        fields = [
            'id', 'name', 'name_ar', 'code', 'category', 'unit',
            'unit_cost', 'reorder_point', 'safety_stock', 'is_active',
            'notes', 'notes_ar', 'on_hand', 'is_low_stock', 'stock_value',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['created_at', 'updated_at']

    def get_is_low_stock(self, obj) -> bool:
        return bool(obj.reorder_point and obj.on_hand <= obj.reorder_point)

    def get_stock_value(self, obj) -> str:
        return str(obj.stock_value)


class StockBalanceSerializer(serializers.ModelSerializer):
    material_name = serializers.CharField(
        source='material.name', read_only=True)
    material_name_ar = serializers.CharField(
        source='material.name_ar', read_only=True)
    material_code = serializers.CharField(
        source='material.code', read_only=True)
    unit = serializers.CharField(source='material.unit', read_only=True)
    unit_cost = serializers.DecimalField(
        source='material.unit_cost', max_digits=14, decimal_places=2,
        read_only=True)
    reorder_point = serializers.DecimalField(
        source='material.reorder_point', max_digits=14, decimal_places=3,
        read_only=True)
    warehouse_name = serializers.CharField(
        source='warehouse.name', read_only=True)
    warehouse_name_ar = serializers.CharField(
        source='warehouse.name_ar', read_only=True)
    warehouse_code = serializers.CharField(
        source='warehouse.code', read_only=True)
    is_low_stock = serializers.SerializerMethodField()
    value = serializers.SerializerMethodField()

    class Meta:
        model = StockBalance
        fields = [
            'id', 'material', 'material_name', 'material_name_ar',
            'material_code', 'unit', 'unit_cost', 'reorder_point',
            'warehouse', 'warehouse_name', 'warehouse_name_ar',
            'warehouse_code', 'quantity', 'is_low_stock', 'value',
            'updated_at',
        ]

    def get_is_low_stock(self, obj) -> bool:
        point = obj.material.reorder_point
        total = getattr(obj, 'material_total', None)
        if total is None:
            total = obj.material.on_hand
        return bool(point and total <= point)

    def get_value(self, obj) -> str:
        return str(obj.value)


class StockMovementSerializer(serializers.ModelSerializer):
    material_name = serializers.CharField(
        source='material.name', read_only=True)
    material_name_ar = serializers.CharField(
        source='material.name_ar', read_only=True)
    material_code = serializers.CharField(
        source='material.code', read_only=True)
    unit = serializers.CharField(source='material.unit', read_only=True)
    warehouse_name = serializers.CharField(
        source='warehouse.name', read_only=True)
    warehouse_name_ar = serializers.CharField(
        source='warehouse.name_ar', read_only=True)
    warehouse_code = serializers.CharField(
        source='warehouse.code', read_only=True)
    production_order_number = serializers.CharField(
        source='production_order.order_number', read_only=True)
    production_order_name = serializers.CharField(
        source='production_order.order_name', read_only=True)
    work_order_number = serializers.CharField(
        source='work_order.order_number', read_only=True)
    stage_name = serializers.CharField(
        source='stage_execution.stage_name', read_only=True)
    created_by_name = serializers.CharField(
        source='created_by.full_name', read_only=True)
    movement_type_display = serializers.CharField(
        source='get_movement_type_display', read_only=True)
    signed_quantity = serializers.DecimalField(
        max_digits=14, decimal_places=3, read_only=True)

    class Meta:
        model = StockMovement
        fields = [
            'id', 'material', 'material_name', 'material_name_ar',
            'material_code', 'unit', 'warehouse', 'warehouse_name',
            'warehouse_name_ar', 'warehouse_code', 'movement_type',
            'movement_type_display', 'quantity', 'signed_quantity',
            'unit_cost', 'production_order', 'production_order_number',
            'production_order_name', 'work_order', 'work_order_number',
            'stage_execution', 'stage_name', 'reference', 'notes',
            'notes_ar', 'transfer_group', 'created_by', 'created_by_name',
            'created_at',
        ]
        read_only_fields = ['created_by', 'created_at', 'transfer_group']

    def validate(self, attrs):
        stage = attrs.get('stage_execution')
        order = attrs.get('production_order')
        if stage and not order:
            attrs['production_order'] = stage.production_order
        elif stage and order and stage.production_order_id != order.pk:
            raise serializers.ValidationError({
                'stage_execution':
                    'The stage does not belong to the selected order.'})
        if attrs.get('unit_cost') is None:
            attrs['unit_cost'] = attrs['material'].unit_cost
        return attrs

    def create(self, validated_data):
        try:
            return super().create(validated_data)
        except DjangoValidationError as error:
            if hasattr(error, 'message_dict'):
                raise serializers.ValidationError(error.message_dict)
            raise serializers.ValidationError({'detail': error.messages})


class OrderMaterialSerializer(serializers.ModelSerializer):
    material_name = serializers.CharField(
        source='material.name', read_only=True)
    material_name_ar = serializers.CharField(
        source='material.name_ar', read_only=True)
    material_code = serializers.CharField(
        source='material.code', read_only=True)
    unit = serializers.CharField(source='material.unit', read_only=True)
    production_order_number = serializers.CharField(
        source='production_order.order_number', read_only=True)
    production_order_name = serializers.CharField(
        source='production_order.order_name', read_only=True)
    remaining_quantity = serializers.DecimalField(
        max_digits=14, decimal_places=3, read_only=True)
    shortage_quantity = serializers.DecimalField(
        max_digits=14, decimal_places=3, read_only=True)
    progress_percent = serializers.FloatField(read_only=True)
    is_complete = serializers.BooleanField(read_only=True)

    class Meta:
        model = OrderMaterial
        fields = [
            'id', 'production_order', 'production_order_number',
            'production_order_name', 'material', 'material_name',
            'material_name_ar', 'material_code', 'unit',
            'required_quantity', 'issued_quantity', 'remaining_quantity',
            'shortage_quantity', 'progress_percent', 'is_complete',
            'notes', 'notes_ar', 'created_at', 'updated_at',
        ]
        read_only_fields = [
            'issued_quantity', 'created_at', 'updated_at']
