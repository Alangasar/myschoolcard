"""Client for the My School Card service."""

import logging

import requests

from .const import DN

_LOGGER = logging.getLogger(__name__)
_REQUEST_TIMEOUT = 10
_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/91.0.4472.101 Safari/537.36"
}


class MySchoolCard:
    def __init__(self, phone_number, password):
        self.phone_number = phone_number
        self.password = password
        self.info = {}

    def login(self):
        """Authenticate and retrieve the cards in one session."""
        self.info = {}
        try:
            with requests.Session() as session:
                response = session.post(
                    DN + "school/api/login",
                    data={"phone": self.phone_number, "password": self.password},
                    headers=_HEADERS,
                    timeout=_REQUEST_TIMEOUT,
                )
                response.raise_for_status()
                uid = response.json()["parent"]["uid"]

                response = session.post(
                    DN + "school/api-loginparent",
                    params={"puid": uid},
                    headers=_HEADERS,
                    timeout=_REQUEST_TIMEOUT,
                )
                response.raise_for_status()
                cards = response.json()["clientlist"]

            self.info = {
                card["id"]: {
                    "line_name": card["nick"],
                    "balance": float(str(card["nicebalance"]).replace(" ", "")),
                    "docnumber": card["docnumber"],
                    "yearpayment": card["yearpayment"],
                    "tctarif": card["tctarif"],
                }
                for card in cards
            }
        except (requests.RequestException, KeyError, TypeError, ValueError) as err:
            _LOGGER.warning("Unable to retrieve school cards (%s)", type(err).__name__)
            return False

        return True

    def get_all_data(self):
        """Return the cards, or None if they could not be retrieved."""
        return self.info if self.login() else None
