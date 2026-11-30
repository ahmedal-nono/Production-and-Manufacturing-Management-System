from django.contrib import admin

from .models import Material, OrderMaterial, StockBalance, StockMovement, Warehouse


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'location', 'is_active')
    search_fields = ('code', 'name', 'name_ar')
    list_filter = ('is_active',)


@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'category', 'unit', 'unit_cost',
                    'reorder_point', 'is_active')
    search_fields = ('code', 'name', 'name_ar')
    list_filter = ('category', 'is_active')


@admin.register(StockBalance)
class StockBalanceAdmin(admin.ModelAdmin):
    list_display = ('material', 'warehouse', 'quantity', 'updated_at')
    search_fields = ('material__code', 'material__name', 'warehouse__code')
    list_filter = ('warehouse',)


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'material', 'warehouse', 'movement_type',
                    'quantity', 'production_order')
    search_fields = ('material__code', 'material__name', 'reference')
    list_filter = ('movement_type', 'warehouse')
    date_hierarchy = 'created_at'


@admin.register(OrderMaterial)
class OrderMaterialAdmin(admin.ModelAdmin):
    list_display = ('production_order', 'material', 'required_quantity',
                    'issued_quantity')
    search_fields = ('production_order__order_name', 'material__code',
                     'material__name')
