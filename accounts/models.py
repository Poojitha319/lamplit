from django.db import models
from django.templatetags.static import static
from django.urls import reverse
from django.db.models import Q
from django.contrib.auth.models import (BaseUserManager, AbstractBaseUser, AbstractUser)

from rest_framework.authtoken.models import Token


class UserManager(BaseUserManager):
    def create_user(self, email, password=None,**extra_fields):
        if not email:
            raise ValueError('Users must have an email address')

        user = self.model(email=self.normalize_email(email),**extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password, **extra_fields):
        user = self.create_user(email,password=password,**extra_fields)
        user.is_admin = True
        user.save(using=self._db)
        return user

    def search(self, query=None):
        qs = self.get_queryset()
        if query is not None:
            # Emails are private, so they are not searchable.
            or_lookup = (Q(name__icontains=query) |
                         Q(location__icontains=query)
                        )
            qs = qs.filter(or_lookup).distinct() # distinct() is often necessary with Q lookups
        return qs


class User(AbstractBaseUser):
    email = models.EmailField(verbose_name='email address',max_length=255,unique=True,)
    name = models.CharField(max_length=100, blank=True, null=True)
    # last_name = models.CharField(max_length=100,null=True)
    location = models.CharField(max_length=100, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    is_admin = models.BooleanField(default=False)
    image = models.ImageField(upload_to='user_profile_pic/%Y/%m/%d', default='default_profile_pic.png')

    objects = UserManager()

    USERNAME_FIELD = 'email'
    # REQUIRED_FIELDS = []

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        # set_password() leaves the new password here until the user is saved.
        password_changed = self._password is not None and self.pk is not None
        super().save(*args, **kwargs)
        if password_changed:
            # An API token must not outlive the password it was issued for.
            Token.objects.filter(user=self).delete()

    @property
    def get_full_name(self):
        return self.name or "Reader {}".format(self.pk)

    @property
    def avatar_url(self):
        """The reader's photo, or a default that is served with the static files."""
        if self.image and self.image.name != "default_profile_pic.png":
            return self.image.url
        return static("img/default-avatar.png")

    @property
    def get_absolute_url(self):
        return reverse('accounts:user_detail', kwargs={'pk': self.id})
    
    def has_perm(self, perm, obj=None):
        "Does the user have a specific permission?"
        # Simplest possible answer: Yes, always
        return self.is_admin

    def has_module_perms(self, app_label):
        "Does the user have permissions to view the app `app_label`?"
        # Simplest possible answer: Yes, always
        return self.is_admin

    @property
    def is_staff(self):
        "Is the user a member of staff?"
        # Simplest possible answer: All admins are staff
        return self.is_admin
