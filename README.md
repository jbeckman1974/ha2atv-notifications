# HA2ATV Alerts

Home Assistant messages as tvOS notifications

HA2ATV Alerts is a free custom integration for Home Assistant. Home Assistant notifications and alerts from your automations appear on Apple TV for about 30 seconds, over whatever you are watching.

**Setup guide with pictures: [ha2atv.info/alerts](https://ha2atv.info/alerts/)**

Version 0.1.0 · [MIT License](LICENSE) · Home Assistant 2026.12 or later · Made by Nomi Digital, the makers of [HA2ATV](https://ha2atv.info) for Apple TV

![Apple TV 4K and its remote with two TV screens: a film with a list of three alerts in the corner, and behind it the tvOS Home Screen with a laundry alert](docs/images/tv.webp)

![Three alerts as HA2ATV Alerts draws them: a laundry alert with a title and icon, a list of three alerts, and a garden alert with five lines of text](docs/images/alert-styles.png)

## How it works

Apple TV shows a notification when a doorbell rings in Apple Home. HA2ATV Alerts adds a virtual doorbell named TV alerts and rings it for each alert, with the alert as its camera picture. Home Assistant's own [HomeKit Bridge](https://www.home-assistant.io/integrations/homekit/) carries it to Apple Home. The Apple TV integration is not involved.

> [!WARNING]
> Do not rely on HA2ATV Alerts for smoke, carbon monoxide, security or medical alarms. Alerts can be delayed or missed.

### What it adds to your system

- **Home Assistant:** a device named TV alerts with a camera, a virtual doorbell, a notify entity and a **Send a test alert** button, plus a settings page.
- **HomeKit Bridge:** one entry that offers that camera, and nothing else, to Apple Home on port 21100 or the next free port.
- **Apple Home:** a virtual doorbell camera named TV alerts.
- **Storage:** Home Assistant's private `.storage` folder holds the latest alert picture, a short video of it for the camera's live view, alerts still waiting to be shown and the category switches.
- **Network:** alerts pass from Home Assistant to Apple Home on your network. Nothing is sent to Nomi Digital.

It uses the HomeKit Bridge and FFmpeg integrations that come with Home Assistant.

### What follows from the virtual doorbell

- tvOS adds "Someone is at the door" to the lower section of all alerts. That line can't be changed.
- iPhone, iPad and Mac may show each alert as a doorbell notification, for everyone who shares your home. You can [mute them](#mute-alerts-on-other-devices).
- HomePods set to announce doorbells may chime. Change a HomePod's doorbell setting in the Home app.
- Every Apple TV in the home can show alerts. Choose which in **Settings > AirPlay and Apple Home > Notifications** on each Apple TV.
- Anyone in the room can read alerts on the TV. By default that includes everything in Home Assistant's Notifications, such as failed sign-ins.

## Install and set up

You need Home Assistant 2026.12 or later, an Apple TV in the same Apple Home that is set up as a home hub, and an iPhone or iPad on the same network as Home Assistant.

The two buttons use [my.home-assistant.io](https://www.home-assistant.io/integrations/my/), Home Assistant's own link service, to open the right page in your Home Assistant. Nothing is added until you confirm it there.

1. **Install.** The button opens the [Marketplace](https://www.home-assistant.io/integrations/marketplace/) built into Home Assistant and offers to add HA2ATV Alerts from this GitHub page. The first time, Home Assistant asks you to accept a warning about Marketplace items. Select **Install**, then restart Home Assistant if it asks.

   <a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=nomi-digital&amp;repository=ha2atv-alerts&amp;category=integration"><img src="docs/images/open-marketplace.svg" width="380" alt="Open the Marketplace, my.home-assistant.io/redirect/marketplace_repository"></a>

2. **Start.** The button opens the setup window. Its three switches are on. To keep Home Assistant's own notifications off the TV, turn off **Show Home Assistant notifications**. Then select **Submit**.

   <a href="https://my.home-assistant.io/redirect/config_flow_start/?domain=ha2atv_alerts"><img src="docs/images/start-setup.svg" width="380" alt="Start setup, my.home-assistant.io/redirect/config_flow_start"></a>

3. **Scan.** Open **Notifications** at the bottom of the Home Assistant sidebar. In the Home app on your iPhone or iPad, tap **+ > Add Accessory** and scan the code in the HomeKit Pairing message. The Home app on a Mac can't add accessories. Apple Home says the accessory isn't certified, as it does for anything added through HomeKit Bridge. Add it anyway.
4. **Test.** Go to **Settings > Devices & services > HA2ATV Alerts**, select **HA2ATV Alerts settings**, then **Send a test alert**. Apple TV shows "Test alert: Alerts are working".

<p>
<img src="docs/images/setup.jpg" width="400" alt="Step 2: the setup window in Home Assistant, titled Show alerts on Apple TV, with three switches turned on and a Submit button">
<img src="docs/images/pairing.jpg" width="395" alt="Step 3: the Notifications panel in Home Assistant with a HomeKit Pairing message, a setup code and a QR code">
</p>

*The setup window in step 2 and the pairing message in step 3. The code is an example. The pairing message names the doorbell with its port, as in TV alerts:21100.*

<details>
<summary>Install without the button</summary>

**From the Marketplace**

1. In Home Assistant, go to **Settings > Marketplace** and select **Add from link**.
2. Enter `https://github.com/nomi-digital/ha2atv-alerts` and select **Add**. If Home Assistant asks for a type, choose **Integration**.
3. Select **HA2ATV Alerts** in the list, then **Install**. Restart Home Assistant if it asks.

**By copying the files**

Copy `custom_components/ha2atv_alerts` into the `custom_components` folder of your Home Assistant configuration, then restart Home Assistant.

**Step 2 without the button**

Go to **Settings > Devices & services > Add integration** and choose **HA2ATV Alerts**.

</details>

### Mute alerts on other devices

Optional. Alerts can also appear on iPhone, iPad and Mac, and each device has its own setting.

In the Home app, tap the More button, then **Home Settings > Cameras & Doorbells > TV alerts**, and turn off notifications. Keep TV alerts in the home, because Apple TV needs it there.

## Alerts from automations

An automation can send an alert with its own title, icon and color. To make your first automation, see Home Assistant's [automation tutorial](https://www.home-assistant.io/getting-started/automation/). In the [automation editor](https://www.home-assistant.io/docs/automation/editor/), select **Add action** under **Then do** and choose **Show an alert on Apple TV**.

<img src="docs/images/automation-action.jpg" width="300" alt="The Show an alert on Apple TV action in Home Assistant's automation editor, with fields for the message, title, icon, category and icon color">

The same action in YAML:

```yaml
action: ha2atv_alerts.send
data:
  title: Laundry
  message: The washing is done
  icon: mdi:washing-machine
  color: green
```

| Field | Required | Use |
| --- | --- | --- |
| `message` | Yes | The alert's text. About five lines fit on screen. |
| `title` | No | Short heading beside the icon. |
| `icon` | No | A Material Design icon, such as `mdi:washing-machine`. The HA2ATV icon appears if left empty. |
| `color` | No | `blue`, `green`, `orange`, `red`, `purple` or `gray`. The icon color in the settings applies if left empty. |
| `category` | No | Replaces the automation's [category](#categories) for this alert. |

An automation that also [creates a persistent notification](https://www.home-assistant.io/actions/persistent_notification.create/) shows twice: once from this action and once from Notifications. Use one or the other.

The standard [`notify.send_message`](https://www.home-assistant.io/actions/notify.send_message/) action works too, with the TV alerts notify entity as its target. It takes a message and a title.

### Send only while the TV is playing

This automation needs a media player for your TV in Home Assistant, such as the one from the [Apple TV integration](https://www.home-assistant.io/integrations/apple_tv/). Replace both entity names with your own.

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

## Home Assistant notifications

Everything in Home Assistant's **Notifications** appears on Apple TV: [persistent notifications](https://www.home-assistant.io/integrations/persistent_notification/) from Home Assistant, from other integrations and from your automations. **Show Home Assistant notifications** in the [settings](#settings) turns all of this off.

- Links, pictures and formatting marks are removed, leaving plain text.
- HomeKit pairing codes stay off the TV.
- A message sent only to a phone isn't in Notifications, so it stays on the phone.
- A notification from an automation uses that automation's [category](#categories).
- A notification that keeps updating, such as a download showing its progress, appears three times in ten minutes at most.
- Up to 20 notifications wait their turn. Notifications beyond 20 are skipped.

## Categories

Alerts use the [categories](https://www.home-assistant.io/docs/organizing/categories/) you give your automations in Home Assistant. To set one, go to **Settings > Automations & scenes**, open the menu beside an automation and choose **Assign category**.

Each category has a switch in the [settings](#settings) after its first alert. Switch a category off to keep its alerts off the TV.

- Alerts without a category always show.
- Category names ignore capital letters.
- Alerts in a switched-off category still leave a copy in Notifications while **Keep a copy in Home Assistant** is on.
- A switched-on category leaves the list after 90 days without an alert and returns with its next alert. A switched-off category stays.

## Settings

Go to **Settings > Devices & services > HA2ATV Alerts** and select **HA2ATV Alerts settings**. The preview follows each choice, and the next alert uses it.

![The settings page: a preview of an alert beside the choices for text size, icon size, icon color and background](docs/images/settings.jpg)

| Setting | Choices |
| --- | --- |
| Text size | Standard, Large or Extra large. Long messages use smaller text to fit. |
| Icon size | Standard, Small or No icon |
| Icon color | Blue, green, orange, red, purple or gray, for alerts without a color of their own |
| Background | Dark, Black or Light |
| Time | Automatic, 12-hour, 24-hour or Off. Automatic follows the country set in Home Assistant. |
| Show Home Assistant notifications | On or off |
| Keep a copy in Home Assistant | On or off. Copies of alerts from automations stay in Notifications until dismissed, and appear in HA2ATV. |
| Categories | A switch for each category your alerts have used |

## Limits

- **One alert at a time.** A new alert waits until the alert on screen has left. Alerts that waited appear together, in a list of up to four.
- **Restarts.** Alerts still waiting when Home Assistant restarts appear once it is running again, if they are less than an hour old.
- **Long messages** are cut off after about five lines. The copy in Notifications has the full text.
- **Emoji** are left out.
- **Alphabets.** Latin, Greek and Cyrillic.
- **Languages.** The settings page and the test alert are in English, Dutch, French, German and Spanish.

## Troubleshooting

If nothing appears on Apple TV:

1. On Apple TV, go to **Settings > AirPlay and Apple Home > Notifications** and check that TV alerts is on.
2. Open TV alerts in the Home app. If it has no picture, check that Home Assistant is running and on the same network.
3. Wait a minute, then select **Send a test alert**. A new alert waits until the one on screen has left.

HA2ATV Alerts writes its warnings and errors to the [Home Assistant log](https://www.home-assistant.io/integrations/system_log/), under **Settings > System > Logs**.

Report a problem under [Issues](https://github.com/nomi-digital/ha2atv-alerts/issues).

## Update and remove

**Update.** If you installed from the Marketplace, new versions appear under **Settings > Updates**. Restart Home Assistant after updating. If you copied the files yourself, replace the `ha2atv_alerts` folder with the new one and restart Home Assistant.

**Remove.** Delete HA2ATV Alerts in **Settings > Devices & services**. Its HomeKit Bridge entry, stored picture and video, waiting alerts and category switches go with it. Then uninstall it in **Settings > Marketplace**, or delete the folder if you copied the files, and remove TV alerts in the Home app.

## HA2ATV for Apple TV

The [HA2ATV](https://ha2atv.info) app for Apple TV lets you view and interact with your existing Home Assistant dashboards, and review notifications and updates.

After an alert leaves the screen, HA2ATV still has it in a notification list, where the remote dismisses alerts one by one or all at once.

![HA2ATV on Apple TV: a dashboard with three notifications waiting, and the notification list with Dismiss and Dismiss all buttons](docs/images/ha2atv-list.webp)

[Get HA2ATV on the App Store](https://apps.apple.com/app/apple-store/id6826436667?pt=129100560&ct=ha2atv-alerts&mt=8). One-time purchase, every feature included.

## License and credits

HA2ATV Alerts is released under the [MIT License](LICENSE).

- Text: [Inter](https://rsms.me/inter/), SIL Open Font License
- Icons: [Material Design Icons](https://pictogrammers.com/library/mdi/), Apache License 2.0

HA2ATV Alerts is an independent project, not affiliated with or certified by Apple or the Open Home Foundation.

Home Assistant is a trademark of the Open Home Foundation. Apple, Apple TV, tvOS, Apple Home, HomeKit, HomePod, AirPlay, iPhone, iPad, Mac and App Store are trademarks of Apple Inc.
