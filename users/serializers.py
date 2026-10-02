from rest_framework import serializers
from django.contrib.auth import get_user_model

from meters.models import Meter


User = get_user_model()


class SignUpSerializer(serializers.ModelSerializer):

    confirm_password = serializers.CharField(
        write_only=True
    )

    class Meta:
        model = User

        fields = [
            "id",
            "email",
            "password",
            "confirm_password",
            "username",
        ]

        extra_kwargs = {
            "password": {
                "write_only": True
            }
        }

    def validate(self, attrs):

        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {
                    "confirm_password": "Passwords do not match."
                }
            )

        return attrs

    def create(self, validated_data):

        validated_data.pop("confirm_password")

        user = User.objects.create_user(
            **validated_data
        )

        meter_number = f"MTR-{user.id:05d}"

        Meter.objects.create(
            user=user,
            meter_number=meter_number,
            balance=10.00,
            balance_status=Meter.BalanceStatus.NORMAL,
            valve_open=True,
            closure_source=Meter.ClosureSource.NONE,
            is_active=False
        )

        return user


class LoginSerializer(serializers.Serializer):

    email = serializers.EmailField()

    password = serializers.CharField(
        write_only=True
    )


class UserSerializer(serializers.ModelSerializer):

    meter_number = serializers.SerializerMethodField()

    class Meta:
        model = User

        fields = [
            "id",
            "email",
            "username",
            "meter_number",
            "is_staff",
            "is_superuser",
        ]

        read_only_fields = [
            "id",
            "meter_number",
            "is_staff",
            "is_superuser",
        ]

    def get_meter_number(self, obj):

        try:
            return obj.meter.meter_number

        except Meter.DoesNotExist:
            return None