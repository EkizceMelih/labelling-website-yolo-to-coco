# annotator/models.py

from django.db import models
import os
class Project(models.Model):
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class LabelClass(models.Model):
    project = models.ForeignKey(Project, related_name='classes', on_delete=models.CASCADE)
    name = models.CharField(max_length=100)

    class Meta:
        unique_together = ('project', 'name') # Bir proje içinde aynı isimde sınıf olmasın

    def __str__(self):
        return self.name

class Image(models.Model):
    project = models.ForeignKey(Project, related_name='images', on_delete=models.CASCADE)
    image_file = models.ImageField(upload_to='images/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    @property
    def filename(self):
        return os.path.basename(self.image_file.name)

    def __str__(self):
        return f"{self.project.name} - {self.filename}"

class BoundingBox(models.Model):
    image = models.ForeignKey(Image, related_name='boxes', on_delete=models.CASCADE)
    label_class = models.ForeignKey(LabelClass, on_delete=models.CASCADE)
    # Koordinatları (orijinal resim boyutunda) piksel cinsinden saklayacağız
    x_min = models.FloatField()
    y_min = models.FloatField()
    width = models.FloatField()
    height = models.FloatField()

    def __str__(self):
        return f"Box for {self.image.filename} - Class: {self.label_class.name}"