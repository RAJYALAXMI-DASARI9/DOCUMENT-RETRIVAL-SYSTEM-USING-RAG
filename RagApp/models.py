from django.db import models

class Register(models.Model):
    username = models.CharField(max_length=50, primary_key=True)
    password = models.CharField(max_length=50)
    contact_no = models.CharField(max_length=20)
    email = models.EmailField(max_length=70)
    address = models.CharField(max_length=80)

class Document(models.Model):
    username = models.CharField(max_length=50)
    document_name = models.CharField(max_length=300)
    upload_date = models.DateField()
