"""The few words the integration itself puts on the television."""

WORDS: dict[str, dict[str, str]] = {
    "en": {
        "heading": "Notification",
        "heading_many": "Notifications",
        "new": "New alert",
        "first_title": "TV alerts",
        "first": "Alerts will show here",
        "test_title": "Test alert",
        "test": "Alerts are working",
    },
    "de": {
        "heading": "Benachrichtigung",
        "heading_many": "Benachrichtigungen",
        "new": "Neue Meldung",
        "first_title": "TV-Meldungen",
        "first": "Hier erscheinen Meldungen",
        "test_title": "Testmeldung",
        "test": "Meldungen funktionieren",
    },
    "es": {
        "heading": "Notificación",
        "heading_many": "Notificaciones",
        "new": "Nuevo aviso",
        "first_title": "Avisos en la TV",
        "first": "Los avisos aparecerán aquí",
        "test_title": "Aviso de prueba",
        "test": "Los avisos funcionan",
    },
    "fr": {
        "heading": "Notification",
        "heading_many": "Notifications",
        "new": "Nouvelle alerte",
        "first_title": "Alertes TV",
        "first": "Les alertes s’afficheront ici",
        "test_title": "Alerte de test",
        "test": "Les alertes fonctionnent",
    },
    "nl": {
        "heading": "Melding",
        "heading_many": "Meldingen",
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
