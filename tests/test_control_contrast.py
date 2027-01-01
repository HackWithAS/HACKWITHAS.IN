"""Check the actual stylesheet's interactive control boundaries.

The 3:1 threshold is evaluated on adjacent flat colors, not on rendered
pixels. Decorative dividers can remain subtle; this check is limited to
boundaries which help locate clickable controls and editable fields.
"""
import re
import unittest
from pathlib import Path

CSS = (Path(__file__).resolve().parents[1] / "style.css").read_text(encoding="utf-8")
CSS = re.sub(r"/\*.*?\*/", "", CSS, flags=re.DOTALL)


def declarations(selector):
    match = re.search(re.escape(selector) + r"\s*\{([^{}]+)\}", CSS)
    if not match:
        raise AssertionError(f"Missing CSS rule: {selector}")
    return dict((key.strip(), value.strip()) for key, value in (
        item.split(":", 1) for item in match[1].split(";") if ":" in item
    ))


def color(value, variables):
    token = re.search(r"(var\(--[-\w]+\)|#[0-9a-fA-F]{6})\s*$", value)
    if not token:
        raise AssertionError(f"Expected a color token: {value}")
    token = token[1]
    if token.startswith("var("):
        return color(variables[token[4:-1]], variables)
    return token


def luminance(value):
    channels = [int(value[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return sum(a * b for a, b in zip(linear, (0.2126, 0.7152, 0.0722)))


def contrast(a, b):
    low, high = sorted((luminance(a), luminance(b)))
    return (high + 0.05) / (low + 0.05)


class ControlContrastTests(unittest.TestCase):
    def test_inactive_filter_theme_and_secondary_button_edges(self):
        light = declarations(":root")
        themes = {
            "light": light,
            "dark": {**light, **declarations(':root[data-theme="dark"]')},
            "dark without JS": {**light, **declarations(':root:not([data-theme])')},
        }
        for theme, variables in themes.items():
            background = color("var(--bg)", variables)
            for selector in (".theme", ".filters button", ".button"):
                with self.subTest(theme=theme, selector=selector):
                    border = color(declarations(selector)["border"], variables)
                    self.assertGreaterEqual(contrast(border, background), 3.0)

    def test_contact_field_edge_against_field_and_surrounding_background(self):
        variables = declarations(":root")
        inputs = declarations("form input,form textarea")
        border = color(inputs["border"], variables)
        for background in (
            color(inputs["background"], variables),
            color(declarations(".contact")["background"], variables),
        ):
            with self.subTest(background=background):
                self.assertGreaterEqual(contrast(border, background), 3.0)


if __name__ == "__main__":
    unittest.main()
