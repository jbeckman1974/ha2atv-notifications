# HA2ATV Notifications guide

Every setting, field and limit. To install, start with the [setup steps](../README.md#set-up).

- [Notifications from automations](#notifications-from-automations)
- [Choose the Apple TV](#choose-the-apple-tv)
- [Home Assistant notifications](#home-assistant-notifications)
- [Categories](#categories)
- [Settings](#settings)
- [Mute HA2ATV Virtual Doorbell on other devices](#mute-ha2atv-virtual-doorbell-on-other-devices)
- [Limits](#limits)
- [What it adds to your system](#what-it-adds-to-your-system)
- [Other ways to install](#other-ways-to-install)
- [Troubleshooting](#troubleshooting)
- [Update](#update)
- [Remove](#remove)

## Notifications from automations

An automation can send a notification with its own title, icon and color. To make your first automation, see Home Assistant's [automation tutorial](https://www.home-assistant.io/getting-started/automation/). In the [automation editor](https://www.home-assistant.io/docs/automation/editor/), select **Add action** under **Then do** and choose **Show a notification on Apple TV**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/automation-action-dark.jpg">
  <img src="images/automation-action-light.jpg" width="300" alt="The Show a notification on Apple TV action in Home Assistant's automation editor, with fields for the message, title, icon, category, Apple TV and icon color, and switches for Urgent and Repeat until dismissed">
</picture>

A bedtime reminder in YAML, for an automation that starts at a set time:

```yaml
action: ha2atv_notifications.send
data:
  title: Bedtime
  message: >-
    15 minutes to go.
    Have you brushed your teeth?
  icon: mdi:toothbrush
  color: purple
```

| Field | Required | Use |
| --- | --- | --- |
| `message` | Yes | The notification's text. About five lines fit on screen. |
| `title` | No | Short heading beside the icon. |
| `icon` | No | A Material Design icon, such as `mdi:toothbrush`. The HA2ATV icon appears if left empty. |
| `color` | No | `blue`, `green`, `orange`, `red`, `purple` or `gray`. The icon color in the settings applies if left empty. |
| `urgent` | No | `true` gives the notification a red icon and shows it before others that are waiting. The one on screen stays until it leaves. Do not rely on it for smoke, carbon monoxide, security or medical alarms. |
| `repeat` | No | `true` shows the notification again every minute for up to 30 minutes, until someone closes it on an Apple TV. Always urgent. See [Repeat until dismissed](#repeat-until-dismissed). |
| `apple_tv` | No | The name of one Apple TV, or a list of names. Every Apple TV shows the notification if left empty. See [Choose the Apple TV](#choose-the-apple-tv). |
| `category` | No | Replaces the automation's [category](#categories) for this notification. |

An automation that also [creates a persistent notification](https://www.home-assistant.io/actions/persistent_notification.create/) shows twice: once from this action and once from Notifications. Use one or the other.

The standard [`notify.send_message`](https://www.home-assistant.io/actions/notify.send_message/) action works too, with the HA2ATV Virtual Doorbell notify entity as its target. It takes a message and a title.

### Repeat until dismissed

Turn on **Repeat until dismissed** for a message that needs a response, such as an open freezer. To dismiss the notification on every Apple TV, press Back on the remote while it is on screen. Opening it full screen does not dismiss it.

To stop it from an automation, such as when the freezer door closes, use the action **Stop repeating a notification** with the same title:

```yaml
action: ha2atv_notifications.stop_repeating
data:
  title: Freezer
```

Every repeating notification stops if `title` is left empty.

### Choose the Apple TV

For homes with more than one Apple TV. Each one you add gets its own Virtual Doorbell, so an automation can send a notification to that TV only.

1. In Home Assistant, go to **Settings > Devices & services > HA2ATV Notifications** and select **Add an Apple TV**. Enter a name, such as Bedroom.
2. Open **Notifications** and scan the new QR code with your iPhone or iPad, as you did during setup.
3. On each of your other Apple TVs, go to **Settings > AirPlay and Apple Home > Cameras & Doorbells** and turn off **Doorbell Notifications** for **HA2ATV Bedroom**. Keep **HA2ATV Virtual Doorbell** on, because it reaches every Apple TV.
4. In your automation, choose the TV under **Apple TV**. In YAML, use its name:

```yaml
action: ha2atv_notifications.send
data:
  title: Bedtime
  message: 15 minutes to go
  apple_tv: Bedroom
```

### Send only while the TV is playing

This automation needs a media player for your TV in Home Assistant, such as the one from the [Apple TV integration](https://www.home-assistant.io/integrations/apple_tv/). Replace both entity names with your own.

```yaml
alias: Washer done on Apple TV
triggers:
  - trigger: state
    entity_id: binary_sensor.washer
    from: "on"
    to: "off"
conditions:
  - condition: state
    entity_id: media_player.living_room
    state: playing
actions:
  - action: ha2atv_notifications.send
    data:
      title: Laundry
      message: The washer is done
      icon: mdi:washing-machine
```

## Home Assistant notifications

Everything in Home Assistant's **Notifications** appears on Apple TV: [persistent notifications](https://www.home-assistant.io/integrations/persistent_notification/) from Home Assistant, from other integrations and from your automations. **Show Home Assistant notifications** in the [settings](#settings) turns all of this off.

- Messages appear as plain text, sized to read across the room.
- A notification from an automation uses that automation's [category](#categories).
- A notification that keeps updating, such as a download showing its progress, appears three times in ten minutes at most.
- A failed sign-in shows once every 10 minutes at most. To keep them off the TV, turn off **Show failed sign-ins**.

## Categories

Choose which kinds of notification reach the TV, using the [categories](https://www.home-assistant.io/docs/organizing/categories/) you give your automations in Home Assistant. To set one, go to **Settings > Automations & scenes**, open the menu beside an automation and choose **Assign category**.

Each category has a switch in the [settings](#settings) after its first notification.

- Notifications without a category always show.
- Category names ignore capital letters.
- Notifications in a switched-off category still leave a copy in Notifications while **Keep a copy in Home Assistant** is on.
- A switched-on category leaves the list after 90 days without a notification and returns with its next notification. A switched-off category stays.

## Settings

Go to **Settings > Devices & services > HA2ATV Notifications** and select **HA2ATV Notifications settings**. The preview follows each choice, and the next notification uses it.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/settings-dark.jpg">
  <img src="images/settings-light.jpg" alt="The settings page: a notification previewed on a television, beside the choices for text size, icon size, icon color, background and time">
</picture>

| Setting | Choices |
| --- | --- |
| Text size | Standard, Large or Extra large. Long messages use smaller text to fit. |
| Icon size | Standard, Small or No icon |
| Icon color | Blue, green, orange, red, purple or gray, for notifications without a color of their own |
| Background | Dark, Black or Light |
| Time | Automatic, 12-hour, 24-hour or Off. Automatic follows the country set in Home Assistant. |
| Explain the door message | On or off. Adds a note above "Someone is at the door", in your own words if you like. A long message uses that room instead. |
| Show Home Assistant notifications | On or off |
| Show failed sign-ins | On or off. Home Assistant's warnings about wrong sign-ins and blocked addresses, each shown once every 10 minutes at most. |
| Keep a copy in Home Assistant | On or off. Copies of notifications from automations stay in Notifications until dismissed, and appear in HA2ATV. The newest 100 are kept. |
| Categories | A switch for each category your notifications have used |

## Mute HA2ATV Virtual Doorbell on other devices

Optional. Stop HA2ATV Virtual Doorbell notifications on your other devices, and keep them on Apple TV. Set separately on each device.

In the Home app, tap the More button, then **Home Settings > Cameras & Doorbells > HA2ATV Virtual Doorbell**, and turn off notifications. Other doorbells keep their own settings. Repeat for each Apple TV you added.

To hide HA2ATV Virtual Doorbell in the Home app, touch and hold it, then tap **Remove from Home View**. Notifications still appear on Apple TV, and on your iPhone until you mute them. Do not remove the accessory. Apple TV uses HA2ATV Virtual Doorbell to show notifications.

## Limits

- **One notification at a time.** A new notification waits until the one on screen has left. Those that waited appear together, in a list of up to four.
- **Other doorbells.** HA2ATV Notifications won't interfere with your existing doorbell integrations. HA2ATV Virtual Doorbell is a separate accessory in Apple Home, with its own notification settings. Your other doorbells keep their settings and automations.
- **Waiting notifications.** Up to 20 can wait their turn. Any more do not appear on Apple TV. Those from automations still leave a copy in Notifications.
- **Restarts.** Notifications still waiting when Home Assistant restarts appear once it is running again, if they are less than an hour old.
- **Long messages** are cut off after about five lines. The copy in Notifications has the full text, up to 10,000 characters. Links and pictures in it show as plain text.
- **Emoji** are left out.
- **Alphabets.** Latin, Greek and Cyrillic.
- **Languages.** The settings page and the test notification are in English, Dutch, French, German and Spanish.
- HomePods set to announce doorbells may chime. Change a HomePod's doorbell setting in the Home app.
- Every Apple TV in the home shows notifications. To stop them on one, go to **Settings > AirPlay and Apple Home > Cameras & Doorbells** on that Apple TV and turn off **Doorbell Notifications**. To send some to one Apple TV only, see [Choose the Apple TV](#choose-the-apple-tv).
- Anyone in the room can read notifications on the TV. By default that includes Home Assistant's own Notifications.

## What it adds to your system

- **Home Assistant:** a device called HA2ATV Virtual Doorbell with a camera, a doorbell event, a notify entity and a **Send a test notification** button, plus a settings page.
- **HomeKit Bridge:** one entry that offers that camera, and nothing else, to Apple Home on port 21100 or the next free port.
- **Apple Home:** a doorbell camera called HA2ATV Virtual Doorbell.
- **Activity:** each notification sent to Apple TV is listed in Home Assistant's Activity with its text, the time and which Virtual Doorbell showed it. Entries are kept as long as the rest of your history, 10 days by default. Anyone who can open Activity can read them.
- **Storage:** Home Assistant's private `.storage` folder holds the picture of the notification on screen, a short video of it for the camera's live view, notifications still waiting to be shown and the category switches.
- **Network:** notifications pass from Home Assistant to Apple Home on your network. Nothing is sent to Nomi Digital.

It uses the HomeKit Bridge and FFmpeg integrations that come with Home Assistant.

## Other ways to install

**With the GitHub link**

1. In Home Assistant, go to **Settings > Marketplace** and select **Add from link**. If Home Assistant asks you to connect GitHub, follow the steps on screen, then select **Add from link** again. The connection only reads public information.
2. Enter `https://github.com/nomi-digital/ha2atv-notifications` and select **Add**. If Home Assistant asks for a type, choose **Integration**.
3. Select **HA2ATV Notifications** in the list, then **Install**. Restart Home Assistant if it asks.

**By copying the files**

Copy `custom_components/ha2atv_notifications` into the `custom_components` folder of your Home Assistant configuration, then restart Home Assistant.

**Start setup**

In Home Assistant, go to **Settings > Devices & services > Add integration** and choose **HA2ATV Notifications**.

## Troubleshooting

If nothing appears on Apple TV:

1. On Apple TV, go to **Settings > AirPlay and Apple Home > Cameras & Doorbells** and check that **Doorbell Notifications** is on for HA2ATV Virtual Doorbell.
2. Open HA2ATV Virtual Doorbell in the Home app. If it has no picture, check that Home Assistant is running and on the same network.
3. Wait a minute, then select **Send a test notification**. A new notification waits until the one on screen has left.

HA2ATV Notifications writes its warnings and errors to the [Home Assistant log](https://www.home-assistant.io/integrations/system_log/), under **Settings > System > Logs**.

Report a problem under [Issues](https://github.com/nomi-digital/ha2atv-notifications/issues).

## Update

If you installed from the Marketplace or with the GitHub link, new versions appear under **Settings > Updates**. Restart Home Assistant after updating. If you copied the files yourself, replace the `ha2atv_notifications` folder with the new one and restart Home Assistant.

## Remove

1. In Home Assistant, go to **Settings > Devices & services** and delete HA2ATV Notifications. Its HomeKit Bridge entry, stored picture and video, waiting notifications and category switches go with it.
2. Go to **Settings > Marketplace** and uninstall HA2ATV Notifications. If you copied the files yourself, delete the `ha2atv_notifications` folder.
3. In the Home app, open the settings of HA2ATV Virtual Doorbell and select **Remove Accessory**. Do the same for each Apple TV you added.
