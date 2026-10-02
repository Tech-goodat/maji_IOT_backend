from django.contrib.auth import authenticate

from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from knox.models import AuthToken

from meters.models import Meter

from .serializers import (
    SignUpSerializer,
    LoginSerializer,
    UserSerializer,
)


class UserViewSet(viewsets.ViewSet):

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[AllowAny]
    )
    def signup(self, request):

        serializer = SignUpSerializer(
            data=request.data
        )

        if serializer.is_valid():

            user = serializer.save()

            return Response(
                UserSerializer(user).data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[AllowAny]
    )
    def login(self, request):

        serializer = LoginSerializer(
            data=request.data
        )

        if not serializer.is_valid():

            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]

        user = authenticate(
            request,
            email=email,
            password=password
        )

        if user is None:

            return Response(
                {
                    "detail": "Invalid email or password."
                },
                status=status.HTTP_401_UNAUTHORIZED
            )

        meter = Meter.objects.filter(
            user=user
        ).first()

        if meter:

            meter.is_active = True

            meter.save(
                update_fields=["is_active"]
            )

        _, token = AuthToken.objects.create(user)

        return Response(
            {
                "token": token,
                "user": UserSerializer(user).data
            },
            status=status.HTTP_200_OK
        )

    @action(
        detail=False,
        methods=["post"],
        permission_classes=[IsAuthenticated]
    )
    def logout(self, request):

        meter = Meter.objects.filter(
            user=request.user
        ).first()

        if meter:

            meter.is_active = False

            meter.save(
                update_fields=["is_active"]
            )

        if request.auth:

            request.auth.delete()

        return Response(
            {
                "detail": "Logged out successfully."
            },
            status=status.HTTP_200_OK
        )

    @action(
        detail=False,
        methods=["get"],
        permission_classes=[IsAuthenticated]
    )
    def me(self, request):

        serializer = UserSerializer(
            request.user
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )