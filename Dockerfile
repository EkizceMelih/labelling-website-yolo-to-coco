# Resmi Python imajını temel alıyoruz. 'slim' versiyonu daha az yer kaplar.
FROM python:3.11-slim

# Ortam değişkenleri: Python loglarının direkt terminale düşmesini sağlar.
ENV PYTHONUNBUFFERED 1

# Container içinde çalışacağımız klasörü belirliyoruz.
WORKDIR /app

# Önce sadece bağımlılık dosyasını kopyalayıp kuruyoruz.
# Bu sayede kodumuzu her değiştirdiğimizde kütüphaneler tekrar tekrar kurulmaz.
COPY requirements.txt .
RUN pip install -r requirements.txt

# Proje dosyalarının geri kalanını container'daki /app klasörüne kopyalıyoruz.
COPY . .

# Container'ın 8000 portunu dış dünyaya açacağını belirtiyoruz.
EXPOSE 8000

# Container çalıştığında varsayılan olarak bu komutu çalıştır.
# 0.0.0.0:8000, Django'nun container dışından gelen isteklere de cevap vermesini sağlar.
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]