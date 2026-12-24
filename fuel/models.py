from django.db import models


class Station(models.Model):
    """One truck stop with one price, after cleaning the price file."""

    opis_id = models.PositiveIntegerField(unique=True)
    name = models.CharField(max_length=100)
    address = models.CharField(max_length=100)
    city = models.CharField(max_length=60)
    state = models.CharField(max_length=2)
    price = models.DecimalField(max_digits=6, decimal_places=4, help_text="US dollars per gallon")

    def __str__(self):
        return f"{self.name}, {self.city}, {self.state}"
