from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from travel.data import REGIONS, TOURS
from travel.models import Region, Tour, Review

REVIEWS = [('tavan-bogd', 'demo', 5, 'Алтайн нуруу, бүргэдчдийн айл мартагдашгүй байлаа. Хөтөч маш найрсаг.'),
           ('khuvsgul', 'demo', 5, 'Хөвсгөл нуурын эрэг дагуух аялал үнэхээр гоё, бүх зүйл цагтаа болсон.'),
           ('khongor', 'anna', 4, 'Хонгорын элсэн манхан дээрх нар жаргалт гайхалтай. Зам бага зэрэг сэгсрэнэ.'),
           ('terelj', 'anna', 5, 'Гэр бүлээрээ явсан, хүүхдүүд нүүдэлчин айлд амьдарч үзлээ.'),
           ('orkhon', 'demo', 4, 'Орхоны хөндийн түүх соёлын мэдээлэл сайн байсан.'),
           ('buir', 'anna', 4, 'Тайван, цэвэр агаартай. Дорнод талд дахин очно.')]

class Command(BaseCommand):
    help = 'Бүс нутаг, аялал, туршилтын сэтгэгдлийг өгөгдлийн санд ачаална'
    def handle(self, *a, **k):
        regs = {}
        for i, (key, v) in enumerate(REGIONS.items()):
            regs[key], _ = Region.objects.update_or_create(slug=key, defaults=dict(
                name=v['name'], color=v['color'], pts=v['pts'], lab_x=v['lab'][0], lab_y=v['lab'][1],
                pin_x=v['pin'][0], pin_y=v['pin'][1], stops='\n'.join(v['stops']), order=i))
        for t in TOURS:
            Tour.objects.update_or_create(region=regs[t['region']], slug=t['slug'], defaults=dict(
                name=t['name'], days=t['days'], price=t['price'],
                description=f"{t['region_name']} бүс нутгийн {t['days']} өдрийн аялал. Туршлагатай хөтөчтэй, жижиг бүлгийн аялал."))
        users = {n: User.objects.get_or_create(username=n)[0] for n in ('demo', 'anna')}
        for u in users.values():
            u.set_password('demo12345'); u.save()
        for slug, un, rate, text in REVIEWS:
            Review.objects.get_or_create(tour=Tour.objects.get(slug=slug), user=users[un], defaults=dict(rating=rate, text=text))
        self.stdout.write(self.style.SUCCESS(f'{Region.objects.count()} бүс, {Tour.objects.count()} аялал, {Review.objects.count()} сэтгэгдэл'))
