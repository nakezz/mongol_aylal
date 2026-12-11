1) python -m venv .venv && source .venv/bin/activate
2) pip install -r requirements.txt
3) .env.example -> .env болгож хуулаад бөглөнө
4) python manage.py migrate
5) python manage.py seed_data          # бүс нутаг, аялал, сэтгэгдэл ачаална
6) python manage.py createsuperuser    # /admin/ -д нэвтрэх
7) python manage.py runserver