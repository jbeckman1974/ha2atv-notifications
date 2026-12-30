"""Takes the picture that shows when a notification is opened."""

import asyncio
from io import BytesIO

from PIL import Image as Picture

from homeassistant.components import camera, image
from homeassistant.core import HomeAssistant

from .const import CAMERA_TIMEOUT_SECONDS

_LARGEST = (1920, 1440)
_MOST_PIXELS = 50_000_000  # More than any camera in a home has.
# Unpacking a large picture takes a lot of memory, so this goes one at a time.
_one_at_a_time = asyncio.Lock()


async def async_camera_picture(hass: HomeAssistant, entity_id: str) -> bytes:
    """Return what a camera sees now, or what an image entity has."""
    source = image if entity_id.startswith("image.") else camera
    result = await source.async_get_image(hass, entity_id, CAMERA_TIMEOUT_SECONDS)
    return result.content


async def async_smaller(hass: HomeAssistant, data: bytes) -> bytes:
    """Return the picture no larger than a page needs."""
    async with _one_at_a_time:
        return await hass.async_add_executor_job(smaller, data)


def smaller(data: bytes) -> bytes:
    """Return the picture no larger than a page needs, as several may be kept."""
    with Picture.open(BytesIO(data)) as picture:
        if picture.width * picture.height > _MOST_PIXELS:
            raise ValueError(f"The picture is too large: {picture.size}")
        picture.draft("RGB", _LARGEST)
        picture.load()
        if picture.has_transparency_data:
            # What is see-through may have any color underneath, so put it on black.
            picture = picture.convert("RGBA")
            under = Picture.new("RGBA", picture.size, "black")
            picture = Picture.alpha_composite(under, picture)
        picture = picture.convert("RGB")
        picture.thumbnail(_LARGEST)
        out = BytesIO()
        picture.save(out, "JPEG", quality=90)
    return out.getvalue()
