import uuid
from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils import timezone
from datetime import timedelta
from core.models import Tenant, Store, Role

class User(AbstractUser):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    central_id = models.UUIDField(null=True, blank=True)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE, null=True, blank=True)
    role = models.ForeignKey(Role, on_delete=models.CASCADE, to_field='code', null=True, blank=True)
    stores = models.ManyToManyField(Store, through='UserStore')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Override username to use email
    username = models.CharField(max_length=150, unique=True, null=True, blank=True)
    email = models.EmailField(unique=True)
    
    # Use email as username
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']

    def __str__(self):
        return self.email

class UserStore(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    store = models.ForeignKey(Store, on_delete=models.CASCADE)
    assigned_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.email} - {self.store.name}"

class StaffInvitation(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('accepted', 'Accepted'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    tenant = models.ForeignKey(Tenant, on_delete=models.CASCADE)
    invited_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_invitations')
    email = models.EmailField()
    name = models.CharField(max_length=255)
    role = models.ForeignKey(Role, on_delete=models.CASCADE, to_field='code')
    store_ids = models.JSONField(default=list)  # List of store UUIDs
    message = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    token = models.CharField(max_length=255, unique=True)
    expires_at = models.DateTimeField()
    accepted_at = models.DateTimeField(null=True, blank=True)
    accepted_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='accepted_invitations')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    def save(self, *args, **kwargs):
        if not self.token:
            self.token = str(uuid.uuid4())
        if not self.expires_at:
            self.expires_at = timezone.now() + timedelta(days=7)  # 7 days expiry
        super().save(*args, **kwargs)
    
    @property
    def is_expired(self):
        return timezone.now() > self.expires_at
    
    def __str__(self):
        return f"Invitation for {self.email} ({self.status})"
    
    def accept(self, user):
        """Accept invitation and create user"""
        if self.status != 'pending' or self.is_expired:
            return False
        
        # Create user
        new_user = User.objects.create(
            central_id=user.central_id,
            tenant=self.tenant,
            email=self.email,
            first_name=self.name.split()[0] if self.name else '',
            last_name=' '.join(self.name.split()[1:]) if self.name and len(self.name.split()) > 1 else '',
            role=self.role,
            is_active=True
        )
        
        # Assign stores
        for store_id in self.store_ids:
            try:
                store = Store.objects.get(id=store_id, tenant=self.tenant)
                UserStore.objects.create(user=new_user, store=store)
            except Store.DoesNotExist:
                pass
        
        # Update invitation status
        self.status = 'accepted'
        self.accepted_at = timezone.now()
        self.accepted_by = user
        self.save()
        
        return new_user