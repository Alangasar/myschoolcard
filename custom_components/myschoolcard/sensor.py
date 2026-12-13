"""Sensor platform for MySchoolCard."""
import datetime
import logging
from datetime import timedelta

from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.exceptions import PlatformNotReady
from homeassistant.helpers.entity import Entity
from homeassistant.util import Throttle

from .api import MySchoolCard
from .const import (
    DEFAULT_NAME,
    DEFAULT_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(hass, entry, async_add_entities):
    """Setup sensor platform."""
    config = {
        CONF_USERNAME: entry.data[CONF_USERNAME],
        CONF_PASSWORD: entry.data[CONF_PASSWORD],
    }

    client = MySchoolCard(config[CONF_USERNAME], config[CONF_PASSWORD])
    cards = await hass.async_add_executor_job(client.get_all_data)
    if cards is None:
        raise PlatformNotReady("Unable to retrieve school cards")

    async_add_entities(
        MySchoolCardSensor(config, card_id, card_data)
        for card_id, card_data in cards.items()
    )


class MySchoolCardSensor(Entity):
    def __init__(self, config, card_id, card_data):
        """Initialize the sensor with the first fetched balance."""
        self._username = config[CONF_USERNAME]
        self._password = config[CONF_PASSWORD]
        self._icon = "mdi:cash"
        self._device_class = "monetary"
        self._unit_of_measurement = "RUB"
        self.card_id = card_id
        self._set_card_data(card_data)
        self.async_update = Throttle(
            timedelta(minutes=DEFAULT_SCAN_INTERVAL)
        )(self.async_update)

    def _set_card_data(self, card_data):
        """Update the balance and its attributes together."""
        self.data = card_data
        self._state = card_data["balance"]
        self.line_name = card_data["line_name"]
        self.last_updated = self.update_time()

    @property
    def unique_id(self):
        """
        Return a unique, Home Assistant friendly identifier for this entity.
        """
        return f"{DEFAULT_NAME}_{self.card_id}"

    @property
    def name(self):
        """Return the name of the sensor."""
        return f"MySchoolCard {self.line_name} Card"

    @property
    def state(self):
        """Return the state of the sensor."""
        return self._state

    @property
    def unit_of_measurement(self):
        """Return the unit of measurement of this entity, if any."""
        return self._unit_of_measurement

    @property
    def device_class(self):
        """Return the device_class of this entity, if any."""
        return self._device_class

    @property
    def icon(self):
        """Return the icon of the sensor."""
        return self._icon

    @property
    def extra_state_attributes(self):
        """Return device specific state attributes."""
        attr = {}
        attr["name"] = self.data["line_name"]
        attr["docnumber"] = self.data["docnumber"]
        attr["balance"] = self._state
        attr["year_tarif"] = str(self.data["yearpayment"]) + " RUB"
        attr["transport_tarif"] = str(self.data["tctarif"]) + " RUB"
        attr["last_updated"] = self.last_updated

        return attr

    async def async_update(self):
        """Fetch new state data for the sensor.
        This is the only method that should fetch new data for Home Assistant.
        """

        client = MySchoolCard(self._username, self._password)
        cards = await self.hass.async_add_executor_job(client.get_all_data)
        if cards is None:
            return

        card_data = cards.get(self.card_id)
        if card_data is None:
            _LOGGER.warning("School card is missing from the response")
            return

        self._set_card_data(card_data)

    def update_time(self):
        """gets update time"""
        updated = datetime.datetime.now().strftime("%d.%m.%Y %H:%M")

        return updated
