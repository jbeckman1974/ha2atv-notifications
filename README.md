# HA2ATV Notifications

Home Assistant messages as tvOS notifications

A free "virtual doorbell" integration for Home Assistant that shows notifications on your TV, over whatever you are watching.

**Setup guide with pictures: [ha2atv.info/notifications](https://ha2atv.info/notifications/)**

Version 0.1.0 · [MIT License](LICENSE) · Home Assistant 2026.12 or later · Made by Nomi Digital, the makers of [HA2ATV](https://ha2atv.info) for Apple TV

![Apple TV 4K and its remote with two TV screens: a film with a list of three notifications in the corner, and behind it the tvOS Home Screen with a laundry notification](docs/images/tv.webp)

![Three notifications as HA2ATV Notifications draws them: one about laundry with a title and icon, a list of three, and one about the yard with five lines of text](docs/images/notification-styles.png)

## How it works

Since tvOS 14, Apple TV has been able to [show a notification when a doorbell rings](https://support.apple.com/guide/tv/monitor-cameras-run-scenes-apple-home-tab-atvb90537bb0/tvos) in Apple Home.

The HA2ATV virtual doorbell opens this feature up to Home Assistant's [built-in notifications](https://www.home-assistant.io/integrations/persistent_notification/) and your automations. It shows each message as a notification on your TV, using the doorbell's camera picture.

<img src="docs/images/doorbell.webp" width="560" alt="Before: the standard tvOS doorbell notification, showing a delivery person carrying packages. After, overlapping it: a notification with two Home Assistant messages, Washer is done and Sensor battery low">

Before: the standard tvOS doorbell notification<br>
After: two Home Assistant notifications

Home Assistant's own [HomeKit Bridge](https://www.home-assistant.io/integrations/homekit/) passes each message to Apple Home on your network, with no cloud relay.

> [!WARNING]
> Do not rely on HA2ATV Notifications for smoke, carbon monoxide, security or medical alarms. Notifications can be delayed or missed.

### What it adds to your system

- **Home Assistant:** a device called HA2ATV virtual doorbell with a camera, a doorbell event, a notify entity and a **Send a test notification** button, plus a settings page.
- **HomeKit Bridge:** one entry that offers that camera, and nothing else, to Apple Home on port 21100 or the next free port.
- **Apple Home:** a doorbell camera called HA2ATV virtual doorbell.
- **Storage:** Home Assistant's private `.storage` folder holds the latest notification picture, a short video of it for the camera's live view, notifications still waiting to be shown and the category switches.
- **Network:** notifications pass from Home Assistant to Apple Home on your network. Nothing is sent to Nomi Digital.

It uses the HomeKit Bridge and FFmpeg integrations that come with Home Assistant.

### What follows from the virtual doorbell

- tvOS adds "Someone is at the door" to the lower section of all notifications. That line can't be changed.
- Notifications may also appear on iPhone, iPad and Mac, for everyone who shares your home. You can [mute them](#mute-notifications-on-other-devices).
- HomePods set to announce doorbells may chime. Change a HomePod's doorbell setting in the Home app.
- Every Apple TV in the home shows notifications. To stop them on one, go to **Settings > AirPlay and Apple Home > Cameras & Doorbells** on that Apple TV and turn off **Doorbell Notifications**. To send some to one Apple TV only, see [Choose the Apple TV](#choose-the-apple-tv).
- Anyone in the room can read notifications on the TV. By default that includes everything in Home Assistant's Notifications, such as failed sign-ins.

## Install and set up

You need Home Assistant 2026.12 or later, an Apple TV in the same Apple Home that is set up as a home hub, and an iPhone or iPad on the same network as Home Assistant.

The two buttons use [my.home-assistant.io](https://www.home-assistant.io/integrations/my/), Home Assistant's own link service, to open the right page in your Home Assistant. Nothing is added until you confirm it there.

1. **Install.** HA2ATV Notifications installs from this GitHub page. The button opens the [Marketplace](https://www.home-assistant.io/integrations/marketplace/) screen in your Home Assistant with that link filled in. The first time, Home Assistant asks you to accept a warning. Select **Install**, then restart Home Assistant if it asks.

   <a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=nomi-digital&amp;repository=ha2atv-notifications&amp;category=integration"><img src="docs/images/open-marketplace.svg" width="380" alt="Open the Marketplace, my.home-assistant.io/redirect/marketplace_repository"></a>

2. **Start.** The button opens the setup window. Its three switches are on. To keep Home Assistant's own notifications off the TV, turn off **Show Home Assistant notifications**. Then select **Submit**.

   <a href="https://my.home-assistant.io/redirect/config_flow_start/?domain=ha2atv_notifications"><img src="docs/images/start-setup.svg" width="380" alt="Start setup, my.home-assistant.io/redirect/config_flow_start"></a>

3. **Add HA2ATV virtual doorbell to your Apple Home.** In Home Assistant, open **Notifications** at the bottom of the sidebar. In the Home app on your iPhone or iPad, tap **+ > Add Accessory** and scan the code in the HomeKit Pairing message. The Home app on a Mac can't add accessories. Apple Home says the accessory isn't certified, as it does for anything added through HomeKit Bridge. Add it anyway. Then, on Apple TV, go to **Settings > AirPlay and Apple Home > Cameras & Doorbells** and check that **Doorbell Notifications** is on for HA2ATV virtual doorbell.
4. **Test.** Go to **Settings > Devices & services > HA2ATV Notifications**, select **HA2ATV Notifications settings**, then **Send a test notification**. Apple TV shows "Test notification: Notifications are working".

<p>
<img src="docs/images/setup.jpg" width="400" alt="Step 2: the setup window in Home Assistant, titled Show notifications on Apple TV, with three switches turned on and a Submit button">
<img src="docs/images/pairing.jpg" width="395" alt="Step 3: the Notifications panel in Home Assistant with a HomeKit Pairing message, a setup code and a QR code">
</p>

*The setup window in step 2 and the pairing message in step 3. The code is an example. The pairing message names the doorbell with its port, as in HA2ATV virtual doorbell:21100.*

<details>
<summary>Install without the button</summary>

**With the GitHub link**

1. In Home Assistant, go to **Settings > Marketplace** and select **Add from link**.
2. Enter `https://github.com/nomi-digital/ha2atv-notifications` and select **Add**. If Home Assistant asks for a type, choose **Integration**.
3. Select **HA2ATV Notifications** in the list, then **Install**. Restart Home Assistant if it asks.

**By copying the files**

Copy `custom_components/ha2atv_notifications` into the `custom_components` folder of your Home Assistant configuration, then restart Home Assistant.

**Step 2 without the button**

Go to **Settings > Devices & services > Add integration** and choose **HA2ATV Notifications**.

</details>

### Mute notifications on other devices

Optional. Notifications can also appear on iPhone, iPad and Mac, and each device has its own setting.

In the Home app, tap the More button, then **Home Settings > Cameras & Doorbells > HA2ATV virtual doorbell**, and turn off notifications. Keep the virtual doorbell in the home, because Apple TV needs it there.

## Notifications from automations

An automation can send a notification with its own title, icon and color. To make your first automation, see Home Assistant's [automation tutorial](https://www.home-assistant.io/getting-started/automation/). In the [automation editor](https://www.home-assistant.io/docs/automation/editor/), select **Add action** under **Then do** and choose **Show a notification on Apple TV**.

<img src="docs/images/automation-action.jpg" width="300" alt="The Show a notification on Apple TV action in Home Assistant's automation editor, with fields for the message, title, icon, category and icon color">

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
| `apple_tv` | No | The name of one Apple TV, or a list of names. Every Apple TV shows the notification if left empty. See [Choose the Apple TV](#choose-the-apple-tv). |
| `category` | No | Replaces the automation's [category](#categories) for this notification. |

An automation that also [creates a persistent notification](https://www.home-assistant.io/actions/persistent_notification.create/) shows twice: once from this action and once from Notifications. Use one or the other.

The standard [`notify.send_message`](https://www.home-assistant.io/actions/notify.send_message/) action works too, with the HA2ATV virtual doorbell notify entity as its target. It takes a message and a title.

### Choose the Apple TV

For homes with more than one Apple TV. Each one you add gets its own virtual doorbell, so an automation can send a notification to that TV only.

1. In Home Assistant, go to **Settings > Devices & services > HA2ATV Notifications** and select **Add an Apple TV**. Enter a name, such as Bedroom.
2. Open **Notifications** and scan the new QR code with your iPhone or iPad, as in step 3 of the setup.
3. On each of your other Apple TVs, go to **Settings > AirPlay and Apple Home > Cameras & Doorbells** and turn off **Doorbell Notifications** for **HA2ATV Bedroom**. Keep **HA2ATV virtual doorbell** on, as it is the one for every Apple TV.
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
- Up to 20 notifications can wait their turn.

## Categories

Choose which kinds of notification reach the TV, using the [categories](https://www.home-assistant.io/docs/organizing/categories/) you give your automations in Home Assistant. To set one, go to **Settings > Automations & scenes**, open the menu beside an automation and choose **Assign category**.

Each category has a switch in the [settings](#settings) after its first notification.

- Notifications without a category always show.
- Category names ignore capital letters.
- Notifications in a switched-off category still leave a copy in Notifications while **Keep a copy in Home Assistant** is on.
- A switched-on category leaves the list after 90 days without a notification and returns with its next notification. A switched-off category stays.

## Settings

Go to **Settings > Devices & services > HA2ATV Notifications** and select **HA2ATV Notifications settings**. The preview follows each choice, and the next notification uses it.

![The settings page: a preview of a notification beside the choices for text size, icon size, icon color and background](docs/images/settings.jpg)

| Setting | Choices |
| --- | --- |
| Text size | Standard, Large or Extra large. Long messages use smaller text to fit. |
| Icon size | Standard, Small or No icon |
| Icon color | Blue, green, orange, red, purple or gray, for notifications without a color of their own |
| Background | Dark, Black or Light |
| Time | Automatic, 12-hour, 24-hour or Off. Automatic follows the country set in Home Assistant. |
| Explain the door message | On or off. Adds a note above "Someone is at the door", in your own words if you like. A long message uses that room instead. |
| Show Home Assistant notifications | On or off |
| Keep a copy in Home Assistant | On or off. Copies of notifications from automations stay in Notifications until dismissed, and appear in HA2ATV. |
| Categories | A switch for each category your notifications have used |

## Limits

- **One notification at a time.** A new notification waits until the one on screen has left. Those that waited appear together, in a list of up to four.
- **Other doorbells.** HA2ATV Notifications won't interfere with your existing doorbell integrations. HA2ATV virtual doorbell is a separate accessory in Apple Home, with its own notification settings. Your other doorbells keep their settings and automations.
- **Restarts.** Notifications still waiting when Home Assistant restarts appear once it is running again, if they are less than an hour old.
- **Long messages** are cut off after about five lines. The copy in Notifications has the full text.
- **Emoji** are left out.
- **Alphabets.** Latin, Greek and Cyrillic.
- **Languages.** The settings page and the test notification are in English, Dutch, French, German and Spanish.

## Troubleshooting

If nothing appears on Apple TV:

1. On Apple TV, go to **Settings > AirPlay and Apple Home > Cameras & Doorbells** and check that **Doorbell Notifications** is on for HA2ATV virtual doorbell.
2. Open HA2ATV virtual doorbell in the Home app. If it has no picture, check that Home Assistant is running and on the same network.
3. Wait a minute, then select **Send a test notification**. A new notification waits until the one on screen has left.

HA2ATV Notifications writes its warnings and errors to the [Home Assistant log](https://www.home-assistant.io/integrations/system_log/), under **Settings > System > Logs**.

Report a problem under [Issues](https://github.com/nomi-digital/ha2atv-notifications/issues).

## Update

If you installed with the button or the GitHub link, new versions appear under **Settings > Updates**. Restart Home Assistant after updating. If you copied the files yourself, replace the `ha2atv_notifications` folder with the new one and restart Home Assistant.

## Remove

1. In Home Assistant, go to **Settings > Devices & services** and delete HA2ATV Notifications. Its HomeKit Bridge entry, stored picture and video, waiting notifications and category switches go with it.
2. Go to **Settings > Marketplace** and uninstall HA2ATV Notifications. If you copied the files yourself, delete the `ha2atv_notifications` folder.
3. In the Home app, open the settings of HA2ATV virtual doorbell and select **Remove Accessory**.

## HA2ATV for Apple TV

The [HA2ATV](https://ha2atv.info) app for Apple TV lets you view and interact with your existing Home Assistant dashboards, and review notifications and updates.

After a notification leaves the screen, HA2ATV still has it in a notification list, where the remote dismisses them one by one or all at once.

![HA2ATV on Apple TV: a dashboard with three notifications waiting, and the notification list with Dismiss and Dismiss all buttons](docs/images/ha2atv-list.webp)

[Get HA2ATV on the App Store](https://apps.apple.com/app/apple-store/id6826436667?pt=129100560&ct=ha2atv-notifications&mt=8). One-time purchase, every feature included.

## License and credits

HA2ATV Notifications is released under the [MIT License](LICENSE).

- Text: [Inter](https://rsms.me/inter/), SIL Open Font License
- Icons: [Material Design Icons](https://pictogrammers.com/library/mdi/), Apache License 2.0

HA2ATV Notifications is an independent project, not affiliated with or certified by Apple or the Open Home Foundation.

Home Assistant is a trademark of the Open Home Foundation. Apple, Apple TV, tvOS, Apple Home, HomeKit, HomePod, AirPlay, iPhone, iPad, Mac and App Store are trademarks of Apple Inc.
