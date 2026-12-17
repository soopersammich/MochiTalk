"""Four painted signs for --demo. No camera, no network, no font download.

Each sample carries the original text plus translations for the languages a
traveler is most likely to have selected. Anything else goes through the
active backend, which in demo mode is the offline phrasebook fallback.
"""

from __future__ import annotations

from dataclasses import dataclass

import pygame

from mochitalk.camera.imageutil import encode_image, ensure_pygame
from mochitalk.languages import language
from mochitalk.ui.fonts import FontBook, script_role

_CACHE: dict[str, bytes] = {}
_BOOK: FontBook | None = None


@dataclass(frozen=True)
class SignSample:
    id: str
    title: str
    source_lang: str
    source_text: str
    translations: dict[str, str]


SAMPLES: tuple[SignSample, ...] = (
    SignSample(
        id="ramen",
        title="Ramen menu",
        source_lang="ja",
        source_text="醤油ラーメン 850円  味噌ラーメン 900円  塩ラーメン 880円",
        translations={
            "en": "Shoyu ramen ¥850. Miso ramen ¥900. Shio ramen ¥880.",
            "es": "Ramen de soja 850 yenes. Ramen de miso 900 yenes. Ramen de sal 880 yenes.",
            "ko": "간장 라멘 850엔. 된장 라멘 900엔. 소금 라멘 880엔.",
            "zh": "酱油拉面 850日元。味噌拉面 900日元。盐味拉面 880日元。",
            "fr": "Ramen shoyu 850 yens. Ramen miso 900 yens. Ramen shio 880 yens.",
            "de": "Shoyu-Ramen 850 Yen. Miso-Ramen 900 Yen. Shio-Ramen 880 Yen.",
        },
    ),
    SignSample(
        id="station",
        title="Tokyo station",
        source_lang="ja",
        source_text="東京  新幹線  在来線",
        translations={
            "en": "Tokyo. Shinkansen. Local trains.",
            "es": "Tokio. Shinkansen. Trenes locales.",
            "ko": "도쿄. 신칸센. 재래선.",
            "zh": "东京。新干线。普通列车。",
            "fr": "Tokyo. Shinkansen. Trains locaux.",
            "de": "Tokio. Shinkansen. Nahverkehr.",
        },
    ),
    SignSample(
        id="cafe",
        title="Café board",
        source_lang="es",
        source_text="Café con leche 2,40 €. Tostada 3,10 €. Zumo de naranja 3,50 €.",
        translations={
            "en": "Coffee with milk €2.40. Toast €3.10. Orange juice €3.50.",
            "ja": "カフェオレ 2.40ユーロ。トースト 3.10ユーロ。オレンジジュース 3.50ユーロ。",
            "ko": "카페 콘 레체 2.40유로. 토스타다 3.10유로. 오렌지 주스 3.50유로.",
            "zh": "牛奶咖啡 2.40欧元。吐司 3.10欧元。橙汁 3.50欧元。",
            "fr": "Café au lait 2,40 €. Tartine 3,10 €. Jus d'orange 3,50 €.",
            "de": "Café con leche 2,40 €. Toast 3,10 €. Orangensaft 3,50 €.",
        },
    ),
    SignSample(
        id="korean",
        title="Korean barbecue",
        source_lang="ko",
        source_text="불고기 12000원. 김치찌개 9000원. 비빔밥 10000원.",
        translations={
            "en": "Bulgogi ₩12,000. Kimchi stew ₩9,000. Bibimbap ₩10,000.",
            "ja": "プルコギ 12000ウォン。キムチチゲ 9000ウォン。ビビンバ 10000ウォン。",
            "es": "Bulgogi 12000 wones. Estofado de kimchi 9000 wones. Bibimbap 10000 wones.",
            "zh": "烤肉 12000韩元。泡菜汤 9000韩元。拌饭 10000韩元。",
            "fr": "Bulgogi 12 000 wons. Ragoût de kimchi 9 000 wons. Bibimbap 10 000 wons.",
            "de": "Bulgogi 12000 Won. Kimchi-Eintopf 9000 Won. Bibimbap 10000 Won.",
        },
    ),
)


def sample_at(index: int) -> SignSample:
    return SAMPLES[index % len(SAMPLES)]


def translate_sample(sample: SignSample, target: str, backend) -> str:
    code = language(target).code
    if code == sample.source_lang:
        return sample.source_text
    hit = sample.translations.get(code)
    if hit:
        return hit
    return backend.translate(sample.source_text, sample.source_lang, code).strip()


def sample_png(sample: SignSample) -> bytes:
    cached = _CACHE.get(sample.id)
    if cached is not None:
        return cached
    surface = paint_sample(sample)
    encoded = encode_image(surface, ".png")
    _CACHE[sample.id] = encoded
    return encoded


def paint_sample(sample: SignSample) -> pygame.Surface:
    ensure_pygame()
    surface = pygame.Surface((480, 270))
    painter = {
        "ramen": _paint_ramen,
        "station": _paint_station,
        "cafe": _paint_cafe,
        "korean": _paint_korean,
    }[sample.id]
    painter(surface, _book())
    return surface


def _book() -> FontBook:
    global _BOOK
    if _BOOK is None:
        _BOOK = FontBook()
    return _BOOK


def _font(book: FontBook, text: str, size: int, bold: bool = True) -> pygame.font.Font:
    for ch in text:
        if script_role(ch) != "latin":
            return book.font_for(ch, size, bold=bold)
    return book.get("latin_bold" if bold else "latin", size)


def _render(book: FontBook, text: str, size: int, color: tuple[int, int, int], bold: bool = True) -> pygame.Surface:
    for candidate in range(size, 10, -2):
        image = _font(book, text, candidate, bold).render(text, True, color)
        if image.get_width() <= 448:
            return image
    return _font(book, text, 12, bold).render(text, True, color)


def _center(surf: pygame.Surface, image: pygame.Surface, y: int) -> None:
    surf.blit(image, ((surf.get_width() - image.get_width()) // 2, y))


def _paint_ramen(surf: pygame.Surface, book: FontBook) -> None:
    surf.fill((255, 236, 214))
    pygame.draw.rect(surf, (176, 32, 48), (0, 0, 480, 78))
    pygame.draw.rect(surf, (255, 214, 120), (0, 78, 480, 8))
    _center(surf, _render(book, "らーめん 月見", 42, (255, 248, 236)), 16)
    rows = (("醤油ラーメン", "850円"), ("味噌ラーメン", "900円"), ("塩ラーメン", "880円"))
    for index, (name, price) in enumerate(rows):
        y = 104 + index * 50
        pygame.draw.circle(surf, (176, 32, 48), (36, y + 16), 8)
        surf.blit(_render(book, name, 32, (48, 24, 20)), (56, y))
        price_image = _render(book, price, 32, (176, 32, 48))
        surf.blit(price_image, (480 - 28 - price_image.get_width(), y))


def _paint_station(surf: pygame.Surface, book: FontBook) -> None:
    surf.fill((10, 38, 84))
    pygame.draw.rect(surf, (232, 184, 48), (0, 0, 18, 270))
    pygame.draw.rect(surf, (232, 184, 48), (462, 0, 18, 270))
    _center(surf, _render(book, "東京", 84, (255, 255, 255)), 28)
    pygame.draw.rect(surf, (232, 184, 48), (36, 132, 408, 56))
    _center(surf, _render(book, "新幹線", 36, (48, 28, 8)), 142)
    _center(surf, _render(book, "在来線", 36, (190, 214, 240)), 204)


def _paint_cafe(surf: pygame.Surface, book: FontBook) -> None:
    surf.fill((24, 64, 46))
    pygame.draw.rect(surf, (214, 186, 120), (14, 14, 452, 242), 3)
    _center(surf, _render(book, "CAFÉ DE LA PLAZA", 32, (255, 236, 196)), 28)
    pygame.draw.line(surf, (214, 186, 120), (48, 78), (432, 78), 2)
    rows = (("Café con leche", "2,40"), ("Tostada", "3,10"), ("Zumo de naranja", "3,50"))
    for index, (name, price) in enumerate(rows):
        y = 96 + index * 50
        surf.blit(_render(book, name, 28, (236, 224, 196)), (40, y))
        price_image = _render(book, price, 28, (255, 214, 120))
        surf.blit(price_image, (480 - 40 - price_image.get_width(), y))


def _paint_korean(surf: pygame.Surface, book: FontBook) -> None:
    surf.fill((62, 18, 16))
    pygame.draw.rect(surf, (255, 236, 214), (22, 18, 436, 234))
    pygame.draw.rect(surf, (168, 32, 28), (22, 18, 436, 58))
    _center(surf, _render(book, "고기마을", 36, (255, 236, 214)), 28)
    rows = (("불고기", "12,000"), ("김치찌개", "9,000"), ("비빔밥", "10,000"))
    for index, (name, price) in enumerate(rows):
        y = 96 + index * 48
        surf.blit(_render(book, name, 30, (62, 18, 16)), (48, y))
        price_image = _render(book, price, 28, (168, 32, 28))
        surf.blit(price_image, (480 - 48 - price_image.get_width(), y))
