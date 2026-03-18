# rooms/serializers.py
from rest_framework import serializers
from .models import Room, RoomType

class RoomTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = RoomType
        fields = ['id', 'name', 'price', 'capacity', 'size']

class RoomSerializer(serializers.ModelSerializer):
    room_type = RoomTypeSerializer(read_only=True)
    main_image_url = serializers.SerializerMethodField()
    
    class Meta:
        model = Room
        fields = ['id', 'number', 'room_type', 'status', 'main_image_url']
    
    def get_main_image_url(self, obj):
        if obj.get_main_image():
            return obj.get_main_image().url
        return None