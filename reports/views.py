from rest_framework import viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.db.models import Count, Avg, Sum, F, Min, Max, Q, Prefetch
from django.db.models.functions import Cast
from django.db import models
from datetime import timedelta
from django.utils import timezone
from django.utils.dateparse import parse_duration
from django.http import HttpResponse
from io import BytesIO
import pandas as pd

from administration.permissions import RoleWritePermission
from .cache import (
    PRODUCTION_PERFORMANCE_KEY,
    WORKFLOW_ANALYSIS_KEY,
    ORDER_STATUS_KEY,
    cached,
    stage_durations_key,
)
from .models import Issue, Report, ReportTemplate, ScheduledReport
from .serializers import (
    IssueListSerializer, IssueDetailSerializer,
    ReportListSerializer, ReportDetailSerializer,
    ReportTemplateSerializer, ScheduledReportSerializer,
    ProductionPerformanceReportSerializer,
    WorkflowAnalysisReportSerializer,
    ProductionOrderStatusSerializer,
    StageDurationSerializer
)
from workflow.models import (
    DowntimeEvent,
    ProductionLine,
    ProductionLog,
    ProductionOrder,
    ProductionOrderStage,
    Stage,
    Workflow,
)

REPORTS_ROLES = (
    'admin',
    'production_manager',
    'quality_control_manager',
    'quality_control_inspector',
)

class IssueViewSet(viewsets.ModelViewSet):
    queryset = Issue.objects.all().order_by('-created_at')
    permission_classes = [RoleWritePermission]
    required_roles = REPORTS_ROLES

    def get_serializer_class(self):
        return IssueListSerializer if self.action == 'list' else IssueDetailSerializer

class ReportViewSet(viewsets.ModelViewSet):
    queryset = Report.objects.all().order_by('-created_at')
    permission_classes = [RoleWritePermission]
    required_roles = REPORTS_ROLES

    def get_serializer_class(self):
        return ReportListSerializer if self.action == 'list' else ReportDetailSerializer

class ReportTemplateViewSet(viewsets.ModelViewSet):
    queryset = ReportTemplate.objects.all()
    serializer_class = ReportTemplateSerializer
    permission_classes = [RoleWritePermission]
    required_roles = REPORTS_ROLES

class ScheduledReportViewSet(viewsets.ModelViewSet):
    queryset = ScheduledReport.objects.all()
    serializer_class = ScheduledReportSerializer
    permission_classes = [RoleWritePermission]
    required_roles = REPORTS_ROLES

class ProductionPerformanceReportAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        try:
            def build_report():
                now = timezone.now()
                lines = ProductionLine.objects.annotate(
                    total_orders=Count('productionorder'),
                    completed_orders=Count('productionorder', filter=Q(productionorder__status='Completed')),
                    average_duration=Avg(Cast(
                        F('productionorder__end_date') - F('productionorder__start_date'),
                        output_field=models.DurationField()
                    )),
                    actual_average_duration=Avg(Cast(
                        F('productionorder__actual_end') - F('productionorder__actual_start'),
                        output_field=models.DurationField()
                    )),
                    delayed_orders=Count(
                        'productionorder',
                        filter=Q(
                            productionorder__end_date__lt=now,
                            productionorder__status__in=[
                                'Pending', 'In Progress', 'On Hold'],
                        ),
                    )
                )

                report_data = []
                for line in lines:
                    total = line.total_orders or 0
                    completed = line.completed_orders or 0
                    average_duration = line.actual_average_duration \
                        or line.average_duration
                    if isinstance(average_duration, str):
                        average_duration = parse_duration(average_duration)
                    elif isinstance(average_duration, (int, float)):
                        average_duration = timedelta(microseconds=average_duration)
                    report_data.append({
                        'production_line': line.line_name,
                        'production_line_ar': line.line_name_ar,
                        'total_orders': total,
                        'completed_orders': completed,
                        'completion_rate': round(completed * 100.0 / total, 2) if total else 0,
                        'average_duration': average_duration,
                        'delayed_orders': line.delayed_orders or 0
                    })

                serializer = ProductionPerformanceReportSerializer(
                    report_data, many=True)
                return serializer.data

            return Response(cached(PRODUCTION_PERFORMANCE_KEY, build_report))

        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

class WorkflowAnalysisReportAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        try:
            def build_report():
                stage_queryset = Stage.objects.select_related(
                    'assigned_work_center'
                ).prefetch_related('inspection_checkpoints').order_by('-duration')

                workflows = Workflow.objects.select_related(
                    'product', 'assigned_work_center'
                ).annotate(
                    total_stages=Count('stages'),
                    avg_stage_duration=Avg('stages__duration'),
                    total_inspection_points=Count('stages__inspection_checkpoints')
                ).prefetch_related(Prefetch('stages', queryset=stage_queryset))

                report_data = []
                for workflow in workflows:
                    # Uses the prefetched, already ordered stage list instead of
                    # issuing a new ORDER BY query for every workflow.
                    longest_stage = next(iter(workflow.stages.all()), None)

                    # Prepare context as a dictionary
                    context = {
                        'workflow': workflow,
                        'total_stages': workflow.total_stages or 0,
                        'avg_stage_duration': int(workflow.avg_stage_duration) if workflow.avg_stage_duration else 0,
                        'total_inspection_points': workflow.total_inspection_points or 0,
                        'longest_stage': longest_stage
                    }

                    # Initialize serializer with the context dictionary
                    serializer = WorkflowAnalysisReportSerializer(context)
                    report_data.append(serializer.data)

                return report_data

            return Response(cached(WORKFLOW_ANALYSIS_KEY, build_report))

        except Exception as e:
            return Response(
                {'error': f"Report generation failed: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class ProductionOrderStatusReportAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        try:
            def build_report():
                status_data = ProductionOrder.objects.values('status').annotate(
                    count=Count('id'),
                    total_quantity=Sum('quantity')
                ).order_by('-count')

                serializer = ProductionOrderStatusSerializer(
                    list(status_data), many=True)
                return serializer.data

            return Response(cached(ORDER_STATUS_KEY, build_report))

        except Exception as e:
            return Response(
                {'error': f"Failed to generate order status report: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class StageDurationReportAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, workflow_id=None, *args, **kwargs):
        try:
            def build_report():
                queryset = Stage.objects.all()
                if workflow_id:
                    queryset = queryset.filter(workflow_id=workflow_id)

                duration_data = queryset.values(
                    'workflow__name',
                    'workflow__name_ar',
                    'name',
                    'name_ar'
                ).annotate(
                    avg_duration=Avg('duration'),
                    min_duration=Min('duration'),
                    max_duration=Max('duration')
                ).order_by('workflow__name', 'avg_duration')

                serializer = StageDurationSerializer(
                    list(duration_data), many=True)
                return serializer.data

            return Response(cached(stage_durations_key(workflow_id), build_report))

        except Exception as e:
            return Response(
                {'error': f"Failed to generate stage durations report: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class ProductionKPIReportAPI(APIView):
    """OEE, first-pass yield, scrap and on-time delivery from real output."""

    permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        try:
            days = max(1, int(request.query_params.get('days', 30)))
        except (TypeError, ValueError):
            days = 30

        today = timezone.localdate()
        start_date = today - timedelta(days=days - 1)
        lines = ProductionLine.objects.all()
        line_filter = request.query_params.get('production_line')
        if line_filter:
            lines = lines.filter(pk=line_filter)

        rows = []
        totals = {
            'good': 0, 'scrapped': 0, 'reworked': 0, 'downtime_minutes': 0,
            'run_minutes': 0, 'capacity_units': 0, 'completed_orders': 0,
            'on_time_orders': 0,
        }

        for line in lines:
            logs = ProductionLog.objects.filter(
                production_line=line,
                date__gte=start_date,
                date__lte=today,
            )
            good = sum(log.quantity_good for log in logs)
            scrapped = sum(log.quantity_scrapped for log in logs)
            reworked = sum(log.quantity_reworked for log in logs)
            output = good + scrapped + reworked

            downtime_minutes = sum(
                event.duration_minutes
                for event in DowntimeEvent.objects.filter(
                    production_line=line,
                    started_at__date__gte=start_date,
                    started_at__date__lte=today,
                )
            )

            stages = ProductionOrderStage.objects.filter(
                production_order__production_line=line,
                actual_start__isnull=False,
                actual_end__isnull=False,
                actual_start__date__gte=start_date,
                actual_start__date__lte=today,
            )
            run_minutes = sum(
                max(0, round(
                    (stage.actual_end - stage.actual_start).total_seconds()
                    / 60))
                for stage in stages
            )

            capacity_units = int(
                (line.units_per_hour or 0) * (run_minutes / 60)
            ) if run_minutes else 0

            availability = (
                run_minutes / (run_minutes + downtime_minutes)
                if run_minutes + downtime_minutes else 0
            )
            performance = (
                min(1.0, good / capacity_units) if capacity_units else 0
            )
            quality = (good / output) if output else 0
            oee = availability * performance * quality

            completed_orders = ProductionOrder.objects.filter(
                production_line=line,
                status='Completed',
                actual_end__date__gte=start_date,
                actual_end__date__lte=today,
            )
            completed_count = completed_orders.count()
            on_time_count = completed_orders.filter(
                actual_end__lte=F('end_date')).count()

            rows.append({
                'production_line': line.id,
                'production_line_name': line.line_name,
                'production_line_name_ar': line.line_name_ar,
                'good_units': good,
                'scrapped_units': scrapped,
                'reworked_units': reworked,
                'total_output': output,
                'first_pass_yield': round(quality * 100, 2),
                'scrap_rate': round(
                    scrapped * 100 / output, 2) if output else 0,
                'downtime_minutes': downtime_minutes,
                'run_minutes': run_minutes,
                'availability': round(availability * 100, 2),
                'performance': round(performance * 100, 2),
                'quality': round(quality * 100, 2),
                'oee': round(oee * 100, 2),
                'oee_target': line.oee_target,
                'completed_orders': completed_count,
                'on_time_orders': on_time_count,
                'on_time_delivery': round(
                    on_time_count * 100 / completed_count, 2
                ) if completed_count else 0,
            })

            totals['good'] += good
            totals['scrapped'] += scrapped
            totals['reworked'] += reworked
            totals['downtime_minutes'] += downtime_minutes
            totals['run_minutes'] += run_minutes
            totals['capacity_units'] += capacity_units
            totals['completed_orders'] += completed_count
            totals['on_time_orders'] += on_time_count

        output = totals['good'] + totals['scrapped'] + totals['reworked']
        availability = (
            totals['run_minutes'] /
            (totals['run_minutes'] + totals['downtime_minutes'])
            if totals['run_minutes'] + totals['downtime_minutes'] else 0
        )
        performance = (
            min(1.0, totals['good'] / totals['capacity_units'])
            if totals['capacity_units'] else 0
        )
        quality = (totals['good'] / output) if output else 0

        return Response({
            'from': start_date,
            'to': today,
            'days': days,
            'lines': rows,
            'overall': {
                'good_units': totals['good'],
                'scrapped_units': totals['scrapped'],
                'reworked_units': totals['reworked'],
                'total_output': output,
                'first_pass_yield': round(quality * 100, 2),
                'scrap_rate': round(
                    totals['scrapped'] * 100 / output, 2) if output else 0,
                'downtime_minutes': totals['downtime_minutes'],
                'availability': round(availability * 100, 2),
                'performance': round(performance * 100, 2),
                'quality': round(quality * 100, 2),
                'oee': round(availability * performance * quality * 100, 2),
                'on_time_delivery': round(
                    totals['on_time_orders'] * 100 /
                    totals['completed_orders'], 2
                ) if totals['completed_orders'] else 0,
            },
        })


class ExportProductionReportAPI(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, report_format=None, *args, **kwargs):
        try:
            lines = ProductionLine.objects.annotate(
                total_orders=Count('productionorder'),
                completed_orders=Count('productionorder', filter=Q(productionorder__status='Completed'))
            ).values('line_name', 'total_orders', 'completed_orders')
            
            df = pd.DataFrame.from_records(lines)
            
            if report_format == 'excel':
                output = BytesIO()
                with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
                    df.to_excel(writer, sheet_name='Production Report')
                output.seek(0)
                
                response = HttpResponse(
                    output.getvalue(),
                    content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
                )
                response['Content-Disposition'] = 'attachment; filename=production_report.xlsx'
                return response
                
            elif report_format == 'csv':
                response = HttpResponse(content_type='text/csv')
                response['Content-Disposition'] = 'attachment; filename=production_report.csv'
                df.to_csv(response, index=False)
                return response
            
            return Response({"error": "Invalid format"}, status=status.HTTP_400_BAD_REQUEST)
        
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)