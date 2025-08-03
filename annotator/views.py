# annotator/views.py

import json
import os
import zipfile
from io import BytesIO
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Project, Image, LabelClass, BoundingBox

# --- Proje Yönetimi ---

def project_list_view(request):
    projects = Project.objects.all().order_by('-created_at')
    return render(request, 'annotator/project_list.html', {'projects': projects})

def project_create_view(request):
    if request.method == 'POST':
        project_name = request.POST.get('project_name')
        images = request.FILES.getlist('images')

        if project_name and images:
            project = Project.objects.create(name=project_name)
            
            # Başlangıç sınıflarını projeye ekle
            default_classes = ["person", "dog", "horse", "car"]
            for cls_name in default_classes:
                LabelClass.objects.create(project=project, name=cls_name)

            for img_file in images:
                Image.objects.create(project=project, image_file=img_file)
            
            return redirect('annotator:project_detail', project_id=project.id)

    return render(request, 'annotator/project_create.html')

def project_detail_view(request, project_id):
    project = get_object_or_404(Project, pk=project_id)
    return render(request, 'annotator/project_detail.html', {'project': project})

# --- Etiketleme Arayüzü ---

def labeling_view(request, image_id):
    image = get_object_or_404(Image.objects.select_related('project'), pk=image_id)
    project = image.project
    all_images_in_project = list(project.images.all().order_by('id'))
    
    current_list_index = all_images_in_project.index(image)
    
    prev_image_id = all_images_in_project[current_list_index - 1].id if current_list_index > 0 else None
    next_image_id = all_images_in_project[current_list_index + 1].id if current_list_index < len(all_images_in_project) - 1 else None

    existing_boxes = BoundingBox.objects.filter(image=image)
    all_classes = LabelClass.objects.filter(project=project)

    context = {
        'image': image,
        'project': project,
        'all_classes': all_classes,
        'existing_boxes_json': json.dumps([
            {
                "x_min": box.x_min, "y_min": box.y_min,
                "width": box.width, "height": box.height,
                "label_class_id": box.label_class.id,
                "label_class_name": box.label_class.name,
            } for box in existing_boxes
        ]),
        'prev_image_id': prev_image_id,
        'next_image_id': next_image_id,
    }
    return render(request, 'annotator/labeling_page.html', context)


# --- AJAX Fonksiyonları ---

@csrf_exempt
def save_boxes_view(request, image_id):
    if request.method == 'POST':
        data = json.loads(request.body)
        boxes = data.get('boxes', [])
        image = get_object_or_404(Image, pk=image_id)

        # Önceki kutuları sil
        BoundingBox.objects.filter(image=image).delete()

        for box_data in boxes:
            label_class = get_object_or_404(LabelClass, pk=box_data['label_class_id'])
            BoundingBox.objects.create(
                image=image,
                label_class=label_class,
                x_min=float(box_data['x']),
                y_min=float(box_data['y']),
                width=float(box_data['width']),
                height=float(box_data['height'])
            )
        return JsonResponse({'status': 'success'})
    return JsonResponse({'status': 'error'}, status=400)

@csrf_exempt
def add_class_view(request, project_id):
    if request.method == 'POST':
        data = json.loads(request.body)
        class_name = data.get('class_name', '').strip()
        project = get_object_or_404(Project, pk=project_id)
        
        if class_name:
            # Aynı isimde sınıf var mı diye kontrol et
            if LabelClass.objects.filter(project=project, name=class_name).exists():
                return JsonResponse({'status': 'error', 'message': 'Bu sınıf zaten mevcut.'}, status=400)
            
            new_class = LabelClass.objects.create(project=project, name=class_name)
            return JsonResponse({'status': 'success', 'class_id': new_class.id, 'class_name': new_class.name})
    return JsonResponse({'status': 'error'}, status=400)

# --- Dışa Aktarma ---

def export_project_view(request, project_id, format):
    project = get_object_or_404(Project, pk=project_id)
    images = project.images.prefetch_related('boxes', 'boxes__label_class').all()

    if format not in ['txt', 'xml']:
        return HttpResponse("Geçersiz Format", status=400)

    # Bellekte bir zip dosyası oluştur
    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zip_file:
        for image in images:
            if not image.boxes.exists():
                continue # Etiketi olmayan resimleri atla

            img_w, img_h = image.image_file.width, image.image_file.height
            base_name = os.path.splitext(image.filename)[0]
            file_content = ""

            if format == 'txt': # YOLO Formatı
                lines = []
                for box in image.boxes.all():
                    center_x = (box.x_min + box.width / 2) / img_w
                    center_y = (box.y_min + box.height / 2) / img_h
                    norm_w = box.width / img_w
                    norm_h = box.height / img_h
                    class_id = list(project.classes.all().order_by('id')).index(box.label_class)
                    lines.append(f"{class_id} {center_x:.6f} {center_y:.6f} {norm_w:.6f} {norm_h:.6f}")
                file_content = "\n".join(lines)
                zip_file.writestr(f"{base_name}.txt", file_content)

            elif format == 'xml': # Pascal VOC Formatı
                from xml.etree.ElementTree import Element, SubElement, tostring
                from xml.dom import minidom
                
                annotation = Element('annotation')
                SubElement(annotation, 'filename').text = image.filename
                size = SubElement(annotation, 'size')
                SubElement(size, 'width').text = str(img_w)
                SubElement(size, 'height').text = str(img_h)
                SubElement(size, 'depth').text = '3'

                for box in image.boxes.all():
                    obj = SubElement(annotation, 'object')
                    SubElement(obj, 'name').text = box.label_class.name
                    bndbox = SubElement(obj, 'bndbox')
                    SubElement(bndbox, 'xmin').text = str(int(box.x_min))
                    SubElement(bndbox, 'ymin').text = str(int(box.y_min))
                    SubElement(bndbox, 'xmax').text = str(int(box.x_min + box.width))
                    SubElement(bndbox, 'ymax').text = str(int(box.y_min + box.height))
                
                xml_str = minidom.parseString(tostring(annotation)).toprettyxml(indent="  ")
                file_content = xml_str
                zip_file.writestr(f"{base_name}.xml", file_content)

    # Zip dosyasını kullanıcıya gönder
    response = HttpResponse(zip_buffer.getvalue(), content_type='application/zip')
    response['Content-Disposition'] = f'attachment; filename="{project.name}_{format}.zip"'
    return response