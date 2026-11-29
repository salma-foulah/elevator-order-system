from rest_framework import serializers

from .models import OrderStatusHistory, SalesOrder


class SalesOrderCreateSerializer(serializers.Serializer):
    customer_name = serializers.CharField(
        max_length=255,
    )

    customer_external_id = serializers.CharField(
        max_length=255,
        required=False,
        allow_blank=True,
    )

    option_ids = serializers.ListField(
        child=serializers.IntegerField(),
        allow_empty=False,
    )


class SalesOrderSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    reference_status_label = serializers.CharField(
        source="get_reference_status_display",
        read_only=True,
    )

    class Meta:
        model = SalesOrder
        fields = [
            "id",
            "customer_name",
            "customer_external_id",
            "generated_reference",
            "reference_status",
            "reference_status_label",
            "status",
            "status_label",
            "created_at",
            "updated_at",
        ]


class PilotSalesOrderSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    reference_status_label = serializers.CharField(
        source="get_reference_status_display",
        read_only=True,
    )

    seller_username = serializers.CharField(
        source="seller.username",
        read_only=True,
    )

    class Meta:
        model = SalesOrder
        fields = [
            "id",
            "seller_username",
            "customer_name",
            "customer_external_id",
            "generated_reference",
            "reference_status",
            "reference_status_label",
            "status",
            "status_label",
            "created_at",
            "updated_at",
        ]


class PilotSalesOrderDetailSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    reference_status_label = serializers.CharField(
        source="get_reference_status_display",
        read_only=True,
    )

    seller_username = serializers.CharField(
        source="seller.username",
        read_only=True,
    )

    configurations = serializers.SerializerMethodField()
    documents = serializers.SerializerMethodField()

    class Meta:
        model = SalesOrder
        fields = [
            "id",
            "seller_username",
            "customer_name",
            "customer_external_id",
            "generated_reference",
            "reference_status",
            "reference_status_label",
            "status",
            "status_label",
            "created_at",
            "updated_at",
            "configurations",
            "documents",
            "pilot_reviewed_at",
            "pilot_notes",
        ]

    def get_configurations(self, obj):
        return [
            {
                "display_order": configuration.display_order,
                "category_name": configuration.category_name,
                "option_label": configuration.option_label,
                "option_code": configuration.option_code,
            }
            for configuration in obj.configurations.all()
        ]

    def get_documents(self, obj):
        return [
            {
                "id": document.id,
                "document_number": document.document_number,
                "file": document.file.url if document.file else None,
                "uploaded_by": document.uploaded_by.username,
                "uploaded_at": document.uploaded_at,
            }
            for document in obj.documents.all()
        ]


class PilotOrderReviewSerializer(serializers.Serializer):
    note = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=2000,
    )


class OrderDocumentUploadSerializer(serializers.Serializer):
    document_number = serializers.IntegerField(
        min_value=1,
        max_value=2,
    )

    file = serializers.FileField()


class ProductionOrderActionSerializer(serializers.Serializer):
    note = serializers.CharField(
        required=False,
        allow_blank=True,
    )


class ProductionSalesOrderSerializer(serializers.ModelSerializer):
    seller_username = serializers.CharField(
        source="seller.username",
        read_only=True,
    )

    status_label = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    reference_status_label = serializers.CharField(
        source="get_reference_status_display",
        read_only=True,
    )

    class Meta:
        model = SalesOrder
        fields = [
            "id",
            "seller_username",
            "customer_name",
            "customer_external_id",
            "generated_reference",
            "reference_status",
            "reference_status_label",
            "status",
            "status_label",
            "created_at",
            "updated_at",
        ]


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    old_status_label = serializers.SerializerMethodField()

    new_status_label = serializers.CharField(
        source="get_new_status_display",
        read_only=True,
    )

    changed_by_username = serializers.CharField(
        source="changed_by.username",
        read_only=True,
    )

    class Meta:
        model = OrderStatusHistory
        fields = [
            "id",
            "old_status",
            "old_status_label",
            "new_status",
            "new_status_label",
            "changed_by_username",
            "changed_at",
            "note",
        ]

    def get_old_status_label(self, obj):
        if not obj.old_status:
            return None

        return dict(
            SalesOrder.Status.choices
        ).get(
            obj.old_status,
            obj.old_status,
        )


class ProductionSalesOrderDetailSerializer(serializers.ModelSerializer):
    seller_username = serializers.CharField(
        source="seller.username",
        read_only=True,
    )

    status_label = serializers.CharField(
        source="get_status_display",
        read_only=True,
    )

    reference_status_label = serializers.CharField(
        source="get_reference_status_display",
        read_only=True,
    )

    configurations = serializers.SerializerMethodField()
    documents = serializers.SerializerMethodField()

    status_history = OrderStatusHistorySerializer(
        many=True,
        read_only=True,
    )

    class Meta:
        model = SalesOrder
        fields = [
            "id",
            "seller_username",
            "customer_name",
            "customer_external_id",
            "generated_reference",
            "reference_status",
            "reference_status_label",
            "status",
            "status_label",
            "created_at",
            "updated_at",
            "configurations",
            "documents",
            "status_history",
        ]

    def get_configurations(self, obj):
        return [
            {
                "display_order": configuration.display_order,
                "category_name": configuration.category_name,
                "option_label": configuration.option_label,
                "option_code": configuration.option_code,
            }
            for configuration in obj.configurations.all()
        ]

    def get_documents(self, obj):
        return [
            {
                "id": document.id,
                "document_number": document.document_number,
                "file": document.file.url if document.file else None,
                "uploaded_by": document.uploaded_by.username,
                "uploaded_at": document.uploaded_at,
            }
            for document in obj.documents.all()
        ]