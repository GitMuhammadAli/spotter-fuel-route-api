# Fuel stop planner API

Give it a start and a finish in the USA. It will return the route, the cheapest places to stop for
fuel, and the total fuel cost. Django, work in progress.

## Run it

You need Python 3.12 or newer.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
```

**Price file:** put `fuel-prices-for-be-assessment.csv`, as supplied with the assessment, in this
folder next to `manage.py`. It is not in the repo because it is not ours to publish.

```bash
python manage.py load_stations
python manage.py runserver
```

Tests: `python manage.py test`
