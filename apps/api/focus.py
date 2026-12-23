"""Small logistic classifier for artificial blur. Advisory use only."""

from math import log

from PIL import ImageChops, ImageFilter, ImageStat


def features(gray):
    fine = gray.crop((0, 0, gray.width - 1, gray.height - 1))

    def edges(img):
        area = img.crop((0, 0, fine.width, fine.height))
        out = []
        for x, y in ((1, 0), (0, 1)):
            shifted = img.crop((x, y, x + fine.width, y + fine.height))
            out.append(ImageStat.Stat(ImageChops.difference(area, shifted)).rms[0])
        return sum(out) / 2

    energy = edges(gray)
    smooth = edges(gray.filter(ImageFilter.GaussianBlur(1.2)))
    contrast = ImageStat.Stat(gray).stddev[0]
    return [
        1,
        log((energy + 0.1) / (smooth + 0.1)),
        log((energy + 0.1) / (contrast + 1)),
    ]


WEIGHTS = (-0.02683764, -12.00725942, -2.19206413)


def likely_blur(gray):
    return (
        min(gray.size) >= 96
        and ImageStat.Stat(gray).stddev[0] >= 18
        and sum(w * x for w, x in zip(WEIGHTS, features(gray), strict=True)) > 0
    )
