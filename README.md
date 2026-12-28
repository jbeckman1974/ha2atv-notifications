# HA2ATV Alerts

Home Assistant messages as tvOS notifications

### [Setup guide: ha2atv.info/alerts](https://ha2atv.info/alerts/)

![Apple TV 4K and its remote with two TV screens: a film with three alerts in the corner, and behind it the home screen with a laundry alert](docs/images/tv.webp)

HA2ATV Alerts draws each message as a picture and adds it to Apple Home as a doorbell camera. When a message arrives in Home Assistant's Notifications, or an automation sends one, the doorbell rings and Apple TV shows the picture in the corner of the screen for about 30 seconds.

The [HA2ATV](https://ha2atv.info) app for Apple TV lets you view and interact with your existing Home Assistant dashboards, and review notifications and updates.

## What you need

- Home Assistant 2026.12 or later
- An Apple TV in the same Apple Home, set up as a home hub
- An iPhone or iPad on the same network as Home Assistant

Home Assistant doesn't need the Apple TV integration.

## Install

The buttons in this guide open the right page in your own Home Assistant. They use my.home-assistant.io, Home Assistant's own link service. Nothing is added until you confirm it in Home Assistant.

This button opens the Marketplace in your Home Assistant and offers to add HA2ATV Alerts from this GitHub page. The first time, Home Assistant asks you to accept a warning about Marketplace items. Select **Install** there, and restart Home Assistant if it asks.

<a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=nomi-digital&amp;repository=ha2atv-alerts&amp;category=integration"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/open-marketplace-dark.svg"><img src="docs/images/open-marketplace-light.svg" height="58" alt="Open the Marketplace, my.home-assistant.io"></picture></a>

Without the button:

1. In Home Assistant, go to **Settings > Marketplace** and select **Add from link**.
2. Enter `https://github.com/nomi-digital/ha2atv-alerts` and select **Add**. If Home Assistant asks for a type, choose **Integration**.
3. Select **HA2ATV Alerts** in the list, then **Install**.
4. Restart Home Assistant if it asks.

To install by hand, copy `custom_components/ha2atv_alerts` into the `custom_components` folder of your Home Assistant configuration, then restart.

## Set up

1. This button starts adding HA2ATV Alerts to your Home Assistant. Confirm, then select **Submit**.

   <a href="https://my.home-assistant.io/redirect/config_flow_start/?domain=ha2atv_alerts"><picture><source media="(prefers-color-scheme: dark)" srcset="docs/images/start-setup-dark.svg"><img src="docs/images/start-setup-light.svg" height="58" alt="Start setup, my.home-assistant.io"></picture></a>

   Without the button, go to **Settings > Devices & services > Add integration** and choose **HA2ATV Alerts**.

   <img src="docs/images/setup.jpg" width="480" alt="The HA2ATV Alerts setup window in Home Assistant, with switches for Apple Home and for keeping a copy, and a Submit button">

2. Open **Notifications** at the bottom of the Home Assistant sidebar. A HomeKit Pairing notification shows a QR code.

   <img src="docs/images/pairing.jpg" width="380" alt="The Notifications panel in Home Assistant with a HomeKit Pairing message, a setup code and a QR code">

   *Example code. Scan the one in your own Home Assistant.*

3. In the Home app on your iPhone or iPad, tap **+ > Add Accessory** and scan the code.
4. Apple Home warns that the accessory is not certified. Choose to add it anyway.
5. In Home Assistant, go to **Settings > Devices & services > HA2ATV Alerts**, select **HA2ATV Alerts settings**, then **Send a test alert**.

### Keep alerts off your other devices

Your iPhone, iPad and Mac can also get a doorbell notification for each alert. Each device has its own setting. To show alerts only on Apple TV:

1. In the Home app on your iPhone or iPad, tap the More button, then **Home Settings > Cameras & Doorbells**.
2. Choose **TV alerts** and turn off its notifications. Leave the camera in Apple Home.
3. On Apple TV, go to **Settings > AirPlay and Apple Home > Notifications** and check that **TV alerts** is on.

## Home Assistant notifications

Messages in Home Assistant's **Notifications** appear on Apple TV with nothing more to set up. HomeKit pairing codes do not. Messages sent only to a phone are not in that list, so they stay on the phone.

To turn this off, use **Show Home Assistant notifications** in the settings.

## Send an alert

Use an automation for an alert with its own icon and color.

![Six example alerts, including a laundry alert and a list of three](docs/images/alerts.png)

1. Go to **Settings > Automations & scenes** and open or create an automation.
2. Under **Then do**, select **Add action** and choose **Show an alert on Apple TV**.
3. Enter a message, choose a title, icon and color, then save.

![The automation editor in Home Assistant with the Show an alert on Apple TV action open, showing fields for the message, title, icon, category and icon color](docs/images/automation.jpg)

The same action in YAML:

```yaml
action: ha2atv_alerts.send
data:
  title: Laundry
  message: The washing is done
  icon: mdi:washing-machine
  color: green
```

An automation that already adds a message to Notifications does not need this action too, or the alert appears twice.

`title`, `icon`, `color` and `category` are optional. Colors are blue, green, orange, red, purple and gray. The standard `notify.send_message` action also works, with a title and a message.

### Send only while the TV is playing

This one does need a media player for your TV in Home Assistant, such as the one from the Apple TV integration. Replace the two entity names with your own.

```yaml
alias: Washing done on Apple TV
triggers:
  - trigger: state
    entity_id: binary_sensor.washing_machine
    from: "on"
    to: "off"
conditions:
  - condition: state
    entity_id: media_player.living_room
    state: playing
actions:
  - action: ha2atv_alerts.send
    data:
      title: Laundry
      message: The washing is done
      icon: mdi:washing-machine
```

### Choose which alerts reach the TV

Alerts use the categories you give your automations in Home Assistant. To set one, go to **Settings > Automations & scenes**, open the menu beside an automation and choose **Assign category**.

After its first alert, each category has a switch in the settings. Switch one off to keep its alerts off the TV. Their copies still go to Home Assistant's Notifications if **Keep a copy in Home Assistant** is on.

- Alerts without a category always show.
- An alert can have a category of its own, which replaces the automation's. Add `category: Laundry` to its `data`.
- Capital letters make no difference: "Laundry" and "laundry" are one category.
- A category that is on leaves the list after 90 days without an alert. One that is off stays.

## Settings

Go to **Settings > Devices & services > HA2ATV Alerts** and select **HA2ATV Alerts settings**. A preview shows each choice as you make it, and the next alert uses it.

![The settings page: a preview of an alert beside the choices for text size, icon size, icon color and background](docs/images/settings.jpg)

- **Text size**: Standard, Large or Extra large. Long messages use smaller text to fit
- **Icon size**: Standard, Small or No icon
- **Icon color**: used for alerts without a color of their own
- **Background**: Dark, Black or Light
- **Time**: Automatic, 12-hour, 24-hour or Off. Automatic follows the country set in Home Assistant
- **Show Home Assistant notifications**: messages in Notifications also appear on Apple TV
- **Keep a copy in Home Assistant**: copies stay in Notifications until dismissed
- **Categories**: a switch for each category your alerts use

## Safety

Do not rely on HA2ATV Alerts for smoke, carbon monoxide, security or medical alarms. Alerts can be delayed or missed.

## Good to know

- tvOS adds "Someone is at the door" to the lower section of all alerts. It can't be changed.
- **Notifications that keep updating**, such as a backup that shows its progress, appear up to three times in ten minutes until their words change.
- **Alerts sent close together** wait until the first has left the screen, then appear as a list of up to four. Alerts still waiting when Home Assistant restarts appear once it is running again, if they are less than an hour old.
- **Long messages** are cut off after about five lines. The kept copy has the full text.
- **Emoji** are left out of the picture.
- **Languages**: settings are in English, Dutch, French, German and Spanish. Messages can use the Latin, Greek or Cyrillic alphabet.
- **Every Apple TV in the home** can show the alerts. Choose which ones in **Settings > AirPlay and Apple Home > Notifications** on each Apple TV.
- **HomePods** set to announce doorbells may chime.

## If nothing appears

1. Open the camera in the Home app. If it shows no picture, check that Home Assistant is running and on the same network.
2. On Apple TV, go to **Settings > AirPlay and Apple Home > Notifications** and check that **TV alerts** is on.
3. Press **Send a test alert** after a minute. A new alert waits while another is on screen.

## Remove

Delete **HA2ATV Alerts** in **Settings > Devices & services**. The doorbell it added to HomeKit Bridge and the stored picture go with it. Then remove the camera in the Home app.

## Privacy

Anyone in the room can read alerts on the TV, including Home Assistant notifications such as failed sign-ins. They can also appear on the phones of people who share your home.

HA2ATV Alerts passes messages from Home Assistant to Apple Home on your network. Nothing is sent to Nomi Digital. The latest picture, and any alerts still waiting to be shown, are stored in Home Assistant's private `.storage` folder.

## See alerts again in HA2ATV

An alert leaves the screen after about 30 seconds. The [HA2ATV](https://ha2atv.info) app keeps it in a notification list on Apple TV, beside your Home Assistant dashboards. Dismiss one alert or all of them with the remote.

![HA2ATV on Apple TV: a dashboard with three notifications waiting, and the notification list with a Dismiss button](docs/images/ha2atv.webp)

*Touch the remote to show the bell. Turn on **Status bar** in the HA2ATV settings to keep it on screen.*

[Get HA2ATV on the App Store](https://apps.apple.com/app/apple-store/id6826436667?pt=129100560&ct=ha2atv-alerts&mt=8). One-time purchase, every feature included.

## Credits

- Text: [Inter](https://rsms.me/inter/), SIL Open Font License
- Icons: [Material Design Icons](https://pictogrammers.com/library/mdi/), Apache License 2.0

HA2ATV Alerts is an independent project, not affiliated with or certified by Apple or the Open Home Foundation. MIT licensed.

Apple, Apple TV, HomeKit, HomePod, iPhone and iPad are trademarks of Apple Inc.
