from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q


class EmailOrPhoneBackend(ModelBackend):

    def authenticate(
        self,
        request,
        username=None,
        password=None,
        **kwargs,
    ):

        if password is None:
            return None

        
        identifier = (
            username
            or kwargs.get("identifier")
            or kwargs.get("email")
            or kwargs.get("phone_number")
        )

        if not identifier or not isinstance(identifier, str):
            return None

        identifier = identifier.strip()

        if not identifier:
            return None

        UserModel = get_user_model()

        matching_users = list(
            UserModel.objects.filter(
                Q(username__iexact=identifier)
                | Q(email__iexact=identifier)
                | Q(phone_number=identifier)
            )[:2]
        )

        
        if len(matching_users) != 1:
            
            UserModel().set_password(password)
            return None

        user = matching_users[0]

        if user.check_password(password) and self.user_can_authenticate(user):
            return user

        return None