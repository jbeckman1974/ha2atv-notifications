"""The few words the integration itself puts on the television."""

WORDS: dict[str, dict[str, str]] = {
    "en": {
        "heading": "Home Assistant Notification:",
        "new": "New alert",
        "first_title": "TV alerts",
        "first": "Alerts will show here",
        "test_title": "Test alert",
        "test": "Alerts are working",
    },
    "de": {
        "heading": "Home-Assistant-Benachrichtigung:",
        "new": "Neue Meldung",
        "first_title": "TV-Meldungen",
        "first": "Hier erscheinen Meldungen",
        "test_title": "Testmeldung",
        "test": "Meldungen funktionieren",
    },
    "es": {
        "heading": "Notificación de Home Assistant:",
        "new": "Nuevo aviso",
        "first_title": "Avisos en la TV",
        "first": "Los avisos aparecerán aquí",
        "test_title": "Aviso de prueba",
        "test": "Los avisos funcionan",
    },
    "fr": {
        "heading": "Notification Home Assistant :",
        "new": "Nouvelle alerte",
        "first_title": "Alertes TV",
        "first": "Les alertes s’afficheront ici",
        "test_title": "Alerte de test",
        "test": "Les alertes fonctionnent",
    },
    "nl": {
        "heading": "Home Assistant-melding:",
        "new": "Nieuwe melding",
        "first_title": "Tv-meldingen",
        "first": "Meldingen verschijnen hier",
        "test_title": "Testmelding",
        "test": "Meldingen werken",
    },
}


def words(language: str) -> dict[str, str]:
    """Return the words for Home Assistant's language, or English."""
    return WORDS.get(language.split("-")[0], WORDS["en"])
