# services/admin.py
from django.contrib import admin
from .models import ServiceCategory, RoomServiceRequest, FoodCategory, MenuItem, RoomServiceOrder, OrderItem

@admin.register(ServiceCategory)
class ServiceCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'description']
    search_fields = ['name']

@admin.register(RoomServiceRequest)
class RoomServiceRequestAdmin(admin.ModelAdmin):
    list_display = ['room_number', 'guest_name', 'service_type', 'status', 'priority', 'created_at']
    list_filter = ['status', 'priority', 'service_type']
    search_fields = ['room_number', 'guest_name']

@admin.register(FoodCategory)
class FoodCategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'available', 'order']
    list_filter = ['available']

@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'price', 'available', 'preparation_time']
    list_filter = ['category', 'available', 'is_vegetarian', 'is_spicy']
    search_fields = ['name']

@admin.register(RoomServiceOrder)
class RoomServiceOrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'room_number', 'guest_name', 'status', 'total_amount', 'created_at']
    list_filter = ['status', 'payment_method']
    search_fields = ['order_number', 'room_number', 'guest_name']

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'menu_item', 'quantity', 'unit_price', 'subtotal']
    list_filter = ['menu_item__category']


# services/admin.py
from django.contrib import admin
from .models import SpaService, SpaBooking

@admin.register(SpaService)
class SpaServiceAdmin(admin.ModelAdmin):
    list_display = ['name', 'service_type', 'price', 'duration', 'available']
    list_filter = ['service_type', 'available']
    list_editable = ['price', 'available']
    search_fields = ['name', 'description']
    ordering = ['service_type', 'price']

@admin.register(SpaBooking)
class SpaBookingAdmin(admin.ModelAdmin):
    list_display = ['user', 'service', 'booking_date', 'booking_time', 'status']
    list_filter = ['status', 'booking_date']
    search_fields = ['user__username', 'service__name']
    readonly_fields = ['created_at', 'updated_at']