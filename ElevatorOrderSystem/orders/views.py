from rest_framework import generics, status
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response

from .ai_services import perform_ai_analysis
from .models import OrderStatusHistory, SalesOrder
from .document_services import upload_order_document
from .permissions import IsPilot,IsPilotOrProduction,IsProduction, IsSeller
from .serializers import (
    OrderDocumentUploadSerializer,
    PilotOrderReviewSerializer,
    PilotSalesOrderDetailSerializer,
    PilotSalesOrderSerializer,
    ProductionOrderActionSerializer,
    ProductionSalesOrderSerializer,
    ProductionSalesOrderDetailSerializer,
    SalesOrderCreateSerializer,
    SalesOrderSerializer,
    OrderStatusHistorySerializer,
)
from .services import (
    OrderCreationError,
    OrderStatusTransitionError,
    complete_production,
    create_sales_order,
    review_sales_order,
    start_production,
)


class PilotOrderDocumentUploadView(generics.GenericAPIView):
    serializer_class = OrderDocumentUploadSerializer
    permission_classes = [IsPilot]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return SalesOrder.objects.all()

    def post(self, request, pk):
        try:
            order = self.get_queryset().get(pk=pk)
        except SalesOrder.DoesNotExist:
            return Response(
                {
                    "message": "Commande introuvable."
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            document = upload_order_document(
                order=order,
                uploaded_by=request.user,
                document_number=serializer.validated_data[
                    "document_number"
                ],
                file=serializer.validated_data["file"],
            )
        except Exception as exc:
            return Response(
                {
                    "message": str(exc),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "message": "Document téléversé avec succès.",
                "document": {
                    "id": document.id,
                    "document_number": document.document_number,
                    "file": document.file.url if document.file else None,
                    "uploaded_by": request.user.username,
                    "uploaded_at": document.uploaded_at,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class PilotSalesOrderReviewView(generics.GenericAPIView):
    serializer_class = PilotOrderReviewSerializer
    permission_classes = [IsPilot]

    def get_queryset(self):
        return SalesOrder.objects.all()

    def post(self, request, pk):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            order = self.get_queryset().get(pk=pk)
        except SalesOrder.DoesNotExist:
            return Response(
                {
                    "message": "Commande introuvable."
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        order = review_sales_order(
            order=order,
            pilot=request.user,
            note=serializer.validated_data.get("note", ""),
        )

        return Response(
            PilotSalesOrderDetailSerializer(order).data,
            status=status.HTTP_200_OK,
        )


class BaseOrderAIAnalysisView(generics.GenericAPIView):
    """
    Shared "Analyser avec IA" endpoint logic.

    This is an assistance-only action: it never touches
    generated_reference, reference_status, or the order's status. It
    always returns the deterministic reference/similarity data, and
    additionally the AI-generated analysis when the AI provider call
    succeeds. Subclasses only need to set permissions and, if needed,
    restrict which orders a given role may analyse.
    """

    def get_queryset(self):
        return (
            SalesOrder.objects
            .select_related("seller")
            .prefetch_related("configurations")
        )

    def get_order_or_404(self, pk):
        try:
            return self.get_queryset().get(pk=pk), None
        except SalesOrder.DoesNotExist:
            return None, Response(
                {
                    "message": "Commande introuvable.",
                },
                status=status.HTTP_404_NOT_FOUND,
            )

    def analysis_response(self, order):
        result = perform_ai_analysis(order)

        http_status = (
            status.HTTP_200_OK
            if result["ai_analysis"] is not None
            else status.HTTP_503_SERVICE_UNAVAILABLE
        )

        return Response(result, status=http_status)


class PilotOrderAIAnalysisView(BaseOrderAIAnalysisView):
    """
    AI analysis triggered from the Pilot order-detail page.
    Any pilot may analyse any order, consistent with the rest of the
    Pilot endpoints (e.g. PilotSalesOrderDetailView).
    """

    permission_classes = [IsPilot]

    def post(self, request, pk):
        order, error_response = self.get_order_or_404(pk)
        if error_response is not None:
            return error_response

        return self.analysis_response(order)


class SellerOrderAIAnalysisView(BaseOrderAIAnalysisView):
    """
    AI analysis triggered from the Seller flow, right after an order
    is created (POST /api/orders/<order_id>/ai-analysis/). A seller
    may only analyse their own orders.
    """

    permission_classes = [IsSeller]

    def post(self, request, pk):
        order, error_response = self.get_order_or_404(pk)
        if error_response is not None:
            return error_response

        if order.seller_id != request.user.id:
            return Response(
                {
                    "message": "Vous ne pouvez analyser que vos propres commandes.",
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        return self.analysis_response(order)


class PilotSalesOrderDetailView(generics.RetrieveAPIView):
    serializer_class = PilotSalesOrderDetailSerializer
    permission_classes = [IsPilot]

    def get_queryset(self):
        return (
            SalesOrder.objects
            .select_related("seller")
            .prefetch_related(
                "configurations",
                "documents",
                "documents__uploaded_by",
            )
        )


class PilotSalesOrderListView(generics.ListAPIView):
    serializer_class = PilotSalesOrderSerializer
    permission_classes = [IsPilot]

    def get_queryset(self):
        return (
            SalesOrder.objects
            .select_related("seller")
            .exclude(
                status=SalesOrder.Status.DRAFT
            )
            .order_by("-created_at")
        )


class SalesOrderCreateView(generics.CreateAPIView):
    serializer_class = SalesOrderCreateSerializer
    permission_classes = [IsSeller]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            order = create_sales_order(
                seller=request.user,
                customer_name=serializer.validated_data["customer_name"],
                customer_external_id=serializer.validated_data.get(
                    "customer_external_id",
                    "",
                ),
                option_ids=serializer.validated_data["option_ids"],
            )

        except OrderCreationError as exc:
            return Response(
                {
                    "message": str(exc),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            SalesOrderSerializer(order).data,
            status=status.HTTP_201_CREATED,
        )


class ProductionSalesOrderListView(generics.ListAPIView):
    serializer_class = ProductionSalesOrderSerializer
    permission_classes = [IsProduction]

    def get_queryset(self):
        return (
            SalesOrder.objects
            .select_related("seller")
            .filter(
                status__in=[
                    SalesOrder.Status.READY_FOR_PRODUCTION,
                    SalesOrder.Status.IN_PRODUCTION,
                ]
            )
            .order_by("-created_at")
        )


class ProductionSalesOrderDetailView(generics.RetrieveAPIView):
    serializer_class = ProductionSalesOrderDetailSerializer
    permission_classes = [IsProduction]

    def get_queryset(self):
        return (
            SalesOrder.objects
            .select_related("seller")
            .prefetch_related(
                "configurations",
                "documents",
                "documents__uploaded_by",
                "status_history",
                "status_history__changed_by",
            )
        )


class ProductionStartView(generics.GenericAPIView):
    serializer_class = ProductionOrderActionSerializer
    permission_classes = [IsProduction]

    def post(self, request, pk):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            order = SalesOrder.objects.get(pk=pk)
        except SalesOrder.DoesNotExist:
            return Response(
                {
                    "message": "Commande introuvable."
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            order = start_production(
                order=order,
                production_user=request.user,
                note=serializer.validated_data.get("note", ""),
            )
        except OrderStatusTransitionError as exc:
            return Response(
                {
                    "message": str(exc),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            ProductionSalesOrderSerializer(order).data,
            status=status.HTTP_200_OK,
        )


class ProductionCompleteView(generics.GenericAPIView):
    serializer_class = ProductionOrderActionSerializer
    permission_classes = [IsProduction]

    def post(self, request, pk):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            order = SalesOrder.objects.get(pk=pk)
        except SalesOrder.DoesNotExist:
            return Response(
                {
                    "message": "Commande introuvable."
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        try:
            order = complete_production(
                order=order,
                production_user=request.user,
                note=serializer.validated_data.get("note", ""),
            )
        except OrderStatusTransitionError as exc:
            return Response(
                {
                    "message": str(exc),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            ProductionSalesOrderSerializer(order).data,
            status=status.HTTP_200_OK,
        )


class OrderStatusHistoryView(generics.ListAPIView):
    serializer_class = OrderStatusHistorySerializer
    permission_classes = [IsPilotOrProduction]

    def get_queryset(self):
        return (
            OrderStatusHistory.objects
            .filter(order_id=self.kwargs["pk"])
            .select_related("changed_by")
            .order_by("changed_at")
        )