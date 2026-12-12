from rest_framework import serializers
from .models import Machine, MachineLevelChange, WorkCenter, Workstation, Maintenance

class WorkCenterSerializer(serializers.ModelSerializer):
    class Meta:
        model = WorkCenter
        fields = '__all__'

class WorkstationSerializer(serializers.ModelSerializer):
    work_center = serializers.PrimaryKeyRelatedField(
        queryset=WorkCenter.objects.all(), required=False, allow_null=True)

    class Meta:
        model = Workstation
        fields = '__all__'

    def to_internal_value(self, data):
        if hasattr(data, 'get') and data.get('work_center') == '':
            data = {k: v for k, v in data.items() if k != 'work_center'}
        return super().to_internal_value(data)

class MaintenanceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Maintenance
        fields = '__all__'


class MachineListSerializer(serializers.ModelSerializer):
    """Light payload for the machine table."""

    work_center_name = serializers.CharField(
        source='work_center.name', read_only=True)

    class Meta:
        model = Machine
        fields = [
            'id', 'code', 'name', 'name_ar', 'work_center',
            'work_center_name', 'category', 'automation_level', 'protocol',
            'is_active', 'updated_at',
        ]


class MachineSerializer(serializers.ModelSerializer):
    work_center_name = serializers.CharField(
        source='work_center.name', read_only=True)
    level_history_count = serializers.SerializerMethodField()

    class Meta:
        model = Machine
        fields = [
            'id', 'code', 'name', 'name_ar', 'work_center',
            'work_center_name', 'category', 'automation_level', 'protocol',
            'integration_key', 'service_user', 'heartbeat_timeout_s',
            'max_events_per_minute', 'quality_gate_required',
            'countersign_quality', 'supervisor_approval_required',
            'is_active', 'notes', 'notes_ar', 'created_by', 'created_at',
            'updated_at', 'level_history_count',
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at']

    def get_level_history_count(self, obj):
        annotated = getattr(obj, 'level_changes_count', None)
        if annotated is not None:
            return annotated
        return obj.level_changes.count()


class MachineLevelChangeSerializer(serializers.ModelSerializer):
    changed_by_name = serializers.CharField(
        source='changed_by.full_name', read_only=True)

    class Meta:
        model = MachineLevelChange
        fields = [
            'id', 'machine', 'from_level', 'to_level', 'changed_by',
            'changed_by_name', 'reason', 'changed_at',
        ]