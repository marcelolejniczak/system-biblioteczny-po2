from django.urls import path

from . import views

app_name = "circulation"

urlpatterns = [
    path("desk/", views.desk, name="desk"),
    path("loans/<int:loan_id>/return/", views.return_loan, name="return_loan"),
    path("fines/<int:fine_id>/pay/", views.pay_fine, name="pay_fine"),
    path("panel/", views.user_panel, name="user_panel"),
]
