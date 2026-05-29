# Start

1) uv init
2) uv add django "psycopg[binary]" pillow openpyxl
3) uv run django-admin startproject config .
4) uv run python manage startapp core

# Next

uv run python manage.py makemigrations
uv run python manage.py migrate
uv run python manage.py import_data
