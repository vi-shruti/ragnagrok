from django.apps import apps
from django.contrib import admin

# from ragdoll.models import 



auto_register_models_list = [m for m in apps.get_app_config('ragdoll').get_models()]
#  if m.__name__ not in ['ClassName']
admin.site.register(auto_register_models_list)



# class ClassAdmin(admin.ModelAdmin):
#     ordering = ['depth']
#     list_per_page = 1000  # Set the number of items per page

# admin.site.register(ClassName, ClassAdmin)

