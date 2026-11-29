from django.urls import path

from .views import (
    PilotOrderAIAnalysisView,
    PilotOrderDocumentUploadView,
    PilotSalesOrderDetailView,
    PilotSalesOrderListView,
    PilotSalesOrderReviewView,
    SalesOrderCreateView,
    SellerOrderAIAnalysisView,
    ProductionSalesOrderListView,
    ProductionSalesOrderDetailView,
    ProductionStartView,
    ProductionCompleteView,
    OrderStatusHistoryView,
)


urlpatterns = [
    path(
        "",
        SalesOrderCreateView.as_view(),
        name="sales-order-create",
    ),

    # -------------------------
    # Seller
    # -------------------------

    path(
        "<int:pk>/ai-analysis/",
        SellerOrderAIAnalysisView.as_view(),
        name="sales-order-ai-analysis",
    ),

    # -------------------------
    # Pilot
    # -------------------------

    path(
        "pilot/",
        PilotSalesOrderListView.as_view(),
        name="pilot-sales-orders",
    ),

    path(
        "pilot/<int:pk>/",
        PilotSalesOrderDetailView.as_view(),
        name="pilot-sales-order-detail",
    ),

    path(
        "pilot/<int:pk>/review/",
        PilotSalesOrderReviewView.as_view(),
        name="pilot-sales-order-review",
    ),

    path(
        "pilot/<int:pk>/ai-analysis/",
        PilotOrderAIAnalysisView.as_view(),
        name="pilot-sales-order-ai-analysis",
    ),

    path(
        "pilot/<int:pk>/documents/",
        PilotOrderDocumentUploadView.as_view(),
        name="pilot-order-document-upload",
    ),

    # -------------------------
    # Order status history
    # -------------------------

    path(
        "<int:pk>/history/",
        OrderStatusHistoryView.as_view(),
        name="order-status-history",
    ),

    # -------------------------
    # Production
    # -------------------------

    path(
        "production/",
        ProductionSalesOrderListView.as_view(),
        name="production-orders",
    ),

    path(
        "production/<int:pk>/",
        ProductionSalesOrderDetailView.as_view(),
        name="production-order-detail",
    ),

    path(
        "production/<int:pk>/start/",
        ProductionStartView.as_view(),
        name="production-start",
    ),

    path(
        "production/<int:pk>/complete/",
        ProductionCompleteView.as_view(),
        name="production-complete",
    ),
]