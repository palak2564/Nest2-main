from django.urls import path
from django.contrib.auth.views import LogoutView, LoginView
from . import views

urlpatterns = [
    path('', views.landingpage, name='landingpage'),
    path('signup/', views.signup_view, name='signup'),
    path('login/', LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', LogoutView.as_view(next_page='landingpage'), name='logout'),

    # Notes Related
    path('upload/', views.upload_note_view, name='upload_note'),
    path('success/', views.success_page, name='success_page'),
    path('searchnotes/', views.search_notes_view, name='search_notes'),
    path('note/<int:note_id>/', views.view_note, name='view_note'),
    path('note/<int:note_id>/add/', views.add_to_my_notes, name='add_to_my_notes'),
    path('my_notes/', views.my_notes, name='my_notes'),
    path('note/<int:note_id>/upvote/', views.upvote_note, name='upvote_note'),
    path('generate_upi_qr_code/', views.generate_upi_qr_code, name='generate_upi_qr_code'),
    path('generate_upi_qr_code/<str:order_id>/', views.generate_upi_qr_code, name='generate_upi_qr_code'),
    path('order_success/<str:order_id>/', views.order_success, name='order_success'),
    # Order and Payment Related
    path('order_printout/', views.order_printout, name='order_printout'),
    path('order_success/', views.order_success, name='order_success'),
    path('my_orders/', views.my_orders, name='my_orders'),
    path('order_detail/<int:order_id>/', views.order_detail, name='order_detail'),
    
    # UPI Payment Routes
    path('upi_payment/<int:order_id>/', views.upi_payment, name='upi_payment'),
    path('confirm_upi_payment/<int:order_id>/', views.confirm_upi_payment, name='confirm_upi_payment'),
    path('payment/success/<int:order_id>/', views.payment_success, name='payment_success'),
    path('payment/failure/', views.payment_failure, name='payment_failure'),

    # User Profile and Notifications
    path('profile/', views.profile_view, name='profile'), 
    path('downloaded_notes/', views.downloaded_notes_view, name='downloaded_notes'),
    path("user_notifications/", views.get_user_notifications, name="user_notifications"),
    path('mark_notification_read/<int:notification_id>/', views.mark_notification_read, name='mark_notification_read'),
]
