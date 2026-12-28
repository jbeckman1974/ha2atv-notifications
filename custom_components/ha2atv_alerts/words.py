"""The few words the integration itself puts on the television, and in the preview."""

WORDS: dict[str, dict[str, str]] = {
    "en": {
        "new": "New alert",
        "first_title": "TV alerts",
        "first": "Alerts will show here",
        "test_title": "Test alert",
        "test": "Alerts are working",
        "security": "Security",
        "door": "Back door is open",
        "dryer": "Dryer finished",
        "bins": "Bins go out tonight",
    },
    "de": {
        "new": "Neue Meldung",
        "first_title": "TV-Meldungen",
        "first": "Hier erscheinen Meldungen",
        "test_title": "Testmeldung",
        "test": "Meldungen funktionieren",
        "security": "Sicherheit",
        "door": "Hintertür ist offen",
        "dryer": "Trockner ist fertig",
        "bins": "Heute Müll rausstellen",
    },
    "es": {
        "new": "Nuevo aviso",
        "first_title": "Avisos en la TV",
        "first": "Los avisos aparecerán aquí",
        "test_title": "Aviso de prueba",
        "test": "Los avisos funcionan",
        "security": "Seguridad",
        "door": "Puerta trasera abierta",
        "dryer": "La secadora ha terminado",
        "bins": "Hoy toca sacar la basura",
    },
    "fr": {
        "new": "Nouvelle alerte",
        "first_title": "Alertes TV",
        "first": "Les alertes s’afficheront ici",
        "test_title": "Alerte de test",
        "test": "Les alertes fonctionnent",
        "security": "Sécurité",
        "door": "Porte arrière ouverte",
        "dryer": "Sèche-linge terminé",
        "bins": "Sortir les poubelles",
    },
    "nl": {
        "new": "Nieuwe melding",
        "first_title": "Tv-meldingen",
        "first": "Meldingen verschijnen hier",
        "test_title": "Testmelding",
        "test": "Meldingen werken",
        "security": "Beveiliging",
        "door": "Achterdeur staat open",
        "dryer": "Droger is klaar",
        "bins": "Container buitenzetten",
    },
}


def words(language: str) -> dict[str, str]:
    """Return the words for Home Assistant's language, or English."""
    return WORDS.get(language.split("-")[0], WORDS["en"])
