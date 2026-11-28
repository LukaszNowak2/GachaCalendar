"""
Image processing utilities for loading and cropping game icons into circular avatars.
"""

import os
import customtkinter as ctk
from PIL import Image, ImageDraw, ImageOps, ImageTk


def load_circular_icons(icon_mapping):
    """
    Loads images specified in `icon_mapping`, resizes them to 36x36px,
    and applies a circular alpha mask.

    Returns:
        tuple[dict, dict]: A pair of dictionaries `(canvas_icons, ctk_icons)`
        keyed by game name.
    """
    canvas_icons = {}
    ctk_icons = {}

    for game, filename in icon_mapping.items():
        if os.path.exists(filename):
            try:
                img = Image.open(filename).convert("RGBA")
                size = (36, 36)
                img = ImageOps.fit(img, size, Image.Resampling.LANCZOS)

                # Create circular alpha mask
                mask = Image.new("L", size, 0)
                draw = ImageDraw.Draw(mask)
                draw.ellipse((0, 0, 36, 36), fill=255)

                circular_img = Image.new("RGBA", size, (0, 0, 0, 0))
                circular_img.paste(img, (0, 0), mask=mask)

                canvas_icons[game] = ImageTk.PhotoImage(circular_img)
                ctk_icons[game] = ctk.CTkImage(
                    light_image=circular_img,
                    dark_image=circular_img,
                    size=(36, 36),
                )
            except Exception as e:
                print(f"Error loading icon '{filename}': {e}")

    return canvas_icons, ctk_icons