from .models import Region
def regions(request):
    return {'REG_LIST': list(Region.objects.all())}
