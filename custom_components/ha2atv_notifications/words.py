"""The few words the integration itself puts on the television, and in the preview."""

WORDS: dict[str, dict[str, str]] = {
    "en": {
        "new": "New notification",
        "first_title": "HA2ATV",
        "first": "Notifications will show here",
        "test_title": "Test notification",
        "test": "Notifications are working",
        "laundry": "Laundry",
        "washing": "The washer is done",
        "battery": "Sensor battery low",
        "dryer": "Dryer finished",
        "bins": "Take out the trash",
    },
    "de": {
        "new": "Neue Benachrichtigung",
        "first_title": "HA2ATV",
        "first": "Hier erscheinen Benachrichtigungen",
        "test_title": "Test",
        "test": "Benachrichtigungen funktionieren",
        "laundry": "Wäsche",
        "washing": "Die Wäsche ist fertig",
        "battery": "Batterie schwach",
        "dryer": "Trockner ist fertig",
        "bins": "Heute Müll rausstellen",
    },
    "es": {
        "new": "Nueva notificación",
        "first_title": "HA2ATV",
        "first": "Las notificaciones aparecerán aquí",
        "test_title": "Prueba",
        "test": "Las notificaciones funcionan",
        "laundry": "Colada",
        "washing": "La lavadora ha terminado",
        "battery": "Batería baja",
        "dryer": "La secadora ha terminado",
        "bins": "Hoy toca sacar la basura",
    },
    "fr": {
        "new": "Nouvelle notification",
        "first_title": "HA2ATV",
        "first": "Les notifications s’afficheront ici",
        "test_title": "Notification de test",
        "test": "Les notifications fonctionnent",
        "laundry": "Lessive",
        "washing": "La lessive est terminée",
        "battery": "Pile faible",
        "dryer": "Sèche-linge terminé",
        "bins": "Sortir les poubelles",
    },
    "nl": {
        "new": "Nieuwe melding",
        "first_title": "HA2ATV",
        "first": "Meldingen verschijnen hier",
        "test_title": "Testmelding",
        "test": "Meldingen werken",
        "laundry": "Was",
        "washing": "De was is klaar",
        "battery": "Batterij bijna leeg",
        "dryer": "Droger is klaar",
        "bins": "Container buitenzetten",
    },
}

# What the note above "Someone is at the door" says until the owner writes their own.
# English for now, whatever the language.
DOOR_NOTE = "Message from Home Assistant. Please disregard the text below"


def words(language: str) -> dict[str, str]:
    """Return the words for Home Assistant's language, or English."""
    return WORDS.get(language.split("-")[0], WORDS["en"])
