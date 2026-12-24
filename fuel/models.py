from django.db import models


class Place(models.Model):
    """A US city or town. Loaded once, so no request ever waits for a geocoder."""

    key = models.CharField(max_length=100, help_text="Spelling-proof name, see places.place_key")
    name = models.CharField(max_length=100)
    state = models.CharField(max_length=2)
    lat = models.FloatField()
    lon = models.FloatField()

    class Meta:
        constraints = [
            # Also the index that find_place uses.
            models.UniqueConstraint(fields=["key", "state"], name="one_place_per_name_and_state")
        ]

    def __str__(self):
        return f"{self.name}, {self.state}"


class Station(models.Model):
    """One truck stop with one price, after cleaning the price file."""

    opis_id = models.PositiveIntegerField(unique=True)
    name = models.CharField(max_length=100)
    address = models.CharField(max_length=100)
    city = models.CharField(max_length=60)
    state = models.CharField(max_length=2)
    price = models.DecimalField(max_digits=6, decimal_places=4, help_text="US dollars per gallon")
    # The city's position: the price file has no coordinates.
    lat = models.FloatField()
    lon = models.FloatField()

    def __str__(self):
        return f"{self.name}, {self.city}, {self.state}"
