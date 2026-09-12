from django.contrib.auth import get_user_model

User = get_user_model()


class EmailAuthBackend:

    def authenticate(self, request, email=None, password=None, **kwargs):

        if not email or not password:
            return None

        email = User.objects.normalize_email(email)

        try:
            user = User.objects.get(email=email)

        except User.DoesNotExist:
            return None

        if user.check_password(password):
            return user

        return None

    def get_user(self, user_id):

        try:
            return User.objects.get(pk=user_id)

        except User.DoesNotExist:
            return None