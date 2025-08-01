from stock.dashboards.views import stock_dashboard_view

app_name = "stock_dashboard"

urlpatterns = [
    path("admin/stock/dashboard/", stock_dashboard_view, name="dashboard"),
]
