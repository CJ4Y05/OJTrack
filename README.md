# OJTrack_Prototype
This is a prototype for our Capstone Project called OJTrack. This system allows students to log their hours and submit their requirements and documents.

## Run it (Windows)
```
python -m venv venv
venv\Scripts\python -m pip install -r requirements.txt
cd ojtrack
..\venv\Scripts\python manage.py runserver
```
Open http://127.0.0.1:8000/ and sign in with `student`, `supervisor`, `coordinator` or `admin` (password `demo123`).

`prototype/` is the original static mockup and opens without Django (`prototype/index.html`).
