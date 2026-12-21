import os

import django

# pokreće Django prije svake seed skripte, da skripte mogu koristiti modele
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()
