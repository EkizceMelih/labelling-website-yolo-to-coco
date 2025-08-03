# annotator/urls.py
from django.urls import path
from . import views

app_name = 'annotator'

urlpatterns = [
    path('', views.project_list_view, name='project_list'),
    path('project/create/', views.project_create_view, name='project_create'),
    path('project/<int:project_id>/', views.project_detail_view, name='project_detail'),
    path('label/<int:image_id>/', views.labeling_view, name='labeling_view'),
    
    # AJAX Endpoints
    path('ajax/save_boxes/<int:image_id>/', views.save_boxes_view, name='save_boxes'),
    path('ajax/add_class/<int:project_id>/', views.add_class_view, name='add_class'),
    
    # Export
    path('project/<int:project_id>/export/<str:format>/', views.export_project_view, name='export_project'),
]